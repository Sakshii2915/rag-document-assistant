from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class Citation(BaseModel):
    document_id: str
    document_name: str
    page_number: int
    chunk_index: int
    excerpt: str
    similarity_score: float


class AskQuestionRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000, description="The user query to search and answer")
    conversation_id: Optional[str] = Field(None, description="Existing conversation UUID, or empty to create new")
    document_ids: Optional[List[str]] = Field(None, description="Filter retrieval to specific documents. None searches all.")
    top_k: Optional[int] = Field(None, ge=1, le=20, description="Number of chunks to retrieve")
    similarity_threshold: Optional[float] = Field(None, ge=0.0, le=1.0, description="Similarity threshold for chunks")


class ChatMessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    sources: Optional[List[Citation]] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AskQuestionResponse(BaseModel):
    conversation_id: str
    user_message_id: str
    assistant_message_id: str
    answer: str
    sources: List[Citation] = []
    is_fallback: bool = False
    retrieved_chunks_count: int = 0


class ConversationCreate(BaseModel):
    title: Optional[str] = Field("New Conversation", max_length=255)


class ConversationResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class ConversationDetailResponse(ConversationResponse):
    messages: List[ChatMessageResponse] = []
