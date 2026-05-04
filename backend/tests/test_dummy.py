import uuid

from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.dummy.repository import SqlAlchemyDummyRepository


async def test_creation(
    fastapi_app: FastAPI,
    client: AsyncClient,
    dbsession: AsyncSession,
) -> None:
    """Tests dummy instance creation."""
    url = fastapi_app.url_path_for("create_dummy_model")
    test_name = uuid.uuid4().hex
    response = await client.post(url, json={"name": test_name})
    assert response.status_code == status.HTTP_200_OK
    repository = SqlAlchemyDummyRepository(dbsession)

    instances = await repository.get_all(name=test_name)
    assert instances[0].name == test_name


async def test_getting(
    fastapi_app: FastAPI,
    client: AsyncClient,
    dbsession: AsyncSession,
) -> None:
    """Tests dummy instance retrieval."""
    repository = SqlAlchemyDummyRepository(dbsession)
    test_name = uuid.uuid4().hex

    assert not await repository.get_all()

    await repository.create(name=test_name)
    url = fastapi_app.url_path_for("get_dummy_models")
    response = await client.get(url)
    dummies = response.json()

    assert response.status_code == status.HTTP_200_OK
    assert len(dummies) == 1
    assert dummies[0]["name"] == test_name
