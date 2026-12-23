from datetime import datetime

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user, get_own_conversation

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[schemas.ConversationOut])
def list_conversations(
    db: Session = Depends(get_db), user: models.User = Depends(get_current_user)
):
    rows = db.scalars(
        select(models.Conversation)
        .where(models.Conversation.user_id == user.id)
        .order_by(models.Conversation.updated_at.desc())
    ).all()
    return rows


@router.post("", response_model=schemas.ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: schemas.ConversationCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    conv = models.Conversation(user_id=user.id, title=(payload.title or "新对话")[:255])
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


@router.patch("/{conversation_id}", response_model=schemas.ConversationOut)
def rename_conversation(
    conversation_id: int,
    payload: schemas.ConversationRename,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    conv = get_own_conversation(db, user, conversation_id)
    conv.title = payload.title.strip()[:255]
    conv.updated_at = datetime.now()
    db.commit()
    db.refresh(conv)
    return conv


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    conv = get_own_conversation(db, user, conversation_id)
    db.delete(conv)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{conversation_id}/messages", response_model=list[schemas.MessageOut])
def list_messages(
    conversation_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    conv = get_own_conversation(db, user, conversation_id)
    return conv.messages
