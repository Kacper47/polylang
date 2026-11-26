"""add sets.demo, drop sets.frequency

Revision ID: 0f159d5ed6c4
Revises: e3e4e1dce76c
Create Date: 2026-11-27 12:17:13.999265

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0f159d5ed6c4"
down_revision: str | Sequence[str] | None = "e3e4e1dce76c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Mark sets made by the offline mock provider; drop the removed frequency option."""
    op.add_column("sets", sa.Column("demo", sa.Boolean(), server_default="false", nullable=False))
    # Sets generated before this migration: demo if their calls came from the mock provider.
    op.execute(
        "UPDATE sets SET demo = true WHERE id IN "
        "(SELECT set_id FROM generations WHERE provider = 'mock' AND set_id IS NOT NULL)"
    )
    op.drop_column("sets", "frequency")


def downgrade() -> None:
    op.add_column(
        "sets",
        sa.Column("frequency", sa.String(length=16), server_default="common", nullable=False),
    )
    op.drop_column("sets", "demo")
