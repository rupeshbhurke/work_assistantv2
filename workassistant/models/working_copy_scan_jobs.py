from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from workassistant.database import Base

if TYPE_CHECKING:
    from workassistant.models.root_scan_jobs import RootScanJob
    from workassistant.models.working_copies import WorkingCopy
    from workassistant.models.logical_repositories import LogicalRepository
    from workassistant.models.scan_workers import ScanWorker
    from workassistant.models.scan_checkpoints import ScanCheckpoint


class WorkingCopyScanJob(Base):
    __tablename__ = "working_copy_scan_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    root_scan_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("root_scan_jobs.id"), nullable=True
    )
    working_copy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("working_copies.id"), nullable=False
    )
    logical_repository_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("logical_repositories.id"), nullable=True
    )
    scan_mode: Mapped[str] = mapped_column(String(50), nullable=False, default="full_scan")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="queued")
    phase: Mapped[str | None] = mapped_column(String(50), nullable=True)
    worker_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    worker_pid: Mapped[int | None] = mapped_column(Integer, nullable=True)
    host_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_progress_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    scan_start_branch: Mapped[str | None] = mapped_column(String(255), nullable=True)
    scan_start_head_sha: Mapped[str | None] = mapped_column(String(40), nullable=True)
    checkpoint_summary: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    scan_worker_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("scan_workers.id"), nullable=True
    )

    root_scan_job: Mapped[Optional["RootScanJob"]] = relationship(
        "RootScanJob", back_populates="working_copy_scan_jobs"
    )
    working_copy: Mapped["WorkingCopy"] = relationship("WorkingCopy", back_populates="working_copy_scan_jobs")
    logical_repository: Mapped[Optional["LogicalRepository"]] = relationship(
        "LogicalRepository", back_populates="working_copy_scan_jobs"
    )
    scan_worker: Mapped[Optional["ScanWorker"]] = relationship(
        "ScanWorker", back_populates="working_copy_scan_jobs"
    )
    scan_checkpoints: Mapped[list["ScanCheckpoint"]] = relationship(
        "ScanCheckpoint", back_populates="working_copy_scan_job"
    )
