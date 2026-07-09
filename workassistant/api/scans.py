from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from workassistant.database import get_db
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
from workassistant.services.health import check_scan_process_health, check_worker_health

router = APIRouter(prefix="/scans", tags=["scans"])


class StartRootScanRequest(BaseModel):
    root_path: str
    force: bool = False


@router.post("/root")
async def api_start_root_scan(
    body: StartRootScanRequest,
    db: AsyncSession = Depends(get_db),
):
    job = await start_root_scan(db, body.root_path, body.force)
    return {
        "root_scan_job_id": str(job.id),
        "status": job.status,
        "root_path": job.root_path,
        "queued_child_job_count": job.queued_child_job_count,
    }


@router.get("/root/{root_scan_job_id}/status")
async def api_get_root_scan_status(
    root_scan_job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await get_root_scan_status(db, root_scan_job_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/status")
async def api_get_all_scan_status(db: AsyncSession = Depends(get_db)):
    return await get_all_scan_status(db)


@router.get("/working-copy/{job_id}/status")
async def api_get_working_copy_scan_status(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob

    job = await db.get(WorkingCopyScanJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return {
        "job_id": str(job.id),
        "root_scan_job_id": str(job.root_scan_job_id) if job.root_scan_job_id else None,
        "working_copy_id": str(job.working_copy_id),
        "logical_repository_id": str(job.logical_repository_id) if job.logical_repository_id else None,
        "scan_mode": job.scan_mode,
        "status": job.status,
        "phase": job.phase,
        "attempt_count": job.attempt_count,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        "last_heartbeat_at": job.last_heartbeat_at.isoformat() if job.last_heartbeat_at else None,
        "checkpoint_summary": job.checkpoint_summary,
        "error_message": job.error_message,
    }


@router.get("/health")
async def api_check_scan_health(
    job_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await check_scan_process_health(db, job_id)


@router.get("/workers/health")
async def api_check_worker_health(db: AsyncSession = Depends(get_db)):
    return await check_worker_health(db)


@router.post("/recover")
async def api_recover_interrupted_scans(db: AsyncSession = Depends(get_db)):
    import os
    import socket
    worker_id = f"api-recovery-{socket.gethostname()}-{os.getpid()}"
    from workassistant.config import get_settings
    result = await recover_interrupted_scans(
        db, worker_id, get_settings().worker_stale_heartbeat_seconds
    )
    return {
        "recovered": len(result.get("recovery_actions", [])),
        "current_worker_id": result.get("current_worker_id"),
        "dead_workers_found": result.get("dead_workers_found"),
        "recovery_actions": result.get("recovery_actions"),
    }


@router.post("/root/{root_scan_job_id}/resume")
async def api_resume_root_scan(
    root_scan_job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select

    from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob

    result = await db.execute(
        select(WorkingCopyScanJob).where(
            WorkingCopyScanJob.root_scan_job_id == root_scan_job_id,
            WorkingCopyScanJob.status.in_(["abandoned", "failed", "retry_pending"]),
        )
    )
    jobs = list(result.scalars().all())
    resumed = 0
    for job in jobs:
        job.status = "queued"
        job.scan_mode = "resume_scan"
        resumed += 1
    await db.flush()
    return {"resumed_jobs": resumed, "root_scan_job_id": str(root_scan_job_id)}


@router.post("/working-copy/{job_id}/resume")
async def api_resume_working_copy_scan(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await resume_working_copy_scan(db, job_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/working-copy/{job_id}/retry")
async def api_retry_working_copy_scan(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await retry_failed_working_copy_scan(db, job_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/root/{root_scan_job_id}/cancel")
async def api_cancel_root_scan(
    root_scan_job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await cancel_root_scan(db, root_scan_job_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/working-copy/{job_id}/cancel")
async def api_cancel_working_copy_scan(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await cancel_working_copy_scan(db, job_id)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result
