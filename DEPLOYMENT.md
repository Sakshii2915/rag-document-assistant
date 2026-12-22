# RAG Document Assistant Deployment Guide

## Architecture
- **Frontend:** React 18 + Vite 5 static build (Vercel / Cloudflare Pages, or unprivileged Nginx container on port `8080` with `client_max_body_size 30M`).
- **Backend:** FastAPI + PyMuPDF + CPU-only PyTorch (`all-MiniLM-L6-v2`, 384d) + OpenAI SDK (non-root container on port `8000`). **Recommended minimum RAM: 1–2 GB** (single worker).
- **Database:** PostgreSQL 16 with **`pgvector`** extension (Neon / Supabase / Render Postgres).
- **Document Storage:** Persistent volume for Docker Compose/VPS, or S3/Cloudflare R2 for multi-deploy PaaS durability.

## Database Migrations
Run from repository root:
```bash
DATABASE_URL="postgresql://..." alembic -c backend/alembic.ini upgrade head
```
This applies `001_initial_schema` and `002_add_hnsw_index` (HNSW cosine index on `document_embeddings.embedding`).

## Required Production Environment Variables
See `.env.example`:
- `ENVIRONMENT=production`
- `DATABASE_URL=<postgres-pgvector-url>`
- `USE_SQLITE_FALLBACK=false`
- `OPENAI_API_KEY=<secret>`
- `MOCK_LLM_IF_NO_KEY=false`
- `ALLOW_FALLBACK_EMBEDDINGS=false`
- `CORS_ORIGINS=https://<your-frontend-domain>`
- `API_AUTH_TOKEN=<strong-token>`
- `VITE_API_URL=https://<your-backend-domain>/api`

## Start Commands
- **Docker Compose:** `cp .env.example .env && docker compose up --build -d`
- **Backend direct:** `PYTHONPATH=. uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers`

## Health Checks
- Liveness: `GET /api/live` (`200`)
- Readiness: `GET /api/health` (`200` when DB + `pgvector` ready; `503` otherwise)
