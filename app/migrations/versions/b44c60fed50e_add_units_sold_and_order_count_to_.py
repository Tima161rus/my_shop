"""add_units_sold_and_order_count_to_product_analytics

Revision ID: b44c60fed50e
Revises: 0f6d485ad17f
Create Date: 2025-12-04 23:05:53.526877

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b44c60fed50e'
down_revision: Union[str, Sequence[str], None] = '0f6d485ad17f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Добавляем новые колонки
    op.add_column('product_analytics',
        sa.Column('units_sold', sa.Integer(), server_default='0', nullable=False)
    )
    op.add_column('product_analytics',
        sa.Column('order_count', sa.Integer(), server_default='0', nullable=False)
    )
    
    # Переносим данные: предположим что purchase_count = units_sold
    # А order_count будем считать позже из order_items
    op.execute("UPDATE product_analytics SET units_sold = purchase_count")

def downgrade() -> None:
    # Удаляем колонки при откате
    op.drop_column('product_analytics', 'order_count')
    op.drop_column('product_analytics', 'units_sold')