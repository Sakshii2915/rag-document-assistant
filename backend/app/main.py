from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from backend.app.core.config import settings
from backend.app.core.logging import setup_logging, logger
from backend.app.database.session import init_db, engine, is_sqlite_fallback
from backend.app.api.documents import router as documents_router
from backend.app.api.conversations import router as conversations_router
from backend.app.api.chat import router as chat_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    setup_logging()
    logger.info("Starting up RAG-Based Document Assistant...")
    init_db()
    yield
    # Shutdown
    logger.info("Shutting down RAG-Based Document Assistant...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Enterprise-grade RAG Document Assistant with PDF chunking, sentence embeddings, and vector similarity search.",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global Exception Handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred. Please check server logs."}
    )


# Health Check
@app.get(f"{settings.API_V1_STR}/health", tags=["Health"])
def health_check():
    """Health check endpoint checking database connectivity and configuration status."""
    db_status = "healthy"
    pgvector_ready = False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            if not is_sqlite_fallback:
                # Check pgvector extension
                res = conn.execute(text("SELECT extname FROM pg_extension WHERE extname = 'vector'")).fetchone()
                pgvector_ready = bool(res)
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    return {
        "status": "healthy" if "unhealthy" not in db_status else "degraded",
        "version": settings.VERSION,
        "database": {
            "status": db_status,
            "engine": "sqlite" if is_sqlite_fallback else "postgresql",
            "pgvector_ready": pgvector_ready
        },
        "llm": {
            "model": settings.OPENAI_MODEL,
            "openai_configured": bool(settings.OPENAI_API_KEY and not settings.OPENAI_API_KEY.startswith("your-")),
            "mock_fallback_enabled": settings.MOCK_LLM_IF_NO_KEY
        },
        "embeddings": {
            "model": settings.EMBEDDING_MODEL,
            "dimension": settings.EMBEDDING_DIMENSION
        }
    }


# Include API Routers
app.include_router(documents_router, prefix=settings.API_V1_STR)
app.include_router(conversations_router, prefix=settings.API_V1_STR)
app.include_router(chat_router, prefix=settings.API_V1_STR)
