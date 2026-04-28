"""
LangGraph agent implementation for intelligent query routing and execution.
"""

from typing import Annotated, Literal, TypedDict, List
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages

from src.config import get_settings
from src.utils.logger import get_logger
from src.utils.prompts import AGENT_SYSTEM_PROMPT
from src.tools import neo4j_query_tool, mongo_sentiment_tool

logger = get_logger(__name__)


class AgentState(TypedDict):
    """State for the agent graph."""
    messages: Annotated[list, add_messages]
    product_ids: List[str]
    requires_sentiment: bool


class ProductIntelligenceAgent:
    """
    LangGraph-based agent that routes queries between Neo4j and MongoDB tools.
    """
    
    def __init__(self):
        """Initialize the agent with tools and graph."""
        settings = get_settings()
        
        # Initialize Gemini LLM
        self.llm = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            temperature=0.3,
            google_api_key=settings.google_api_key
        )
        
        # Bind tools to LLM
        self.tools = [neo4j_query_tool, mongo_sentiment_tool]
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        
        # Build the graph
        self.graph = self._build_graph()
        
        # Store conversation history
        self.conversation_history = []
        
        logger.info("ProductIntelligenceAgent initialized successfully with Gemini")
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        
        # Create the graph
        workflow = StateGraph(AgentState)
        
        # Define nodes
        workflow.add_node("agent", self._agent_node)
        workflow.add_node("tools", ToolNode(self.tools))
        
        # Set entry point
        workflow.set_entry_point("agent")
        
        # Add conditional edges
        workflow.add_conditional_edges(
            "agent",
            self._should_continue,
            {
                "continue": "tools",
                "end": END
            }
        )
        
        # Add edge from tools back to agent
        workflow.add_edge("tools", "agent")
        
        # Compile the graph
        compiled_graph = workflow.compile()
        logger.info("Agent graph compiled successfully")
        
        return compiled_graph
    
    def _agent_node(self, state: AgentState) -> AgentState:
        """
        Agent node that processes messages and decides on tool calls.
        
        Args:
            state: Current state of the conversation
            
        Returns:
            Updated state with agent's response
        """
        messages = state["messages"]
        
        # Add system message if this is the first interaction
        if len(messages) == 1 and isinstance(messages[0], HumanMessage):
            messages = [SystemMessage(content=AGENT_SYSTEM_PROMPT)] + messages
        
        logger.info(f"Agent processing {len(messages)} messages")
        
        try:
            # Get response from LLM
            response = self.llm_with_tools.invoke(messages)
            logger.debug(f"Agent response: {response.content[:200] if response.content else 'Tool call'}")
            
            return {"messages": [response]}
            
        except Exception as e:
            logger.error(f"Error in agent node: {e}")
            error_msg = AIMessage(
                content=f"I encountered an error: {str(e)}. Please try rephrasing your question."
            )
            return {"messages": [error_msg]}
    
    def _should_continue(self, state: AgentState) -> Literal["continue", "end"]:
        """
        Determine if we should continue to tools or end.
        
        Args:
            state: Current state
            
        Returns:
            "continue" if tool calls are needed, "end" otherwise
        """
        messages = state["messages"]
        last_message = messages[-1]
        
        # If there are tool calls, continue to tools
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            logger.info(f"Continuing to tools: {len(last_message.tool_calls)} tool call(s)")
            return "continue"
        
        # Otherwise end
        logger.info("No tool calls, ending conversation turn")
        return "end"
    
    def chat(self, user_message: str, conversation_history: List[dict] = None) -> str:
        """
        Process a user message and return the agent's response.
        
        Args:
            user_message: User's input message
            conversation_history: Previous conversation messages for context
            
        Returns:
            Agent's response as a string
        """
        logger.info(f"User message: {user_message}")
        
        try:
            # Build messages list with conversation history
            messages = []
            
            # Add conversation history if provided
            if conversation_history:
                for msg in conversation_history:
                    if msg['role'] == 'user':
                        messages.append(HumanMessage(content=msg['content']))
                    elif msg['role'] == 'assistant':
                        messages.append(AIMessage(content=msg['content']))
            
            # Add current user message
            messages.append(HumanMessage(content=user_message))
            
            # Create initial state
            initial_state = {
                "messages": messages,
                "product_ids": [],
                "requires_sentiment": False
            }
            
            # Run the graph
            result = self.graph.invoke(initial_state)
            
            # Extract the final response
            messages = result["messages"]
            final_message = None
            
            # Get the last AI message
            for msg in reversed(messages):
                if isinstance(msg, AIMessage):
                    final_message = msg
                    break
            
            if final_message and final_message.content:
                response = final_message.content
                logger.info(f"Agent response: {response[:200]}...")
                return response
            else:
                logger.warning("No valid response from agent")
                return "I couldn't process your request. Please try again."
                
        except Exception as e:
            logger.error(f"Error in chat: {e}", exc_info=True)
            return f"I encountered an error: {str(e)}. Please try again."
    
    def reset_history(self):
        """Reset conversation history."""
        self.conversation_history = []
        logger.info("Conversation history reset")


# Global agent instance
_agent: ProductIntelligenceAgent = None


def get_agent() -> ProductIntelligenceAgent:
    """Get or create the global agent instance."""
    global _agent
    if _agent is None:
        _agent = ProductIntelligenceAgent()
    return _agent


def reset_agent():
    """Reset the global agent instance."""
    global _agent
    if _agent:
        _agent.reset_history()
    _agent = None
    logger.info("Agent reset")