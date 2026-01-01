from typing import Optional
import uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Integer, String, Boolean, ForeignKey, DateTime, func, DECIMAL, UUID as PG_UUID
from datetime import datetime
from typing import TYPE_CHECKING
from app.core.service.database import Base
from decimal import Decimal
if TYPE_CHECKING:
    from app.domains.product.models import Product
    from app.domains.users.models import User

class Cart(Base):
    __tablename__ = "carts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_uid: Mapped[uuid.UUID] = mapped_column(PG_UUID, ForeignKey('users.uid', ondelete='CASCADE'), nullable=False, index=True)
    price_total: Mapped[Optional[Decimal]] = mapped_column(DECIMAL(10, 2))
    quantity: Mapped[int] = mapped_column(Integer, default=0)

    status: Mapped[str] = mapped_column(String(20), default='active')

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped['User'] = relationship('User', back_populates='carts')
    cart_items: Mapped[list['CartItem']] = relationship('CartItem', back_populates='cart', cascade='all, delete-orphan')

class CartItem(Base):
    __tablename__ = "cart_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cart_id: Mapped[int] = mapped_column(Integer, ForeignKey('carts.id', ondelete='CASCADE'))
    product_id: Mapped[int] = mapped_column(Integer, ForeignKey('products.id', ondelete='RESTRICT'))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    
    price_at_add: Mapped[Optional[Decimal]] = mapped_column(DECIMAL(10, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


    cart: Mapped['Cart'] = relationship('Cart', back_populates='cart_items')
    product: Mapped['Product'] = relationship('Product', back_populates='cart_items')


