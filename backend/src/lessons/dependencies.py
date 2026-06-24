from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from src.infrastructure.database.session import get_db_session
from src.lessons.services import (
    LessonActiveTimerWorkflow,
    LessonCompletionWorkflow,
    LessonDetailService,
    LessonGenerationService,
    LessonService,
    LessonVoiceSessionService,
    VocabularyBankService,
)
from src.lessons.uow import LessonUnitOfWork, SqlAlchemyLessonUnitOfWork


def get_lesson_uow(
    session: AsyncSession = Depends(get_db_session),
) -> LessonUnitOfWork:
    """FastAPI dependency provider for lesson unit of work."""
    return SqlAlchemyLessonUnitOfWork(session=session)


def get_lesson_service(
    uow: LessonUnitOfWork = Depends(get_lesson_uow),
) -> LessonService:
    """FastAPI dependency provider for lesson service."""
    return LessonService(uow=uow)


def get_lesson_generation_service(
    uow: LessonUnitOfWork = Depends(get_lesson_uow),
) -> LessonGenerationService:
    """FastAPI dependency provider for lesson generation service."""
    return LessonGenerationService(uow=uow)


def get_lesson_detail_service(
    uow: LessonUnitOfWork = Depends(get_lesson_uow),
) -> LessonDetailService:
    """FastAPI dependency provider for lesson detail service."""
    return LessonDetailService(uow=uow)


def get_vocabulary_bank_service(
    uow: LessonUnitOfWork = Depends(get_lesson_uow),
) -> VocabularyBankService:
    """FastAPI dependency provider for vocabulary bank service."""
    return VocabularyBankService(uow=uow)


def get_lesson_completion_workflow(
    session: AsyncSession = Depends(get_db_session),
) -> LessonCompletionWorkflow:
    """FastAPI dependency provider for lesson completion workflow."""
    return LessonCompletionWorkflow(session=session)


def get_lesson_active_timer_workflow(
    uow: LessonUnitOfWork = Depends(get_lesson_uow),
) -> LessonActiveTimerWorkflow:
    """FastAPI dependency provider for active lesson timer workflow."""
    return LessonActiveTimerWorkflow(uow=uow)


def get_lesson_voice_session_service(
    uow: LessonUnitOfWork = Depends(get_lesson_uow),
) -> LessonVoiceSessionService:
    """FastAPI dependency provider for lesson voice-session service."""
    return LessonVoiceSessionService(
        uow=uow,
        livekit_url=settings.livekit_url,
        livekit_api_key=settings.livekit_api_key,
        livekit_api_secret=settings.livekit_api_secret,
    )
