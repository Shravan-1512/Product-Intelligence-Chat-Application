"""
Configuration module for the LangGraph Product Intelligence Chat Application.
Handles environment variables and application settings.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Google Gemini Configuration
    google_api_key: str = Field(..., env='GOOGLE_API_KEY')
    gemini_model: str = Field(default='gemini-1.5-pro', env='GEMINI_MODEL')
    
    # Neo4j Configuration
    neo4j_uri: str = Field(..., env='NEO4J_URI')
    neo4j_username: str = Field(..., env='NEO4J_USERNAME')
    neo4j_password: str = Field(..., env='NEO4J_PASSWORD')
    neo4j_database: str = Field(default='neo4j', env='NEO4J_DATABASE')  # ADD THIS LINE
    
    # MongoDB Configuration
    mongo_uri: str = Field(..., env='MONGO_URI')
    mongo_database: str = Field(..., env='MONGO_DATABASE')
    mongo_collection: str = Field(default='review_sentiments', env='MONGO_COLLECTION')
    
    # Logging Configuration
    log_level: str = Field(default='INFO', env='LOG_LEVEL')
    log_file: str = Field(default='logs/app.log', env='LOG_FILE')
    
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore'
    )


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get or create the global settings instance.
    
    Returns:
        Settings: The application settings
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reload_settings() -> Settings:
    """
    Force reload the settings from environment.
    
    Returns:
        Settings: The reloaded application settings
    """
    global _settings
    _settings = Settings()
    return _settings