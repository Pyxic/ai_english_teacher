from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database.session import get_db_session
from src.users.services import UserService
from src.users.uow import SqlAlchemyUserUnitOfWork, UserUnitOfWork


def get_user_uow(
    session: AsyncSession = Depends(get_db_session),
) -> UserUnitOfWork:
    """Dependency provider for user unit of work.

    Args:
        session: Async database session.

    Returns:
        UserUnitOfWork instance for managing user transactions.
    """
    return SqlAlchemyUserUnitOfWork(session=session)


def get_user_service(
    uow: UserUnitOfWork = Depends(get_user_uow),
) -> UserService:
    """Dependency provider for user service.

    Args:
        uow: User unit of work instance.

    Returns:
        UserService instance for user business logic.
    """
    return UserService(uow=uow)
