import os
import json
import random
import google.generativeai as genai
import chromadb
from sentence_transformers import SentenceTransformer
import spacy

# --- Load spaCy model ---
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("spaCy model 'en_core_web_sm' not found. Please run:")
    print("python -m spacy download en_core_web_sm")
    exit()
# -----------------------------

# --- Initialize ChromaDB client and Sentence Transformer ---
# Force ChromaDB to look for its database in our specific local folder
try:
    client = chromadb.PersistentClient(path="./chroma_db")
    collection = client.get_collection("fashion_items") # Connect to knowledge base
    embedding_model = SentenceTransformer('all-MiniLM-L6-v2') # Loads from cache
except Exception as e:
    print(f"ERROR connecting to ChromaDB or loading SentenceTransformer model: {e}")
    print("Ensure you have run 'create_embeddings.py' successfully.")
    # We might want the app to still run to show errors, so don't exit() here.
    collection = None # Set to None so later code can check
    embedding_model = None
# -----------------------------------------------------------

GREETINGS = [
    'hi', 'hii', 'hello', 'hey', 'heyy', 'heyyy', 'yo', 'sup',
    "what's up", 'good morning', 'good afternoon', 'good evening'
]
CLOSING_REMARKS = [
    'thanks', 'thank you', 'thx', 'ty', 'bye', 'goodbye', 'ok bye', 'cool thanks',
    'got it', 'okay thanks', 'ok thanks', 'alright thanks', 'thanks weaver','thankyou','k bye','k thanks','cool','nothing all good','done for now'
]
GENDER_KEYWORDS = {
    'mens': ['man', 'men', 'mens', 'male', 'guy'],
    'womens': ['woman', 'women', 'womens', 'female', 'lady']
}

def load_knowledge():
    """Loads the clothing knowledge base from the text file."""
    # This is less critical now as knowledge is in ChromaDB, but keep for the prompt context
    try:
        with open('outfits_knowledge.txt', 'r') as file:
            return file.read()
    except FileNotFoundError:
        print("Warning: outfits_knowledge.txt not found. AI context might be limited.")
        return "Clothing inventory is currently unavailable."


# --- NER Function using spaCy (Remains the same) ---
def extract_entities_spacy(text):
    if not nlp: return {} # Handle case where spaCy model failed to load
    doc = nlp(text.lower())
    entities = {"OCCASION": [], "STYLE": [], "GENDER": [], "CLOTHING_ITEM": []}
    occasion_terms = ['work', 'office', 'business', 'professional', 'casual', 'weekend', 'day', 'relaxed', 'chilling', 'formal', 'party', 'event', 'elegant', 'wedding', 'summer', 'beach']
    style_terms = ['classic', 'timeless', 'simple', 'modern', 'trendy', 'edgy', 'cool', 'boho', 'bohemian', 'chic', 'flowy', 'streetwear', 'smart-casual']
    gender_terms = ['man', 'men', 'mens', 'male', 'guy', 'woman', 'women', 'womens', 'female', 'lady']
    clothing_terms = ['shirt', 'blouse', 't-shirt', 'tee', 'top', 'dress', 'sundress', 'skirt', 'jeans', 'trousers', 'pants', 'chinos', 'jacket', 'blazer', 'outerwear', 'shoes', 'boots', 'sandals', 'sneakers', 'watch', 'sunglasses']
    for token in doc:
        if token.lemma_ in occasion_terms: entities["OCCASION"].append(token.text)
        if token.lemma_ in style_terms: entities["STYLE"].append(token.text)
        if token.lemma_ in gender_terms: entities["GENDER"].append(token.text)
        if token.lemma_ in clothing_terms: entities["CLOTHING_ITEM"].append(token.text)
    for key in entities: entities[key] = list(set(entities[key]))
    return entities
# ------------------------------------

def get_bot_response_advanced(user_text, chat_history):
    """Handles conversation including better detection of greetings and closings."""

    user_input_cleaned = user_text.lower().strip()

    # --- 1. Improved Check for Closing Remarks ---
    # Now checks if *any* closing word is present in the input
    if any(remark in user_input_cleaned for remark in CLOSING_REMARKS):
        responses = [
            "You're welcome! Happy styling!",
            "Anytime! Let me know if you need more fashion advice.",
            "Glad I could help! Feel free to ask again later.",
            "You got it! Have a great day!"
        ]
        # Clear specific memory if using it in app.py for follow-ups
        # session.pop('chat_memory', None) # Managed in app.py now
        return {"closing": random.choice(responses)}
    # ---------------------------------------------

    # --- 2. Check for Greetings ---
    # Checks if the entire input is a greeting
    if user_input_cleaned in GREETINGS:
        responses = ["Hello there! How can I help you find your style today?", "Hi! Ready for some fashion advice?"]
        return {"greeting": random.choice(responses)}
    # -----------------------------

    # --- 3. Pre-flight check for API Key ---
    try:
        genai.configure(api_key=os.environ["GEMINI_API_KEY"])
    except KeyError:
        return {"error": "CRITICAL ERROR: GEMINI_API_KEY not set. Stop server, set key ($env:...), restart."}
    # ----------------------------------------

    # --- 4. Check if DB connection and embedding model are ready ---
    if not collection or not embedding_model:
         return {"error": "Internal Error: Knowledge base or embedding model failed to load. Please check server logs."}
    # -----------------------------------------------------------

    # --- 5. Proceed with fashion logic ---
    extracted_entities = extract_entities_spacy(user_text)
    # Note: Gender check logic is simplified here; app.py manages session memory more effectively for follow-ups
    gender_detected_simple = None
    if extracted_entities.get("GENDER"):
        for term in extracted_entities["GENDER"]:
             for gender_cat, keywords in GENDER_KEYWORDS.items():
                  if term in keywords or ''.join(filter(str.isalnum, term)) in keywords:
                      gender_detected_simple = gender_cat
                      break
             if gender_detected_simple: break

    is_request_specific = any(v for k, v in extracted_entities.items() if k != "GENDER")
    # Ask for gender only if truly needed (relying on app.py's session memory for the actual check)
    # This simplified check might still ask if gender wasn't in the *current* message
    if not gender_detected_simple and not is_request_specific:
         # Pass back memory hint for app.py
         return {"question": "Got it! Are you looking for men's or women's fashion?", "memory": {"original_request": user_text}}


    # Search database
    try:
        query_embedding = embedding_model.encode([user_text])
        results = collection.query(query_embeddings=query_embedding, n_results=5)
        relevant_items = "\n- ".join(results['documents'][0]) if results and results['documents'] and results['documents'][0] else "None found based on similarity."
    except Exception as db_e:
        print(f"Error querying ChromaDB: {db_e}")
        relevant_items = "Error searching knowledge base."

    # Build the prompt for Gemini
    model = genai.GenerativeModel('gemini-2.5-pro') # Use verified model name

    entities_str = ", ".join([f"{k}: [{', '.join(v)}]" for k, v in extracted_entities.items() if v]) or "None explicitly mentioned."
    full_request = user_text # app.py should ideally pass full context based on session

    prompt = f"""
    You are Weaver, a world-class AI fashion stylist. Respond ONLY in valid JSON.

    **Chat History (for context):**
    {chat_history}

    **User's Latest Message:**
    "{user_text}"

    **NLP Analysis (Key terms extracted):**
    {entities_str}

    **Most Relevant Items Found in Knowledge Base (use as inspiration):**
    - {relevant_items}

    **Your Task:**
    1. Analyze user message considering history and NLP entities.
    2. Create a complete, stylish outfit using relevant items and entities. Match gender if specified/implied.
    3. Outfit: top/bottom (or dress) + shoes. Optional: outerwear/accessories.
    4. If unsure, ask a friendly clarifying question.
    5. Respond ONLY with valid JSON: {{ "question": "..." }} OR {{ "recommendation": {{...}} }}.

    **Example (Question):** {{ "question": "Okay, a casual look for work. What style?" }}
    **Example (Recommendation):** {{ "recommendation": {{ "name": "Modern City Vibe", "item_names": ["Tee", "Jeans", "Sneakers"], "image_url": "URL_FROM_WEB", "commentary": "Great look." }} }}

    YOUR JSON RESPONSE:
    """

    try:
        response = model.generate_content(prompt)
        json_response = response.text.strip().lstrip("```json").rstrip("```").strip()
        if not json_response:
            print("--- ERROR: GEMINI RETURNED EMPTY RESPONSE ---")
            return {"error": "The AI provided an empty response. Please try again."}
        parsed_json = json.loads(json_response)
        return parsed_json

    except json.JSONDecodeError as json_e:
        print(f"--- ERROR: FAILED TO PARSE JSON RESPONSE ---")
        print(f"ERROR DETAILS: {json_e}")
        raw_response_text = "N/A"
        if 'response' in locals() and hasattr(response, 'text'): raw_response_text = response.text
        print(f"RAW RESPONSE FROM API:\n{raw_response_text}")
        print("------------------------------------------")
        return {"error": "The AI's response wasn't structured correctly (JSON error). Could you try asking differently?"}
    except Exception as e:
        print(f"--- UNEXPECTED ERROR IN GEMINI CALL ---")
        print(f"ERROR DETAILS: {e}")
        raw_response_text = "N/A"
        if 'response' in locals() and hasattr(response, 'text'): raw_response_text = response.text
        print(f"RAW RESPONSE FROM API (if available):\n{raw_response_text}")
        print("---------------------------------------")
        return {"error": "Something unexpected went wrong while contacting the AI. Please try again."}