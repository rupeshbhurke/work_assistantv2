from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from workassistant.models.commit_summaries import CommitSummary
from workassistant.models.repo_commit_registry import RepoCommitRegistry
from workassistant.models.scan_checkpoints import ScanCheckpoint
from workassistant.models.working_copies import WorkingCopy
from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob
from workassistant.utils.git import get_commits, get_working_copy_metadata
from workassistant.utils.logging import get_logger

log = get_logger(__name__)


async def save_checkpoint(
    db: AsyncSession,
    job: WorkingCopyScanJob,
    phase: str,
    checkpoint_type: str,
    checkpoint_key: str | None,
    value: dict,
    processed_count: int,
    total_count: int | None = None,
) -> None:
    result = await db.execute(
        select(ScanCheckpoint).where(
            ScanCheckpoint.working_copy_scan_job_id == job.id,
            ScanCheckpoint.phase == phase,
            ScanCheckpoint.checkpoint_type == checkpoint_type,
        )
    )
    cp = result.scalar_one_or_none()
    now = datetime.now(timezone.utc)

    if cp is None:
        cp = ScanCheckpoint(
            id=uuid.uuid4(),
            working_copy_scan_job_id=job.id,
            working_copy_id=job.working_copy_id,
            logical_repository_id=job.logical_repository_id,
            phase=phase,
            checkpoint_type=checkpoint_type,
            checkpoint_key=checkpoint_key,
            checkpoint_value_json=value,
            processed_count=processed_count,
            total_count=total_count,
        )
        db.add(cp)
    else:
        cp.checkpoint_key = checkpoint_key
        cp.checkpoint_value_json = value
        cp.processed_count = processed_count
        cp.total_count = total_count
        cp.updated_at = now

    job.checkpoint_summary = {
        "phase": phase,
        "processed_count": processed_count,
        "total_count": total_count,
        **value,
    }
    job.last_heartbeat_at = now
    await db.flush()

    log.info(
        "checkpoint_saved",
        job_id=str(job.id),
        phase=phase,
        processed_count=processed_count,
        total_count=total_count,
    )


async def claim_commit_for_processing(
    db: AsyncSession,
    logical_repository_id: uuid.UUID,
    commit_sha: str,
) -> RepoCommitRegistry | None:
    result = await db.execute(
        text(
            """
            UPDATE repo_commit_registry
            SET summary_status = 'processing',
                updated_at = now()
            WHERE logical_repository_id = :repo_id
              AND commit_sha = :sha
              AND summary_status IN ('pending', 'failed')
            RETURNING *
            """
        ),
        {"repo_id": logical_repository_id, "sha": commit_sha},
    )
    row = result.fetchone()
    if row is None:
        return None
    return await db.get(RepoCommitRegistry, row[0])


async def build_commit_worklist(
    db: AsyncSession,
    logical_repository_id: uuid.UUID,
    current_commits: list[dict],
) -> list[dict]:
    if not current_commits:
        return []

    current_shas = {c["sha"] for c in current_commits}

    # Find already processed commits for this logical repo
    result = await db.execute(
        select(RepoCommitRegistry.commit_sha).where(
            RepoCommitRegistry.logical_repository_id == logical_repository_id,
            RepoCommitRegistry.summary_status == "processed",
        )
    )
    processed_shas = {row[0] for row in result.fetchall()}

    # Find failed commits that can be retried
    result = await db.execute(
        select(RepoCommitRegistry.commit_sha).where(
            RepoCommitRegistry.logical_repository_id == logical_repository_id,
            RepoCommitRegistry.summary_status == "failed",
        )
    )
    failed_shas = {row[0] for row in result.fetchall()}

    worklist = []
    for commit in current_commits:
        sha = commit["sha"]
        if sha in processed_shas:
            continue  # Already done — deduplicated
        worklist.append(commit)

    # Add failed commits from current set only
    for sha in failed_shas:
        if sha in current_shas and sha not in {c["sha"] for c in worklist}:
            worklist.append({"sha": sha, "retry": True})

    return worklist


async def register_commits(
    db: AsyncSession,
    logical_repository_id: uuid.UUID,
    commits: list[dict],
    first_seen_working_copy_id: uuid.UUID,
) -> int:
    now = datetime.now(timezone.utc)
    new_count = 0
    for commit in commits:
        sha = commit["sha"]
        result = await db.execute(
            select(RepoCommitRegistry).where(
                RepoCommitRegistry.logical_repository_id == logical_repository_id,
                RepoCommitRegistry.commit_sha == sha,
            )
        )
        existing = result.scalar_one_or_none()
        if existing is None:
            entry = RepoCommitRegistry(
                id=uuid.uuid4(),
                logical_repository_id=logical_repository_id,
                commit_sha=sha,
                author_name=commit.get("author_name"),
                author_email=commit.get("author_email"),
                commit_date=commit.get("commit_date"),
                subject=commit.get("subject"),
                summary_status="pending",
                first_seen_working_copy_id=first_seen_working_copy_id,
                first_seen_at=now,
                last_seen_at=now,
            )
            db.add(entry)
            new_count += 1
        else:
            existing.last_seen_at = now

    if new_count > 0:
        await db.flush()

    return new_count


async def execute_working_copy_scan(
    db: AsyncSession,
    job: WorkingCopyScanJob,
    checkpoint_items: int = 50,
) -> None:
    now = datetime.now(timezone.utc)
    job.status = "running"
    job.started_at = job.started_at or now
    job.attempt_count += 1
    await db.flush()

    try:
        wc_result = await db.get(WorkingCopy, job.working_copy_id)
        if wc_result is None:
            raise ValueError(f"WorkingCopy {job.working_copy_id} not found")

        wc = wc_result

        # Phase: metadata
        job.phase = "metadata"
        job.last_heartbeat_at = datetime.now(timezone.utc)
        await db.flush()

        meta = get_working_copy_metadata(wc.folder_path)
        if not meta.get("is_valid"):
            raise RuntimeError(f"Invalid working copy: {meta.get('error')}")

        job.scan_start_branch = meta.get("branch")
        job.scan_start_head_sha = meta.get("head_sha")
        await db.flush()

        log.info(
            "worker_claimed_job",
            job_id=str(job.id),
            working_copy=wc.folder_path,
            branch=job.scan_start_branch,
            head_sha=job.scan_start_head_sha,
        )

        if job.logical_repository_id is None:
            job.status = "failed"
            job.error_message = "No logical_repository_id assigned"
            await db.flush()
            return

        # Phase: commit_discovery
        job.phase = "commit_discovery"
        job.last_heartbeat_at = datetime.now(timezone.utc)
        await db.flush()

        current_commits = get_commits(wc.folder_path)
        new_count = await register_commits(
            db,
            job.logical_repository_id,
            current_commits,
            job.working_copy_id,
        )
        log.info(
            "commit_discovery_completed",
            job_id=str(job.id),
            total_commits=len(current_commits),
            new_commits=new_count,
        )

        # Phase: commit_processing
        job.phase = "commit_processing"
        job.last_progress_at = datetime.now(timezone.utc)
        await db.flush()

        worklist = await build_commit_worklist(
            db, job.logical_repository_id, current_commits
        )

        log.info(
            "commit_processing_started",
            job_id=str(job.id),
            worklist_size=len(worklist),
        )

        processed = 0
        for i, commit in enumerate(worklist):
            sha = commit["sha"]

            # Claim commit atomically
            claimed = await claim_commit_for_processing(
                db, job.logical_repository_id, sha
            )
            if claimed is None:
                log.info(
                    "commit_skipped_already_processed",
                    job_id=str(job.id),
                    commit_sha=sha,
                )
                continue

            try:
                summary_text = await _summarize_commit(db, wc.folder_path, sha)

                summary = CommitSummary(
                    id=uuid.uuid4(),
                    logical_repository_id=job.logical_repository_id,
                    commit_sha=sha,
                    summary_text=summary_text,
                )
                db.add(summary)
                await db.flush()

                claimed.summary_status = "processed"
                claimed.summary_id = summary.id
                claimed.processed_at = datetime.now(timezone.utc)
                processed += 1

                log.info(
                    "commit_processed",
                    job_id=str(job.id),
                    commit_sha=sha,
                    worker_id=job.worker_id,
                )
            except Exception as e:
                claimed.summary_status = "failed"
                claimed.error_message = str(e)
                log.warning(
                    "commit_processing_failed",
                    job_id=str(job.id),
                    commit_sha=sha,
                    error=str(e),
                )

            await db.flush()

            # Checkpoint every N items
            if (i + 1) % checkpoint_items == 0:
                job.last_heartbeat_at = datetime.now(timezone.utc)
                job.last_progress_at = datetime.now(timezone.utc)
                await save_checkpoint(
                    db, job, "commit_processing", "chunk",
                    sha,
                    {"last_processed_commit_sha": sha},
                    processed, len(worklist),
                )

        # Phase: finalize
        job.phase = "finalize"
        job.last_heartbeat_at = datetime.now(timezone.utc)
        await db.flush()

        # Check if HEAD changed during scan
        end_meta = get_working_copy_metadata(wc.folder_path)
        if end_meta.get("head_sha") != job.scan_start_head_sha:
            job.status = "completed_with_warnings"
            job.error_message = (
                f"HEAD changed during scan: started at {job.scan_start_head_sha}, "
                f"ended at {end_meta.get('head_sha')}"
            )
            log.info(
                "head_changed_during_scan",
                job_id=str(job.id),
                start_sha=job.scan_start_head_sha,
                end_sha=end_meta.get("head_sha"),
            )
        else:
            job.status = "completed"

        job.completed_at = datetime.now(timezone.utc)

        wc.last_scanned_at = job.completed_at
        wc.last_successful_scan_at = job.completed_at
        wc.last_successful_head_sha = job.scan_start_head_sha

        await db.flush()

        log.info(
            "job_completed",
            job_id=str(job.id),
            status=job.status,
            processed_commits=processed,
        )

    except Exception as e:
        job.status = "failed"
        job.error_message = str(e)
        job.completed_at = datetime.now(timezone.utc)
        await db.flush()
        log.error(
            "job_failed",
            job_id=str(job.id),
            error=str(e),
        )
        raise


async def _summarize_commit(db: AsyncSession, repo_path: str, commit_sha: str) -> str:
    # Placeholder — real implementation calls the AI model via Agno
    # Returns a stub summary for now; replaced in Phase 7
    return f"Summary placeholder for commit {commit_sha[:8]}"
