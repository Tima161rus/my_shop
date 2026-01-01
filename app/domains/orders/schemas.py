from enum import Enum
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from decimal import Decimal
from typing import List
import uuid

# ==================== ORDER SCHEMAS ====================
class OrderStatus(str, Enum):
    PENDING = "pending"      # Ожидание / В оформлении
    PROCESSING = "processing"  # В обработке / В работе
    COMPLETED = "completed"  # Завершен / Выполнен
    CANCELLED = "cancelled"  # Отменен / Аннулирован

class OrderCreateRequest(BaseModel):
    """Схема для создания заказа"""
    items: List['OrderItemCreateRequest']

# class OrderCreateResponse(BaseModel):
#     """Схема ответа при создании заказа"""
#     id: int
#     user_uid: uuid.UUID
#     status: str
#     total_amount: Decimal
#     created_at: datetime
    
#     model_config = ConfigDict(from_attributes=True)

class OrderCreateResponse(BaseModel):
    order: OrderResponse
    warnings: dict | None = None

    model_config = ConfigDict(from_attributes=True)


class OrderUpdateStatusRequest(BaseModel):
    """Схема для изменения статуса заказа"""
    status: OrderStatus

class OrderUpdateStatusResponse(BaseModel):
    """Схема ответа при изменении статуса"""
    id: int
    status: str
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class OrderResponse(BaseModel):
    """Полная схема заказа для ответа"""
    id: int
    user_uid: uuid.UUID
    status: str
    total_amount: Decimal
    created_at: datetime
    updated_at: datetime
    items: List['OrderItemResponse']
    
    model_config = ConfigDict(from_attributes=True)

class OrderListResponse(BaseModel):
    """Схема для списка заказов"""
    items: List[OrderResponse]
    total: int
    page: int
    page_size: int

# ==================== ORDER ITEM SCHEMAS ====================

class OrderItemCreateRequest(BaseModel):
    """Схема для создания элемента заказа"""
    product_id: int
    quantity: int

class OrderItemResponse(BaseModel):
    """Схема элемента заказа для ответа"""
    id: int
    product_id: int
    quantity: int
    unit_price: Decimal
    total_price: Decimal
    
    model_config = ConfigDict(from_attributes=True)

# Разрешаем forward references
OrderCreateRequest.model_rebuild()
OrderResponse.model_rebuild()