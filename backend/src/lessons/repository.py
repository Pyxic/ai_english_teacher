from collections.abc import Sequence
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database.repositories import BaseRepository
from src.lessons.enums import LessonStatusEnum
from src.lessons.models import (
    GrammarConceptModel,
    LessonModel,
    LessonTaskModels,
    MistakeModel,
    UserVocabularyModel,
    VocabularyModel,
)


class GrammarConceptRepository(Protocol):
    """Repository protocol for grammar concepts."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> GrammarConceptModel:
        """Create a new grammar concept."""
        ...

    async def get_by_slug(self, slug: str) -> GrammarConceptModel | None:
        """Get a grammar concept by its slug."""
        ...


class VocabularyRepository(Protocol):
    """Repository protocol for vocabulary items."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> VocabularyModel:
        """Create a new vocabulary item."""
        ...

    async def get_by_word(self, word: str) -> VocabularyModel | None:
        """Get a vocabulary item by its word."""
        ...


class UserVocabularyRepository(Protocol):
    """Repository protocol for user vocabulary associations."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> UserVocabularyModel:
        """Create a new user vocabulary association."""
        ...

    async def get_by_user_id(self, user_id: int) -> Sequence[UserVocabularyModel]:
        """Get all vocabulary associations for a user."""
        ...

    async def get_by_user_and_vocabulary(self, user_id: int, vocabulary_id: int) -> UserVocabularyModel | None:
        """Get vocabulary association for a user and vocabulary item."""
        ...


class LessonRepository(Protocol):
    """Repository protocol for lessons."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> LessonModel:
        """Create a new lesson."""
        ...

    async def get_recent_by_user_id(
        self,
        user_id: int,
        limit: int = 10,
        statuses: Sequence[LessonStatusEnum] | None = None,
    ) -> Sequence[LessonModel]:
        """Get recent lessons for a user."""
        ...


class LessonTaskRepository(Protocol):
    """Repository protocol for lesson tasks."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> LessonTaskModels:
        """Create a new lesson task."""
        ...

    async def get_by_lesson_id(self, lesson_id: int) -> Sequence[LessonTaskModels]:
        """Get all tasks for a lesson."""
        ...


class MistakeRepository(Protocol):
    """Repository protocol for mistakes."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> MistakeModel:
        """Create a new mistake record."""
        ...

    async def get_recent_by_user_id(self, user_id: int, limit: int = 50) -> Sequence[MistakeModel]:
        """Get recent mistakes for a user."""
        ...


class SqlAlchemyGrammarConceptRepository(BaseRepository[GrammarConceptModel]):
    """SQLAlchemy implementation of GrammarConceptRepository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(model=GrammarConceptModel, session=session, pk_field="id")

    async def get_by_slug(self, slug: str) -> GrammarConceptModel | None:
        """Get a grammar concept by its slug."""
        result = await self.session.execute(
            select(GrammarConceptModel).where(GrammarConceptModel.slug == slug),
        )
        return result.scalar_one_or_none()


class SqlAlchemyVocabularyRepository(BaseRepository[VocabularyModel]):
    """SQLAlchemy implementation of VocabularyRepository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(model=VocabularyModel, session=session, pk_field="id")

    async def get_by_word(self, word: str) -> VocabularyModel | None:
        """Get a vocabulary item by its word."""
        result = await self.session.execute(
            select(VocabularyModel).where(VocabularyModel.word == word),
        )
        return result.scalar_one_or_none()


class SqlAlchemyUserVocabularyRepository(BaseRepository[UserVocabularyModel]):
    """SQLAlchemy implementation of UserVocabularyRepository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(model=UserVocabularyModel, session=session, pk_field="id")

    async def get_by_user_id(self, user_id: int) -> Sequence[UserVocabularyModel]:
        """Get all vocabulary associations for a user."""
        result = await self.session.execute(
            select(UserVocabularyModel).where(UserVocabularyModel.user_id == user_id),
        )
        return result.scalars().all()

    async def get_by_user_and_vocabulary(self, user_id: int, vocabulary_id: int) -> UserVocabularyModel | None:
        """Get vocabulary association for a user and vocabulary item."""
        result = await self.session.execute(
            select(UserVocabularyModel).where(
                UserVocabularyModel.user_id == user_id,
                UserVocabularyModel.vocabulary_id == vocabulary_id,
            ),
        )
        return result.scalar_one_or_none()


class SqlAlchemyLessonRepository(BaseRepository[LessonModel]):
    """SQLAlchemy implementation of LessonRepository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(model=LessonModel, session=session, pk_field="id")

    async def get_recent_by_user_id(
        self,
        user_id: int,
        limit: int = 10,
        statuses: Sequence[LessonStatusEnum] | None = None,
    ) -> Sequence[LessonModel]:
        """Get recent lessons for a user."""
        query = select(LessonModel).where(LessonModel.user_id == user_id)
        if statuses:
            query = query.where(LessonModel.status.in_(statuses))
        query = query.order_by(LessonModel.started_at.desc()).limit(limit)
        result = await self.session.execute(query)
        return result.scalars().all()


class SqlAlchemyLessonTaskRepository(BaseRepository[LessonTaskModels]):
    """SQLAlchemy implementation of LessonTaskRepository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(model=LessonTaskModels, session=session, pk_field="id")

    async def get_by_lesson_id(self, lesson_id: int) -> Sequence[LessonTaskModels]:
        """Get all tasks for a lesson."""
        result = await self.session.execute(
            select(LessonTaskModels).where(LessonTaskModels.lesson_id == lesson_id).order_by(LessonTaskModels.order),
        )
        return result.scalars().all()


class SqlAlchemyMistakeRepository(BaseRepository[MistakeModel]):
    """SQLAlchemy implementation of MistakeRepository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(model=MistakeModel, session=session, pk_field="id")

    async def get_recent_by_user_id(self, user_id: int, limit: int = 50) -> Sequence[MistakeModel]:
        """Get recent mistakes for a user."""
        query = (
            select(MistakeModel)
            .join(LessonModel, MistakeModel.lesson_id == LessonModel.id)
            .where(LessonModel.user_id == user_id)
            .order_by(MistakeModel.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(query)
        return result.scalars().all()
