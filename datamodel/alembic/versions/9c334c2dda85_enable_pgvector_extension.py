"""enable pgvector extension

Revision ID: 9c334c2dda85
Revises: a8b0c1d2e3f4
Create Date: 2026-12-10 20:08:44.796941

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9c334c2dda85"
down_revision: Union[str, Sequence[str], None] = "a8b0c1d2e3f4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS vector")
