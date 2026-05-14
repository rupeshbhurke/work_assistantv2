from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from workassistant.database import Base

if TYPE_CHECKING:
    from workassistant.models.logical_repositories import LogicalRepository
    from workassistant.models.file_occurrences import FileOccurrence


class FileBlobRegistry(Base):
    __tablename__ = "file_blob_registry"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    logical_repository_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("logical_repositories.id"), nullable=False
    )
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    language: Mapped[str | None] = mapped_column(String(100), nullable=True)
    index_status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending")
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    logical_repository: Mapped["LogicalRepository"] = relationship(
        "LogicalRepository", back_populates="file_blob_registry"
    )
    file_occurrences: Mapped[list["FileOccurrence"]] = relationship(
        "FileOccurrence", back_populates="file_blob"
    )

    __table_args__ = (
        Index(
            "uq_file_blob_registry_repo_hash",
            "logical_repository_id",
            "content_hash",
            unique=True,
        ),
    )
