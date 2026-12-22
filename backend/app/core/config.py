from pathlib import Path
from typing import List, Optional, Union
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "RAG-Based Document Assistant"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # OpenAI Settings
    OPENAI_API_KEY: Optional[str] = Field(default=None)
    OPENAI_MODEL: str = Field(default="gpt-4o-mini")
    OPENAI_TIMEOUT_SECONDS: int = Field(default=30)
    OPENAI_MAX_RETRIES: int = Field(default=2)
    MOCK_LLM_IF_NO_KEY: bool = Field(default=True)

    # Database Settings
    DATABASE_URL: str = Field(default="postgresql://postgres:postgres@localhost:5432/rag_db")
    SQLITE_FALLBACK_URL: str = Field(default="sqlite:///./storage/rag_app.db")
    USE_SQLITE_FALLBACK: bool = Field(default=True)
    DB_POOL_SIZE: int = Field(default=5)
    DB_MAX_OVERFLOW: int = Field(default=10)

    # Embedding & RAG Settings
    EMBEDDING_MODEL: str = Field(default="all-MiniLM-L6-v2")
    EMBEDDING_DIMENSION: int = Field(default=384)
    ALLOW_FALLBACK_EMBEDDINGS: bool = Field(default=True)
    TOP_K: int = Field(default=5)
    SIMILARITY_THRESHOLD: float = Field(default=0.25)

    # Chunking Settings
    DEFAULT_CHUNK_SIZE: int = Field(default=600)
    DEFAULT_CHUNK_OVERLAP: int = Field(default=100)

    # Storage / Upload Limits
    MAX_FILE_SIZE_MB: int = Field(default=25)
    MAX_PDF_PAGES: int = Field(default=200)
    UPLOAD_DIR: Path = Field(default=Path("storage/uploads"))

    # Security / Access Control
    API_AUTH_TOKEN: str = Field(default="")
    READ_ONLY_DEMO_MODE: bool = Field(default=False)
    RATE_LIMIT_PER_MINUTE: int = Field(default=20)
    DAILY_CHAT_LIMIT: int = Field(default=200)

    # CORS
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            raw = v.strip()
            if raw.startswith("["):
                import json
                try:
                    parsed = json.loads(raw)
                    if isinstance(parsed, list):
                        return [str(i).strip() for i in parsed if str(i).strip()]
                except ValueError:
                    pass
            return [i.strip() for i in raw.split(",") if i.strip()]
        if isinstance(v, (list, tuple)):
            return [str(i).strip() for i in v if str(i).strip()]
        return []

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.strip().lower() == "production"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
