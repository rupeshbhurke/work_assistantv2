from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from workassistant.services.chat import (
    get_or_create_conversation_state,
    resolve_active_scan_context,
    update_conversation_state,
)


class TestConversationState:
    def _make_state(self, conversation_id: uuid.UUID, **kwargs):
        state = MagicMock()
        state.id = uuid.uuid4()
        state.conversation_id = conversation_id
        state.active_root_scan_job_id = kwargs.get("active_root_scan_job_id")
        state.active_working_copy_scan_job_id = kwargs.get("active_working_copy_scan_job_id")
        state.active_root_path = kwargs.get("active_root_path")
        state.active_working_copy_id = kwargs.get("active_working_copy_id")
        state.active_logical_repository_id = kwargs.get("active_logical_repository_id")
        state.last_user_intent = kwargs.get("last_user_intent")
        state.last_tool_called = kwargs.get("last_tool_called")
        state.last_tool_result_summary = kwargs.get("last_tool_result_summary")
        state.updated_at = MagicMock()
        return state

    @pytest.mark.asyncio
    async def test_after_scan_start_state_stores_job_id(self):
        """After starting a scan, conversation_state must store active_root_scan_job_id."""
        conversation_id = uuid.uuid4()
        root_scan_job_id = uuid.uuid4()

        state = self._make_state(conversation_id)

        mock_db = AsyncMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = state
        mock_db.execute = AsyncMock(return_value=result)
        mock_db.flush = AsyncMock()
        mock_db.add = MagicMock()

        await update_conversation_state(
            mock_db,
            conversation_id=conversation_id,
            active_root_scan_job_id=root_scan_job_id,
            active_root_path="/repos/main",
            last_tool_called="tool_start_root_scan",
        )

        assert state.active_root_scan_job_id == root_scan_job_id
        assert state.active_root_path == "/repos/main"
        assert state.last_tool_called == "tool_start_root_scan"

    @pytest.mark.asyncio
    async def test_resolve_active_scan_context_returns_stored_ids(self):
        """Resolving context should return the stored scan job IDs for follow-up queries."""
        conversation_id = uuid.uuid4()
        root_scan_job_id = uuid.uuid4()

        state = self._make_state(
            conversation_id,
            active_root_scan_job_id=root_scan_job_id,
            active_root_path="/repos/main",
        )

        mock_db = AsyncMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = state
        mock_db.execute = AsyncMock(return_value=result)
        mock_db.flush = AsyncMock()
        mock_db.add = MagicMock()

        context = await resolve_active_scan_context(mock_db, conversation_id)

        assert context["active_root_scan_job_id"] == str(root_scan_job_id)
        assert context["active_root_path"] == "/repos/main"

    @pytest.mark.asyncio
    async def test_new_conversation_creates_empty_state(self):
        """A new conversation should create an empty ConversationState."""
        conversation_id = uuid.uuid4()

        mock_db = AsyncMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=result)
        mock_db.flush = AsyncMock()

        added_states = []
        mock_db.add = MagicMock(side_effect=lambda x: added_states.append(x))

        from workassistant.models.conversation_state import ConversationState
        state = await get_or_create_conversation_state(mock_db, conversation_id)

        assert mock_db.add.called
        added = added_states[0]
        assert added.conversation_id == conversation_id

    @pytest.mark.asyncio
    async def test_update_does_not_override_with_none(self):
        """Calling update with None values should not overwrite existing values."""
        conversation_id = uuid.uuid4()
        root_scan_job_id = uuid.uuid4()

        state = self._make_state(
            conversation_id,
            active_root_scan_job_id=root_scan_job_id,
            active_root_path="/repos/main",
        )

        mock_db = AsyncMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = state
        mock_db.execute = AsyncMock(return_value=result)
        mock_db.flush = AsyncMock()
        mock_db.add = MagicMock()

        # Update with None for active_root_scan_job_id — should not overwrite
        await update_conversation_state(
            mock_db,
            conversation_id=conversation_id,
            active_root_scan_job_id=None,
            last_user_intent="is it running?",
        )

        # active_root_scan_job_id should still be the original
        assert state.active_root_scan_job_id == root_scan_job_id
        assert state.last_user_intent == "is it running?"
