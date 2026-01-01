# app/core/redis.py
import asyncio
from typing import Optional
from app.core.config import settings
from loguru import logger
from functools import lru_cache

from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError


class RedisConnections:
    def __init__(self):
        self.cache: Optional[Redis] = None
        self.tasks: Optional[Redis] = None
        self.cache_healthy: bool = False
        self.tasks_healthy: bool = False
    
    async def init(self) -> bool:
        """Инициализация Redis соединений"""
        try:
            self.cache = Redis.from_url(str(settings.redis_cache_url), decode_responses=True)
            self.tasks = Redis.from_url(str(settings.redis_tasks_url), decode_responses=True)
            self.cache_healthy = await self.cache.ping()
            self.tasks_healthy = await self.tasks.ping()
            
            return self.cache_healthy and self.tasks_healthy
        except Exception as e:
            print(f"Redis init error: {e}")
            self.cache_healthy = False
            self.tasks_healthy = False
            return False
    
    def get_cache_client(self) -> Redis:
        """Получить клиент для кеша"""
        if self.cache and self.cache_healthy:
            return self.cache
        raise RedisConnectionError("Redis cache not initialized or unhealthy")
    
    def get_tasks_client(self) -> Redis:
        """Получить клиент для задач"""
        if self.tasks and self.tasks_healthy:
            return self.tasks
        raise RedisConnectionError("Redis tasks not initialized or unhealthy")
    
    async def health_check(self) -> bool:
        """Проверить здоровье соединений"""
        try:
            if self.cache:
                self.cache_healthy = await self.cache.ping()
            if self.tasks:
                self.tasks_healthy = await self.tasks.ping()
            return self.cache_healthy and self.tasks_healthy
        except Exception:
            self.cache_healthy = False
            self.tasks_healthy = False
            return False
    
    async def reconnect(self) -> bool:
        """Переподключиться к Redis"""
        self.cache = None
        self.tasks = None
        self.cache_healthy = False
        self.tasks_healthy = False
        return await self.init()
    
    async def keys_all(self) -> list[str]:
        """Получить все ключи с обработкой ошибок"""
        try:
            client = self.get_cache_client()
            return await client.keys('*')
        except RedisConnectionError:
            print("Redis не подключен или не здоров")
            return []
        except Exception as e:
            print(f"Ошибка при получении ключей: {e}")
            return []
        
    async def get_namespace(self, namespace) -> list[str]:
        """Получить все ключи с обработкой ошибок"""
        try:
            client = self.get_cache_client()
            pattern = f':{namespace}:*'
            keys = []
            async for key in client.scan_iter(match=pattern):
                keys.append(key)
            
            return keys
        except RedisConnectionError:
            print("Redis не подключен или не здоров")
            return []
        except Exception as e:
            print(f"Ошибка при получении ключей: {e}")
            return []
        

# Создаем глобальный экземпляр (синглтон на уровне модуля)
redis_conn = RedisConnections()


def redis_health() -> dict[str, bool]:
    """Проверка здоровья Redis (для health checks)"""
    return {
        'cache': redis_conn.cache_healthy,
        'tasks': redis_conn.tasks_healthy
    }

