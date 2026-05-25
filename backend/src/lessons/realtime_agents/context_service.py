"""Service for loading real lesson context from database for the voice agent.

Uses Repository pattern and Unit of Work as per project conventions.
"""

import logging
from typing import Any

from src.lessons.models import LessonModel
from src.lessons.uow import SqlAlchemyLessonUnitOfWork
from src.users.enums import LessonDurationEnum
from src.users.models import StudentProfileModel
from src.users.uow import SqlAlchemyUserUnitOfWork

logger = logging.getLogger("agent.context")


class AgentContextService:
    """Service that loads real student and lesson data from database.

    Follows the project's Repository + Unit of Work pattern.
    Usage:
        async with get_standalone_db_session() as session:
            user_uow = SqlAlchemyUserUnitOfWork(session)
            lesson_uow = SqlAlchemyLessonUnitOfWork(session)
            service = AgentContextService(user_uow, lesson_uow)
            context = await service.load_lesson_context(user_id=1, lesson_id=5)
    """

    def __init__(
        self,
        user_uow: SqlAlchemyUserUnitOfWork,
        lesson_uow: SqlAlchemyLessonUnitOfWork,
    ) -> None:
        """Initialize service with Unit of Work instances.

        Args:
            user_uow: User unit of work for user/profile access.
            lesson_uow: Lesson unit of work for lesson/task access.
        """
        self._user_uow = user_uow
        self._lesson_uow = lesson_uow

    async def load_lesson_context(
        self,
        user_id: int,
        lesson_id: int | None = None,
    ) -> dict[str, Any]:
        """Load full lesson context for the voice agent."""
        user = await self._user_uow.users.get_by_id(
            id_value=user_id,
            prefetched=["profile"],
        )
        if user is None:
            logger.warning(f"User {user_id} not found, using defaults")
            return self._default_context()

        profile = user.profile

        # 2. Load current lesson with tasks
        lesson = await self._get_lesson(user_id, lesson_id)

        # 3. Build context dict
        context: dict[str, Any] = {
            "name": user.first_name or "Student",
            "native_language": profile.native_language if profile else "unknown",
            "level": (profile.level.value if profile else "b1"),
            "level_confidence": (profile.level_confidence.value if profile else "approx"),
            "goal": (profile.goal.value if profile else "improve English"),
            "interests": (profile.interests if profile else []),
            "weak_areas": (profile.weak_areas if profile else []),
            "known_grammar": (profile.known_grammar if profile else []),
            "notes": (profile.notes if profile else ""),
            "duration_minutes": self._duration_minutes(profile),
        }

        if lesson is not None:
            lesson_vocabulary = await self._lesson_uow.lesson_vocabulary.get_by_lesson_id(lesson.id)
            context.update(
                {
                    "topic": lesson.topic,
                    "grammar_focus": lesson.grammar_focus,
                    "lesson_status": lesson.status.value,
                    "task_sequence": [
                        (
                            f"id: {task.id}, order: {task.order}, type: {task.task_type.value}, "
                            f"completed: {task.completed}, title: {task.title}, "
                            f"duration_sec: {task.duration}, description: {task.description or ''}"
                        )
                        for task in sorted(lesson.lesson_tasks, key=lambda task: task.order)
                    ],
                    "vocabulary_list": [
                        f"{item.vocabulary.word} - {item.vocabulary.translation}" for item in lesson_vocabulary
                    ],
                }
            )
        else:
            context.update(
                {
                    "topic": "general conversation",
                    "grammar_focus": "general",
                    "task_sequence": [],
                    "vocabulary_list": [],
                }
            )

        return context

    async def _get_lesson(
        self,
        user_id: int,
        lesson_id: int | None,
    ) -> LessonModel | None:
        """Load lesson with tasks eagerly loaded via selectinload."""
        if lesson_id is not None:
            return await self._lesson_uow.lessons.get_by_id_with_tasks(id_value=lesson_id, user_id=user_id)

        # Get most recent lesson for user with tasks eagerly loaded
        lessons = await self._lesson_uow.lessons.get_recent_by_user_id_with_tasks(
            user_id=user_id,
            limit=1,
        )
        return lessons[0] if lessons else None

    def _duration_minutes(self, profile: StudentProfileModel | None) -> int:
        """Convert lesson_duration enum to minutes."""
        if profile is None:
            return 30

        mapping = {
            LessonDurationEnum.short: 15,
            LessonDurationEnum.standard: 30,
            LessonDurationEnum.long: 45,
        }
        return mapping.get(profile.lesson_duration, 30)

    def _default_context(self) -> dict[str, Any]:
        """Return default context when user not found."""
        return {
            "name": "Student",
            "native_language": "unknown",
            "level": "b1",
            "level_confidence": "approx",
            "goal": "improve English",
            "interests": [],
            "weak_areas": [],
            "known_grammar": [],
            "notes": "",
            "topic": "general conversation",
            "grammar_focus": "general",
            "duration_minutes": 30,
            "task_sequence": [],
            "vocabulary_list": [],
        }
