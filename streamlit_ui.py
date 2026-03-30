"""
Streamlit UI for the LangChain Chatbot
Connects to the FastAPI backend via API calls
"""

import streamlit as st
import requests
import json
from typing import Optional

# Configuration
API_BASE_URL = "http://localhost:8000"

# Page configuration
st.set_page_config(
    page_title="LangChain Chatbot",
    page_icon="🤖",
    layout="centered"
)

# Custom CSS for chat styling
st.markdown("""
<style>
    .user-message {
        background-color: #007bff;
        color: white;
        padding: 10px 15px;
        border-radius: 15px 15px 5px 15px;
        margin: 5px 0;
        max-width: 80%;
        margin-left: auto;
        text-align: right;
    }
    .bot-message {
        background-color: #f0f0f0;
        color: #333;
        padding: 10px 15px;
        border-radius: 15px 15px 15px 5px;
        margin: 5px 0;
        max-width: 80%;
    }
    .chat-container {
        max-height: 500px;
        overflow-y: auto;
        padding: 10px;
    }
    .stTextInput > div > div > input {
        border-radius: 20px;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables"""
    if "session_id" not in st.session_state:
        st.session_state.session_id = None
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "messages" not in st.session_state:
        st.session_state.messages = []


def send_message(message: str, session_id: Optional[str] = None) -> dict:
    """Send message to the chatbot API and get response"""
    url = f"{API_BASE_URL}/chat"
    
    # Prepare JSON payload
    payload = {
        "message": message
    }
    if session_id:
        payload["session_id"] = session_id
    
    try:
        response = requests.post(
            url,
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to the API server. Make sure the backend is running."}
    except requests.exceptions.RequestException as e:
        return {"error": f"API request failed: {str(e)}"}


def get_session_history(session_id: str) -> dict:
    """Get chat history from the API"""
    url = f"{API_BASE_URL}/history/{session_id}"
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"error": f"Failed to get history: {str(e)}"}


def clear_session():
    """Clear the current session"""
    if st.session_state.session_id:
        try:
            url = f"{API_BASE_URL}/session/{st.session_state.session_id}"
            requests.delete(url)
        except:
            pass
    
    st.session_state.session_id = None
    st.session_state.chat_history = []
    st.session_state.messages = []


def display_json_response(response_data: dict):
    """Display JSON response in a formatted way"""
    with st.expander("📋 View JSON Response", expanded=False):
        st.json(response_data)


def main():
    """Main application function"""
    init_session_state()
    
    # Header
    st.title("🤖 LangChain Chatbot")
    st.markdown("*Powered by Meta Llama 3.1 8B Instruct via HuggingFace*")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")
        
        # Display current session ID
        if st.session_state.session_id:
            st.info(f"**Session ID:**\n`{st.session_state.session_id}`")
        else:
            st.info("No active session")
        
        # Clear session button
        if st.button("🗑️ Clear Chat", use_container_width=True):
            clear_session()
            st.rerun()
        
        st.divider()
        
        # API Status check
        st.subheader("🔌 API Status")
        try:
            health_response = requests.get(f"{API_BASE_URL}/health", timeout=2)
            if health_response.status_code == 200:
                st.success("✅ API Connected")
                health_data = health_response.json()
                st.caption(f"Model: {health_data.get('model', 'Unknown')}")
            else:
                st.error("❌ API Error")
        except:
            st.error("❌ API Offline")
            st.caption("Start the backend with:\n`uvicorn chatbot_api:app --reload`")
        
        st.divider()
        
        # Show history in sidebar
        st.subheader("📜 Chat History")
        if st.session_state.chat_history:
            st.caption(f"Messages: {len(st.session_state.chat_history)}")
            with st.expander("View History JSON"):
                st.json(st.session_state.chat_history)
    
    # Main chat area
    chat_container = st.container()
    
    # Display chat messages
    with chat_container:
        for message in st.session_state.messages:
            role = message["role"]
            content = message["content"]
            
            if role == "user":
                with st.chat_message("user"):
                    st.write(content)
            else:
                with st.chat_message("assistant"):
                    st.write(content)
    
    # Chat input
    user_input = st.chat_input("Type your message here...")
    
    if user_input:
        # Add user message to display
        st.session_state.messages.append({"role": "user", "content": user_input})
        
        # Display user message immediately
        with st.chat_message("user"):
            st.write(user_input)
        
        # Send to API and get response
        with st.spinner("Thinking..."):
            response = send_message(user_input, st.session_state.session_id)
        
        if "error" in response:
            st.error(response["error"])
        else:
            # Update session ID
            st.session_state.session_id = response.get("session_id")
            
            # Get bot response (displayed as string)
            bot_response = response.get("bot_response", "No response received")
            
            # Add to messages for display
            st.session_state.messages.append({"role": "assistant", "content": bot_response})
            
            # Update chat history from API response (JSON format)
            st.session_state.chat_history = response.get("history", [])
            
            # Display bot message
            with st.chat_message("assistant"):
                st.write(bot_response)
            
            # Show JSON response details
            st.divider()
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("📤 Request (JSON)")
                request_json = {
                    "session_id": st.session_state.session_id,
                    "message": user_input
                }
                st.code(json.dumps(request_json, indent=2), language="json")
            
            with col2:
                st.subheader("📥 Response (JSON)")
                st.code(json.dumps(response, indent=2), language="json")
        
        st.rerun()


if __name__ == "__main__":
    main()
