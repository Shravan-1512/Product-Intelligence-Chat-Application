"""
Streamlit Frontend for Product Intelligence Chat Application.
"""

import streamlit as st
import sys
from pathlib import Path
from datetime import datetime
import time

# Add src to path
src_path = Path(__file__).parent
sys.path.insert(0, str(src_path))

from src.agents import get_agent, reset_agent
from src.config import get_settings

# Page configuration
st.set_page_config(
    page_title="Puma Product Intelligence",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        padding: 1rem 0;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .assistant-message {
        background-color: #f5f5f5;
        border-left: 4px solid #4caf50;
    }
    .step-info {
        background-color: #fff3e0;
        border-left: 4px solid #ff9800;
        padding: 0.5rem;
        margin: 0.5rem 0;
        border-radius: 0.3rem;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'agent' not in st.session_state:
    st.session_state.agent = None
if 'agent_initialized' not in st.session_state:
    st.session_state.agent_initialized = False
if 'processing' not in st.session_state:
    st.session_state.processing = False

def initialize_agent():
    """Initialize the agent if not already initialized."""
    if not st.session_state.agent_initialized:
        with st.spinner("🔄 Initializing AI Agent and connecting to databases..."):
            try:
                st.session_state.agent = get_agent()
                st.session_state.agent_initialized = True
                return True
            except Exception as e:
                st.error(f"❌ Failed to initialize agent: {str(e)}")
                return False
    return True

def display_message(role, content, timestamp=None):
    """Display a chat message."""
    if role == "user":
        st.markdown(f"""
        <div class="chat-message user-message">
            <strong>👤 You</strong> {f'<span style="color: #999; font-size: 0.8rem;">({timestamp})</span>' if timestamp else ''}
            <div style="margin-top: 0.5rem;">{content}</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="chat-message assistant-message">
            <strong>🤖 Assistant</strong> {f'<span style="color: #999; font-size: 0.8rem;">({timestamp})</span>' if timestamp else ''}
            <div style="margin-top: 0.5rem;">{content}</div>
        </div>
        """, unsafe_allow_html=True)

def process_query(query, conversation_history, status_container):
    """Process user query and get response with conversation history."""
    if not st.session_state.agent:
        return "❌ Agent not initialized. Please refresh the page."
    
    try:
        # Step 1: Understanding query
        status_container.markdown('<div class="step-info">Step 1/4: Understanding your query...</div>', unsafe_allow_html=True)
        time.sleep(0.3)
        
        # Step 2: Determining tools needed
        status_container.markdown('<div class="step-info">Step 2/4: Determining which tools to use...</div>', unsafe_allow_html=True)
        time.sleep(0.3)
        
        # Step 3: Executing queries
        status_container.markdown('<div class="step-info">Step 3/4: Executing database queries...</div>', unsafe_allow_html=True)
        
        # Check if query is about products or sentiments
        query_lower = query.lower()
        if any(word in query_lower for word in ['sentiment', 'think', 'opinion', 'review', 'rating', 'rated', 'feature']):
            status_container.markdown('<div class="step-info">   - Querying Neo4j for product information...</div>', unsafe_allow_html=True)
            time.sleep(0.3)
            status_container.markdown('<div class="step-info">   - Analyzing sentiment data from MongoDB...</div>', unsafe_allow_html=True)
        else:
            status_container.markdown('<div class="step-info">   - Querying Neo4j product catalog...</div>', unsafe_allow_html=True)
        
        time.sleep(0.3)
        
        # Pass the conversation history (all previous messages)
        response = st.session_state.agent.chat(query, conversation_history)
        
        # Step 4: Formatting response
        status_container.markdown('<div class="step-info">Step 4/4: Formatting response...</div>', unsafe_allow_html=True)
        time.sleep(0.3)
        
        status_container.markdown('<div class="step-info" style="background-color: #e8f5e9; border-left-color: #4caf50;">✓ Complete!</div>', unsafe_allow_html=True)
        time.sleep(0.5)
        
        return response
    except Exception as e:
        return f"❌ Error: {str(e)}"

def add_user_message(content):
    """Add user message to session state."""
    st.session_state.messages.append({
        'role': 'user',
        'content': content,
        'timestamp': datetime.now().strftime("%H:%M:%S")
    })

def add_assistant_message(content):
    """Add assistant message to session state."""
    st.session_state.messages.append({
        'role': 'assistant',
        'content': content,
        'timestamp': datetime.now().strftime("%H:%M:%S")
    })

# Sidebar
with st.sidebar:
    # Actions
    st.markdown("###  Quick Actions")
    
    if st.button("🔄 Reset Conversation", use_container_width=True):
        st.session_state.messages = []
        reset_agent()
        st.session_state.agent = None
        st.session_state.agent_initialized = False
        st.session_state.processing = False
        st.rerun()
    
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.processing = False
        st.rerun()
    
    st.markdown("---")
    
    # Example queries
    st.markdown("###  Example Queries")
    
    example_queries = {
        "Product Catalog": [
            "What categories does Puma have?",
            "Show me all subcategories",
            "List Puma bags",
            "What products are available?"
        ],
        "Sentiment Analysis": [
            "What do people think about Puma bags?",
            "Show sentiment for casual shoes",
            "Customer reviews for sports products",
            "What are the best features of bags?"
        ],
        "Follow-up Examples": [
            "What do people think about it?",
            "Tell me more",
            "What are the best features?"
        ]
    }
    
    for category, queries in example_queries.items():
        with st.expander(category):
            for query in queries:
                if st.button(query, key=f"ex_{hash(query)}", use_container_width=True):
                    if not st.session_state.processing:
                        st.session_state.pending_query = query
                        st.rerun()
    
    st.markdown("---")
    
    # Statistics
    if st.session_state.agent_initialized:
        st.markdown("### 📊 Session Stats")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Messages", len(st.session_state.messages))
        with col2:
            st.metric("Queries", len([m for m in st.session_state.messages if m['role'] == 'user']))

# Main content
st.markdown('<div class="main-header"> Puma Product Intelligence Assistant</div>', unsafe_allow_html=True)

# Initialize agent
if not st.session_state.agent_initialized:
    if initialize_agent():
        st.success("✅ Agent initialized successfully! Ready to chat.")
    else:
        st.stop()



# Display chat history
chat_container = st.container()
with chat_container:
    for message in st.session_state.messages:
        display_message(
            message['role'], 
            message['content'],
            message.get('timestamp')
        )

# Handle pending query from example buttons
if hasattr(st.session_state, 'pending_query') and not st.session_state.processing:
    user_query = st.session_state.pending_query
    delattr(st.session_state, 'pending_query')
    
    # Set processing flag
    st.session_state.processing = True
    
    # Get conversation history BEFORE adding new message
    conversation_history = list(st.session_state.messages)
    
    # Add user message
    add_user_message(user_query)
    
    # Create status container for steps
    status_container = st.empty()
    
    # Get response with history and steps
    response = process_query(user_query, conversation_history, status_container)
    
    # Clear status container
    status_container.empty()
    
    # Add assistant response
    add_assistant_message(response)
    
    # Reset processing flag
    st.session_state.processing = False
    
    st.rerun()

# Chat input
st.markdown("---")

if st.session_state.processing:
    st.info(" Processing your query...")
    user_input = None
else:
    user_input = st.chat_input("Ask me anything about Puma products or customer sentiments...")

if user_input and not st.session_state.processing:
    # Set processing flag
    st.session_state.processing = True
    
    # Get conversation history BEFORE adding new message
    conversation_history = list(st.session_state.messages)
    
    # Add user message
    add_user_message(user_input)
    
    # Create status container for steps
    status_container = st.empty()
    
    # Get response with history and steps
    response = process_query(user_input, conversation_history, status_container)
    
    # Clear status container
    status_container.empty()
    
    # Add assistant response
    add_assistant_message(response)
    
    # Reset processing flag
    st.session_state.processing = False
    
    st.rerun()

# Footer
st.markdown("---")
st.markdown("""
""", unsafe_allow_html=True)