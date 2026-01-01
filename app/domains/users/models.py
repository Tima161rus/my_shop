from typing import TYPE_CHECKING
import uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import UUID, String, Boolean, DateTime, Enum, ForeignKey
from sqlalchemy.sql import func
from app.core.service.database import Base
from datetime import datetime
from enum import Enum as PyEnum



if TYPE_CHECKING:
    from app.domains.product.models import Product
    from app.domains.cart.model import Cart
    from app.domains.orders.models import Order
    from app.domains.review.models import Review
    from app.domains.review.models import Vote

class Role(str, PyEnum):
    admin = 'admin'
    user = 'user'

class User(Base):

    __tablename__ = "users"

    uid: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    email: Mapped[str] = mapped_column(String(255), index=True, unique=True)
    phone: Mapped[str] = mapped_column(String(12), index=True, nullable=True)
    password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    registration_date: Mapped[datetime] = mapped_column(
                                                        DateTime(timezone=True),
                                                        server_default=func.now(),
                                                    )
    last_login: Mapped[datetime] = mapped_column(DateTime(timezone=True),nullable=True)
    role: Mapped[str] = mapped_column(Enum(Role), default=Role.user)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now() 
    )
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)  # подтверждение email
    username: Mapped[str] = mapped_column(
        String(50), 
        unique=True, 
        nullable=True, 
        index=True
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str] = mapped_column(String(100), nullable=True)

    external_id: Mapped[str] = mapped_column(
        String(255), 
        unique=True, 
        nullable=True,
        index=True
    )
    PasswordResetTokens: Mapped[list['PasswordResetToken']] = relationship('PasswordResetToken', 
                                                                          back_populates='user',
                                                                          cascade="all, delete-orphan")



    products: Mapped[list['Product']] = relationship('Product', back_populates='user')
    carts: Mapped[list['Cart']] = relationship('Cart', back_populates='user', cascade="all, delete-orphan")
    orders: Mapped[list['Order']] = relationship('Order', back_populates='user', cascade="all, delete-orphan")
    reviews: Mapped[list['Review']] = relationship('Review', back_populates='user', cascade="all, delete-orphan")
    votes: Mapped[list['Vote']] = relationship('Vote', back_populates='user')


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    user_uid: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.uid"))
    token: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    user: Mapped["User"] = relationship("User", back_populates='PasswordResetTokens')
