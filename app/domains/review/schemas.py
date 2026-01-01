from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Annotated
import uuid
from fastapi import Form

from enum import Enum

class ReviewSort(str, Enum):
    date_time = "date_time"
    rating = "rating"
    vote_score = "vote_score"


class ReviewsResponse(BaseModel):
    user_uid: uuid.UUID
    product_id: int
    description: str | None
    date_time: datetime
    rating: int = Field(..., ge=0, le=5)
    images: list | None

    model_config = ConfigDict(from_attributes=True)


class ReviewsCreate(BaseModel):
    product_id: int
    description: str | None
    rating: int = Field(..., ge=0, le=5)

    
    @classmethod
    def as_form(
        cls,
        product_id: Annotated[int, Form(...)],
        rating: Annotated[int, Form(...)],
        description: Annotated[str | None, Form()] = None,
        ) -> 'ReviewsCreate':
        return cls(
            product_id = product_id,
            rating = rating,
            description = description)

    

class ReviewUpdate(BaseModel):
    description: Optional[str] = None
    rating: Optional[int] = Field(None, ge=0, le=5)