import asyncio
from collections.abc import Awaitable, Callable
from typing import Concatenate

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from config.settings import settings
from src.infrastructure.database.model_loader import load_all_models
from src.infrastructure.database.session import get_standalone_db_session


async def wrap_db_ctx[**P, T](
    func: Callable[Concatenate[AsyncSession, P], Awaitable[T]],
    *args: P.args,
    **kwargs: P.kwargs,
) -> T:
    """Run async function inside standalone SQLAlchemy session context."""
    load_all_models()
    async with get_standalone_db_session() as session:
        return await func(session, *args, **kwargs)


def async_to_sync[**P, T](
    func: Callable[Concatenate[AsyncSession, P], Awaitable[T]],
    *args: P.args,
    **kwargs: P.kwargs,
) -> T:
    """Run async database function from synchronous code."""
    return asyncio.run(wrap_db_ctx(func, *args, **kwargs))


def _ensure_test_database_context() -> None:
    if settings.environment != "pytest":
        raise RuntimeError("Database create/drop helpers are only allowed in pytest environment")

    if not settings.db_base.endswith("_test"):
        raise RuntimeError(
            f'Database create/drop helpers require a test database name, got "{settings.db_base}"',
        )


async def create_database() -> None:
    """Create a database."""
    _ensure_test_database_context()
    db_url = make_url(str(settings.db_url.with_path("/postgres")))
    engine = create_async_engine(db_url, isolation_level="AUTOCOMMIT")

    async with engine.connect() as conn:
        database_existance = await conn.execute(
            text(
                "SELECT 1 FROM pg_database WHERE datname=:db_name",
            ),
            {"db_name": settings.db_base},
        )
        database_exists = database_existance.scalar() == 1

    if database_exists:
        await drop_database()

    async with engine.connect() as conn:
        await conn.execute(
            text(
                f'CREATE DATABASE "{settings.db_base}" ENCODING "utf8" TEMPLATE template1',
            )
        )


async def drop_database() -> None:
    """Drop current database."""
    _ensure_test_database_context()
    db_url = make_url(str(settings.db_url.with_path("/postgres")))
    engine = create_async_engine(db_url, isolation_level="AUTOCOMMIT")
    async with engine.connect() as conn:
        disc_users = (
            "SELECT pg_terminate_backend(pg_stat_activity.pid) "
            "FROM pg_stat_activity "
            "WHERE pg_stat_activity.datname = :db_name "
            "AND pid <> pg_backend_pid();"
        )
        await conn.execute(text(disc_users), {"db_name": settings.db_base})
        await conn.execute(text(f'DROP DATABASE "{settings.db_base}"'))
