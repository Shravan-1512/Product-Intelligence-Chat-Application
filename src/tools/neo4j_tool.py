"""
Neo4j tool for querying product catalog using Cypher queries.
"""

from typing import Dict, List, Any, Optional
from neo4j import GraphDatabase, Driver
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI

from src.config import get_settings
from src.utils.logger import get_logger
from src.utils.prompts import NEO4J_SYSTEM_PROMPT

logger = get_logger(__name__)


class Neo4jConnection:
    """Manages Neo4j database connection."""
    
    def __init__(self):
        """Initialize Neo4j connection."""
        settings = get_settings()
        self.driver: Optional[Driver] = None
        self.database = getattr(settings, 'neo4j_database', 'neo4j')
        try:
            self.driver = GraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_username, settings.neo4j_password)
            )
            logger.info(f"Neo4j connection established successfully to database: {self.database}")
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise
    
    def close(self):
        """Close the Neo4j connection."""
        if self.driver:
            self.driver.close()
            logger.info("Neo4j connection closed")
    
    def execute_query(self, cypher_query: str) -> List[Dict[str, Any]]:
        """
        Execute a Cypher query and return results.
        
        Args:
            cypher_query: The Cypher query to execute
            
        Returns:
            List of dictionaries containing query results
        """
        logger.info(f"Executing Cypher query: {cypher_query}")
        
        try:
            with self.driver.session(database=self.database) as session:
                result = session.run(cypher_query)
                records = [dict(record) for record in result]
                logger.info(f"Query returned {len(records)} records")
                logger.debug(f"Query results: {records}")
                return records
        except Exception as e:
            logger.error(f"Error executing Cypher query: {e}")
            logger.error(f"Query was: {cypher_query}")
            raise


class Neo4jQueryGenerator:
    """Generates Cypher queries using LLM."""
    
    def __init__(self):
        """Initialize the query generator with Gemini LLM."""
        settings = get_settings()
        self.llm = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            temperature=0,
            google_api_key=settings.google_api_key
        )
        logger.info("Neo4j Query Generator initialized with Gemini")
    
    def generate_cypher(self, user_query: str) -> str:
        """
        Generate a Cypher query from user's natural language query.
        
        Args:
            user_query: User's question in natural language
            
        Returns:
            Generated Cypher query
        """
        logger.info(f"Generating Cypher query for: {user_query}")
        
        try:
            prompt = f"{NEO4J_SYSTEM_PROMPT}\n\nUser Query: {user_query}\n\nCypher Query:"
            response = self.llm.invoke(prompt)
            cypher_query = response.content.strip()
            
            # Clean up the query (remove markdown code blocks if present)
            if cypher_query.startswith("```"):
                cypher_query = cypher_query.split("```")[1]
                if cypher_query.startswith("cypher"):
                    cypher_query = cypher_query[6:]
                cypher_query = cypher_query.strip()
            
            logger.info(f"Generated Cypher query: {cypher_query}")
            return cypher_query
            
        except Exception as e:
            logger.error(f"Error generating Cypher query: {e}")
            raise


# Global instances
_neo4j_connection: Optional[Neo4jConnection] = None
_query_generator: Optional[Neo4jQueryGenerator] = None


def get_neo4j_connection() -> Neo4jConnection:
    """Get or create the Neo4j connection singleton."""
    global _neo4j_connection
    if _neo4j_connection is None:
        _neo4j_connection = Neo4jConnection()
    return _neo4j_connection


def get_query_generator() -> Neo4jQueryGenerator:
    """Get or create the query generator singleton."""
    global _query_generator
    if _query_generator is None:
        _query_generator = Neo4jQueryGenerator()
    return _query_generator


@tool
def neo4j_query_tool(user_query: str) -> Dict[str, Any]:
    """
    Query the Neo4j product catalog database using natural language.
    
    This tool automatically generates Cypher queries to retrieve product information
    including brands, categories, subcategories, and product details. It ALWAYS returns
    product names along with IDs.
    
    Args:
        user_query: Natural language question about products, categories, or brands
        
    Returns:
        Dictionary containing:
        - success: Boolean indicating if query was successful
        - data: List of results from the database
        - cypher_query: The generated Cypher query
        - error: Error message if query failed
        - product_ids: List of product IDs if products were returned
        - products: List of {product_id, product_name, price} dicts with complete info
    """
    logger.info(f"Neo4j tool called with query: {user_query}")
    
    try:
        # Generate Cypher query
        generator = get_query_generator()
        cypher_query = generator.generate_cypher(user_query)
        
        # Execute query
        connection = get_neo4j_connection()
        results = connection.execute_query(cypher_query)
        
        # Extract product information with ALL available fields
        product_ids = []
        products = []
        
        for record in results:
            # Try different possible field names
            product_id = None
            product_name = None
            price = None
            
            # Extract product_id
            if 'product_id' in record:
                product_id = record['product_id']
            elif 'p.product_id' in record:
                product_id = record['p.product_id']
            
            # Extract product_name
            if 'product_name' in record:
                product_name = record['product_name']
            elif 'p.product_name' in record:
                product_name = record['p.product_name']
            elif 'name' in record:
                product_name = record['name']
            elif 'p.name' in record:
                product_name = record['p.name']
            
            # Extract price
            if 'price' in record:
                price = record['price']
            elif 'p.price' in record:
                price = record['p.price']
            
            # Add to lists if we found a product_id
            if product_id:
                product_ids.append(product_id)
                products.append({
                    'product_id': product_id,
                    'product_name': product_name if product_name else f'Product {product_id}',
                    'price': price
                })
        
        response = {
            "success": True,
            "data": results,
            "cypher_query": cypher_query,
            "record_count": len(results),
            "product_ids": list(set(product_ids)) if product_ids else [],
            "products": products  # IMPORTANT: Complete product info
        }
        
        logger.info(f"Neo4j tool completed successfully with {len(results)} results")
        if product_ids:
            logger.info(f"Extracted {len(product_ids)} products with names and IDs")
        
        return response
        
    except Exception as e:
        error_msg = f"Error in Neo4j tool: {str(e)}"
        logger.error(error_msg)
        return {
            "success": False,
            "data": [],
            "error": error_msg,
            "product_ids": [],
            "products": []
        }


def cleanup_neo4j():
    """Clean up Neo4j connection. Call this on application shutdown."""
    global _neo4j_connection
    if _neo4j_connection:
        _neo4j_connection.close()
        _neo4j_connection = None