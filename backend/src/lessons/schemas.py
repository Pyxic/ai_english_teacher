from datetime import datetime

from src.common.schemas import ApiSchema
from src.lessons.enums import (
    LessonGenerationJobStatusEnum,
    LessonGenerationJobTriggerEnum,
    LessonStatusEnum,
)


class LessonGenerationJobDTO(ApiSchema):
    """Public lesson generation job DTO."""

    id: int
    status: LessonGenerationJobStatusEnum
    trigger: LessonGenerationJobTriggerEnum
    requested_lessons_count: int
    saved_lesson_ids: list[int] | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None


class LessonQueueItemDTO(ApiSchema):
    """Playable lesson queue item."""

    id: int
    topic: str
    grammar_focus: str
    duration: int
    status: LessonStatusEnum
    task_count: int
    vocabulary_count: int
    created_at: datetime


class LessonQueueDTO(ApiSchema):
    """Lesson queue response."""

    lessons: list[LessonQueueItemDTO]
    generation_job: LessonGenerationJobDTO | None = None
