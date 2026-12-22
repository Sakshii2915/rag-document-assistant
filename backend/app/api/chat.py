import uuid
from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.models.chat import Conversation, ChatMessage
from backend.app.schemas.chat import (
    AskQuestionRequest,
    AskQuestionResponse,
    Citation,
)
from backend.app.services.retrieval_service import RetrievalService
from backend.app.services.llm_service import LLMService
from backend.app.core.logging import logger
from backend.app.core.security import require_api_auth, enforce_rate_limit, enforce_daily_budget

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post(
    "/ask",
    response_model=AskQuestionResponse,
    dependencies=[Depends(require_api_auth), Depends(enforce_rate_limit), Depends(enforce_daily_budget)],
)
def ask_question(request: AskQuestionRequest, db: Session = Depends(get_db)):
    """
    RAG Pipeline Endpoint:
    1. Validates query and conversation
    2. Persists user question
    3. Retrieves top-k relevant document chunks via vector similarity
    4. Formats grounded context
    5. Calls OpenAI LLM (or mock fallback)
    6. Persists assistant answer with citations
    7. Returns complete response
    """
    question_text = request.question.strip()
    if not question_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty."
        )

    # 1. Resolve or create Conversation
    if request.conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == request.conversation_id).first()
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
            title=title
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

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
        document_ids=request.document_ids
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
        logger.error(f"Error generating answer: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Answer generation failed. Please try again later.",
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
