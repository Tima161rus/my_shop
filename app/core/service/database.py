from sqlalchemy import text
from sqlalchemy.orm import  DeclarativeBase
from app.core.config import ASYNC_DATABASE_URL
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from loguru import logger

async_engine = create_async_engine(
    ASYNC_DATABASE_URL,        
    pool_size=10,              # Размер пула (10 соединений)
    max_overflow=20,           # Дополнительные соединения (до 20)
    pool_timeout=30,           # Таймаут для получения соединения (30 секунд)
    pool_recycle=3600          # Время перерасхода (пересоздание соединений через 1 час)
)


AsyncSessionLocal = async_sessionmaker(
    async_engine, 
    class_=AsyncSession, 
    expire_on_commit=False
    )

class Base(DeclarativeBase):
    pass


async def check_db_connection() -> dict:
    """Проверка подключения к БД"""
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        logger.info("Database connection OK")
        return {"status": "healthy"}
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return {"status": "degraded"}


