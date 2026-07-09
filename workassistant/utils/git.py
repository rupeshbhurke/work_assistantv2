from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

from git import InvalidGitRepositoryError, NoSuchPathError, Repo

from workassistant.utils.logging import get_logger

log = get_logger(__name__)


def normalize_path(path: str) -> str:
    return str(Path(path).resolve())


def is_git_repo(path: str) -> bool:
    try:
        Repo(path, search_parent_directories=False)
        return True
    except (InvalidGitRepositoryError, NoSuchPathError):
        return False


def get_working_copy_metadata(path: str) -> dict:
    try:
        repo = Repo(path)
        head_sha: str | None = None
        branch: str | None = None
        is_dirty = False
        remote_url: str | None = None

        try:
            head_sha = repo.head.commit.hexsha
        except Exception:
            pass

        try:
            branch = repo.active_branch.name
        except TypeError:
            branch = None

        try:
            is_dirty = repo.is_dirty(untracked_files=True)
        except Exception:
            pass

        try:
            if repo.remotes:
                remote_url = repo.remotes[0].url
        except Exception:
            pass

        return {
            "path": path,
            "branch": branch,
            "head_sha": head_sha,
            "is_dirty": is_dirty,
            "remote_url": remote_url,
            "is_valid": True,
        }
    except Exception as e:
        log.warning("git_metadata_error", path=path, error=str(e))
        return {"path": path, "is_valid": False, "error": str(e)}


def normalize_remote_url(url: str | None) -> str | None:
    if not url:
        return None
    url = url.strip()

    # Remove .git suffix
    url = re.sub(r"\.git$", "", url)

    # SSH: git@github.com:org/repo -> github.com/org/repo
    m = re.match(r"^git@([^:]+):(.+)$", url)
    if m:
        host, path = m.group(1), m.group(2)
        return f"{host}/{path}"

    # SSH URL: ssh://git@github.com/org/repo
    m = re.match(r"^ssh://(?:git@)?([^/]+)/(.+)$", url)
    if m:
        host, path = m.group(1), m.group(2)
        return f"{host}/{path}"

    # HTTPS: https://github.com/org/repo
    m = re.match(r"^https?://(?:[^@]+@)?([^/]+)/(.+)$", url)
    if m:
        host, path = m.group(1), m.group(2)
        return f"{host}/{path}"

    return url.lower()


def extract_repo_name(normalized_url: str | None, folder_path: str | None = None) -> str | None:
    if normalized_url:
        parts = normalized_url.rstrip("/").split("/")
        if parts:
            return parts[-1]
    if folder_path:
        return Path(folder_path).name
    return None


def extract_provider(normalized_url: str | None) -> str | None:
    if not normalized_url:
        return None
    lower = normalized_url.lower()
    if "github.com" in lower:
        return "github"
    if "gitlab.com" in lower:
        return "gitlab"
    if "bitbucket.org" in lower:
        return "bitbucket"
    if "dev.azure.com" in lower or "visualstudio.com" in lower:
        return "azure_devops"
    return "other"


def make_path_based_identity(folder_path: str) -> str:
    normalized = normalize_path(folder_path)
    return f"path:{normalized}"


def get_commits(path: str, max_count: int | None = None) -> list[dict]:
    try:
        repo = Repo(path)
        commits = []
        kwargs: dict = {}
        if max_count is not None:
            kwargs["max_count"] = max_count
        for commit in repo.iter_commits(**kwargs):
            commits.append(
                {
                    "sha": commit.hexsha,
                    "author_name": commit.author.name,
                    "author_email": commit.author.email,
                    "commit_date": commit.committed_datetime,
                    "subject": (
                        commit.message.split("\n")[0][:500]
                        if isinstance(commit.message, str)
                        else commit.message.split(b"\n")[0].decode("utf-8", errors="replace")[:500]
                    )
                    if commit.message
                    else None,
                }
            )
        return commits
    except Exception as e:
        log.warning("get_commits_error", path=path, error=str(e))
        return []


def find_git_repos(root_path: str, ignore_patterns: list[str] | None = None) -> list[str]:
    ignore_patterns = ignore_patterns or [
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        ".tox",
        "dist",
        "build",
        ".cache",
    ]
    found_repos: list[str] = []

    for dirpath, dirnames, _ in os.walk(root_path):
        current = Path(dirpath)

        # Skip ignored directories
        dirnames[:] = [
            d
            for d in dirnames
            if d not in ignore_patterns and not d.startswith(".")
            or d == ".git"
        ]

        git_dir = current / ".git"
        if git_dir.exists():
            found_repos.append(str(current))
            dirnames[:] = []  # Don't recurse into a found repo (nested handled separately)
            continue

    return found_repos


def compute_file_content_hash(file_path: str) -> str | None:
    try:
        with open(file_path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except Exception:
        return None
