from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    PROJECT_NAME: str = "RAG-Based Document Assistant"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"

    # OpenAI Settings
    OPENAI_API_KEY: Optional[str] = Field(default=None, description="OpenAI API Key for answer generation")
    OPENAI_MODEL: str = Field(default="gpt-4o-mini", description="OpenAI Model name")
    MOCK_LLM_IF_NO_KEY: bool = Field(default=True, description="Provide fallback mock response if OpenAI key is not set")

    # Database Settings
    DATABASE_URL: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/rag_db",
        description="PostgreSQL Database URL with pgvector support"
    )
    SQLITE_FALLBACK_URL: str = Field(
        default="sqlite:///./storage/rag_app.db",
        description="SQLite fallback database if PostgreSQL is unavailable"
    )
    USE_SQLITE_FALLBACK: bool = Field(
        default=True,
        description="Allow fallback to SQLite if PostgreSQL connection fails"
    )

    # Embedding & RAG Settings
    EMBEDDING_MODEL: str = Field(default="all-MiniLM-L6-v2", description="Sentence Transformers model name")
    EMBEDDING_DIMENSION: int = Field(default=384, description="Embedding dimension for all-MiniLM-L6-v2")
    TOP_K: int = Field(default=5, description="Default number of chunks to retrieve")
    SIMILARITY_THRESHOLD: float = Field(default=0.25, description="Minimum cosine similarity score (0.0 to 1.0)")
    
    # Chunking Settings
    DEFAULT_CHUNK_SIZE: int = Field(default=600, description="Default chunk size in characters")
    DEFAULT_CHUNK_OVERLAP: int = Field(default=100, description="Default chunk overlap in characters")

    # Storage Settings
    MAX_FILE_SIZE_MB: int = Field(default=25, description="Maximum allowed PDF file size in MB")
    UPLOAD_DIR: Path = Field(default=Path("storage/uploads"), description="Directory to store uploaded PDFs")

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "*"
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
