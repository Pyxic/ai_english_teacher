"""Base repository with common CRUD operations."""

from typing import Any

from sqlalchemy import func, literal, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db.base import Base


class BaseRepository[ModelType: Base]:
    """Base repository with common CRUD operations."""

    def __init__(
        self,
        model: type[ModelType],
        session: AsyncSession,
        pk_field: str = "id",
    ) -> None:
        self.model = model
        self.session = session
        self.pk_field = pk_field

    def _get_model_field(self, field_name: str) -> Any:
        """
        Return model field by name.

        :raises ValueError: if model does not define the field.
        """
        if not hasattr(self.model, field_name):
            raise ValueError(
                f"Unknown field '{field_name}' for model {self.model.__name__}",
            )
        return getattr(self.model, field_name)

    def _apply_filters(self, query: Any, **filters: Any) -> Any:
        """Apply exact-match filters to query."""
        for key, value in filters.items():
            query = query.where(self._get_model_field(key) == value)
        return query

    async def get_by_id(self, id_value: Any) -> ModelType | None:
        """Get entity by primary key value."""
        result = await self.session.execute(
            select(self.model).where(self._get_model_field(self.pk_field) == id_value),
        )
        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        **filters: Any,
    ) -> list[ModelType]:
        """Get all entities with optional exact-match filtering."""
        query = select(self.model)
        query = self._apply_filters(query, **filters)
        result = await self.session.execute(query.offset(skip).limit(limit))
        return list(result.scalars().all())

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> ModelType:
        """Create new entity."""
        entity = self.model(**kwargs)
        self.session.add(entity)
        await self.session.flush()
        if with_refresh:
            await self.session.refresh(entity)
        return entity

    async def update(
        self,
        id_value: Any,
        with_refresh: bool = False,
        **kwargs: Any,
    ) -> ModelType | None:
        """Update entity by primary key value."""
        entity = await self.get_by_id(id_value=id_value)
        if entity is None:
            return None

        for key, value in kwargs.items():
            self._get_model_field(key)
            setattr(entity, key, value)

        await self.session.flush()
        if with_refresh:
            await self.session.refresh(entity)
        return entity

    async def delete(self, id_value: Any) -> bool:
        """Delete entity by primary key value."""
        entity = await self.get_by_id(id_value=id_value)
        if entity is None:
            return False

        await self.session.delete(entity)
        await self.session.flush()
        return True

    async def exists(self, **filters: Any) -> bool:
        """Check if entity exists with given filters."""
        query = select(literal(True)).select_from(self.model).limit(1)
        query = self._apply_filters(query, **filters)
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is True

    async def count(self, **filters: Any) -> int:
        """Count entities with optional filtering."""
        query = select(func.count()).select_from(self.model)
        query = self._apply_filters(query, **filters)
        result = await self.session.execute(query)
        return int(result.scalar_one())
