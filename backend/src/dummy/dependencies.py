from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.dummy.services import DummyService
from src.dummy.uow import DummyUnitOfWork, SqlAlchemyDummyUnitOfWork
from src.infrastructure.database.session import get_db_session


def get_dummy_uow(
    session: AsyncSession = Depends(get_db_session),
) -> DummyUnitOfWork:
    """Create UoW for dummy app bound to request DB session."""
    return SqlAlchemyDummyUnitOfWork(session=session)


def get_dummy_service(
    uow: DummyUnitOfWork = Depends(get_dummy_uow),
) -> DummyService:
    """Create dummy service with UoW dependency."""
    return DummyService(uow=uow)
