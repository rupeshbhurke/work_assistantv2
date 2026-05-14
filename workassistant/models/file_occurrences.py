from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from workassistant.database import Base

if TYPE_CHECKING:
    from workassistant.models.working_copies import WorkingCopy
    from workassistant.models.logical_repositories import LogicalRepository
    from workassistant.models.file_blob_registry import FileBlobRegistry


class FileOccurrence(Base):
    __tablename__ = "file_occurrences"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    working_copy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("working_copies.id"), nullable=False
    )
    logical_repository_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("logical_repositories.id"), nullable=False
    )
    file_blob_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("file_blob_registry.id"), nullable=True
    )
    head_sha: Mapped[str] = mapped_column(String(40), nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    working_copy: Mapped["WorkingCopy"] = relationship("WorkingCopy", back_populates="file_occurrences")
    logical_repository: Mapped["LogicalRepository"] = relationship(
        "LogicalRepository", back_populates="file_occurrences"
    )
    file_blob: Mapped[Optional["FileBlobRegistry"]] = relationship("FileBlobRegistry", back_populates="file_occurrences")

    __table_args__ = (
        Index(
            "uq_file_occurrences_wc_head_path",
            "working_copy_id",
            "head_sha",
            "file_path",
            unique=True,
        ),
    )
