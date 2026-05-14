from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from workassistant.database import get_db
from workassistant.models.chat_messages import ChatMessage
from workassistant.models.conversations import Conversation
from workassistant.models.conversation_state import ConversationState
from workassistant.services.chat import get_or_create_conversation_state, update_conversation_state

router = APIRouter(prefix="/chat", tags=["chat"])


class CreateConversationRequest(BaseModel):
    title: str | None = None


class SendMessageRequest(BaseModel):
    content: str


class UpdateStateRequest(BaseModel):
    conversation_id: uuid.UUID
    active_root_scan_job_id: uuid.UUID | None = None
    active_working_copy_scan_job_id: uuid.UUID | None = None
    active_root_path: str | None = None
    active_working_copy_id: uuid.UUID | None = None
    active_logical_repository_id: uuid.UUID | None = None
    last_user_intent: str | None = None
    last_tool_called: str | None = None
    last_tool_result_summary: str | None = None


@router.post("/conversations")
async def create_conversation(
    body: CreateConversationRequest,
    db: AsyncSession = Depends(get_db),
):
    conv = Conversation(id=uuid.uuid4(), title=body.title, status="active")
    db.add(conv)
    await db.flush()
    return {"conversation_id": str(conv.id), "title": conv.title}


@router.get("/conversations")
async def list_conversations(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.status == "active")
        .order_by(Conversation.updated_at.desc())
        .limit(50)
    )
    convs = list(result.scalars().all())
    return [
        {
            "conversation_id": str(c.id),
            "title": c.title,
            "status": c.status,
            "created_at": c.created_at.isoformat(),
            "updated_at": c.updated_at.isoformat(),
        }
        for c in convs
    ]


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.created_at)
    )
    messages = list(result.scalars().all())
    return [
        {
            "id": str(m.id),
            "role": m.role,
            "content": m.content,
            "created_at": m.created_at.isoformat(),
        }
        for m in messages
    ]


@router.get("/conversations/{conversation_id}/state")
async def get_conversation_state(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    state = await get_or_create_conversation_state(db, conversation_id)
    return {
        "conversation_id": str(state.conversation_id),
        "active_root_scan_job_id": str(state.active_root_scan_job_id) if state.active_root_scan_job_id else None,
        "active_working_copy_scan_job_id": str(state.active_working_copy_scan_job_id) if state.active_working_copy_scan_job_id else None,
        "active_root_path": state.active_root_path,
        "active_working_copy_id": str(state.active_working_copy_id) if state.active_working_copy_id else None,
        "active_logical_repository_id": str(state.active_logical_repository_id) if state.active_logical_repository_id else None,
        "last_user_intent": state.last_user_intent,
        "last_tool_called": state.last_tool_called,
        "last_tool_result_summary": state.last_tool_result_summary,
        "updated_at": state.updated_at.isoformat(),
    }


@router.post("/conversations/{conversation_id}/messages")
async def send_message(
    conversation_id: uuid.UUID,
    body: SendMessageRequest,
    db: AsyncSession = Depends(get_db),
):
    from workassistant.services.chat_ai import get_ai_response

    conv = await db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    user_msg = ChatMessage(
        id=uuid.uuid4(),
        conversation_id=conversation_id,
        role="user",
        content=body.content,
    )
    db.add(user_msg)
    await db.flush()
    await db.refresh(user_msg)

    try:
        ai_text, _tool_calls = await get_ai_response(db, conversation_id, body.content)
    except Exception as exc:
        ai_text = f"Error generating response: {exc}"

    assistant_msg = ChatMessage(
        id=uuid.uuid4(),
        conversation_id=conversation_id,
        role="assistant",
        content=ai_text,
    )
    db.add(assistant_msg)
    await db.flush()
    await db.refresh(assistant_msg)
    await db.commit()

    return {
        "user_message": {
            "id": str(user_msg.id),
            "role": user_msg.role,
            "content": user_msg.content,
            "created_at": user_msg.created_at.isoformat(),
        },
        "assistant_message": {
            "id": str(assistant_msg.id),
            "role": assistant_msg.role,
            "content": assistant_msg.content,
            "created_at": assistant_msg.created_at.isoformat(),
        },
    }


@router.patch("/conversations/{conversation_id}/state")
async def patch_conversation_state(
    conversation_id: uuid.UUID,
    body: UpdateStateRequest,
    db: AsyncSession = Depends(get_db),
):
    state = await update_conversation_state(
        db,
        conversation_id=conversation_id,
        active_root_scan_job_id=body.active_root_scan_job_id,
        active_working_copy_scan_job_id=body.active_working_copy_scan_job_id,
        active_root_path=body.active_root_path,
        active_working_copy_id=body.active_working_copy_id,
        active_logical_repository_id=body.active_logical_repository_id,
        last_user_intent=body.last_user_intent,
        last_tool_called=body.last_tool_called,
        last_tool_result_summary=body.last_tool_result_summary,
    )
    return {"updated": True, "conversation_id": str(state.conversation_id)}
