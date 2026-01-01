from logging.config import fileConfig
from alembic import context
from app.core.config import settings
from app.core.service.database import Base

from app.domains.users.models import User
from app.domains.product.models import Product
from app.domains.categories.models import Category
from app.domains.orders.models import Order, OrderItem
from app.domains.cart.model import Cart, CartItem
from app.domains.review.models import Review, Vote
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

def run_migrations_offline() -> None:
    url = settings.db_url
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    from app.core.service.database import async_engine
    from sqlalchemy.ext.asyncio import AsyncEngine

    connectable = async_engine

    if isinstance(connectable, AsyncEngine):
        # Асинхронная версия с явным указанием типов
        async def run_async_migrations():
            async with connectable.connect() as connection:
                await connection.run_sync(do_run_migrations)

        import asyncio
        asyncio.run(run_async_migrations())
    else:
        # Синхронная версия
        with connectable.connect() as connection:  # type: ignore
            context.configure(
                connection=connection,
                target_metadata=target_metadata
            )
            with context.begin_transaction():
                context.run_migrations()

def do_run_migrations(connection):
    context.configure(
        connection=connection,
        target_metadata=target_metadata
    )
    with context.begin_transaction():
        context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()