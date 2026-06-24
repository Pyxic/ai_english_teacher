"""Tests for EnglishTeacherAgent using LiveKit Agents testing framework.

Following livekit-agents skill requirement: MANDATORY testing for all agent implementations.
"""

# ruff: noqa: ANN001, ANN201, ANN202, D101, D102, D103, D400
# mypy: ignore-errors

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Any, TypeVar, cast

import pytest
from livekit.agents import ConversationItemAddedEvent, llm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from src.lessons.enums import LessonStatusEnum, TaskTypeEnum, UserVocabularyStatusEnum
from src.lessons.models import (
    GrammarConceptModel,
    LessonMessagesModel,
    LessonModel,
    LessonTaskModels,
    MistakeModel,
    UserVocabularyModel,
    VocabularyModel,
)
from src.lessons.realtime_agents.persistence_service import TeacherPersistenceService
from src.lessons.realtime_agents.teacher_agent import (
    LESSON_PROGRESS_TOPIC,
    LOCAL_LESSON_ID_ENV,
    LOCAL_USER_ID_ENV,
    EnglishTeacherAgent,
    _resolve_job_metadata,
)
from src.users.enums import GoalEnum, LessonDurationEnum, LevelConfidenceEnum, LevelEnum, StudyFrequencyEnum
from src.users.models import StudentProfileModel, UserModel

T = TypeVar("T")


def _freeze_datetime_now(monkeypatch: pytest.MonkeyPatch, target: str, frozen_now: datetime) -> None:
    class FrozenDatetime:
        @staticmethod
        def now() -> datetime:
            return frozen_now

    monkeypatch.setattr(target, FrozenDatetime)


def call_tool(method: object) -> Callable[..., Awaitable[T]]:
    return cast(Callable[..., Awaitable[T]], method)


class FakeTeacherPersistence:
    def __init__(self) -> None:
        self.saved_messages = []
        self.finish_saved_message_count = 0

    async def save_mistake(self, original: str, corrected: str, explanation: str) -> None:
        return None

    async def save_vocabulary(self, word: str, translation: str) -> None:
        return None

    async def finish_lesson(self, summary: str) -> bool:
        self.finish_saved_message_count = len(self.saved_messages)
        return True

    async def save_message(self, **kwargs: object) -> None:
        self.saved_messages.append(kwargs)

    async def update_level(self, detected_level: str) -> str:
        return f"Student level updated to {detected_level.upper()}."

    async def complete_task(self, task_id: int, lesson_id: int) -> str:
        return f"Task {task_id} completed."


class FakeLocalParticipant:
    def __init__(self) -> None:
        self.published_data = []

    async def publish_data(self, payload: str, *, reliable: bool = True, topic: str = "", **kwargs: object) -> None:
        self.published_data.append({"payload": payload, "reliable": reliable, "topic": topic, **kwargs})


class FakeRoom:
    def __init__(self) -> None:
        self.local_participant = FakeLocalParticipant()


@pytest.fixture
def fake_persistence() -> FakeTeacherPersistence:
    return FakeTeacherPersistence()


@pytest.fixture
def lesson_context():
    """Provide a sample lesson context for testing"""
    return {
        "name": "Maria",
        "native_language": "Spanish",
        "level": "b1",
        "goal": "improve speaking skills",
        "interests": ["travel", "food", "culture"],
        "weak_areas": ["past tense", "articles"],
        "known_grammar": ["present simple", "future tense"],
        "notes": "Student is enthusiastic but makes mistakes with past tense",
        "topic": "Travel experiences",
        "duration_minutes": 30,
        "grammar_focus": "past simple",
        "agent_tone": "friendly",
        "objectives": ["Practice past simple tense", "Learn travel vocabulary", "Improve fluency"],
        "vocabulary_list": ["destination", "itinerary", "accommodation", "landmark", "souvenir"],
        "task_sequence": [
            "speaking_warmup: Discuss recent travel",
            "grammar_drill: Practice past simple",
            "vocabulary: Introduce travel words",
            "free_talk: Share travel stories",
        ],
        "warmup_duration": 5,
    }


def test_agent_initialization(lesson_context, fake_persistence):
    """Test that agent initializes with correct instructions."""
    agent = EnglishTeacherAgent(lesson_context=lesson_context, persistence=fake_persistence)

    assert agent is not None
    assert agent.lesson_context == lesson_context
    assert "Maria" in agent.instructions
    assert "past simple" in agent.instructions
    assert "teach before drilling" in agent.instructions
    assert "Start with a micro-lesson" in agent.instructions


def test_resolve_job_metadata_requires_user_and_lesson_ids() -> None:
    with pytest.raises(ValueError, match="user_id is required"):
        _resolve_job_metadata("{}")

    with pytest.raises(ValueError, match="lesson_id is required"):
        _resolve_job_metadata('{"user_id": 1}')


def test_resolve_job_metadata_preserves_local_console_env_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(LOCAL_USER_ID_ENV, "11")
    monkeypatch.setenv(LOCAL_LESSON_ID_ENV, "22")

    assert _resolve_job_metadata(None) == (11, 22)


# =============================================================================
# FUNCTION TOOL TESTS
# =============================================================================


@pytest.mark.asyncio
async def test_correct_grammar_tool_records_correction(lesson_context, fake_persistence):
    """Test direct correct_grammar tool behavior."""
    agent = EnglishTeacherAgent(lesson_context=lesson_context, persistence=fake_persistence)

    result = await agent.correct_grammar(
        context=None,
        original="I go yesterday",
        corrected="I went yesterday",
        explanation="Use past tense for completed actions",
    )

    assert "Noted grammar correction" in result
    assert agent.grammar_corrections_count == 1


@pytest.mark.asyncio
async def test_grammar_correction_limit(lesson_context, fake_persistence):
    """Test that grammar corrections are limited to 3 per lesson."""
    agent = EnglishTeacherAgent(lesson_context=lesson_context, persistence=fake_persistence)

    for _ in range(3):
        await call_tool(agent.correct_grammar)(
            context=None,
            original="I go yesterday",
            corrected="I went yesterday",
            explanation="Use past tense for completed actions",
        )
    result = await call_tool(agent.correct_grammar)(
        context=None,
        original="I go yesterday",
        corrected="I went yesterday",
        explanation="Use past tense for completed actions",
    )

    assert result == "Grammar correction limit reached for this lesson."


@pytest.mark.asyncio
async def test_update_student_level_requires_minimum_exchanges(lesson_context, fake_persistence):
    """Test that update_student_level requires minimum 5 exchanges"""
    agent = EnglishTeacherAgent(lesson_context=lesson_context, persistence=fake_persistence)

    # Only 3 exchanges
    agent.exchange_count = 3

    # Try to call the tool directly (simulating LLM call)
    result = await call_tool(agent.update_student_level)(
        context=None, detected_level="b1", reasoning="Student shows good command of grammar"
    )

    # Should return error message about needing more exchanges
    assert "minimum 5 required" in result.lower()


@pytest.mark.asyncio
async def test_update_student_level_validates_level(lesson_context, fake_persistence):
    """Test that update_student_level validates CEFR level"""
    agent = EnglishTeacherAgent(lesson_context=lesson_context, persistence=fake_persistence)
    agent.exchange_count = 10  # Set sufficient exchanges

    # Test invalid level
    with pytest.raises(ValueError, match="Invalid level"):
        await call_tool(agent.update_student_level)(context=None, detected_level="invalid", reasoning="Test")

    # Test valid levels
    for level in ["a1", "a2", "b1", "b2", "c1"]:
        result = await call_tool(agent.update_student_level)(
            context=None,
            detected_level=level,
            reasoning="Test reasoning",
        )
        assert f"updated to {level.upper()}" in result


@pytest.mark.asyncio
async def test_exchange_count_tracking(lesson_context, fake_persistence):
    """Test that exchange count is tracked on user turn completion"""
    agent = EnglishTeacherAgent(lesson_context=lesson_context, persistence=fake_persistence)

    # Initial count should be 0
    assert agent.exchange_count == 0

    # Simulate user turn completions
    await agent.on_user_turn_completed(None, None)
    assert agent.exchange_count == 1

    await agent.on_user_turn_completed(None, None)
    assert agent.exchange_count == 2

    await agent.on_user_turn_completed(None, None)
    assert agent.exchange_count == 3


@pytest.mark.asyncio
async def test_conversation_item_added_schedules_text_message_save(lesson_context, fake_persistence):
    agent = EnglishTeacherAgent(lesson_context=lesson_context, persistence=fake_persistence)
    message = llm.ChatMessage(
        id="msg-user-1",
        role="user",
        content=["I visited Paris yesterday."],
        transcript_confidence=0.91,
    )

    agent.capture_conversation_message(ConversationItemAddedEvent(item=message))
    await agent.drain_message_saves()

    assert len(fake_persistence.saved_messages) == 1
    saved = fake_persistence.saved_messages[0]
    assert saved["role"] == "user"
    assert saved["content"] == "I visited Paris yesterday."
    assert saved["sequence"] == 1
    assert saved["source_message_id"] == "msg-user-1"
    assert saved["transcript_confidence"] == 0.91


@pytest.mark.asyncio
async def test_conversation_item_added_ignores_non_text_messages(lesson_context, fake_persistence):
    agent = EnglishTeacherAgent(lesson_context=lesson_context, persistence=fake_persistence)
    message = llm.ChatMessage(id="msg-empty", role="assistant", content=[])

    agent.capture_conversation_message(ConversationItemAddedEvent(item=message))
    await agent.drain_message_saves()

    assert fake_persistence.saved_messages == []


@pytest.mark.asyncio
async def test_end_lesson_drains_pending_message_saves(lesson_context):
    class SlowPersistence(FakeTeacherPersistence):
        async def save_message(self, **kwargs: object) -> None:
            await asyncio.sleep(0.01)
            await super().save_message(**kwargs)

    persistence = SlowPersistence()
    agent = EnglishTeacherAgent(lesson_context=lesson_context, persistence=persistence)
    message = llm.ChatMessage(id="msg-user-1", role="user", content=["Hello."])

    agent.capture_conversation_message(ConversationItemAddedEvent(item=message))
    await agent.end_lesson(context=None, summary="Lesson complete.", errors_count=0)

    assert len(persistence.saved_messages) == 1
    assert persistence.finish_saved_message_count == 1


# =============================================================================
# PERSISTENCE INTEGRATION TESTS
# =============================================================================


@pytest.fixture
async def lesson_data(_engine: AsyncEngine):
    session_maker = async_sessionmaker(_engine, expire_on_commit=False)
    async with session_maker() as dbsession:
        email = f"teacher-agent-{uuid.uuid4().hex}@example.com"
        user = UserModel(
            email=email,
            first_name="Teacher",
            last_name="Agent",
            password="hashed-password",  # noqa: S106
        )
        dbsession.add(user)
        await dbsession.flush()

        profile = StudentProfileModel(
            user_id=user.id,
            goal=GoalEnum.conversation,
            study_frequency=StudyFrequencyEnum.thrice,
            level=LevelEnum.b1,
            level_confidence=LevelConfidenceEnum.no_idea,
            weak_areas=["past tense"],
            interests=["travel"],
            lesson_duration=LessonDurationEnum.standard,
            known_grammar=[],
            native_language="uk",
            notes="Test profile",
            lessons_completed=3,
        )
        grammar = GrammarConceptModel(
            name=f"Past Simple {uuid.uuid4().hex}", cefr_level=LevelEnum.b1, description="Past simple"
        )
        dbsession.add_all([profile, grammar])
        await dbsession.flush()

        lesson = LessonModel(
            user_id=user.id,
            grammar_concept_id=grammar.id,
            topic="Travel",
            grammar_focus="past simple",
            level=LevelEnum.b1,
            started_at=datetime(2026, 5, 18, 10, 0, 0),
            duration=1800,
            active_duration_seconds=15,
            active_started_at=datetime(2026, 5, 18, 10, 0, 0),
            active_last_seen_at=datetime(2026, 5, 18, 10, 1, 30),
            status=LessonStatusEnum.in_progress,
        )
        dbsession.add(lesson)
        await dbsession.flush()

        task = LessonTaskModels(
            lesson_id=lesson.id,
            order=0,
            task_type=TaskTypeEnum.speaking_warmup,
            title="Warm up",
            description="Start speaking",
            duration=300,
        )
        dbsession.add(task)
        await dbsession.flush()
        ids = (user.id, profile.id, lesson.id, task.id)
        await dbsession.commit()
        return ids


@pytest.fixture
def make_db_persistence(_engine: AsyncEngine) -> Callable[[int, int], TeacherPersistenceService]:
    from contextlib import asynccontextmanager

    session_maker = async_sessionmaker(_engine, expire_on_commit=False)

    @asynccontextmanager
    async def session_factory():
        async with session_maker() as session:
            yield session

    def _factory(user_id: int, lesson_id: int) -> TeacherPersistenceService:
        return TeacherPersistenceService(
            user_id=user_id,
            lesson_id=lesson_id,
            session_factory=session_factory,
            report_analysis_scheduler=lambda *_args: None,
        )

    return _factory


@pytest.fixture
def fetch_from_db(_engine: AsyncEngine):
    session_maker = async_sessionmaker(_engine, expire_on_commit=False)

    async def _fetch(model, id_value: int):
        async with session_maker() as session:
            return await session.get(model, id_value)

    return _fetch


async def test_correct_grammar_creates_mistake(
    lesson_data: tuple[int, int, int, int],
    make_db_persistence: Callable[[int, int], TeacherPersistenceService],
    _engine: AsyncEngine,
) -> None:
    user_id, _, lesson_id, task_id = lesson_data
    agent = EnglishTeacherAgent(
        lesson_context={"level": "b1"},
        user_id=user_id,
        lesson_id=lesson_id,
        persistence=make_db_persistence(user_id, lesson_id),
    )

    result = await agent.correct_grammar(
        context=None,
        original="I go yesterday",
        corrected="I went yesterday",
        explanation="Use past tense for completed actions",
    )

    session_maker = async_sessionmaker(_engine, expire_on_commit=False)
    async with session_maker() as session:
        mistake = (await session.execute(select(MistakeModel).where(MistakeModel.lesson_id == lesson_id))).scalar_one()
    assert "Noted grammar correction" in result
    assert mistake.task_id == task_id
    assert mistake.original_text == "I go yesterday"
    assert mistake.corrected_text == "I went yesterday"


async def test_note_vocabulary_updates_user_vocab(
    lesson_data: tuple[int, int, int, int],
    make_db_persistence: Callable[[int, int], TeacherPersistenceService],
    _engine: AsyncEngine,
) -> None:
    user_id, _, lesson_id, _ = lesson_data
    agent = EnglishTeacherAgent(
        lesson_context={"level": "b1"},
        user_id=user_id,
        lesson_id=lesson_id,
        persistence=make_db_persistence(user_id, lesson_id),
    )

    await call_tool(agent.note_vocabulary)(
        context=None,
        word="destination",
        translation="напрямок",
        student_sentence="My destination is Paris.",
    )

    session_maker = async_sessionmaker(_engine, expire_on_commit=False)
    async with session_maker() as session:
        vocab = (
            await session.execute(select(VocabularyModel).where(VocabularyModel.word == "destination"))
        ).scalar_one()
        user_vocab = (
            await session.execute(
                select(UserVocabularyModel).where(
                    UserVocabularyModel.user_id == user_id,
                    UserVocabularyModel.vocabulary_id == vocab.id,
                )
            )
        ).scalar_one()
    assert user_vocab.status == UserVocabularyStatusEnum.known


async def test_save_message_persists_ordered_dialog_and_deduplicates_source(
    lesson_data: tuple[int, int, int, int],
    make_db_persistence: Callable[[int, int], TeacherPersistenceService],
    _engine: AsyncEngine,
) -> None:
    user_id, _, lesson_id, _ = lesson_data
    persistence = make_db_persistence(user_id, lesson_id)

    await persistence.save_message(role="assistant", content="How was your trip?", sequence=2, source_message_id="a1")
    await persistence.save_message(role="user", content="It was great.", sequence=1, source_message_id="u1")
    await persistence.save_message(role="user", content="Duplicate ignored.", sequence=3, source_message_id="u1")

    messages = await persistence.get_dialog_messages()
    assert [message.sequence for message in messages] == [1, 2]
    assert [message.content for message in messages] == ["It was great.", "How was your trip?"]

    session_maker = async_sessionmaker(_engine, expire_on_commit=False)
    async with session_maker() as session:
        db_messages = (
            (
                await session.execute(
                    select(LessonMessagesModel)
                    .where(LessonMessagesModel.lesson_id == lesson_id)
                    .order_by(LessonMessagesModel.sequence)
                )
            )
            .scalars()
            .all()
        )
    assert len(db_messages) == 2


async def test_message_persistence_rejects_foreign_lesson(
    lesson_data: tuple[int, int, int, int],
    make_db_persistence: Callable[[int, int], TeacherPersistenceService],
    _engine: AsyncEngine,
) -> None:
    _, _, lesson_id, _ = lesson_data
    session_maker = async_sessionmaker(_engine, expire_on_commit=False)
    async with session_maker() as session:
        other_user = UserModel(
            email=f"other-message-{uuid.uuid4().hex}@example.com",
            first_name="Other",
            last_name="User",
            password="hashed-password",  # noqa: S106
        )
        session.add(other_user)
        await session.flush()
        other_user_id = other_user.id
        await session.commit()

    persistence = make_db_persistence(other_user_id, lesson_id)

    with pytest.raises(ValueError, match="does not belong"):
        await persistence.save_message(role="user", content="Hello", sequence=1, source_message_id="foreign")
    with pytest.raises(ValueError, match="does not belong"):
        await persistence.get_dialog_messages()


async def test_complete_task_commits_completion(
    lesson_data: tuple[int, int, int, int],
    make_db_persistence: Callable[[int, int], TeacherPersistenceService],
    fetch_from_db: Callable[[type[Any], int], Awaitable[Any]],
) -> None:
    user_id, _, lesson_id, task_id = lesson_data
    persistence = make_db_persistence(user_id, lesson_id)

    result = await persistence.complete_task(task_id, lesson_id)

    task = await fetch_from_db(LessonTaskModels, task_id)
    assert result == f"Task {task_id} completed."
    assert task.completed is True


async def test_agent_complete_task_publishes_lesson_progress_event(
    lesson_context,
    fake_persistence: FakeTeacherPersistence,
) -> None:
    agent = EnglishTeacherAgent(
        lesson_context=lesson_context,
        user_id=7,
        lesson_id=42,
        persistence=fake_persistence,
    )
    room = FakeRoom()
    agent._room = room  # noqa: SLF001

    result = await call_tool(agent.complete_task)(context=None, task_id=99)

    assert result == "Task 99 completed."
    assert room.local_participant.published_data == [
        {
            "payload": '{"type": "lesson.task.completed", "lesson_id": 42, "task_id": 99, "completed": true}',
            "reliable": True,
            "topic": LESSON_PROGRESS_TOPIC,
        }
    ]


async def test_finish_lesson_is_idempotent(
    lesson_data: tuple[int, int, int, int],
    make_db_persistence: Callable[[int, int], TeacherPersistenceService],
    fetch_from_db: Callable[[type[Any], int], Awaitable[Any]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _freeze_datetime_now(monkeypatch, "src.lessons.services.completion.datetime", datetime(2026, 5, 18, 10, 2, 0))
    user_id, profile_id, lesson_id, _ = lesson_data
    agent = EnglishTeacherAgent(
        lesson_context={"level": "b1"},
        user_id=user_id,
        lesson_id=lesson_id,
        persistence=make_db_persistence(user_id, lesson_id),
    )

    await call_tool(agent.end_lesson)(context=None, summary="Lesson complete.", errors_count=0)
    await call_tool(agent.end_lesson)(context=None, summary="Lesson complete again.", errors_count=0)

    profile = await fetch_from_db(StudentProfileModel, profile_id)
    lesson = await fetch_from_db(LessonModel, lesson_id)
    assert lesson.status == LessonStatusEnum.finished
    assert lesson.report is None
    assert lesson.active_duration_seconds == 135
    assert lesson.active_started_at is None
    assert profile.lessons_completed == 4


async def test_finish_lesson_does_not_copy_dialog_to_report(
    lesson_data: tuple[int, int, int, int],
    make_db_persistence: Callable[[int, int], TeacherPersistenceService],
    fetch_from_db: Callable[[type[Any], int], Awaitable[Any]],
) -> None:
    user_id, _, lesson_id, _ = lesson_data
    persistence = make_db_persistence(user_id, lesson_id)
    agent = EnglishTeacherAgent(
        lesson_context={"level": "b1"},
        user_id=user_id,
        lesson_id=lesson_id,
        persistence=persistence,
    )

    await persistence.save_message(role="user", content="I went to Paris.", sequence=1, source_message_id="u1")
    await persistence.save_message(
        role="assistant",
        content="What did you see there?",
        sequence=2,
        source_message_id="a1",
    )
    await agent.end_lesson(context=None, summary="Lesson complete.", errors_count=0)

    lesson = await fetch_from_db(LessonModel, lesson_id)
    assert lesson.status == LessonStatusEnum.finished
    assert lesson.report is None


def test_lesson_model_has_no_transcript_field() -> None:
    assert not hasattr(LessonModel, "transcript")


async def test_update_student_level_respects_level_confidence(
    lesson_data: tuple[int, int, int, int],
    make_db_persistence: Callable[[int, int], TeacherPersistenceService],
    fetch_from_db: Callable[[type[Any], int], Awaitable[Any]],
) -> None:
    user_id, profile_id, lesson_id, _ = lesson_data
    agent = EnglishTeacherAgent(
        lesson_context={"level": "b1"},
        user_id=user_id,
        lesson_id=lesson_id,
        persistence=make_db_persistence(user_id, lesson_id),
    )
    agent.exchange_count = 10

    result = await call_tool(agent.update_student_level)(
        context=None,
        detected_level="b2",
        reasoning="Student uses complex sentences accurately.",
    )
    profile = await fetch_from_db(StudentProfileModel, profile_id)

    assert "updated to B2" in result
    assert profile.level == LevelEnum.b2
    assert profile.level_confidence == LevelConfidenceEnum.self_assessed

    result = await call_tool(agent.update_student_level)(context=None, detected_level="c1", reasoning="Test")
    profile = await fetch_from_db(StudentProfileModel, profile_id)
    assert "skipped" in result
    assert profile.level == LevelEnum.b2


async def test_persistence_rejects_foreign_lesson(
    lesson_data: tuple[int, int, int, int],
    make_db_persistence: Callable[[int, int], TeacherPersistenceService],
    _engine: AsyncEngine,
) -> None:
    _, _, lesson_id, task_id = lesson_data
    session_maker = async_sessionmaker(_engine, expire_on_commit=False)
    async with session_maker() as session:
        other_user = UserModel(
            email=f"other-agent-{uuid.uuid4().hex}@example.com",
            first_name="Other",
            last_name="User",
            password="hashed-password",  # noqa: S106
        )
        session.add(other_user)
        await session.flush()
        other_user_id = other_user.id
        await session.commit()

    persistence = make_db_persistence(other_user_id, lesson_id)

    with pytest.raises(ValueError, match="does not belong"):
        await persistence.complete_task(task_id, lesson_id)
