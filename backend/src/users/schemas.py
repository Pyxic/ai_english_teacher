import re
from datetime import datetime
from typing import Literal

from pydantic import ConfigDict, Field, field_validator

from src.auth.password_helper import PASSWORD_VALIDATIONS
from src.common.schemas import ApiSchema, EmailSchema
from src.users.enums import GoalEnum, LessonDurationEnum, LevelConfidenceEnum, LevelEnum, StudyFrequencyEnum


class UserPayload(EmailSchema):
    """User payload schema for JWT tokens.

    Contains user identification data extracted from access/refresh tokens.
    """

    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    id: int


class ProfileDTO(ApiSchema):
    """Profile DTO for API responses."""

    id: int
    onboarding_done: bool


class UserReadDTO(ApiSchema):
    """User read DTO for API responses.

    Contains full user information for read operations.
    """

    id: int
    email: str
    first_name: str
    last_name: str
    created_at: datetime
    profile: ProfileDTO | None = None


class UserCreateDTO(EmailSchema):
    """User creation DTO for API requests.

    Contains user data required for registration.
    """

    first_name: str
    last_name: str
    password: str

    @classmethod
    @field_validator("password", mode="after")
    def validate_password(cls, value: str) -> str:
        """Validate password by regexes."""
        for validation in PASSWORD_VALIDATIONS:
            if not re.match(validation["regex"], value):
                raise ValueError(validation["message"])
        return value


WEAK_AREAS = Literal[
    "grammar_tenses",
    "grammar_articles",
    "grammar_prepositions",
    "grammar_conditionals",
    "vocabulary",
    "pronunciation",
    "fluency",
    "listening",
    "writing",
]

INTERESTS = Literal["tech", "travel", "sport", "film", "music", "business", "science", "food", "art", "news"]

KNOWN_GRAMMAR = Literal[
    "present_simple",
    "present_continuous",
    "past_simple",
    "present_perfect",
    "future",
    "conditionals_1",
    "conditionals_2",
    "passive",
    "reported",
    "modal_verbs",
]


class ProfileCreateDTO(ApiSchema):
    """Profile creation DTO for API requests."""

    goal: GoalEnum
    level: LevelEnum
    level_confidence: LevelConfidenceEnum
    interests: list[INTERESTS] = Field(min_length=1, max_length=5)
    weak_areas: list[WEAK_AREAS] = Field(min_length=1, max_length=4)
    known_grammar: list[KNOWN_GRAMMAR] = Field(default=[])
    lesson_duration: LessonDurationEnum = LessonDurationEnum.standard
    study_frequency: StudyFrequencyEnum = StudyFrequencyEnum.thrice
    native_language: str = "uk"
    notes: str | None = Field(default=None, max_length=300)


class ProfileUpdateDTO(ApiSchema):
    """Profile update DTO for API requests."""

    goal: GoalEnum | None = None
    level: LevelEnum | None = None
    level_confidence: LevelConfidenceEnum | None = None
    interests: list[INTERESTS] | None = Field(default=None, min_length=1, max_length=5)
    weak_areas: list[WEAK_AREAS] | None = Field(default=None, min_length=1, max_length=4)
    known_grammar: list[KNOWN_GRAMMAR] | None = None
    lesson_duration: LessonDurationEnum | None = None
    study_frequency: StudyFrequencyEnum | None = None
    native_language: str | None = Field(default=None, max_length=10)
    notes: str | None = Field(default=None, max_length=300)


class ProfileReadDTO(ProfileCreateDTO):
    """Profile read DTO for API responses."""

    id: int
