import pytest
from pathlib import Path
from backend.app.services.pdf_service import (
    PDFService,
    PasswordProtectedPDFError,
    ScannedPDFError,
    CorruptedPDFError,
    PDFProcessingError,
)


def test_extract_text_normal_pdf(sample_pdf_path):
    pages = PDFService.extract_text_by_pages(sample_pdf_path)
    assert len(pages) == 2
    assert pages[0]["page_number"] == 1
    assert "Artificial Intelligence in Healthcare" in pages[0]["text"]
    assert pages[0]["char_count"] > 50

    assert pages[1]["page_number"] == 2
    assert "Regulatory Compliance" in pages[1]["text"]
    assert pages[1]["char_count"] > 50


def test_scanned_pdf_detection(scanned_pdf_path):
    with pytest.raises(ScannedPDFError) as exc_info:
        PDFService.extract_text_by_pages(scanned_pdf_path)
    assert "Scanned PDF detected" in str(exc_info.value)
    assert "OCR is not supported" in str(exc_info.value)


def test_password_protected_pdf(password_pdf_path):
    with pytest.raises(PasswordProtectedPDFError) as exc_info:
        PDFService.extract_text_by_pages(password_pdf_path)
    assert "password-protected" in str(exc_info.value)


def test_corrupted_pdf(tmp_path):
    fake_pdf = tmp_path / "corrupted.pdf"
    fake_pdf.write_bytes(b"NOT A REAL PDF FILE HEADER 123456789")
    with pytest.raises(CorruptedPDFError):
        PDFService.extract_text_by_pages(fake_pdf)


def test_nonexistent_pdf():
    with pytest.raises(PDFProcessingError):
        PDFService.extract_text_by_pages("non_existent_file.pdf")
