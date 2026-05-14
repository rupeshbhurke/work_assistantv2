from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from workassistant.services.health import (
    _pid_alive,
    _seconds_since,
    check_scan_process_health,
)


def _make_job(status: str, heartbeat_age_seconds: float | None, pid: int | None = None) -> MagicMock:
    job = MagicMock()
    job.id = uuid.uuid4()
    job.status = status
    job.phase = "commit_processing"
    job.worker_id = f"worker-{uuid.uuid4().hex[:8]}"
    job.worker_pid = pid

    if heartbeat_age_seconds is not None:
        job.last_heartbeat_at = datetime.now(timezone.utc) - timedelta(
            seconds=heartbeat_age_seconds
        )
    else:
        job.last_heartbeat_at = None

    return job


class TestSecondsince:
    def test_none_returns_none(self):
        assert _seconds_since(None) is None

    def test_recent_returns_small_value(self):
        dt = datetime.now(timezone.utc) - timedelta(seconds=5)
        result = _seconds_since(dt)
        assert result is not None
        assert 4 <= result <= 10

    def test_old_date_returns_large_value(self):
        dt = datetime.now(timezone.utc) - timedelta(seconds=300)
        result = _seconds_since(dt)
        assert result is not None
        assert result >= 290


class TestPidAlive:
    def test_none_returns_false(self):
        assert _pid_alive(None) is False

    def test_invalid_pid_returns_false(self):
        assert _pid_alive(999999999) is False

    def test_own_pid_returns_true(self):
        import os
        assert _pid_alive(os.getpid()) is True


class TestCheckScanProcessHealth:
    @pytest.mark.asyncio
    async def test_fresh_heartbeat_is_actually_running(self):
        """A job with fresh heartbeat should be marked actually_running."""
        job = _make_job(status="running", heartbeat_age_seconds=5)

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = job
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("workassistant.services.health.get_settings") as mock_settings:
            mock_settings.return_value.worker_stale_heartbeat_seconds = 60

            records = await check_scan_process_health(mock_db, job.id)

        assert len(records) == 1
        assert records[0]["effective_status"] == "actually_running"

    @pytest.mark.asyncio
    async def test_stale_heartbeat_dead_pid_is_abandoned(self):
        """A job with stale heartbeat and dead PID should be abandoned."""
        job = _make_job(status="running", heartbeat_age_seconds=120, pid=999999999)

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = job
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("workassistant.services.health.get_settings") as mock_settings:
            mock_settings.return_value.worker_stale_heartbeat_seconds = 60

            records = await check_scan_process_health(mock_db, job.id)

        assert len(records) == 1
        assert records[0]["effective_status"] == "abandoned"
        assert records[0]["recommended_action"] == "resume"

    @pytest.mark.asyncio
    async def test_completed_job_status(self):
        """A completed job should return completed effective status."""
        job = _make_job(status="completed", heartbeat_age_seconds=None)

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = job
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("workassistant.services.health.get_settings") as mock_settings:
            mock_settings.return_value.worker_stale_heartbeat_seconds = 60

            records = await check_scan_process_health(mock_db, job.id)

        assert records[0]["effective_status"] == "completed"

    @pytest.mark.asyncio
    async def test_queued_job_status(self):
        """A queued job with no heartbeat should be 'queued'."""
        job = _make_job(status="queued", heartbeat_age_seconds=None)

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = job
        mock_db.execute = AsyncMock(return_value=mock_result)

        with patch("workassistant.services.health.get_settings") as mock_settings:
            mock_settings.return_value.worker_stale_heartbeat_seconds = 60

            records = await check_scan_process_health(mock_db, job.id)

        assert records[0]["effective_status"] == "queued"
