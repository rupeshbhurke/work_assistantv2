from __future__ import annotations

import uuid

from workassistant.database import AsyncSessionLocal
from workassistant.jobs.recovery import recover_interrupted_scans
from workassistant.jobs.scan_manager import (
    cancel_root_scan,
    cancel_working_copy_scan,
    get_all_scan_status,
    get_root_scan_status,
    resume_working_copy_scan,
    retry_failed_working_copy_scan,
    start_root_scan,
)
from workassistant.services.health import check_scan_process_health
from workassistant.utils.logging import get_logger

log = get_logger(__name__)


async def tool_start_root_scan(root_path: str, force: bool = False) -> dict:
    async with AsyncSessionLocal() as db:
        job = await start_root_scan(db, root_path, force)
        await db.commit()
        return {
            "root_scan_job_id": str(job.id),
            "status": job.status,
            "root_path": job.root_path,
            "queued_child_job_count": job.queued_child_job_count,
            "discovered_repo_count": job.discovered_repo_count,
        }


async def tool_get_root_scan_status(root_scan_job_id: str) -> dict:
    async with AsyncSessionLocal() as db:
        return await get_root_scan_status(db, uuid.UUID(root_scan_job_id))


async def tool_get_all_scan_status() -> list[dict]:
    async with AsyncSessionLocal() as db:
        return await get_all_scan_status(db)


async def tool_check_scan_health(job_id: str | None = None) -> list[dict]:
    async with AsyncSessionLocal() as db:
        jid = uuid.UUID(job_id) if job_id else None
        return await check_scan_process_health(db, jid)


async def tool_recover_interrupted_scans() -> dict:
    import os
    import socket

    worker_id = f"agent-recovery-{socket.gethostname()}-{os.getpid()}"
    from workassistant.config import get_settings

    async with AsyncSessionLocal() as db:
        result = await recover_interrupted_scans(
            db, worker_id, get_settings().worker_stale_heartbeat_seconds
        )
        await db.commit()
        return result


async def tool_resume_working_copy_scan(job_id: str) -> dict:
    async with AsyncSessionLocal() as db:
        result = await resume_working_copy_scan(db, uuid.UUID(job_id))
        await db.commit()
        return result


async def tool_retry_failed_scan(job_id: str) -> dict:
    async with AsyncSessionLocal() as db:
        result = await retry_failed_working_copy_scan(db, uuid.UUID(job_id))
        await db.commit()
        return result


async def tool_cancel_root_scan(root_scan_job_id: str) -> dict:
    async with AsyncSessionLocal() as db:
        result = await cancel_root_scan(db, uuid.UUID(root_scan_job_id))
        await db.commit()
        return result


async def tool_cancel_working_copy_scan(job_id: str) -> dict:
    async with AsyncSessionLocal() as db:
        result = await cancel_working_copy_scan(db, uuid.UUID(job_id))
        await db.commit()
        return result


async def tool_list_logical_repositories() -> list[dict]:
    from sqlalchemy import select

    from workassistant.models.logical_repositories import LogicalRepository

    async with AsyncSessionLocal() as db:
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
                "identity_confidence": r.identity_confidence,
            }
            for r in repos
        ]


async def tool_list_working_copies(root_path: str | None = None) -> list[dict]:
    from sqlalchemy import select

    from workassistant.models.working_copies import WorkingCopy

    async with AsyncSessionLocal() as db:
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
                "current_branch": wc.current_branch,
                "current_head_sha": wc.current_head_sha,
                "is_missing": wc.is_missing,
                "status": wc.status,
                "last_scanned_at": wc.last_scanned_at.isoformat() if wc.last_scanned_at else None,
            }
            for wc in wcs
        ]
