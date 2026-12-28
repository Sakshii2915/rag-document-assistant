from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
from sqlalchemy import create_engine, text, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, declarative_base
from backend.app.core.config import settings
from backend.app.core.logging import logger

Base = declarative_base()

_LOCAL_PG_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "postgres"}


def normalize_database_url(raw_url: str) -> str:
    """Normalize PostgreSQL URLs to psycopg2 and enforce sslmode=require for remote hosts."""
    url = (raw_url or "").strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://"):]
    elif url.startswith("postgresql+psycopg://"):
        url = "postgresql+psycopg2://" + url[len("postgresql+psycopg://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    if url.startswith("postgresql"):
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        query = parse_qs(parsed.query, keep_blank_values=True)
        if host and host not in _LOCAL_PG_HOSTS and "sslmode" not in query:
            query["sslmode"] = ["require"]
            url = urlunparse(parsed._replace(query=urlencode(query, doseq=True)))
    return url


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enforces SQLite foreign keys only on SQLite connections (never on PostgreSQL)."""
    if "sqlite" not in type(dbapi_connection).__module__.lower():
        return
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    except Exception:
        pass


def init_engine(
    raw_url: str,
    use_sqlite_fallback: bool,
    sqlite_fallback_url: str,
    is_production: bool = False,
):
    primary_url = normalize_database_url(raw_url)
    strict_postgres = (not use_sqlite_fallback) or is_production

    if strict_postgres and (not primary_url or primary_url.startswith("sqlite")):
        raise RuntimeError(
            "PostgreSQL DATABASE_URL is required when USE_SQLITE_FALLBACK=false or ENVIRONMENT=production."
        )

    try:
        eng = create_engine(
            primary_url,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 5} if "postgresql" in primary_url else {}
        )
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
            if "postgresql" in primary_url:
                try:
                    conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                    conn.commit()
                    logger.info("pgvector extension verified/enabled on PostgreSQL.")
                except Exception as ext_err:
                    logger.warning(f"Note on pgvector extension: {ext_err}")
            logger.info(f"Connected to primary database: {primary_url.split('@')[-1]}")
            return eng, False
    except Exception as e:
        if not strict_postgres and use_sqlite_fallback:
            logger.warning(f"Primary PostgreSQL unavailable ({e}). Falling back to SQLite: {sqlite_fallback_url}")
            fallback_engine = create_engine(
                sqlite_fallback_url,
                connect_args={"check_same_thread": False}
            )
            return fallback_engine, True
        raise RuntimeError(f"Database connection failed in strict PostgreSQL mode: {e}") from e


def get_engine():
    return init_engine(
        raw_url=settings.DATABASE_URL,
        use_sqlite_fallback=settings.USE_SQLITE_FALLBACK,
        sqlite_fallback_url=settings.SQLITE_FALLBACK_URL,
        is_production=settings.is_production,
    )

engine, is_sqlite_fallback = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initializes tables in database and ensures owner_id columns exist on upgrades."""
    from backend.app.models.document import Document, DocumentChunk, DocumentEmbedding
    from backend.app.models.chat import Conversation, ChatMessage
    Base.metadata.create_all(bind=engine)
    _ensure_owner_columns(engine)
    logger.info("Database schema initialized successfully.")


def _ensure_owner_columns(target_engine):
    """Idempotently add owner_id columns to existing documents/conversations tables."""
    with target_engine.connect() as conn:
        dialect = target_engine.dialect.name
        for table in ("documents", "conversations"):
            if dialect == "postgresql":
                conn.execute(text(
                    f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS owner_id VARCHAR(64) NOT NULL DEFAULT 'legacy'"
                ))
                conn.commit()
            elif dialect == "sqlite":
                cols = [row[1] for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()]
                if cols and "owner_id" not in cols:
                    conn.execute(text(
                        f"ALTER TABLE {table} ADD COLUMN owner_id VARCHAR(64) NOT NULL DEFAULT 'legacy'"
                    ))
                    conn.commit()
