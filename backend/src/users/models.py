from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ARRAY, BigInteger, Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.database.base import Base
from src.users.enums import GoalEnum, LessonDurationEnum, LevelConfidenceEnum, LevelEnum, StudyFrequencyEnum

if TYPE_CHECKING:
    from src.lessons.models import LessonModel, UserVocabularyModel


class UserModel(Base):
    """User database model.

    Represents a user in the system with authentication credentials.
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(length=320), unique=True, index=True)
    first_name: Mapped[str] = mapped_column(String(length=100))
    last_name: Mapped[str] = mapped_column(String(length=100))
    password: Mapped[str] = mapped_column(String(length=255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    profile: Mapped[StudentProfileModel | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    lessons: Mapped[list[LessonModel]] = relationship("LessonModel", back_populates="user")
    user_vocabulary: Mapped[list[UserVocabularyModel]] = relationship("UserVocabularyModel", back_populates="user")


class StudentProfileModel(Base):
    """Create a student profile after onboarding.

    It can be updated by agent using tool update_student_level and
    by user in settings.
    """

    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,  # one profile per user
        nullable=False,
    )

    # ── Step 1: goal and frequency ──────────────────────────────────────────────
    goal: Mapped[GoalEnum] = mapped_column(SAEnum(GoalEnum, name="goal_enum"), nullable=False)
    study_frequency: Mapped[StudyFrequencyEnum] = mapped_column(
        SAEnum(StudyFrequencyEnum, name="study_frequency_enum"),
        nullable=False,
        default=StudyFrequencyEnum.thrice,
    )

    # ── Step 2: level ────────────────────────────────────────────────────
    level: Mapped[LevelEnum] = mapped_column(SAEnum(LevelEnum, name="level_enum"), nullable=False)
    level_confidence: Mapped[LevelConfidenceEnum] = mapped_column(
        SAEnum(LevelConfidenceEnum, name="level_confidence_enum"),
        nullable=False,
        default=LevelConfidenceEnum.approx,
    )

    # ── Step 3: attention and interests ───────────────────────────────────────────
    # ARRAY(String) — native type PostgreSQL, store list enum-value strings.
    # Validation — on Pydantic (FastAPI) level, not here.
    weak_areas: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    interests: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    lesson_duration: Mapped[LessonDurationEnum] = mapped_column(
        SAEnum(LessonDurationEnum, name="lesson_duration_enum"),
        nullable=False,
        default=LessonDurationEnum.standard,
    )

    # ── Step 4: grammar and notes ───────────────────────────────────────
    known_grammar: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    native_language: Mapped[str] = mapped_column(String(10), nullable=False, default="uk")
    notes: Mapped[str | None] = mapped_column(
        String(length=300),
    )

    # ── Service fields ────────────────────────────────────────────────────
    onboarding_done: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    lessons_completed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships
    user: Mapped[UserModel] = relationship(back_populates="profile")
