"""Add reviews and votes tables

Revision ID: новый_id
Revises: b44c60fed50e
Create Date: 2025-12-27

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "b35c17f2684b"
down_revision = "b44c60fed50e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Создаем таблицу reviews
    op.create_table('reviews',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_uid', sa.UUID(), nullable=False),
        sa.Column('product_id', sa.Integer(), nullable=False),
        sa.Column('date_time', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('rating', sa.Float(precision=2), nullable=False),
        sa.Column('likes', sa.Integer(), server_default='0', nullable=False),
        sa.Column('dislikes', sa.Integer(), server_default='0', nullable=False),
        sa.Column('is_published', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('images', postgresql.JSONB(), nullable=True),
        sa.ForeignKeyConstraint(['product_id'], ['products.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_uid'], ['users.uid']),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('rating >= 0 AND rating <= 5', name='rating_range'),
        sa.UniqueConstraint('user_uid', 'product_id', name='uq_user_product')
    )
    
    # Индексы для reviews
    op.create_index('ix_reviews_product_helpful', 'reviews', 
                    ['product_id', 'likes', 'dislikes', 'date_time'])
    op.create_index(op.f('ix_reviews_rating'), 'reviews', ['rating'])
    op.create_index(op.f('ix_reviews_likes'), 'reviews', ['likes'])
    op.create_index(op.f('ix_reviews_dislikes'), 'reviews', ['dislikes'])
    op.create_index(op.f('ix_reviews_is_published'), 'reviews', ['is_published'])
    
    # Создаем таблицу votes
    op.create_table('votes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('review_id', sa.Integer(), nullable=False),
        sa.Column('user_uid', sa.UUID(), nullable=True),
        sa.Column('anonymous_hash', sa.String(length=64), nullable=True),
        sa.Column('vote_type', sa.Integer(), nullable=False),  # Исправлено: Integer вместо SmallInteger
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['review_id'], ['reviews.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_uid'], ['users.uid'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('vote_type IN (1, -1)', name='vote_type_check'),
        sa.CheckConstraint(
            '(user_uid IS NOT NULL AND anonymous_hash IS NULL) OR '
            '(user_uid IS NULL AND anonymous_hash IS NOT NULL)',
            name='one_identifier_check'
        ),
        sa.UniqueConstraint('review_id', 'anonymous_hash', name='uq_review_anonymous'),
        sa.UniqueConstraint('review_id', 'user_uid', name='uq_review_user')
    )
    
    # Индексы для votes
    op.create_index('ix_votes_review_type', 'votes', ['review_id', 'vote_type'])
    op.create_index(op.f('ix_votes_review_id'), 'votes', ['review_id'])
    op.create_index(op.f('ix_votes_user_uid'), 'votes', ['user_uid'])
    op.create_index(op.f('ix_votes_anonymous_hash'), 'votes', ['anonymous_hash'])


def downgrade() -> None:
    # Удаляем в обратном порядке
    op.drop_table('votes')
    op.drop_table('reviews')