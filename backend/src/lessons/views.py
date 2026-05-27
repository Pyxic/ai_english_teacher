import json
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, status
from livekit.api import AccessToken, RoomAgentDispatch, RoomConfiguration, VideoGrants
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from src.auth.dependencies import get_current_user
from src.common.errors import NotFoundException
from src.infrastructure.database.session import get_db_session
from src.lessons.completion import LessonCompletionResult, LessonCompletionService
from src.lessons.dependencies import get_lesson_generation_service
from src.lessons.enums import LessonStatusEnum
from src.lessons.schemas import (
    LessonCompletionDTO,
    LessonDetailDTO,
    LessonGenerationJobDTO,
    LessonQueueDTO,
    LessonVoiceSessionDTO,
)
from src.lessons.services import LessonDetailService, LessonGenerationService, run_lesson_generation_job
from src.lessons.uow import SqlAlchemyLessonUnitOfWork
from src.users.models import UserModel

router = APIRouter()
TEACHER_AGENT_NAME = "english-teacher"
MANUAL_COMPLETION_SUMMARY = "The student ended the lesson manually. Generate the report from the saved lesson dialog."


def _completion_to_dto(result: LessonCompletionResult) -> LessonCompletionDTO:
    """Convert internal completion result to API DTO."""
    return LessonCompletionDTO(
        lesson_id=result.lesson_id,
        status=result.status,
        report=result.report,
        finished_at=result.finished_at,
    )


def _request_session_factory(session: AsyncSession) -> Callable[[], AbstractAsyncContextManager[AsyncSession]]:
    """Wrap request-scoped DB session in the factory interface used by completion services."""

    @asynccontextmanager
    async def _factory() -> AsyncIterator[AsyncSession]:
        yield session

    return _factory


def _build_lesson_voice_session_token(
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
                agent_name=TEACHER_AGENT_NAME,
                metadata=dispatch_metadata,
            )
        ]
    )
    return (
        AccessToken(settings.livekit_api_key, settings.livekit_api_secret)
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


@router.get("/queue", response_model=LessonQueueDTO)
async def get_lesson_queue(
    user: UserModel = Depends(get_current_user),
    generation_service: LessonGenerationService = Depends(get_lesson_generation_service),
) -> LessonQueueDTO:
    """Return current user's playable lesson queue and generation state."""
    return await generation_service.get_queue(user_id=user.id)


@router.post("/generation", response_model=LessonGenerationJobDTO)
async def start_lesson_generation(
    background_tasks: BackgroundTasks,
    user: UserModel = Depends(get_current_user),
    generation_service: LessonGenerationService = Depends(get_lesson_generation_service),
) -> LessonGenerationJobDTO:
    """Start or reuse a background lesson generation job."""
    job = await generation_service.start_generation(user=user)
    background_tasks.add_task(run_lesson_generation_job, job.id, user.id)
    return job


@router.get("/generation/{job_id}", response_model=LessonGenerationJobDTO)
async def get_lesson_generation_job(
    job_id: int,
    user: UserModel = Depends(get_current_user),
    generation_service: LessonGenerationService = Depends(get_lesson_generation_service),
) -> LessonGenerationJobDTO:
    """Return current user's generation job status."""
    return await generation_service.get_generation_job(user_id=user.id, job_id=job_id)


@router.get("/{lesson_id}", response_model=LessonDetailDTO)
async def get_lesson_detail(
    lesson_id: int,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> LessonDetailDTO:
    """Return owned lesson detail for active and completed lesson views."""
    detail_service = LessonDetailService(uow=SqlAlchemyLessonUnitOfWork(session=session))
    lesson = await detail_service.get_lesson_detail(user_id=user.id, lesson_id=lesson_id)
    if lesson is None:
        raise NotFoundException(message="Lesson not found.")
    return lesson


@router.post("/{lesson_id}/completion", response_model=LessonCompletionDTO)
async def complete_lesson(
    lesson_id: int,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> LessonCompletionDTO:
    """Finish an owned lesson through the deterministic student-driven path."""
    completion_service = LessonCompletionService(
        user_id=user.id,
        lesson_id=lesson_id,
        session_factory=_request_session_factory(session),
        rollback_on_error=False,
    )
    try:
        result = await completion_service.finish_lesson(MANUAL_COMPLETION_SUMMARY)
    except ValueError as exc:
        raise NotFoundException(message="Lesson not found.") from exc
    return _completion_to_dto(result)


@router.get("/{lesson_id}/report", response_model=LessonCompletionDTO)
async def get_lesson_report(
    lesson_id: int,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> LessonCompletionDTO:
    """Return current report readiness state for an owned lesson."""
    completion_service = LessonCompletionService(
        user_id=user.id,
        lesson_id=lesson_id,
        session_factory=_request_session_factory(session),
        rollback_on_error=False,
    )
    try:
        result = await completion_service.get_report_state()
    except ValueError as exc:
        raise NotFoundException(message="Lesson not found.") from exc
    return _completion_to_dto(result)


@router.post(
    "/{lesson_id}/voice-session",
    response_model=LessonVoiceSessionDTO,
    status_code=status.HTTP_201_CREATED,
)
async def create_lesson_voice_session(
    lesson_id: int,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> LessonVoiceSessionDTO:
    """Create LiveKit credentials for an owned lesson voice session."""
    lesson_uow = SqlAlchemyLessonUnitOfWork(session=session)
    lesson = await lesson_uow.lessons.get_by_id(lesson_id, filters={"user_id": user.id})
    if lesson is None:
        raise NotFoundException(message="Lesson not found.")
    if lesson.status in (LessonStatusEnum.finished, LessonStatusEnum.analyzed, LessonStatusEnum.archived):
        raise NotFoundException(message="Lesson not available for voice session.")

    if lesson.status == LessonStatusEnum.new:
        lesson = await lesson_uow.lessons.update(
            lesson.id,
            filters={"user_id": user.id},
            values={
                "status": LessonStatusEnum.in_progress,
                "started_at": datetime.now(),
            },
        )
        await lesson_uow.commit()
        if lesson is None:
            raise NotFoundException(message="Lesson not found.")

    room_name = f"lesson-{lesson.room_id}"
    participant_identity = f"user-{user.id}"
    participant_name = f"{user.first_name} {user.last_name}".strip() or user.email
    dispatch_metadata = {"user_id": user.id, "lesson_id": lesson.id}

    return LessonVoiceSessionDTO(
        server_url=settings.livekit_url,
        participant_token=_build_lesson_voice_session_token(
            room_name=room_name,
            participant_identity=participant_identity,
            participant_name=participant_name,
            metadata=dispatch_metadata,
        ),
        room_name=room_name,
        participant_identity=participant_identity,
        participant_name=participant_name,
        agent_name=TEACHER_AGENT_NAME,
    )
