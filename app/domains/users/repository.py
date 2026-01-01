from typing import Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.domains.users.models import User

from sqlalchemy import select


class RepositoryUser:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_list_users(self) -> list[User]:
        """Получить список всех пользователей"""
        result = await self.db.scalars(select(User))
        return list(result.all())

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Найти пользователя по email"""
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_user_by_uid(self, uid: UUID) -> Optional[User]:
        """Найти пользователя по uid"""
        result = await self.db.scalar(
            select(User).where(User.uid == uid)
        )
        return result

    async def add(self, user: User) -> User:
        """Добавить пользователя"""
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def update_user(self, user: User, update_data: dict) -> User:
        """Обновить данные пользователя"""
        for field, value in update_data.items():
            setattr(user, field, value)
        
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def change_password(self, user: User, new_hashed_password: str) -> User:
        """Изменить пароль пользователя """
        user.password = new_hashed_password
        await self.db.commit()
        await self.db.refresh(user)
        return user
