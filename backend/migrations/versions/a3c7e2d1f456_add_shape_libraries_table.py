"""add shape_libraries table

Revision ID: a3c7e2d1f456
Revises: 8495f5900d88
Create Date: 2026-03-21 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'a3c7e2d1f456'
down_revision: Union[str, None] = '8495f5900d88'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'shape_libraries',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('diagram_type', sa.String(length=50), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('icon', sa.String(length=255), nullable=False),
        sa.Column('default_data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('default_style', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('shape_libraries')
