from enum import Enum


class GoalEnum(Enum):
    """Supported learning goals."""

    business = "business"
    travel = "travel"
    exam = "exam"
    conversation = "conversation"
    relocation = "relocation"
    career = "career"


class LevelEnum(Enum):
    """Supported English proficiency levels."""

    a1 = "a1"
    a2 = "a2"
    b1 = "b1"
    b2 = "b2"
    c1 = "c1"


class LevelConfidenceEnum(Enum):
    """User confidence in their selected level."""

    sure = "sure"
    approx = "approx"
    no_idea = "no_idea"
    self_assessed = "self_assessed"


class LessonDurationEnum(Enum):
    """Supported lesson durations."""

    short = "15min"
    standard = "30min"
    long = "45min"


class StudyFrequencyEnum(Enum):
    """Supported study frequency options."""

    daily = "daily"
    thrice = "3x_week"
    once = "1x_week"
    whenever = "whenever"


class AgentToneEnum(Enum):
    """Supported agent tones."""

    encouraging = "encouraging"
    professional = "professional"
    casual = "casual"


class TaskTypeEnum(Enum):
    """Supported lesson task types."""

    speaking_warmup = "speaking_warmup"
    grammar_drill = "grammar_drill"
    vocabulary = "vocabulary"
    free_talk = "free_talk"
    speaking_long = "speaking_long_turn"  # IELTS Part 2
    opinion = "opinion_discussion"
    paraphrasing = "paraphrasing_drill"
