from fastapi import APIRouter, Depends
from typing import Annotated

from app.domains.users.models import User
from app.core.dependencies import get_current_active_user, get_service_factory

from app.domains.orders.schemas import (OrderCreateResponse,
                                        OrderResponse, OrderUpdateStatusRequest)

from app.domains.orders.service import ServiceOrders
router = APIRouter(prefix='/order', tags=['Order'])

@router.get('/')
async def get_orders(user: Annotated[User, Depends(get_current_active_user)],
                     service: Annotated[ServiceOrders, Depends(get_service_factory(ServiceOrders))]):
    return await service.get_all_order_uid(user.uid)


@router.get('/create', response_model= OrderCreateResponse)
async def create_order(user: Annotated[User, Depends(get_current_active_user)],
                     service: Annotated[ServiceOrders, Depends(get_service_factory(ServiceOrders))]):
    result = await service.create_order_items(user.uid)
    return OrderCreateResponse(**result)


@router.patch('/', response_model= OrderResponse)
async def update_order(user: Annotated[User, Depends(get_current_active_user)],
                     service: Annotated[ServiceOrders, Depends(get_service_factory(ServiceOrders))],
                     status: OrderUpdateStatusRequest,
                     order_id: int):
    return await service.update_status(status.status, order_id)

