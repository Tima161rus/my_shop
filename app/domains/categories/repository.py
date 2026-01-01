from app.domains.categories.schemas import (CategoryCreate,
                                            CategoryUpdate)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import SQLAlchemyError
from app.domains.categories.models import Category
from typing import Optional



class RepositoryCategory:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_category(self) -> list[Category]:
        categories = await self.db.scalars(select(Category).where(Category.is_active).
                                           options(selectinload(Category.parent)))
        return list(categories.all())
    
    async def get_category_slug(self, slug: str) -> Optional[Category]:
        return await self.db.scalar(select(Category).where(Category.slug == slug, Category.is_active))
    
    async def get_category_id(self, id: int) -> Optional[Category]:
        return await self.db.scalar(select(Category).where(Category.id == id, Category.is_active))
    
    async def list_category_with_children(self) -> list[Category]:
        categories = await self.db.scalars(select(Category).where(Category.is_active).options(selectinload(Category.children)))
        return list(categories.all())

    
    async def create_category(self, data: CategoryCreate) -> Optional[Category]:
        new_category = Category(**data.model_dump())
        if new_category.parent_id == 0:
            new_category.parent_id = None
        try:
            self.db.add(new_category)
            await self.db.commit()
            await self.db.refresh(new_category)
            return new_category
        except SQLAlchemyError:
            await self.db.rollback()
            raise ValueError('Ошибка базы данных')
        
    async def update(self, category: Category, up_category: CategoryUpdate) -> Optional[Category]:
        category_up = up_category.model_dump(exclude_unset=True)
        # Обработка parent_id
        if category_up.get('parent_id') == 0:
            category_up['parent_id'] = None
        for key, value in category_up.items():
            setattr(category, key, value)
        try:
            await self.db.commit()
            await self.db.refresh(category)
            return category
        except SQLAlchemyError as e:
            await self.db.rollback()
            if "foreign key constraint" in str(e).lower():
                raise ValueError("Указанная родительская категория не существует")
            raise ValueError(f'Ошибка базы данных: {str(e)}')
    
    async def delete(self, id: int) -> None:
        await self.db.execute(update(Category).where(Category.id == id).values(is_active = False))
        await self.db.commit()