"""create_product_analytics_table

Revision ID: 02709fafd2e9
Revises: 55902d807e71
Create Date: 2025-12-04 14:30:47.374466

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '02709fafd2e9'
down_revision: Union[str, Sequence[str], None] = '55902d807e71'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # ### Создание таблицы product_analytics ###
    op.create_table('product_analytics',
        sa.Column('product_id', sa.Integer(), nullable=False),
        sa.Column('view_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('purchase_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('cart_add_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('wishlist_count', sa.Integer(), server_default='0', nullable=False),
        
        # Временные метки
        sa.Column('first_viewed_at', sa.DateTime(), nullable=True),
        sa.Column('last_viewed_at', sa.DateTime(), nullable=True),
        sa.Column('first_purchased_at', sa.DateTime(), nullable=True),
        sa.Column('last_purchased_at', sa.DateTime(), nullable=True),
        
        # Финансовая аналитика
        sa.Column('total_revenue', sa.Numeric(precision=12, scale=2), 
                  server_default='0.00', nullable=False),
        sa.Column('avg_order_value', sa.Numeric(precision=10, scale=2), nullable=True),
        
        # Технические поля
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        
        # Внешний ключ и первичный ключ
        sa.ForeignKeyConstraint(['product_id'], ['products.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('product_id')
    )
    
    # ### Создание индексов ###
    op.create_index(
        'idx_product_analytics_view_count', 
        'product_analytics', 
        ['view_count']
    )
    op.create_index(
        'idx_product_analytics_purchase_count', 
        'product_analytics', 
        ['purchase_count']
    )
    op.create_index(
        'idx_product_analytics_last_viewed', 
        'product_analytics', 
        ['last_viewed_at']
    )
    op.create_index(
        'idx_product_analytics_last_purchased', 
        'product_analytics', 
        ['last_purchased_at']
    )
    
    # ### Создание записей аналитики для существующих товаров ###
    op.execute("""
        INSERT INTO product_analytics (product_id)
        SELECT id FROM products
        ON CONFLICT (product_id) DO NOTHING
    """)
    
    # ### Добавление комментариев к таблице и колонкам (опционально) ###
    op.execute("COMMENT ON TABLE product_analytics IS 'Аналитика товаров (связь 1:1 с таблицей products)'")
    op.execute("COMMENT ON COLUMN product_analytics.view_count IS 'Общее количество просмотров товара'")
    op.execute("COMMENT ON COLUMN product_analytics.purchase_count IS 'Общее количество покупок товара'")
    op.execute("COMMENT ON COLUMN product_analytics.cart_add_count IS 'Количество добавлений в корзину'")
    op.execute("COMMENT ON COLUMN product_analytics.wishlist_count IS 'Количество добавлений в избранное'")
    op.execute("COMMENT ON COLUMN product_analytics.total_revenue IS 'Общая выручка от продажи товара'")
    op.execute("COMMENT ON COLUMN product_analytics.avg_order_value IS 'Средняя стоимость заказа с этим товаром'")


def downgrade() -> None:
    """Downgrade schema."""
    # ### Удаление таблицы product_analytics ###
    
    # Сначала удаляем индексы
    op.drop_index('idx_product_analytics_last_purchased', table_name='product_analytics')
    op.drop_index('idx_product_analytics_last_viewed', table_name='product_analytics')
    op.drop_index('idx_product_analytics_purchase_count', table_name='product_analytics')
    op.drop_index('idx_product_analytics_view_count', table_name='product_analytics')
    
    # Удаляем таблицу
    op.drop_table('product_analytics')