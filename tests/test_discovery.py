from __future__ import annotations

import subprocess
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio

from workassistant.services.discovery import (
    classify_working_copy,
    get_or_create_logical_repository,
    get_or_create_root_location,
)
from workassistant.utils.git import normalize_remote_url


def _make_git_repo(path: Path) -> None:
    subprocess.run(["git", "init", str(path)], check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@test.com"],
        check=True, capture_output=True, cwd=str(path),
    )
    subprocess.run(
        ["git", "config", "user.name", "Test"],
        check=True, capture_output=True, cwd=str(path),
    )
    (path / "README.md").write_text("# test")
    subprocess.run(["git", "add", "."], check=True, capture_output=True, cwd=str(path))
    subprocess.run(
        ["git", "commit", "-m", "init"], check=True, capture_output=True, cwd=str(path)
    )


class TestRemoteUrlNormalization:
    def test_all_formats_normalize_to_same(self):
        urls = [
            "git@github.com:company/autobot.git",
            "https://github.com/company/autobot.git",
            "https://github.com/company/autobot",
            "ssh://git@github.com/company/autobot.git",
        ]
        normalized = {normalize_remote_url(u) for u in urls}
        assert len(normalized) == 1

    def test_path_based_identity_for_no_remote(self, tmp_path):
        from workassistant.utils.git import make_path_based_identity
        identity = make_path_based_identity(str(tmp_path))
        assert identity.startswith("path:")
        assert str(tmp_path) in identity


class TestClassifyWorkingCopy:
    def _make_wc(self, **kwargs):
        wc = MagicMock()
        wc.id = uuid.uuid4()
        wc.is_missing = kwargs.get("is_missing", False)
        wc.current_head_sha = kwargs.get("current_head_sha", "abc123")
        wc.last_successful_head_sha = kwargs.get("last_successful_head_sha", None)
        wc.last_successful_scan_at = kwargs.get("last_successful_scan_at", None)
        return wc

    def test_new_working_copy_full_scan(self):
        wc = self._make_wc(last_successful_scan_at=None)
        result = classify_working_copy(wc, {})
        assert result == "full_scan"

    def test_unchanged_head_skip(self):
        wc = self._make_wc(
            current_head_sha="abc123",
            last_successful_head_sha="abc123",
            last_successful_scan_at=MagicMock(),
        )
        result = classify_working_copy(wc, {})
        assert result == "skip_unchanged"

    def test_changed_head_incremental(self):
        wc = self._make_wc(
            current_head_sha="newsha",
            last_successful_head_sha="oldsha",
            last_successful_scan_at=MagicMock(),
        )
        result = classify_working_copy(wc, {})
        assert result == "incremental_scan"

    def test_missing_working_copy_skip(self):
        wc = self._make_wc(is_missing=True)
        result = classify_working_copy(wc, {})
        assert result == "skip"

    def test_abandoned_job_resume(self):
        wc = self._make_wc(last_successful_scan_at=None)
        existing_job = MagicMock()
        existing_job.status = "abandoned"
        result = classify_working_copy(wc, {wc.id: existing_job})
        assert result == "resume"

    def test_failed_job_retry(self):
        wc = self._make_wc(last_successful_scan_at=None)
        existing_job = MagicMock()
        existing_job.status = "failed"
        result = classify_working_copy(wc, {wc.id: existing_job})
        assert result == "retry"

    def test_already_queued_job(self):
        wc = self._make_wc(last_successful_scan_at=None)
        existing_job = MagicMock()
        existing_job.status = "queued"
        result = classify_working_copy(wc, {wc.id: existing_job})
        assert result == "already_queued"
