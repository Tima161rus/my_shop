from typing import Optional

from app.domains.product.models import Product
from sqlalchemy import and_, select, text, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import ColumnElement
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import selectinload

from app.domains.review.models import Review

class RepositoryProduct:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def is_sku_exists(self, sku: str) -> bool:
        """Проверяет существование SKU в базе"""
        result = await self.db.execute(
            select(Product).where(Product.sku == sku)
        )
        return result.scalar() is not None
    
    async def id_product(self, id: int) -> Optional[Product]:
        try:
            return await self.db.scalar(
                select(Product).where(Product.id == id, Product.is_active)
                .options(selectinload(Product.reviews))
                
            )
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e
    
    async def sku_product(self, sku: str) -> Optional[Product]:
        try:
            return await self.db.scalar(
                select(Product).where(Product.sku == sku, Product.is_active).
                options(selectinload(Product.reviews))
            )
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e

    async def get_all_products(self, sort_column: ColumnElement, limit: int, offset: int, search: str|None) -> tuple[list[Product], int]:
        """Возвращает (список продуктов, общее количество активных продуктов)."""

        try:
            search_condition = bool(search and search.strip())
            
            if search_condition and search:
                search_value = search.strip()
                ts_query = func.websearch_to_tsquery('russian', search_value)

                query = (
                    select(Product, func.ts_rank_cd(Product.tsv, ts_query).label("rank"))
                    .where(
                        and_(
                            Product.is_active,
                            Product.tsv.op('@@')(ts_query)  # ← ДОБАВЬТЕ ЭТО УСЛОВИЕ!
                        )
                    )
                    .order_by(text("rank DESC"), sort_column)  # Сначала по релевантности, потом по выбранному полю
                    .limit(limit)
                    .offset(offset)
                )
                
                count_query = (
                    select(func.count(Product.id))
                    .where(
                        and_(
                            Product.is_active,
                            Product.tsv.op('@@')(ts_query)  # ← И ЗДЕСЬ ТОЖЕ!
                        )
                    )
                )
                
                # Выполняем запрос с поиском
                result = await self.db.execute(query)
                rows = result.all()
                products = [row[0] for row in rows]
                
            else:
                # Запрос без поиска
                query = (
                    select(Product)
                    .where(Product.is_active)
                    .order_by(sort_column)
                    .limit(limit)
                    .offset(offset)
                )
                
                count_query = (
                    select(func.count(Product.id))
                    .where(Product.is_active)
                )
                
                # Выполняем запрос без поиска
                result = await self.db.scalars(query)
                products = result.all()
            
            # Получаем общее количество
            total_count = await self.db.scalar(count_query) or 0
            
            return list(products), total_count
            
        except SQLAlchemyError:
            await self.db.rollback()
            return [], 0
    
    async def create_product(self, new_product: Product, image: dict) -> Product:
        try:
            if new_product.images is None:
                new_product.images = [image]
            else:
                new_product.images.append(image)
            self.db.add(new_product)
            await self.db.commit()
            await self.db.refresh(new_product)
            return new_product
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e
        
    async def update_product(self, product: Product, update_data: dict) -> Product:
        try:
            for field, value in update_data.items():
                if hasattr(product, field) and value is not None:
                    setattr(product, field, value)
            
            await self.db.commit()
            await self.db.refresh(product)
            return product
            
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e

    async def delete_product(self, sku: str | None, id: int | None) -> None:
        try:
            if sku:
                product = await self.sku_product(sku)
                if product:
                    await self.db.execute(
                        update(Product)
                        .where(Product.sku == sku)
                        .values(is_active=False)
                    )
                    await self.db.commit()
                    return
                raise ValueError('Товара не существует')
            if id:
                product = await self.id_product(id)
                if product:
                    await self.db.execute(
                        update(Product)
                        .where(Product.id == id)
                        .values(is_active=False)
                    )
                    await self.db.commit()
                    return
                raise ValueError('Товара не существует')
        
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e