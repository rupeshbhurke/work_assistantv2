from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from workassistant.database import Base

if TYPE_CHECKING:
    from workassistant.models.conversations import Conversation
    from workassistant.models.root_scan_jobs import RootScanJob
    from workassistant.models.working_copy_scan_jobs import WorkingCopyScanJob
    from workassistant.models.working_copies import WorkingCopy
    from workassistant.models.logical_repositories import LogicalRepository


class ConversationState(Base):
    __tablename__ = "conversation_state"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False, unique=True
    )
    active_root_scan_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("root_scan_jobs.id"), nullable=True
    )
    active_working_copy_scan_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("working_copy_scan_jobs.id"), nullable=True
    )
    active_root_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    active_working_copy_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("working_copies.id"), nullable=True
    )
    active_logical_repository_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("logical_repositories.id"), nullable=True
    )
    last_user_intent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_tool_called: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_tool_result_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    conversation: Mapped["Conversation"] = relationship("Conversation", back_populates="state")
