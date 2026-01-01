# exceptions.py
class RepositoryError(Exception):
    """Базовое исключение репозитория"""
    pass

class RepositoryNotFoundError(RepositoryError):
    """Запись не найдена"""
    pass

class RepositoryIntegrityError(RepositoryError):
    """Ошибка целостности данных (unique, foreign key)"""
    pass

class RepositoryDatabaseError(RepositoryError):
    """Ошибка базы данных"""
    pass


from functools import wraps
from astroid import NotFoundError
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
import logging

logger = logging.getLogger(__name__)


def handle_database_exceptions(func):
    """Декоратор для обработки исключений БД в репозиториях"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except IntegrityError as e:
            logger.error(f"Integrity error in {func.__name__}: {e}")
            raise RepositoryError(f"Ошибка целостности данных: {str(e)}") from e
        except SQLAlchemyError as e:
            logger.error(f"Database error in {func.__name__}: {e}")
            raise RepositoryError(f"Ошибка базы данных: {str(e)}") from e
        except Exception as e:
            logger.error(f"Unexpected error in {func.__name__}: {e}")
            raise RepositoryError(f"Неожиданная ошибка: {str(e)}") from e
    return wrapper


def handle_service_exceptions(func):
    """Декоратор для обработки исключений в сервисах"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except NotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except RepositoryError as e:
            logger.error(f"Repository error in {func.__name__}: {e}")
            raise HTTPException(
                status_code=503, 
                detail="Service temporarily unavailable"
            )
        except Exception as e:
            logger.error(f"Unexpected error in {func.__name__}: {e}")
            raise HTTPException(
                status_code=500, 
                detail="Internal server error"
            )
    return wrapper