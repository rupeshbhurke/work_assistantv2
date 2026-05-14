from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from workassistant.database import Base

if TYPE_CHECKING:
    from workassistant.models.root_locations import RootLocation
    from workassistant.models.scan_workers import ScanWorker
    from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob


class RootScanJob(Base):
    __tablename__ = "root_scan_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    root_location_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("root_locations.id"), nullable=False
    )
    root_path: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="created")
    phase: Mapped[str | None] = mapped_column(String(50), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    worker_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    worker_pid: Mapped[int | None] = mapped_column(Integer, nullable=True)
    host_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_progress_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    discovered_repo_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    new_working_copy_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    changed_working_copy_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unchanged_working_copy_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    missing_working_copy_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    queued_child_job_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_child_job_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_child_job_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    abandoned_child_job_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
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

    root_location: Mapped["RootLocation"] = relationship("RootLocation", back_populates="root_scan_jobs")
    scan_worker: Mapped[Optional["ScanWorker"]] = relationship("ScanWorker", back_populates="root_scan_jobs")
    working_copy_scan_jobs: Mapped[list["WorkingCopyScanJob"]] = relationship(
        "WorkingCopyScanJob", back_populates="root_scan_job"
    )
