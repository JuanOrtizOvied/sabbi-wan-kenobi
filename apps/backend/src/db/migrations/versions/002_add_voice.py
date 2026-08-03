"""add tier column and voice_conversations/voice_messages tables

Revision ID: 002
Revises: 001
Create Date: 2026-08-02

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: str | None = "001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("tier", sa.String(), nullable=False, server_default="free"),
    )

    op.create_table(
        "voice_conversations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("thread_id", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_voice_conversations"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_voice_conversations_user_id_users",
            ondelete="CASCADE",
        ),
    )
    op.create_index("idx_voice_conversations_user", "voice_conversations", ["user_id"])

    op.create_table(
        "voice_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("conversation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("transcript", sa.Text(), nullable=False),
        sa.Column("s3_audio_key", sa.String(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_voice_messages"),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["voice_conversations.id"],
            name="fk_voice_messages_conversation_id_voice_conversations",
            ondelete="CASCADE",
        ),
    )
    op.create_index("idx_voice_messages_conversation", "voice_messages", ["conversation_id"])


def downgrade() -> None:
    op.drop_index("idx_voice_messages_conversation", table_name="voice_messages")
    op.drop_table("voice_messages")
    op.drop_index("idx_voice_conversations_user", table_name="voice_conversations")
    op.drop_table("voice_conversations")
    op.drop_column("users", "tier")
