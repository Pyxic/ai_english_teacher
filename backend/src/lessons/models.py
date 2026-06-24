import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from slugify import slugify
from sqlalchemy import (
    ARRAY,
    JSON,
    UUID,
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, object_session, relationship
from sqlalchemy_utils import observes

from src.infrastructure.database.base import Base
from src.lessons.enums import (
    LessonGenerationJobStatusEnum,
    LessonGenerationJobTriggerEnum,
    LessonStatusEnum,
    TaskTypeEnum,
    UserVocabularyStatusEnum,
)
from src.users.enums import LevelEnum

if TYPE_CHECKING:
    from src.users.models import UserModel


class GrammarConceptModel(Base):
    """Grammar concept database model."""

    __tablename__ = "grammar_concepts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(length=255), nullable=False)
    slug: Mapped[str] = mapped_column(String(length=255), unique=True, index=True)
    cefr_level: Mapped[LevelEnum] = mapped_column(SAEnum(LevelEnum, name="level_enum"), nullable=False)
    description: Mapped[str] = mapped_column(Text)

    def __init__(self, **kwargs: Any) -> None:
        """Initialize grammar concept with auto-generated slug."""
        super().__init__(**kwargs)
        if "name" in kwargs:
            self.slug = slugify(kwargs["name"])

    @observes("name")
    def slug_observer(self, name: str) -> None:
        """Generate unique slug."""
        self.slug = self._generate_unique_slug(name)

    def _generate_unique_slug(self, name: str) -> str:
        """Generate a unique slug by appending counter if needed."""
        base_slug = slugify(name)
        new_slug = base_slug
        session = object_session(self)

        if session:
            counter = 1
            while (
                session.query(GrammarConceptModel)
                .filter(GrammarConceptModel.slug == new_slug, GrammarConceptModel.id != self.id)
                .first()
            ):
                new_slug = f"{base_slug}-{counter}"
                counter += 1

        return new_slug

    def __repr__(self) -> str:
        return f"<GrammarConceptModel(id={self.id}, name='{self.name}', slug='{self.slug}')>"

    lessons: Mapped[list["LessonModel"]] = relationship("LessonModel", back_populates="grammar_concept")


class VocabularyModel(Base):
    """Vocabulary item database model."""

    __tablename__ = "vocabulary"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    word: Mapped[str] = mapped_column(String(length=120), nullable=False, index=True)
    lemma: Mapped[str] = mapped_column(String(length=120), nullable=True)
    translation: Mapped[str] = mapped_column(String(length=255), nullable=False)
    cerf_level: Mapped[LevelEnum] = mapped_column(SAEnum(LevelEnum, name="level_enum"), nullable=True)
    topic_tags: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=True)
    examples: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=True)
    user_vocabulary: Mapped[list["UserVocabularyModel"]] = relationship(
        "UserVocabularyModel",
        back_populates="vocabulary",
    )
    lesson_vocabulary: Mapped[list["LessonVocabularyModel"]] = relationship(
        "LessonVocabularyModel",
        back_populates="vocabulary",
    )


class UserVocabularyModel(Base):
    """User vocabulary association database model."""

    __tablename__ = "user_vocabulary"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    vocabulary_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("vocabulary.id"), nullable=False)
    status: Mapped[UserVocabularyStatusEnum] = mapped_column(
        SAEnum(UserVocabularyStatusEnum, name="user_vocabulary_status"),
        nullable=False,
        default=UserVocabularyStatusEnum.new,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)

    user: Mapped["UserModel"] = relationship("UserModel", back_populates="user_vocabulary")
    vocabulary: Mapped[VocabularyModel] = relationship("VocabularyModel", back_populates="user_vocabulary")


class LessonVocabularyModel(Base):
    """Lesson vocabulary association database model."""

    __tablename__ = "lesson_vocabulary"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    lesson_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("lessons.id"), nullable=False)
    vocabulary_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("vocabulary.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    lesson: Mapped["LessonModel"] = relationship("LessonModel", back_populates="lesson_vocabulary")
    vocabulary: Mapped["VocabularyModel"] = relationship("VocabularyModel", back_populates="lesson_vocabulary")


class LessonModel(Base):
    """Lesson database model."""

    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    grammar_concept_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("grammar_concepts.id"), nullable=False)
    room_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), unique=True, nullable=False, default=uuid.uuid4)
    topic: Mapped[str] = mapped_column(String(length=255), nullable=False)
    grammar_focus: Mapped[str] = mapped_column(String(length=255))

    level: Mapped[LevelEnum] = mapped_column(SAEnum(LevelEnum, name="level_enum"), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    finished_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    duration: Mapped[int] = mapped_column(Integer, nullable=False)
    active_duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    active_started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    active_last_seen_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    report: Mapped[str] = mapped_column(Text, nullable=True)
    status: Mapped[LessonStatusEnum] = mapped_column(
        SAEnum(LessonStatusEnum, name="lesson_status_enum"),
        nullable=False,
        default=LessonStatusEnum.in_progress,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    user: Mapped["UserModel"] = relationship("UserModel", back_populates="lessons")
    grammar_concept: Mapped[GrammarConceptModel] = relationship("GrammarConceptModel", back_populates="lessons")
    lesson_tasks: Mapped[list["LessonTaskModels"]] = relationship("LessonTaskModels", back_populates="lesson")
    mistakes: Mapped[list["MistakeModel"]] = relationship("MistakeModel", back_populates="lesson")
    lesson_vocabulary: Mapped[list["LessonVocabularyModel"]] = relationship(
        "LessonVocabularyModel",
        back_populates="lesson",
    )
    lesson_messages: Mapped[list["LessonMessagesModel"]] = relationship(
        "LessonMessagesModel",
        back_populates="lesson",
        order_by="LessonMessagesModel.sequence",
    )


class LessonGenerationJobModel(Base):
    """Durable status record for background lesson generation."""

    __tablename__ = "lesson_generation_jobs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False, index=True)
    status: Mapped[LessonGenerationJobStatusEnum] = mapped_column(
        SAEnum(LessonGenerationJobStatusEnum, name="lesson_generation_job_status_enum"),
        nullable=False,
        default=LessonGenerationJobStatusEnum.pending,
        index=True,
    )
    trigger: Mapped[LessonGenerationJobTriggerEnum] = mapped_column(
        SAEnum(LessonGenerationJobTriggerEnum, name="lesson_generation_job_trigger_enum"),
        nullable=False,
    )
    requested_lessons_count: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    saved_lesson_ids: Mapped[list[int] | None] = mapped_column(JSON, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(length=120), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class LessonMessagesModel(Base):
    """Ordered dialog message captured during a realtime lesson."""

    __tablename__ = "lesson_messages"
    __table_args__ = (
        UniqueConstraint("lesson_id", "sequence", name="uq_lesson_messages_lesson_sequence"),
        UniqueConstraint("lesson_id", "source_message_id", name="uq_lesson_messages_lesson_source_message_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    lesson_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("lessons.id"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(length=32), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    source_message_id: Mapped[str | None] = mapped_column(String(length=120), nullable=True)
    transcript_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    message_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    source_created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    lesson: Mapped[LessonModel] = relationship("LessonModel", back_populates="lesson_messages")


class LessonTaskModels(Base):
    """Lesson task database model."""

    __tablename__ = "lesson_tasks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    lesson_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("lessons.id"), nullable=False)
    order: Mapped[int] = mapped_column(Integer, nullable=False)
    task_type: Mapped[TaskTypeEnum] = mapped_column(SAEnum(TaskTypeEnum, name="task_type_enum"), nullable=False)
    title: Mapped[str] = mapped_column(String(length=200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    duration: Mapped[int] = mapped_column(Integer, nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    lesson: Mapped[LessonModel] = relationship("LessonModel", back_populates="lesson_tasks")
    mistakes: Mapped[list["MistakeModel"]] = relationship("MistakeModel", back_populates="lesson_task")


class MistakeModel(Base):
    """Mistake database model."""

    __tablename__ = "mistakes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    lesson_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("lessons.id"), nullable=False)
    task_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("lesson_tasks.id"), nullable=False)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    corrected_text: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    mistake_type: Mapped[str] = mapped_column(String(length=255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)
    lesson: Mapped[LessonModel] = relationship("LessonModel", back_populates="mistakes")
    lesson_task: Mapped[LessonTaskModels] = relationship("LessonTaskModels", back_populates="mistakes")
