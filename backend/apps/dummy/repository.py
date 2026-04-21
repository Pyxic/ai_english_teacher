from collections.abc import Sequence
from typing import Any, Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from backend.apps.dummy.entities import DummyEntity
from backend.apps.dummy.models import DummyModel
from backend.db.repositories.base import BaseRepository


class DummyRepository(Protocol):
    """Repository contract for dummy aggregate."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> object:
        """Create new dummy record."""

    async def list(self, limit: int, offset: int) -> Sequence[DummyEntity]:
        """Return paginated dummy records."""


class SqlAlchemyDummyRepository(BaseRepository[DummyModel]):
    """SQLAlchemy implementation of dummy repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(model=DummyModel, session=session, pk_field="id")

    async def list(self, limit: int, offset: int) -> Sequence[DummyEntity]:
        """Fetch paginated rows and map them to domain entities."""
        rows = await self.get_all(skip=offset, limit=limit)
        return [DummyEntity(id=row.id, name=row.name) for row in rows]
