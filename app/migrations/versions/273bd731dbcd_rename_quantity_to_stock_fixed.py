"""rename_quantity_to_stock_fixed

Revision ID: новый_id
Revises: 15ca6a8bd46e
Create Date: 2025-12-04 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'новый_id_замените_на_фактический'
down_revision: Union[str, Sequence[str], None] = '15ca6a8bd46e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Переименовываем quantity в stock в таблице products
    op.alter_column(
        'products',
        'quantity',
        new_column_name='stock',
        existing_type=sa.Integer(),
        existing_nullable=False,
        existing_server_default=sa.text('1')
    )
    
    # Если нужно переименовать quantity в других таблицах, добавьте здесь
    # Например, для cart_items:
    # op.alter_column(
    #     'cart_items',
    #     'quantity',
    #     new_column_name='quantity',
    #     existing_type=sa.Integer(),
    #     existing_nullable=False,
    #     existing_server_default=sa.text('1')
    # )
    
    # Или для carts, если нужно:
    # op.alter_column(
    #     'carts',
    #     'quantity',
    #     new_column_name='total_items',
    #     existing_type=sa.Integer(),
    #     existing_nullable=False,
    #     existing_server_default=sa.text('0')
    # )


def downgrade() -> None:
    """Downgrade schema."""
    # Возвращаем обратно stock в quantity в таблице products
    op.alter_column(
        'products',
        'stock',
        new_column_name='quantity',
        existing_type=sa.Integer(),
        existing_nullable=False,
        existing_server_default=sa.text('1')
    )
    
    # И обратно для других таблиц, если меняли:
    # op.alter_column(
    #     'cart_items',
    #     'quantity',
    #     new_column_name='quantity',
    #     existing_type=sa.Integer(),
    #     existing_nullable=False,
    #     existing_server_default=sa.text('1')
    # )