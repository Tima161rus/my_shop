from fastapi import APIRouter, Depends, Query, status
from typing import Annotated

from app.domains.users.models import User
from app.core.dependencies import get_current_active_user, get_service_factory
from app.domains.cart.service import ServiceCart
from app.domains.cart.schemas import CartsRead, CartItemsRead

router = APIRouter(prefix='/cart', tags=['carts'])


@router.get('/list', response_model=list[CartsRead], status_code=status.HTTP_200_OK, 
    summary='Список всех корзин')
async def all_cart(service: Annotated[ServiceCart, Depends(get_service_factory(ServiceCart))]):
    """Получить список всех корзин в системе"""
    return await service.all_carts()

@router.get('/', response_model=CartsRead, status_code=status.HTTP_200_OK, 
    summary='Корзина по ID')
async def get_cart_by_id(service: Annotated[ServiceCart, Depends(get_service_factory(ServiceCart))],
    cart_id: int = Query(..., ge=1, description="ID корзины")):
    """Получить корзину по её ID"""
    return await service.get_cart_by_id(cart_id)

@router.get('/user/my_cart', response_model=CartsRead, status_code=status.HTTP_200_OK, 
            summary='Корзина текущего пользователя')
async def get_user_cart(service: Annotated[ServiceCart, Depends(get_service_factory(ServiceCart))],
    user: Annotated[User, Depends(get_current_active_user)]
):
    """Получить корзину текущего пользователя (создать если нужно)"""
    return await service.get_or_create_user_cart(user)

@router.get('/user/items', response_model=list[CartItemsRead], status_code=status.HTTP_200_OK, 
    summary='Товары в корзине пользователя')
async def get_user_cart_items(service: Annotated[ServiceCart, Depends(get_service_factory(ServiceCart))],
    user: Annotated[User, Depends(get_current_active_user)]):


    return await service.get_cart_items(user)

@router.post('/add', status_code=status.HTTP_201_CREATED, response_model=CartItemsRead,
    summary='Добавить товар в корзину')
async def add_product_to_cart(
    service: Annotated[ServiceCart, Depends(get_service_factory(ServiceCart))],
    user: Annotated[User, Depends(get_current_active_user)],
    product_id: Annotated[int, Query(ge=1)],
    quantity: Annotated[int, Query(ge=1)]
):

    return await service.add_to_cart(user, product_id, quantity)

@router.put('/update_quantity', response_model=CartItemsRead, status_code=status.HTTP_200_OK, 
    summary='Изменить количество товара')
async def update_cart_item_quantity(
    service: Annotated[ServiceCart, Depends(get_service_factory(ServiceCart))],
    user: Annotated[User, Depends(get_current_active_user)],
    product_id: Annotated[int, Query(ge=1)],
    quantity: Annotated[int, Query(ge=0)]
):
    """Изменить количество товара в корзине (0 для удаления)"""
    return await service.update_cart_item_quantity(user, product_id, quantity)

@router.delete('/remove', status_code=status.HTTP_204_NO_CONTENT, summary='Удалить товар из корзины')
async def remove_product_from_cart(service: Annotated[ServiceCart, Depends(get_service_factory(ServiceCart))],
    user: Annotated[User, Depends(get_current_active_user)],
    product_id: Annotated[int, Query(ge=1)]
):
    """Удалить товар из корзины пользователя"""
    await service.remove_from_cart(user, product_id)
    return {"detail": "Товар удален из корзины"}

@router.delete('/clear', status_code=status.HTTP_204_NO_CONTENT, summary='Очистить корзину')
async def clear_cart(service: Annotated[ServiceCart, Depends(get_service_factory(ServiceCart))],
    user: Annotated[User, Depends(get_current_active_user)]):
    """Очистить всю корзину пользователя"""
    await service.clear_cart(user)
    return {"detail": "Корзина очищена"}

@router.get('/user/summary',
    summary='Сводка корзины')
async def get_cart_summary(
    service: Annotated[ServiceCart, Depends(get_service_factory(ServiceCart))],
    user: Annotated[User, Depends(get_current_active_user)]
):
    """Получить сводку корзины (количество товаров, общая стоимость)"""
    return await service.get_cart_summary(user)