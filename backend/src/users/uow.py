from types import TracebackType
from typing import Protocol, Self

from sqlalchemy.ext.asyncio import AsyncSession

from src.users.repository import (
    ProfileRepository,
    SqlAlchemyProfileRepository,
    SqlAlchemyUserRepository,
    UserRepository,
)


class UserUnitOfWork(Protocol):
    """Protocol for user unit of work operations.

    Defines the interface for transactional user operations.
    """

    @property
    def users(self) -> UserRepository:
        """User repository instance."""
        ...

    @property
    def profiles(self) -> ProfileRepository:
        """Profile repository instance."""
        ...

    async def __aenter__(self) -> Self:
        """Enter unit of work context."""
        ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Exit unit of work context."""
        ...

    async def commit(self) -> None:
        """Commit transaction."""
        ...

    async def rollback(self) -> None:
        """Rollback transaction."""
        ...


class SqlAlchemyUserUnitOfWork:
    """SQLAlchemy implementation of user unit of work.

    Manages database transactions and repository lifecycle.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialize unit of work with database session.

        Args:
            session: Async database session.
        """
        self._session = session
        self._user_repo: SqlAlchemyUserRepository | None = None
        self._profile_repo: SqlAlchemyProfileRepository | None = None

    async def __aenter__(self) -> Self:
        """Enter unit of work context.

        Returns:
            Self for context manager usage.
        """
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Exit unit of work context.

        Rolls back transaction if an exception occurred.

        Args:
            exc_type: Exception type if raised.
            exc: Exception instance if raised.
            tb: Traceback if exception raised.
        """
        if exc_type is not None:
            await self.rollback()

    @property
    def users(self) -> UserRepository:
        """Get user repository instance.

        Returns:
            Lazy-initialized user repository.
        """
        if self._user_repo is None:
            self._user_repo = SqlAlchemyUserRepository(session=self._session)
        return self._user_repo

    @property
    def profiles(self) -> ProfileRepository:
        """Get profile repository instance."""
        if self._profile_repo is None:
            self._profile_repo = SqlAlchemyProfileRepository(session=self._session)
        return self._profile_repo

    async def commit(self) -> None:
        """Commit current transaction."""
        await self._session.commit()

    async def rollback(self) -> None:
        """Rollback current transaction."""
        await self._session.rollback()
