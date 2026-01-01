from decimal import Decimal
from typing import List, Optional
import uuid
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, with_loader_criteria
from sqlalchemy.exc import SQLAlchemyError

from app.domains.cart.model import Cart, CartItem
from app.domains.product.models import Product
from app.core.service.exeptions import RepositoryDatabaseError, RepositoryError, RepositoryNotFoundError


class RepositoriCart:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_cart(self, uid: uuid.UUID) -> Cart:
        try:
            user_cart = Cart(user_uid=uid, price_total=Decimal(0))
            self.db.add(user_cart)
            await self.db.commit()
            await self.db.refresh(user_cart)
            return user_cart
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RepositoryDatabaseError(f"Ошибка при создании корзины: {str(e)}") from e
        except Exception as e:
            await self.db.rollback()
            raise RepositoryError(f"Неожиданная ошибка: {str(e)}") from e

    async def list_carts(self) -> List[Cart]:
        try:
            carts = await self.db.scalars(select(Cart).where(Cart.status == 'active').options(
                selectinload(Cart.cart_items).
                selectinload(CartItem.product),
                with_loader_criteria(Product, Product.is_active)
            ))
            return list(carts.all())
        except SQLAlchemyError as e:
            raise RepositoryDatabaseError(f"Ошибка при получении корзин: {str(e)}") from e

    async def get_cart_by_id(self, id: int) -> Cart:
        try:
            cart = await self.db.scalar(
                select(Cart)
                .where(Cart.id == id)
                .options(
                    selectinload(Cart.cart_items)
                    .selectinload(CartItem.product)
                )
            )
            if not cart:
                raise RepositoryNotFoundError(f"Корзина с id {id} не найдена")
            return cart
        except SQLAlchemyError as e:
            raise RepositoryDatabaseError(f"Ошибка при получении корзины: {str(e)}") from e

    async def get_cart_by_user_uuid(self, user_uuid: uuid.UUID) -> Optional[Cart]:
        try:
            cart = await self.db.scalar(
                select(Cart)
                .where(Cart.user_uid == user_uuid)
                .options(
                    selectinload(Cart.cart_items)
                    .selectinload(CartItem.product)
                )
            )

            return cart
        except SQLAlchemyError as e:
            raise RepositoryDatabaseError(f"Ошибка при получении корзины пользователя: {str(e)}") from e

    async def get_cart_items(self, cart_id: int) -> List[CartItem]:
        try:
            cart_items = await self.db.scalars(
                select(CartItem)
                .where(CartItem.cart_id == cart_id, CartItem.is_active)
                .options(selectinload(CartItem.product))
            )
            return list(cart_items.all())
        except SQLAlchemyError as e:
            raise RepositoryDatabaseError(f"Ошибка при получении элементов корзины: {str(e)}") from e

    async def get_cart_item(self, cart_id: int, product_id: int) -> Optional[CartItem]:
        try:
            return await self.db.scalar(
                select(CartItem)
                .where(
                    CartItem.cart_id == cart_id,
                    CartItem.product_id == product_id,
                    CartItem.is_active == True
                )
                .options(selectinload(CartItem.product))
            )
        except SQLAlchemyError as e:
            raise RepositoryDatabaseError(f"Ошибка при получении элемента корзины: {str(e)}") from e

    async def create_cart_item(self, cart_id: int, product_id: int, quantity: int) -> CartItem:
        try:
            # Получаем текущую цену товара
            product = await self.db.scalar(
                select(Product).where(Product.id == product_id)
            )
            
            # Создаем CartItem с ценой на момент добавления
            cart_item = CartItem(
                cart_id=cart_id, 
                product_id=product_id, 
                quantity=quantity,
                price_at_add=product.price if product else None
            )
            self.db.add(cart_item)
            await self.db.commit()
            await self.db.refresh(cart_item)
            return cart_item
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RepositoryDatabaseError(f"Ошибка при создании элемента корзины: {str(e)}") from e

    async def update_cart_item_quantity(self, cart_item_id: int, quantity: int) -> CartItem:
        try:
            cart_item = await self.db.scalar(
                select(CartItem).where(CartItem.id == cart_item_id)
            )
            if not cart_item:
                raise RepositoryNotFoundError(f"Элемент корзины с id {cart_item_id} не найден")
            
            cart_item.quantity = quantity
            cart_item.price_at_add = Decimal(quantity) * cart_item.product.price
            await self.db.commit()
            await self.db.refresh(cart_item)
            return cart_item
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RepositoryDatabaseError(f"Ошибка при обновлении элемента корзины: {str(e)}") from e
        
    async def delete_cart_item(self, cart_item_id: int) -> None:
        try:
            cart_item = await self.db.scalar(
                select(CartItem).where(CartItem.id == cart_item_id)
            )
            if cart_item:
                await self.db.delete(cart_item)
                await self.db.commit()
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RepositoryDatabaseError(f"Ошибка при удалении элемента корзины: {str(e)}") from e

    async def clear_cart_items(self, cart_id: int) -> None:
        try:
            await self.db.execute(
                delete(CartItem).where(CartItem.cart_id == cart_id)
            )
            await self.db.commit()
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RepositoryDatabaseError(f"Ошибка при очистке корзины: {str(e)}") from e
        
    async def calculate_cart_total_price(self, cart_id: int) -> Decimal:
        """Вычислить общую стоимость корзины через SQL"""
        try:
            result = await self.db.scalar(
                select(func.sum(CartItem.quantity * Product.price))
                .join(Product)
                .where(
                    CartItem.cart_id == cart_id,
                    CartItem.is_active,
                    Product.is_active
                )
            )
            return Decimal(result or 0)
        except SQLAlchemyError as e:
            raise RepositoryDatabaseError(f"Ошибка при вычислении стоимости корзины: {str(e)}") from e

    async def update_cart_price_and_quantity(self, cart_id: int, price_total: Decimal) -> None:
        """Обновить общую стоимость корзины в БД"""
        try:
            cout_cart_otmes = await self.get_cart_items_count(cart_id)
            await self.db.execute(update(Cart).where(Cart.id == cart_id).values(price_total=price_total, quantity=cout_cart_otmes))

            await self.db.commit()
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise RepositoryDatabaseError(f"Ошибка при обновлении стоимости корзины: {str(e)}") from e

    async def get_cart_items_count(self, cart_id: int) -> int:
        """Получить количество РАЗНЫХ товаров в корзине"""
        try:
            result = await self.db.scalar(
                select(func.count(CartItem.id))
                .where(
                    CartItem.cart_id == cart_id,
                    CartItem.is_active)
            )
            return result or 0
        except SQLAlchemyError as e:
            raise RepositoryDatabaseError(f"Ошибка при получении количества товаров: {str(e)}") from e

    async def get_cart_total_quantity(self, cart_id: int) -> int:
        """Получить общее количество всех товаров в корзине"""
        try:
            result = await self.db.scalar(
                select(func.sum(CartItem.quantity))
                .where(
                    CartItem.cart_id == cart_id,
                    CartItem.is_active
                )
            )
            return result or 0
        except SQLAlchemyError as e:
            raise RepositoryDatabaseError(f"Ошибка при получении общего количества: {str(e)}") from e