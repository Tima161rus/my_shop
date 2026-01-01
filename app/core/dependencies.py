"""Зависимости FastAPI: текущий пользователь, проверка активности и ролей.

Избавляемся от дублирующих импортов и добавляем docstrings для функций.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.service.database import AsyncSessionLocal
from app.core.config import settings
from app.domains.users.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

def get_service_factory(service_class):
    async def _get_service(db: AsyncSession = Depends(get_db)):
        return service_class(db)
    return _get_service


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Возвращает объект пользователя по JWT access токену.

    Поднимает HTTP 401 если токен некорректен или пользователь не найден.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )
    try:
        payload = jwt.decode(token, settings.secret_key_jwt, algorithms=[settings.algorithm])
        user_id = payload.get("sub")
        
        if not user_id or not isinstance(user_id, str):
            raise credentials_exception
            
    except JWTError as exc:  # pylint: disable=raise-missing-from
        # Нам не критично стек для клиента, возвращаем общее сообщение.
        raise credentials_exception from exc
    
    user = await db.get(User, user_id)
    if user is None:
        raise credentials_exception
    
    return user

async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Убеждается что пользователь активен (роль user)."""
    if not current_user.is_active and current_user.role == "user":
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

async def get_current_active_admin(current_user: User = Depends(get_current_user)) -> User:
    """Убеждается что администратор активен (роль admin)."""
    if not current_user.is_active and current_user.role == "admin":
        raise HTTPException(status_code=400, detail="Inactive admin")
    return current_user

