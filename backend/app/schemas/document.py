from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class DocumentBase(BaseModel):
    filename: str
    file_size: int


class DocumentResponse(DocumentBase):
    id: str
    upload_timestamp: datetime
    processing_status: str
    total_chunks: int
    total_pages: int
    error_message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class DocumentChunkResponse(BaseModel):
    id: str
    document_id: str
    chunk_index: int
    page_number: int
    chunk_text: str
    chunk_metadata: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


class DocumentDetailResponse(DocumentResponse):
    chunks: List[DocumentChunkResponse] = []


class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    message: str
