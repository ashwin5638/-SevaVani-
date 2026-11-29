"""make worker phone optional

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-29

"""
from alembic import op
import sqlalchemy as sa

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column('workers', 'phone', existing_type=sa.String(length=20), nullable=True)


def downgrade() -> None:
    op.execute("UPDATE workers SET phone = 'unknown-' || id::text WHERE phone IS NULL")
    op.alter_column('workers', 'phone', existing_type=sa.String(length=20), nullable=False)
