from datetime import datetime
from decimal import Decimal
from typing import Optional
import uuid
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy import Boolean, Computed, DateTime, Index, Integer, String, Text, ForeignKey, func, text, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.service.database import Base
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import TSVECTOR
from typing import TYPE_CHECKING

from app.domains.analytics.models import ProductAnalytics
if TYPE_CHECKING:
      from app.domains.cart.model import CartItem
      from app.domains.categories.models import Category
      from app.domains.users.models import User
      from app.domains.orders.models import OrderItem
      from app.domains.review.models import Review



class Product(Base):
      __tablename__ = "products"

      id: Mapped[int] = mapped_column(primary_key=True, index=True)
      sku: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
      title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
      description: Mapped[Optional[str]] = mapped_column(Text)
      price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=0)
      
      stock: Mapped[int] = mapped_column(Integer, server_default=text('1'))
      is_active: Mapped[bool] = mapped_column(Boolean, server_default=text('true'), index=True)
      status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"), index=True)  # Просто String вместо ENUM
      main_image: Mapped[Optional[str]] = mapped_column(String(500))
      images: Mapped[Optional[list]] = mapped_column(JSONB)
      created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
      updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
      user_uid: Mapped[uuid.UUID] = mapped_column(PG_UUID, ForeignKey('users.uid'), nullable=False)
      category_id: Mapped[int] = mapped_column(Integer, ForeignKey('categories.id'), nullable=False)

      user: Mapped['User'] = relationship('User', back_populates='products')
      category: Mapped['Category'] = relationship('Category', back_populates='products')
      cart_items: Mapped[list['CartItem']] = relationship('CartItem', back_populates='product')
      order_items: Mapped[list['OrderItem']] = relationship('OrderItem', back_populates='product')
      analytics: Mapped['ProductAnalytics'] = relationship('ProductAnalytics', back_populates='product',
                                                            cascade='all, delete-orphan', uselist=False,
                                                            single_parent=True)
      reviews: Mapped[list['Review']] = relationship('Review', back_populates='product', cascade="all, delete-orphan")

      tsv: Mapped[TSVECTOR] = mapped_column(
        TSVECTOR,
        Computed(
            """
            setweight(to_tsvector('english', coalesce(title, '')), 'A')
            || setweight(to_tsvector('russian', coalesce(title, '')), 'A')
            || setweight(to_tsvector('english', coalesce(description, '')), 'B')
            || setweight(to_tsvector('russian', coalesce(description, '')), 'B')
            """,
            persisted=True,
        ),
        nullable=False,
      )

      __table_args__ = (
            # Для сортировки по дате создания активных продуктов
            Index('idx_products_active_created', 'is_active', 'created_at', 
                  postgresql_where=text('is_active = true')),
            
            # Для сортировки по цене активных продуктов  
            Index('idx_products_active_price', 'is_active', 'price',
                  postgresql_where=text('is_active = true')),
            
            # Для сортировки по названию активных продуктов
            Index('idx_products_active_title', 'is_active', 'title',
                  postgresql_where=text('is_active = true')),
            
            # Для сортировки по дате обновления активных продуктов
            Index('idx_products_active_updated', 'is_active', 'updated_at',
                  postgresql_where=text('is_active = true')),
            
            # Для фильтрации по категории + активность
            Index('idx_products_category_active', 'category_id', 'is_active',
                  postgresql_where=text('is_active = true')),
      )

