document.addEventListener("DOMContentLoaded", () => {
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const chatWindow = document.getElementById('chat-window');

    const sendMessage = async () => {
        const messageText = userInput.value.trim();
        if (messageText === '') return;

        // Display user's message and clear the input
        appendMessage(messageText, 'user');
        userInput.value = '';

        // Disable button to prevent duplicate requests
        sendBtn.disabled = true;
        userInput.disabled = true;
        sendBtn.textContent = '...';

        try {
            // Send message to the server
            const response = await fetch('/get_response', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: messageText })
            });
            const data = await response.json();
            
            // Display the bot's HTML response
            appendBotResponse(data);

        } catch (error) {
            console.error("Error fetching bot response:", error);
            appendBotResponse({ display_html: "<p>Sorry, I'm having trouble connecting. Please try again later.</p>" });
        } finally {
            // Re-enable button after getting a response
            sendBtn.disabled = false;
            userInput.disabled = false;
            sendBtn.textContent = 'Send';
            userInput.focus(); // Set focus back to the input field
        }
    };

    const appendMessage = (text, sender) => {
        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-bubble ${sender}`;
        const p = document.createElement('p');
        p.textContent = text;
        messageDiv.appendChild(p);
        
        chatWindow.appendChild(messageDiv);
        chatWindow.scrollTop = chatWindow.scrollHeight; // Auto-scroll to the bottom
    };

    const appendBotResponse = (data) => {
        const botMessageDiv = document.createElement('div');
        botMessageDiv.className = 'chat-bubble bot';
        botMessageDiv.innerHTML = data.display_html; 
        
        chatWindow.appendChild(botMessageDiv);
        chatWindow.scrollTop = chatWindow.scrollHeight; // Auto-scroll to the bottom
    };

    // Event Listeners
    sendBtn.addEventListener('click', sendMessage);
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });
});