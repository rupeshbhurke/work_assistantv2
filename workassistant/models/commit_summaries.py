from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from workassistant.database import Base

if TYPE_CHECKING:
    from workassistant.models.logical_repositories import LogicalRepository
    from workassistant.models.repo_commit_registry import RepoCommitRegistry


class CommitSummary(Base):
    __tablename__ = "commit_summaries"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    logical_repository_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("logical_repositories.id"), nullable=False
    )
    commit_sha: Mapped[str] = mapped_column(String(40), nullable=False)
    summary_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    input_token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 8), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    logical_repository: Mapped["LogicalRepository"] = relationship(
        "LogicalRepository", back_populates="commit_summaries"
    )
    commit_registry_entry: Mapped[Optional["RepoCommitRegistry"]] = relationship(
        "RepoCommitRegistry",
        back_populates="commit_summary",
        foreign_keys="RepoCommitRegistry.summary_id",
    )

    __table_args__ = (
        Index(
            "uq_commit_summaries_repo_sha",
            "logical_repository_id",
            "commit_sha",
            unique=True,
        ),
    )
