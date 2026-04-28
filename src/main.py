"""
Main application entry point for the LangGraph Product Intelligence Chat.
"""

import sys
import os
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent.parent
sys.path.insert(0, str(src_path))

from src.agents import get_agent
from src.tools import cleanup_neo4j, cleanup_mongo
from src.utils.logger import get_logger
from src.config import get_settings

logger = get_logger(__name__)


def print_banner():
    """Print application banner."""
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║     🛍️  Product Intelligence Chat Assistant 🤖           ║
    ║                                                           ║
    ║                                                           ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    
    Type your questions about products, categories, or sentiments.
    Commands:
      - 'quit' or 'exit' to end the session
      - 'clear' to start a new conversation
      - 'help' for examples
    """
    print(banner)


def print_help():
    """Print help information with example queries."""
    help_text = """
    📚 Example Queries:
    
    Product Catalog (Neo4j):
    -------------------------
    • "What categories does Puma have?"
    • "Show me all subcategories under Sports"
    • "List products in the footwear category"
    • "What are the product details for product_id_1?"
    
    Sentiment Analysis (MongoDB):
    ----------------------------
    • "What do people think about Puma backpacks?"
    • "Show me sentiment analysis for product_id_1"
    • "What are the top positive features for Puma shoes?"
    • "Give me negative feedback for the sports category"
    
    Combined Queries:
    ----------------
    • "What are customer opinions on Puma footwear?"
    • "Show me the best and worst features of backpacks"
    • "Analyze sentiments for all products in the sports category"
    """
    print(help_text)


def run_interactive_mode():
    """Run the application in interactive chat mode."""
    print_banner()
    
    try:
        # Initialize agent
        logger.info("Initializing Product Intelligence Agent...")
        agent = get_agent()
        logger.info("Agent initialized successfully")
        
        print("\n✅ Connected to databases. Ready to chat!\n")
        
        # Chat loop
        while True:
            try:
                # Get user input
                user_input = input("\n👤 You: ").strip()
                
                if not user_input:
                    continue
                
                # Handle commands
                if user_input.lower() in ['quit', 'exit', 'q']:
                    print("\n👋 Goodbye! Thanks for using Product Intelligence Chat.\n")
                    break
                
                if user_input.lower() == 'clear':
                    print("\n🔄 Starting new conversation...\n")
                    from src.agents import reset_agent
                    reset_agent()
                    agent = get_agent()
                    continue
                
                if user_input.lower() == 'help':
                    print_help()
                    continue
                
                # Process the query
                print("\n🤖 Assistant: ", end="", flush=True)
                response = agent.chat(user_input)
                print(response)
                
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye! Thanks for using Product Intelligence Chat.\n")
                break
            except Exception as e:
                logger.error(f"Error in chat loop: {e}", exc_info=True)
                print(f"\n❌ Error: {str(e)}")
                print("Please try again or type 'help' for examples.\n")
    
    except Exception as e:
        logger.error(f"Failed to initialize application: {e}", exc_info=True)
        print(f"\n❌ Failed to start application: {str(e)}")
        print("Please check your configuration and database connections.\n")
        return 1
    
    finally:
        # Cleanup
        logger.info("Cleaning up connections...")
        cleanup_neo4j()
        cleanup_mongo()
        logger.info("Application shutdown complete")
    
    return 0


def run_single_query(query: str):
    """
    Run a single query and exit.
    
    Args:
        query: The query to execute
    """
    try:
        logger.info(f"Running single query: {query}")
        agent = get_agent()
        response = agent.chat(query)
        print(f"\nQuery: {query}")
        print(f"\nResponse:\n{response}\n")
        
    except Exception as e:
        logger.error(f"Error executing query: {e}", exc_info=True)
        print(f"\n❌ Error: {str(e)}\n")
        return 1
    
    finally:
        cleanup_neo4j()
        cleanup_mongo()
    
    return 0


def main():
    """Main application entry point."""
    try:
        # Load settings
        settings = get_settings()
        logger.info("Application starting...")
        logger.info(f"Using model: {settings.gemini_model}")
        
        # Check if a query was passed as argument
        if len(sys.argv) > 1:
            query = " ".join(sys.argv[1:])
            return run_single_query(query)
        else:
            return run_interactive_mode()
    
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!\n")
        return 0
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        print(f"\n❌ Fatal error: {str(e)}\n")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)