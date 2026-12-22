"""
Benchmark script: local all-MiniLM-L6-v2 vs OpenAI text-embedding-3-small.
Measures REAL RSS memory delta, load latency, encoding latency, and Top-1/MRR retrieval accuracy
on a SMALL 5-DOCUMENT SYNTHETIC SMOKE CORPUS (NOT representative of general production retrieval accuracy).
Never fabricates measurements.

Usage:
    python backend/scripts/evaluate_embeddings.py
"""

import json
import os
import time
import numpy as np

CORPUS = [
    ("doc_auth", "JWT access tokens expire after 15 minutes and are refreshed via HttpOnly cookies."),
    ("doc_db", "PostgreSQL pgvector uses HNSW cosine indexes for approximate nearest-neighbor retrieval."),
    ("doc_sec", "SQLGlot AST validation blocks DDL statements, CTE shadowing, and unauthorized tables."),
    ("doc_pdf", "PyMuPDF extracts text page by page while rejecting password-protected or scanned PDFs."),
    ("doc_rate", "Per-IP sliding-window rate limiting caps public demo requests per minute and per day."),
]

QUERIES = [
    ("How long are JWT tokens valid?", "doc_auth"),
    ("Which index speeds up vector cosine search?", "doc_db"),
    ("How are destructive SQL statements blocked?", "doc_sec"),
    ("What library parses PDF pages?", "doc_pdf"),
    ("How are API costs capped on public demos?", "doc_rate"),
]


def _rss_mb() -> float | None:
    try:
        import psutil
        return round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 1)
    except Exception:
        return None


def _score(doc_vecs: np.ndarray, doc_ids: list[str], q_vecs: np.ndarray, targets: list[str]) -> dict:
    doc_norm = doc_vecs / np.linalg.norm(doc_vecs, axis=1, keepdims=True)
    q_norm = q_vecs / np.linalg.norm(q_vecs, axis=1, keepdims=True)
    sims = q_norm @ doc_norm.T
    top1 = 0
    rr_sum = 0.0
    for i, target in enumerate(targets):
        ranked = [doc_ids[j] for j in np.argsort(-sims[i])]
        if ranked[0] == target:
            top1 += 1
        rr_sum += 1.0 / (ranked.index(target) + 1)
    return {"top1_accuracy": round(top1 / len(targets), 3), "mrr": round(rr_sum / len(targets), 3)}


def bench_local() -> dict:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        return {"available": False, "reason": f"Missing package: {exc}"}

    rss_before = _rss_mb()
    t0 = time.perf_counter()
    model = SentenceTransformer("all-MiniLM-L6-v2")
    load_s = round(time.perf_counter() - t0, 3)
    rss_after = _rss_mb()

    t1 = time.perf_counter()
    doc_vecs = np.asarray(model.encode([t for _, t in CORPUS], normalize_embeddings=True), dtype=np.float32)
    q_vecs = np.asarray(model.encode([q for q, _ in QUERIES], normalize_embeddings=True), dtype=np.float32)
    encode_ms = round((time.perf_counter() - t1) * 1000, 2)

    return {
        "available": True,
        "dimension": int(doc_vecs.shape[1]),
        "load_seconds": load_s,
        "encode_ms_total_10_texts": encode_ms,
        "rss_before_mb": rss_before,
        "rss_after_mb": rss_after,
        "rss_delta_mb": round(rss_after - rss_before, 1) if (rss_before and rss_after) else None,
        "cost_per_1m_tokens_usd": 0.0,
        **_score(doc_vecs, [i for i, _ in CORPUS], q_vecs, [t for _, t in QUERIES]),
    }


def bench_openai() -> dict:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        return {"available": False, "reason": "OPENAI_API_KEY not set in environment"}
    from openai import OpenAI
    client = OpenAI(api_key=api_key, timeout=30)
    rss_before = _rss_mb()
    t0 = time.perf_counter()
    doc_resp = client.embeddings.create(model="text-embedding-3-small", input=[t for _, t in CORPUS])
    q_resp = client.embeddings.create(model="text-embedding-3-small", input=[q for q, _ in QUERIES])
    encode_ms = round((time.perf_counter() - t0) * 1000, 2)
    rss_after = _rss_mb()
    doc_vecs = np.asarray([d.embedding for d in doc_resp.data], dtype=np.float32)
    q_vecs = np.asarray([d.embedding for d in q_resp.data], dtype=np.float32)
    return {
        "available": True,
        "dimension": int(doc_vecs.shape[1]),
        "load_seconds": 0.0,
        "encode_ms_total_10_texts": encode_ms,
        "rss_before_mb": rss_before,
        "rss_after_mb": rss_after,
        "rss_delta_mb": round(rss_after - rss_before, 1) if (rss_before and rss_after) else None,
        **_score(doc_vecs, [i for i, _ in CORPUS], q_vecs, [t for _, t in QUERIES]),
    }


if __name__ == "__main__":
    print(json.dumps({"all-MiniLM-L6-v2": bench_local(), "text-embedding-3-small": bench_openai()}, indent=2))
