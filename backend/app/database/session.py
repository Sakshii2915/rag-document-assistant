from sqlalchemy import create_engine, text, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, declarative_base
from backend.app.core.config import settings
from backend.app.core.logging import logger

Base = declarative_base()


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enforces SQLite foreign keys on all connection pools."""
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    except Exception:
        pass


def get_engine():
    # Attempt to connect to PostgreSQL first
    primary_url = settings.DATABASE_URL
    try:
        engine = create_engine(
            primary_url,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 3} if "postgresql" in primary_url else {}
        )
        with engine.connect() as conn:
            # Check connection
            conn.execute(text("SELECT 1"))
            # If PostgreSQL, ensure pgvector extension exists
            if "postgresql" in primary_url:
                try:
                    conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                    conn.commit()
                    logger.info("pgvector extension verified/enabled on PostgreSQL.")
                except Exception as ext_err:
                    logger.warning(f"Note on pgvector extension: {ext_err}")
            logger.info(f"Connected to primary database: {primary_url.split('@')[-1]}")
            return engine, False
    except Exception as e:
        if settings.USE_SQLITE_FALLBACK:
            logger.warning(f"Primary PostgreSQL unavailable ({e}). Falling back to SQLite: {settings.SQLITE_FALLBACK_URL}")
            fallback_engine = create_engine(
                settings.SQLITE_FALLBACK_URL,
                connect_args={"check_same_thread": False}
            )
            return fallback_engine, True
        else:
            raise e

engine, is_sqlite_fallback = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initializes tables in database."""
    from backend.app.models.document import Document, DocumentChunk, DocumentEmbedding
    from backend.app.models.chat import Conversation, ChatMessage
    Base.metadata.create_all(bind=engine)
    logger.info("Database schema initialized successfully.")
