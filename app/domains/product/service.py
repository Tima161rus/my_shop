from __future__ import annotations
from datetime import datetime
from pathlib import Path
from typing import Optional
import uuid
from app.domains.product.abc import IProductService
from app.domains.product.repository import RepositoryProduct
from app.domains.product.models import Product
from app.domains.product.schemas import ProductCreate, ProductRead, ProductUpdate, ListProduct
from app.domains.analytics.abs import IProductAnalyticsService
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import ColumnElement
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException, UploadFile, status
from app.domains.analytics.service_analytics import ServiceProductAnalytics


BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
MEDIA_ROOT = BASE_DIR / "media" / "products"
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_SIZE = 2 * 1024 * 1024  # 2 097 152 байт

class ServiceProduct(IProductService):
    def __init__(self, db: AsyncSession, analytics: Optional[IProductAnalyticsService] = None) -> None:
        self.db = db
        self.repo = RepositoryProduct(self.db)
        self.analitycs_product = analytics or ServiceProductAnalytics(db)


    async def save_product_image(self, file: UploadFile) -> str:
        """
        Сохраняет изображение товара и возвращает относительный URL.
        """
        if file.content_type not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only JPG, PNG or WebP images are allowed")

        content = await file.read()
        if len(content) > MAX_IMAGE_SIZE:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Image is too large")

        extension = Path(file.filename or "").suffix.lower() or ".jpg"
        file_name = f"{uuid.uuid4()}{extension}"
        file_path = MEDIA_ROOT / file_name
        file_path.write_bytes(content)

        return f"/media/products/{file_name}"
        
    async def remove_product_image(self, url: str | None) -> None:
        """
        Удаляет файл изображения, если он существует.
        """
        if not url:
            return
        relative_path = url.lstrip("/")
        file_path = BASE_DIR / relative_path
        if file_path.exists():
            file_path.unlink()

    async def _generate_sku(self, category_id: int, title: str) -> str:
        """Генерирует SKU"""
        timestamp = datetime.now().strftime("%m%d%H%M%S")
        random_part = uuid.uuid4().hex[:6].upper()
        return f"SKU-{timestamp}-{random_part}"
    
    async def _generate_unique_sku(self, category_id: int, title: str) -> str:
        """Генерирует уникальный SKU с проверкой в БД"""
        max_attempts = 5
        
        for attempt in range(max_attempts):
            sku = await self._generate_sku(category_id, title)
            
            if not await self.repo.is_sku_exists(sku):
                return sku
        
        raise ValueError("Не удалось сгенерировать уникальный SKU")
    
    async def product_id(self, id: int) -> Product:
        product = await self.repo.id_product(id)
        if product is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Продукта не существует')
        await self.analitycs_product.increment_view_count(id)
        return product
    
    async def product_sku(self, sku: str) -> Product:
        product = await self.repo.sku_product(sku)
        if product is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Продукта не существует')
        return product
    
    def _sort_product(self, column: str, is_desc: bool) -> ColumnElement:
        list_sort = {
            'title': Product.title,
            'price': Product.price,
            'created_at': Product.created_at,
            'updated_at': Product.updated_at
        }
        
        if column not in list_sort:
            column = 'created_at' 
            
        if is_desc:
            return list_sort[column].desc()

        return list_sort[column]
    
    async def all_products(self, column: str, desc: bool, limit: int, offset: int, search: str| None) -> ListProduct:
        # Если есть поиск - используем специальную логику
        base_sort = self._sort_product(column, desc)
    
        products, total = await self.repo.get_all_products(
        sort_column=base_sort, 
        limit=limit, 
        offset=offset,
        search=search
    )

        # Вычисляем текущую страницу
        page = max(1, (offset // limit) + 1)
        product_reads = [ProductRead.model_validate(i) for i in products]
        return ListProduct(
            items=product_reads,
            total=total,
            page=page,
            page_size=limit
        )
    

    async def create_product(self, new_product: ProductCreate, user_uid: str, image: UploadFile) -> ProductRead:
        #await self._save_product_image(file)
        sku = await self._generate_unique_sku(new_product.category_id, new_product.title)
        image_product = await self.save_product_image(image)
        product_data = new_product.model_dump()
        product = Product(
            **product_data,
            sku=sku,
            user_uid=user_uid
        )
        images_list = {
            "url": image_product,
            "alt": new_product.title or "",
            "order": 0,
            "is_main": True
        }
        try:
            res = await self.repo.create_product(product, images_list)
            product_read = ProductRead.model_validate(res)
            return product_read
                    
        except SQLAlchemyError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Ошибка: {e}')
        
    async def update_product_order(self, update_products: ProductUpdate) -> Product:
        try:
            product = await self.product_sku(update_products.sku)
            if not product:
                raise ValueError('Товар не существует')
            #Проверям на отрицательность товара на складе
            if update_products.stock is not None:
                new_quantity = product.stock - update_products.stock
                if new_quantity < 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail={
                            "message": "Недостаточно товара на складе",
                            "product_sku": product.sku,
                            "product_title": product.title,
                            "current_stock": product.stock,
                            "requested_reduction": update_products.stock,
                            "resulting_stock": new_quantity
                        }
                    )

            # Преобразуем схему в словарь
            update_dict = update_products.model_dump(exclude_unset=True, exclude={'sku'})
            # Передаем словарь в репозиторий
            updated_product = await self.repo.update_product(product, update_dict)
            return updated_product
        except SQLAlchemyError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Ошибка: {e}')
        except ValueError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
        
    async def update_product(self, update_products: ProductUpdate, image: UploadFile) -> Product:
        try:
            product = await self.product_sku(update_products.sku)
            if not product:
                raise ValueError('Товар не существует')
            new_up_product = ProductUpdate.model_construct(sku = update_products.sku).model_dump()
            old_product = ProductUpdate.model_validate(product).model_dump()
            for i, v in new_up_product.items():
                if v in [None, '']:
                    new_up_product[i] = old_product[i]
                new_up_product[i] = v

            # Передаем словарь в репозиторий
            updated_product = await self.repo.update_product(product, new_up_product)
            return updated_product
        except SQLAlchemyError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Ошибка: {e}')
        except ValueError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
        
    async def delete_product(self, sku: str| None, id_pr: int| None) -> None:
        try:
            await self.repo.delete_product(sku, id_pr)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))