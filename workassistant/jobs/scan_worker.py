from __future__ import annotations

import asyncio
import os
import signal
import socket
import uuid
from datetime import UTC, datetime

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from workassistant.config import get_settings
from workassistant.database import AsyncSessionLocal
from workassistant.jobs.recovery import recover_interrupted_scans
from workassistant.jobs.scan_executor import execute_working_copy_scan
from workassistant.models.scan_workers import ScanWorker
from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob
from workassistant.utils.logging import configure_logging, get_logger

log = get_logger(__name__)

_shutdown = False


def _make_worker_id() -> str:
    hostname = socket.gethostname()
    pid = os.getpid()
    uid = uuid.uuid4().hex[:8]
    ts = int(datetime.now(UTC).timestamp())
    return f"{hostname}-{pid}-{uid}-{ts}"


async def register_worker(db: AsyncSession, worker_id: str) -> ScanWorker:
    now = datetime.now(UTC)
    worker = ScanWorker(
        id=uuid.uuid4(),
        worker_id=worker_id,
        host_name=socket.gethostname(),
        process_id=os.getpid(),
        container_id=os.environ.get("HOSTNAME"),
        started_at=now,
        last_heartbeat_at=now,
        status="starting",
    )
    db.add(worker)
    await db.commit()
    log.info("worker_registered", worker_id=worker_id, pid=os.getpid())
    return worker


async def update_worker_heartbeat(worker_id: str) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(ScanWorker).where(ScanWorker.worker_id == worker_id)
        )
        worker = result.scalar_one_or_none()
        if worker:
            worker.last_heartbeat_at = datetime.now(UTC)
            worker.status = "active"
            await db.commit()


async def set_worker_status(worker_id: str, status: str) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(ScanWorker).where(ScanWorker.worker_id == worker_id)
        )
        worker = result.scalar_one_or_none()
        if worker:
            worker.status = status
            await db.commit()


async def claim_next_job(db: AsyncSession, worker_id: str, worker_pid: int) -> WorkingCopyScanJob | None:
    now = datetime.now(UTC)
    host_name = socket.gethostname()

    result = await db.execute(
        text(
            """
            UPDATE working_copy_scan_jobs
            SET status = 'claimed',
                worker_id = :worker_id,
                worker_pid = :worker_pid,
                host_name = :host_name,
                last_heartbeat_at = :now,
                started_at = COALESCE(started_at, :now),
                updated_at = :now
            WHERE id = (
                SELECT id FROM working_copy_scan_jobs
                WHERE status IN ('queued', 'retry_pending')
                ORDER BY created_at
                FOR UPDATE SKIP LOCKED
                LIMIT 1
            )
            RETURNING id
            """
        ),
        {
            "worker_id": worker_id,
            "worker_pid": worker_pid,
            "host_name": host_name,
            "now": now,
        },
    )
    row = result.fetchone()
    if row is None:
        return None

    await db.commit()
    job = await db.get(WorkingCopyScanJob, row[0])
    if job:
        log.info(
            "worker_claimed_job",
            worker_id=worker_id,
            job_id=str(job.id),
            working_copy_id=str(job.working_copy_id),
        )
    return job


async def _heartbeat_loop(worker_id: str, interval: int) -> None:
    while not _shutdown:
        try:
            await update_worker_heartbeat(worker_id)
            log.debug("worker_heartbeat", worker_id=worker_id)
        except Exception as e:
            log.warning("worker_heartbeat_error", worker_id=worker_id, error=str(e))
        await asyncio.sleep(interval)


async def _process_jobs(worker_id: str, settings) -> None:
    pid = os.getpid()
    while not _shutdown:
        async with AsyncSessionLocal() as db:
            job = await claim_next_job(db, worker_id, pid)

        if job is None:
            await asyncio.sleep(5)
            continue

        try:
            async with AsyncSessionLocal() as db:
                current_job = await db.get(WorkingCopyScanJob, job.id)
                if current_job is None:
                    raise RuntimeError(f"Job {job.id} disappeared before execution")
                await execute_working_copy_scan(
                    db, current_job,
                    checkpoint_items=settings.scan_checkpoint_items,
                )
                await db.commit()
        except Exception as e:
            log.error(
                "job_execution_error",
                job_id=str(job.id),
                worker_id=worker_id,
                error=str(e),
            )
            async with AsyncSessionLocal() as db:
                failed_job = await db.get(WorkingCopyScanJob, job.id)
                if failed_job and failed_job.status not in ("failed", "completed", "completed_with_warnings"):
                    failed_job.status = "failed"
                    failed_job.error_message = str(e)
                    failed_job.completed_at = datetime.now(UTC)
                    await db.commit()


async def run_worker() -> None:
    global _shutdown
    configure_logging()
    settings = get_settings()
    worker_id = _make_worker_id()

    def _handle_signal(sig, frame):
        global _shutdown
        log.info("worker_shutdown_signal", worker_id=worker_id, signal=sig)
        _shutdown = True

    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    async with AsyncSessionLocal() as db:
        await register_worker(db, worker_id)

    # Startup recovery
    async with AsyncSessionLocal() as db:
        recovery_result = await recover_interrupted_scans(
            db, worker_id, settings.worker_stale_heartbeat_seconds
        )
        await db.commit()
        log.info("startup_recovery_performed", **recovery_result)

    await set_worker_status(worker_id, "active")

    n_workers = settings.scan_workers
    log.info("worker_pool_starting", worker_id=worker_id, pool_size=n_workers)

    heartbeat_task = asyncio.create_task(
        _heartbeat_loop(worker_id, settings.scan_heartbeat_interval_seconds)
    )

    worker_tasks = [
        asyncio.create_task(_process_jobs(worker_id, settings))
        for _ in range(n_workers)
    ]

    await asyncio.gather(heartbeat_task, *worker_tasks)

    await set_worker_status(worker_id, "stopped")
    log.info("worker_stopped", worker_id=worker_id)


def main() -> None:
    asyncio.run(run_worker())


if __name__ == "__main__":
    main()
