// Debug flag for additional logging
const DEBUG = true;

function logDebug(...args) {
    if (DEBUG) {
        console.log('[DEBUG]', ...args);
    }
}

document.addEventListener('DOMContentLoaded', function() {
    logDebug('DOM fully loaded');
    const chatHistory = document.getElementById('chatHistory');
    const userInput = document.getElementById('userInput');
    const sendButton = document.getElementById('sendButton');
    
    // Simple user ID for demo purposes - in a real app, this would come from authentication
    const userId = 'user_' + Math.random().toString(36).substr(2, 9);
    
    // API key for authentication (in a real app, this should be handled more securely)
    const API_KEY = 'default_api_key'; // This should match the backend API_KEY
    
    // Function to add a message to the chat history
    function addMessage(message, isUser = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isUser ? 'user-message' : 'bot-message'}`;
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.textContent = message;
        
        const timeDiv = document.createElement('div');
        timeDiv.className = 'message-time';
        timeDiv.textContent = new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
        
        messageDiv.appendChild(contentDiv);
        messageDiv.appendChild(timeDiv);
        chatHistory.appendChild(messageDiv);
        
        // Scroll to the bottom
        chatHistory.scrollTop = chatHistory.scrollHeight;
    }
    
    // Function to send message to the backend
    async function sendMessage() {
        const message = userInput.value.trim();
        if (!message) return;
        
        console.log('Sending message:', message);
        
        // Add user message to chat
        addMessage(message, true);
        userInput.value = '';
        userInput.disabled = true; // Disable input while processing
        
        // Show typing indicator
        const typingIndicator = document.createElement('div');
        typingIndicator.className = 'message bot-message';
        typingIndicator.id = 'typingIndicator';
        typingIndicator.innerHTML = `
            <div class="message-content">
                <div class="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
            </div>
        `;
        chatHistory.appendChild(typingIndicator);
        chatHistory.scrollTop = chatHistory.scrollHeight;
        
        try {
            console.log('Sending request to backend...');
            const apiUrl = 'http://localhost:8000/chat';
            const requestBody = {
                message: message,
                user_id: userId
            };
            
            console.log('Request URL:', apiUrl);
            console.log('Request headers:', {
                'Content-Type': 'application/json',
                'X-API-Key': API_KEY
            });
            console.log('Request body:', requestBody);
            
            // Send message to FastAPI backend
            const response = await fetch(apiUrl, {
                method: 'POST',
                mode: 'cors',
                credentials: 'include', // Include credentials for CORS
                headers: {
                    'Content-Type': 'application/json',
                    'X-API-Key': API_KEY,
                    'Accept': 'application/json'
                },
                body: JSON.stringify(requestBody)
            });
            
            console.log('Response status:', response.status);
            console.log('Response headers:', Object.fromEntries(response.headers.entries()));
            
            if (!response.ok) {
                const errorText = await response.text();
                console.error('Error response:', errorText);
                throw new Error(`HTTP error! status: ${response.status}, details: ${errorText}`);
            }
            
            const data = await response.json();
            console.log('Response data:', data);
            
            // Remove typing indicator
            const indicator = document.getElementById('typingIndicator');
            if (indicator) indicator.remove();
            
            // Add bot response to chat
            if (data && data.response) {
                addMessage(data.response);
            } else {
                console.error('Unexpected response format:', data);
                addMessage("I'm sorry, I encountered an issue processing your request. Please try again.");
            }
        } catch (error) {
            console.error('Error in sendMessage:', error);
            
            // Remove typing indicator
            const indicator = document.getElementById('typingIndicator');
            if (indicator) indicator.remove();
            
            // Show detailed error message to user
            let errorMessage = "Sorry, I'm having trouble connecting. ";
            if (error.message.includes('Failed to fetch')) {
                errorMessage += "The server might be down. Please check your internet connection and try again.";
            } else if (error.message.includes('401')) {
                errorMessage += "Authentication failed. Please check if the API key is correct.";
            } else if (error.message.includes('500')) {
                errorMessage += "There was an internal server error. The developers have been notified.";
            } else {
                errorMessage += `Error: ${error.message}`;
            }
            
            addMessage(errorMessage);
        } finally {
            // Always re-enable the input field
            userInput.disabled = false;
            userInput.focus();
        }
    }
    
    // Event listeners
    logDebug('Setting up event listeners');
    
    // Add click event to send button
    if (sendButton) {
        sendButton.addEventListener('click', function(e) {
            logDebug('Send button clicked');
            sendMessage();
        });
    } else {
        console.error('Send button not found!');
    }
    
    // Add keypress event to input field
    if (userInput) {
        userInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                logDebug('Enter key pressed');
                sendMessage();
            }
        });
    } else {
        console.error('User input field not found!');
    }
    
    // Load chat history on page load
    async function loadChatHistory() {
        try {
            const response = await fetch(`http://localhost:8000/chat_history/${userId}`, {
                method: 'GET',
                headers: {
                    'X-API-Key': API_KEY
                }
            });
            
            if (response.ok) {
                const history = await response.json();
                // Add messages to chat history (reverse to show oldest first)
                history.reverse().forEach(item => {
                    addMessage(item.message, true);
                    addMessage(item.response, false);
                });
            }
        } catch (error) {
            console.error('Error loading chat history:', error);
        }
    }
    
    // Load chat history when page loads
    loadChatHistory();
    
    // Add initial bot message if not already present
    if (chatHistory.children.length === 0) {
        addMessage("Hello! I'm your healthcare assistant. How can I help you today?");
    }
});
