"""Add full-text search TSVECTOR to products

Revision ID: ваша_новая_ревизия
Revises: 697f0a6baefc
Create Date: 2025-11-22 21:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'ваша_новая_ревизия'
down_revision: str = '697f0a6baefc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Добавляем вычисляемое TSVECTOR поле
    op.execute("""
        ALTER TABLE products 
        ADD COLUMN tsv tsvector GENERATED ALWAYS AS (
            setweight(to_tsvector('english', coalesce(title, '')), 'A') ||
            setweight(to_tsvector('russian', coalesce(title, '')), 'A') ||
            setweight(to_tsvector('english', coalesce(description, '')), 'B') ||
            setweight(to_tsvector('russian', coalesce(description, '')), 'B')
        ) STORED;
    """)
    
    # Создаем GIN индекс для быстрого полнотекстового поиска
    op.execute("CREATE INDEX ix_products_tsv ON products USING gin(tsv);")
    
    # Создаем отдельные индексы для каждого языка (каждую команду отдельно)
    op.execute("CREATE INDEX ix_products_title_english ON products USING gin(to_tsvector('english', title));")
    op.execute("CREATE INDEX ix_products_title_russian ON products USING gin(to_tsvector('russian', title));")
    op.execute("CREATE INDEX ix_products_description_english ON products USING gin(to_tsvector('english', description));")
    op.execute("CREATE INDEX ix_products_description_russian ON products USING gin(to_tsvector('russian', description));")


def downgrade() -> None:
    """Downgrade schema."""
    # Удаляем индексы (каждую команду отдельно)
    op.execute("DROP INDEX IF EXISTS ix_products_description_russian;")
    op.execute("DROP INDEX IF EXISTS ix_products_description_english;")
    op.execute("DROP INDEX IF EXISTS ix_products_title_russian;")
    op.execute("DROP INDEX IF EXISTS ix_products_title_english;")
    op.execute("DROP INDEX IF EXISTS ix_products_tsv;")
    
    # Удаляем колонку
    op.execute("ALTER TABLE products DROP COLUMN IF EXISTS tsv;")