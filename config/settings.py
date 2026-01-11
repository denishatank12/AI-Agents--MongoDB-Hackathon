"""Configuration settings for the onboarding agent system."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # MongoDB Atlas
    mongodb_uri: str
    mongodb_database: str = "onboarding_agent"
    
    # Voyage AI
    voyage_api_key: str
    
    # Ollama (Local LLM)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "phi3:mini"  # Best small model (3.8B) - strong reasoning, efficient
    
    # Slack
    slack_bot_token: Optional[str] = None
    slack_app_token: Optional[str] = None
    
    # GitHub
    github_token: Optional[str] = None
    github_org: Optional[str] = None
    
    # Jira
    jira_server: Optional[str] = None
    jira_email: Optional[str] = None
    jira_api_token: Optional[str] = None
    user_project: Optional[str] = None
    prod_project: Optional[str] = None
    order_project: Optional[str] = None
    
    # Agent Configuration
    coordinator_interval: int = 300  # 5 minutes
    ingestion_interval: int = 600    # 10 minutes
    learning_interval: int = 3600    # 1 hour
    
    # Vector Search Configuration
    embedding_model: str = "voyage-large-2"
    embedding_dimension: int = 1536
    collection_name: str = "knowledge_base"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields in .env file


settings = Settings()

