# LangChain Chatbot with Llama 3.1 8B

An end-to-end chatbot using LangChain, HuggingFace Inference API, and Streamlit UI.

## Features

- **LangChain Integration**: Uses LangChain for conversation management and memory
- **Llama 3.1 8B Instruct**: Powered by Meta's Llama 3.1 8B model via HuggingFace Inference API
- **REST API**: FastAPI backend for easy website integration
- **Session-based Chat History**: Maintains conversation context per session
- **JSON Input/Output**: All API communication uses JSON format
- **Streamlit UI**: Clean and modern chat interface

## Tech Stack

| Category | Technology |
|---|---|
| **Language** | Python |
| **LLM** | Meta Llama 3.1 8B Instruct (via HuggingFace Inference API) |
| **AI Framework** | LangChain, LangChain-HuggingFace |
| **Backend API** | FastAPI, Uvicorn |
| **Frontend UI** | Streamlit |
| **HTTP Client** | Requests |
| **Data Validation** | Pydantic |
| **Environment Config** | python-dotenv |

## Project Structure

```
├── chatbot_api.py      # FastAPI backend with LangChain
├── streamlit_ui.py     # Streamlit frontend UI
├── requirements.txt    # Python dependencies
└── README.md          # This file
```

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set HuggingFace API Token

Get your API token from [HuggingFace](https://huggingface.co/settings/tokens).

**Windows (PowerShell):**
```powershell
$env:HUGGINGFACEHUB_API_TOKEN = "your-token-here"
```

**Linux/Mac:**
```bash
export HUGGINGFACEHUB_API_TOKEN="your-token-here"
```

Or create a `.env` file:
```
HUGGINGFACEHUB_API_TOKEN=your-token-here
```

### 3. Start the API Server

```bash
uvicorn chatbot_api:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### 4. Start the Streamlit UI

In a new terminal:
```bash
streamlit run streamlit_ui.py
```

The UI will be available at `http://localhost:8501`

## API Endpoints

### POST /chat
Send a message and receive a response.

**Request:**
```json
{
    "session_id": "optional-session-id",
    "message": "Hello, how are you?"
}
```

**Response:**
```json
{
    "session_id": "abc123-uuid",
    "user_message": "Hello, how are you?",
    "bot_response": "I'm doing well, thank you for asking! How can I help you today?",
    "history": [
        {"role": "user", "content": "Hello, how are you?"},
        {"role": "assistant", "content": "I'm doing well, thank you for asking! How can I help you today?"}
    ]
}
```

### GET /history/{session_id}
Get chat history for a session.

### DELETE /session/{session_id}
Delete a session and its history.

### GET /sessions
List all active session IDs.

### GET /health
Health check endpoint.

## Website Integration Example

### JavaScript/Fetch
```javascript
async function sendMessage(message, sessionId = null) {
    const response = await fetch('http://localhost:8000/chat', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            session_id: sessionId,
            message: message
        })
    });
    
    const data = await response.json();
    console.log('Bot response:', data.bot_response);
    return data;
}

// Usage
const result = await sendMessage('Hello!');
// Use result.session_id for subsequent messages
const result2 = await sendMessage('Tell me more', result.session_id);
```

### Python/Requests
```python
import requests

def chat(message, session_id=None):
    response = requests.post(
        'http://localhost:8000/chat',
        json={
            'session_id': session_id,
            'message': message
        }
    )
    return response.json()

# Usage
result = chat('Hello!')
print(result['bot_response'])
# Continue conversation
result2 = chat('Tell me more', result['session_id'])
```

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Notes

- The session store is in-memory. For production, use Redis or a database.
- Configure CORS origins in `chatbot_api.py` for production deployment.
- The Llama 3.1 8B model requires a HuggingFace Pro subscription for API access.
