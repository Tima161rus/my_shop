"""merge_branches

Revision ID: сгенерированный_id
Revises: 15ca6a8bd46e, 55902d807e71  # ← ВАЖНО: оба parent!
Create Date: 2025-12-04

"""
from typing import Sequence, Union


# revision identifiers, used by Alembic.
revision: str = 'сгенерированный_id'
down_revision: Union[str, Sequence[str], None] = ('15ca6a8bd46e', '55902d807e71')  # КОРТЕЖ!
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass