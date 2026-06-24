from collections.abc import Callable, Mapping, Sequence
from typing import Any, ClassVar

from sqlalchemy import func, literal, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from src.infrastructure.database.base import Base


class BaseRepository[ModelType: Base]:
    """Base repository with common CRUD operations."""

    _lookup_separator: ClassVar[str] = "__"
    _supported_lookups: ClassVar[tuple[str, ...]] = (
        "exact",
        "ne",
        "in",
        "not_in",
        "lt",
        "lte",
        "gt",
        "gte",
        "isnull",
        "contains",
        "icontains",
        "startswith",
        "istartswith",
        "endswith",
        "iendswith",
    )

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

    def _parse_filter_key(self, key: str) -> tuple[str, str]:
        """Split a filter key into model field name and lookup operator."""
        field_name, separator, lookup = key.rpartition(self._lookup_separator)
        if not separator or lookup not in self._supported_lookups:
            return key, "exact"
        return field_name, lookup

    def _build_filter_condition(self, key: str, value: Any) -> Any:
        """Build SQLAlchemy condition from a Django-style lookup key."""
        field_name, lookup = self._parse_filter_key(key)
        field = self._get_model_field(field_name)
        lookup_handlers: dict[str, Callable[[Any, Any], Any]] = {
            "exact": lambda model_field, filter_value: (
                model_field.is_(None) if filter_value is None else model_field == filter_value
            ),
            "ne": lambda model_field, filter_value: (
                model_field.is_not(None) if filter_value is None else model_field != filter_value
            ),
            "in": lambda model_field, filter_value: model_field.in_(filter_value),
            "not_in": lambda model_field, filter_value: model_field.not_in(filter_value),
            "lt": lambda model_field, filter_value: model_field < filter_value,
            "lte": lambda model_field, filter_value: model_field <= filter_value,
            "gt": lambda model_field, filter_value: model_field > filter_value,
            "gte": lambda model_field, filter_value: model_field >= filter_value,
            "isnull": lambda model_field, filter_value: (
                model_field.is_(None) if filter_value else model_field.is_not(None)
            ),
            "contains": lambda model_field, filter_value: model_field.contains(filter_value),
            "icontains": lambda model_field, filter_value: model_field.ilike(f"%{filter_value}%"),
            "startswith": lambda model_field, filter_value: model_field.startswith(filter_value),
            "istartswith": lambda model_field, filter_value: model_field.ilike(f"{filter_value}%"),
            "endswith": lambda model_field, filter_value: model_field.endswith(filter_value),
            "iendswith": lambda model_field, filter_value: model_field.ilike(f"%{filter_value}"),
        }

        return lookup_handlers[lookup](field, value)

    def _normalize_filters(
        self,
        filters: Mapping[str, Any] | None = None,
        **filter_kwargs: Any,
    ) -> dict[str, Any]:
        """Merge explicit filter mapping with keyword filters."""
        return {**(dict(filters) if filters else {}), **filter_kwargs}

    def _ensure_safe_bulk_operation(self, filters: Mapping[str, Any] | None, allow_all: bool) -> None:
        """Guard bulk writes from accidentally touching every row."""
        if not filters and not allow_all:
            raise ValueError("Bulk operation without filters requires allow_all=True")

    def _apply_filters(self, query: Any, **filters: Any) -> Any:
        """Apply lookup filters to query."""
        for key, value in filters.items():
            query = query.where(self._build_filter_condition(key, value))
        return query

    def _apply_eager_loading(
        self,
        query: Any,
        joined: Sequence[str] | None = None,
        prefetched: Sequence[str] | None = None,
    ) -> Any:
        """Apply eager loading options to query."""
        if joined:
            for field in joined:
                query = query.options(joinedload(self._get_model_field(field)))

        if prefetched:
            for field in prefetched:
                query = query.options(selectinload(self._get_model_field(field)))

        return query

    def _apply_order_by(self, query: Any, order_by: str | Sequence[str] | None = None) -> Any:
        """Apply ordering by model fields.

        Use "-field_name" for descending order.
        """
        if order_by is None:
            return query

        order_fields = (order_by,) if isinstance(order_by, str) else order_by
        for field_name in order_fields:
            descending = field_name.startswith("-")
            normalized_field_name = field_name[1:] if descending else field_name
            field = self._get_model_field(normalized_field_name)
            query = query.order_by(field.desc() if descending else field.asc())
        return query

    def _build_select_query(
        self,
        filters: Mapping[str, Any] | None = None,
        joined: Sequence[str] | None = None,
        prefetched: Sequence[str] | None = None,
        order_by: str | Sequence[str] | None = None,
        **filter_kwargs: Any,
    ) -> Any:
        """Build common select query for read operations."""
        query = select(self.model)
        query = self._apply_filters(query, **self._normalize_filters(filters, **filter_kwargs))
        query = self._apply_eager_loading(query, joined=joined, prefetched=prefetched)
        return self._apply_order_by(query, order_by=order_by)

    async def get_by_id(
        self,
        id_value: Any,
        joined: Sequence[str] | None = None,
        prefetched: Sequence[str] | None = None,
        filters: Mapping[str, Any] | None = None,
        **filter_kwargs: Any,
    ) -> ModelType | None:
        """Get entity by primary key with optional eager loading.

        :param id_value: Value of the PK.
        :param joined: Fields for joinedload (analog of select_related).
        :param prefetched: Fields for selectinload (analog of prefetch_related).
        :param filters: Additional filters, e.g. {"user_id": 1}.
        :param filter_kwargs: Additional keyword filters.
        """
        query = select(self.model).where(self._get_model_field(self.pk_field) == id_value)
        query = self._apply_filters(query, **self._normalize_filters(filters, **filter_kwargs))
        query = self._apply_eager_loading(query, joined=joined, prefetched=prefetched)

        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_one(
        self,
        filters: Mapping[str, Any] | None = None,
        joined: Sequence[str] | None = None,
        prefetched: Sequence[str] | None = None,
        **filter_kwargs: Any,
    ) -> ModelType | None:
        """Get one entity by filters with optional eager loading."""
        query = self._build_select_query(filters=filters, joined=joined, prefetched=prefetched, **filter_kwargs)
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int | None = 100,
        filters: Mapping[str, Any] | None = None,
        joined: Sequence[str] | None = None,
        prefetched: Sequence[str] | None = None,
        order_by: str | Sequence[str] | None = None,
        **filter_kwargs: Any,
    ) -> list[ModelType]:
        """Get all entities with optional lookup filtering."""
        query = self._build_select_query(
            filters=filters,
            joined=joined,
            prefetched=prefetched,
            order_by=order_by,
            **filter_kwargs,
        )
        query = query.offset(skip)
        if limit is not None:
            query = query.limit(limit)
        result = await self.session.execute(query)
        return list(result.unique().scalars().all())

    async def first(
        self,
        filters: Mapping[str, Any] | None = None,
        joined: Sequence[str] | None = None,
        prefetched: Sequence[str] | None = None,
        order_by: str | Sequence[str] | None = None,
        **filter_kwargs: Any,
    ) -> ModelType | None:
        """Get first entity matched by filters with optional ordering."""
        query = self._build_select_query(
            filters=filters,
            joined=joined,
            prefetched=prefetched,
            order_by=order_by,
            **filter_kwargs,
        ).limit(1)
        result = await self.session.execute(query)
        return result.unique().scalars().first()

    async def get_all_and_count(
        self,
        skip: int = 0,
        limit: int | None = 100,
        filters: Mapping[str, Any] | None = None,
        joined: Sequence[str] | None = None,
        prefetched: Sequence[str] | None = None,
        order_by: str | Sequence[str] | None = None,
        **filter_kwargs: Any,
    ) -> tuple[list[ModelType], int]:
        """Get paginated entities and total count for the same filters."""
        normalized_filters = self._normalize_filters(filters, **filter_kwargs)
        total = await self.count(filters=normalized_filters)
        entities = await self.get_all(
            skip=skip,
            limit=limit,
            filters=normalized_filters,
            joined=joined,
            prefetched=prefetched,
            order_by=order_by,
        )
        return entities, total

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
        *,
        with_refresh: bool = False,
        filters: Mapping[str, Any] | None = None,
        values: Mapping[str, Any] | None = None,
        **kwargs: Any,
    ) -> ModelType | None:
        """Update entity by primary key value and optional extra filters."""
        entity = await self.get_by_id(id_value=id_value, filters=filters)
        if entity is None:
            return None

        update_values = {**(dict(values) if values else {}), **kwargs}
        for key, value in update_values.items():
            self._get_model_field(key)
            setattr(entity, key, value)

        await self.session.flush()
        if with_refresh:
            await self.session.refresh(entity)
        return entity

    async def update_one(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        values: Mapping[str, Any] | None = None,
        with_refresh: bool = False,
        **kwargs: Any,
    ) -> ModelType | None:
        """Update one entity matched by filters."""
        if not filters:
            raise ValueError("update_one requires filters")

        entity = await self.get_one(filters=filters)
        if entity is None:
            return None

        update_values = {**(dict(values) if values else {}), **kwargs}
        for key, value in update_values.items():
            self._get_model_field(key)
            setattr(entity, key, value)

        await self.session.flush()
        if with_refresh:
            await self.session.refresh(entity)
        return entity

    async def update_many(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        values: Mapping[str, Any] | None = None,
        allow_all: bool = False,
        **kwargs: Any,
    ) -> int:
        """Update all entities matched by filters and return affected count."""
        self._ensure_safe_bulk_operation(filters, allow_all)
        update_values = {**(dict(values) if values else {}), **kwargs}
        if not update_values:
            raise ValueError("update_many requires values")

        for key in update_values:
            self._get_model_field(key)

        entities = await self.get_all(limit=None, filters=filters)
        for entity in entities:
            for key, value in update_values.items():
                setattr(entity, key, value)

        await self.session.flush()
        return len(entities)

    async def delete(self, id_value: Any, filters: Mapping[str, Any] | None = None, **filter_kwargs: Any) -> bool:
        """Delete entity by primary key value and optional extra filters."""
        entity = await self.get_by_id(id_value=id_value, filters=filters, **filter_kwargs)
        if entity is None:
            return False

        await self.session.delete(entity)
        await self.session.flush()
        return True

    async def delete_many(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        allow_all: bool = False,
        **filter_kwargs: Any,
    ) -> int:
        """Delete all entities matched by filters and return affected count."""
        normalized_filters = self._normalize_filters(filters, **filter_kwargs)
        self._ensure_safe_bulk_operation(normalized_filters, allow_all)

        entities = await self.get_all(limit=None, filters=normalized_filters)
        for entity in entities:
            await self.session.delete(entity)
        await self.session.flush()
        return len(entities)

    async def exists(self, filters: Mapping[str, Any] | None = None, **filter_kwargs: Any) -> bool:
        """Check if entity exists with given filters."""
        query = select(literal(True)).select_from(self.model).limit(1)
        query = self._apply_filters(query, **self._normalize_filters(filters, **filter_kwargs))
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is True

    async def count(self, filters: Mapping[str, Any] | None = None, **filter_kwargs: Any) -> int:
        """Count entities with optional filtering."""
        query = select(func.count()).select_from(self.model)
        query = self._apply_filters(query, **self._normalize_filters(filters, **filter_kwargs))
        result = await self.session.execute(query)
        return int(result.scalar_one())

    async def update_or_create(self, defaults: dict[str, Any] | None = None, **kwargs: Any) -> tuple[ModelType, bool]:
        """Update or create entity."""
        defaults = defaults or {}

        stmt = select(self.model).filter_by(**kwargs)
        result = await self.session.execute(stmt)
        instance = result.scalars().first()

        if instance:
            for key, value in defaults.items():
                setattr(instance, key, value)
            return instance, False
        params = {**kwargs, **defaults}
        instance = self.model(**params)
        self.session.add(instance)
        return instance, True
