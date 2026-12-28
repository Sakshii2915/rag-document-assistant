from pathlib import Path
from typing import List, Optional, Any
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator


class Settings(BaseSettings):
    PROJECT_NAME: str = "RAG-Based Document Assistant"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"
    ENVIRONMENT: str = Field(default="development", description="Runtime environment: development or production")

    # LLM Provider Settings ("auto", "openai", "groq", or "mock")
    LLM_PROVIDER: str = Field(default="auto", description="Active LLM provider selection")

    # OpenAI Settings
    OPENAI_API_KEY: Optional[str] = Field(default=None, description="OpenAI API Key for answer generation")
    OPENAI_MODEL: str = Field(default="gpt-4o-mini", description="OpenAI Model name")
    OPENAI_BASE_URL: Optional[str] = Field(default=None, description="Optional custom OpenAI-compatible base URL")
    MOCK_LLM_IF_NO_KEY: bool = Field(default=True, description="Provide fallback mock response in development if no key is set")

    # Groq Settings (OpenAI-compatible endpoint)
    GROQ_API_KEY: Optional[str] = Field(default=None, description="Groq API Key for answer generation")
    GROQ_MODEL: str = Field(default="openai/gpt-oss-20b", description="Groq Model name")
    GROQ_BASE_URL: str = Field(default="https://api.groq.com/openai/v1", description="Groq OpenAI-compatible base URL")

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
    EMBEDDING_MODEL: str = Field(default="BAAI/bge-small-en-v1.5", description="FastEmbed ONNX embedding model name")
    EMBEDDING_DIMENSION: int = Field(default=384, description="Embedding dimension for BAAI/bge-small-en-v1.5")
    TOP_K: int = Field(default=5, description="Default number of chunks to retrieve")
    SIMILARITY_THRESHOLD: float = Field(default=0.15, description="Minimum cosine similarity score (0.0 to 1.0)")

    # Chunking Settings
    DEFAULT_CHUNK_SIZE: int = Field(default=600, description="Default chunk size in characters")
    DEFAULT_CHUNK_OVERLAP: int = Field(default=100, description="Default chunk overlap in characters")

    # Storage Settings
    MAX_FILE_SIZE_MB: int = Field(default=10, description="Maximum allowed PDF file size in MB")
    UPLOAD_DIR: Path = Field(default=Path("storage/uploads"), description="Directory to store uploaded PDFs")

    # Visitor Isolation & Rate Limits
    SESSION_SECRET: Optional[str] = Field(default=None, description="HMAC secret for signing visitor session tokens")
    SESSION_TTL_SECONDS: int = Field(default=60 * 60 * 24 * 7, ge=60, description="Visitor session token lifetime in seconds")
    RATE_LIMIT_UPLOADS_PER_HOUR: int = Field(default=10, ge=1, le=200)
    RATE_LIMIT_CHAT_PER_MINUTE: int = Field(default=15, ge=1, le=200)

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "*"
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> List[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                import json
                return json.loads(stripped)
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return (self.ENVIRONMENT or "").strip().lower() in ("production", "prod")

    @property
    def is_openai_configured(self) -> bool:
        return bool(self.OPENAI_API_KEY and self.OPENAI_API_KEY.strip() and not self.OPENAI_API_KEY.startswith("your-"))

    @property
    def is_groq_configured(self) -> bool:
        return bool(self.GROQ_API_KEY and self.GROQ_API_KEY.strip() and not self.GROQ_API_KEY.startswith("your-"))

    @property
    def effective_llm_provider(self) -> str:
        provider = (self.LLM_PROVIDER or "auto").strip().lower()
        if provider in ("openai", "groq", "mock"):
            return provider
        if self.is_openai_configured:
            return "openai"
        if self.is_groq_configured:
            return "groq"
        return "mock"

    @property
    def is_llm_configured(self) -> bool:
        provider = self.effective_llm_provider
        if provider == "openai":
            return self.is_openai_configured
        if provider == "groq":
            return self.is_groq_configured
        return False

    @property
    def effective_mock_fallback(self) -> bool:
        return bool(self.MOCK_LLM_IF_NO_KEY) and not self.is_production

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
