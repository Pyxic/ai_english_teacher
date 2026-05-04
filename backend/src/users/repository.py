from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database.repositories import BaseRepository
from src.users.models import UserModel


class UserRepository(Protocol):
    """Protocol for user repository operations.

    Defines the interface for user data access operations.
    """

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> object:
        """Create a new user.

        Args:
            with_refresh: Whether to refresh the created object.
            **kwargs: User attributes.

        Returns:
            Created user object.
        """
        ...

    async def get_by_id(self, id_value: Any) -> UserModel | None:
        """Get user by ID.

        Args:
            id_value: User ID.

        Returns:
            User model if found, None otherwise.
        """
        ...

    async def get_by_email(self, email: str) -> UserModel | None:
        """Get user by email.

        Args:
            email: User email address.

        Returns:
            User model if found, None otherwise.
        """
        ...


class SqlAlchemyUserRepository(BaseRepository[UserModel]):
    """SQLAlchemy implementation of user repository.

    Provides concrete database operations for user model.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session.

        Args:
            session: Async database session.
        """
        super().__init__(model=UserModel, session=session, pk_field="id")

    async def get_by_email(self, email: str) -> UserModel | None:
        """Get user by email (case-insensitive).

        Args:
            email: User email address.

        Returns:
            User model if found, None otherwise.
        """
        result = await self.session.execute(
            select(UserModel).where(UserModel.email == email.lower()),
        )
        return result.scalar_one_or_none()
