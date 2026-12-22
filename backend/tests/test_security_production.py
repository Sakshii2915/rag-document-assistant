import io
from pathlib import Path
import pytest
from fastapi import HTTPException
from backend.app.api.documents import _safe_resolve_inside
from backend.app.core.config import Settings, settings
from backend.app.core.security import reset_rate_limits
from backend.app.services.embedding_service import EmbeddingService
from backend.app.services.llm_service import LLMService


def test_path_traversal_rejected(tmp_path: Path):
    base = tmp_path / "uploads"
    base.mkdir()
    outside = tmp_path / "secret.pdf"
    with pytest.raises(HTTPException) as exc:
        _safe_resolve_inside(base, outside)
    assert exc.value.status_code == 400


def test_valid_upload_path_allowed(tmp_path: Path):
    base = tmp_path / "uploads"
    base.mkdir()
    target = base / "doc.pdf"
    assert _safe_resolve_inside(base, target) == target.resolve()


def test_cors_origins_parses_csv_and_json():
    s1 = Settings(CORS_ORIGINS="https://a.com, https://b.com")
    assert s1.CORS_ORIGINS == ["https://a.com", "https://b.com"]
    s2 = Settings(CORS_ORIGINS='["https://c.com"]')
    assert s2.CORS_ORIGINS == ["https://c.com"]


def test_production_flag():
    s = Settings(ENVIRONMENT="production")
    assert s.is_production is True


def test_fake_pdf_magic_bytes_rejected(client, monkeypatch):
    monkeypatch.setattr(settings, "READ_ONLY_DEMO_MODE", False)
    monkeypatch.setattr(settings, "API_AUTH_TOKEN", "")
    fake = io.BytesIO(b"NOT_A_REAL_PDF_CONTENT")
    resp = client.post(
        "/api/documents/upload",
        files={"file": ("spoofed.pdf", fake, "application/pdf")},
    )
    assert resp.status_code == 400
    assert "signature" in resp.json()["detail"].lower()


def test_invalid_chunk_overlap_rejected(client, monkeypatch):
    monkeypatch.setattr(settings, "READ_ONLY_DEMO_MODE", False)
    fake = io.BytesIO(b"%PDF-1.4\nfake")
    resp = client.post(
        "/api/documents/upload",
        files={"file": ("bad_params.pdf", fake, "application/pdf")},
        data={"chunk_size": "200", "chunk_overlap": "250"},
    )
    assert resp.status_code == 400


def test_readonly_demo_mode_blocks_mutations(client, monkeypatch):
    monkeypatch.setattr(settings, "READ_ONLY_DEMO_MODE", True)
    fake = io.BytesIO(b"%PDF-1.4\nfake")
    assert client.post("/api/documents/upload", files={"file": ("a.pdf", fake, "application/pdf")}).status_code == 403
    assert client.delete("/api/documents/abc").status_code == 403
    assert client.post("/api/conversations", json={"title": "Test"}).status_code == 403
    assert client.delete("/api/conversations/abc").status_code == 403


def test_api_auth_token_enforced(client, monkeypatch):
    monkeypatch.setattr(settings, "READ_ONLY_DEMO_MODE", False)
    monkeypatch.setattr(settings, "API_AUTH_TOKEN", "rag-secret")
    assert client.delete("/api/documents/missing").status_code == 401
    assert client.delete("/api/documents/missing", headers={"X-API-Key": "rag-secret"}).status_code == 404


def test_production_disables_silent_embedding_and_llm_fallbacks(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "ALLOW_FALLBACK_EMBEDDINGS", False)
    monkeypatch.setattr(settings, "MOCK_LLM_IF_NO_KEY", False)
    emb = EmbeddingService()
    assert emb._allow_fallback() is False
    llm = LLMService(api_key="")
    assert llm._allow_mock() is False


def test_security_headers_and_liveness(client):
    reset_rate_limits()
    resp = client.get("/api/live")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("X-Request-ID")
