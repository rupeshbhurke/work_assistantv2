"""Initial schema

Revision ID: 0001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "root_locations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("normalized_path", sa.Text(), nullable=False),
        sa.Column("display_name", sa.String(255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("last_scanned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("path"),
        sa.UniqueConstraint("normalized_path"),
    )

    op.create_table(
        "logical_repositories",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("remote_url", sa.Text(), nullable=True),
        sa.Column("normalized_remote_url", sa.Text(), nullable=True),
        sa.Column("repo_name", sa.String(255), nullable=True),
        sa.Column("provider", sa.String(100), nullable=True),
        sa.Column("identity_source", sa.String(50), nullable=False, server_default="unknown"),
        sa.Column("identity_confidence", sa.String(20), nullable=False, server_default="low"),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_logical_repositories_normalized_remote_url",
        "logical_repositories",
        ["normalized_remote_url"],
        unique=True,
        postgresql_where=sa.text("normalized_remote_url IS NOT NULL"),
    )

    op.create_table(
        "scan_workers",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("worker_id", sa.String(255), nullable=False),
        sa.Column("host_name", sa.String(255), nullable=True),
        sa.Column("process_id", sa.Integer(), nullable=True),
        sa.Column("container_id", sa.String(128), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="starting"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("worker_id"),
    )

    op.create_table(
        "working_copies",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "logical_repository_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("logical_repositories.id"),
            nullable=True,
        ),
        sa.Column(
            "root_location_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("root_locations.id"),
            nullable=False,
        ),
        sa.Column("folder_path", sa.Text(), nullable=False),
        sa.Column("normalized_folder_path", sa.Text(), nullable=False),
        sa.Column("folder_name", sa.String(255), nullable=True),
        sa.Column("current_branch", sa.String(255), nullable=True),
        sa.Column("current_head_sha", sa.String(40), nullable=True),
        sa.Column("is_dirty", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("is_missing", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("missing_since", sa.DateTime(timezone=True), nullable=True),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_scanned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_successful_scan_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_successful_head_sha", sa.String(40), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="active"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_working_copies_root_path",
        "working_copies",
        ["root_location_id", "normalized_folder_path"],
        unique=True,
    )

    op.create_table(
        "root_scan_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "root_location_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("root_locations.id"),
            nullable=False,
        ),
        sa.Column(
            "scan_worker_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("scan_workers.id"),
            nullable=True,
        ),
        sa.Column("root_path", sa.Text(), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default="created"),
        sa.Column("phase", sa.String(50), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("worker_id", sa.String(255), nullable=True),
        sa.Column("worker_pid", sa.Integer(), nullable=True),
        sa.Column("host_name", sa.String(255), nullable=True),
        sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_progress_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("discovered_repo_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("new_working_copy_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("changed_working_copy_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "unchanged_working_copy_count", sa.Integer(), nullable=False, server_default="0"
        ),
        sa.Column("missing_working_copy_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("queued_child_job_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completed_child_job_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_child_job_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("abandoned_child_job_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "commit_summaries",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "logical_repository_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("logical_repositories.id"),
            nullable=False,
        ),
        sa.Column("commit_sha", sa.String(40), nullable=False),
        sa.Column("summary_text", sa.Text(), nullable=True),
        sa.Column("model_name", sa.String(100), nullable=True),
        sa.Column("input_token_count", sa.Integer(), nullable=True),
        sa.Column("output_token_count", sa.Integer(), nullable=True),
        sa.Column("cost", sa.Numeric(12, 8), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_commit_summaries_repo_sha",
        "commit_summaries",
        ["logical_repository_id", "commit_sha"],
        unique=True,
    )

    op.create_table(
        "repo_commit_registry",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "logical_repository_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("logical_repositories.id"),
            nullable=False,
        ),
        sa.Column("commit_sha", sa.String(40), nullable=False),
        sa.Column("author_name", sa.String(255), nullable=True),
        sa.Column("author_email", sa.String(255), nullable=True),
        sa.Column("commit_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("subject", sa.Text(), nullable=True),
        sa.Column(
            "summary_status", sa.String(50), nullable=False, server_default="discovered"
        ),
        sa.Column(
            "summary_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("commit_summaries.id"),
            nullable=True,
        ),
        sa.Column(
            "first_seen_working_copy_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("working_copies.id"),
            nullable=True,
        ),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_repo_commit_registry_repo_sha",
        "repo_commit_registry",
        ["logical_repository_id", "commit_sha"],
        unique=True,
    )

    op.create_table(
        "file_blob_registry",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "logical_repository_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("logical_repositories.id"),
            nullable=False,
        ),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=True),
        sa.Column("language", sa.String(100), nullable=True),
        sa.Column("index_status", sa.String(50), nullable=False, server_default="pending"),
        sa.Column("indexed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_file_blob_registry_repo_hash",
        "file_blob_registry",
        ["logical_repository_id", "content_hash"],
        unique=True,
    )

    op.create_table(
        "working_copy_scan_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "root_scan_job_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("root_scan_jobs.id"),
            nullable=True,
        ),
        sa.Column(
            "working_copy_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("working_copies.id"),
            nullable=False,
        ),
        sa.Column(
            "logical_repository_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("logical_repositories.id"),
            nullable=True,
        ),
        sa.Column(
            "scan_worker_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("scan_workers.id"),
            nullable=True,
        ),
        sa.Column("scan_mode", sa.String(50), nullable=False, server_default="full_scan"),
        sa.Column("status", sa.String(50), nullable=False, server_default="queued"),
        sa.Column("phase", sa.String(50), nullable=True),
        sa.Column("worker_id", sa.String(255), nullable=True),
        sa.Column("worker_pid", sa.Integer(), nullable=True),
        sa.Column("host_name", sa.String(255), nullable=True),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_progress_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("scan_start_branch", sa.String(255), nullable=True),
        sa.Column("scan_start_head_sha", sa.String(40), nullable=True),
        sa.Column("checkpoint_summary", postgresql.JSONB(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "scan_checkpoints",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "working_copy_scan_job_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("working_copy_scan_jobs.id"),
            nullable=False,
        ),
        sa.Column(
            "working_copy_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("working_copies.id"),
            nullable=False,
        ),
        sa.Column(
            "logical_repository_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("logical_repositories.id"),
            nullable=True,
        ),
        sa.Column("phase", sa.String(50), nullable=False),
        sa.Column("checkpoint_type", sa.String(50), nullable=False),
        sa.Column("checkpoint_key", sa.String(255), nullable=True),
        sa.Column("checkpoint_value_json", postgresql.JSONB(), nullable=True),
        sa.Column("processed_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_count", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "file_occurrences",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "working_copy_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("working_copies.id"),
            nullable=False,
        ),
        sa.Column(
            "logical_repository_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("logical_repositories.id"),
            nullable=False,
        ),
        sa.Column(
            "file_blob_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("file_blob_registry.id"),
            nullable=True,
        ),
        sa.Column("head_sha", sa.String(40), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_file_occurrences_wc_head_path",
        "file_occurrences",
        ["working_copy_id", "head_sha", "file_path"],
        unique=True,
    )

    op.create_table(
        "conversations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(255), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="active"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "chat_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "conversation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("conversations.id"),
            nullable=False,
        ),
        sa.Column("role", sa.String(50), nullable=False),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("tool_calls", postgresql.JSONB(), nullable=True),
        sa.Column("tool_call_id", sa.String(255), nullable=True),
        sa.Column("model_name", sa.String(100), nullable=True),
        sa.Column("input_token_count", sa.String(20), nullable=True),
        sa.Column("output_token_count", sa.String(20), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "conversation_state",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "conversation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("conversations.id"),
            nullable=False,
        ),
        sa.Column(
            "active_root_scan_job_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("root_scan_jobs.id"),
            nullable=True,
        ),
        sa.Column(
            "active_working_copy_scan_job_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("working_copy_scan_jobs.id"),
            nullable=True,
        ),
        sa.Column("active_root_path", sa.Text(), nullable=True),
        sa.Column(
            "active_working_copy_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("working_copies.id"),
            nullable=True,
        ),
        sa.Column(
            "active_logical_repository_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("logical_repositories.id"),
            nullable=True,
        ),
        sa.Column("last_user_intent", sa.String(255), nullable=True),
        sa.Column("last_tool_called", sa.String(255), nullable=True),
        sa.Column("last_tool_result_summary", sa.Text(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("conversation_id"),
    )


def downgrade() -> None:
    op.drop_table("conversation_state")
    op.drop_table("chat_messages")
    op.drop_table("conversations")
    op.drop_index("uq_file_occurrences_wc_head_path", table_name="file_occurrences")
    op.drop_table("file_occurrences")
    op.drop_table("scan_checkpoints")
    op.drop_table("working_copy_scan_jobs")
    op.drop_index("uq_file_blob_registry_repo_hash", table_name="file_blob_registry")
    op.drop_table("file_blob_registry")
    op.drop_index("uq_repo_commit_registry_repo_sha", table_name="repo_commit_registry")
    op.drop_table("repo_commit_registry")
    op.drop_index("uq_commit_summaries_repo_sha", table_name="commit_summaries")
    op.drop_table("commit_summaries")
    op.drop_table("root_scan_jobs")
    op.drop_index("uq_working_copies_root_path", table_name="working_copies")
    op.drop_table("working_copies")
    op.drop_table("scan_workers")
    op.drop_index(
        "uq_logical_repositories_normalized_remote_url",
        table_name="logical_repositories",
    )
    op.drop_table("logical_repositories")
    op.drop_table("root_locations")
