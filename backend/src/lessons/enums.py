from enum import Enum


class UserVocabularyStatusEnum(Enum):
    """User vocabulary learning status."""

    new = "new"
    learning = "learning"
    known = "known"
    forgotten = "forgotten"


class LessonStatusEnum(Enum):
    """Lesson workflow status."""

    new = "new"
    in_progress = "in_progress"
    finished = "finished"
    analyzed = "analyzed"
    archived = "archived"


class TaskTypeEnum(Enum):
    """Lesson task type."""

    speaking_warmup = "speaking_warmup"
    grammar_drill = "grammar_drill"
    vocabulary = "vocabulary"
    free_talk = "free_talk"
