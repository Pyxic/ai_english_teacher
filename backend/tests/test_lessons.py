import pytest
from pydantic import ValidationError
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.lessons.agents.lesson_generator import LessonGenerationPipeline, validate_lessons
from src.lessons.agents.schemas import (
    CurriculumPlanSchema,
    GapAnalysis,
    GeneratedLessonSchema,
    LessonPipelineState,
    LessonSummarySchema,
    StudentProfileSchema,
    TaskEntrySchema,
    VocabEntrySchema,
)
from src.lessons.enums import (
    LessonGenerationJobStatusEnum,
    LessonGenerationJobTriggerEnum,
    LessonStatusEnum,
    TaskTypeEnum,
    UserVocabularyStatusEnum,
)
from src.lessons.exceptions import (
    LessonGenerationBufferLimitException,
    LessonGenerationJobNotFoundException,
    LessonGenerationOnboardingRequiredException,
)
from src.lessons.models import (
    GrammarConceptModel,
    LessonGenerationJobModel,
    LessonModel,
    LessonTaskModels,
    LessonVocabularyModel,
    UserVocabularyModel,
    VocabularyModel,
)
from src.lessons.services import LessonGenerationService, LessonService
from src.lessons.uow import SqlAlchemyLessonUnitOfWork
from src.users.enums import GoalEnum, LessonDurationEnum, LevelConfidenceEnum, LevelEnum, StudyFrequencyEnum
from src.users.models import StudentProfileModel, UserModel


def _make_generated_lesson() -> GeneratedLessonSchema:
    vocabulary = [
        VocabEntrySchema(word=f"word-{index}", translation=f"translation-{index}", example=f"Example {index}.")
        for index in range(6)
    ]
    tasks = [
        TaskEntrySchema(
            order=0,
            task_type=TaskTypeEnum.speaking_warmup,
            title="Warm up",
            description="Start speaking.",
            duration=300,
            agent_openers=["Hello"],
        ),
        TaskEntrySchema(
            order=1,
            task_type=TaskTypeEnum.grammar_drill,
            title="Grammar drill",
            description="Practice grammar.",
            duration=600,
            agent_openers=["Let's practice"],
        ),
        TaskEntrySchema(
            order=2,
            task_type=TaskTypeEnum.vocabulary,
            title="Vocabulary",
            description="Practice vocabulary.",
            duration=600,
            agent_openers=["Use these words"],
        ),
        TaskEntrySchema(
            order=3,
            task_type=TaskTypeEnum.free_talk,
            title="Free talk",
            description="Talk freely.",
            duration=300,
            agent_openers=["Tell me more"],
        ),
    ]
    return GeneratedLessonSchema(
        topic="Travel planning",
        duration=1800,
        objectives=["Plan a trip", "Use future forms"],
        grammar_focus="Future with Going To",
        agent_tone="encouraging",
        vocabulary=vocabulary,
        tasks=tasks,
        skip_grammar=[],
    )


def _make_profile() -> StudentProfileSchema:
    return StudentProfileSchema(
        level=LevelEnum.a2,
        goal="travel",
        study_frequency="3x_week",
        level_confidence="sure",
        weak_areas=["future_forms"],
        interests=["travel"],
        lesson_duration=LessonDurationEnum.standard,
        known_grammar=[],
        native_language="uk",
        notes=None,
        lessons_completed=0,
    )


async def _create_user_with_profile(
    dbsession: AsyncSession,
    *,
    email: str = "generation-user@example.com",
    onboarding_done: bool = True,
) -> UserModel:
    user = UserModel(
        email=email,
        first_name="Generation",
        last_name="User",
        password="hashed-password",  # noqa: S106
    )
    dbsession.add(user)
    await dbsession.flush()
    profile = StudentProfileModel(
        user_id=user.id,
        goal=GoalEnum.travel,
        study_frequency=StudyFrequencyEnum.thrice,
        level=LevelEnum.a2,
        level_confidence=LevelConfidenceEnum.sure,
        weak_areas=[],
        interests=["travel"],
        lesson_duration=LessonDurationEnum.standard,
        known_grammar=[],
        native_language="uk",
        notes=None,
        onboarding_done=onboarding_done,
        lessons_completed=0,
    )
    dbsession.add(profile)
    await dbsession.flush()
    user.profile = profile
    return user


def test_validate_lessons_accepts_valid_generated_lesson() -> None:
    """Test generated lesson validation happy path."""
    state: LessonPipelineState = {
        "user_id": 1,
        "generated_lessons": [_make_generated_lesson()],
    }

    result = validate_lessons(state)

    assert result["validation_errors"] == []
    assert result["retry_lesson_index"] is None
    assert "retry_count" not in result


def test_validate_lessons_collects_errors() -> None:
    """Test generated lesson validation errors."""
    lesson = _make_generated_lesson()
    lesson.tasks[0].task_type = TaskTypeEnum.vocabulary
    lesson.vocabulary = lesson.vocabulary[:3]
    state: LessonPipelineState = {
        "user_id": 1,
        "generated_lessons": [lesson],
    }

    result = validate_lessons(state)

    assert result["retry_count"] == 1
    assert result["retry_lesson_index"] == 1
    assert "Lesson 1: first task must be speaking_warmup" in result["validation_errors"]
    assert "Lesson 1: vocabulary count must be 6-10 (3)" in result["validation_errors"]


async def test_lesson_generation_pipeline_generates_lessons_sequentially() -> None:
    """Test class pipeline passes previous lessons into the next generated lesson."""

    class RecordingPipeline(LessonGenerationPipeline):
        def __init__(self) -> None:
            self.previous_lesson_counts: list[int] = []
            super().__init__()

        async def _generate_lesson(
            self,
            state: LessonPipelineState,
            summary: LessonSummarySchema,
            previous_lessons: list[GeneratedLessonSchema],
        ) -> GeneratedLessonSchema:
            self.previous_lesson_counts.append(len(previous_lessons))
            lesson = _make_generated_lesson()
            lesson.topic = summary.topic
            return lesson

    pipeline = RecordingPipeline()
    state: LessonPipelineState = {
        "user_id": 1,
        "profile": _make_profile(),
        "gap_analysis": GapAnalysis(
            priority_grammar=[],
            priority_vocabulary=[],
            fluency_issues=[],
            known_well=[],
            suggested_tone="encouraging",
        ),
        "curriculum": CurriculumPlanSchema(
            progression_note="Progress steadily.",
            reinforcement_strategy="Reuse prior vocabulary.",
            lessons=[
                LessonSummarySchema(
                    order_index=0,
                    topic="Travel planning",
                    grammar_focus="Future with going to",
                    vocabulary_theme="travel",
                    task_types=["speaking_warmup", "grammar_drill", "vocabulary", "free_talk"],
                ),
                LessonSummarySchema(
                    order_index=1,
                    topic="Hotel check-in",
                    grammar_focus="Polite requests",
                    vocabulary_theme="hotels",
                    task_types=["speaking_warmup", "grammar_drill", "vocabulary", "free_talk"],
                    reinforcement_from=[0],
                ),
            ],
        ),
    }

    result = await pipeline.generate_lessons(state=state)

    assert pipeline.previous_lesson_counts == [0, 1]
    assert [lesson.topic for lesson in result["generated_lessons"]] == ["Travel planning", "Hotel check-in"]


def test_lesson_generation_pipeline_rejects_invalid_batch_size() -> None:
    """Test pipeline configuration validation."""
    with pytest.raises(ValueError, match="lesson_batch_size must be positive"):
        LessonGenerationPipeline(lesson_batch_size=0)


def test_task_entry_schema_rejects_invalid_task_type() -> None:
    """Test task schema rejects non-contract task types."""
    with pytest.raises(ValidationError):
        TaskEntrySchema.model_validate(
            {
                "order": 0,
                "task_type": "matching",
                "title": "Matching",
                "description": "Match words.",
                "duration": 300,
                "agent_openers": [],
            },
        )


async def test_lesson_service_saves_generated_lessons(dbsession: AsyncSession) -> None:
    """Test generated lesson persistence."""
    user = UserModel(
        email="lesson-user@example.com",
        first_name="Lesson",
        last_name="User",
        password="hashed-password",  # noqa: S106
    )
    dbsession.add(user)
    await dbsession.flush()

    service = LessonService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))
    saved_lessons = await service.save_generated_lessons(
        user_id=user.id,
        profile=_make_profile(),
        generated_lessons=[_make_generated_lesson()],
    )

    assert len(saved_lessons) == 1
    assert saved_lessons[0].id is not None

    lesson_result = await dbsession.execute(select(LessonModel).where(LessonModel.user_id == user.id))
    lesson = lesson_result.scalar_one()
    assert lesson.topic == "Travel planning"
    assert lesson.status == LessonStatusEnum.new
    assert lesson.grammar_focus == "Future with Going To"

    grammar_result = await dbsession.execute(
        select(GrammarConceptModel).where(GrammarConceptModel.slug == "future-with-going-to")
    )
    grammar_concept = grammar_result.scalar_one()
    assert grammar_concept.slug == "future-with-going-to"

    tasks_result = await dbsession.execute(
        select(LessonTaskModels).where(LessonTaskModels.lesson_id == lesson.id).order_by(LessonTaskModels.order),
    )
    tasks = tasks_result.scalars().all()
    assert [task.task_type for task in tasks] == [
        TaskTypeEnum.speaking_warmup,
        TaskTypeEnum.grammar_drill,
        TaskTypeEnum.vocabulary,
        TaskTypeEnum.free_talk,
    ]

    expected_words = {f"word-{index}" for index in range(6)}
    vocabulary_result = await dbsession.execute(select(VocabularyModel).where(VocabularyModel.word.in_(expected_words)))
    vocabulary_items = vocabulary_result.scalars().all()
    assert len(vocabulary_items) == 6

    user_vocabulary_result = await dbsession.execute(
        select(UserVocabularyModel).where(UserVocabularyModel.user_id == user.id)
    )
    user_vocabulary_items = user_vocabulary_result.scalars().all()
    assert len(user_vocabulary_items) == 6
    assert all(item.status == UserVocabularyStatusEnum.new for item in user_vocabulary_items)

    lesson_vocabulary_result = await dbsession.execute(
        select(LessonVocabularyModel).where(LessonVocabularyModel.lesson_id == lesson.id),
    )
    lesson_vocabulary_items = lesson_vocabulary_result.scalars().all()
    assert len(lesson_vocabulary_items) == 6
    vocabulary_ids = {item.vocabulary_id for item in lesson_vocabulary_items}
    assert vocabulary_ids == {item.id for item in vocabulary_items}


async def test_lesson_generation_requires_completed_onboarding(dbsession: AsyncSession) -> None:
    """Test manual generation is blocked until onboarding is done."""
    user = await _create_user_with_profile(
        dbsession,
        email="not-onboarded-generation@example.com",
        onboarding_done=False,
    )
    service = LessonGenerationService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))

    with pytest.raises(LessonGenerationOnboardingRequiredException):
        await service.start_generation(user=user)

    result = await dbsession.execute(
        select(LessonGenerationJobModel).where(LessonGenerationJobModel.user_id == user.id)
    )
    assert result.scalars().all() == []


async def test_lesson_generation_start_creates_job_and_reuses_active_job(dbsession: AsyncSession) -> None:
    """Test first generation creates a job and duplicate starts reuse it."""
    user = await _create_user_with_profile(dbsession, email="active-generation@example.com")
    service = LessonGenerationService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))

    first_job = await service.start_generation(user=user)
    second_job = await service.start_generation(user=user)

    assert first_job.id == second_job.id
    assert first_job.status == LessonGenerationJobStatusEnum.pending
    assert first_job.trigger == LessonGenerationJobTriggerEnum.manual

    result = await dbsession.execute(
        select(LessonGenerationJobModel).where(LessonGenerationJobModel.user_id == user.id)
    )
    assert len(result.scalars().all()) == 1


async def test_lesson_generation_buffer_limit_rejects_manual_generation(dbsession: AsyncSession) -> None:
    """Test manual generation respects the 10 future lesson limit."""
    user = await _create_user_with_profile(dbsession, email="buffer-limit@example.com")
    service = LessonService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))
    await service.save_generated_lessons(
        user_id=user.id,
        profile=_make_profile(),
        generated_lessons=[_make_generated_lesson() for _ in range(8)],
    )
    generation_service = LessonGenerationService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))

    with pytest.raises(LessonGenerationBufferLimitException):
        await generation_service.start_generation(user=user)


async def test_lesson_generation_job_polling_is_owner_scoped(dbsession: AsyncSession) -> None:
    """Test generation job lookup only exposes jobs to the owner."""
    owner = await _create_user_with_profile(dbsession, email="job-owner@example.com")
    other_user = await _create_user_with_profile(dbsession, email="job-other@example.com")
    service = LessonGenerationService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))
    job = await service.start_generation(user=owner)

    owner_job = await service.get_generation_job(user_id=owner.id, job_id=job.id)

    assert owner_job.id == job.id
    with pytest.raises(LessonGenerationJobNotFoundException):
        await service.get_generation_job(user_id=other_user.id, job_id=job.id)


async def test_lesson_queue_includes_completed_lessons_and_active_job(dbsession: AsyncSession) -> None:
    """Test queue DTO includes visible lessons and active generation state."""
    user = await _create_user_with_profile(dbsession, email="queue-generation@example.com")
    service = LessonService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))
    saved_lessons = await service.save_generated_lessons(
        user_id=user.id,
        profile=_make_profile(),
        generated_lessons=[_make_generated_lesson(), _make_generated_lesson()],
    )
    await dbsession.execute(
        update(LessonModel).where(LessonModel.id == saved_lessons[0].id).values(status=LessonStatusEnum.finished)
    )
    generation_service = LessonGenerationService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))
    active_job = await generation_service.start_generation(user=user)

    queue = await generation_service.get_queue(user_id=user.id)

    assert [lesson.id for lesson in queue.lessons] == [saved_lessons[0].id, saved_lessons[1].id]
    assert queue.lessons[0].status == LessonStatusEnum.finished
    assert queue.generation_job is not None
    assert queue.generation_job.id == active_job.id


async def test_lesson_service_saves_exact_three_lesson_batch(dbsession: AsyncSession) -> None:
    """Test generated batch persistence can save exactly 3 lessons."""
    user = await _create_user_with_profile(dbsession, email="three-batch@example.com")
    service = LessonService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))

    saved_lessons = await service.save_generated_lessons(
        user_id=user.id,
        profile=_make_profile(),
        generated_lessons=[_make_generated_lesson(), _make_generated_lesson(), _make_generated_lesson()],
    )

    assert len(saved_lessons) == 3


async def test_auto_buffer_generation_starts_only_with_one_remaining_lesson(dbsession: AsyncSession) -> None:
    """Test auto-buffer helper starts once and reuses active jobs."""
    user = await _create_user_with_profile(dbsession, email="auto-buffer@example.com")
    service = LessonService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))
    saved_lessons = await service.save_generated_lessons(
        user_id=user.id,
        profile=_make_profile(),
        generated_lessons=[_make_generated_lesson()],
    )
    assert len(saved_lessons) == 1
    generation_service = LessonGenerationService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))

    first_job = await generation_service.start_auto_buffer_generation_if_needed(user_id=user.id)
    second_job = await generation_service.start_auto_buffer_generation_if_needed(user_id=user.id)

    assert first_job is not None
    assert first_job.trigger == LessonGenerationJobTriggerEnum.auto_buffer
    assert second_job is not None
    assert second_job.id == first_job.id
