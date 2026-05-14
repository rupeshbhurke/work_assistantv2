from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from workassistant.database import Base

if TYPE_CHECKING:
    from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob
    from workassistant.models.working_copies import WorkingCopy


class ScanCheckpoint(Base):
    __tablename__ = "scan_checkpoints"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    working_copy_scan_job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("working_copy_scan_jobs.id"), nullable=False
    )
    working_copy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("working_copies.id"), nullable=False
    )
    logical_repository_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("logical_repositories.id"), nullable=True
    )
    phase: Mapped[str] = mapped_column(String(50), nullable=False)
    checkpoint_type: Mapped[str] = mapped_column(String(50), nullable=False)
    checkpoint_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    checkpoint_value_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    processed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    working_copy_scan_job: Mapped["WorkingCopyScanJob"] = relationship(
        "WorkingCopyScanJob", back_populates="scan_checkpoints"
    )
    working_copy: Mapped["WorkingCopy"] = relationship("WorkingCopy", back_populates="scan_checkpoints")
