from __future__ import annotations
from app.domains.analytics.models import ProductAnalytics
from app.domains.product.models import Product
from sqlalchemy import case, select, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError
from decimal import Decimal

class RepositoryProductAnalytics:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
    
    async def get_by_product_sku_metrics(self, sku: str) -> ProductAnalytics | None:
        try:
            res =  await self.db.execute(
                select(ProductAnalytics)
                .join(ProductAnalytics.product) 
                .where(Product.sku == sku)
            )
            return res.scalar_one_or_none()
            
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e
        
    async def get_by_product_id_metrics(self, id_product: int) -> ProductAnalytics | None:
        try:
            product_analitic = await self.db.scalar(select(ProductAnalytics).where(ProductAnalytics.product_id == id_product))
            return product_analitic
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e
        
    async def increment_view_count_db(self, id_product: int) -> None:
        try:
            await self.db.execute(
                update(ProductAnalytics)
                .where(ProductAnalytics.product_id == id_product)
                .values(
                    view_count = ProductAnalytics.view_count + 1,
                    last_viewed_at = func.now(),
                    first_viewed_at = case(
                        (ProductAnalytics.first_viewed_at.is_(None), func.now()),
                        else_=ProductAnalytics.first_viewed_at
                    )
                )
            )
            await self.db.commit()
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e
    
    async def increment_purchase_count_db(self, id_product: int, quantity: int,price: Decimal):
        try:
            await self.check_life_analitic(id_product)
            revenue = price * quantity
            updates = {
                'purchase_count': ProductAnalytics.purchase_count + 1,
                'units_sold': ProductAnalytics.units_sold + quantity,
                'last_purchased_at': func.now(),
                'first_purchased_at': case(
                    (ProductAnalytics.first_purchased_at.is_(None), func.now()),
                    else_=ProductAnalytics.first_purchased_at
                ),
                'total_revenue': ProductAnalytics.total_revenue + revenue,
                'order_count': ProductAnalytics.order_count + 1
            }
            
            
            await self.db.execute(
                update(ProductAnalytics)
                .where(ProductAnalytics.product_id == id_product)
                .values(**updates)
            )
            await self.db.commit()
            
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e

    async def increment_cart_count(self, id_product: int):
        try:
            await self.db.execute(
                update(ProductAnalytics)
                .where(ProductAnalytics.product_id == id_product)
                .values(cart_add_count = ProductAnalytics.cart_add_count + 1))
            
            await self.db.commit()
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e

    async def check_life_analitic(self, id_product: int) -> None:
        try:
            analytics = await self.get_by_product_id_metrics(id_product)
            if analytics is None:
                await self.create_analitic(id_product)

        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e
        
    async def create_analitic(self, id_product: int) -> None:
        try:
            analitic_product = ProductAnalytics(product_id=id_product)
            self.db.add(analitic_product)
            await self.db.commit()
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise e