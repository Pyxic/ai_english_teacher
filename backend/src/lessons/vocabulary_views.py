from typing import Annotated

from fastapi import APIRouter, Depends, Query

from src.auth.dependencies import get_current_user
from src.lessons.dependencies import get_vocabulary_bank_service
from src.lessons.enums import UserVocabularyStatusEnum
from src.lessons.schemas import VocabularyBankListDTO, VocabularyBankStatsDTO
from src.lessons.services import VocabularyBankService
from src.users.models import UserModel

router = APIRouter()


@router.get("", response_model=VocabularyBankListDTO)
async def list_vocabulary(
    status: UserVocabularyStatusEnum | None = None,
    search: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    user: UserModel = Depends(get_current_user),
    vocabulary_service: VocabularyBankService = Depends(get_vocabulary_bank_service),
) -> VocabularyBankListDTO:
    """Return the current user's vocabulary bank."""
    return await vocabulary_service.list_user_vocabulary(
        user_id=user.id,
        status=status,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/stats", response_model=VocabularyBankStatsDTO)
async def get_vocabulary_stats(
    user: UserModel = Depends(get_current_user),
    vocabulary_service: VocabularyBankService = Depends(get_vocabulary_bank_service),
) -> VocabularyBankStatsDTO:
    """Return status counts for the current user's vocabulary bank."""
    return await vocabulary_service.get_user_vocabulary_stats(user_id=user.id)
