"""Phase 9B.1 tests: visitor session isolation, cross-user access rejection, and rate limits."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.core import security
from backend.app.database.session import get_db
from backend.app.main import app


def _get_headers(client):
    resp = client.get("/api/session")
    assert resp.status_code == 200
    token = resp.json()["session_token"]
    return {"X-Session-Token": token}


def test_two_visitors_isolated_documents_conversations_and_rag(db_session, sample_pdf_path):
    security.rate_limiter.reset()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        client_a = TestClient(app)
        client_b = TestClient(app)
        headers_a = _get_headers(client_a)
        headers_b = _get_headers(client_b)
        assert headers_a["X-Session-Token"] != headers_b["X-Session-Token"]

        # Visitor A uploads a PDF
        with open(sample_pdf_path, "rb") as f:
            up_a = client_a.post(
                "/api/documents/upload",
                headers=headers_a,
                files={"file": ("visitor_a.pdf", f, "application/pdf")},
            )
        assert up_a.status_code == 201
        doc_a_id = up_a.json()["document"]["id"]

        # Visitor A asks a question (creates conversation + retrieves chunks from Visitor A's PDF)
        ask_a = client_a.post(
            "/api/chat/ask",
            headers=headers_a,
            json={"question": "What does the clinical AI document say about diabetic retinopathy?"},
        )
        assert ask_a.status_code == 200
        ask_a_data = ask_a.json()
        assert ask_a_data["retrieved_chunks_count"] > 0
        conv_a_id = ask_a_data["conversation_id"]

        # Visitor B sees zero documents and zero conversations
        assert client_b.get("/api/documents", headers=headers_b).json() == []
        assert client_b.get("/api/conversations", headers=headers_b).json() == []

        # Cross-user document access & deletion rejected with 404
        assert client_b.get(f"/api/documents/{doc_a_id}", headers=headers_b).status_code == 404
        assert client_b.delete(f"/api/documents/{doc_a_id}", headers=headers_b).status_code == 404
        # Visitor A still owns their document
        assert client_a.get(f"/api/documents/{doc_a_id}", headers=headers_a).status_code == 200

        # Cross-user conversation access & deletion rejected with 404
        assert client_b.get(f"/api/conversations/{conv_a_id}/messages", headers=headers_b).status_code == 404
        assert client_b.delete(f"/api/conversations/{conv_a_id}", headers=headers_b).status_code == 404

        # Cross-user chat targeting Visitor A's doc or conversation rejected
        assert client_b.post(
            "/api/chat/ask",
            headers=headers_b,
            json={"question": "Summarize", "document_ids": [doc_a_id]},
        ).status_code == 404
        assert client_b.post(
            "/api/chat/ask",
            headers=headers_b,
            json={"question": "Follow up", "conversation_id": conv_a_id},
        ).status_code == 404

        # Visitor B asking without document_ids must NOT retrieve Visitor A's chunks
        ask_b = client_b.post(
            "/api/chat/ask",
            headers=headers_b,
            json={"question": "diabetic retinopathy"},
        )
        assert ask_b.status_code == 200
        assert ask_b.json()["retrieved_chunks_count"] == 0
    finally:
        app.dependency_overrides.clear()


def test_tampered_session_token_rejected_with_401(client):
    resp = client.get("/api/documents", headers={"X-Session-Token": "forged-id.9999999999.deadbeef"})
    assert resp.status_code == 401


def test_expired_session_token_rejected_with_401(client):
    import time
    expired_token = security.sign_visitor_id("visitor-123", expires_at=int(time.time()) - 10)
    resp = client.get("/api/documents", headers={"X-Session-Token": expired_token})
    assert resp.status_code == 401


def test_production_session_secret_required_and_min_length():
    import pytest
    from backend.app.core.config import Settings

    missing_cfg = Settings(_env_file=None, ENVIRONMENT="production", SESSION_SECRET=None)
    with patch.object(security, "settings", missing_cfg):
        with pytest.raises(RuntimeError, match="SESSION_SECRET must be set"):
            security.validate_production_session_secret()

    short_cfg = Settings(_env_file=None, ENVIRONMENT="production", SESSION_SECRET="too-short")
    with patch.object(security, "settings", short_cfg):
        with pytest.raises(RuntimeError, match="at least 32 characters"):
            security.validate_production_session_secret()

    valid_cfg = Settings(_env_file=None, ENVIRONMENT="production", SESSION_SECRET="a" * 32)
    with patch.object(security, "settings", valid_cfg):
        assert security.validate_production_session_secret() == "a" * 32


def test_upload_and_chat_rate_limits(client, sample_pdf_path):
    security.rate_limiter.reset()
    headers = _get_headers(client)

    with patch.object(security.settings, "RATE_LIMIT_UPLOADS_PER_HOUR", 2):
        for idx in range(2):
            with open(sample_pdf_path, "rb") as f:
                r = client.post(
                    "/api/documents/upload",
                    headers=headers,
                    files={"file": (f"doc_{idx}.pdf", f, "application/pdf")},
                )
                assert r.status_code == 201
        with open(sample_pdf_path, "rb") as f:
            r_limited = client.post(
                "/api/documents/upload",
                headers=headers,
                files={"file": ("doc_3.pdf", f, "application/pdf")},
            )
        assert r_limited.status_code == 429
        assert "Retry-After" in r_limited.headers

    with patch.object(security.settings, "RATE_LIMIT_CHAT_PER_MINUTE", 2):
        for _ in range(2):
            r = client.post("/api/chat/ask", headers=headers, json={"question": "Hello?"})
            assert r.status_code == 200
        r_chat_limited = client.post("/api/chat/ask", headers=headers, json={"question": "Again?"})
        assert r_chat_limited.status_code == 429
        assert "Retry-After" in r_chat_limited.headers

        # Independent visitor retains separate rate limit
        client_b = TestClient(app)
        headers_b = _get_headers(client_b)
        r_b = client_b.post("/api/chat/ask", headers=headers_b, json={"question": "Visitor B?"})
        assert r_b.status_code == 200
