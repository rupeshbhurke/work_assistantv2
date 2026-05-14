from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from workassistant.models.conversation_state import ConversationState
from workassistant.models.conversations import Conversation
from workassistant.utils.logging import get_logger

log = get_logger(__name__)


async def get_or_create_conversation_state(
    db: AsyncSession,
    conversation_id: uuid.UUID,
) -> ConversationState:
    result = await db.execute(
        select(ConversationState).where(
            ConversationState.conversation_id == conversation_id
        )
    )
    state = result.scalar_one_or_none()
    if state is None:
        state = ConversationState(
            id=uuid.uuid4(),
            conversation_id=conversation_id,
        )
        db.add(state)
        await db.flush()
    return state


async def update_conversation_state(
    db: AsyncSession,
    conversation_id: uuid.UUID,
    active_root_scan_job_id: uuid.UUID | None = None,
    active_working_copy_scan_job_id: uuid.UUID | None = None,
    active_root_path: str | None = None,
    active_working_copy_id: uuid.UUID | None = None,
    active_logical_repository_id: uuid.UUID | None = None,
    last_user_intent: str | None = None,
    last_tool_called: str | None = None,
    last_tool_result_summary: str | None = None,
) -> ConversationState:
    state = await get_or_create_conversation_state(db, conversation_id)
    now = datetime.now(timezone.utc)

    if active_root_scan_job_id is not None:
        state.active_root_scan_job_id = active_root_scan_job_id
    if active_working_copy_scan_job_id is not None:
        state.active_working_copy_scan_job_id = active_working_copy_scan_job_id
    if active_root_path is not None:
        state.active_root_path = active_root_path
    if active_working_copy_id is not None:
        state.active_working_copy_id = active_working_copy_id
    if active_logical_repository_id is not None:
        state.active_logical_repository_id = active_logical_repository_id
    if last_user_intent is not None:
        state.last_user_intent = last_user_intent
    if last_tool_called is not None:
        state.last_tool_called = last_tool_called
    if last_tool_result_summary is not None:
        state.last_tool_result_summary = last_tool_result_summary

    state.updated_at = now
    await db.flush()

    log.debug(
        "conversation_state_updated",
        conversation_id=str(conversation_id),
        last_tool_called=last_tool_called,
    )
    return state


async def resolve_active_scan_context(
    db: AsyncSession,
    conversation_id: uuid.UUID,
) -> dict:
    state = await get_or_create_conversation_state(db, conversation_id)
    return {
        "active_root_scan_job_id": str(state.active_root_scan_job_id) if state.active_root_scan_job_id else None,
        "active_working_copy_scan_job_id": str(state.active_working_copy_scan_job_id) if state.active_working_copy_scan_job_id else None,
        "active_root_path": state.active_root_path,
        "active_working_copy_id": str(state.active_working_copy_id) if state.active_working_copy_id else None,
        "active_logical_repository_id": str(state.active_logical_repository_id) if state.active_logical_repository_id else None,
        "last_user_intent": state.last_user_intent,
        "last_tool_called": state.last_tool_called,
    }
