"""add server default UUID to categories and products IDs

Revision ID: b6c1d9e8a742
Revises: fabe6b13ad6d
Create Date: 2026-12-19 10:59:59

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'b6c1d9e8a742'
down_revision = 'fabe6b13ad6d'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column(
        'categories',
        'id',
        existing_type=postgresql.UUID(),
        existing_nullable=False,
        server_default=sa.text('gen_random_uuid()'),
    )
    op.alter_column(
        'products',
        'id',
        existing_type=postgresql.UUID(),
        existing_nullable=False,
        server_default=sa.text('gen_random_uuid()'),
    )


def downgrade():
    op.alter_column(
        'categories',
        'id',
        existing_type=postgresql.UUID(),
        existing_nullable=False,
        server_default=None,
    )
    op.alter_column(
        'products',
        'id',
        existing_type=postgresql.UUID(),
        existing_nullable=False,
        server_default=None,
    )
