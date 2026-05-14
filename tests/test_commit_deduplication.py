from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from workassistant.jobs.scan_executor import build_commit_worklist


class TestBuildCommitWorklist:
    def _make_commits(self, shas: list[str]) -> list[dict]:
        return [{"sha": sha, "author_name": "Test", "subject": f"commit {sha[:4]}"} for sha in shas]

    @pytest.mark.asyncio
    async def test_skips_processed_commits(self):
        """Commits already processed for the same logical repo should be skipped."""
        current_commits = self._make_commits(["aaa", "bbb", "ccc"])
        logical_repo_id = uuid.uuid4()

        # Mock DB: aaa and bbb are already processed
        mock_db = AsyncMock()

        processed_result = MagicMock()
        processed_result.fetchall.return_value = [("aaa",), ("bbb",)]

        failed_result = MagicMock()
        failed_result.fetchall.return_value = []

        mock_db.execute = AsyncMock(side_effect=[processed_result, failed_result])

        worklist = await build_commit_worklist(mock_db, logical_repo_id, current_commits)
        worklist_shas = {c["sha"] for c in worklist}

        assert "aaa" not in worklist_shas
        assert "bbb" not in worklist_shas
        assert "ccc" in worklist_shas

    @pytest.mark.asyncio
    async def test_includes_failed_commits_in_current_set(self):
        """Failed commits that are in the current reachable set should be retried."""
        current_commits = self._make_commits(["aaa", "bbb", "ccc", "ddd"])
        logical_repo_id = uuid.uuid4()

        mock_db = AsyncMock()

        processed_result = MagicMock()
        processed_result.fetchall.return_value = [("aaa",)]

        # bbb failed
        failed_result = MagicMock()
        failed_result.fetchall.return_value = [("bbb",)]

        mock_db.execute = AsyncMock(side_effect=[processed_result, failed_result])

        worklist = await build_commit_worklist(mock_db, logical_repo_id, current_commits)
        worklist_shas = {c["sha"] for c in worklist}

        assert "aaa" not in worklist_shas  # processed, skip
        assert "bbb" in worklist_shas      # failed, retry
        assert "ccc" in worklist_shas      # pending
        assert "ddd" in worklist_shas      # pending

    @pytest.mark.asyncio
    async def test_cross_folder_deduplication(self):
        """
        Folder A processes commits [A, B, C].
        Folder B same repo different branch has [A, B, C, D, E].
        Scan folder B should only process [D, E].
        """
        folder_b_commits = self._make_commits(["aaa", "bbb", "ccc", "ddd", "eee"])
        logical_repo_id = uuid.uuid4()

        mock_db = AsyncMock()

        # A, B, C already processed (by folder A scan)
        processed_result = MagicMock()
        processed_result.fetchall.return_value = [("aaa",), ("bbb",), ("ccc",)]

        failed_result = MagicMock()
        failed_result.fetchall.return_value = []

        mock_db.execute = AsyncMock(side_effect=[processed_result, failed_result])

        worklist = await build_commit_worklist(mock_db, logical_repo_id, folder_b_commits)
        worklist_shas = {c["sha"] for c in worklist}

        assert "aaa" not in worklist_shas
        assert "bbb" not in worklist_shas
        assert "ccc" not in worklist_shas
        assert "ddd" in worklist_shas
        assert "eee" in worklist_shas
        assert len(worklist) == 2

    @pytest.mark.asyncio
    async def test_empty_current_commits(self):
        mock_db = AsyncMock()
        result = await build_commit_worklist(mock_db, uuid.uuid4(), [])
        assert result == []
