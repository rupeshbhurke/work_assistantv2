from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from workassistant.models.root_scan_jobs import RootScanJob
from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob
from workassistant.services.discovery import (
    classify_working_copy,
    get_or_create_root_location,
    scan_root_structure,
)
from workassistant.utils.logging import get_logger

log = get_logger(__name__)


async def start_root_scan(
    db: AsyncSession,
    root_path: str,
    force: bool = False,
) -> RootScanJob:
    now = datetime.now(UTC)

    root_location = await get_or_create_root_location(db, root_path)

    root_job = RootScanJob(
        id=uuid.uuid4(),
        root_location_id=root_location.id,
        root_path=root_location.normalized_path,
        status="discovery_started",
        phase="discovery",
        started_at=now,
    )
    db.add(root_job)
    await db.flush()

    log.info(
        "root_scan_started",
        root_scan_job_id=str(root_job.id),
        root_path=root_path,
        force=force,
    )

    # Structural discovery
    discovery = await scan_root_structure(db, root_location, root_job.id)

    root_job.status = "discovery_completed"
    root_job.discovered_repo_count = (
        len(discovery.new_working_copies)
        + len(discovery.changed_working_copies)
        + len(discovery.unchanged_working_copies)
    )
    root_job.new_working_copy_count = len(discovery.new_working_copies)
    root_job.changed_working_copy_count = len(discovery.changed_working_copies)
    root_job.unchanged_working_copy_count = len(discovery.unchanged_working_copies)
    root_job.missing_working_copy_count = len(discovery.missing_working_copies)
    await db.flush()

    # Find existing active jobs for working copies
    all_wcs = (
        discovery.new_working_copies
        + discovery.changed_working_copies
        + discovery.unchanged_working_copies
    )

    wc_ids = [wc.id for wc in all_wcs]
    existing_jobs: dict = {}
    if wc_ids:
        result = await db.execute(
            select(WorkingCopyScanJob).where(
                WorkingCopyScanJob.working_copy_id.in_(wc_ids),
                WorkingCopyScanJob.status.notin_(["completed", "skipped"]),
            )
        )
        for job in result.scalars().all():
            existing_jobs[job.working_copy_id] = job

    # Spawn child jobs
    root_job.status = "spawning_child_jobs"
    queued_count = 0

    for wc in all_wcs:
        action = classify_working_copy(wc, existing_jobs)

        if action == "already_queued":
            log.info(
                "working_copy_already_queued",
                working_copy_id=str(wc.id),
                path=wc.folder_path,
            )
            continue
        elif action == "skip_unchanged" and not force:
            child_job = WorkingCopyScanJob(
                id=uuid.uuid4(),
                root_scan_job_id=root_job.id,
                working_copy_id=wc.id,
                logical_repository_id=wc.logical_repository_id,
                scan_mode="skip_unchanged",
                status="skipped",
            )
            db.add(child_job)
            log.info(
                "working_copy_skipped_unchanged",
                working_copy_id=str(wc.id),
                path=wc.folder_path,
            )
            continue
        elif action == "skip":
            continue
        elif action in ("resume", "retry"):
            existing_job = existing_jobs.get(wc.id)
            if existing_job:
                existing_job.status = "retry_pending" if action == "retry" else "queued"
                existing_job.root_scan_job_id = root_job.id
                queued_count += 1
                log.info(
                    "working_copy_job_requeued",
                    action=action,
                    working_copy_id=str(wc.id),
                    path=wc.folder_path,
                )
                continue

        scan_mode = "full_scan" if action == "full_scan" else "incremental_scan"
        if force:
            scan_mode = "forced_scan"

        child_job = WorkingCopyScanJob(
            id=uuid.uuid4(),
            root_scan_job_id=root_job.id,
            working_copy_id=wc.id,
            logical_repository_id=wc.logical_repository_id,
            scan_mode=scan_mode,
            status="queued",
        )
        db.add(child_job)
        queued_count += 1

        log.info(
            "working_copy_job_created",
            root_scan_job_id=str(root_job.id),
            working_copy_id=str(wc.id),
            path=wc.folder_path,
            scan_mode=scan_mode,
        )

    root_job.queued_child_job_count = queued_count
    root_job.status = "monitoring_child_jobs"
    await db.flush()

    log.info(
        "root_scan_jobs_spawned",
        root_scan_job_id=str(root_job.id),
        queued_count=queued_count,
    )

    return root_job


async def get_root_scan_status(db: AsyncSession, root_scan_job_id: uuid.UUID) -> dict:
    root_job = await db.get(RootScanJob, root_scan_job_id)
    if root_job is None:
        return {"error": f"Root scan job {root_scan_job_id} not found"}

    result = await db.execute(
        select(WorkingCopyScanJob).where(
            WorkingCopyScanJob.root_scan_job_id == root_scan_job_id
        )
    )
    child_jobs = list(result.scalars().all())

    status_counts: dict[str, int] = {}
    for job in child_jobs:
        status_counts[job.status] = status_counts.get(job.status, 0) + 1

    return {
        "root_scan_job_id": str(root_job.id),
        "root_path": root_job.root_path,
        "status": root_job.status,
        "phase": root_job.phase,
        "started_at": root_job.started_at.isoformat() if root_job.started_at else None,
        "completed_at": root_job.completed_at.isoformat() if root_job.completed_at else None,
        "discovered_repo_count": root_job.discovered_repo_count,
        "new_working_copy_count": root_job.new_working_copy_count,
        "changed_working_copy_count": root_job.changed_working_copy_count,
        "unchanged_working_copy_count": root_job.unchanged_working_copy_count,
        "missing_working_copy_count": root_job.missing_working_copy_count,
        "queued_child_job_count": root_job.queued_child_job_count,
        "child_job_status_summary": status_counts,
        "error_message": root_job.error_message,
    }


async def get_all_scan_status(db: AsyncSession) -> dict:
    result = await db.execute(
        select(RootScanJob).order_by(RootScanJob.created_at.desc()).limit(20)
    )
    root_jobs = list(result.scalars().all())

    root_job_ids = [rj.id for rj in root_jobs]
    working_copy_jobs: list[WorkingCopyScanJob] = []
    if root_job_ids:
        wc_result = await db.execute(
            select(WorkingCopyScanJob).where(
                WorkingCopyScanJob.root_scan_job_id.in_(root_job_ids)
            )
        )
        working_copy_jobs = list(wc_result.scalars().all())

    return {
        "root_scan_jobs": [await get_root_scan_status(db, rj.id) for rj in root_jobs],
        "working_copy_scan_jobs": [
            {
                "job_id": str(job.id),
                "root_scan_job_id": str(job.root_scan_job_id) if job.root_scan_job_id else None,
                "working_copy_id": str(job.working_copy_id),
                "logical_repository_id": str(job.logical_repository_id)
                if job.logical_repository_id
                else None,
                "scan_mode": job.scan_mode,
                "status": job.status,
                "phase": job.phase,
                "attempt_count": job.attempt_count,
                "started_at": job.started_at.isoformat() if job.started_at else None,
                "completed_at": job.completed_at.isoformat() if job.completed_at else None,
                "last_heartbeat_at": job.last_heartbeat_at.isoformat()
                if job.last_heartbeat_at
                else None,
                "checkpoint_summary": job.checkpoint_summary,
                "error_message": job.error_message,
            }
            for job in working_copy_jobs
        ],
    }


async def cancel_root_scan(db: AsyncSession, root_scan_job_id: uuid.UUID) -> dict:
    root_job = await db.get(RootScanJob, root_scan_job_id)
    if root_job is None:
        return {"error": f"Root scan job {root_scan_job_id} not found"}

    root_job.status = "cancelled"
    root_job.completed_at = datetime.now(UTC)

    result = await db.execute(
        select(WorkingCopyScanJob).where(
            WorkingCopyScanJob.root_scan_job_id == root_scan_job_id,
            WorkingCopyScanJob.status.in_(["queued", "retry_pending"]),
        )
    )
    cancelled = 0
    for job in result.scalars().all():
        job.status = "cancelled"
        cancelled += 1

    await db.flush()
    log.info(
        "root_scan_cancelled",
        root_scan_job_id=str(root_scan_job_id),
        cancelled_child_jobs=cancelled,
    )
    return {"cancelled": True, "cancelled_child_jobs": cancelled}


async def cancel_working_copy_scan(
    db: AsyncSession, job_id: uuid.UUID
) -> dict:
    job = await db.get(WorkingCopyScanJob, job_id)
    if job is None:
        return {"error": f"Job {job_id} not found"}
    if job.status in ("completed", "failed", "cancelled", "skipped"):
        return {"error": f"Job {job_id} is already in terminal state: {job.status}"}

    job.status = "cancelled"
    job.completed_at = datetime.now(UTC)
    await db.flush()
    log.info("working_copy_scan_cancelled", job_id=str(job_id))
    return {"cancelled": True, "job_id": str(job_id)}


async def resume_working_copy_scan(
    db: AsyncSession, job_id: uuid.UUID
) -> dict:
    job = await db.get(WorkingCopyScanJob, job_id)
    if job is None:
        return {"error": f"Job {job_id} not found"}
    if job.status not in ("abandoned", "failed", "retry_pending"):
        return {"error": f"Job {job_id} cannot be resumed from status: {job.status}"}

    job.status = "queued"
    job.scan_mode = "resume_scan"
    await db.flush()
    log.info("job_resumed", job_id=str(job_id))
    return {"resumed": True, "job_id": str(job_id)}


async def retry_failed_working_copy_scan(
    db: AsyncSession, job_id: uuid.UUID
) -> dict:
    job = await db.get(WorkingCopyScanJob, job_id)
    if job is None:
        return {"error": f"Job {job_id} not found"}
    if job.status not in ("failed", "abandoned"):
        return {"error": f"Job {job_id} cannot be retried from status: {job.status}"}
    if job.attempt_count >= job.max_attempts:
        return {"error": f"Job {job_id} has exceeded max attempts ({job.max_attempts})"}

    job.status = "retry_pending"
    job.scan_mode = "retry_scan"
    await db.flush()
    log.info("job_retry_queued", job_id=str(job_id))
    return {"retry_queued": True, "job_id": str(job_id)}
