from __future__ import annotations
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.service.exeptions import RepositoryNotFoundError, RepositoryDatabaseError
from app.domains.analytics.service_analytics import ServiceProductAnalytics
from app.domains.cart.repository import RepositoriCart
from app.domains.users.models import User
from app.domains.product.repository import RepositoryProduct
from app.domains.cart.schemas import CartsRead, CartItemsRead
from app.domains.cart.model import Cart


class ServiceCart:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = RepositoriCart(self.db)
        self.product_repo = RepositoryProduct(self.db)
        self.analitycs_product = ServiceProductAnalytics(self.db)

    async def all_carts(self) -> list[CartsRead]:
        """Получить все корзины"""
        try:
            carts = await self.repo.list_carts()
            return [CartsRead.model_validate(cart) for cart in carts]
        except RepositoryDatabaseError as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Сервис временно недоступен: {e}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Внутренняя ошибка сервера: {e}"
            )

    async def get_cart_by_id(self, cart_id: int) -> CartsRead:
        """Получить корзину по ID"""
        try:
            cart = await self.repo.get_cart_by_id(cart_id)
            return CartsRead.model_validate(cart)
        except RepositoryNotFoundError as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e)
            )
        except RepositoryDatabaseError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Сервис временно недоступен"
            )
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Внутренняя ошибка сервера"
            )

    async def get_or_create_user_cart(self, user: User) -> CartsRead:
        """Получить корзину пользователя или создать новую"""
        try:
            cart = await self.repo.get_cart_by_user_uuid(user.uid)
            if not cart:
                cart = await self.repo.create_cart(user.uid)
            else:
                await self._refresh_cart_totals(cart)
            
            # Обновляем объект в сессии
            await self.db.refresh(cart)
            return CartsRead.model_validate(cart)
            
        except RepositoryDatabaseError as e:
            raise HTTPException(status_code=503, detail=f"Сервис временно недоступен: {e}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {e}")

    async def _refresh_cart_totals(self, cart: Cart) -> None:
        """Обновить расчеты корзины и сохранить в БД"""
        # Вычисляем общую стоимость
        total_price = await self.repo.calculate_cart_total_price(cart.id)
        
        # Обновляем в базе данных
        await self.repo.update_cart_price_and_quantity(cart.id, total_price)

    async def get_cart_items(self, user: User) -> list[CartItemsRead]:
        """Получить все элементы корзины пользователя"""
        try:
            cart = await self.repo.get_cart_by_user_uuid(user.uid)
            if not cart:
                return []
            
            cart_items = await self.repo.get_cart_items(cart.id)
            return [CartItemsRead.model_validate(item) for item in cart_items]
        
        except RepositoryDatabaseError as e:
            raise HTTPException(status_code=503, detail=f"Сервис временно недоступен: {e}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {e}")

    async def get_cart_summary(self, user: User) -> dict:
        """Получить сводку корзины"""
        try:
            cart = await self.repo.get_cart_by_user_uuid(user.uid)
            if not cart:
                return {
                    "total_price": 0,
                    "items_count": 0,
                    "total_quantity": 0
                }
            
            total_price = await self.repo.calculate_cart_total_price(cart.id)
            items_count = await self.repo.get_cart_items_count(cart.id)  # Разных товаров
            total_quantity = await self.repo.get_cart_total_quantity(cart.id)  # Всех штук
            
            return {
                "total_price": float(total_price),
                "items_count": items_count,
                "total_quantity": total_quantity
            }
            
        except RepositoryDatabaseError as e:
            raise HTTPException(status_code=503, detail=f"Сервис временно недоступен: {e}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {e}")

    async def add_to_cart(self, user: User, product_id: int, quantity: int) -> CartItemsRead:
        """Добавить товар в корзину"""
        try:
            product = await self.product_repo.id_product(product_id)
            if not product or not product.is_active:
                raise HTTPException(status_code=404, detail="Товар не найден или не активен")
            
            cart = await self.repo.get_cart_by_user_uuid(user.uid)
            if not cart:
                cart = await self.repo.create_cart(user.uid)

            cart_item = await self.repo.get_cart_item(cart.id, product_id)
            
            if cart_item:
                updated_item = await self.repo.update_cart_item_quantity(
                    cart_item.id, 
                    cart_item.quantity + quantity)
                await self._refresh_cart_totals(cart)
                await self.analitycs_product.increment_cart_count(product_id)
                return CartItemsRead.model_validate(updated_item)
            else:
                new_item = await self.repo.create_cart_item(cart.id, product_id, quantity)
                await self._refresh_cart_totals(cart)
                return CartItemsRead.model_validate(new_item)

        except RepositoryNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except RepositoryDatabaseError as e:
            raise HTTPException(status_code=503, detail=f"Сервис временно недоступен: {e}")
        except HTTPException:
            raise 
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {e}")

    async def update_cart_item_quantity(self, user: User, product_id: int, quantity: int) -> CartItemsRead:
        """Изменить количество товара в корзине"""
        try:
            product = await self.product_repo.id_product(product_id)
            if not product or not product.is_active:
                raise HTTPException(status_code=404, detail="Товар не найден или не активен")
            
            cart = await self.repo.get_cart_by_user_uuid(user.uid)
            if not cart:
                raise HTTPException(status_code=404, detail="Корзина не найдена")
            
            cart_item = await self.repo.get_cart_item(cart.id, product_id)
            if not cart_item:
                raise HTTPException(status_code=404, detail="Товар не найден в корзине")
            
            if quantity == 0:
                await self.repo.delete_cart_item(cart_item.id)
                await self._refresh_cart_totals(cart)
                return CartItemsRead.model_validate(cart_item)
            else:
                updated_item = await self.repo.update_cart_item_quantity(cart_item.id, quantity)
                await self._refresh_cart_totals(cart)
                return CartItemsRead.model_validate(updated_item)
                
        except RepositoryNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except RepositoryDatabaseError as e:
            raise HTTPException(status_code=503, detail=f"Сервис недоступен: {e}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {e}")
        
    async def remove_from_cart(self, user: User, product_id: int) -> None:
        """Удалить конкретный товар из корзины"""
        try:
            cart = await self.repo.get_cart_by_user_uuid(user.uid)
            if not cart:
                raise HTTPException(status_code=404, detail="Корзина не найдена")
            
            cart_item = await self.repo.get_cart_item(cart.id, product_id)
            if not cart_item:
                raise HTTPException(status_code=404, detail="Товар не найден в корзине")
            
            await self.repo.delete_cart_item(cart_item.id)
            await self._refresh_cart_totals(cart)
            
        except RepositoryNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except RepositoryDatabaseError as e:
            raise HTTPException(status_code=503, detail=f"Сервис временно недоступен: {e}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {e}")

    async def clear_cart(self, user: User) -> None:
        """Очистить всю корзину пользователя"""
        try:
            cart = await self.repo.get_cart_by_user_uuid(user.uid)
            if not cart:
                raise HTTPException(status_code=404, detail="Корзина не найдена")
            
            await self.repo.clear_cart_items(cart.id)
            await self._refresh_cart_totals(cart)
            
        except RepositoryNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except RepositoryDatabaseError as e:
            raise HTTPException(status_code=503, detail=f"Сервис временно недоступен: {e}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {e}")