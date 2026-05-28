from datetime import datetime

from slugify import slugify

from src.lessons.agents.schemas import GeneratedLessonSchema, StudentProfileSchema, VocabEntrySchema
from src.lessons.enums import LessonStatusEnum, UserVocabularyStatusEnum
from src.lessons.models import GrammarConceptModel, LessonModel, VocabularyModel
from src.lessons.uow import LessonUnitOfWork
from src.users.enums import LevelEnum


class LessonService:
    """Service for lesson business logic."""

    def __init__(self, uow: LessonUnitOfWork) -> None:
        """Initialize lesson service."""
        self._uow = uow

    async def save_generated_lessons(
        self,
        user_id: int,
        profile: StudentProfileSchema,
        generated_lessons: list[GeneratedLessonSchema],
    ) -> list[LessonModel]:
        """Save generated lessons and related entities."""
        async with self._uow as uow:
            saved_lessons: list[LessonModel] = []
            for generated_lesson in generated_lessons:
                grammar_concept = await self._get_or_create_grammar_concept(
                    lesson=generated_lesson,
                    level=profile.level,
                )
                vocabulary_items = await self._save_vocabulary(
                    user_id=user_id,
                    level=profile.level,
                    lesson=generated_lesson,
                )
                lesson = await uow.lessons.create(
                    user_id=user_id,
                    grammar_concept_id=grammar_concept.id,
                    topic=generated_lesson.topic,
                    grammar_focus=generated_lesson.grammar_focus,
                    level=profile.level,
                    started_at=datetime.now(),
                    duration=generated_lesson.duration,
                    status=LessonStatusEnum.new,
                )
                for task in sorted(generated_lesson.tasks, key=lambda lesson_task: lesson_task.order):
                    await uow.lesson_tasks.create(
                        lesson_id=lesson.id,
                        order=task.order,
                        task_type=task.task_type,
                        title=task.title,
                        description=task.description,
                        duration=task.duration,
                    )
                for vocabulary in vocabulary_items:
                    await uow.lesson_vocabulary.create(
                        lesson_id=lesson.id,
                        vocabulary_id=vocabulary.id,
                    )
                saved_lessons.append(lesson)
            await uow.commit()
        return saved_lessons

    async def _get_or_create_grammar_concept(
        self,
        lesson: GeneratedLessonSchema,
        level: LevelEnum,
    ) -> GrammarConceptModel:
        """Get existing grammar concept or create a fallback one."""
        slug = slugify(lesson.grammar_focus)
        grammar_concept = await self._uow.grammar_concepts.get_by_slug(slug=slug)
        if grammar_concept is not None:
            return grammar_concept
        return await self._uow.grammar_concepts.create(
            name=lesson.grammar_focus,
            cefr_level=level,
            description=f"Generated grammar concept for {lesson.grammar_focus}.",
        )

    async def _save_vocabulary(
        self,
        user_id: int,
        level: LevelEnum,
        lesson: GeneratedLessonSchema,
    ) -> list[VocabularyModel]:
        """Save lesson vocabulary and user associations."""
        vocabulary_items: list[VocabularyModel] = []
        for vocabulary_entry in lesson.vocabulary:
            vocabulary = await self._get_or_create_vocabulary(
                entry=vocabulary_entry,
                level=level,
                topic=lesson.topic,
            )
            user_vocabulary = await self._uow.user_vocabulary.get_by_user_and_vocabulary(
                user_id=user_id,
                vocabulary_id=vocabulary.id,
            )
            if user_vocabulary is None:
                await self._uow.user_vocabulary.create(
                    user_id=user_id,
                    vocabulary_id=vocabulary.id,
                    status=UserVocabularyStatusEnum.new,
                )
            vocabulary_items.append(vocabulary)
        return vocabulary_items

    async def _get_or_create_vocabulary(
        self,
        entry: VocabEntrySchema,
        level: LevelEnum,
        topic: str,
    ) -> VocabularyModel:
        """Get existing vocabulary item or create it."""
        vocabulary = await self._uow.vocabulary.get_by_word(word=entry.word)
        if vocabulary is not None:
            return vocabulary
        return await self._uow.vocabulary.create(
            word=entry.word,
            lemma=entry.word.lower(),
            translation=entry.translation,
            cerf_level=level,
            topic_tags=[topic],
            examples=[entry.example],
        )
