import logging
from datetime import datetime, timedelta

from slugify import slugify

from src.infrastructure.database.session import get_standalone_db_session
from src.lessons.agents.lesson_generator import run_lesson_generation_pipeline
from src.lessons.agents.schemas import GeneratedLessonSchema, StudentProfileSchema, VocabEntrySchema
from src.lessons.enums import (
    LessonGenerationJobStatusEnum,
    LessonGenerationJobTriggerEnum,
    LessonStatusEnum,
    UserVocabularyStatusEnum,
)
from src.lessons.exceptions import (
    LessonGenerationBufferLimitException,
    LessonGenerationJobNotFoundException,
    LessonGenerationOnboardingRequiredException,
)
from src.lessons.models import GrammarConceptModel, LessonGenerationJobModel, LessonModel, VocabularyModel
from src.lessons.schemas import LessonGenerationJobDTO, LessonQueueDTO, LessonQueueItemDTO
from src.lessons.uow import LessonUnitOfWork, SqlAlchemyLessonUnitOfWork
from src.users.enums import LevelEnum
from src.users.models import UserModel

logger = logging.getLogger(__name__)

LESSON_GENERATION_BATCH_SIZE = 3
LESSON_GENERATION_FUTURE_LIMIT = 10
STALE_GENERATION_JOB_AFTER = timedelta(hours=2)


class LessonService:
    """Service for lesson business logic.

    Provides high-level operations for lesson generation and persistence.
    """

    def __init__(self, uow: LessonUnitOfWork) -> None:
        """Initialize lesson service.

        Args:
            uow: Lesson unit of work for transaction management.
        """
        self._uow = uow

    async def save_generated_lessons(
        self,
        user_id: int,
        profile: StudentProfileSchema,
        generated_lessons: list[GeneratedLessonSchema],
    ) -> list[LessonModel]:
        """Save generated lessons and related entities."""
        async with self._uow as uow:
            saved_lessons: list[LessonModel] = []
            for generated_lesson in generated_lessons:
                grammar_concept = await self._get_or_create_grammar_concept(
                    lesson=generated_lesson,
                    level=profile.level,
                )
                vocabulary_items = await self._save_vocabulary(
                    user_id=user_id,
                    level=profile.level,
                    lesson=generated_lesson,
                )
                lesson = await uow.lessons.create(
                    user_id=user_id,
                    grammar_concept_id=grammar_concept.id,
                    topic=generated_lesson.topic,
                    grammar_focus=generated_lesson.grammar_focus,
                    level=profile.level,
                    started_at=datetime.now(),
                    duration=generated_lesson.duration,
                    status=LessonStatusEnum.new,
                )
                for task in sorted(generated_lesson.tasks, key=lambda lesson_task: lesson_task.order):
                    await uow.lesson_tasks.create(
                        lesson_id=lesson.id,
                        order=task.order,
                        task_type=task.task_type,
                        title=task.title,
                        description=task.description,
                        duration=task.duration,
                    )
                for vocabulary in vocabulary_items:
                    await uow.lesson_vocabulary.create(
                        lesson_id=lesson.id,
                        vocabulary_id=vocabulary.id,
                    )
                saved_lessons.append(lesson)
            await uow.commit()
        return saved_lessons

    async def _get_or_create_grammar_concept(
        self,
        lesson: GeneratedLessonSchema,
        level: LevelEnum,
    ) -> GrammarConceptModel:
        """Get existing grammar concept or create a fallback one."""
        slug = slugify(lesson.grammar_focus)
        grammar_concept = await self._uow.grammar_concepts.get_by_slug(slug=slug)
        if grammar_concept is not None:
            return grammar_concept
        return await self._uow.grammar_concepts.create(
            name=lesson.grammar_focus,
            cefr_level=level,
            description=f"Generated grammar concept for {lesson.grammar_focus}.",
        )

    async def _save_vocabulary(
        self,
        user_id: int,
        level: LevelEnum,
        lesson: GeneratedLessonSchema,
    ) -> list[VocabularyModel]:
        """Save lesson vocabulary and user associations."""
        vocabulary_items: list[VocabularyModel] = []
        for vocabulary_entry in lesson.vocabulary:
            vocabulary = await self._get_or_create_vocabulary(
                entry=vocabulary_entry,
                level=level,
                topic=lesson.topic,
            )
            user_vocabulary = await self._uow.user_vocabulary.get_by_user_and_vocabulary(
                user_id=user_id,
                vocabulary_id=vocabulary.id,
            )
            if user_vocabulary is None:
                await self._uow.user_vocabulary.create(
                    user_id=user_id,
                    vocabulary_id=vocabulary.id,
                    status=UserVocabularyStatusEnum.new,
                )
            vocabulary_items.append(vocabulary)
        return vocabulary_items

    async def _get_or_create_vocabulary(
        self,
        entry: VocabEntrySchema,
        level: LevelEnum,
        topic: str,
    ) -> VocabularyModel:
        """Get existing vocabulary item or create it."""
        vocabulary = await self._uow.vocabulary.get_by_word(word=entry.word)
        if vocabulary is not None:
            return vocabulary
        return await self._uow.vocabulary.create(
            word=entry.word,
            lemma=entry.word.lower(),
            translation=entry.translation,
            cerf_level=level,
            topic_tags=[topic],
            examples=[entry.example],
        )


class LessonGenerationService:
    """Service for lesson generation orchestration and queue state."""

    def __init__(self, uow: LessonUnitOfWork) -> None:
        """Initialize the service."""
        self._uow = uow

    async def get_queue(self, user_id: int) -> LessonQueueDTO:
        """Return queue and latest generation status for a user."""
        async with self._uow as uow:
            await self._mark_stale_active_job_failed(uow=uow, user_id=user_id)
            lessons = await uow.lessons.get_uncompleted_queue_by_user_id(user_id=user_id)
            job = await uow.lesson_generation_jobs.get_active_by_user_id(user_id=user_id)
            if job is None:
                job = await uow.lesson_generation_jobs.get_latest_by_user_id(user_id=user_id)
            await uow.commit()
        return LessonQueueDTO(
            lessons=[self._lesson_to_queue_item(lesson) for lesson in lessons],
            generation_job=self._job_to_dto(job) if job is not None else None,
        )

    async def get_generation_job(self, user_id: int, job_id: int) -> LessonGenerationJobDTO:
        """Return one generation job owned by the user."""
        job: LessonGenerationJobModel | None = None
        async with self._uow as uow:
            job = await uow.lesson_generation_jobs.get_by_id_for_user(job_id=job_id, user_id=user_id)
            if job is not None and self._is_stale_active_job(job):
                job = await self._fail_stale_job(uow=uow, job=job)
            await uow.commit()
        if job is None:
            raise LessonGenerationJobNotFoundException
        return self._job_to_dto(job)

    async def start_generation(
        self,
        *,
        user: UserModel,
        trigger: LessonGenerationJobTriggerEnum = LessonGenerationJobTriggerEnum.manual,
    ) -> LessonGenerationJobDTO:
        """Start or reuse a lesson generation job."""
        if trigger == LessonGenerationJobTriggerEnum.manual:
            self._ensure_onboarding_done(user)

        buffer_limit_exceeded = False
        job: LessonGenerationJobModel | None = None
        async with self._uow as uow:
            await self._mark_stale_active_job_failed(uow=uow, user_id=user.id)
            active_job = await uow.lesson_generation_jobs.get_active_by_user_id(user_id=user.id)
            if active_job is not None:
                job = active_job
            elif trigger == LessonGenerationJobTriggerEnum.manual and await self._manual_buffer_exceeded(
                uow=uow,
                user_id=user.id,
            ):
                buffer_limit_exceeded = True
            else:
                job = await uow.lesson_generation_jobs.create(
                    user_id=user.id,
                    status=LessonGenerationJobStatusEnum.pending,
                    trigger=trigger,
                    requested_lessons_count=LESSON_GENERATION_BATCH_SIZE,
                    saved_lesson_ids=None,
                )
            await uow.commit()
        if buffer_limit_exceeded:
            raise LessonGenerationBufferLimitException
        if job is None:
            raise LessonGenerationJobNotFoundException
        return self._job_to_dto(job)

    async def start_auto_buffer_generation_if_needed(self, user_id: int) -> LessonGenerationJobDTO | None:
        """Start an auto-refill job when exactly one uncompleted lesson remains."""
        async with self._uow as uow:
            await self._mark_stale_active_job_failed(uow=uow, user_id=user_id)
            remaining_lessons = await uow.lessons.count_uncompleted_by_user_id(user_id=user_id)
            if remaining_lessons != 1:
                await uow.commit()
                return None

            active_job = await uow.lesson_generation_jobs.get_active_by_user_id(user_id=user_id)
            if active_job is not None:
                await uow.commit()
                return self._job_to_dto(active_job)

            job = await uow.lesson_generation_jobs.create(
                user_id=user_id,
                status=LessonGenerationJobStatusEnum.pending,
                trigger=LessonGenerationJobTriggerEnum.auto_buffer,
                requested_lessons_count=LESSON_GENERATION_BATCH_SIZE,
                saved_lesson_ids=None,
            )
            await uow.commit()
        return self._job_to_dto(job)

    async def _manual_buffer_exceeded(self, uow: LessonUnitOfWork, user_id: int) -> bool:
        uncompleted_count = await uow.lessons.count_uncompleted_by_user_id(user_id=user_id)
        return uncompleted_count + LESSON_GENERATION_BATCH_SIZE > LESSON_GENERATION_FUTURE_LIMIT

    def _ensure_onboarding_done(self, user: UserModel) -> None:
        profile = user.profile
        if profile is None or not profile.onboarding_done:
            raise LessonGenerationOnboardingRequiredException

    async def _mark_stale_active_job_failed(self, uow: LessonUnitOfWork, user_id: int) -> None:
        active_job = await uow.lesson_generation_jobs.get_active_by_user_id(user_id=user_id)
        if active_job is not None and self._is_stale_active_job(active_job):
            await self._fail_stale_job(uow=uow, job=active_job)

    async def _fail_stale_job(
        self,
        uow: LessonUnitOfWork,
        job: LessonGenerationJobModel,
    ) -> LessonGenerationJobModel:
        updated_job = await uow.lesson_generation_jobs.update(
            job.id,
            status=LessonGenerationJobStatusEnum.failed,
            error_code="generation_job_stale",
            error_message="Lesson generation was interrupted. Please start generation again.",
            finished_at=datetime.now(),
        )
        if updated_job is None:
            raise LessonGenerationJobNotFoundException
        return updated_job

    def _is_stale_active_job(self, job: LessonGenerationJobModel) -> bool:
        if job.status not in (LessonGenerationJobStatusEnum.pending, LessonGenerationJobStatusEnum.running):
            return False
        return datetime.now() - job.created_at > STALE_GENERATION_JOB_AFTER

    def _job_to_dto(self, job: LessonGenerationJobModel) -> LessonGenerationJobDTO:
        return LessonGenerationJobDTO.model_validate(job)

    def _lesson_to_queue_item(self, lesson: LessonModel) -> LessonQueueItemDTO:
        return LessonQueueItemDTO(
            id=lesson.id,
            topic=lesson.topic,
            grammar_focus=lesson.grammar_focus,
            duration=lesson.duration,
            status=lesson.status,
            task_count=len(lesson.lesson_tasks),
            vocabulary_count=len(lesson.lesson_vocabulary),
            created_at=lesson.created_at,
        )


async def run_lesson_generation_job(job_id: int, user_id: int) -> None:
    """Execute a persisted generation job in the background."""
    try:
        async with get_standalone_db_session() as session:
            uow = SqlAlchemyLessonUnitOfWork(session=session)
            async with uow:
                job = await uow.lesson_generation_jobs.get_by_id_for_user(job_id=job_id, user_id=user_id)
                if job is None:
                    logger.warning("Lesson generation job %s for user %s not found", job_id, user_id)
                    return
                if job.status != LessonGenerationJobStatusEnum.pending:
                    logger.info("Lesson generation job %s is not pending; skipping", job_id)
                    return
                await uow.lesson_generation_jobs.update(
                    job_id,
                    status=LessonGenerationJobStatusEnum.running,
                    started_at=datetime.now(),
                    error_code=None,
                    error_message=None,
                )
                await uow.commit()

        saved_lesson_ids = await run_lesson_generation_pipeline(user_id=user_id)

        async with get_standalone_db_session() as session:
            uow = SqlAlchemyLessonUnitOfWork(session=session)
            async with uow:
                await uow.lesson_generation_jobs.update(
                    job_id,
                    status=LessonGenerationJobStatusEnum.succeeded,
                    saved_lesson_ids=saved_lesson_ids,
                    finished_at=datetime.now(),
                    error_code=None,
                    error_message=None,
                )
                await uow.commit()
    except Exception:
        logger.exception("Lesson generation job %s failed", job_id)
        async with get_standalone_db_session() as session:
            uow = SqlAlchemyLessonUnitOfWork(session=session)
            async with uow:
                await uow.lesson_generation_jobs.update(
                    job_id,
                    status=LessonGenerationJobStatusEnum.failed,
                    error_code="lesson_generation_failed",
                    error_message="Lesson generation failed. Please try again.",
                    finished_at=datetime.now(),
                )
                await uow.commit()
