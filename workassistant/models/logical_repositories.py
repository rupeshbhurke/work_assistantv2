from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from workassistant.database import Base

if TYPE_CHECKING:
    from workassistant.models.working_copies import WorkingCopy
    from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob
    from workassistant.models.repo_commit_registry import RepoCommitRegistry
    from workassistant.models.commit_summaries import CommitSummary
    from workassistant.models.file_blob_registry import FileBlobRegistry
    from workassistant.models.file_occurrences import FileOccurrence


class LogicalRepository(Base):
    __tablename__ = "logical_repositories"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    remote_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    normalized_remote_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    repo_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    provider: Mapped[str | None] = mapped_column(String(100), nullable=True)
    identity_source: Mapped[str] = mapped_column(String(50), nullable=False, default="unknown")
    identity_confidence: Mapped[str] = mapped_column(String(20), nullable=False, default="low")
    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    working_copies: Mapped[list["WorkingCopy"]] = relationship("WorkingCopy", back_populates="logical_repository")
    working_copy_scan_jobs: Mapped[list["WorkingCopyScanJob"]] = relationship(
        "WorkingCopyScanJob", back_populates="logical_repository"
    )
    commit_registry_entries: Mapped[list["RepoCommitRegistry"]] = relationship(
        "RepoCommitRegistry", back_populates="logical_repository"
    )
    commit_summaries: Mapped[list["CommitSummary"]] = relationship(
        "CommitSummary", back_populates="logical_repository"
    )
    file_blob_registry: Mapped[list["FileBlobRegistry"]] = relationship(
        "FileBlobRegistry", back_populates="logical_repository"
    )
    file_occurrences: Mapped[list["FileOccurrence"]] = relationship(
        "FileOccurrence", back_populates="logical_repository"
    )

    __table_args__ = (
        Index(
            "uq_logical_repositories_normalized_remote_url",
            "normalized_remote_url",
            unique=True,
            postgresql_where="normalized_remote_url IS NOT NULL",
        ),
    )
