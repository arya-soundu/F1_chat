import os
import json
import random
import google.generativeai as genai
import chromadb
from sentence_transformers import SentenceTransformer

genai.configure(api_key=os.environ["GEMINI_API_KEY"])

# --- THIS IS THE CRUCIAL CHANGE ---
# Force ChromaDB to look for its database in our specific local folder.
client = chromadb.PersistentClient(path="./chroma_db")
# ------------------------------------

collection = client.get_collection("fashion_items") # Connect to our existing knowledge base
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

GREETINGS = [
    'hi', 'hii', 'hello', 'hey', 'heyy', 'heyyy', 'yo', 'sup',
    "what's up", 'good morning', 'good afternoon', 'good evening'
]

def get_bot_response_advanced(user_text, chat_history):
    # This is the advanced chatbot logic from before. It is already correct.
    # The only change needed was forcing the client path above.
    
    if user_text.lower().strip() in GREETINGS:
        responses = ["Hello there! How can I help you with your style today?", "Hi! Ready to find the perfect outfit?"]
        return {"greeting": random.choice(responses)}

    query_embedding = embedding_model.encode([user_text])
    results = collection.query(query_embeddings=query_embedding, n_results=5)
    relevant_items = "\n- ".join(results['documents'][0])

    model = genai.GenerativeModel('gemini-2.5-pro')
    prompt = f"""
    You are Weaver, a world-class AI fashion stylist. Your goal is to have a natural, helpful conversation with a user, remembering past interactions to provide increasingly better advice. You must respond ONLY in valid JSON.

    **Chat History (for context):**
    {chat_history}

    **Most Relevant Items from Your Knowledge Base:**
    - {relevant_items}

    **User's Latest Message:**
    "{user_text}"

    **Your Task:**
    1. Analyze the user's latest message in the context of the chat history.
    2. Use the relevant items as inspiration to create a complete, stylish outfit.
    3. If you need more information, ask a friendly clarifying question.
    4. Your response must be ONLY a valid JSON object with one of two keys: 'question' or 'recommendation'.

    **Example (Question):** {{ "question": "Of course! Are you looking for men's or women's fashion?" }}
    **Example (Recommendation):** {{ "recommendation": {{ "name": "Modern City Vibe", "item_names": ["T-Shirt", "Jeans", "Sneakers"], "image_url": "URL", "commentary": "This is a great look." }} }}

    YOUR JSON RESPONSE:
    """

    try:
        response = model.generate_content(prompt)
        json_response = response.text.replace("```json", "").replace("```", "").strip()
        return json.loads(json_response)
    except Exception as e:
        print(f"Error parsing Gemini response: {e}\nRaw Response: {response.text if 'response' in locals() else 'No response object'}")
        return {"question": "I seem to be having a bit of a creative block! Could you try rephrasing your request?"}