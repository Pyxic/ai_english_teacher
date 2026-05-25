import uuid
from collections.abc import Callable
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.dummy.repository import SqlAlchemyDummyRepository


async def test_creation(
    fastapi_app: FastAPI,
    client: AsyncClient,
    dbsession: AsyncSession,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Tests dummy instance creation."""
    url = fastapi_app.url_path_for("create_dummy_model")
    test_name = uuid.uuid4().hex
    response = await client.post(
        url,
        json={"name": test_name},
        headers=make_auth_headers({"id": 123, "email": "user@example.com"}),
    )
    assert response.status_code == status.HTTP_200_OK
    repository = SqlAlchemyDummyRepository(dbsession)

    instances = await repository.get_all(name=test_name)
    assert instances[0].name == test_name


async def test_getting(
    fastapi_app: FastAPI,
    client: AsyncClient,
    dbsession: AsyncSession,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Tests dummy instance retrieval."""
    repository = SqlAlchemyDummyRepository(dbsession)
    test_name = uuid.uuid4().hex

    assert not await repository.get_all()

    await repository.create(name=test_name)
    url = fastapi_app.url_path_for("get_dummy_models")
    response = await client.get(url, headers=make_auth_headers({"id": 123, "email": "user@example.com"}))
    dummies = response.json()

    assert response.status_code == status.HTTP_200_OK
    assert len(dummies) == 1
    assert dummies[0]["name"] == test_name


async def test_repository_get_by_id_with_extra_filters(dbsession: AsyncSession) -> None:
    """Repository can constrain primary-key lookups with additional filters."""
    repository = SqlAlchemyDummyRepository(dbsession)
    test_name = uuid.uuid4().hex
    dummy = await repository.create(name=test_name)

    assert await repository.get_by_id(dummy.id, filters={"name": test_name}) == dummy
    assert await repository.get_by_id(dummy.id, filters={"name": "other"}) is None


async def test_repository_update_by_id_with_extra_filters(dbsession: AsyncSession) -> None:
    """Repository only updates by primary key when additional filters also match."""
    repository = SqlAlchemyDummyRepository(dbsession)
    old_name = uuid.uuid4().hex
    new_name = uuid.uuid4().hex
    dummy = await repository.create(name=old_name)

    assert await repository.update(dummy.id, filters={"name": "other"}, values={"name": new_name}) is None
    unchanged = await repository.get_by_id(dummy.id)
    assert unchanged is not None
    assert unchanged.name == old_name

    updated = await repository.update(dummy.id, filters={"name": old_name}, values={"name": new_name})

    assert updated is not None
    assert updated.name == new_name


async def test_repository_lookup_filters(dbsession: AsyncSession) -> None:
    """Repository supports lookup filters such as __in."""
    repository = SqlAlchemyDummyRepository(dbsession)
    first_name = uuid.uuid4().hex
    second_name = uuid.uuid4().hex
    third_name = uuid.uuid4().hex
    await repository.create(name=first_name)
    await repository.create(name=second_name)
    await repository.create(name=third_name)

    rows = await repository.get_all(filters={"name__in": [first_name, second_name]})

    assert {row.name for row in rows} == {first_name, second_name}


async def test_repository_bulk_writes_require_explicit_allow_all(dbsession: AsyncSession) -> None:
    """Repository protects bulk writes from accidental full-table mutations."""
    repository = SqlAlchemyDummyRepository(dbsession)

    with pytest.raises(ValueError, match="allow_all=True"):
        await repository.update_many(values={"name": "updated"})

    with pytest.raises(ValueError, match="allow_all=True"):
        await repository.delete_many()
