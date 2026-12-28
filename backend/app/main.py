from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from backend.app.core.config import settings
from backend.app.core.logging import setup_logging, logger
from backend.app.core.security import (
    get_current_visitor_id,
    issue_visitor_session,
    sign_visitor_id,
    validate_production_session_secret,
)
from backend.app.database.session import init_db, engine, is_sqlite_fallback
from backend.app.api.documents import router as documents_router
from backend.app.api.conversations import router as conversations_router
from backend.app.api.chat import router as chat_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    setup_logging()
    logger.info("Starting up RAG-Based Document Assistant...")
    validate_production_session_secret()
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
            "provider": settings.effective_llm_provider,
            "model": settings.GROQ_MODEL if settings.effective_llm_provider == "groq" else settings.OPENAI_MODEL,
            "configured": settings.is_llm_configured,
            "openai_configured": settings.is_openai_configured,
            "groq_configured": settings.is_groq_configured,
            "mock_fallback_enabled": settings.effective_mock_fallback,
        },
        "embeddings": {
            "model": settings.EMBEDDING_MODEL,
            "dimension": settings.EMBEDDING_DIMENSION
        }
    }


# Session Initialization (returns signed opaque visitor token without exposing secrets)
@app.get(f"{settings.API_V1_STR}/session", tags=["Session"])
def get_or_create_session(request: Request, response: Response):
    """Issue or validate an isolated visitor session token."""
    try:
        visitor_id = get_current_visitor_id(request, response)
        return {"session_token": sign_visitor_id(visitor_id)}
    except HTTPException:
        _, token = issue_visitor_session(response)
        return {"session_token": token}


# Include API Routers
app.include_router(documents_router, prefix=settings.API_V1_STR)
app.include_router(conversations_router, prefix=settings.API_V1_STR)
app.include_router(chat_router, prefix=settings.API_V1_STR)
