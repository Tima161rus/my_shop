"""empty_migration

Revision ID: 55902d807e71
Revises: предыдущий_id  # нужно узнать!
Create Date: 2025-12-04

"""
from typing import Sequence, Union


# revision identifiers, used by Alembic.
revision: str = '55902d807e71'
down_revision: Union[str, Sequence[str], None] = None  # Узнать предыдущий!
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
