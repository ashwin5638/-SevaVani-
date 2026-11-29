"""add worker email and password

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-29

"""
from alembic import op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('workers', sa.Column('email', sa.String(length=255), nullable=True))
    op.add_column('workers', sa.Column('hashed_password', sa.String(length=255), nullable=True))
    op.create_index('ix_workers_email', 'workers', ['email'], unique=True)


def downgrade() -> None:
    op.drop_index('ix_workers_email', table_name='workers')
    op.drop_column('workers', 'hashed_password')
    op.drop_column('workers', 'email')
