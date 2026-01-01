from abc import ABC, abstractmethod
from fastapi import UploadFile
from sqlalchemy import ColumnElement

from app.domains.product.models import Product
from app.domains.product.schemas import ListProduct, ProductCreate, ProductRead, ProductUpdate



class IProductService(ABC):
    
    @abstractmethod
    async def save_product_image(self, file: UploadFile) -> str:
        '''Сохранить картинку товара'''
        pass

    @abstractmethod
    async def remove_product_image(self, url: str | None) -> None:
        """Удаляет файл изображения, если он существует"""
        pass

    
    @abstractmethod
    async def product_id(self, id: int) -> Product:
        '''Получить продукт по id'''
        pass
    
    @abstractmethod
    async def product_sku(self, sku: str) -> Product:
        '''Получить продукт по sku'''
        pass

    @abstractmethod
    async def all_products(self, column: str, desc: bool, limit: int, offset: int, search: str| None) -> ListProduct:
        '''Вернуть список товаров с погинацией'''
        pass

    @abstractmethod
    async def create_product(self, new_product: ProductCreate, user_uid: str, image: UploadFile) -> ProductRead:
        '''Создать продукт'''
        pass

    @abstractmethod
    async def update_product_order(self, update_products: ProductUpdate) -> Product:
        '''Списать продукцию со склада'''
        pass

    @abstractmethod
    async def update_product(self, update_products: ProductUpdate, image: UploadFile) -> Product:
        '''Обновить продукт'''
        pass

    @abstractmethod
    async def delete_product(self, sku: str| None, id_pr: int| None) -> None:
        '''Удалить продукт'''
        pass


