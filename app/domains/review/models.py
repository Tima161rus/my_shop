from app.core.service.database import Base
from app.domains.product.models import Product
from app.domains.users.models import User
from sqlalchemy import Boolean, CheckConstraint, Float, Index, Text, DateTime, ForeignKey, UniqueConstraint, func, String, Integer
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from uuid import UUID

class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_uid: Mapped[UUID] = mapped_column(ForeignKey('users.uid'))
    product_id: Mapped[int] = mapped_column(ForeignKey('products.id', ondelete='CASCADE'))
    date_time: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    description: Mapped[str | None] = mapped_column(Text)
    rating: Mapped[float] = mapped_column(Float(precision=2), nullable=False, index=True)
    
    # Счетчики (denormalized для быстрого чтения)
    likes: Mapped[int] = mapped_column(Integer, default=0, index=True)
    dislikes: Mapped[int] = mapped_column(Integer, default=0, index=True)
    
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    images: Mapped[list | None] = mapped_column(JSONB)
    
    # Связи
    user: Mapped['User'] = relationship('User', back_populates='reviews')
    product: Mapped['Product'] = relationship('Product', back_populates='reviews')

    
    # Новая связь с голосами
    votes: Mapped[list['Vote']] = relationship(
        'Vote', 
        back_populates='review',
        cascade='all, delete-orphan'
    )
    
    __table_args__ = (
        CheckConstraint('rating >= 0 AND rating <= 5', name='rating_range'),
        UniqueConstraint('user_uid', 'product_id'),
        Index('ix_reviews_product_helpful', 'product_id', 'likes', 'dislikes', 'date_time')
    )
    
    # Методы для работы с голосами
    def update_counters(self):
        """Обновить счетчики лайков/дизлайков"""
        self.likes = len([v for v in self.votes if v.vote_type == 1])
        self.dislikes = len([v for v in self.votes if v.vote_type == -1])
    @property
    def vote_score(self) -> int:
        """Общий рейтинг полезности (лайки минус дизлайки)"""
        return self.likes - self.dislikes

    @property
    def vote_count(self) -> int:
        """Общее количество голосов"""
        return self.likes + self.dislikes
        

class Vote(Base):
    """Голоса за отзывы (лайки/дизлайки)"""
    __tablename__ = "votes"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    review_id: Mapped[int] = mapped_column(ForeignKey('reviews.id', ondelete='CASCADE'), index=True)
    # Для зарегистрированных пользователей
    user_uid: Mapped[UUID | None] = mapped_column(ForeignKey('users.uid', ondelete='CASCADE'), nullable=True, 
        index=True)
    # Для анонимных пользователей (по сессии или IP)
    # Используем хеш, а не чистый IP для безопасности
    anonymous_hash: Mapped[str | None] = mapped_column(
        String(64), 
        nullable=True, 
        index=True
    )
    # Тип голоса: 1 = лайк, -1 = дизлайк
    vote_type: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, 
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, 
        server_default=func.now(),
        onupdate=func.now()
    )
    review: Mapped['Review'] = relationship('Review', back_populates='votes')
    user: Mapped['User | None'] = relationship('User', back_populates='votes')
    
    __table_args__ = (
        # Уникальность для зарегистрированных пользователей
        UniqueConstraint('review_id', 'user_uid', name='uq_review_user'),
        
        # Уникальность для анонимных пользователей
        UniqueConstraint('review_id', 'anonymous_hash', name='uq_review_anonymous'),
        
        # Проверка, что vote_type только 1 или -1
        CheckConstraint('vote_type IN (1, -1)', name='vote_type_check'),
        
        # Проверка, что заполнен только один из идентификаторов
        CheckConstraint(
            '(user_uid IS NOT NULL AND anonymous_hash IS NULL) OR '
            '(user_uid IS NULL AND anonymous_hash IS NOT NULL)',
            name='one_identifier_check'
        ),
        
        # Составной индекс для быстрого подсчета
        Index('ix_votes_review_type', 'review_id', 'vote_type'),
    )