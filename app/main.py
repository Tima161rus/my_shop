"""Точка входа FastAPI приложения: подключение роутеров и базовый health endpoint."""

import os
from pathlib import Path
import time
import uuid
from fastapi import Cookie, Depends, FastAPI, File, HTTPException, Header, UploadFile, Request, Response
from fastapi_cache import FastAPICache
from fastapi_cache.backends.redis import RedisBackend
from fastapi.responses import HTMLResponse, JSONResponse, ORJSONResponse
from contextlib import asynccontextmanager
from loguru import logger

from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse, FileResponse

from app.core.config import get_settings, Settings
from app.core.service.redis import redis_conn, redis_health
from app.core.service.database import check_db_connection


from app.domains.users.routers.user_router import router as user_router
from app.domains.categories.routers.category_router import router as category_router
from app.domains.product.routers.product_routr import router as product_router
from app.domains.cart.routers.cart_router import router as cart_router
from app.domains.orders.routers.order_routers import router as order_routers
from app.domains.analytics.routers.product_analytics_router import router as analitycs_router
from app.domains.review.routers.review_router import router as riview_router

logger.add(
    "logs/app.log",
    rotation="200 MB",
    retention="300 days",
    compression="zip",
    level="DEBUG"
)
from redis.exceptions import ConnectionError as RedisConnectionError


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Инициализация
    try:
        await redis_conn.init()
    except RedisConnectionError as e:
        logger.error(f"Redis connection error: {e}")
    except Exception as e:
        logger.error(f"Unexpected redis error: {e}")
    
    try:
        cache_client = redis_conn.get_cache_client()
        FastAPICache.init(RedisBackend(cache_client), prefix="fastapi-cache")
    except Exception as e:
        logger.error(f"FastAPICache init error: {e}")
    
    yield
    # Закрытие соединений
    if redis_conn.cache:
        await redis_conn.cache.close()
    if redis_conn.tasks:
        await redis_conn.tasks.close()


app = FastAPI(title="My FastAPI Application",
              lifespan= lifespan, version="1.0.0", default_response_class=ORJSONResponse)


app.include_router(user_router, prefix="/api/v1")
app.include_router(category_router, prefix="/api/v1")
app.include_router(product_router, prefix="/api/v1")
app.include_router(cart_router, prefix="/api/v1")
app.include_router(order_routers, prefix="/api/v1")
app.include_router(analitycs_router, prefix="/api/v1")
app.include_router(riview_router, prefix="/api/v1")

app.mount("/media", StaticFiles(directory="media"), name="media")

@app.get("/")
async def read_root():
    return {"message": "Welcome to My FastAPI Application!"}

@app.get("/settings")
async def get_app_settings(settings: Settings = Depends(get_settings)):
    """
    Возвращает текущие настройки приложения.
    """
    return {
        "app_name": settings.app_name,
        "admin_email": settings.admin_email,
        "database_url": settings.db_url,

    }

@app.get('/health')
async def health_app():
    results = {}
    db_result = await check_db_connection()
    results["database"] = db_result
    results['redis'] = redis_health()
    return results



