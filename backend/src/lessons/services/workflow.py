import json
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from datetime import datetime

from livekit.api import AccessToken, RoomAgentDispatch, RoomConfiguration, VideoGrants
from sqlalchemy.ext.asyncio import AsyncSession

from src.lessons.enums import LessonStatusEnum
from src.lessons.models import LessonModel
from src.lessons.schemas import LessonActiveTimingDTO, LessonCompletionDTO, LessonVoiceSessionDTO
from src.lessons.services.active_timer import ActiveTimerState, LessonActiveTimer
from src.lessons.services.completion import LessonCompletionResult, LessonCompletionService
from src.lessons.uow import LessonUnitOfWork
from src.users.models import UserModel

TEACHER_AGENT_NAME = "english-teacher"
MANUAL_COMPLETION_SUMMARY = "The student ended the lesson manually. Generate the report from the saved lesson dialog."


class LessonVoiceSessionNotFoundError(ValueError):
    """Lesson is missing or does not belong to the user."""


class LessonVoiceSessionUnavailableError(ValueError):
    """Lesson exists but cannot start a voice session."""


def completion_to_dto(result: LessonCompletionResult) -> LessonCompletionDTO:
    """Convert internal completion result to API DTO."""
    return LessonCompletionDTO(
        lesson_id=result.lesson_id,
        status=result.status,
        report=result.report,
        finished_at=result.finished_at,
        active_duration_seconds=result.active_duration_seconds,
        active_elapsed_seconds=result.active_elapsed_seconds,
        active_started_at=result.active_started_at,
        active_last_seen_at=result.active_last_seen_at,
    )


def request_session_factory(session: AsyncSession) -> Callable[[], AbstractAsyncContextManager[AsyncSession]]:
    """Wrap request-scoped DB session in the factory interface used by completion services."""

    @asynccontextmanager
    async def _factory() -> AsyncIterator[AsyncSession]:
        yield session

    return _factory


class LessonCompletionWorkflow:
    """API-facing workflow for lesson completion and report state."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def complete_lesson(self, *, user_id: int, lesson_id: int) -> LessonCompletionDTO:
        """Finish an owned lesson through the deterministic student-driven path."""
        completion_service = self._build_service(user_id=user_id, lesson_id=lesson_id)
        result = await completion_service.finish_lesson(MANUAL_COMPLETION_SUMMARY)
        return completion_to_dto(result)

    async def get_report_state(self, *, user_id: int, lesson_id: int) -> LessonCompletionDTO:
        """Return current report readiness state for an owned lesson."""
        completion_service = self._build_service(user_id=user_id, lesson_id=lesson_id)
        result = await completion_service.get_report_state()
        return completion_to_dto(result)

    def _build_service(self, *, user_id: int, lesson_id: int) -> LessonCompletionService:
        return LessonCompletionService(
            user_id=user_id,
            lesson_id=lesson_id,
            session_factory=request_session_factory(self._session),
            rollback_on_error=False,
        )


class LessonVoiceSessionService:
    """Creates LiveKit credentials for lesson-scoped voice sessions."""

    def __init__(
        self,
        *,
        uow: LessonUnitOfWork,
        livekit_url: str,
        livekit_api_key: str,
        livekit_api_secret: str,
        agent_name: str = TEACHER_AGENT_NAME,
    ) -> None:
        self._uow = uow
        self._livekit_url = livekit_url
        self._livekit_api_key = livekit_api_key
        self._livekit_api_secret = livekit_api_secret
        self._agent_name = agent_name

    async def create_voice_session(self, *, user: UserModel, lesson_id: int) -> LessonVoiceSessionDTO:
        """Create LiveKit connection details for an owned lesson."""
        async with self._uow as uow:
            lesson = await uow.lessons.get_by_id(lesson_id, filters={"user_id": user.id})
            if lesson is None:
                raise LessonVoiceSessionNotFoundError
            if lesson.status in (
                LessonStatusEnum.finished,
                LessonStatusEnum.analyzed,
                LessonStatusEnum.archived,
            ):
                raise LessonVoiceSessionUnavailableError

            now = datetime.now()
            if lesson.status == LessonStatusEnum.new:
                lesson = await uow.lessons.update(
                    lesson.id,
                    filters={"user_id": user.id},
                    values={
                        "status": LessonStatusEnum.in_progress,
                        "started_at": now,
                    },
                )
                if lesson is None:
                    await uow.commit()
                    raise LessonVoiceSessionNotFoundError

            await uow.commit()

        room_name = f"lesson-{lesson.room_id}"
        participant_identity = f"user-{user.id}"
        participant_name = f"{user.first_name} {user.last_name}".strip() or user.email
        dispatch_metadata = {"user_id": user.id, "lesson_id": lesson.id}

        return LessonVoiceSessionDTO(
            server_url=self._livekit_url,
            participant_token=self._build_token(
                room_name=room_name,
                participant_identity=participant_identity,
                participant_name=participant_name,
                metadata=dispatch_metadata,
            ),
            room_name=room_name,
            participant_identity=participant_identity,
            participant_name=participant_name,
            agent_name=self._agent_name,
        )

    def _build_token(
        self,
        *,
        room_name: str,
        participant_identity: str,
        participant_name: str,
        metadata: dict[str, int],
    ) -> str:
        """Build a LiveKit JWT that explicitly dispatches the teacher agent."""
        dispatch_metadata = json.dumps(metadata)
        room_config = RoomConfiguration(
            agents=[
                RoomAgentDispatch(
                    agent_name=self._agent_name,
                    metadata=dispatch_metadata,
                )
            ]
        )
        return (
            AccessToken(self._livekit_api_key, self._livekit_api_secret)
            .with_identity(participant_identity)
            .with_name(participant_name)
            .with_metadata(dispatch_metadata)
            .with_grants(
                VideoGrants(
                    room=room_name,
                    room_join=True,
                    can_publish=True,
                    can_subscribe=True,
                )
            )
            .with_room_config(room_config)
            .to_jwt()
        )


def active_timer_state_to_dto(state: ActiveTimerState) -> LessonActiveTimingDTO:
    """Convert active timer state to API DTO."""
    return LessonActiveTimingDTO(
        active_duration_seconds=state.active_duration_seconds,
        active_elapsed_seconds=state.active_elapsed_seconds,
        active_started_at=state.active_started_at,
        active_last_seen_at=state.active_last_seen_at,
    )


class LessonActiveTimerWorkflow:
    """API-facing workflow for active lesson timer updates."""

    def __init__(self, *, uow: LessonUnitOfWork) -> None:
        self._uow = uow

    async def heartbeat(self, *, user_id: int, lesson_id: int) -> LessonActiveTimingDTO:
        """Refresh active lesson timing for an owned in-progress lesson."""
        async with self._uow as uow:
            lesson = await self._get_active_lesson(uow=uow, user_id=user_id, lesson_id=lesson_id)
            state = LessonActiveTimer().heartbeat(lesson, now=datetime.now())
            await uow.commit()
        return active_timer_state_to_dto(state)

    async def pause(self, *, user_id: int, lesson_id: int) -> LessonActiveTimingDTO:
        """Close active lesson timing for a clean browser disconnect."""
        async with self._uow as uow:
            lesson = await self._get_active_lesson(uow=uow, user_id=user_id, lesson_id=lesson_id)
            state = LessonActiveTimer().close_current_segment(lesson, now=datetime.now())
            await uow.commit()
        return active_timer_state_to_dto(state)

    async def _get_active_lesson(self, *, uow: LessonUnitOfWork, user_id: int, lesson_id: int) -> LessonModel:
        lesson = await uow.lessons.get_by_id(lesson_id, filters={"user_id": user_id})
        if lesson is None:
            raise LessonVoiceSessionNotFoundError
        if lesson.status in (
            LessonStatusEnum.finished,
            LessonStatusEnum.analyzed,
            LessonStatusEnum.archived,
        ):
            raise LessonVoiceSessionUnavailableError
        return lesson
