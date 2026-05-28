from src.lessons.enums import UserVocabularyStatusEnum
from src.lessons.models import LessonMessagesModel, LessonTaskModels, LessonVocabularyModel
from src.lessons.schemas import LessonDetailDTO, LessonMessageDTO, LessonTaskDTO, LessonVocabularyDTO
from src.lessons.uow import LessonUnitOfWork


class LessonDetailService:
    """Read service for active and completed lesson detail views."""

    def __init__(self, uow: LessonUnitOfWork) -> None:
        """Initialize the service."""
        self._uow = uow

    async def get_lesson_detail(self, *, user_id: int, lesson_id: int) -> LessonDetailDTO | None:
        """Return one owned lesson with tasks, vocabulary, saved messages, and report state."""
        async with self._uow as uow:
            lesson = await uow.lessons.get_by_id(lesson_id, filters={"user_id": user_id})
            if lesson is None:
                await uow.commit()
                return None

            tasks = await uow.lesson_tasks.get_by_lesson_id(lesson_id=lesson.id)
            lesson_vocabulary = await uow.lesson_vocabulary.get_by_lesson_id(lesson_id=lesson.id)
            vocabulary_ids = [item.vocabulary_id for item in lesson_vocabulary]
            user_vocabulary_items = await uow.user_vocabulary.get_by_user_and_vocabulary_ids(
                user_id=user_id,
                vocabulary_ids=vocabulary_ids,
            )
            messages = await uow.lesson_messages.get_by_lesson_id(lesson_id=lesson.id)
            await uow.commit()

        user_status_by_vocabulary_id = {item.vocabulary_id: item.status for item in user_vocabulary_items}
        return LessonDetailDTO(
            id=lesson.id,
            topic=lesson.topic,
            grammar_focus=lesson.grammar_focus,
            duration=lesson.duration,
            status=lesson.status,
            started_at=lesson.started_at,
            finished_at=lesson.finished_at,
            report=lesson.report,
            tasks=[self._task_to_dto(task) for task in tasks],
            vocabulary=[
                self._lesson_vocabulary_to_dto(
                    lesson_vocabulary_item,
                    user_status=user_status_by_vocabulary_id.get(lesson_vocabulary_item.vocabulary_id),
                )
                for lesson_vocabulary_item in lesson_vocabulary
            ],
            messages=[self._message_to_dto(message) for message in messages],
        )

    def _task_to_dto(self, task: LessonTaskModels) -> LessonTaskDTO:
        return LessonTaskDTO.model_validate(task)

    def _lesson_vocabulary_to_dto(
        self,
        lesson_vocabulary: LessonVocabularyModel,
        *,
        user_status: UserVocabularyStatusEnum | None,
    ) -> LessonVocabularyDTO:
        vocabulary = lesson_vocabulary.vocabulary
        return LessonVocabularyDTO(
            id=vocabulary.id,
            word=vocabulary.word,
            lemma=vocabulary.lemma,
            translation=vocabulary.translation,
            cefr_level=vocabulary.cerf_level,
            topic_tags=vocabulary.topic_tags,
            examples=vocabulary.examples,
            user_status=user_status,
        )

    def _message_to_dto(self, message: LessonMessagesModel) -> LessonMessageDTO:
        return LessonMessageDTO.model_validate(message)
