from typing import Optional, List
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Integer, String, Boolean, Text, ForeignKey, DateTime, func, text
from datetime import datetime
from typing import TYPE_CHECKING
from app.core.service.database import Base
if TYPE_CHECKING:
    from app.domains.product.models import Product


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Основная информация
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text)

    # Иерархия
    parent_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey('categories.id'))
    level: Mapped[int] = mapped_column(Integer, default=0)
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    # Медиа
    image: Mapped[Optional[str]] = mapped_column(String(500))
    icon: Mapped[Optional[str]] = mapped_column(String(100))

    # Статус
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text('true'))

    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    # Связи
    products: Mapped[List['Product']] = relationship('Product', back_populates='category')
    parent: Mapped[Optional['Category']] = relationship('Category', 
        remote_side=[id],
        back_populates='children'
    )
    children: Mapped[List['Category']] = relationship(
        'Category', 
        back_populates='parent',
        cascade='all, delete-orphan'
    )