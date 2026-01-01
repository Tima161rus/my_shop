from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CategoryCreate(BaseModel):
    name: str = Field(..., max_length=100)
    slug: str = Field(..., max_length=100)
    description: Optional[str] = Field(None, max_length=1000)
    parent_id: Optional[int] = None
    level: int = Field(0, ge=0)
    order_index: int = Field(0, ge=0)
    image: Optional[str] = Field(None, max_length=500)
    icon: Optional[str] = Field(None, max_length=100)
    is_active: bool = True

class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    slug: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)
    parent_id: Optional[int] = None
    level: Optional[int] = Field(None, ge=0)
    order_index: Optional[int] = Field(None, ge=0)
    image: Optional[str] = Field(None, max_length=500)
    icon: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None

class CategoryRead(BaseModel):
    id: int
    name: str
    slug: Optional[str]
    description: Optional[str]
    parent_id: Optional[int] = None
    level: int
    order_index: Optional[int]
    image: Optional[str]
    icon: Optional[str]
    is_active: bool
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class CategoryReadWithChildren(CategoryRead):
    children: list['CategoryRead'] = []


