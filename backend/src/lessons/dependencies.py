from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database.session import get_db_session
from src.lessons.services import LessonGenerationService, LessonService, VocabularyBankService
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


def get_vocabulary_bank_service(
    uow: LessonUnitOfWork = Depends(get_lesson_uow),
) -> VocabularyBankService:
    """FastAPI dependency provider for vocabulary bank service."""
    return VocabularyBankService(uow=uow)
