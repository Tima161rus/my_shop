from datetime import timedelta
from typing import Optional
from uuid import uuid7, UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.users.schemas import (
    Token, UserCreate, UserChangePassword, UserLogin, UserUpdate
)
from app.domains.users.models import User
from app.domains.users.repository import RepositoryUser
from app.core.sicreat import (
    hash_password, verify_password,
    create_refresh_token,
    create_access_token,
    verify_refresh_token
)


class ServiceUsers:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = RepositoryUser(db)

    async def list_users(self) -> list[User]:  
        """Получить список всех пользователей"""
        return await self.repo.get_list_users()
    
    async def me_user(self, uid: UUID) -> Optional[User]:
        """Получить пользователя"""
        return await self.repo.get_user_by_uid(uid)

    async def create_user(self, data: UserCreate) -> User:
        """Создать нового пользователя"""
        existing_user = await self.repo.get_user_by_email(data.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Пользователь с таким email уже существует"
            )
        
        hashed = hash_password(data.password)
        user = User(
            uid=uuid7(),
            email=data.email,
            phone=data.phone,
            password=hashed,
            username=data.username,
            first_name=data.first_name,
            last_name=data.last_name,
            is_active=True
        )
        
        return await self.repo.add(user)

    async def login(self, data: UserLogin) -> Token:
        """Аутентификация пользователя"""
        user = await self._authenticate_user(data.email, data.password)
        return await self._generate_tokens_for_user(user)

    async def refresh_tokens(self, refresh_token: str) -> Token:
        """Обновление access и refresh токенов"""
        user = await self._validate_refresh_token(refresh_token)
        return await self._generate_tokens_for_user(user)

    async def update_user(self, current_user: User, data: UserUpdate) -> User:
        """Обновление данных пользователя"""

        update_data = data.model_dump(exclude_unset=True)
        
        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Нет данных для обновления"
            )
        
        return await self.repo.update_user(current_user, update_data)

    async def change_password(self, data: UserChangePassword, current_user: User) -> User:
        """Изменение пароля пользователя"""

        await self._validate_password_change(data, current_user)
        
        new_hashed_password = hash_password(data.new_password)
        return await self.repo.change_password(current_user, new_hashed_password)

    # === ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ===

    async def _authenticate_user(self, email: str, password: str) -> User:
        """Аутентификация пользователя по email и паролю"""
        user = await self.repo.get_user_by_email(email)
        
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail='Пользователя с такой почтой не существует'
            )
        
        if not verify_password(password, user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail='Неверно введен пароль'
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail='Пользователь деактивирован'
            )
        
        return user

    async def _validate_refresh_token(self, refresh_token: str) -> User:
        """Валидация refresh token и получение пользователя"""
        payload = verify_refresh_token(refresh_token)
        
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Невалидный или просроченный refresh token"
            )
        
        user = await self.repo.get_user_by_uid(payload["sub"])
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Пользователь не найден"
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Пользователь деактивирован"
            )
        
        return user

    async def _validate_password_change(self, data: UserChangePassword, user: User) -> None:
        """Валидация данных для изменения пароля"""

        if not verify_password(data.current_password, user.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Неверно указан текущий пароль'
            )


        if verify_password(data.new_password, user.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Новый пароль не должен совпадать со старым'
            )


    async def _generate_tokens_for_user(self, user: User) -> Token:
        """Генерация access и refresh токенов для пользователя"""
        base_payload = {
            "sub": str(user.uid),
            "email": user.email
        }
        
        access_token = create_access_token(
            {**base_payload, "role": user.role, "type": "access"}, 
            timedelta(minutes=30)
        )
        refresh_token = create_refresh_token(
            {**base_payload, "type": "refresh"}, 
            timedelta(days=7)
        )
        
        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type='bearer'
        )