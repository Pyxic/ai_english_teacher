from types import TracebackType
from typing import Protocol, Self

from sqlalchemy.ext.asyncio import AsyncSession

from backend.apps.dummy.repository import DummyRepository, SqlAlchemyDummyRepository


class DummyUnitOfWork(Protocol):
    """Unit of work contract for dummy app."""

    @property
    def dummies(self) -> DummyRepository:
        """Access dummy repository bound to current transaction context."""

    async def __aenter__(self) -> Self:
        """Enter UoW scope."""

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Exit UoW scope."""

    async def commit(self) -> None:
        """Commit transaction."""

    async def rollback(self) -> None:
        """Rollback transaction."""


class SqlAlchemyDummyUnitOfWork:
    """UoW implementation for dummy app based on a provided session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._dummy_repo: SqlAlchemyDummyRepository | None = None

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            await self.rollback()

    @property
    def dummies(self) -> DummyRepository:
        """Return dummy repository bound to current session."""
        if self._dummy_repo is None:
            self._dummy_repo = SqlAlchemyDummyRepository(session=self._session)
        return self._dummy_repo

    async def commit(self) -> None:
        """Commit current transaction."""
        await self._session.commit()

    async def rollback(self) -> None:
        """Rollback current transaction."""
        await self._session.rollback()
