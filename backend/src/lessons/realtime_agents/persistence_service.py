"""Persistence service for the English teacher agent.

Encapsulates all database write operations (mistakes, vocabulary, lesson
completion, level updates) behind a single async API so that the agent
class stays focused on conversation logic.
"""

import asyncio
import logging
import sys
from collections.abc import AsyncIterator, Callable, Sequence
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database.session import get_standalone_db_session
from src.lessons.enums import LessonStatusEnum, UserVocabularyStatusEnum
from src.lessons.models import LessonMessagesModel, LessonModel
from src.lessons.services import LessonGenerationService, run_lesson_generation_job
from src.lessons.uow import SqlAlchemyLessonUnitOfWork
from src.users.enums import LevelConfidenceEnum, LevelEnum
from src.users.uow import SqlAlchemyUserUnitOfWork

logger = logging.getLogger("agent.persistence")


class TeacherPersistenceService:
    """Handles DB writes for agent tools via Unit of Work pattern."""

    def __init__(
        self,
        user_id: int,
        lesson_id: int,
        session_factory: Callable[[], AbstractAsyncContextManager[AsyncSession]] | None = None,
    ) -> None:
        self._user_id = user_id
        self._lesson_id = lesson_id
        self._session_factory = session_factory or get_standalone_db_session
        self._auto_generation_tasks: set[asyncio.Task[None]] = set()

    @asynccontextmanager
    async def _uows(self) -> AsyncIterator[tuple[SqlAlchemyUserUnitOfWork, SqlAlchemyLessonUnitOfWork]]:
        async with self._session_factory() as session:
            try:
                yield (
                    SqlAlchemyUserUnitOfWork(session=session),
                    SqlAlchemyLessonUnitOfWork(session=session),
                )
            except Exception:
                await session.rollback()
                raise

    async def _get_owned_lesson(self, lesson_uow: SqlAlchemyLessonUnitOfWork) -> LessonModel:
        lesson = await lesson_uow.lessons.get_by_id(self._lesson_id, filters={"user_id": self._user_id})
        if lesson is None:
            raise ValueError(f"Lesson {self._lesson_id} does not belong to user {self._user_id}")
        return lesson

    async def save_mistake(
        self,
        original: str,
        corrected: str,
        explanation: str,
        mistake_type: str = "grammar",
    ) -> None:
        """Persist a grammar (or other) mistake for the current lesson."""
        async with self._uows() as (_, lesson_uow):
            await self._get_owned_lesson(lesson_uow)
            tasks = await lesson_uow.lesson_tasks.get_by_lesson_id(self._lesson_id)
            if not tasks:
                raise ValueError(f"Lesson {self._lesson_id} has no tasks to attach a mistake to")
            await lesson_uow.mistakes.create(
                lesson_id=self._lesson_id,
                task_id=tasks[0].id,
                original_text=original,
                corrected_text=corrected,
                explanation=explanation,
                mistake_type=mistake_type,
            )
            await lesson_uow.commit()
            logger.info(f"Mistake persisted for lesson {self._lesson_id}")

    async def save_vocabulary(self, word: str, translation: str) -> None:
        """Mark a vocabulary word as known for the current user."""
        async with self._uows() as (_, lesson_uow):
            await self._get_owned_lesson(lesson_uow)
            vocab = await lesson_uow.vocabulary.get_by_word(word)
            if vocab is None:
                vocab = await lesson_uow.vocabulary.create(
                    word=word,
                    lemma=word.lower(),
                    translation=translation,
                )
            user_vocab = await lesson_uow.user_vocabulary.get_by_user_and_vocabulary(self._user_id, vocab.id)
            if user_vocab is None:
                await lesson_uow.user_vocabulary.create(
                    user_id=self._user_id,
                    vocabulary_id=vocab.id,
                    status=UserVocabularyStatusEnum.known,
                )
            else:
                await lesson_uow.user_vocabulary.update(
                    user_vocab.id,
                    status=UserVocabularyStatusEnum.known,
                )
            await lesson_uow.commit()
            logger.info(f"Vocabulary persisted for user {self._user_id}, word '{word}'")

    async def save_message(
        self,
        *,
        role: str,
        content: str,
        sequence: int,
        source_message_id: str | None = None,
        transcript_confidence: float | None = None,
        message_metadata: dict[str, object] | None = None,
        source_created_at: datetime | None = None,
    ) -> None:
        """Persist one ordered dialog message for the current lesson."""
        async with self._uows() as (_, lesson_uow):
            await self._get_owned_lesson(lesson_uow)
            await lesson_uow.lesson_messages.create_or_get_by_source(
                lesson_id=self._lesson_id,
                role=role,
                content=content,
                sequence=sequence,
                source_message_id=source_message_id,
                transcript_confidence=transcript_confidence,
                message_metadata=message_metadata,
                source_created_at=source_created_at,
            )
            await lesson_uow.commit()
            logger.info(f"Dialog message persisted for lesson {self._lesson_id}")

    async def get_dialog_messages(self) -> Sequence[LessonMessagesModel]:
        """Return ordered dialog messages after validating lesson ownership."""
        async with self._uows() as (_, lesson_uow):
            await self._get_owned_lesson(lesson_uow)
            return await lesson_uow.lesson_messages.get_by_lesson_id(self._lesson_id)

    def _build_lesson_report(self, summary: str, messages: Sequence[LessonMessagesModel]) -> str:
        """Build the stored lesson report from the agent summary and saved dialog."""
        if not messages:
            return summary

        dialog_lines = [f"{message.role}: {message.content}" for message in messages]
        return "\n\n".join(
            [
                f"Summary: {summary}",
                "Dialog:",
                "\n".join(dialog_lines),
            ]
        )

    async def finish_lesson(self, summary: str) -> bool:
        """Mark the lesson as finished and increment completed-lesson counter.

        Returns True if the DB transaction succeeded, False otherwise.
        """
        async with self._uows() as (user_uow, lesson_uow):
            lesson = await self._get_owned_lesson(lesson_uow)
            if lesson.status == LessonStatusEnum.finished:
                logger.info(f"Lesson {self._lesson_id} already finished for user {self._user_id}")
                return True

            messages = await lesson_uow.lesson_messages.get_by_lesson_id(self._lesson_id)
            report = self._build_lesson_report(summary, messages)
            await lesson_uow.lessons.update(
                self._lesson_id,
                status=LessonStatusEnum.finished,
                finished_at=datetime.now(),
                report=report,
            )
            profile = await user_uow.profiles.get_by_user_id(self._user_id)
            if profile is not None:
                await user_uow.profiles.update(
                    profile.id,
                    lessons_completed=profile.lessons_completed + 1,
                )
            await lesson_uow.commit()
            logger.info(f"Lesson {self._lesson_id} finished for user {self._user_id}")
            task = asyncio.create_task(self._trigger_auto_buffer_generation())
            self._auto_generation_tasks.add(task)
            task.add_done_callback(self._auto_generation_tasks.discard)
            return True

    async def _trigger_auto_buffer_generation(self) -> None:
        """Schedule auto-refill generation without blocking lesson completion."""
        try:
            async with self._session_factory() as session:
                generation_service = LessonGenerationService(uow=SqlAlchemyLessonUnitOfWork(session=session))
                job = await generation_service.start_auto_buffer_generation_if_needed(user_id=self._user_id)

            if job is not None and job.status.value == "pending":
                await run_lesson_generation_job(job_id=job.id, user_id=self._user_id)
        except Exception:
            logger.exception("Auto lesson generation trigger failed for user %s", self._user_id)

    async def update_level(self, detected_level: str) -> str:
        """Update the student's CEFR level and set confidence to self_assessed.

        Returns a human-readable confirmation or skip message.
        """
        async with self._uows() as (user_uow, lesson_uow):
            await self._get_owned_lesson(lesson_uow)
            profile = await user_uow.profiles.get_by_user_id(self._user_id)
            if profile is None:
                raise ValueError(f"Profile for user {self._user_id} not found")
            if profile.level_confidence != LevelConfidenceEnum.no_idea:
                return "Student level is already self-reported; assessment update skipped."
            new_level = LevelEnum(detected_level.lower())
            if profile.level.value == new_level.value:
                return f"Student level already {detected_level.upper()}."
            await user_uow.profiles.update(
                profile.id,
                level=new_level,
                level_confidence=LevelConfidenceEnum.self_assessed,
            )
            await user_uow.commit()
            logger.info(f"Level updated to {detected_level.upper()} for user {self._user_id}")
            return f"Student level updated to {detected_level.upper()}."

    async def complete_task(self, task_id: int, lesson_id: int) -> str:
        """Mark a lesson task as completed after ownership checks."""
        if lesson_id != self._lesson_id:
            raise ValueError(f"Task completion lesson mismatch: {lesson_id} != {self._lesson_id}")
        async with self._uows() as (_, lesson_uow):
            await self._get_owned_lesson(lesson_uow)
            task = await lesson_uow.lesson_tasks.complete_task(
                task_id,
                lesson_id=lesson_id,
            )
            if task is None:
                raise ValueError(f"Task {task_id} does not belong to lesson {lesson_id}")
            await lesson_uow.commit()
            return f"Task {task_id} completed."
