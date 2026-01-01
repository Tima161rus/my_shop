
from app.core.dependencies import get_service_factory
from app.domains.product.schemas import (ProductCreate,
                                         ProductRead,
                                         ListProduct,
                                         ProductUpdate)

from app.domains.product.service import ServiceProduct

from fastapi import APIRouter, File, UploadFile, status, Depends, Query, Request, Response
from typing import Annotated, Any, Optional
from fastapi_cache.decorator import cache
from fastapi_cache.coder import PickleCoder
from fastapi_cache import FastAPICache
import hashlib

router = APIRouter(prefix='/products', tags=['products'])


import hashlib
from fastapi import Request, Response
from typing import Optional


def default_key_builder(
    func,
    namespace: str = "",
    *,
    request: Optional[Request] = None,
    response: Optional[Response] = None,
    args=None,
    **kwargs
) -> str:
    base = {}
    if request:
        if request.path_params:
            base["path"] = request.path_params
        if request.query_params:
            base["query"] = dict(request.query_params)
    raw = namespace + str(base)

    key_hash = hashlib.md5(raw.encode()).hexdigest()
    return f"{namespace}:{key_hash}"



@router.get('/{product_id}', response_model=ProductRead, summary="Получить продукт по ID")
#@cache(expire=300, namespace="products_id", key_builder=default_key_builder)
async def id_product(product_id: int,
                        service: Annotated[ServiceProduct, Depends(get_service_factory(ServiceProduct))]):
    """Возвращает один продукт по его идентификатору."""
    return await service.product_id(product_id)


@router.get('/', response_model=ListProduct, summary="Получить список продуктов")
#@cache(expire=300, namespace="products_list", key_builder=default_key_builder, coder=PickleCoder)
async def list_products(
                    service: Annotated[ServiceProduct, Depends(get_service_factory(ServiceProduct))],
                    column: str = Query('created_at', description='Поле сортировки: title | price | created_at | updated_at'),
                    desc: bool = Query(False, description='True = сортировка по убыванию'),
                    search: str | None = Query(None, min_length=1, description="Поиск по названию/описанию"),
                    limit: int = Query(100, ge=0, le=9999999, description='Максимум записей'),
                    offset: int = Query(0, ge=0, description='Смещение для пагинации'),
                    ):
    return await service.all_products(column, desc, limit, offset, search)


@router.post('/', response_model=ProductRead, status_code=status.HTTP_201_CREATED, summary="Создать продукт")
async def create_product(new_product: Annotated[ProductCreate, Depends(ProductCreate.as_form)],
                         service: Annotated[ServiceProduct, Depends(get_service_factory(ServiceProduct))],
                         image: UploadFile = File(None)
                         ) -> ProductRead:  # Временно фиксированный user_uid
    """Создает новый продукт."""
    await FastAPICache.clear(namespace='products_list')
    return await service.create_product(new_product, "019a6f59-a28e-774f-be73-15a86f174944", image)


@router.patch('/', response_model=ProductRead, summary="Обновить продукт")
async def update_product(up_product: Annotated[ProductUpdate, Depends(ProductUpdate.as_form)],
                         service: Annotated[ServiceProduct, Depends(get_service_factory(ServiceProduct))],
                         image: UploadFile = File(None)):
    """Обновляет существующий продукт."""

    await FastAPICache.clear(namespace='products_id')
    return await service.update_product(up_product, image)


@router.delete('/', status_code=200, summary="Удалить продукт")
async def delete_product(service: Annotated[ServiceProduct, Depends(get_service_factory(ServiceProduct))],
                         sku: str | None = None, id: int | None = None):
    await service.delete_product(sku, id)
    return {'details': 'Product deleted'}


# @router.post("/upload-image")
# async def upload_image(upload: Upload = Upload(...)):
#     """
#     Используй специальную библиотеку для загрузки файлов
#     """
#     # upload уже содержит валидированный файл
#     return await service._save_product_image(upload.file)
