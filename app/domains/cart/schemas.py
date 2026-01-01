import uuid
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from decimal import Decimal

from app.domains.product.schemas import ProductRead

class CartItemsRead(BaseModel):
    id: int
    cart_id: int
    product_id: int
    quantity: int
    price_at_add: Optional[Decimal] = None
    created_at: datetime
    updated_at: datetime
    product: ProductRead

    class Config:
        from_attributes = True

class CartsRead(BaseModel):
    id: int
    user_uid: uuid.UUID
    price_total: Optional[Decimal] = None
    quantity: int
    status: str
    created_at: datetime
    updated_at: datetime
    cart_items: list[CartItemsRead] = Field(default_factory=list)

    class Config:
        from_attributes = True

class CartItemCreate(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(1, ge=1, le=100)

class CartItemUpdate(BaseModel):
    quantity: int = Field(..., ge=1, le=100)

class CartCreate(BaseModel):
    pass

class CartUpdate(BaseModel):
    status: str = Field(..., pattern="^(active|converted|abandoned)$")