from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from workassistant.database import Base

if TYPE_CHECKING:
    from workassistant.models.logical_repositories import LogicalRepository
    from workassistant.models.commit_summaries import CommitSummary
    from workassistant.models.working_copies import WorkingCopy


class RepoCommitRegistry(Base):
    __tablename__ = "repo_commit_registry"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    logical_repository_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("logical_repositories.id"), nullable=False
    )
    commit_sha: Mapped[str] = mapped_column(String(40), nullable=False)
    author_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    author_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    commit_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    subject: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_status: Mapped[str] = mapped_column(String(50), nullable=False, default="discovered")
    summary_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("commit_summaries.id"), nullable=True
    )
    first_seen_working_copy_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("working_copies.id"), nullable=True
    )
    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    logical_repository: Mapped["LogicalRepository"] = relationship(
        "LogicalRepository", back_populates="commit_registry_entries"
    )
    commit_summary: Mapped[Optional["CommitSummary"]] = relationship(
        "CommitSummary", back_populates="commit_registry_entry", foreign_keys=[summary_id]
    )
    first_seen_working_copy: Mapped[Optional["WorkingCopy"]] = relationship(
        "WorkingCopy", back_populates="commit_registry_entries"
    )

    __table_args__ = (
        Index(
            "uq_repo_commit_registry_repo_sha",
            "logical_repository_id",
            "commit_sha",
            unique=True,
        ),
    )
