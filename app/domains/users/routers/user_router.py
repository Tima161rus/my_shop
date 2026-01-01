from fastapi import Depends, APIRouter
from typing import Annotated
from fastapi.security import OAuth2PasswordRequestForm
from app.domains.users.models import User
from app.domains.users.schemas import (Token, UserCreate, 
                                      UserChangePassword, UserLogin, 
                                      UserRead, 
                                      UserUpdate)
from app.domains.users.service import ServiceUsers
from app.core.dependencies import get_current_active_user, get_service_factory

router = APIRouter(prefix="/auth", tags=["auth"],
                   responses={404: {"description": "Не найдено"}})


@router.get('/users', response_model=list[UserRead], summary="Список пользователей")
async def list_users(service: Annotated[ServiceUsers, Depends(get_service_factory(ServiceUsers))]):
    """Возвращает список всех активных пользователей (для админов)."""
    return await service.list_users()

@router.get('/me', response_model=UserRead, summary="Текущий пользователь")
async def get_me(service: Annotated[ServiceUsers, Depends(get_service_factory(ServiceUsers))],
                 user: Annotated[User, Depends(get_current_active_user)]):
    """Данные текущего авторизованного пользователя."""
    return await service.me_user(user.uid)

@router.post('/users', response_model=UserRead, status_code=201, summary="Создать пользователя")
async def create_user(data: UserCreate,
                      service: Annotated[ServiceUsers, Depends(get_service_factory(ServiceUsers))]):
    """Регистрация нового пользователя."""
    return await service.create_user(data)

@router.put('/me', response_model=UserRead, summary="Обновить профиль")
async def update_me(
        data: UserUpdate,
        service: Annotated[ServiceUsers, Depends(get_service_factory(ServiceUsers))],
        user: Annotated[User, Depends(get_current_active_user)]):
    """Обновление профиля текущего пользователя."""
    return await service.update_user(user, data)

@router.patch('/me/password', status_code=200, summary="Сменить пароль")
async def change_password(
        data: UserChangePassword,
        service: Annotated[ServiceUsers, Depends(get_service_factory(ServiceUsers))],
        user: Annotated[User, Depends(get_current_active_user)]):
    """Смена пароля текущего пользователя."""
    await service.change_password(data, user)
    return {'detail': 'Password changed'}


@router.post('/token', response_model=Token, summary="Получить токен (логин)")
async def obtain_token(service: Annotated[ServiceUsers, Depends(get_service_factory(ServiceUsers))],
                       form_data: OAuth2PasswordRequestForm = Depends()):
    """Получение access/refresh токенов по email и паролю."""
    return await service.login(UserLogin(email=form_data.username, password=form_data.password))

@router.post('/token/refresh', response_model=Token, summary="Обновить токен")
async def refresh_token(
    refresh_token: str,
    service: Annotated[ServiceUsers, Depends(get_service_factory(ServiceUsers))]
):
    """Обновление access/refresh по действующему refresh токену."""
    return await service.refresh_tokens(refresh_token)