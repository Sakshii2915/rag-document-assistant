import fitz  # PyMuPDF
import re
from pathlib import Path
from typing import List, Dict, Any
from backend.app.core.logging import logger


class PDFProcessingError(Exception):
    """Base exception for PDF processing errors."""
    pass


class PasswordProtectedPDFError(PDFProcessingError):
    """Raised when PDF is encrypted or password protected."""
    pass


class ScannedPDFError(PDFProcessingError):
    """Raised when PDF has no extractable text (e.g. scanned image)."""
    pass


class CorruptedPDFError(PDFProcessingError):
    """Raised when PDF file is corrupted or unreadable."""
    pass


class PDFService:
    @staticmethod
    def clean_text(text: str) -> str:
        """Cleans extracted text by normalizing whitespace, newlines and removing control characters."""
        if not text:
            return ""
        # Replace non-breaking spaces and tabs
        text = text.replace("\xa0", " ").replace("\t", " ")
        # Replace multiple consecutive newlines with double newline
        text = re.sub(r"\n\s*\n+", "\n\n", text)
        # Normalize multiple spaces into single space
        text = re.sub(r"[ ]{2,}", " ", text)
        return text.strip()

    @classmethod
    def extract_text_by_pages(cls, file_path: str | Path) -> List[Dict[str, Any]]:
        """
        Extracts text page-by-page from a PDF file using PyMuPDF.
        Preserves 1-indexed page numbers.
        
        Returns:
            List of dicts: [{"page_number": 1, "text": "...", "char_count": 120}]
        
        Raises:
            PasswordProtectedPDFError
            ScannedPDFError
            CorruptedPDFError
            PDFProcessingError
        """
        path = Path(file_path)
        if not path.exists():
            raise PDFProcessingError(f"File not found: {path}")

        try:
            doc = fitz.open(str(path))
        except Exception as e:
            logger.error(f"Failed to open PDF {path.name}: {e}")
            raise CorruptedPDFError(f"Corrupted or invalid PDF file: {e}")

        extracted_pages: List[Dict[str, Any]] = []
        total_text_length = 0

        try:
            if doc.is_encrypted or doc.needs_pass:
                raise PasswordProtectedPDFError("PDF is password-protected. Please upload an unprotected PDF.")

            total_pages = len(doc)
            if total_pages == 0:
                raise CorruptedPDFError("PDF contains 0 pages.")

            from backend.app.core.config import settings
            if total_pages > settings.MAX_PDF_PAGES:
                raise PDFProcessingError(
                    f"PDF has {total_pages} pages, exceeding maximum allowed limit of {settings.MAX_PDF_PAGES}."
                )

            for page_idx in range(total_pages):
                try:
                    page = doc.load_page(page_idx)
                    raw_text = page.get_text("text")
                    cleaned_text = cls.clean_text(raw_text)
                    page_num = page_idx + 1

                    extracted_pages.append({
                        "page_number": page_num,
                        "text": cleaned_text,
                        "char_count": len(cleaned_text),
                        "word_count": len(cleaned_text.split()) if cleaned_text else 0
                    })
                    total_text_length += len(cleaned_text)
                except Exception as e:
                    logger.warning(f"Error reading page {page_idx + 1} of {path.name}: {e}")
                    extracted_pages.append({
                        "page_number": page_idx + 1,
                        "text": "",
                        "char_count": 0,
                        "word_count": 0
                    })
        finally:
            doc.close()

        # Handle scanned PDFs where no extractable text exists
        if total_text_length == 0 or all(p["char_count"] < 10 for p in extracted_pages):
            raise ScannedPDFError(
                "Scanned PDF detected: No extractable text found in this document. "
                "OCR is not supported in the initial implementation."
            )

        logger.info(f"Successfully extracted {len(extracted_pages)} pages from {path.name} (total chars: {total_text_length})")
        return extracted_pages
