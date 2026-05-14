from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from workassistant.database import get_db
from workassistant.models.logical_repositories import LogicalRepository
from workassistant.models.working_copies import WorkingCopy

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.get("")
async def list_logical_repositories(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(LogicalRepository).order_by(LogicalRepository.repo_name)
    )
    repos = list(result.scalars().all())
    return [
        {
            "id": str(r.id),
            "repo_name": r.repo_name,
            "normalized_remote_url": r.normalized_remote_url,
            "provider": r.provider,
            "identity_source": r.identity_source,
            "identity_confidence": r.identity_confidence,
            "last_seen_at": r.last_seen_at.isoformat() if r.last_seen_at else None,
        }
        for r in repos
    ]


@router.get("/{repo_id}")
async def get_logical_repository(
    repo_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    repo = await db.get(LogicalRepository, repo_id)
    if repo is None:
        raise HTTPException(status_code=404, detail=f"Repository {repo_id} not found")
    return {
        "id": str(repo.id),
        "repo_name": repo.repo_name,
        "remote_url": repo.remote_url,
        "normalized_remote_url": repo.normalized_remote_url,
        "provider": repo.provider,
        "identity_source": repo.identity_source,
        "identity_confidence": repo.identity_confidence,
        "first_seen_at": repo.first_seen_at.isoformat() if repo.first_seen_at else None,
        "last_seen_at": repo.last_seen_at.isoformat() if repo.last_seen_at else None,
    }


@router.get("/working-copies")
async def list_working_copies(
    root_path: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(WorkingCopy)
    if root_path:
        from workassistant.models.root_locations import RootLocation
        from workassistant.utils.git import normalize_path

        normalized = normalize_path(root_path)
        rl_result = await db.execute(
            select(RootLocation).where(RootLocation.normalized_path == normalized)
        )
        root_loc = rl_result.scalar_one_or_none()
        if root_loc is None:
            return []
        query = query.where(WorkingCopy.root_location_id == root_loc.id)

    result = await db.execute(query.order_by(WorkingCopy.folder_path))
    wcs = list(result.scalars().all())
    return [
        {
            "id": str(wc.id),
            "folder_path": wc.folder_path,
            "folder_name": wc.folder_name,
            "logical_repository_id": str(wc.logical_repository_id) if wc.logical_repository_id else None,
            "current_branch": wc.current_branch,
            "current_head_sha": wc.current_head_sha,
            "is_dirty": wc.is_dirty,
            "is_missing": wc.is_missing,
            "status": wc.status,
            "last_scanned_at": wc.last_scanned_at.isoformat() if wc.last_scanned_at else None,
            "last_successful_scan_at": (
                wc.last_successful_scan_at.isoformat() if wc.last_successful_scan_at else None
            ),
        }
        for wc in wcs
    ]
