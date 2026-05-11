from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import exc
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from starlette.requests import Request

from config import settings


async def get_db_session(request: Request) -> AsyncGenerator[AsyncSession]:
    """
    Create and get database session.

    :param request: current request.
    :yield: database session.
    """
    session: AsyncSession = request.app.state.db_session_factory()
    try:
        yield session
    except exc.SQLAlchemyError:
        await session.rollback()
        raise
    else:
        await session.commit()
    finally:
        await session.close()


@asynccontextmanager
async def get_standalone_db_session() -> AsyncGenerator[AsyncSession]:
    """Create standalone database session for scripts/background tasks."""
    engine = create_async_engine(str(settings.db_url))
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with factory() as session:
            try:
                yield session
            except exc.SQLAlchemyError:
                await session.rollback()
                raise
            else:
                await session.commit()
    finally:
        await engine.dispose()
