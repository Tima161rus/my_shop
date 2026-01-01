"""Утилиты для работы с паролями и JWT токенами.

Используем Argon2 для хеширования паролей и библиотеку jose для кодирования/декодирования
JWT. Все функции имеют docstring для повышения читаемости и качества кода.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any

from argon2 import PasswordHasher
from jose import JWTError, jwt

from app.core.config import settings

SECRET_KEY = settings.secret_key_jwt
ALGORITHM = settings.algorithm
ACCESS_TOKEN_EXPIRE_MINUTES = settings.access_token_expire_minutes
REFRESH_TOKEN_EXPIRE_DAYS = settings.access_token_expire_days

ph = PasswordHasher()


def hash_password(password: str) -> str:
    """Возвращает Argon2-хеш пароля."""
    return ph.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверяет соответствие пароля хешу. Возвращает False при любой ошибке проверки."""
    try:
        return ph.verify(hashed_password, plain_password)
    except Exception:  # pylint: disable=broad-except
        return False


def _calc_exp(expires_delta: Optional[timedelta], default_delta: timedelta) -> int:
    """Вычисляет unix timestamp окончания срока действия токена."""
    expire_dt = datetime.now(timezone.utc) + (expires_delta or default_delta)
    return int(expire_dt.timestamp())


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Создаёт access JWT токен со сроком действия.

    data: произвольный payload (будет скопирован).
    expires_delta: переопределение времени жизни.
    """
    to_encode = data.copy()
    to_encode.update({"exp": _calc_exp(expires_delta, timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)), "type": "access"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Создаёт refresh JWT токен."""
    to_encode = data.copy()
    to_encode.update({"exp": _calc_exp(expires_delta, timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)), "type": "refresh"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_refresh_token(token: str) -> Optional[Dict[str, Any]]:
    """Декодирует refresh токен и возвращает payload либо None при ошибке/неверном type."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None
    if payload.get("type") != "refresh":
        return None
    return payload
    