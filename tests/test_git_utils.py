from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import pytest

from workassistant.utils.git import (
    extract_provider,
    extract_repo_name,
    find_git_repos,
    get_working_copy_metadata,
    is_git_repo,
    normalize_path,
    normalize_remote_url,
)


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
    subprocess.run(
        ["git", "add", "."], check=True, capture_output=True, cwd=str(path)
    )
    subprocess.run(
        ["git", "commit", "-m", "init"], check=True, capture_output=True, cwd=str(path)
    )


class TestNormalizeRemoteUrl:
    def test_ssh_to_canonical(self):
        assert normalize_remote_url("git@github.com:org/repo.git") == "github.com/org/repo"

    def test_https_to_canonical(self):
        assert normalize_remote_url("https://github.com/org/repo.git") == "github.com/org/repo"

    def test_https_without_git_suffix(self):
        assert normalize_remote_url("https://github.com/org/repo") == "github.com/org/repo"

    def test_ssh_url_format(self):
        assert normalize_remote_url("ssh://git@github.com/org/repo.git") == "github.com/org/repo"

    def test_none_returns_none(self):
        assert normalize_remote_url(None) is None

    def test_empty_string_returns_empty(self):
        result = normalize_remote_url("")
        assert result is None

    def test_same_repo_different_formats(self):
        urls = [
            "git@github.com:company/autobot.git",
            "https://github.com/company/autobot.git",
            "https://github.com/company/autobot",
        ]
        normalized = [normalize_remote_url(u) for u in urls]
        assert len(set(normalized)) == 1, f"Expected same identity, got: {normalized}"


class TestExtractProvider:
    def test_github(self):
        assert extract_provider("github.com/org/repo") == "github"

    def test_gitlab(self):
        assert extract_provider("gitlab.com/org/repo") == "gitlab"

    def test_bitbucket(self):
        assert extract_provider("bitbucket.org/org/repo") == "bitbucket"

    def test_unknown(self):
        assert extract_provider("internal.corp.example.com/org/repo") == "other"

    def test_none(self):
        assert extract_provider(None) is None


class TestExtractRepoName:
    def test_from_url(self):
        assert extract_repo_name("github.com/org/autobot") == "autobot"

    def test_from_folder(self):
        assert extract_repo_name(None, "/repos/MyProject") == "MyProject"


class TestIsGitRepo:
    def test_git_repo(self, tmp_path):
        _make_git_repo(tmp_path)
        assert is_git_repo(str(tmp_path)) is True

    def test_non_git_dir(self, tmp_path):
        assert is_git_repo(str(tmp_path)) is False

    def test_nonexistent_path(self):
        assert is_git_repo("/nonexistent/path") is False


class TestGetWorkingCopyMetadata:
    def test_valid_repo(self, tmp_path):
        _make_git_repo(tmp_path)
        meta = get_working_copy_metadata(str(tmp_path))
        assert meta["is_valid"] is True
        assert meta["head_sha"] is not None
        assert len(meta["head_sha"]) == 40

    def test_invalid_dir(self, tmp_path):
        meta = get_working_copy_metadata(str(tmp_path))
        assert meta["is_valid"] is False


class TestFindGitRepos:
    def test_finds_single_repo(self, tmp_path):
        repo_dir = tmp_path / "myrepo"
        repo_dir.mkdir()
        _make_git_repo(repo_dir)
        found = find_git_repos(str(tmp_path))
        assert len(found) == 1
        assert str(repo_dir) in found

    def test_finds_multiple_repos(self, tmp_path):
        for name in ["repo1", "repo2", "repo3"]:
            d = tmp_path / name
            d.mkdir()
            _make_git_repo(d)
        found = find_git_repos(str(tmp_path))
        assert len(found) == 3

    def test_skips_ignored_dirs(self, tmp_path):
        ignored = tmp_path / "node_modules"
        ignored.mkdir()
        (ignored / ".git").mkdir()
        repo_dir = tmp_path / "realrepo"
        repo_dir.mkdir()
        _make_git_repo(repo_dir)
        found = find_git_repos(str(tmp_path))
        assert len(found) == 1
        assert str(repo_dir) in found

    def test_empty_root(self, tmp_path):
        found = find_git_repos(str(tmp_path))
        assert found == []
