from datetime import datetime

from src.common.schemas import ApiSchema
from src.lessons.enums import (
    LessonGenerationJobStatusEnum,
    LessonGenerationJobTriggerEnum,
    LessonStatusEnum,
    TaskTypeEnum,
    UserVocabularyStatusEnum,
)
from src.users.enums import LevelEnum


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


class LessonVoiceSessionDTO(ApiSchema):
    """LiveKit connection details for a lesson voice-agent session."""

    server_url: str
    participant_token: str
    room_name: str
    participant_identity: str
    participant_name: str
    agent_name: str


class LessonActiveTimingDTO(ApiSchema):
    """Server-owned active lesson timing state."""

    active_duration_seconds: int
    active_elapsed_seconds: int
    active_started_at: datetime | None = None
    active_last_seen_at: datetime | None = None


class LessonCompletionDTO(ApiSchema):
    """Current lesson completion and report readiness state."""

    lesson_id: int
    status: LessonStatusEnum
    report: str | None = None
    finished_at: datetime | None = None
    active_duration_seconds: int
    active_elapsed_seconds: int
    active_started_at: datetime | None = None
    active_last_seen_at: datetime | None = None


class LessonTaskDTO(ApiSchema):
    """Generated task details for one lesson."""

    id: int
    order: int
    task_type: TaskTypeEnum
    title: str
    description: str | None = None
    duration: int
    completed: bool


class LessonVocabularyDTO(ApiSchema):
    """Lesson-linked vocabulary with user learning state."""

    id: int
    word: str
    lemma: str | None = None
    translation: str
    cefr_level: LevelEnum | None = None
    topic_tags: list[str] | None = None
    examples: list[str] | None = None
    user_status: UserVocabularyStatusEnum | None = None


class LessonMessageDTO(ApiSchema):
    """Saved lesson dialog message exposed as transcript data."""

    id: int
    role: str
    content: str
    sequence: int
    transcript_confidence: float | None = None
    source_created_at: datetime | None = None


class LessonDetailDTO(ApiSchema):
    """Owned lesson detail response."""

    id: int
    topic: str
    grammar_focus: str
    duration: int
    status: LessonStatusEnum
    started_at: datetime | None = None
    finished_at: datetime | None = None
    active_duration_seconds: int
    active_elapsed_seconds: int
    active_started_at: datetime | None = None
    active_last_seen_at: datetime | None = None
    report: str | None = None
    tasks: list[LessonTaskDTO]
    vocabulary: list[LessonVocabularyDTO]
    messages: list[LessonMessageDTO]


class VocabularyBankItemDTO(ApiSchema):
    """One vocabulary bank entry for the authenticated user."""

    id: int
    vocabulary_id: int
    word: str
    lemma: str | None = None
    translation: str
    status: UserVocabularyStatusEnum
    cefr_level: LevelEnum | None = None
    topic_tags: list[str] | None = None
    examples: list[str] | None = None
    created_at: datetime
    updated_at: datetime


class VocabularyBankListDTO(ApiSchema):
    """Paginated vocabulary bank response."""

    items: list[VocabularyBankItemDTO]
    total: int
    limit: int
    offset: int


class VocabularyBankStatsDTO(ApiSchema):
    """Vocabulary bank status counts."""

    total: int
    by_status: dict[str, int]
