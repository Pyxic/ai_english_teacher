from types import TracebackType
from typing import Protocol, Self

from sqlalchemy.ext.asyncio import AsyncSession

from src.lessons.repository import (
    GrammarConceptRepository,
    LessonRepository,
    LessonTaskRepository,
    MistakeRepository,
    SqlAlchemyGrammarConceptRepository,
    SqlAlchemyLessonRepository,
    SqlAlchemyLessonTaskRepository,
    SqlAlchemyMistakeRepository,
    SqlAlchemyUserVocabularyRepository,
    SqlAlchemyVocabularyRepository,
    UserVocabularyRepository,
    VocabularyRepository,
)


class LessonUnitOfWork(Protocol):
    """Unit of Work protocol for lessons domain.

    Provides transaction management and access to lesson-related repositories.
    """

    @property
    def grammar_concepts(self) -> GrammarConceptRepository:
        """Grammar concept repository."""
        ...

    @property
    def vocabulary(self) -> VocabularyRepository:
        """Vocabulary repository."""
        ...

    @property
    def user_vocabulary(self) -> UserVocabularyRepository:
        """User vocabulary repository."""
        ...

    @property
    def lessons(self) -> LessonRepository:
        """Lesson repository."""
        ...

    @property
    def lesson_tasks(self) -> LessonTaskRepository:
        """Lesson task repository."""
        ...

    @property
    def mistakes(self) -> MistakeRepository:
        """Mistake repository."""
        ...

    async def __aenter__(self) -> Self:
        """Enter the unit of work context."""
        ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Exit the unit of work context, rolling back on exception."""
        ...

    async def commit(self) -> None:
        """Commit the transaction."""
        ...

    async def rollback(self) -> None:
        """Rollback the transaction."""
        ...


class SqlAlchemyLessonUnitOfWork:
    """SQLAlchemy implementation of LessonUnitOfWork.

    Manages an AsyncSession and provides lazy-loaded repository instances.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialize the unit of work with a database session.

        Args:
            session: SQLAlchemy async session.
        """
        self._session = session
        self._grammar_concept_repo: SqlAlchemyGrammarConceptRepository | None = None
        self._vocabulary_repo: SqlAlchemyVocabularyRepository | None = None
        self._user_vocabulary_repo: SqlAlchemyUserVocabularyRepository | None = None
        self._lesson_repo: SqlAlchemyLessonRepository | None = None
        self._lesson_task_repo: SqlAlchemyLessonTaskRepository | None = None
        self._mistake_repo: SqlAlchemyMistakeRepository | None = None

    async def __aenter__(self) -> Self:
        """Enter the unit of work context.

        Returns:
            Self for context manager chaining.
        """
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Exit the unit of work context, rolling back on exception.

        Args:
            exc_type: Exception type if an exception occurred.
            exc: Exception instance if an exception occurred.
            tb: Traceback if an exception occurred.
        """
        if exc_type is not None:
            await self.rollback()

    @property
    def grammar_concepts(self) -> GrammarConceptRepository:
        """Lazy-loaded grammar concept repository.

        Returns:
            Grammar concept repository instance.
        """
        if self._grammar_concept_repo is None:
            self._grammar_concept_repo = SqlAlchemyGrammarConceptRepository(session=self._session)
        return self._grammar_concept_repo

    @property
    def vocabulary(self) -> VocabularyRepository:
        """Lazy-loaded vocabulary repository.

        Returns:
            Vocabulary repository instance.
        """
        if self._vocabulary_repo is None:
            self._vocabulary_repo = SqlAlchemyVocabularyRepository(session=self._session)
        return self._vocabulary_repo

    @property
    def user_vocabulary(self) -> UserVocabularyRepository:
        """Lazy-loaded user vocabulary repository.

        Returns:
            User vocabulary repository instance.
        """
        if self._user_vocabulary_repo is None:
            self._user_vocabulary_repo = SqlAlchemyUserVocabularyRepository(session=self._session)
        return self._user_vocabulary_repo

    @property
    def lessons(self) -> LessonRepository:
        """Lazy-loaded lesson repository.

        Returns:
            Lesson repository instance.
        """
        if self._lesson_repo is None:
            self._lesson_repo = SqlAlchemyLessonRepository(session=self._session)
        return self._lesson_repo

    @property
    def lesson_tasks(self) -> LessonTaskRepository:
        """Lazy-loaded lesson task repository.

        Returns:
            Lesson task repository instance.
        """
        if self._lesson_task_repo is None:
            self._lesson_task_repo = SqlAlchemyLessonTaskRepository(session=self._session)
        return self._lesson_task_repo

    @property
    def mistakes(self) -> MistakeRepository:
        """Lazy-loaded mistake repository.

        Returns:
            Mistake repository instance.
        """
        if self._mistake_repo is None:
            self._mistake_repo = SqlAlchemyMistakeRepository(session=self._session)
        return self._mistake_repo

    async def commit(self) -> None:
        """Commit the current transaction."""
        await self._session.commit()

    async def rollback(self) -> None:
        """Rollback the current transaction."""
        await self._session.rollback()
