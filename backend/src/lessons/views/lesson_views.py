from fastapi import APIRouter, BackgroundTasks, Depends, status

from src.auth.dependencies import get_current_user
from src.common.errors import NotFoundException
from src.lessons.dependencies import (
    get_lesson_active_timer_workflow,
    get_lesson_completion_workflow,
    get_lesson_detail_service,
    get_lesson_generation_service,
    get_lesson_voice_session_service,
)
from src.lessons.schemas import (
    LessonActiveTimingDTO,
    LessonCompletionDTO,
    LessonDetailDTO,
    LessonGenerationJobDTO,
    LessonQueueDTO,
    LessonVoiceSessionDTO,
)
from src.lessons.services import (
    LessonActiveTimerWorkflow,
    LessonCompletionWorkflow,
    LessonDetailService,
    LessonGenerationService,
    LessonVoiceSessionNotFoundError,
    LessonVoiceSessionService,
    LessonVoiceSessionUnavailableError,
    run_lesson_generation_job,
)
from src.users.models import UserModel

router = APIRouter()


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
    detail_service: LessonDetailService = Depends(get_lesson_detail_service),
) -> LessonDetailDTO:
    """Return owned lesson detail for active and completed lesson views."""
    lesson = await detail_service.get_lesson_detail(user_id=user.id, lesson_id=lesson_id)
    if lesson is None:
        raise NotFoundException(message="Lesson not found.")
    return lesson


@router.post("/{lesson_id}/completion", response_model=LessonCompletionDTO)
async def complete_lesson(
    lesson_id: int,
    user: UserModel = Depends(get_current_user),
    completion_workflow: LessonCompletionWorkflow = Depends(get_lesson_completion_workflow),
) -> LessonCompletionDTO:
    """Finish an owned lesson through the deterministic student-driven path."""
    try:
        return await completion_workflow.complete_lesson(user_id=user.id, lesson_id=lesson_id)
    except ValueError as exc:
        raise NotFoundException(message="Lesson not found.") from exc


@router.get("/{lesson_id}/report", response_model=LessonCompletionDTO)
async def get_lesson_report(
    lesson_id: int,
    user: UserModel = Depends(get_current_user),
    completion_workflow: LessonCompletionWorkflow = Depends(get_lesson_completion_workflow),
) -> LessonCompletionDTO:
    """Return current report readiness state for an owned lesson."""
    try:
        return await completion_workflow.get_report_state(user_id=user.id, lesson_id=lesson_id)
    except ValueError as exc:
        raise NotFoundException(message="Lesson not found.") from exc


@router.post("/{lesson_id}/active-timer/heartbeat", response_model=LessonActiveTimingDTO)
async def heartbeat_lesson_active_timer(
    lesson_id: int,
    user: UserModel = Depends(get_current_user),
    active_timer_workflow: LessonActiveTimerWorkflow = Depends(get_lesson_active_timer_workflow),
) -> LessonActiveTimingDTO:
    """Refresh active lesson timing for an owned voice lesson."""
    try:
        return await active_timer_workflow.heartbeat(user_id=user.id, lesson_id=lesson_id)
    except (LessonVoiceSessionNotFoundError, LessonVoiceSessionUnavailableError) as exc:
        raise NotFoundException(message="Lesson not found.") from exc


@router.post("/{lesson_id}/active-timer/pause", response_model=LessonActiveTimingDTO)
async def pause_lesson_active_timer(
    lesson_id: int,
    user: UserModel = Depends(get_current_user),
    active_timer_workflow: LessonActiveTimerWorkflow = Depends(get_lesson_active_timer_workflow),
) -> LessonActiveTimingDTO:
    """Close active lesson timing for a clean voice-session disconnect."""
    try:
        return await active_timer_workflow.pause(user_id=user.id, lesson_id=lesson_id)
    except (LessonVoiceSessionNotFoundError, LessonVoiceSessionUnavailableError) as exc:
        raise NotFoundException(message="Lesson not found.") from exc


@router.post(
    "/{lesson_id}/voice-session",
    response_model=LessonVoiceSessionDTO,
    status_code=status.HTTP_201_CREATED,
)
async def create_lesson_voice_session(
    lesson_id: int,
    user: UserModel = Depends(get_current_user),
    voice_session_service: LessonVoiceSessionService = Depends(get_lesson_voice_session_service),
) -> LessonVoiceSessionDTO:
    """Create LiveKit credentials for an owned lesson voice session."""
    try:
        return await voice_session_service.create_voice_session(user=user, lesson_id=lesson_id)
    except LessonVoiceSessionNotFoundError as exc:
        raise NotFoundException(message="Lesson not found.") from exc
    except LessonVoiceSessionUnavailableError as exc:
        raise NotFoundException(message="Lesson not available for voice session.") from exc
