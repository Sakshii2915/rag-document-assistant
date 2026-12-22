import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from backend.app.core.config import settings
from backend.app.core.logging import setup_logging, logger, request_id_ctx
from backend.app.database.session import init_db, engine, is_sqlite_fallback
from backend.app.api.documents import router as documents_router
from backend.app.api.conversations import router as conversations_router
from backend.app.api.chat import router as chat_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info("Starting up RAG-Based Document Assistant (env=%s)...", settings.ENVIRONMENT)
    init_db()
    yield
    engine.dispose()
    logger.info("Shutting down RAG-Based Document Assistant (DB engine disposed).")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="RAG Document Assistant with PDF chunking, sentence embeddings, and pgvector similarity search.",
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
    lifespan=lifespan,
)

# Strict CORS configuration (never pair '*' with allow_credentials=True)
origins = settings.CORS_ORIGINS if isinstance(settings.CORS_ORIGINS, list) else []
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials="*" not in origins,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Request-ID"],
)


@app.middleware("http")
async def request_context_and_security_headers(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    token = request_id_ctx.set(req_id)
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
    finally:
        request_id_ctx.reset(token)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred. Please check server logs."},
    )


@app.get(f"{settings.API_V1_STR}/live", tags=["Health"], include_in_schema=False)
def liveness_check():
    return {"status": "alive", "version": settings.VERSION}


@app.get(f"{settings.API_V1_STR}/health", tags=["Health"])
def health_check(response: Response):
    db_healthy = False
    pgvector_ready = False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            db_healthy = True
            if not is_sqlite_fallback:
                res = conn.execute(text("SELECT extname FROM pg_extension WHERE extname = 'vector'")).fetchone()
                pgvector_ready = bool(res)
    except Exception as e:
        logger.error(f"Health check DB failure: {e}")

    overall_ok = db_healthy and (is_sqlite_fallback or pgvector_ready)
    if not overall_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": "healthy" if overall_ok else "unhealthy",
        "version": settings.VERSION,
        "database": {
            "status": "connected" if db_healthy else "disconnected",
            "engine": "sqlite" if is_sqlite_fallback else "postgresql",
            "pgvector_ready": pgvector_ready,
        },
        "llm": {
            "model": settings.OPENAI_MODEL,
            "openai_configured": bool(settings.OPENAI_API_KEY and not settings.OPENAI_API_KEY.startswith("your-")),
        },
        "embeddings": {
            "model": settings.EMBEDDING_MODEL,
            "dimension": settings.EMBEDDING_DIMENSION,
        },
    }


app.include_router(documents_router, prefix=settings.API_V1_STR)
app.include_router(conversations_router, prefix=settings.API_V1_STR)
app.include_router(chat_router, prefix=settings.API_V1_STR)
