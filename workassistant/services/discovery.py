from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from workassistant.models.logical_repositories import LogicalRepository
from workassistant.models.root_locations import RootLocation
from workassistant.models.working_copies import WorkingCopy
from workassistant.utils.git import (
    extract_provider,
    extract_repo_name,
    find_git_repos,
    get_working_copy_metadata,
    make_path_based_identity,
    normalize_path,
    normalize_remote_url,
)
from workassistant.utils.logging import get_logger

log = get_logger(__name__)

IGNORE_PATTERNS = [
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".tox",
    "dist",
    "build",
    ".cache",
    ".git",
]


class DiscoveryResult:
    def __init__(self) -> None:
        self.new_working_copies: list[WorkingCopy] = []
        self.changed_working_copies: list[WorkingCopy] = []
        self.unchanged_working_copies: list[WorkingCopy] = []
        self.missing_working_copies: list[WorkingCopy] = []
        self.invalid_repos: list[dict] = []


async def get_or_create_root_location(db: AsyncSession, path: str) -> RootLocation:
    normalized = normalize_path(path)
    result = await db.execute(
        select(RootLocation).where(RootLocation.normalized_path == normalized)
    )
    root_loc = result.scalar_one_or_none()
    if root_loc is None:
        root_loc = RootLocation(
            id=uuid.uuid4(),
            path=path,
            normalized_path=normalized,
            display_name=Path(path).name,
            is_active=True,
        )
        db.add(root_loc)
        await db.flush()
        log.info("root_location_created", path=path, normalized_path=normalized)
    return root_loc


async def get_or_create_logical_repository(
    db: AsyncSession, remote_url: str | None, folder_path: str
) -> LogicalRepository:
    now = datetime.now(timezone.utc)
    normalized_url = normalize_remote_url(remote_url)

    if normalized_url:
        result = await db.execute(
            select(LogicalRepository).where(
                LogicalRepository.normalized_remote_url == normalized_url
            )
        )
        repo = result.scalar_one_or_none()
        if repo is not None:
            repo.last_seen_at = now
            return repo

        repo = LogicalRepository(
            id=uuid.uuid4(),
            remote_url=remote_url,
            normalized_remote_url=normalized_url,
            repo_name=extract_repo_name(normalized_url, folder_path),
            provider=extract_provider(normalized_url),
            identity_source="remote_url",
            identity_confidence="high",
            first_seen_at=now,
            last_seen_at=now,
        )
        db.add(repo)
        await db.flush()
        log.info(
            "logical_repository_created",
            normalized_remote_url=normalized_url,
            repo_name=repo.repo_name,
        )
        return repo

    # No remote — path-based identity
    path_identity = make_path_based_identity(folder_path)
    result = await db.execute(
        select(LogicalRepository).where(
            LogicalRepository.normalized_remote_url == path_identity
        )
    )
    repo = result.scalar_one_or_none()
    if repo is not None:
        repo.last_seen_at = now
        return repo

    repo = LogicalRepository(
        id=uuid.uuid4(),
        remote_url=None,
        normalized_remote_url=path_identity,
        repo_name=extract_repo_name(None, folder_path),
        provider=None,
        identity_source="path_based",
        identity_confidence="low",
        first_seen_at=now,
        last_seen_at=now,
    )
    db.add(repo)
    await db.flush()
    log.info(
        "logical_repository_created_path_based",
        path_identity=path_identity,
        folder_path=folder_path,
    )
    return repo


async def scan_root_structure(
    db: AsyncSession,
    root_location: RootLocation,
    root_scan_job_id: uuid.UUID | None = None,
) -> DiscoveryResult:
    result = DiscoveryResult()
    now = datetime.now(timezone.utc)
    root_path = root_location.normalized_path

    log.info(
        "root_discovery_started",
        root_path=root_path,
        root_scan_job_id=str(root_scan_job_id) if root_scan_job_id else None,
    )

    # Find all git repos on disk
    discovered_paths = find_git_repos(root_path, IGNORE_PATTERNS)
    discovered_normalized = {normalize_path(p) for p in discovered_paths}

    log.info(
        "root_discovery_found_repos",
        root_path=root_path,
        count=len(discovered_paths),
    )

    # Load all known working copies for this root
    wc_result = await db.execute(
        select(WorkingCopy).where(WorkingCopy.root_location_id == root_location.id)
    )
    known_working_copies: list[WorkingCopy] = list(wc_result.scalars().all())
    known_by_normalized_path = {wc.normalized_folder_path: wc for wc in known_working_copies}

    # Process discovered repos
    for repo_path in discovered_paths:
        normalized = normalize_path(repo_path)
        meta = get_working_copy_metadata(repo_path)

        if not meta.get("is_valid"):
            result.invalid_repos.append({"path": repo_path, "error": meta.get("error")})
            log.warning("working_copy_invalid", path=repo_path, error=meta.get("error"))
            continue

        logical_repo = await get_or_create_logical_repository(
            db, meta.get("remote_url"), repo_path
        )

        if normalized in known_by_normalized_path:
            wc = known_by_normalized_path[normalized]
            old_head = wc.current_head_sha
            wc.current_branch = meta.get("branch")
            wc.current_head_sha = meta.get("head_sha")
            wc.is_dirty = meta.get("is_dirty", False)
            wc.is_missing = False
            wc.missing_since = None
            wc.last_seen_at = now
            wc.logical_repository_id = logical_repo.id

            if old_head != meta.get("head_sha"):
                result.changed_working_copies.append(wc)
                log.info(
                    "working_copy_changed",
                    path=repo_path,
                    old_head=old_head,
                    new_head=meta.get("head_sha"),
                )
            else:
                result.unchanged_working_copies.append(wc)
        else:
            wc = WorkingCopy(
                id=uuid.uuid4(),
                logical_repository_id=logical_repo.id,
                root_location_id=root_location.id,
                folder_path=repo_path,
                normalized_folder_path=normalized,
                folder_name=Path(repo_path).name,
                current_branch=meta.get("branch"),
                current_head_sha=meta.get("head_sha"),
                is_dirty=meta.get("is_dirty", False),
                is_missing=False,
                first_seen_at=now,
                last_seen_at=now,
                status="active",
            )
            db.add(wc)
            await db.flush()
            result.new_working_copies.append(wc)
            log.info(
                "working_copy_discovered",
                path=repo_path,
                logical_repository_id=str(logical_repo.id),
                branch=meta.get("branch"),
                head_sha=meta.get("head_sha"),
            )

    # Mark previously known working copies as missing if not rediscovered
    for normalized_path, wc in known_by_normalized_path.items():
        if normalized_path not in discovered_normalized and not wc.is_missing:
            wc.is_missing = True
            wc.missing_since = now
            wc.status = "missing"
            result.missing_working_copies.append(wc)
            log.info("working_copy_missing", path=wc.folder_path)

    await db.flush()

    root_location.last_scanned_at = now

    log.info(
        "root_discovery_completed",
        root_path=root_path,
        new=len(result.new_working_copies),
        changed=len(result.changed_working_copies),
        unchanged=len(result.unchanged_working_copies),
        missing=len(result.missing_working_copies),
        invalid=len(result.invalid_repos),
    )

    return result


def classify_working_copy(
    wc: WorkingCopy,
    existing_jobs_by_wc_id: dict,
) -> str:
    if wc.is_missing:
        return "skip"

    existing = existing_jobs_by_wc_id.get(wc.id)
    if existing:
        status = existing.status
        if status == "abandoned":
            return "resume"
        if status in ("failed", "retry_pending"):
            return "retry"
        if status in ("queued", "claimed", "running", "resuming"):
            return "already_queued"
        if status in ("completed", "completed_with_warnings", "skipped"):
            pass

    if wc.current_head_sha and wc.last_successful_head_sha == wc.current_head_sha:
        return "skip_unchanged"

    if not wc.last_successful_scan_at:
        return "full_scan"

    return "incremental_scan"
