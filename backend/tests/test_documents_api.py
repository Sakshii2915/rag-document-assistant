import io
import pytest
from backend.app.models.document import Document, DocumentChunk, DocumentEmbedding


def test_upload_valid_pdf(client, sample_pdf_path):
    with open(sample_pdf_path, "rb") as f:
        response = client.post(
            "/api/documents/upload",
            files={"file": ("medical_ai.pdf", f, "application/pdf")}
        )
    assert response.status_code == 201
    data = response.json()
    assert "document" in data
    doc = data["document"]
    assert doc["filename"] == "medical_ai.pdf"
    assert doc["processing_status"] == "completed"
    assert doc["total_chunks"] >= 2
    assert doc["total_pages"] == 2


def test_upload_non_pdf_rejected(client):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", io.BytesIO(b"Hello world"), "text/plain")}
    )
    assert response.status_code == 400
    assert "Only PDF files are supported" in response.json()["detail"]


def test_upload_empty_file_rejected(client):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("empty.pdf", io.BytesIO(b""), "application/pdf")}
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_upload_scanned_pdf_error(client, scanned_pdf_path):
    with open(scanned_pdf_path, "rb") as f:
        response = client.post(
            "/api/documents/upload",
            files={"file": ("scan.pdf", f, "application/pdf")}
        )
    assert response.status_code == 400
    assert "Scanned PDF detected" in response.json()["detail"]
    assert "OCR is not supported" in response.json()["detail"]


def test_upload_password_protected_pdf_error(client, password_pdf_path):
    with open(password_pdf_path, "rb") as f:
        response = client.post(
            "/api/documents/upload",
            files={"file": ("protected.pdf", f, "application/pdf")}
        )
    assert response.status_code == 400
    assert "password-protected" in response.json()["detail"]


def test_list_and_delete_document(client, sample_pdf_path, db_session):
    # Upload first
    with open(sample_pdf_path, "rb") as f:
        res = client.post(
            "/api/documents/upload",
            files={"file": ("test_delete.pdf", f, "application/pdf")}
        )
    assert res.status_code == 201
    doc_id = res.json()["document"]["id"]

    # List documents
    list_res = client.get("/api/documents")
    assert list_res.status_code == 200
    docs = list_res.json()
    assert any(d["id"] == doc_id for d in docs)

    # Get single document
    get_res = client.get(f"/api/documents/{doc_id}")
    assert get_res.status_code == 200
    assert get_res.json()["id"] == doc_id
    assert len(get_res.json()["chunks"]) > 0

    # Delete document
    del_res = client.delete(f"/api/documents/{doc_id}")
    assert del_res.status_code == 200
    assert del_res.json()["success"] is True

    # Verify cascades in DB: chunks and embeddings are gone
    remaining_chunks = db_session.query(DocumentChunk).filter(DocumentChunk.document_id == doc_id).all()
    assert len(remaining_chunks) == 0

    # Verify 404 on get
    assert client.get(f"/api/documents/{doc_id}").status_code == 404
