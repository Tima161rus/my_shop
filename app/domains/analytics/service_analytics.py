from __future__ import annotations
from app.domains.analytics.repository_analytics import RepositoryProductAnalytics
from app.domains.analytics.models import ProductAnalytics
from app.domains.analytics.abs import IProductAnalyticsService
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException, status
from loguru import logger


# class ServiceProductAnalytics:
#     def __init__(self, db: AsyncSession) -> None:
#         self.db = db
#         self.repo = RepositoryProductAnalytics(self.db)
class ServiceProductAnalytics(IProductAnalyticsService):  # ← Реализуем интерфейс!
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = RepositoryProductAnalytics(self.db)

    
    async def get_by_product_sku_metrics(self, sku: str) -> ProductAnalytics:
        try:
            analitics = await self.repo.get_by_product_sku_metrics(sku)
            if analitics is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
            return analitics
        except SQLAlchemyError:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
        except Exception:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        
    async def get_by_product_id_metrics(self, id_product: int) -> ProductAnalytics:
        try:
            analitics = await self.repo.get_by_product_id_metrics(id_product)
            if analitics is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
            return analitics
        except SQLAlchemyError:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
        except Exception:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        
    async def increment_view_count(self, id_product: int) -> None:
        try:

            await self.repo.check_life_analitic(id_product)
            await self.repo.increment_view_count_db(id_product)

        except SQLAlchemyError as e:
            # Логируем ошибку БД
            logger.error(f"Database error incrementing view count: {e}")
            raise HTTPException(status_code=503, detail="Service unavailable")
        except Exception as e:
            # Любые другие ошибки
            logger.error(f"Unexpected error: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")
    
    async def increment_purchase_count(self, id_product: int, quantity: int):
        try:
            from app.domains.product.service import ServiceProduct
            service_product = ServiceProduct(self.db)
            product = await service_product.product_id(id_product)
            # Проверяем/создаем аналитику
            await self.repo.check_life_analitic(id_product)
            
            # Вызываем репозиторий с правильными параметрами
            await self.repo.increment_purchase_count_db(
                id_product=id_product,
                quantity=quantity,
                price=product.price
            )
            
        except SQLAlchemyError as e:
            logger.error(f"Database error incrementing purchase count: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Service unavailable"
            )
        except HTTPException:
            raise  # Пробрасываем HTTP исключения дальше
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error"
            )
    async def increment_cart_count(self, id_product: int):
        try:
            await self.repo.check_life_analitic(id_product)
            await self.repo.increment_cart_count(id_product)

        except SQLAlchemyError as e:
            logger.error(f"Database error incrementing cart count: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Service unavailable"
            )
        except HTTPException:
            raise  # Пробрасываем HTTP исключения дальше
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error")