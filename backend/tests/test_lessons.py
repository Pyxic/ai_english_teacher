import pytest
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.lessons.agents.lesson_generator import validate_lessons
from src.lessons.agents.schemas import (
    GeneratedLessonSchema,
    LessonPipelineState,
    StudentProfileSchema,
    TaskEntrySchema,
    VocabEntrySchema,
)
from src.lessons.enums import LessonStatusEnum, TaskTypeEnum, UserVocabularyStatusEnum
from src.lessons.models import GrammarConceptModel, LessonModel, LessonTaskModels, UserVocabularyModel, VocabularyModel
from src.lessons.services import LessonService
from src.lessons.uow import SqlAlchemyLessonUnitOfWork
from src.users.enums import LessonDurationEnum, LevelEnum
from src.users.models import UserModel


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

    grammar_result = await dbsession.execute(select(GrammarConceptModel))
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

    vocabulary_result = await dbsession.execute(select(VocabularyModel))
    vocabulary_items = vocabulary_result.scalars().all()
    assert len(vocabulary_items) == 6

    user_vocabulary_result = await dbsession.execute(select(UserVocabularyModel))
    user_vocabulary_items = user_vocabulary_result.scalars().all()
    assert len(user_vocabulary_items) == 6
    assert all(item.status == UserVocabularyStatusEnum.new for item in user_vocabulary_items)
