from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database.repositories import BaseRepository
from src.users.models import UserModel


async def _create_user(dbsession: AsyncSession, *, email: str, first_name: str) -> UserModel:
    user = UserModel(
        email=email,
        first_name=first_name,
        last_name="Repository",
        password=f"hashed-{email}",
    )
    dbsession.add(user)
    await dbsession.flush()
    return user


async def test_get_all_orders_by_single_and_multiple_fields(dbsession: AsyncSession) -> None:
    """Test repository get_all applies ascending and descending ordering."""
    await _create_user(dbsession, email="charlie@example.com", first_name="Charlie")
    await _create_user(dbsession, email="alice-b@example.com", first_name="Alice")
    await _create_user(dbsession, email="alice-a@example.com", first_name="Alice")

    repository = BaseRepository(UserModel, dbsession)

    users = await repository.get_all(order_by=("first_name", "-email"))

    assert [(user.first_name, user.email) for user in users] == [
        ("Alice", "alice-b@example.com"),
        ("Alice", "alice-a@example.com"),
        ("Charlie", "charlie@example.com"),
    ]


async def test_first_returns_first_ordered_match(dbsession: AsyncSession) -> None:
    """Test repository first returns one row using the requested ordering."""
    await _create_user(dbsession, email="old@example.com", first_name="Old")
    await _create_user(dbsession, email="new@example.com", first_name="New")

    repository = BaseRepository(UserModel, dbsession)

    user = await repository.first(order_by="-id")

    assert user is not None
    assert user.email == "new@example.com"


async def test_get_all_and_count_uses_filters_and_ignores_pagination_for_count(dbsession: AsyncSession) -> None:
    """Test get_all_and_count returns a paginated page and full filtered total."""
    await _create_user(dbsession, email="a-one@example.com", first_name="A")
    await _create_user(dbsession, email="a-two@example.com", first_name="A")
    await _create_user(dbsession, email="a-three@example.com", first_name="A")
    await _create_user(dbsession, email="b-one@example.com", first_name="B")

    repository = BaseRepository(UserModel, dbsession)

    users, total = await repository.get_all_and_count(
        skip=1,
        limit=1,
        filters={"first_name": "A"},
        order_by="email",
    )

    assert total == 3
    assert [user.email for user in users] == ["a-three@example.com"]
