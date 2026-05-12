from typing import Any, NotRequired, TypedDict

from pydantic import BaseModel, Field

from src.lessons.enums import TaskTypeEnum
from src.users.enums import LessonDurationEnum, LevelEnum


class TaskSchema(BaseModel):
    """Lesson task schema."""

    task_type: TaskTypeEnum = Field(description="Type of task.")
    title: str = Field(description="Title of task.")
    description: str = Field(description="Description of task.")
    duration: int = Field(description="Duration of task in seconds.")


class WordSchema(BaseModel):
    """Vocabulary word schema."""

    word: str = Field(description="Word to learn.")
    lemma: str = Field(description="Lemma of word.")
    translation: str = Field(description="Translation of word.")
    cerf_level: LevelEnum = Field(description="CEFR level of word.")
    topic_tags: list[str] = Field(description="Topic tags of word.")
    examples: list[str] = Field(description="Examples of word usage.")


class LessonSchema(BaseModel):
    """Lesson schema."""

    level: LevelEnum = Field(
        description="Level of the lesson.",
    )
    topic: str = Field(description="Topic of lesson.")
    duration: int = Field(
        description="Duration of lesson in seconds.",
    )
    words: list[WordSchema] | None = Field(
        description="List of words to learn in the lesson.",
    )
    tasks: list[TaskSchema] = Field(
        description="List of tasks to be completed in the lesson.",
    )


class GapAnalysis(BaseModel):
    """Learning gap analysis result."""

    priority_grammar: list[str]  # ['present_perfect', 'conditionals_1']
    priority_vocabulary: list[str]  # темы из interests
    fluency_issues: list[str]  # из записей mistakes в БД
    known_well: list[str]  # из known_grammar — пропускаем
    suggested_tone: str


class StudentProfileSchema(BaseModel):
    """Student profile schema."""

    level: LevelEnum = Field(description="Level of the student.")
    goal: str
    study_frequency: str
    level_confidence: str
    weak_areas: list[str]
    interests: list[str]
    lesson_duration: LessonDurationEnum
    known_grammar: list[str]
    native_language: str
    notes: str | None
    lessons_completed: int


class UserGrammarSnapshot(BaseModel):
    """User grammar mastery snapshot."""

    slug: str  # 'present_perfect'
    mastery_score: float
    times_practiced: int
    times_failed: int


class LessonSummarySchema(BaseModel):
    """Lesson summary schema."""

    order_index: int
    topic: str
    grammar_focus: str
    vocabulary_theme: str
    task_types: list[str]
    reinforcement_from: list[int | str] = Field(default_factory=list)
    difficulty_delta: float = 0.0
    builds_on: str | None = None


class CurriculumPlanSchema(BaseModel):
    """
    Transient curriculum artifact.

    Not stored in database.
    Created fresh for each generation batch.

    Curriculum defines progression strategy,
    reinforcement and order of complexity.
    """

    lessons: list[LessonSummarySchema]
    progression_note: str
    reinforcement_strategy: str


class VocabEntrySchema(BaseModel):
    """Generated lesson vocabulary entry."""

    word: str
    translation: str
    example: str


class TaskEntrySchema(TaskSchema):
    """Generated lesson task entry."""

    order: int
    agent_openers: list[str]


class GeneratedLessonSchema(BaseModel):
    """
    Transient DTO produced by generation pipeline.

    before persistence into lesson_plans + lesson_tasks.
    """

    topic: str
    duration: int
    objectives: list[str]  # 2-3 конкретные цели
    grammar_focus: str
    agent_tone: str
    vocabulary: list[VocabEntrySchema]
    tasks: list[TaskEntrySchema]
    skip_grammar: list[str]


class LessonPipelineState(TypedDict):
    """Lesson generation pipeline state."""

    user_id: int
    profile: NotRequired[StudentProfileSchema | None]
    lessons: NotRequired[list[LessonSchema]]
    grammar_state: NotRequired[list[UserGrammarSnapshot] | None]
    past_mistakes: NotRequired[list[dict[str, Any]]]
    past_lessons: NotRequired[list[str]]
    gap_analysis: NotRequired[GapAnalysis]
    curriculum: NotRequired[CurriculumPlanSchema | None]
    generated_lessons: NotRequired[list[GeneratedLessonSchema]]
    validation_errors: NotRequired[list[str]]
    retry_count: NotRequired[int]
    retry_lesson_index: NotRequired[int | None]
    saved_lesson_ids: NotRequired[list[int]]
