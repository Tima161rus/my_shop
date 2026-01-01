from app.core.dependencies import get_service_factory
from app.domains.categories.schemas import (CategoryCreate,
                                            CategoryRead,
                                            CategoryUpdate,
                                            CategoryReadWithChildren)

from app.domains.categories.service import ServiceCategory

from fastapi import APIRouter, status, Depends
from typing import Annotated


router = APIRouter(prefix='/categories', tags=['categories'])


@router.get('/', response_model=list[CategoryRead], summary="Получить список категорий")
async def get_categories(
    service: Annotated[ServiceCategory, Depends(get_service_factory(ServiceCategory))]
):
    """Получить плоский список всех категорий"""
    return await service.list_category()


@router.get('/hierarchy', response_model=list[CategoryReadWithChildren], summary="Получить иерархию категорий")
async def get_categories_hierarchy(
    service: Annotated[ServiceCategory, Depends(get_service_factory(ServiceCategory))]
):
    """Получить древовидную структуру категорий с вложенными дочерними элементами"""
    return await service.list_category_with_children()


@router.post('/', response_model=CategoryRead, status_code=status.HTTP_201_CREATED, summary="Создать категорию")
async def create_category(
    data: CategoryCreate,
    service: Annotated[ServiceCategory, Depends(get_service_factory(ServiceCategory))]
):
    """Создать новую категорию"""
    return await service.create_category(data)


@router.put('/{category_id}', response_model=CategoryRead, summary="Обновить категорию")
async def update_category(
    category_id: int, 
    data: CategoryUpdate,
    service: Annotated[ServiceCategory, Depends(get_service_factory(ServiceCategory))]
):
    """Обновить информацию о категории"""
    return await service.update(category_id, data)


@router.delete('/{category_id}', summary="Удалить категорию")
async def delete_category(
    category_id: int, 
    service: Annotated[ServiceCategory, Depends(get_service_factory(ServiceCategory))]
):
    """Удалить категорию"""
    await service.delete(category_id)
    return {'message': 'Категория успешно удалена'}

