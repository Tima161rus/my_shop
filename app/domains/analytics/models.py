from datetime import datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import DateTime, Integer, ForeignKey, func, text, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.service.database import Base

from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from app.domains.product.models import Product

class ProductAnalytics(Base):
    __tablename__ = "product_analytics"
    
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), 
                                            primary_key=True)  # 1:1 связь с продуктом
    # ДОПОЛНИТЕЛЬНАЯ АНАЛИТИКА
    units_sold: Mapped[int] = mapped_column(Integer, server_default=text('0'), default=0)      # всего проданных штук
    order_count: Mapped[int] = mapped_column(Integer, server_default=text('0'), default=0)     # всего заказов с этим товаром
    
    # БАЗОВАЯ СТАТИСТИКА
    view_count: Mapped[int] = mapped_column(Integer, default=0)           # всего просмотров
    purchase_count: Mapped[int] = mapped_column(Integer, default=0)       # всего покупок
    cart_add_count: Mapped[int] = mapped_column(Integer, default=0)       # добавлений в корзину
    wishlist_count: Mapped[int] = mapped_column(Integer, default=0)       # в избранное
    
    # ВРЕМЕННЫЕ МЕТКИ
    first_viewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)   # первый просмотр
    last_viewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)    # последний просмотр
    first_purchased_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True) # первая покупка
    last_purchased_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)  # последняя покупка
    
    # ФИНАНСОВАЯ АНАЛИТИКА
    total_revenue: Mapped[Decimal] = mapped_column(Numeric(12, 2), server_default=text('0.00'), default=0)  # общая выручка
    avg_order_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)  # средний чек
    
    # СВЯЗЬ С ПРОДУКТОМ
    product: Mapped['Product'] = relationship('Product', back_populates='analytics', uselist=False)
    
    # ТЕХНИЧЕСКИЕ ПОЛЯ
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())        # дата создания
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())  # дата обновления
    


