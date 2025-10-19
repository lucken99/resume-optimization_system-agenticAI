from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # API Keys
    openai_api_key: str
    firebase_credentials_path: str

    # Optional: Serper API for web search (used by Company Research Agent)
    serper_api_key: str

    # Database
    firebase_database_url: str
    chroma_persist_directory: str = "./chroma_db"

    # LLM Configuration
    llm_model: str = "gpt-4o" #"gpt-4-turbo-preview"
    llm_temperature: float = 0.7
    embedding_model: str = "text-embedding-ada-002"

    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list = ["*"]

    # Application Settings
    max_resume_size_mb: int = 10
    max_conversation_history: int = 50

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()