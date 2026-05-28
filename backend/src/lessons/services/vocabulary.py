from src.lessons.enums import UserVocabularyStatusEnum
from src.lessons.models import UserVocabularyModel
from src.lessons.schemas import VocabularyBankItemDTO, VocabularyBankListDTO, VocabularyBankStatsDTO
from src.lessons.uow import LessonUnitOfWork


class VocabularyBankService:
    """Read-focused service for a student's existing vocabulary bank."""

    def __init__(self, uow: LessonUnitOfWork) -> None:
        """Initialize the service."""
        self._uow = uow

    async def list_user_vocabulary(
        self,
        *,
        user_id: int,
        status: UserVocabularyStatusEnum | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> VocabularyBankListDTO:
        """Return a paginated vocabulary list for one user."""
        async with self._uow as uow:
            items, total = await uow.user_vocabulary.list_for_user(
                user_id=user_id,
                status=status,
                search=search,
                limit=limit,
                offset=offset,
            )
            await uow.commit()
        return VocabularyBankListDTO(
            items=[self._vocabulary_item_to_dto(item) for item in items],
            total=total,
            limit=limit,
            offset=offset,
        )

    async def get_user_vocabulary_stats(self, *, user_id: int) -> VocabularyBankStatsDTO:
        """Return status counts for one user's vocabulary."""
        async with self._uow as uow:
            counts = await uow.user_vocabulary.count_by_status_for_user(user_id=user_id)
            await uow.commit()
        by_status = {status.value: counts.get(status.value, 0) for status in UserVocabularyStatusEnum}
        return VocabularyBankStatsDTO(total=sum(by_status.values()), by_status=by_status)

    def _vocabulary_item_to_dto(self, user_vocabulary: UserVocabularyModel) -> VocabularyBankItemDTO:
        vocabulary = user_vocabulary.vocabulary
        return VocabularyBankItemDTO(
            id=user_vocabulary.id,
            vocabulary_id=vocabulary.id,
            word=vocabulary.word,
            lemma=vocabulary.lemma,
            translation=vocabulary.translation,
            status=user_vocabulary.status,
            cefr_level=vocabulary.cerf_level,
            topic_tags=vocabulary.topic_tags,
            examples=vocabulary.examples,
            created_at=user_vocabulary.created_at,
            updated_at=user_vocabulary.updated_at,
        )
