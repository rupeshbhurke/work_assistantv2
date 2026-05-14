from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from workassistant.database import Base

if TYPE_CHECKING:
    from workassistant.models.logical_repositories import LogicalRepository
    from workassistant.models.root_locations import RootLocation
    from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob
    from workassistant.models.scan_checkpoints import ScanCheckpoint
    from workassistant.models.repo_commit_registry import RepoCommitRegistry
    from workassistant.models.file_occurrences import FileOccurrence


class WorkingCopy(Base):
    __tablename__ = "working_copies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    logical_repository_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("logical_repositories.id"), nullable=True
    )
    root_location_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("root_locations.id"), nullable=False
    )
    folder_path: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_folder_path: Mapped[str] = mapped_column(Text, nullable=False)
    folder_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    current_branch: Mapped[str | None] = mapped_column(String(255), nullable=True)
    current_head_sha: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_dirty: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_missing: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    missing_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_scanned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_successful_scan_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_successful_head_sha: Mapped[str | None] = mapped_column(String(40), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    logical_repository: Mapped[Optional["LogicalRepository"]] = relationship(
        "LogicalRepository", back_populates="working_copies"
    )
    root_location: Mapped["RootLocation"] = relationship("RootLocation", back_populates="working_copies")
    working_copy_scan_jobs: Mapped[list["WorkingCopyScanJob"]] = relationship(
        "WorkingCopyScanJob", back_populates="working_copy"
    )
    scan_checkpoints: Mapped[list["ScanCheckpoint"]] = relationship("ScanCheckpoint", back_populates="working_copy")
    commit_registry_entries: Mapped[list["RepoCommitRegistry"]] = relationship(
        "RepoCommitRegistry", back_populates="first_seen_working_copy"
    )
    file_occurrences: Mapped[list["FileOccurrence"]] = relationship("FileOccurrence", back_populates="working_copy")

    __table_args__ = (
        Index(
            "uq_working_copies_root_path",
            "root_location_id",
            "normalized_folder_path",
            unique=True,
        ),
    )
