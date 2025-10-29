import os
from flask import Flask, render_template, request, jsonify, session
from chatbot import get_bot_response_advanced

app = Flask(__name__)
app.secret_key = os.urandom(24)

@app.route("/")
def index():
    """Renders the main homepage and clears chat history on new session."""
    session.pop('chat_history', None) # Clear history when page is loaded
    return render_template("index.html")

def format_response_for_display(response_data):
    """Formats recommendation or error data into displayable HTML."""
    if "recommendation" in response_data:
        rec = response_data['recommendation']
        image_url = rec.get('image_url') or "https://placehold.co/600x400/EEE/31343C?text=Image+Not+Found"
        card_html = f"""
            <div class="outfit-card">
                <img src="{image_url}" alt="{rec.get('name', 'Outfit')}">
                <h4>{rec.get('name', 'Recommended Outfit')}</h4>
                <p><strong>Includes:</strong> {', '.join(rec.get('item_names', []))}</p>
                <p><strong>Weaver's Note:</strong> {rec.get('commentary', '')}</p>
            </div>
        """
        return {"display_html": card_html}
    elif "error" in response_data: # Can handle errors here too if needed
         return {"display_html": f"<p>{response_data['error']}</p>"}
    # Fallback if called with wrong data type (shouldn't happen with new chat_response logic)
    return {"display_html": "<p>Error formatting response.</p>"}

@app.route("/get_response", methods=["POST"])
def chat_response():
    """Handles the user's message, manages history, and returns the bot's response."""
    user_text = request.json.get("message")
    # Retrieve or initialize chat history as a list of strings
    chat_history = session.get('chat_history', [])

    # Get the raw response from the chatbot brain
    raw_response = get_bot_response_advanced(user_text, "\n".join(chat_history[-6:])) # Pass history context

    # --- SIMPLIFIED RESPONSE HANDLING ---
    ai_response_text = "[AI response]" # Placeholder for history
    final_response = {} # The JSON to send back to the browser

    if 'closing' in raw_response:
        ai_response_text = raw_response['closing']
        final_response = {"display_html": f"<p>{ai_response_text}</p>"}
        session.pop('chat_history', None) # Clear history on close
        session.pop('chat_memory', None) # Clear specific memory too
    elif 'greeting' in raw_response:
        ai_response_text = raw_response['greeting']
        final_response = {"display_html": f"<p>{ai_response_text}</p>"}
    elif 'question' in raw_response:
        ai_response_text = raw_response['question']
        final_response = {"display_html": f"<p>{ai_response_text}</p>"}
        # Store specific memory if the bot asks a question
        if 'memory' in raw_response:
            session['chat_memory'] = raw_response['memory']
    elif 'recommendation' in raw_response:
        # Only call the formatter for complex recommendations
        final_response = format_response_for_display(raw_response)
        ai_response_text = f"[Provided outfit: {raw_response['recommendation']['name']}]"
        session.pop('chat_memory', None) # Clear specific memory after recommendation
    elif 'error' in raw_response:
         ai_response_text = raw_response['error']
         final_response = {"display_html": f"<p>{ai_response_text}</p>"}
    else: # Fallback for completely unexpected responses from the AI brain
         ai_response_text = "Sorry, I received an unexpected response structure."
         final_response = {"display_html": f"<p>{ai_response_text}</p>"}
    # ------------------------------------

    # Update chat history stored in the session
    chat_history.append(f"User: {user_text}")
    chat_history.append(f"AI: {ai_response_text}")
    session['chat_history'] = chat_history[-10:] # Keep only the last 10 messages

    return jsonify(final_response)

if __name__ == "__main__":
    app.run(debug=True, port=5002) # Use a new port