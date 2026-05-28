from src.common.errors import NotFoundException
from src.users.exceptions import OnboardingAlreadyCompletedException
from src.users.models import StudentProfileModel, UserModel
from src.users.schemas import ProfileCreateDTO, ProfileUpdateDTO
from src.users.uow import UserUnitOfWork


class UserService:
    """Service for user business logic.

    Provides high-level operations for user management.
    """

    def __init__(self, uow: UserUnitOfWork) -> None:
        """Initialize user service.

        Args:
            uow: User unit of work for transaction management.
        """
        self._uow = uow

    async def get_user_by_id(self, user_id: int, raise_not_found: bool = True) -> UserModel | None:
        """Get user by ID.

        Args:
            user_id: User ID.
            raise_not_found: Whether to raise NotFoundException if user not found.

        Returns:
            User model if found, None otherwise.

        Raises:
            NotFoundException: If user not found and raise_not_found is True.
        """
        async with self._uow as uow:
            user = await uow.users.get_by_id(id_value=user_id, joined=["profile"])
            if user is None and raise_not_found:
                raise NotFoundException(message="User not found.")
            return user

    async def get_user_by_email(self, email: str) -> UserModel | None:
        """Get user by email.

        Args:
            email: User email address.

        Returns:
            User model if found, None otherwise.
        """
        return await self._uow.users.get_by_email(email=email)

    async def complete_onboarding(self, user: UserModel, data: ProfileCreateDTO) -> StudentProfileModel:
        """Complete onboarding for user."""
        async with self._uow as uow:
            profile = await uow.profiles.get_by_user_id(user_id=user.id)
            if profile is not None and profile.onboarding_done:
                raise OnboardingAlreadyCompletedException
            profile = await uow.profiles.complete_onboarding(user_id=user.id, data=data)
            await uow.commit()
        return profile

    async def get_profile(self, user: UserModel) -> StudentProfileModel:
        """Get profile for current user."""
        async with self._uow as uow:
            profile = await uow.profiles.get_by_user_id(user_id=user.id)
        if profile is None:
            raise NotFoundException(message="Profile not found.")
        return profile

    async def update_profile(self, user: UserModel, data: ProfileUpdateDTO) -> StudentProfileModel:
        """Update profile for current user."""
        values = data.model_dump(exclude_unset=True)
        async with self._uow as uow:
            profile = await uow.profiles.get_by_user_id(user_id=user.id)
            if profile is not None and values:
                profile = await uow.profiles.update_by_user_id(user_id=user.id, values=values)
                await uow.commit()
        if profile is None:
            raise NotFoundException(message="Profile not found.")
        return profile
