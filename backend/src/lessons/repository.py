from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any, Protocol

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.infrastructure.database.repositories import BaseRepository
from src.lessons.enums import LessonGenerationJobStatusEnum, LessonStatusEnum
from src.lessons.models import (
    GrammarConceptModel,
    LessonGenerationJobModel,
    LessonMessagesModel,
    LessonModel,
    LessonTaskModels,
    LessonVocabularyModel,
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

    async def get_by_user_and_vocabulary_ids(
        self,
        user_id: int,
        vocabulary_ids: Sequence[int],
    ) -> Sequence[UserVocabularyModel]:
        """Get vocabulary associations for a user and a bounded set of vocabulary items."""
        ...

    async def list_for_user(
        self,
        *,
        user_id: int,
        status: Any | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[Sequence[UserVocabularyModel], int]:
        """List user vocabulary with joined vocabulary details and total count."""
        ...

    async def count_by_status_for_user(self, user_id: int) -> dict[str, int]:
        """Count user vocabulary entries grouped by status."""
        ...

    async def update(
        self,
        id_value: Any,
        *,
        with_refresh: bool = False,
        filters: dict[str, Any] | None = None,
        values: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> UserVocabularyModel | None:
        """Update user vocabulary by ID."""
        ...


class LessonVocabularyRepository(Protocol):
    """Repository protocol for lesson vocabulary associations."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> LessonVocabularyModel:
        """Create a new lesson vocabulary association."""
        ...

    async def get_by_lesson_id(self, lesson_id: int) -> Sequence[LessonVocabularyModel]:
        """Get all vocabulary associations for a lesson."""
        ...


class LessonRepository(Protocol):
    """Repository protocol for lessons."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> LessonModel:
        """Create a new lesson."""
        ...

    async def get_by_id(
        self,
        id_value: Any,
        joined: Sequence[str] | None = None,
        prefetched: Sequence[str] | None = None,
        filters: Mapping[str, Any] | None = None,
        **filter_kwargs: Any,
    ) -> LessonModel | None:
        """Get lesson by ID."""
        ...

    async def update(
        self,
        id_value: Any,
        *,
        with_refresh: bool = False,
        filters: dict[str, Any] | None = None,
        values: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> LessonModel | None:
        """Update lesson by ID."""
        ...

    async def get_by_id_with_tasks(self, id_value: int, user_id: int | None = None) -> LessonModel | None:
        """Get lesson by ID with tasks eagerly loaded via selectinload."""
        ...

    async def get_recent_by_user_id(
        self,
        user_id: int,
        limit: int = 10,
        statuses: Sequence[LessonStatusEnum] | None = None,
    ) -> Sequence[LessonModel]:
        """Get recent lessons for a user."""
        ...

    async def get_recent_by_user_id_with_tasks(
        self,
        user_id: int,
        limit: int = 10,
        statuses: Sequence[LessonStatusEnum] | None = None,
    ) -> Sequence[LessonModel]:
        """Get recent lessons for a user with tasks eagerly loaded."""
        ...

    async def get_lesson_list_by_user_id(self, user_id: int) -> Sequence[LessonModel]:
        """Get visible lessons for a user in dashboard order."""
        ...

    async def count_uncompleted_by_user_id(self, user_id: int) -> int:
        """Count lessons not completed by the user."""
        ...


class LessonTaskRepository(Protocol):
    """Repository protocol for lesson tasks."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> LessonTaskModels:
        """Create a new lesson task."""
        ...

    async def get_by_lesson_id(self, lesson_id: int) -> Sequence[LessonTaskModels]:
        """Get all tasks for a lesson."""
        ...

    async def complete_task(self, task_id: int, lesson_id: int) -> LessonTaskModels | None:
        """Complete a task."""
        ...


class LessonMessageRepository(Protocol):
    """Repository protocol for lesson dialog messages."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> LessonMessagesModel:
        """Create a new lesson message."""
        ...

    async def create_or_get_by_source(
        self,
        *,
        lesson_id: int,
        role: str,
        content: str,
        sequence: int,
        source_message_id: str | None = None,
        transcript_confidence: float | None = None,
        message_metadata: dict[str, Any] | None = None,
        source_created_at: Any | None = None,
    ) -> LessonMessagesModel:
        """Create a lesson message or return an existing source message."""
        ...

    async def get_by_lesson_id(self, lesson_id: int) -> Sequence[LessonMessagesModel]:
        """Get all dialog messages for a lesson in sequence order."""
        ...


class LessonGenerationJobRepository(Protocol):
    """Repository protocol for lesson generation jobs."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> LessonGenerationJobModel:
        """Create a new generation job."""
        ...

    async def get_by_id_for_user(self, job_id: int, user_id: int) -> LessonGenerationJobModel | None:
        """Get a generation job by ID and owner."""
        ...

    async def get_active_by_user_id(self, user_id: int) -> LessonGenerationJobModel | None:
        """Get the newest pending/running job for a user."""
        ...

    async def get_latest_by_user_id(self, user_id: int) -> LessonGenerationJobModel | None:
        """Get the latest generation job for a user."""
        ...

    async def update(
        self,
        id_value: int,
        *,
        with_refresh: bool = False,
        filters: dict[str, Any] | None = None,
        values: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> LessonGenerationJobModel | None:
        """Update a generation job."""
        ...


class MistakeRepository(Protocol):
    """Repository protocol for mistakes."""

    async def create(self, with_refresh: bool = False, **kwargs: Any) -> MistakeModel:
        """Create a new mistake record."""
        ...

    async def get_by_lesson_id(self, lesson_id: int) -> Sequence[MistakeModel]:
        """Get mistakes for a lesson."""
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

    async def get_by_user_and_vocabulary_ids(
        self,
        user_id: int,
        vocabulary_ids: Sequence[int],
    ) -> Sequence[UserVocabularyModel]:
        """Get vocabulary associations for a user and a bounded set of vocabulary items."""
        if not vocabulary_ids:
            return []
        result = await self.session.execute(
            select(UserVocabularyModel).where(
                UserVocabularyModel.user_id == user_id,
                UserVocabularyModel.vocabulary_id.in_(vocabulary_ids),
            )
        )
        return result.scalars().all()

    def _user_vocabulary_filters(
        self,
        *,
        user_id: int,
        status: Any | None = None,
        search: str | None = None,
    ) -> list[Any]:
        filters: list[Any] = [UserVocabularyModel.user_id == user_id]
        if status is not None:
            filters.append(UserVocabularyModel.status == status)
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    VocabularyModel.word.ilike(pattern),
                    VocabularyModel.lemma.ilike(pattern),
                    VocabularyModel.translation.ilike(pattern),
                )
            )
        return filters

    async def list_for_user(
        self,
        *,
        user_id: int,
        status: Any | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[Sequence[UserVocabularyModel], int]:
        """List user vocabulary with joined vocabulary details and total count."""
        filters = self._user_vocabulary_filters(user_id=user_id, status=status, search=search)
        total_result = await self.session.execute(
            select(func.count(UserVocabularyModel.id))
            .join(VocabularyModel, UserVocabularyModel.vocabulary_id == VocabularyModel.id)
            .where(*filters)
        )
        items_result = await self.session.execute(
            select(UserVocabularyModel)
            .join(VocabularyModel, UserVocabularyModel.vocabulary_id == VocabularyModel.id)
            .where(*filters)
            .options(selectinload(UserVocabularyModel.vocabulary))
            .order_by(UserVocabularyModel.updated_at.desc(), VocabularyModel.word.asc(), UserVocabularyModel.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return items_result.scalars().all(), int(total_result.scalar_one())

    async def count_by_status_for_user(self, user_id: int) -> dict[str, int]:
        """Count user vocabulary entries grouped by status."""
        result = await self.session.execute(
            select(UserVocabularyModel.status, func.count(UserVocabularyModel.id))
            .where(UserVocabularyModel.user_id == user_id)
            .group_by(UserVocabularyModel.status)
        )
        return {status.value: int(count) for status, count in result.all()}


class SqlAlchemyLessonVocabularyRepository(BaseRepository[LessonVocabularyModel]):
    """SQLAlchemy implementation of LessonVocabularyRepository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(model=LessonVocabularyModel, session=session, pk_field="id")

    async def get_by_lesson_id(self, lesson_id: int) -> Sequence[LessonVocabularyModel]:
        """Get all vocabulary associations for a lesson with vocabulary eagerly loaded."""
        result = await self.session.execute(
            select(LessonVocabularyModel)
            .where(LessonVocabularyModel.lesson_id == lesson_id)
            .options(selectinload(LessonVocabularyModel.vocabulary)),
        )
        return result.scalars().all()


class SqlAlchemyLessonRepository(BaseRepository[LessonModel]):
    """SQLAlchemy implementation of LessonRepository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(model=LessonModel, session=session, pk_field="id")

    async def get_by_id_with_tasks(self, id_value: int, user_id: int | None = None) -> LessonModel | None:
        """Get lesson by ID with tasks eagerly loaded via selectinload."""
        query = (
            select(LessonModel)
            .where(LessonModel.id == id_value)
            .options(
                selectinload(LessonModel.lesson_tasks),
            )
        )
        if user_id is not None:
            query = query.where(LessonModel.user_id == user_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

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

    async def get_recent_by_user_id_with_tasks(
        self,
        user_id: int,
        limit: int = 10,
        statuses: Sequence[LessonStatusEnum] | None = None,
    ) -> Sequence[LessonModel]:
        """Get recent lessons for a user with tasks eagerly loaded via selectinload."""
        query = select(LessonModel).where(LessonModel.user_id == user_id)
        if statuses:
            query = query.where(LessonModel.status.in_(statuses))
        query = (
            query.order_by(LessonModel.started_at.desc()).limit(limit).options(selectinload(LessonModel.lesson_tasks))
        )
        result = await self.session.execute(query)
        return result.scalars().all()

    async def get_lesson_list_by_user_id(self, user_id: int) -> Sequence[LessonModel]:
        """Get user lessons that should stay visible in the dashboard."""
        result = await self.session.execute(
            select(LessonModel)
            .where(
                LessonModel.user_id == user_id,
                LessonModel.status != LessonStatusEnum.archived,
            )
            .options(
                selectinload(LessonModel.lesson_tasks),
                selectinload(LessonModel.lesson_vocabulary),
            )
            .order_by(LessonModel.created_at.asc(), LessonModel.id.asc()),
        )
        return result.scalars().all()

    async def count_uncompleted_by_user_id(self, user_id: int) -> int:
        """Count user lessons that are still available to play."""
        completed_statuses = (
            LessonStatusEnum.finished,
            LessonStatusEnum.analyzed,
            LessonStatusEnum.archived,
        )
        result = await self.session.execute(
            select(func.count(LessonModel.id)).where(
                LessonModel.user_id == user_id,
                LessonModel.status.not_in(completed_statuses),
            )
        )
        return int(result.scalar_one())

    async def get_stale_finished_lessons(self, hours: int = 24) -> Sequence[LessonModel]:
        """Get lessons that are finished but not analyzed for more than specified hours."""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        result = await self.session.execute(
            select(LessonModel).where(
                LessonModel.status == LessonStatusEnum.finished,
                LessonModel.finished_at < cutoff_time,
            )
        )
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

    async def complete_task(self, task_id: int, lesson_id: int) -> LessonTaskModels | None:
        """Complete a task."""
        return await self.update(id_value=task_id, filters={"lesson_id": lesson_id}, values={"completed": True})


class SqlAlchemyLessonMessageRepository(BaseRepository[LessonMessagesModel]):
    """SQLAlchemy implementation of LessonMessageRepository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(model=LessonMessagesModel, session=session, pk_field="id")

    async def create_or_get_by_source(
        self,
        *,
        lesson_id: int,
        role: str,
        content: str,
        sequence: int,
        source_message_id: str | None = None,
        transcript_confidence: float | None = None,
        message_metadata: dict[str, Any] | None = None,
        source_created_at: Any | None = None,
    ) -> LessonMessagesModel:
        """Create a message, reusing an existing row when a source ID repeats."""
        if source_message_id is not None:
            existing = await self.get_one(
                filters={
                    "lesson_id": lesson_id,
                    "source_message_id": source_message_id,
                }
            )
            if existing is not None:
                return existing

        return await self.create(
            lesson_id=lesson_id,
            role=role,
            content=content,
            sequence=sequence,
            source_message_id=source_message_id,
            transcript_confidence=transcript_confidence,
            message_metadata=message_metadata,
            source_created_at=source_created_at,
        )

    async def get_by_lesson_id(self, lesson_id: int) -> Sequence[LessonMessagesModel]:
        """Get all dialog messages for a lesson in sequence order."""
        result = await self.session.execute(
            select(LessonMessagesModel)
            .where(LessonMessagesModel.lesson_id == lesson_id)
            .order_by(LessonMessagesModel.sequence),
        )
        return result.scalars().all()


class SqlAlchemyLessonGenerationJobRepository(BaseRepository[LessonGenerationJobModel]):
    """SQLAlchemy implementation of LessonGenerationJobRepository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(model=LessonGenerationJobModel, session=session, pk_field="id")

    async def get_by_id_for_user(self, job_id: int, user_id: int) -> LessonGenerationJobModel | None:
        """Get a generation job by ID and owner."""
        return await self.get_by_id(id_value=job_id, filters={"user_id": user_id})

    async def get_active_by_user_id(self, user_id: int) -> LessonGenerationJobModel | None:
        """Get the latest active generation job for a user."""
        result = await self.session.execute(
            select(LessonGenerationJobModel)
            .where(
                LessonGenerationJobModel.user_id == user_id,
                LessonGenerationJobModel.status.in_(
                    (
                        LessonGenerationJobStatusEnum.pending,
                        LessonGenerationJobStatusEnum.running,
                    )
                ),
            )
            .order_by(LessonGenerationJobModel.created_at.desc(), LessonGenerationJobModel.id.desc())
            .limit(1),
        )
        return result.scalar_one_or_none()

    async def get_latest_by_user_id(self, user_id: int) -> LessonGenerationJobModel | None:
        """Get the latest generation job for a user."""
        result = await self.session.execute(
            select(LessonGenerationJobModel)
            .where(LessonGenerationJobModel.user_id == user_id)
            .order_by(LessonGenerationJobModel.created_at.desc(), LessonGenerationJobModel.id.desc())
            .limit(1),
        )
        return result.scalar_one_or_none()


class SqlAlchemyMistakeRepository(BaseRepository[MistakeModel]):
    """SQLAlchemy implementation of MistakeRepository."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the repository."""
        super().__init__(model=MistakeModel, session=session, pk_field="id")

    async def get_by_lesson_id(self, lesson_id: int) -> Sequence[MistakeModel]:
        """Get all mistakes for a lesson with lesson task eagerly loaded."""
        result = await self.session.execute(
            select(MistakeModel)
            .where(MistakeModel.lesson_id == lesson_id)
            .options(selectinload(MistakeModel.lesson_task))
            .order_by(MistakeModel.created_at.asc(), MistakeModel.id.asc()),
        )
        return result.scalars().all()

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
