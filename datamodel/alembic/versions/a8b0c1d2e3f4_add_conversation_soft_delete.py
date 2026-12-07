"""Add soft-delete state to conversation metadata.

Checkpoint rows are intentionally retained when a conversation is soft-deleted.
They require a separate, retention-aware cleanup process and are not removed by
this migration or by the DELETE API.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a8b0c1d2e3f4"
down_revision: str | Sequence[str] | None = "c47aa533349c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "conversations",
        sa.Column(
            "is_deleted",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        schema="public",
    )


def downgrade() -> None:
    op.drop_column("conversations", "is_deleted", schema="public")
