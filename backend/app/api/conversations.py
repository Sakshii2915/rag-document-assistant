import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.database.session import get_db
from backend.app.models.chat import Conversation, ChatMessage
from backend.app.schemas.chat import (
    ConversationResponse,
    ConversationDetailResponse,
    ConversationCreate,
    ChatMessageResponse,
)
from backend.app.core.security import require_api_auth, require_writable_mode

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.get("", response_model=List[ConversationResponse])
def list_conversations(db: Session = Depends(get_db)):
    """Lists all conversations ordered by recent activity."""
    conversations = (
        db.query(
            Conversation.id,
            Conversation.title,
            Conversation.created_at,
            Conversation.updated_at,
            func.count(ChatMessage.id).label("message_count")
        )
        .outerjoin(ChatMessage, Conversation.id == ChatMessage.conversation_id)
        .group_by(Conversation.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )

    result = []
    for c in conversations:
        result.append(ConversationResponse(
            id=c.id,
            title=c.title,
            created_at=c.created_at,
            updated_at=c.updated_at,
            message_count=c.message_count
        ))
    return result


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_writable_mode)],
)
def create_conversation(data: ConversationCreate, db: Session = Depends(get_db)):
    """Creates a new conversation session."""
    conv = Conversation(
        id=str(uuid.uuid4()),
        title=data.title or "New Conversation"
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return ConversationResponse(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=0
    )


@router.get("/{conversation_id}/messages", response_model=List[ChatMessageResponse])
def get_conversation_messages(conversation_id: str, db: Session = Depends(get_db)):
    """Returns the ordered message history of a conversation."""
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return messages


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_writable_mode), Depends(require_api_auth)],
)
def delete_conversation(conversation_id: str, db: Session = Depends(get_db)):
    """Deletes a conversation and its messages."""
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    db.delete(conv)
    db.commit()
    return {"success": True, "message": "Conversation deleted successfully"}
