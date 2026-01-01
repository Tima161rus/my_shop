from app.core.dependencies import get_service_factory
from app.domains.analytics.service_analytics import ServiceProductAnalytics
from app.domains.analytics.schemas import ProductAnalyticsRead

from fastapi import APIRouter, Depends
from typing import Annotated

router = APIRouter(prefix='/analityc', tags=['analityc'])


@router.get('/{product_id}', response_model=ProductAnalyticsRead, summary="Аналитика по товару")
async def get_product(product_id: int,
                      service: Annotated[ServiceProductAnalytics, Depends(get_service_factory(ServiceProductAnalytics))]):
    """Возвращает один продукт по его идентификатору."""
    return await service.get_by_product_id_metrics(product_id)

