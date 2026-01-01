from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Annotated
import uuid
from fastapi import Form

from app.domains.review.schemas import ReviewsResponse


class ProductCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    price: Decimal = Field(..., ge=0, le=100000000)
    stock: int = Field(0, ge=0, le=10000)
    main_image: Optional[str] = Field(None, max_length=500)
    status: str = Field("active", pattern="^(active|inactive|sold|draft)$")
    category_id: int = Field(..., gt=0)

    @classmethod
    def as_form(
        cls,
        title: Annotated[str, Form(...)],
        price: Annotated[Decimal, Form(...)],
        stock: Annotated[int, Form(...)],
        category_id: Annotated[int, Form(...)],
        description: Annotated[Optional[str], Form()] = None,
        main_image: Annotated[Optional[str], Form()] = None,
        status: Annotated[str, Form()] = "active",
    ) -> "ProductCreate":

        return cls(
            title=title,
            description=description,
            price=price,
            stock=stock,
            category_id=category_id,
            main_image=main_image,
            status=status,
        )

class ProductUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    sku: str
    title: Optional[str] = Field(None, min_length=5, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    price: Optional[Decimal] = Field(None, ge=0, le=100000000)
    stock: Optional[int] = Field(None, ge=0, le=10000)
    main_image: Optional[str] = Field(None, max_length=500)
    category_id: Optional[int] = Field(None, gt=0)
    is_active: Optional[bool] = None
    status: Optional[str] = Field(None, pattern="^(active|inactive|sold|draft)$")

    @classmethod
    def as_form(
        cls,
        sku: str = Form(...),  
        title: Optional[str] = Form(''),  
        price: Optional[Decimal] = Form('', gt=0),
        stock: Optional[int] = Form('', gt=0),
        category_id: Optional[int] = Form('', gt=0),
        description: Optional[str] = Form(''),
        main_image: Optional[str] = Form(''),
        is_active: bool = Form(True),
        status: str = Form("active"),
    ) -> "ProductUpdate":

        processed_price = price if price else None
        processed_stock = stock if stock else None
        processed_category_id = category_id if category_id else None
        
        # Преобразуем пустые строки в None
        processed_title = title if title and title.strip() else None
        processed_description = description if description and description.strip() else None


        return cls(
            sku=sku,
            title=processed_title,
            description=processed_description,
            price=processed_price,
            stock=processed_stock,
            category_id=processed_category_id,
            main_image=main_image,
            is_active=is_active,
            status=status,
        )
class ProductImageSchema(BaseModel):
    url: str
    alt: Optional[str] = None
    order: int = 0
    is_main: bool = False

    model_config = ConfigDict(from_attributes=True)

class ProductRead(BaseModel):
    
    id: int
    sku: str
    title: str
    description: str
    price: Decimal
    stock: int
    is_active: bool
    status: str
    main_image: str
    images: list[ProductImageSchema | None] = [] 
    created_at: datetime
    updated_at: datetime
    user_uid: uuid.UUID
    category_id: int
    reviews : list[ReviewsResponse | None] = []

    # @field_validator('images', mode='before')
    # @classmethod
    # def convert_images(cls, value):
    #     if not value:
    #         return []
        
    #     if isinstance(value, list) and value and isinstance(value[0], str):
    #         return [
    #             ProductImageSchema(url=url, alt="", order=idx, is_main=(idx == 0))
    #             for idx, url in enumerate(value)
    #         ]
    #     return value
    
    model_config = ConfigDict(from_attributes=True)

class ListProduct(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    items: List[ProductRead]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)

