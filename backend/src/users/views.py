from fastapi import APIRouter, Depends

from src.auth.dependencies import get_current_user
from src.users.dependencies import get_user_service
from src.users.models import UserModel
from src.users.schemas import ProfileCreateDTO, ProfileReadDTO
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
