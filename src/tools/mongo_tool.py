"""
MongoDB tool for aggregating sentiment analysis from product reviews.
"""

from typing import Dict, List, Any, Optional
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.collection import Collection
from langchain_core.tools import tool

from src.config import get_settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class MongoConnection:
    """Manages MongoDB connection and operations."""
    
    def __init__(self):
        """Initialize MongoDB connection."""
        settings = get_settings()
        try:
            self.client = MongoClient(settings.mongo_uri)
            self.db: Database = self.client[settings.mongo_database]
            self.collection: Collection = self.db[settings.mongo_collection]
            
            # Test connection
            self.client.server_info()
            logger.info(f"MongoDB connection established to {settings.mongo_database}.{settings.mongo_collection}")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    def close(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")
    
    def aggregate_sentiments(self, product_ids: List[str], top_n: int = 5) -> Dict[str, Any]:
        """
        Aggregate sentiment data for given product IDs.
        
        Args:
            product_ids: List of product IDs to analyze
            top_n: Number of top features to return for each sentiment
            
        Returns:
            Dictionary containing aggregated sentiment statistics
        """
        logger.info(f"Aggregating sentiments for {len(product_ids)} products")
        logger.debug(f"Product IDs: {product_ids}")
        
        try:
            # Get per-product ratings
            product_ratings_pipeline = [
                {"$match": {"product_id": {"$in": product_ids}}},
                {"$group": {
                    "_id": "$product_id",
                    "avg_rating": {"$avg": "$review_rating"},
                    "review_count": {"$sum": 1}
                }},
                {"$sort": {"avg_rating": -1}}
            ]
            
            product_ratings = list(self.collection.aggregate(product_ratings_pipeline))
            logger.info(f"Got ratings for {len(product_ratings)} products")
            
            # Format product ratings for easier access
            product_ratings_formatted = [
                {
                    "product_id": item["_id"],
                    "avg_rating": round(item["avg_rating"], 2),
                    "review_count": item["review_count"]
                }
                for item in product_ratings
            ]
            
            # Original feature sentiment aggregation pipeline
            pipeline = [
                # Match documents for given product IDs
                {
                    "$match": {
                        "product_id": {"$in": product_ids}
                    }
                },
                # Project to convert feature_sentiments object to array
                {
                    "$project": {
                        "product_id": 1,
                        "review_rating": 1,
                        "feature_sentiments": {"$objectToArray": "$feature_sentiments"}
                    }
                },
                # Unwind the feature_sentiments array
                {
                    "$unwind": "$feature_sentiments"
                },
                # Group by feature and sentiment
                {
                    "$group": {
                        "_id": {
                            "feature": "$feature_sentiments.k",
                            "sentiment": "$feature_sentiments.v"
                        },
                        "count": {"$sum": 1},
                        "avg_rating": {"$avg": "$review_rating"}
                    }
                },
                # Sort by count descending
                {
                    "$sort": {"count": -1}
                }
            ]
            
            results = list(self.collection.aggregate(pipeline))
            logger.info(f"Aggregation returned {len(results)} feature-sentiment combinations")
            
            # Process results to separate positive and negative
            positive_features = []
            negative_features = []
            neutral_features = []
            
            for item in results:
                feature_data = {
                    "feature": item["_id"]["feature"],
                    "sentiment": item["_id"]["sentiment"],
                    "count": item["count"],
                    "avg_rating": round(item["avg_rating"], 2)
                }
                
                if item["_id"]["sentiment"] == "positive":
                    positive_features.append(feature_data)
                elif item["_id"]["sentiment"] == "negative":
                    negative_features.append(feature_data)
                else:
                    neutral_features.append(feature_data)
            
            # Get overall statistics
            total_reviews = self.collection.count_documents({"product_id": {"$in": product_ids}})
            
            avg_rating_pipeline = [
                {"$match": {"product_id": {"$in": product_ids}}},
                {"$group": {"_id": None, "avg_rating": {"$avg": "$review_rating"}}}
            ]
            avg_rating_result = list(self.collection.aggregate(avg_rating_pipeline))
            overall_avg_rating = round(avg_rating_result[0]["avg_rating"], 2) if avg_rating_result else 0
            
            result = {
                "success": True,
                "product_count": len(product_ids),
                "total_reviews": total_reviews,
                "overall_avg_rating": overall_avg_rating,
                "product_ratings": product_ratings_formatted,
                "top_positive_features": positive_features[:top_n],
                "top_negative_features": negative_features[:top_n],
                "neutral_features": neutral_features[:top_n],
                "all_feature_sentiments": results
            }
            
            logger.info(f"Sentiment aggregation completed: {total_reviews} reviews, "
                       f"{len(positive_features)} positive, {len(negative_features)} negative features, "
                       f"{len(product_ratings_formatted)} products with ratings")
            
            return result
            
        except Exception as e:
            logger.error(f"Error aggregating sentiments: {e}")
            raise


# Global instance
_mongo_connection: Optional[MongoConnection] = None


def get_mongo_connection() -> MongoConnection:
    """Get or create the MongoDB connection singleton."""
    global _mongo_connection
    if _mongo_connection is None:
        _mongo_connection = MongoConnection()
    return _mongo_connection


@tool
def mongo_sentiment_tool(product_ids: List[str], top_n: int = 5) -> Dict[str, Any]:
    """
    Analyze customer sentiments for given product IDs from MongoDB.
    
    This tool aggregates review sentiments and identifies top positive and negative
    features mentioned by customers across multiple products. It also provides
    per-product ratings to identify top-rated products.
    
    Args:
        product_ids: List of product IDs to analyze
        top_n: Number of top features to return (default: 5)
        
    Returns:
        Dictionary containing:
        - success: Boolean indicating if analysis was successful
        - product_count: Number of products analyzed
        - total_reviews: Total number of reviews
        - overall_avg_rating: Average rating across all reviews
        - product_ratings: List of [{product_id, avg_rating, review_count}] sorted by rating
        - top_positive_features: Top N most mentioned positive features
        - top_negative_features: Top N most mentioned negative features
        - neutral_features: Top N neutral features
        - error: Error message if analysis failed
    """
    logger.info(f"MongoDB sentiment tool called for {len(product_ids)} products")
    
    if not product_ids:
        logger.warning("No product IDs provided to sentiment tool")
        return {
            "success": False,
            "error": "No product IDs provided for sentiment analysis",
            "product_count": 0,
            "total_reviews": 0,
            "product_ratings": []
        }
    
    try:
        connection = get_mongo_connection()
        results = connection.aggregate_sentiments(product_ids, top_n)
        
        logger.info(f"Sentiment tool completed successfully for {results['product_count']} products")
        return results
        
    except Exception as e:
        error_msg = f"Error in MongoDB sentiment tool: {str(e)}"
        logger.error(error_msg)
        return {
            "success": False,
            "error": error_msg,
            "product_count": len(product_ids),
            "total_reviews": 0,
            "product_ratings": []
        }


def cleanup_mongo():
    """Clean up MongoDB connection. Call this on application shutdown."""
    global _mongo_connection
    if _mongo_connection:
        _mongo_connection.close()
        _mongo_connection = None