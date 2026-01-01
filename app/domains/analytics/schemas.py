from pydantic import BaseModel, Field, ConfigDict, computed_field
from datetime import datetime
from decimal import Decimal
from typing import Optional


class ProductAnalyticsBase(BaseModel):

    model_config = ConfigDict(from_attributes=True)
    
    view_count: int = Field(default=0, ge=0)
    purchase_count: int = Field(default=0, ge=0)
    cart_add_count: int = Field(default=0, ge=0)
    wishlist_count: int = Field(default=0, ge=0)
    units_sold: int = Field(default=0, ge=0)     
    order_count: int = Field(default=0, ge=0)  


class ProductAnalyticsRead(ProductAnalyticsBase):
    model_config = ConfigDict(from_attributes=True)
    
    product_id: int
    first_viewed_at: Optional[datetime] = None
    last_viewed_at: Optional[datetime] = None
    first_purchased_at: Optional[datetime] = None
    last_purchased_at: Optional[datetime] = None
    total_revenue: Decimal = Field(default=Decimal('0'), ge=0)
    avg_order_value: Optional[Decimal] = None
    created_at: datetime
    updated_at: datetime
    
    @computed_field
    @property
    def avg_price_per_unit(self) -> Optional[Decimal]:
        if self.units_sold > 0:
            return self.total_revenue / self.units_sold
        return None
    
    @computed_field
    @property
    def real_avg_order_value(self) -> Optional[Decimal]:
        if self.order_count > 0:
            return self.total_revenue / self.order_count
        return None
    