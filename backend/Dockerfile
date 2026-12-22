# Multi-stage Production Dockerfile for RAG Document Assistant Backend (CPU-only PyTorch)
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /install
COPY backend/requirements.txt .
# Install CPU-only PyTorch first to avoid downloading multi-GB CUDA wheels
RUN pip install --no-cache-dir --prefix=/install/pkgs \
    --index-url https://download.pytorch.org/whl/cpu \
    torch && \
    pip install --no-cache-dir --prefix=/install/pkgs -r requirements.txt

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && addgroup --system appgroup \
    && adduser --system --ingroup appgroup --home /app appuser

COPY --from=builder /install/pkgs /usr/local
COPY backend/ /app/backend/
RUN mkdir -p /app/storage/uploads /app/.cache/huggingface && chown -R appuser:appgroup /app

USER appuser
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips=*"]
