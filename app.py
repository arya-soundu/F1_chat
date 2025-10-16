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
    """Formats the AI's response into displayable HTML."""
    if "greeting" in response_data:
        return {"display_html": f"<p>{response_data['greeting']}</p>"}
    
    if "question" in response_data:
        return {"display_html": f"<p>{response_data['question']}</p>"}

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
    
    return {"display_html": "<p>Sorry, I'm not sure how to respond to that. Could you try again?</p>"}

@app.route("/get_response", methods=["POST"])
def chat_response():
    user_text = request.json.get("message")
    # Get chat history from the session, or start a new one.
    chat_history = session.get('chat_history', [])
    
    # Get the raw response from the advanced chatbot
    raw_response = get_bot_response_advanced(user_text, chat_history)
    
    # Update the chat history
    chat_history.append(f"User: {user_text}")
    # We only add the AI's useful responses to its memory, not errors.
    if 'question' in raw_response:
        chat_history.append(f"AI: {raw_response['question']}")
    elif 'recommendation' in raw_response:
        chat_history.append(f"AI: [Provided an outfit: {raw_response['recommendation']['name']}]")

    session['chat_history'] = chat_history
    
    # Format the response for the frontend
    final_response = format_response_for_display(raw_response)
    return jsonify(final_response)

if __name__ == "__main__":
    app.run(debug=True, port=5002) # Use a new port