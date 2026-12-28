import uuid
from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.models.chat import Conversation, ChatMessage
from backend.app.models.document import Document
from backend.app.schemas.chat import (
    AskQuestionRequest,
    AskQuestionResponse,
    Citation,
)
from backend.app.services.retrieval_service import RetrievalService
from backend.app.services.llm_service import LLMService
from backend.app.core.logging import logger
from backend.app.core.security import enforce_chat_rate_limit

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/ask", response_model=AskQuestionResponse)
def ask_question(
    request: AskQuestionRequest,
    db: Session = Depends(get_db),
    visitor_id: str = Depends(enforce_chat_rate_limit),
):
    """
    RAG Pipeline Endpoint:
    1. Validates query, visitor session, and conversation/document ownership
    2. Persists user question
    3. Retrieves top-k relevant document chunks owned by the visitor
    4. Formats grounded context
    5. Calls OpenAI/Groq LLM (or dev mock fallback)
    6. Persists assistant answer with citations
    7. Returns complete response
    """
    question_text = request.question.strip()
    if not question_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty."
        )

    # 1. Resolve or create Conversation owned by visitor
    if request.conversation_id:
        conv = db.query(Conversation).filter(
            Conversation.id == request.conversation_id,
            Conversation.owner_id == visitor_id,
        ).first()
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Conversation '{request.conversation_id}' not found."
            )
    else:
        # Generate title from first question
        title = question_text[:45] + "..." if len(question_text) > 45 else question_text
        conv = Conversation(
            id=str(uuid.uuid4()),
            owner_id=visitor_id,
            title=title
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    # 1b. Scope retrieval strictly to documents owned by the current visitor
    owned_doc_ids = [
        row[0]
        for row in db.query(Document.id).filter(Document.owner_id == visitor_id).all()
    ]
    if request.document_ids:
        owned_set = set(owned_doc_ids)
        unauthorized = [doc_id for doc_id in request.document_ids if doc_id not in owned_set]
        if unauthorized:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="One or more requested documents were not found."
            )
        scoped_doc_ids = list(request.document_ids)
    else:
        scoped_doc_ids = owned_doc_ids

    # 2. Persist User Message
    user_msg_id = str(uuid.uuid4())
    user_msg = ChatMessage(
        id=user_msg_id,
        conversation_id=conv.id,
        role="user",
        content=question_text,
        sources=[]
    )
    db.add(user_msg)
    db.commit()

    # 3. Retrieve relevant chunks & citations
    retrieval_service = RetrievalService(db)
    retrieved_chunks, citations = retrieval_service.retrieve(
        query=question_text,
        top_k=request.top_k,
        similarity_threshold=request.similarity_threshold,
        document_ids=scoped_doc_ids
    )

    # 4. Construct context for LLM
    context = retrieval_service.construct_context(retrieved_chunks)

    # 5. Fetch past conversation history (for follow-ups)
    recent_messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.id, ChatMessage.id != user_msg_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(6)
        .all()
    )
    # Reverse to chronological order
    recent_history = [{"role": m.role, "content": m.content} for m in reversed(recent_messages)]

    # 6. Generate answer via LLM
    llm_service = LLMService()
    try:
        answer_text, is_fallback = llm_service.generate_answer(
            question=question_text,
            context=context,
            retrieved_chunks=retrieved_chunks,
            conversation_history=recent_history
        )
    except Exception as e:
        logger.error(f"Error generating answer: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Answer generation error: {str(e)}"
        )

    # 7. Persist Assistant Message
    assistant_msg_id = str(uuid.uuid4())
    citations_data = [c.model_dump() for c in citations]
    assistant_msg = ChatMessage(
        id=assistant_msg_id,
        conversation_id=conv.id,
        role="assistant",
        content=answer_text,
        sources=citations_data
    )
    db.add(assistant_msg)

    # Update conversation timestamp
    conv.updated_at = datetime.now(timezone.utc)
    # Update title if it was default
    if conv.title == "New Conversation":
        conv.title = question_text[:45] + "..." if len(question_text) > 45 else question_text

    db.commit()

    return AskQuestionResponse(
        conversation_id=conv.id,
        user_message_id=user_msg_id,
        assistant_message_id=assistant_msg_id,
        answer=answer_text,
        sources=citations,
        is_fallback=is_fallback,
        retrieved_chunks_count=len(retrieved_chunks)
    )
