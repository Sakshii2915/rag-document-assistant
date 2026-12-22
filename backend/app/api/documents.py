import uuid
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.models.document import Document, DocumentChunk, DocumentEmbedding
from backend.app.schemas.document import (
    DocumentResponse,
    DocumentDetailResponse,
    DocumentUploadResponse,
)
from backend.app.services.pdf_service import (
    PDFService,
    PasswordProtectedPDFError,
    ScannedPDFError,
    CorruptedPDFError,
    PDFProcessingError,
)
from backend.app.services.chunking_service import ChunkingService
from backend.app.services.embedding_service import EmbeddingService
from backend.app.utils.helpers import sanitize_filename
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.core.security import require_api_auth, require_writable_mode, enforce_rate_limit

router = APIRouter(prefix="/documents", tags=["Documents"])

_CHUNK_READ_SIZE = 1024 * 1024  # 1 MB streaming read


def _safe_resolve_inside(base_dir: Path, target: Path) -> Path:
    base_resolved = base_dir.resolve()
    target_resolved = target.resolve()
    if not target_resolved.is_relative_to(base_resolved):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid file path.")
    return target_resolved


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_writable_mode), Depends(require_api_auth), Depends(enforce_rate_limit)],
)
async def upload_document(
    file: UploadFile = File(...),
    chunk_size: Optional[int] = Form(None),
    chunk_overlap: Optional[int] = Form(None),
    db: Session = Depends(get_db),
):
    """Validates, stores, extracts, chunks, embeds, and indexes a PDF document."""
    raw_name = (file.filename or "").replace("\\", "/")
    if not raw_name or not raw_name.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only PDF files are supported.",
        )

    eff_chunk_size = settings.DEFAULT_CHUNK_SIZE if chunk_size is None else chunk_size
    eff_chunk_overlap = settings.DEFAULT_CHUNK_OVERLAP if chunk_overlap is None else chunk_overlap
    if eff_chunk_size < 100 or eff_chunk_size > 4000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="chunk_size must be between 100 and 4000 characters.",
        )
    if eff_chunk_overlap < 0 or eff_chunk_overlap >= eff_chunk_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="chunk_overlap must be >= 0 and strictly less than chunk_size.",
        )

    clean_filename = sanitize_filename(Path(raw_name).name)
    if not clean_filename.lower().endswith(".pdf"):
        clean_filename = f"{clean_filename}.pdf"
    unique_filename = f"{uuid.uuid4().hex[:12]}_{clean_filename}"
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    destination_path = _safe_resolve_inside(upload_dir, upload_dir / unique_filename)

    # Stream upload to disk while enforcing size cap and verifying PDF magic bytes
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    file_size = 0
    header_checked = False
    try:
        with open(destination_path, "wb") as out:
            while True:
                chunk = await file.read(_CHUNK_READ_SIZE)
                if not chunk:
                    break
                if not header_checked:
                    if not chunk.startswith(b"%PDF-"):
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Invalid PDF signature. File content must be a valid PDF document.",
                        )
                    header_checked = True
                file_size += len(chunk)
                if file_size > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB.",
                    )
                out.write(chunk)

        if file_size == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty (0 bytes).",
            )
    except HTTPException:
        if destination_path.exists():
            destination_path.unlink(missing_ok=True)
        raise
    except Exception as e:
        if destination_path.exists():
            destination_path.unlink(missing_ok=True)
        logger.error(f"Failed to save upload {clean_filename}: {e}")
        raise HTTPException(status_code=500, detail="Failed to save uploaded file.")

    doc = Document(
        id=str(uuid.uuid4()),
        filename=clean_filename,
        file_path=str(destination_path),
        file_size=file_size,
        processing_status="processing",
        total_chunks=0,
        total_pages=0,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    try:
        pages = PDFService.extract_text_by_pages(destination_path)
        doc.total_pages = len(pages)

        chunker = ChunkingService(chunk_size=eff_chunk_size, chunk_overlap=eff_chunk_overlap)
        chunks_data = chunker.chunk_document_pages(pages)
        if not chunks_data:
            raise PDFProcessingError("No extractable chunks produced from PDF.")

        embedder = EmbeddingService()
        embeddings = embedder.get_embeddings_batch([c["chunk_text"] for c in chunks_data])

        for i, c_data in enumerate(chunks_data):
            chunk_id = str(uuid.uuid4())
            db.add(
                DocumentChunk(
                    id=chunk_id,
                    document_id=doc.id,
                    chunk_text=c_data["chunk_text"],
                    page_number=c_data["page_number"],
                    chunk_index=c_data["chunk_index"],
                    chunk_metadata=c_data["chunk_metadata"],
                )
            )
            db.add(
                DocumentEmbedding(
                    id=str(uuid.uuid4()),
                    chunk_id=chunk_id,
                    embedding=embeddings[i],
                )
            )

        doc.total_chunks = len(chunks_data)
        doc.processing_status = "completed"
        db.commit()
        db.refresh(doc)

        logger.info(f"Document {doc.filename} processed: {doc.total_chunks} chunks.")
        return DocumentUploadResponse(
            document=DocumentResponse.model_validate(doc),
            message=f"Document '{doc.filename}' processed successfully with {doc.total_chunks} chunks.",
        )

    except (PasswordProtectedPDFError, ScannedPDFError, CorruptedPDFError, PDFProcessingError) as err:
        doc.processing_status = "failed"
        doc.error_message = str(err)
        db.commit()
        destination_path.unlink(missing_ok=True)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))

    except Exception as ex:
        logger.error(f"Unexpected error processing document {doc.filename}: {ex}", exc_info=True)
        db.rollback()
        try:
            doc.processing_status = "failed"
            doc.error_message = "Internal processing error."
            db.commit()
        except Exception:
            db.rollback()
        destination_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Document processing failed. Please try again later.",
        )


@router.get("", response_model=List[DocumentResponse])
def list_documents(db: Session = Depends(get_db)):
    return db.query(Document).order_by(Document.upload_timestamp.desc()).all()


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_writable_mode), Depends(require_api_auth)],
)
def delete_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    upload_dir = Path(settings.UPLOAD_DIR)
    filename = doc.filename
    stored_path = doc.file_path

    # Delete DB records first so a failed commit never orphans a missing file
    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).all()
    for ch in chunks:
        db.query(DocumentEmbedding).filter(DocumentEmbedding.chunk_id == ch.id).delete()
    db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete()
    db.delete(doc)
    db.commit()

    # Best-effort validated disk cleanup after commit
    if stored_path:
        try:
            file_path = _safe_resolve_inside(upload_dir, Path(stored_path))
            if file_path.exists():
                file_path.unlink()
                logger.info(f"Deleted file {file_path.name}")
        except HTTPException:
            logger.warning(f"Skipped deleting path outside UPLOAD_DIR for doc {document_id}")
        except Exception as e:
            logger.warning(f"Could not delete physical file for doc {document_id}: {e}")

    return {"success": True, "message": f"Document '{filename}' deleted successfully"}
