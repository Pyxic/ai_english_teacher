from fastapi import APIRouter, Depends

from src.auth.dependencies import get_current_user
from src.users.dependencies import get_user_service
from src.users.models import UserModel
from src.users.schemas import ProfileCreateDTO, ProfileReadDTO, ProfileUpdateDTO
from src.users.services import UserService

users_router = APIRouter()


@users_router.post("/onboarding/complete", response_model=ProfileReadDTO)
async def complete_onboarding(
    data: ProfileCreateDTO,
    user_service: UserService = Depends(get_user_service),
    user: UserModel = Depends(get_current_user),
) -> ProfileReadDTO:
    """Complete onboarding for user."""
    profile = await user_service.complete_onboarding(user, data)
    return ProfileReadDTO.model_validate(profile)


@users_router.get("/profile", response_model=ProfileReadDTO)
async def get_profile(
    user_service: UserService = Depends(get_user_service),
    user: UserModel = Depends(get_current_user),
) -> ProfileReadDTO:
    """Get current user profile."""
    profile = await user_service.get_profile(user)
    return ProfileReadDTO.model_validate(profile)


@users_router.patch("/profile", response_model=ProfileReadDTO)
async def update_profile(
    data: ProfileUpdateDTO,
    user_service: UserService = Depends(get_user_service),
    user: UserModel = Depends(get_current_user),
) -> ProfileReadDTO:
    """Update current user profile."""
    profile = await user_service.update_profile(user, data)
    return ProfileReadDTO.model_validate(profile)
