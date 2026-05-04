import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.users.models import UserModel


async def test_user_model_persistence(dbsession: AsyncSession) -> None:
    """Test user model persistence and timestamp population."""
    email = f"{uuid.uuid4().hex}@example.com"
    user = UserModel(
        email=email,
        first_name="John",
        last_name="Doe",
        password="hashed-password",  # noqa: S106
    )

    dbsession.add(user)
    await dbsession.flush()
    await dbsession.refresh(user)

    result = await dbsession.execute(select(UserModel).where(UserModel.email == email))
    stored_user = result.scalar_one()

    assert stored_user.id is not None
    assert stored_user.email == email
    assert stored_user.first_name == "John"
    assert stored_user.last_name == "Doe"
    assert stored_user.password == "hashed-password"  # noqa: S105
    assert stored_user.created_at is not None
