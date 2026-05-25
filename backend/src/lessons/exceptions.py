from starlette import status

from src.common.errors import AppHTTPException, NotFoundException


class LessonGenerationOnboardingRequiredException(AppHTTPException):
    """403 Forbidden - onboarding must be completed before lesson generation."""

    status_code = status.HTTP_403_FORBIDDEN
    code = "lesson_generation_onboarding_required"
    message = "Complete onboarding before generating lessons."


class LessonGenerationBufferLimitException(AppHTTPException):
    """409 Conflict - lesson generation would exceed future lesson buffer."""

    status_code = status.HTTP_409_CONFLICT
    code = "lesson_generation_buffer_limit"
    message = "You already have the maximum number of future lessons."


class LessonGenerationJobNotFoundException(NotFoundException):
    """404 Not Found - generation job is unavailable for current user."""

    code = "lesson_generation_job_not_found"
    message = "Lesson generation job not found."
