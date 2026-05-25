from fastapi import APIRouter, BackgroundTasks, Depends

from src.auth.dependencies import get_current_user
from src.lessons.dependencies import get_lesson_generation_service
from src.lessons.schemas import LessonGenerationJobDTO, LessonQueueDTO
from src.lessons.services import LessonGenerationService, run_lesson_generation_job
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
