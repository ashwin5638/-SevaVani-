"""add pending review voice note status

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-30

"""
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE voicenotestatus ADD VALUE IF NOT EXISTS 'PENDING_REVIEW'")


def downgrade() -> None:
    op.execute(
        "UPDATE voice_notes SET status = 'EXTRACTED' WHERE status = 'PENDING_REVIEW'"
    )
    op.execute("ALTER TABLE voice_notes ALTER COLUMN status DROP DEFAULT")
    op.execute(
        "CREATE TYPE voicenotestatus_old AS ENUM "
        "('UPLOADED', 'TRANSCRIBED', 'EXTRACTED', 'CONFIRMED', 'FAILED')"
    )
    op.execute(
        "ALTER TABLE voice_notes "
        "ALTER COLUMN status TYPE voicenotestatus_old "
        "USING status::text::voicenotestatus_old"
    )
    op.execute("DROP TYPE voicenotestatus")
    op.execute("ALTER TYPE voicenotestatus_old RENAME TO voicenotestatus")
    op.execute(
        "ALTER TABLE voice_notes ALTER COLUMN status SET DEFAULT 'UPLOADED'"
    )
