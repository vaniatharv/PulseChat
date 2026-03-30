import os
import uuid
from typing import Dict, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import json

load_dotenv()

app = FastAPI(
    title="LangChain Chatbot API",
    description="End-to-end chatbot ",
    version="1.0.0"
)

# Add CORS middleware for website integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure specific origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



chat_sessions: Dict[str, dict] = {}


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "abc123",
                "message": "Hello, how are you?"
            }
        }


class ChatResponse(BaseModel):
    session_id: str
    user_message: str
    bot_response: str
    history: List[Dict[str, str]]
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "abc123",
                "user_message": "Hello, how are you?",
                "bot_response": "I'm doing well, thank you for asking!",
                "history": [
                    {"role": "user", "content": "Hello"},
                    {"role": "assistant", "content": "Hi there!"}
                ]
            }
        }


class SessionHistoryResponse(BaseModel):
    session_id: str
    history: List[Dict[str, str]]


def get_llm():
    
    #---------------------------------------------------------
    # Get HuggingFace API token from environment variable
    #------------------------------------------------------------------

    hf_token = os.getenv("HUGGINGFACEHUB_API_TOKEN")
    if not hf_token:
        raise ValueError("HuggingFace API token not found. Please set HUGGINGFACEHUB_API_TOKEN in your environment variables.")
    
    client = InferenceClient(
        model="meta-llama/Llama-3.1-8B-Instruct",
        token=hf_token,
    )

    return client


def get_llm_response(client: InferenceClient, history: List[Dict[str, str]], user_message: str) -> str:
    """Get response from LLM using chat completion API"""
    
    # Build messages list for the API
    messages = [
        {"role": "system", "content": "You are a helpful, friendly AI assistant. You provide clear and concise responses."}
    ]
    
    # Add chat history
    for msg in history:
        messages.append({
            "role": msg["role"],
            "content": msg["content"]
        })
    
    # Add current user message
    messages.append({"role": "user", "content": user_message})
    
    # Get response from HuggingFace
    response = client.chat_completion(
        messages=messages,
        max_tokens=512,
        temperature=0.7,
        top_p=0.95,
    )
    
    return response.choices[0].message.content


def get_or_create_session(session_id: Optional[str] = None) -> tuple:

    # Getting existing session
    if session_id and session_id in chat_sessions:
        session = chat_sessions[session_id]
        return session_id, session["history"]
    
    # Creating a new session
    new_session_id = session_id or str(uuid.uuid4())
    history = []   # List of dicts for JSON response
    
    chat_sessions[new_session_id] = {
        "history": history
    }
    
    return new_session_id, history




###########################################################################################################################
def format_history_for_response(history: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Format history as JSON-serializable list"""
    return [{"role": msg["role"], "content": msg["content"]} for msg in history]


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint for sending messages and receiving responses.
    
    Input JSON format:
    {
        "session_id": "optional-session-id",
        "message": "Your message here"
    }
    
    Output JSON format:
    {
        "session_id": "session-id",
        "user_message": "Your message",
        "bot_response": "Bot's response as string",
        "history": [{"role": "user/assistant", "content": "message"}]
    }
    """
    try:
        # Get or create session
        session_id, history = get_or_create_session(request.session_id)
        
        # Get LLM client
        client = get_llm()
        
        # Get response from LLM with chat history
        response = get_llm_response(client, history, request.message)
        
        # Clean up response
        response = response.strip()
        
        # Update history
        history.append({"role": "user", "content": request.message})
        history.append({"role": "assistant", "content": response})
        
        # Update session
        chat_sessions[session_id]["history"] = history
        
        # Return JSON response (displayed as string in UI)
        return ChatResponse(
            session_id=session_id,
            user_message=request.message,
            bot_response=response,
            history=format_history_for_response(history)
        )
        
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")


@app.get("/history/{session_id}", response_model=SessionHistoryResponse)
async def get_history(session_id: str):
    """
    Get chat history for a specific session.
    
    Returns JSON format:
    {
        "session_id": "session-id",
        "history": [{"role": "user/assistant", "content": "message"}]
    }
    """
    if session_id not in chat_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    history = chat_sessions[session_id]["history"]
    return SessionHistoryResponse(
        session_id=session_id,
        history=format_history_for_response(history)
    )


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """Delete a chat session and its history"""
    if session_id not in chat_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    del chat_sessions[session_id]
    return {"message": f"Session {session_id} deleted successfully"}


@app.get("/sessions")
async def list_sessions():
    """List all active session IDs"""
    return {"sessions": list(chat_sessions.keys())}


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "model": "meta-llama/Llama-3.1-8B-Instruct"}

###########################################################################################################################


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)