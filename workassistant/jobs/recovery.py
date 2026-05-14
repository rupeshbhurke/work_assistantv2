from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from workassistant.models.root_scan_jobs import RootScanJob
from workassistant.models.scan_workers import ScanWorker
from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob
from workassistant.services.health import _pid_alive, _seconds_since
from workassistant.utils.logging import get_logger

log = get_logger(__name__)


async def recover_interrupted_scans(
    db: AsyncSession,
    current_worker_id: str,
    stale_threshold_seconds: int = 60,
) -> dict:
    now = datetime.now(timezone.utc)
    recovery_log: list[dict] = []

    # Find workers that are not the current one and are in starting/active state
    result = await db.execute(
        select(ScanWorker).where(
            ScanWorker.status.in_(["starting", "active"]),
            ScanWorker.worker_id != current_worker_id,
        )
    )
    old_workers = list(result.scalars().all())
    dead_worker_ids = set()

    for worker in old_workers:
        heartbeat_age = _seconds_since(worker.last_heartbeat_at)
        physical_alive = _pid_alive(worker.process_id)

        is_stale = heartbeat_age is not None and heartbeat_age > stale_threshold_seconds
        if is_stale and not physical_alive:
            worker.status = "dead"
            dead_worker_ids.add(worker.worker_id)
            log.info(
                "startup_recovery_worker_dead",
                worker_id=worker.worker_id,
                heartbeat_age=heartbeat_age,
            )
            recovery_log.append(
                {
                    "action": "mark_worker_dead",
                    "worker_id": worker.worker_id,
                    "heartbeat_age_seconds": heartbeat_age,
                }
            )

    # Find jobs assigned to dead/old workers that are still in active states
    if dead_worker_ids:
        orphan_result = await db.execute(
            select(WorkingCopyScanJob).where(
                WorkingCopyScanJob.status.in_(["claimed", "running", "resuming"]),
                WorkingCopyScanJob.worker_id.in_(dead_worker_ids),
            )
        )
        orphaned_jobs = list(orphan_result.scalars().all())

        for job in orphaned_jobs:
            if job.attempt_count >= job.max_attempts:
                job.status = "abandoned"
                action = "mark_abandoned"
            else:
                job.status = "retry_pending"
                action = "mark_retry_pending"

            log.info(
                "startup_recovery_job_orphaned",
                job_id=str(job.id),
                old_worker_id=job.worker_id,
                action=action,
            )
            recovery_log.append(
                {
                    "action": action,
                    "job_id": str(job.id),
                    "old_worker_id": job.worker_id,
                    "attempt_count": job.attempt_count,
                }
            )

    # Also recover jobs with stale heartbeats but no worker assigned / unknown worker
    stale_result = await db.execute(
        select(WorkingCopyScanJob).where(
            WorkingCopyScanJob.status.in_(["claimed", "running", "resuming"]),
        )
    )
    all_active_jobs = list(stale_result.scalars().all())

    for job in all_active_jobs:
        if job.worker_id in dead_worker_ids:
            continue  # already handled above
        heartbeat_age = _seconds_since(job.last_heartbeat_at)
        if heartbeat_age is not None and heartbeat_age > stale_threshold_seconds:
            physical_alive = _pid_alive(job.worker_pid)
            if not physical_alive:
                if job.attempt_count >= job.max_attempts:
                    job.status = "abandoned"
                    action = "mark_abandoned_stale"
                else:
                    job.status = "retry_pending"
                    action = "mark_retry_pending_stale"
                log.info(
                    "startup_recovery_job_stale",
                    job_id=str(job.id),
                    heartbeat_age=heartbeat_age,
                    action=action,
                )
                recovery_log.append(
                    {
                        "action": action,
                        "job_id": str(job.id),
                        "heartbeat_age_seconds": heartbeat_age,
                    }
                )

    # Update parent root scan aggregate counts
    await _update_root_scan_aggregates(db)

    await db.flush()

    log.info(
        "startup_recovery_performed",
        current_worker_id=current_worker_id,
        dead_workers=len(dead_worker_ids),
        recovery_actions=len(recovery_log),
    )
    return {
        "current_worker_id": current_worker_id,
        "dead_workers_found": len(dead_worker_ids),
        "recovery_actions": recovery_log,
    }


async def _update_root_scan_aggregates(db: AsyncSession) -> None:
    result = await db.execute(
        select(RootScanJob).where(
            RootScanJob.status.in_(["monitoring_child_jobs", "spawning_child_jobs"])
        )
    )
    root_jobs = list(result.scalars().all())

    for root_job in root_jobs:
        child_result = await db.execute(
            select(WorkingCopyScanJob).where(
                WorkingCopyScanJob.root_scan_job_id == root_job.id
            )
        )
        children = list(child_result.scalars().all())

        completed = sum(
            1 for c in children if c.status in ("completed", "completed_with_warnings", "skipped")
        )
        failed = sum(1 for c in children if c.status == "failed")
        abandoned = sum(1 for c in children if c.status == "abandoned")

        root_job.completed_child_job_count = completed
        root_job.failed_child_job_count = failed
        root_job.abandoned_child_job_count = abandoned
