import os
import shutil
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
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.core.security import get_current_visitor_id, enforce_upload_rate_limit

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    chunk_size: Optional[int] = Form(None),
    chunk_overlap: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    visitor_id: str = Depends(enforce_upload_rate_limit),
):
    """
    Uploads and processes a PDF document:
    1. Validates format and size
    2. Extracts text page-by-page using PyMuPDF
    3. Handles corrupted, password-protected, or scanned PDFs
    4. Chunks text with metadata preservation
    5. Generates embeddings and stores in pgvector/PostgreSQL
    """
    # 1. Format validation
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only PDF files are supported."
        )

    # 2. Path security: prevent directory traversal
    clean_filename = Path(file.filename).name
    unique_filename = f"{uuid.uuid4().hex[:8]}_{clean_filename}"
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    destination_path = upload_dir / unique_filename

    # 3. Read and check file size
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    try:
        content = await file.read()
        file_size = len(content)

        if file_size == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty (0 bytes)."
            )

        if file_size > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB."
            )

        if not content.lstrip().startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid PDF header. File content does not appear to be a valid PDF document."
            )

        with open(destination_path, "wb") as f:
            f.write(content)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to save file {clean_filename}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {str(e)}")

    # 4. Create Document record in DB with 'processing' status
    doc_id = str(uuid.uuid4())
    doc = Document(
        id=doc_id,
        owner_id=visitor_id,
        filename=clean_filename,
        file_path=str(destination_path),
        file_size=file_size,
        processing_status="processing",
        total_chunks=0,
        total_pages=0
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # 5. Extract text, chunk, and embed
    try:
        pages = PDFService.extract_text_by_pages(destination_path)
        doc.total_pages = len(pages)

        # Chunk text
        chunker = ChunkingService(
            chunk_size=chunk_size or settings.DEFAULT_CHUNK_SIZE,
            chunk_overlap=chunk_overlap or settings.DEFAULT_CHUNK_OVERLAP
        )
        chunks_data = chunker.chunk_document_pages(pages)

        if not chunks_data:
            raise PDFProcessingError("No extractable chunks produced from PDF.")

        # Embeddings
        embedder = EmbeddingService()
        texts_to_embed = [c["chunk_text"] for c in chunks_data]
        embeddings = embedder.get_embeddings_batch(texts_to_embed)

        # Save chunks and embeddings
        for i, c_data in enumerate(chunks_data):
            chunk_id = str(uuid.uuid4())
            chunk_obj = DocumentChunk(
                id=chunk_id,
                document_id=doc.id,
                chunk_text=c_data["chunk_text"],
                page_number=c_data["page_number"],
                chunk_index=c_data["chunk_index"],
                chunk_metadata=c_data["chunk_metadata"]
            )
            db.add(chunk_obj)

            emb_obj = DocumentEmbedding(
                id=str(uuid.uuid4()),
                chunk_id=chunk_id,
                embedding=embeddings[i]
            )
            db.add(emb_obj)

        doc.total_chunks = len(chunks_data)
        doc.processing_status = "completed"
        db.commit()
        db.refresh(doc)

        logger.info(f"Document {doc.filename} successfully processed: {doc.total_chunks} chunks.")
        return DocumentUploadResponse(
            document=DocumentResponse.model_validate(doc),
            message=f"Document '{doc.filename}' processed successfully with {doc.total_chunks} chunks."
        )

    except PasswordProtectedPDFError as ppe:
        doc.processing_status = "failed"
        doc.error_message = str(ppe)
        db.commit()
        if destination_path.exists():
            destination_path.unlink()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ppe))

    except ScannedPDFError as spe:
        doc.processing_status = "failed"
        doc.error_message = str(spe)
        db.commit()
        if destination_path.exists():
            destination_path.unlink()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(spe))

    except (CorruptedPDFError, PDFProcessingError) as err:
        doc.processing_status = "failed"
        doc.error_message = str(err)
        db.commit()
        if destination_path.exists():
            destination_path.unlink()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))

    except Exception as ex:
        logger.error(f"Unexpected error processing document {doc.filename}: {ex}", exc_info=True)
        doc.processing_status = "failed"
        doc.error_message = f"Processing error: {str(ex)}"
        db.commit()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Processing failed: {str(ex)}")


@router.get("", response_model=List[DocumentResponse])
def list_documents(
    db: Session = Depends(get_db),
    visitor_id: str = Depends(get_current_visitor_id),
):
    """Lists uploaded documents owned by the current visitor."""
    docs = (
        db.query(Document)
        .filter(Document.owner_id == visitor_id)
        .order_by(Document.upload_timestamp.desc())
        .all()
    )
    return docs


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    visitor_id: str = Depends(get_current_visitor_id),
):
    """Retrieves detailed information for a single document owned by the current visitor."""
    doc = db.query(Document).filter(Document.id == document_id, Document.owner_id == visitor_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.delete("/{document_id}", status_code=status.HTTP_200_OK)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    visitor_id: str = Depends(get_current_visitor_id),
):
    """Deletes a document owned by the current visitor, its chunks, embeddings, and physical file."""
    doc = db.query(Document).filter(Document.id == document_id, Document.owner_id == visitor_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Remove file from disk
    file_path = Path(doc.file_path)
    if file_path.exists():
        try:
            file_path.unlink()
            logger.info(f"Deleted file {file_path}")
        except Exception as e:
            logger.warning(f"Could not delete physical file {file_path}: {e}")

    # Remove associated chunks and embeddings explicitly to ensure database engine parity
    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).all()
    for ch in chunks:
        db.query(DocumentEmbedding).filter(DocumentEmbedding.chunk_id == ch.id).delete()
    db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete()

    # Remove from DB
    db.delete(doc)
    db.commit()

    return {"success": True, "message": f"Document '{doc.filename}' deleted successfully"}
