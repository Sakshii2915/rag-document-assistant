"""Phase 9B tests: Groq integration, database hardening, upload validation, and health endpoint."""

from unittest.mock import patch, MagicMock
import pytest

from backend.app.core.config import Settings
from backend.app.database.session import normalize_database_url, init_engine
from backend.app.services.llm_service import LLMService


def test_normalize_database_url_enforces_ssl_for_remote_hosts():
    url = normalize_database_url("postgres://user:pass@ep-demo.aws.neon.tech/rag_db")
    assert url.startswith("postgresql+psycopg2://")
    assert "sslmode=require" in url

    local = normalize_database_url("postgresql://postgres:postgres@localhost:5432/rag_db")
    assert local.startswith("postgresql+psycopg2://")
    assert "sslmode=" not in local


def test_strict_postgres_mode_rejects_sqlite_and_fails_loudly():
    with pytest.raises(RuntimeError, match="PostgreSQL DATABASE_URL is required"):
        init_engine("sqlite:///./storage/rag_app.db", use_sqlite_fallback=False, sqlite_fallback_url="sqlite:///./storage/rag_app.db")

    with patch("backend.app.database.session.create_engine", side_effect=RuntimeError("pg unreachable")):
        with pytest.raises(RuntimeError, match="strict PostgreSQL mode"):
            init_engine(
                "postgresql://user:pass@ep-demo.aws.neon.tech/rag_db",
                use_sqlite_fallback=False,
                sqlite_fallback_url="sqlite:///./storage/rag_app.db",
                is_production=True,
            )


def test_sqlite_pragma_listener_skips_non_sqlite_connections():
    from backend.app.database.session import set_sqlite_pragma

    class FakePostgresConn:
        __module__ = "psycopg2.extensions"

        def cursor(self):
            raise AssertionError("PRAGMA must not run on PostgreSQL connections")

    set_sqlite_pragma(FakePostgresConn(), None)


def test_cors_origins_env_parsing_and_upload_limit():
    cfg = Settings(_env_file=None, CORS_ORIGINS="https://rag-demo.vercel.app,http://localhost:5173")
    assert cfg.CORS_ORIGINS == ["https://rag-demo.vercel.app", "http://localhost:5173"]
    assert cfg.MAX_FILE_SIZE_MB == 10


def test_groq_llm_integration_and_prompt_boundary():
    groq_cfg = Settings(
        ENVIRONMENT="production",
        LLM_PROVIDER="groq",
        GROQ_API_KEY="gsk_test_mock_key_12345",
        GROQ_MODEL="openai/gpt-oss-20b",
        MOCK_LLM_IF_NO_KEY=True,
    )
    assert groq_cfg.effective_llm_provider == "groq"
    assert groq_cfg.effective_mock_fallback is False

    fake_choice = MagicMock()
    fake_choice.message.content = "Grounded answer [Doc: test.pdf, Page: 1]."
    fake_resp = MagicMock(choices=[fake_choice])
    fake_client = MagicMock()
    fake_client.chat.completions.create.return_value = fake_resp

    with patch("backend.app.services.llm_service.settings", groq_cfg), \
         patch("openai.OpenAI", return_value=fake_client) as mock_openai:
        svc = LLMService()
        assert svc.provider == "groq"
        assert svc.model == "openai/gpt-oss-20b"
        mock_openai.assert_called_once_with(
            api_key="gsk_test_mock_key_12345",
            base_url="https://api.groq.com/openai/v1",
        )
        answer, is_fallback = svc.generate_answer(
            question="What does the doc say?",
            context="Doc excerpt",
            retrieved_chunks=[{"document_name": "test.pdf", "page_number": 1, "chunk_text": "Doc excerpt", "similarity_score": 0.9}],
        )
        assert is_fallback is False
        assert "Grounded answer" in answer
        sent_messages = fake_client.chat.completions.create.call_args.kwargs["messages"]
        assert "<UNTRUSTED_DOCUMENT_CONTEXT>" in sent_messages[-1]["content"]


def test_missing_groq_credentials_fail_clearly_without_mock():
    bad_cfg = Settings(ENVIRONMENT="production", LLM_PROVIDER="groq", GROQ_API_KEY=None, MOCK_LLM_IF_NO_KEY=True)
    with patch("backend.app.services.llm_service.settings", bad_cfg):
        svc = LLMService()
        with pytest.raises(ValueError, match="GROQ_API_KEY is not configured"):
            svc.generate_answer(
                question="Test?",
                context="Some context",
                retrieved_chunks=[{"document_name": "a.pdf", "page_number": 1, "chunk_text": "Some context", "similarity_score": 0.8}],
            )


def test_upload_rejects_invalid_pdf_header_and_oversized_file(client):
    from backend.app.api import documents as docs_mod

    # Invalid PDF magic header disguised as .pdf
    resp = client.post(
        "/api/documents/upload",
        files={"file": ("fake.pdf", b"NOT_A_PDF_HEADER", "application/pdf")},
    )
    assert resp.status_code == 400
    assert "Invalid PDF header" in resp.json()["detail"]

    # Oversized > 10 MB (isolated from local .env override)
    oversized = b"%PDF-1.4\n" + (b"0" * (10 * 1024 * 1024 + 64))
    with patch.object(docs_mod.settings, "MAX_FILE_SIZE_MB", 10):
        resp_big = client.post(
            "/api/documents/upload",
            files={"file": ("big.pdf", oversized, "application/pdf")},
        )
    assert resp_big.status_code == 400
    assert "10MB" in resp_big.json()["detail"]


def test_health_endpoint_reports_non_sensitive_llm_metadata(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert "provider" in data["llm"]
    assert "groq_configured" in data["llm"]
    assert "gsk_" not in str(data)
