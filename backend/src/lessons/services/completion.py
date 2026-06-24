import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database.session import get_standalone_db_session
from src.lessons.enums import LessonStatusEnum
from src.lessons.models import LessonModel
from src.lessons.services.active_timer import LessonActiveTimer
from src.lessons.services.generation import LessonGenerationService, run_lesson_generation_job
from src.lessons.tasks import analyze_lesson_report_task
from src.lessons.uow import SqlAlchemyLessonUnitOfWork
from src.users.uow import SqlAlchemyUserUnitOfWork

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LessonCompletionResult:
    """Current completion/report state for one lesson."""

    lesson_id: int
    status: LessonStatusEnum
    report: str | None
    finished_at: datetime | None
    active_duration_seconds: int
    active_elapsed_seconds: int
    active_started_at: datetime | None
    active_last_seen_at: datetime | None
    newly_finished: bool = False


class LessonCompletionService:
    """Idempotently finish a lesson and expose report readiness state."""

    def __init__(
        self,
        *,
        user_id: int,
        lesson_id: int,
        session_factory: Callable[[], AbstractAsyncContextManager[AsyncSession]] | None = None,
        report_analysis_scheduler: Callable[[int, int, str], None] | None = None,
        rollback_on_error: bool = True,
    ) -> None:
        self._user_id = user_id
        self._lesson_id = lesson_id
        self._session_factory = session_factory or get_standalone_db_session
        self._report_analysis_scheduler = report_analysis_scheduler or self._schedule_report_analysis
        self._rollback_on_error = rollback_on_error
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
                if self._rollback_on_error:
                    await session.rollback()
                raise

    async def _get_owned_lesson(self, lesson_uow: SqlAlchemyLessonUnitOfWork) -> LessonModel:
        lesson = await lesson_uow.lessons.get_by_id(self._lesson_id, filters={"user_id": self._user_id})
        if lesson is None:
            raise ValueError(f"Lesson {self._lesson_id} does not belong to user {self._user_id}")
        return lesson

    async def finish_lesson(self, summary: str) -> LessonCompletionResult:
        """Mark the lesson finished once and schedule completion-side background work."""
        async with self._uows() as (user_uow, lesson_uow):
            lesson = await self._get_owned_lesson(lesson_uow)
            if lesson.status in (LessonStatusEnum.finished, LessonStatusEnum.analyzed):
                logger.info("Lesson %s already completed for user %s", self._lesson_id, self._user_id)
                return self._to_result(lesson)

            now = datetime.now()
            timer = LessonActiveTimer()
            timer.read_state(lesson, now=now)
            timer.close_current_segment(lesson, now=now)
            updated_lesson = await lesson_uow.lessons.update(
                self._lesson_id,
                status=LessonStatusEnum.finished,
                finished_at=now,
                report=None,
            )
            if updated_lesson is None:
                raise ValueError(f"Lesson {self._lesson_id} does not belong to user {self._user_id}")

            profile = await user_uow.profiles.get_by_user_id(self._user_id)
            if profile is not None:
                await user_uow.profiles.update(
                    profile.id,
                    lessons_completed=profile.lessons_completed + 1,
                )
            await lesson_uow.commit()

        logger.info("Lesson %s finished for user %s", self._lesson_id, self._user_id)
        self._enqueue_report_analysis(summary)
        self._schedule_auto_buffer_generation()
        return self._to_result(updated_lesson, newly_finished=True)

    async def get_report_state(self) -> LessonCompletionResult:
        """Return current completion/report state after validating ownership."""
        async with self._uows() as (_, lesson_uow):
            lesson = await self._get_owned_lesson(lesson_uow)
            return self._to_result(lesson)

    def _to_result(self, lesson: LessonModel, *, newly_finished: bool = False) -> LessonCompletionResult:
        active_duration_seconds = int(lesson.active_duration_seconds or 0)
        active_elapsed_seconds = active_duration_seconds
        active_started_at = lesson.active_started_at
        if lesson.status in (LessonStatusEnum.finished, LessonStatusEnum.analyzed):
            active_started_at = None
        else:
            state = LessonActiveTimer().read_state(lesson, now=datetime.now())
            active_duration_seconds = state.active_duration_seconds
            active_elapsed_seconds = state.active_elapsed_seconds
            active_started_at = state.active_started_at
        return LessonCompletionResult(
            lesson_id=lesson.id,
            status=lesson.status,
            report=lesson.report,
            finished_at=lesson.finished_at,
            active_duration_seconds=active_duration_seconds,
            active_elapsed_seconds=active_elapsed_seconds,
            active_started_at=active_started_at,
            active_last_seen_at=lesson.active_last_seen_at,
            newly_finished=newly_finished,
        )

    def _enqueue_report_analysis(self, summary: str) -> None:
        """Send lesson report generation to Celery without blocking lesson completion."""
        try:
            self._report_analysis_scheduler(self._user_id, self._lesson_id, summary)
        except Exception:
            logger.exception("Lesson report analysis scheduling failed for lesson %s", self._lesson_id)

    def _schedule_report_analysis(self, user_id: int, lesson_id: int, summary: str) -> None:
        analyze_lesson_report_task.delay(user_id=user_id, lesson_id=lesson_id, summary=summary)

    def _schedule_auto_buffer_generation(self) -> None:
        task = asyncio.create_task(self._trigger_auto_buffer_generation())
        self._auto_generation_tasks.add(task)
        task.add_done_callback(self._auto_generation_tasks.discard)

    async def _trigger_auto_buffer_generation(self) -> None:
        """Schedule auto-refill generation without blocking lesson completion."""
        try:
            async with get_standalone_db_session() as session:
                generation_service = LessonGenerationService(uow=SqlAlchemyLessonUnitOfWork(session=session))
                job = await generation_service.start_auto_buffer_generation_if_needed(user_id=self._user_id)

            if job is not None and job.status.value == "pending":
                await run_lesson_generation_job(job_id=job.id, user_id=self._user_id)
        except Exception:
            logger.exception("Auto lesson generation trigger failed for user %s", self._user_id)
