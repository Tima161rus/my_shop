from typing import Optional
from app.domains.categories.schemas import (CategoryCreate,
                                            CategoryRead,
                                            CategoryUpdate)
from sqlalchemy.ext.asyncio import AsyncSession
from app.domains.categories.models import Category
from app.domains.categories.repository import RepositoryCategory
from fastapi import HTTPException, status


class ServiceCategory:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = RepositoryCategory(self.db)
    
    async def list_category(self) -> list[Category]:
        return await self.repo.list_category()
    
    async def list_category_with_children(self) -> list[Category]:
        return await self.repo.list_category_with_children()
    
    async def create_category(self, data: CategoryCreate) -> CategoryRead:
        category = await self.repo.get_category_slug(data.slug)
        if category:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Категория с таким slug уже существует")
        new_category = await self.repo.create_category(data)
        return CategoryRead.model_validate(new_category)
    
    async def update(self, id: int, up_category: CategoryUpdate) -> Optional[Category]:
        category = await self.repo.get_category_id(id)
        if category is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Категории не существует")
        return await self.repo.update(category, up_category)
    
    async def delete(self, id:int) -> None:
        category = await self.repo.get_category_id(id)
        if category is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Категории не существует")
        await self.repo.delete(id)
