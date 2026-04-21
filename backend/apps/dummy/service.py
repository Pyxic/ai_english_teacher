from collections.abc import Sequence

from backend.apps.dummy.entities import DummyEntity
from backend.apps.dummy.uow import DummyUnitOfWork


class DummyService:
    """Application service for dummy use-cases."""

    def __init__(self, uow: DummyUnitOfWork) -> None:
        self._uow = uow

    async def create_dummy(self, name: str) -> None:
        """Create dummy entity."""
        async with self._uow as uow:
            await uow.dummies.create(name=name)
            await uow.commit()

    async def list_dummies(self, limit: int, offset: int) -> Sequence[DummyEntity]:
        """Return paginated dummies."""
        async with self._uow as uow:
            return await uow.dummies.list(limit=limit, offset=offset)
