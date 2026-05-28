from collections.abc import Sequence
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database.repositories import BaseRepository
from src.users.models import StudentProfileModel, UserModel
from src.users.schemas import ProfileCreateDTO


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

    async def get_by_id(
        self, id_value: Any, joined: Sequence[str] | None = None, prefetched: Sequence[str] | None = None
    ) -> UserModel | None:
        """Get user by ID.

        Args:
            id_value: User ID.
            joined: Fields for joinedload (analog of select_related).
            prefetched: Fields for selectinload (analog of prefetch_related).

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


class ProfileRepository(Protocol):
    """Protocol for user profile repository operations."""

    async def get_by_user_id(self, user_id: int) -> StudentProfileModel | None:
        """Get user profile by user ID.

        Args:
            user_id: Identifier of user

        Returns:
            User profile model if found, None otherwise.
        """
        ...

    async def complete_onboarding(self, user_id: int, data: ProfileCreateDTO) -> StudentProfileModel:
        """Update or create user profile."""
        ...

    async def update_by_user_id(self, user_id: int, values: dict[str, Any]) -> StudentProfileModel | None:
        """Update user profile by user ID."""
        ...

    async def update(
        self,
        id_value: Any,
        *,
        with_refresh: bool = False,
        filters: dict[str, Any] | None = None,
        values: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> StudentProfileModel | None:
        """Update user profile by ID."""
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


class SqlAlchemyProfileRepository(BaseRepository[StudentProfileModel]):
    """SQLAlchemy implementation of profile repository.

    Provides concrete database operations for user model.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialize repository with database session.

        Args:
            session: Async database session.
        """
        super().__init__(model=StudentProfileModel, session=session, pk_field="id")

    async def get_by_user_id(self, user_id: int) -> StudentProfileModel | None:
        """Get user profile by user ID."""
        result = await self.session.execute(
            select(StudentProfileModel).where(StudentProfileModel.user_id == user_id),
        )
        return result.scalar_one_or_none()

    async def complete_onboarding(self, user_id: int, data: ProfileCreateDTO) -> StudentProfileModel:
        """Update or create user profile."""
        defaults = data.model_dump(exclude_unset=True)
        defaults["onboarding_done"] = True
        instance, _ = await self.update_or_create(
            defaults=defaults,
            user_id=user_id,
        )
        return instance

    async def update_by_user_id(self, user_id: int, values: dict[str, Any]) -> StudentProfileModel | None:
        """Update user profile by user ID."""
        return await self.update_one(filters={"user_id": user_id}, values=values, with_refresh=True)
