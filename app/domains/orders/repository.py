import uuid

from astroid import NotFoundError
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload, with_loader_criteria
from sqlalchemy.exc import SQLAlchemyError
from app.core.service.exeptions import RepositoryDatabaseError, RepositoryError
from app.domains.orders.models import Order, OrderItem
from app.domains.product.models import Product





class RepositoryOrders:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    
    async def list_order_uid(self, uid: uuid.UUID) -> list[Order]:
        """Получить все заказы пользователя"""
        try:
            result = await self.db.scalars(
                select(Order)
                .where(Order.user_uid == uid)
                .options(
                    selectinload(Order.items)
                    .selectinload(OrderItem.product))
                .options(
                    with_loader_criteria(Product, Product.is_active)
                    )
                
            )
            orders = list(result.all())
            logger.debug(f"Found {len(orders)} orders for user {uid}")
            return orders
        except SQLAlchemyError as e:
            logger.error(f"Database error in list_order_uid for user {uid}: {e}")
            raise RepositoryDatabaseError(f"Failed to fetch orders: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in list_order_uid for user {uid}: {e}")
            raise RepositoryError(f"Unexpected error: {e}") from e
        
    async def order_id(self, order_id: int) -> Order:
        """Получить заказ по ID"""
        try:
            order = await self.db.scalar(
                select(Order)
                .where(Order.id == order_id)
                .options(
                    selectinload(Order.items)
                    .selectinload(OrderItem.product))
                .options(
                    with_loader_criteria(Product, Product.is_active)
                    )
            )
            if order is None:
                logger.warning(f"Order with id {order_id} not found")
                raise NotFoundError(f"Order with id {order_id} not found")
            return order
        except NotFoundError:
            raise  # Пробрасываем дальше
        except SQLAlchemyError as e:
            logger.error(f"Database error in order_id for order {order_id}: {e}")
            raise RepositoryDatabaseError(f"Failed to get order: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in order_id for order {order_id}: {e}")
            raise RepositoryError(f"Failed to get order: {e}") from e
    
    async def creat_order(self, uid: uuid.UUID) -> Order:
        """Создать новый заказ"""
        try:
            order = Order(user_uid=uid)
            self.db.add(order)
            await self.db.commit()
            await self.db.refresh(order, ['items'])
            logger.info(f"Created order {order.id} for user {uid}")
            return order
        except SQLAlchemyError as e:
            await self.db.rollback()
            logger.error(f"Database error in creat_order for user {uid}: {e}")
            raise RepositoryDatabaseError(f"Failed to create order: {e}") from e
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Unexpected error in creat_order for user {uid}: {e}")
            raise RepositoryError(f"Failed to create order: {e}") from e
        
    async def create_order_items(self, items: list[OrderItem]) -> None:
        """Создать элементы заказа"""
        if not items:
            logger.warning("create_order_items called with empty items list")
            return
        
        # Валидация перед сохранением
        for idx, item in enumerate(items):
            if not item.order_id:
                error_msg = f"OrderItem at index {idx} has no order_id"
                logger.error(error_msg)
                raise ValueError(error_msg)
            if item.quantity <= 0:
                error_msg = f"OrderItem at index {idx} has invalid quantity: {item.quantity}"
                logger.error(error_msg)
                raise ValueError(error_msg)
        
        try:
            self.db.add_all(items)
            await self.db.commit()
            logger.info(f"Successfully created {len(items)} order items")
        except SQLAlchemyError as e:
            await self.db.rollback()
            logger.error(f"Database error in create_order_items: {e}")
            raise RepositoryDatabaseError(f"Failed to create order items: {e}") from e
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Unexpected error in create_order_items: {e}")
            raise RepositoryError(f"Failed to create order items: {e}") from e

    async def _refresh_order_with_relations(self, order: Order) -> Order:
        """Обновить заказ с загрузкой отношений"""
        if not order or not order.id:
            error_msg = f"Invalid order object provided: {order}"
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        try:
            refreshed_order = await self.db.scalar(
                select(Order)
                .where(Order.id == order.id)
                .options(
                    selectinload(Order.items)
                    .selectinload(OrderItem.product)
                )
            )
            
            if not refreshed_order:
                error_msg = f"Order with id {order.id} not found after refresh"
                logger.error(error_msg)
                raise NotFoundError(error_msg)
            
            logger.debug(f"Refreshed order {order.id} with relations")
            return refreshed_order
            
        except NotFoundError:
            raise
        except SQLAlchemyError as e:
            logger.error(f"Database error in _refresh_order_with_relations for order {order.id}: {e}")
            raise RepositoryDatabaseError(f"Failed to refresh order: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in _refresh_order_with_relations for order {order.id}: {e}")
            raise RepositoryError(f"Failed to refresh order: {e}") from e
        
    async def update_status(self, status: str, order_id: int) -> Order:
        """Обновить статус заказа"""
        try:
            # Валидация статуса перед обновлением
            valid_statuses = {'pending', 'processing', 'completed', 'cancelled'}
            if status not in valid_statuses:
                error_msg = f"Invalid status: {status}. Valid statuses: {valid_statuses}"
                logger.error(error_msg)
                raise ValueError(error_msg)
            
            order = await self.order_id(order_id)
            
            # Логирование изменения статуса
            old_status = order.status
            order.status = status
            await self.db.commit()
            
            logger.info(f"Updated order {order_id} status: {old_status} -> {status}")
            
            # Обновляем с отношениями
            refreshed_order = await self._refresh_order_with_relations(order)
            return refreshed_order
            
        except (NotFoundError, ValueError):
            raise  # Пробрасываем валидационные ошибки
        except SQLAlchemyError as e:
            await self.db.rollback()
            logger.error(f"Database error in update_status for order {order_id}: {e}")
            raise RepositoryDatabaseError(f"Failed to update order status: {e}") from e
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Unexpected error in update_status for order {order_id}: {e}")
            raise RepositoryError(f"Failed to update order status: {e}") from e
        
