import re
from sqlalchemy import create_engine, text, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, declarative_base
from backend.app.core.config import settings
from backend.app.core.logging import logger

Base = declarative_base()


def redact_db_url(url: str) -> str:
    return re.sub(r"://[^/@]+@", "://***:***@", url or "")


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enforces SQLite foreign keys ONLY on SQLite connections."""
    module_name = type(dbapi_connection).__module__
    if "sqlite" not in module_name.lower():
        return
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    except Exception:
        pass


def get_engine():
    primary_url = settings.DATABASE_URL
    is_pg = primary_url.startswith("postgres")
    try:
        kwargs = {"pool_pre_ping": True}
        if is_pg:
            kwargs.update(
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                pool_recycle=3600,
                connect_args={"connect_timeout": 5},
            )
        else:
            kwargs["connect_args"] = {"check_same_thread": False}

        eng = create_engine(primary_url, **kwargs)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
            if is_pg:
                try:
                    conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                    conn.commit()
                    logger.info("pgvector extension verified/enabled on PostgreSQL.")
                except Exception as ext_err:
                    logger.warning(f"Note on pgvector extension: {ext_err}")
        logger.info(f"Connected to primary database: {redact_db_url(primary_url)}")
        return eng, not is_pg
    except Exception as e:
        if settings.USE_SQLITE_FALLBACK and not settings.is_production:
            logger.warning(
                f"Primary PostgreSQL unavailable ({redact_db_url(str(e))}). "
                f"Falling back to SQLite (non-production only): {settings.SQLITE_FALLBACK_URL}"
            )
            fallback_engine = create_engine(
                settings.SQLITE_FALLBACK_URL,
                connect_args={"check_same_thread": False},
            )
            return fallback_engine, True
        logger.error(f"Database connection failed for {redact_db_url(primary_url)}: {e}")
        raise


engine, is_sqlite_fallback = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from backend.app.models.document import Document, DocumentChunk, DocumentEmbedding  # noqa: F401
    from backend.app.models.chat import Conversation, ChatMessage  # noqa: F401
    Base.metadata.create_all(bind=engine)
    logger.info("Database schema initialized successfully.")
