from __future__ import annotations
import uuid
from astroid import NotFoundError
from app.core.service.exeptions import RepositoryDatabaseError, RepositoryError
from app.domains.analytics.abs import IProductAnalyticsService
from app.domains.analytics.service_analytics import ServiceProductAnalytics
from app.domains.cart.model import CartItem
from app.domains.orders.schemas import (OrderResponse)

from app.domains.cart.repository import RepositoriCart
from app.domains.orders.repository import RepositoryOrders

from app.domains.product.abc import IProductService
from app.domains.product.schemas import ProductUpdate
from app.domains.product.service import ServiceProduct

from sqlalchemy.ext.asyncio import AsyncSession
from app.domains.orders.models import Order, OrderItem
from fastapi import HTTPException, status
from loguru import logger


class ServiceOrders:
    def __init__(self, db: AsyncSession, product: IProductService | None = None, analytics: IProductAnalyticsService | None = None) -> None:
        self.db = db
        self.repo = RepositoryOrders(self.db)
        self.repo_cart = RepositoriCart(self.db)
        self.service_product = product or ServiceProduct(self.db)
        self.analitycs_product = analytics or ServiceProductAnalytics(self.db)

    async def get_all_order_uid(self, uid: uuid.UUID) -> list[Order]:
        """Получить все заказы пользователя"""
        logger.debug(f"Getting orders for user {uid}")
        try:
            orders = await self.repo.list_order_uid(uid)
            if not orders:
                logger.info(f"No orders found for user {uid}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail='Заказы пользователя не найдены'
                )
            logger.info(f"Found {len(orders)} orders for user {uid}")
            return orders
            
        except RepositoryDatabaseError as e:
            logger.error(f"Database error in get_all_order_uid for user {uid}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка базы данных при получении заказов'
            )
        except RepositoryError as e:
            logger.error(f"Repository error in get_all_order_uid for user {uid}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка при получении заказов'
            )
        except Exception as e:
            logger.error(f"Unexpected error in get_all_order_uid for user {uid}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Непредвиденная ошибка при получении заказов'
            )

    async def create_order_items(self, uid: uuid.UUID) -> dict:
        """Создать заказ из корзины пользователя"""
        logger.info(f"Starting order creation for user {uid}")
        try:
            # 1. Получаем корзину
            logger.debug(f"Getting cart for user {uid}")
            cart = await self.repo_cart.get_cart_by_user_uuid(uid)
            if not cart:
                logger.warning(f"Cart not found for user {uid}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail='Корзина не найдена. Добавьте товары в корзину'
                )

            # 2. Получаем товары из корзины
            logger.debug(f"Getting cart items for cart {cart.id}")
            cart_items = await self.repo_cart.get_cart_items(cart.id)
            if not cart_items:
                logger.warning(f"No items in cart {cart.id}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail='В корзине нет товаров'
                )
            logger.info(f"Found {len(cart_items)} items in cart {cart.id}")

            # 3. Валидация и разделение товаров
            logger.debug("Validating cart items")
            valid_items: list[CartItem] = []
            no_price_items = []
            low_stock_items = []
            
            for item in cart_items:
                if item.price_at_add is None:
                    logger.warning(f"Item {item.product_id} has no price")
                    no_price_items.append({
                        "product": item.product.title,
                        "sku": item.product.sku
                    })
                elif item.product.stock < item.quantity:
                    available = item.product.stock
                    logger.warning(
                        f"Insufficient stock for {item.product.title}: "
                        f"requested {item.quantity}, available {available}"
                    )
                    low_stock_items.append({
                        "item": item,
                        "product": item.product.title,
                        "requested": item.quantity,
                        "available": available,
                        "sku": item.product.sku
                    })
                    if available > 0 and item.quantity - available <= 2:
                        logger.info(f"Adjusting quantity for {item.product.title}: {item.quantity} -> {available}")
                        item.quantity = available
                        valid_items.append(item)
                elif item.quantity > 0:
                    valid_items.append(item)
                    await self.analitycs_product.increment_purchase_count(item.product_id, 
                                                                          item.quantity)

            # 4. Проверяем что есть хоть что-то для заказа
            if not valid_items:
                logger.error(f"No valid items for order. No price: {len(no_price_items)}, Low stock: {len(low_stock_items)}")
                if low_stock_items:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail={
                            "message": "Недостаточно товаров на складе",
                            "low_stock_items": [
                                {
                                    "product": item["product"],
                                    "requested": item["requested"],
                                    "available": item["available"]
                                } for item in low_stock_items
                            ],
                            "no_price_items": [
                                {"product": item["product"], "sku": item["sku"]}
                                for item in no_price_items
                            ]
                        }
                    )
                else:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail='Нет товаров с указанной ценой для оформления'
                    )

            # 5. Создаем заказ
            logger.info(f"Creating order with {len(valid_items)} valid items")
            order = await self.repo.creat_order(uid)
            logger.info(f"Order created with id {order.id}")

            # 6. Создаем элементы заказа
            list_order_items = []
            for item in valid_items:
                if item.price_at_add is not None:
                    order_item = OrderItem(
                        product_id=item.product_id, 
                        quantity=item.quantity, 
                        order_id=order.id, 
                        unit_price=item.price_at_add, 
                        total_price=item.price_at_add * item.quantity
                    )
                    list_order_items.append(order_item)
                    logger.debug(f"Created order item for product {item.product_id}, quantity {item.quantity}")

            if not list_order_items:
                logger.error("No order items created after validation")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail='Нет товаров с указанной ценой для оформления заказа'
                )

            # 7. Обновляем остатки на складе
            logger.info("Updating product stock")
            for item in valid_items:
                if item.price_at_add is not None:
                    update_data = ProductUpdate.model_construct(
                        sku=item.product.sku, 
                        quantity=item.product.stock - item.quantity
                    )
                    try:
                        await self.service_product.update_product_order(update_data)
                        logger.debug(f"Updated stock for {item.product.sku}: -{item.quantity}")
                    except HTTPException as e:
                        logger.error(f"Failed to update stock for {item.product.sku}: {e}")
                        raise
                    except Exception as e:
                        logger.error(f"Unexpected error updating stock for {item.product.sku}: {e}")
                        raise HTTPException(
                            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail=f'Ошибка при обновлении остатков товара {item.product.title}'
                        )

            # 8. Сохраняем элементы заказа
            logger.info(f"Saving {len(list_order_items)} order items")
            await self.repo.create_order_items(list_order_items)

            # 9. Обновляем заказ с загруженными отношениями
            logger.debug(f"Refreshing order {order.id}")
            refreshed_order = await self.repo._refresh_order_with_relations(order)
            if not refreshed_order:
                logger.error(f"Failed to refresh order {order.id}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail='Не удалось обновить заказ'
                )

            # 10. Очищаем корзину
            logger.info(f"Clearing cart {cart.id}")
            await self.repo_cart.clear_cart_items(cart.id)

            # 11. Формируем ответ
            response_data = {
                "order": OrderResponse.model_validate(refreshed_order),
                "warnings": {}
            }

            if no_price_items or low_stock_items:
                response_data["warnings"] = {
                    "message": "Заказ оформлен с корректировками",
                    "excluded_no_price": [
                        {"product": item["product"], "sku": item["sku"]}
                        for item in no_price_items
                    ],
                    "low_stock_corrections": [
                        {
                            "product": item["product"],
                            "original_quantity": item["requested"],
                            "adjusted_quantity": item["available"],
                            "sku": item["sku"]
                        } for item in low_stock_items 
                        if item["available"] > 0 and item["requested"] - item["available"] <= 2
                    ],
                    "excluded_low_stock": [
                        {
                            "product": item["product"],
                            "requested": item["requested"],
                            "available": item["available"],
                            "sku": item["sku"]
                        } for item in low_stock_items 
                        if item["available"] == 0 or item["requested"] - item["available"] > 2
                    ]
                }
                logger.info(f"Order created with warnings: {len(no_price_items)} no price, {len(low_stock_items)} low stock")
            else:
                logger.info("Order created successfully without warnings")

            logger.info(f"Order {order.id} created successfully for user {uid}")
            return response_data

        except HTTPException:
            logger.warning(f"HTTP exception during order creation for user {uid}")
            raise
        except RepositoryDatabaseError as e:
            logger.error(f"Database error in creat_order_items for user {uid}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка базы данных при создании заказа'
            )
        except RepositoryError as e:
            logger.error(f"Repository error in creat_order_items for user {uid}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка при создании заказа'
            )
        except ValueError as e:
            logger.error(f"Validation error in creat_order_items for user {uid}: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f'Ошибка валидации: {e}'
            )
        except Exception as e:
            logger.error(f"Unexpected error in creat_order_items for user {uid}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Непредвиденная ошибка при создании заказа'
            )
    
    async def _return_order_items_to_stock(self, order: Order):
        """Вернуть товары заказа на склад"""
        for item in order.items:
            update_data = ProductUpdate.model_construct(
                id=item.product.id,
                quantity=item.product.stock + item.quantity
            )
            await self.service_product.update_product_order(update_data)

    async def update_status(self, status_order: str, order_id: int) -> Order:
        """Обновить статус заказа"""
        logger.info(f"Updating status for order {order_id} to '{status_order}'")
        try:
            order = await self.repo.order_id(order_id)
            #Возвращаем товар на склад при отмене
            if order.status != "cancelled" and status_order == "cancelled":
                await self._return_order_items_to_stock(order)


            updated_order = await self.repo.update_status(status_order, order_id)
            logger.info(f"Order {order_id} status updated to '{status_order}'")
            return updated_order

        except NotFoundError as e:
            logger.warning(f"Order {order_id} not found for status update: {e}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'Заказ с id {order_id} не найден'
            )
        except ValueError as e:
            logger.error(f"Validation error in update_status for order {order_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except RepositoryDatabaseError as e:
            logger.error(f"Database error in update_status for order {order_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка базы данных при обновлении статуса заказа'
            )
        except RepositoryError as e:
            logger.error(f"Repository error in update_status for order {order_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка при обновлении статуса заказа'
            )
        except Exception as e:
            logger.error(f"Unexpected error in update_status for order {order_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Непредвиденная ошибка при обновлении статуса заказа'
            )