from __future__ import annotations

import uuid
from datetime import datetime, timezone

import psutil
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from workassistant.config import get_settings
from workassistant.models.scan_workers import ScanWorker
from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob
from workassistant.utils.logging import get_logger

log = get_logger(__name__)


def _seconds_since(dt: datetime | None) -> float | None:
    if dt is None:
        return None
    now = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return (now - dt).total_seconds()


def _pid_alive(pid: int | None) -> bool:
    if pid is None:
        return False
    try:
        return psutil.pid_exists(pid)
    except Exception:
        return False


async def check_scan_process_health(
    db: AsyncSession,
    job_id: uuid.UUID | None = None,
) -> list[dict]:
    settings = get_settings()
    stale_threshold = settings.worker_stale_heartbeat_seconds

    if job_id is not None:
        result = await db.execute(
            select(WorkingCopyScanJob).where(WorkingCopyScanJob.id == job_id)
        )
        jobs = [result.scalar_one_or_none()]
        if jobs[0] is None:
            return [{"error": f"Job {job_id} not found"}]
    else:
        result = await db.execute(
            select(WorkingCopyScanJob).where(
                WorkingCopyScanJob.status.in_(["claimed", "running", "resuming"])
            )
        )
        jobs = list(result.scalars().all())

    health_records = []
    for job in jobs:
        if job is None:
            continue

        worker_heartbeat_age = _seconds_since(job.last_heartbeat_at)
        job_heartbeat_age = _seconds_since(job.last_heartbeat_at)
        physical_alive = _pid_alive(job.worker_pid)

        # Determine effective status
        db_status = job.status
        if db_status in ("completed", "failed", "cancelled", "skipped", "abandoned"):
            effective_status = db_status
            recommended_action = "none"
        elif db_status == "queued":
            effective_status = "queued"
            recommended_action = "wait"
        elif db_status in ("claimed", "running", "resuming"):
            if worker_heartbeat_age is None:
                effective_status = "unknown"
                recommended_action = "investigate"
            elif worker_heartbeat_age < stale_threshold:
                effective_status = "actually_running"
                recommended_action = "none"
            else:
                if physical_alive:
                    effective_status = "no_progress"
                    recommended_action = "investigate"
                else:
                    effective_status = "abandoned"
                    recommended_action = "resume"
        else:
            effective_status = "unknown"
            recommended_action = "investigate"

        record = {
            "job_id": str(job.id),
            "db_status": db_status,
            "phase": job.phase,
            "worker_id": job.worker_id,
            "worker_heartbeat_age_seconds": worker_heartbeat_age,
            "job_heartbeat_age_seconds": job_heartbeat_age,
            "physical_process_alive": physical_alive,
            "effective_status": effective_status,
            "recommended_action": recommended_action,
        }
        health_records.append(record)

        log.debug(
            "scan_health_check",
            job_id=str(job.id),
            effective_status=effective_status,
            recommended_action=recommended_action,
        )

    return health_records


async def check_worker_health(db: AsyncSession) -> list[dict]:
    settings = get_settings()
    stale_threshold = settings.worker_stale_heartbeat_seconds

    result = await db.execute(
        select(ScanWorker).where(ScanWorker.status.in_(["starting", "active"]))
    )
    workers = list(result.scalars().all())

    records = []
    for worker in workers:
        heartbeat_age = _seconds_since(worker.last_heartbeat_at)
        physical_alive = _pid_alive(worker.process_id)

        if heartbeat_age is not None and heartbeat_age > stale_threshold:
            effective = "stale" if physical_alive else "dead"
        elif physical_alive:
            effective = "active"
        else:
            effective = "dead"

        records.append(
            {
                "worker_id": worker.worker_id,
                "host_name": worker.host_name,
                "process_id": worker.process_id,
                "status": worker.status,
                "heartbeat_age_seconds": heartbeat_age,
                "physical_alive": physical_alive,
                "effective_status": effective,
            }
        )
    return records


async def mark_stale_workers_dead(db: AsyncSession) -> list[str]:
    settings = get_settings()
    stale_threshold = settings.worker_stale_heartbeat_seconds
    now = datetime.now(timezone.utc)

    result = await db.execute(
        select(ScanWorker).where(ScanWorker.status.in_(["starting", "active"]))
    )
    workers = list(result.scalars().all())

    marked_dead = []
    for worker in workers:
        heartbeat_age = _seconds_since(worker.last_heartbeat_at)
        physical_alive = _pid_alive(worker.process_id)

        if (heartbeat_age is not None and heartbeat_age > stale_threshold) and not physical_alive:
            worker.status = "dead"
            worker.updated_at = now
            marked_dead.append(worker.worker_id)
            log.info("worker_marked_dead", worker_id=worker.worker_id, heartbeat_age=heartbeat_age)

    if marked_dead:
        await db.flush()

    return marked_dead
