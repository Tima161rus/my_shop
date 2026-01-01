# app/domains/analytics/interfaces.py
from abc import ABC, abstractmethod
from app.domains.analytics.models import ProductAnalytics

class IProductAnalyticsService(ABC):
    """Интерфейс сервиса аналитики продуктов"""
    
    @abstractmethod
    async def get_by_product_sku_metrics(self, sku: str) -> ProductAnalytics:
        """Получить метрики продукта по SKU"""
        pass
    
    @abstractmethod
    async def get_by_product_id_metrics(self, id_product: int) -> ProductAnalytics:
        """Получить метрики продукта по ID"""
        pass
    
    @abstractmethod
    async def increment_view_count(self, id_product: int) -> None:
        """Увеличить счетчик просмотров"""
        pass
    
    @abstractmethod
    async def increment_purchase_count(self, id_product: int, quantity: int) -> None:
        """Увеличить счетчик покупок"""
        pass
    
    @abstractmethod
    async def increment_cart_count(self, id_product: int) -> None:
        """Увеличить счетчик добавлений в корзину"""
        pass
    
    # @abstractmethod
    # async def dell_count(self, id_product: int) -> None:
    #     """Увеличить счетчик добавлений в корзину"""
    #     pass
