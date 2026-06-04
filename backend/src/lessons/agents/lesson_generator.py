import asyncio
import json
import logging
from collections.abc import Callable
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.runnables import Runnable
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import SecretStr

from config import settings
from config.settings import LessonWorkflowLLMProvider
from src.infrastructure.database.session import get_standalone_db_session
from src.lessons.agents.prompts import CURRICULUM_PROMPT, GAP_PROMPT, LESSON_PROMPT
from src.lessons.agents.schemas import (
    CurriculumPlanDTO,
    GapAnalysisDTO,
    GeneratedLessonDTO,
    LessonPipelineState,
    LessonSummaryDTO,
    StudentProfileDTO,
    UserGrammarSnapshotDTO,
)
from src.lessons.enums import LessonStatusEnum, TaskTypeEnum
from src.lessons.uow import SqlAlchemyLessonUnitOfWork
from src.users.dependencies import get_user_service, get_user_uow
from src.users.models import StudentProfileModel

logger = logging.getLogger(__name__)

LESSON_BATCH_SIZE = 3
LessonGraph = CompiledStateGraph[LessonPipelineState, None, LessonPipelineState, LessonPipelineState]
ChatRunnableFactory = Callable[[], Runnable[Any, Any]]


def _required_secret(value: str | None, *, provider: LessonWorkflowLLMProvider) -> SecretStr:
    """Return a provider API key as SecretStr or raise a clear configuration error."""
    if value is None:
        raise ValueError(f"API key is required for lesson workflow LLM provider: {provider}")
    return SecretStr(value)


def _build_grammar_state(profile: StudentProfileModel) -> list[UserGrammarSnapshotDTO]:
    snapshots: list[UserGrammarSnapshotDTO] = []
    known_grammar = set(profile.known_grammar or [])

    for slug in known_grammar:
        snapshots.append(
            UserGrammarSnapshotDTO(
                slug=slug,
                mastery_score=0.9,
                times_practiced=1,
                times_failed=0,
            ),
        )

    for slug in profile.weak_areas or []:
        if slug in known_grammar:
            continue
        snapshots.append(
            UserGrammarSnapshotDTO(
                slug=slug,
                mastery_score=0.3,
                times_practiced=1,
                times_failed=1,
            ),
        )

    return snapshots


def _deterministic_preanalysis(state: LessonPipelineState) -> dict[str, Any]:
    grammar_state = state.get("grammar_state") or []
    past_mistakes = state.get("past_mistakes") or []
    profile = state["profile"]
    if profile is None:
        raise ValueError("Profile is required for preanalysis")
    weak_by_mastery = [g.slug for g in grammar_state if g.mastery_score < 0.6]
    weak_by_failures = [
        g.slug for g in grammar_state if g.times_practiced > 0 and g.times_failed / g.times_practiced > 0.4
    ]
    mistake_types: dict[str, int] = {}
    for m in past_mistakes:
        mistake_types[m["type"]] = mistake_types.get(m["type"], 0) + 1
    recurring = [t for t, count in mistake_types.items() if count >= 3]

    return {
        "weak_by_mastery_score": list(set(weak_by_mastery)),
        "weak_by_failure_rate": list(set(weak_by_failures)),
        "recurring_mistake_types": recurring,
        "already_known": profile.known_grammar,
    }


def _build_lesson_workflow_llm(
    *,
    provider: LessonWorkflowLLMProvider,
    model: str,
    temperature: float,
) -> BaseChatModel:
    """Create an LLM for background lesson workflows."""
    timeout = settings.lesson_workflow_llm_timeout
    max_retries = settings.lesson_workflow_llm_max_retries
    if provider == LessonWorkflowLLMProvider.ANTHROPIC:
        return ChatAnthropic(
            model_name=model,
            temperature=temperature,
            timeout=timeout,
            max_retries=max_retries,
            stop=None,
            api_key=_required_secret(settings.anthropic_api_key, provider=provider),
        )
    if provider == LessonWorkflowLLMProvider.GOOGLE:
        return ChatGoogleGenerativeAI(
            model=model,
            temperature=temperature,
            api_key=settings.gemini_api_key,
            timeout=timeout,
            max_retries=max_retries,
        )
    if provider == LessonWorkflowLLMProvider.OPENAI:
        api_key = SecretStr(settings.openai_api_key) if settings.openai_api_key is not None else None
        return ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=api_key,
            timeout=timeout,
            max_retries=max_retries,
        )
    raise ValueError(f"Unsupported lesson workflow LLM provider: {provider}")


def _build_lesson_workflow_llm_with_fallback(
    *,
    provider: LessonWorkflowLLMProvider,
    model: str,
    temperature: float,
    fallback_provider: LessonWorkflowLLMProvider | None,
    fallback_model: str | None,
) -> Runnable[Any, Any]:
    """Create a lesson workflow LLM and attach an optional fallback model."""
    if fallback_provider is None and fallback_model is None:
        return _build_lesson_workflow_llm(provider=provider, model=model, temperature=temperature)
    if fallback_provider is None or fallback_model is None:
        raise ValueError("Both fallback provider and fallback model must be configured together")

    primary = _build_lesson_workflow_llm(provider=provider, model=model, temperature=temperature)
    fallback = _build_lesson_workflow_llm(
        provider=fallback_provider,
        model=fallback_model,
        temperature=temperature,
    )
    return primary.with_fallbacks([fallback])


def get_llm_strict() -> Runnable[Any, Any]:
    """Create strict lesson generation LLM client."""
    return _build_lesson_workflow_llm_with_fallback(
        provider=settings.lesson_generation_llm_provider,
        model=settings.lesson_generation_strict_model,
        temperature=settings.lesson_generation_strict_temperature,
        fallback_provider=settings.lesson_generation_strict_fallback_llm_provider,
        fallback_model=settings.lesson_generation_strict_fallback_model,
    )


def get_llm() -> Runnable[Any, Any]:
    """Create default creative lesson generation LLM client."""
    return _build_lesson_workflow_llm_with_fallback(
        provider=settings.lesson_generation_llm_provider,
        model=settings.lesson_generation_creative_model,
        temperature=settings.lesson_generation_creative_temperature,
        fallback_provider=settings.lesson_generation_creative_fallback_llm_provider,
        fallback_model=settings.lesson_generation_creative_fallback_model,
    )


def get_report_llm() -> Runnable[Any, Any]:
    """Create lesson report analysis LLM client."""
    return _build_lesson_workflow_llm_with_fallback(
        provider=settings.lesson_report_llm_provider,
        model=settings.lesson_report_llm_model,
        temperature=settings.lesson_report_llm_temperature,
        fallback_provider=settings.lesson_report_fallback_llm_provider,
        fallback_model=settings.lesson_report_fallback_llm_model,
    )


def _lesson_duration_to_seconds(duration: Any) -> int:
    value = getattr(duration, "value", duration)
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.endswith("min"):
        return int(value.removesuffix("min")) * 60
    raise ValueError(f"Unsupported lesson duration: {duration}")


def _validate_generated_lesson(lesson: GeneratedLessonDTO, index: int) -> list[str]:
    errors: list[str] = []
    total = sum(task.duration for task in lesson.tasks)
    if total != lesson.duration:
        errors.append(f"Lesson {index}: task duration {total} != {lesson.duration}")

    if not lesson.tasks or lesson.tasks[0].task_type != TaskTypeEnum.speaking_warmup:
        errors.append(f"Lesson {index}: first task must be speaking_warmup")

    if not lesson.tasks or lesson.tasks[-1].task_type != TaskTypeEnum.free_talk:
        errors.append(f"Lesson {index}: last task must be free_talk")

    if not 6 <= len(lesson.vocabulary) <= 10:
        errors.append(f"Lesson {index}: vocabulary count must be 6-10 ({len(lesson.vocabulary)})")

    task_orders = [task.order for task in lesson.tasks]
    if task_orders != list(range(len(lesson.tasks))):
        errors.append(f"Lesson {index}: task order must be sequential from 0")

    valid_task_types = set(TaskTypeEnum)
    invalid_task_types = [task.task_type for task in lesson.tasks if task.task_type not in valid_task_types]
    if invalid_task_types:
        errors.append(f"Lesson {index}: invalid task types {invalid_task_types}")

    return errors


class LessonGenerationPipeline:
    """Orchestrates lesson generation from user context to persisted lessons."""

    def __init__(
        self,
        *,
        lesson_batch_size: int = LESSON_BATCH_SIZE,
        strict_llm_factory: ChatRunnableFactory = get_llm_strict,
        creative_llm_factory: ChatRunnableFactory = get_llm,
    ) -> None:
        if lesson_batch_size <= 0:
            raise ValueError("lesson_batch_size must be positive")
        self.lesson_batch_size = lesson_batch_size
        self.strict_llm_factory = strict_llm_factory
        self.creative_llm_factory = creative_llm_factory
        self.graph = self.build_graph()

    async def load_learning_context(self, state: LessonPipelineState) -> LessonPipelineState:
        """Load learning context from database."""
        async with get_standalone_db_session() as db:
            user_service = get_user_service(uow=get_user_uow(session=db))
            lesson_uow = SqlAlchemyLessonUnitOfWork(session=db)
            user = await user_service.get_user_by_id(user_id=state["user_id"])
            if user is None:
                raise ValueError(f"User {state['user_id']} not found")
            profile: StudentProfileModel | None = user.profile
            if profile is None:
                raise ValueError(f"User {state['user_id']} has no profile")
            async with lesson_uow as uow:
                lessons = await uow.lessons.get_recent_by_user_id(
                    user_id=state["user_id"],
                    statuses=[LessonStatusEnum.finished, LessonStatusEnum.analyzed],
                )
                mistakes = await uow.mistakes.get_recent_by_user_id(user_id=state["user_id"], limit=30)

        state["profile"] = StudentProfileDTO(
            level=profile.level,
            goal=profile.goal.value,
            study_frequency=profile.study_frequency.value,
            level_confidence=profile.level_confidence.value,
            weak_areas=profile.weak_areas,
            interests=profile.interests,
            lesson_duration=profile.lesson_duration,
            known_grammar=profile.known_grammar,
            native_language=profile.native_language,
            notes=profile.notes,
            lessons_completed=profile.lessons_completed,
        )
        state["grammar_state"] = _build_grammar_state(profile=profile)
        state["past_lessons"] = [lesson.topic for lesson in lessons]
        state["past_mistakes"] = [
            {
                "type": mistake.mistake_type,
                "original_text": mistake.original_text,
                "corrected_text": mistake.corrected_text,
                "explanation": mistake.explanation,
            }
            for mistake in mistakes
        ]
        return state

    async def analyze_gaps(self, state: LessonPipelineState) -> LessonPipelineState:
        """Analyze learning gaps using LLM."""
        preanalysis = _deterministic_preanalysis(state)
        profile = state["profile"]
        if profile is None:
            raise ValueError("Profile is required for gap analysis")

        chain = GAP_PROMPT | self.strict_llm_factory() | JsonOutputParser()
        result = await chain.ainvoke(
            {
                "profile_json": profile.model_dump_json(),
                "mistakes_json": json.dumps(state.get("past_mistakes") or []),
                "past_topics": json.dumps(state.get("past_lessons") or []),
                "preanalysis_json": json.dumps(preanalysis),
            }
        )
        state["gap_analysis"] = GapAnalysisDTO(**result)
        return state

    async def plan_curriculum(self, state: LessonPipelineState) -> LessonPipelineState:
        """Plan curriculum using LLM based on gap analysis."""
        profile: StudentProfileDTO | None = state["profile"]
        if profile is None:
            raise ValueError("Profile is required for curriculum planning")
        chain = CURRICULUM_PROMPT | self.strict_llm_factory() | JsonOutputParser()
        result = await chain.ainvoke(
            {
                "lesson_batch_size": self.lesson_batch_size,
                "level": profile.level.value,
                "goal": profile.goal,
                "interests": profile.interests,
                "weak_areas": profile.weak_areas,
                "past_topics": json.dumps(state.get("past_lessons", [])),
                "gap_json": state["gap_analysis"].model_dump_json(),
            }
        )
        state["curriculum"] = CurriculumPlanDTO(**result)
        return state

    async def _generate_lesson(
        self,
        state: LessonPipelineState,
        summary: LessonSummaryDTO,
        previous_lessons: list[GeneratedLessonDTO],
    ) -> GeneratedLessonDTO:
        profile = state["profile"]
        gap_analysis = state["gap_analysis"]
        if profile is None:
            raise ValueError("Profile is required for lesson generation")
        prev_context = [
            {
                "topic": lesson.topic,
                "grammar_focus": lesson.grammar_focus,
                "vocabulary": [v.word for v in lesson.vocabulary],
                "task_types": [t.task_type.value for t in lesson.tasks],
            }
            for lesson in previous_lessons
        ]

        chain = LESSON_PROMPT | self.creative_llm_factory() | JsonOutputParser()
        result = await chain.ainvoke(
            {
                "lesson_num": summary.order_index + 1,
                "lesson_batch_size": self.lesson_batch_size,
                "level": profile.level.value,
                "goal": profile.goal,
                "duration": _lesson_duration_to_seconds(profile.lesson_duration),
                "tone": gap_analysis.suggested_tone,
                "native_lang": profile.native_language,
                "lesson_summary": summary.model_dump_json(),
                "prev_context": json.dumps(prev_context),
                "skip_grammar": json.dumps(gap_analysis.known_well),
            }
        )
        return GeneratedLessonDTO(**result)

    async def generate_lessons(self, state: LessonPipelineState) -> LessonPipelineState:
        """Generate detailed lessons from curriculum plan."""
        generated: list[GeneratedLessonDTO] = []
        curriculum = state["curriculum"]
        if curriculum is None:
            raise ValueError("Curriculum is required for lesson generation")

        for summary in curriculum.lessons:
            # Each lesson receives earlier generated lessons to support progression and reinforcement.
            lesson = await self._generate_lesson(
                state=state,
                summary=summary,
                previous_lessons=generated,
            )

            generated.append(lesson)

        state["generated_lessons"] = generated
        return state

    def validate_lessons(self, state: LessonPipelineState) -> LessonPipelineState:
        """Validate generated lessons deterministically."""
        errors: list[str] = []
        state["retry_lesson_index"] = None
        generated_lessons = state.get("generated_lessons") or []

        if not generated_lessons:
            errors.append("No lessons generated")

        for index, lesson in enumerate(generated_lessons, 1):
            lesson_errors = _validate_generated_lesson(lesson=lesson, index=index)
            if lesson_errors:
                state["retry_lesson_index"] = index
                errors.extend(lesson_errors)

        state["validation_errors"] = errors
        if errors:
            state["retry_count"] = state.get("retry_count", 0) + 1
        return state

    async def save_to_db(self, state: LessonPipelineState) -> LessonPipelineState:
        """Save validated generated lessons to database."""
        validation_errors = state.get("validation_errors") or []
        if validation_errors:
            raise ValueError(f"Generated lessons failed validation: {validation_errors}")

        profile = state.get("profile")
        if profile is None:
            raise ValueError("Profile is required for saving lessons")

        from src.lessons.services import LessonService  # noqa: PLC0415

        async with get_standalone_db_session() as db:
            lesson_service = LessonService(uow=SqlAlchemyLessonUnitOfWork(session=db))
            saved_lessons = await lesson_service.save_generated_lessons(
                user_id=state["user_id"],
                profile=profile,
                generated_lessons=state.get("generated_lessons") or [],
            )
        state["saved_lesson_ids"] = [lesson.id for lesson in saved_lessons]
        return state

    def build_graph(self) -> LessonGraph:
        """Build lesson generation LangGraph from this pipeline instance."""
        builder = StateGraph(LessonPipelineState)

        builder.add_node("load_learning_context", self.load_learning_context)
        builder.add_node("analyze_gaps", self.analyze_gaps)
        builder.add_node("plan_curriculum", self.plan_curriculum)
        builder.add_node("generate_lessons", self.generate_lessons)
        builder.add_node("validate_lessons", self.validate_lessons)
        builder.add_node("save_to_db", self.save_to_db)
        builder.add_edge(START, "load_learning_context")
        builder.add_edge("load_learning_context", "analyze_gaps")
        builder.add_edge("analyze_gaps", "plan_curriculum")
        builder.add_edge("plan_curriculum", "generate_lessons")
        builder.add_edge("generate_lessons", "validate_lessons")
        builder.add_edge("validate_lessons", "save_to_db")
        builder.add_edge("save_to_db", END)
        return builder.compile()

    async def generate_lesson(self, user_id: int) -> dict[str, Any]:
        """Generate lessons for a user and return the full pipeline state."""
        result: dict[str, Any] = await self.graph.ainvoke({"user_id": user_id})
        self._log_result(result)
        return result

    async def run(self, user_id: int) -> list[int]:
        """Run the lesson generation graph and return persisted lesson IDs."""
        result = await self.generate_lesson(user_id=user_id)
        saved_lesson_ids = result.get("saved_lesson_ids") or []
        return [int(lesson_id) for lesson_id in saved_lesson_ids]

    def _log_result(self, result: dict[str, Any]) -> None:
        logger.info(result["profile"].model_dump_json(indent=2))
        logger.info(result["gap_analysis"].model_dump_json(indent=2))
        logger.info(result["curriculum"].model_dump_json(indent=2))
        logger.info(
            json.dumps(
                [lesson.model_dump(mode="json") for lesson in result["generated_lessons"]],
                indent=2,
                ensure_ascii=False,
            ),
        )


default_lesson_generation_pipeline = LessonGenerationPipeline()
graph = default_lesson_generation_pipeline.graph


async def load_learning_context(state: LessonPipelineState) -> LessonPipelineState:
    """Load learning context using the default lesson generation pipeline."""
    return await default_lesson_generation_pipeline.load_learning_context(state=state)


async def analyze_gaps(state: LessonPipelineState) -> LessonPipelineState:
    """Analyze learning gaps using the default lesson generation pipeline."""
    return await default_lesson_generation_pipeline.analyze_gaps(state=state)


async def plan_curriculum(state: LessonPipelineState) -> LessonPipelineState:
    """Plan curriculum using the default lesson generation pipeline."""
    return await default_lesson_generation_pipeline.plan_curriculum(state=state)


async def generate_lessons(state: LessonPipelineState) -> LessonPipelineState:
    """Generate detailed lessons using the default lesson generation pipeline."""
    return await default_lesson_generation_pipeline.generate_lessons(state=state)


def validate_lessons(state: LessonPipelineState) -> LessonPipelineState:
    """Validate generated lessons using the default lesson generation pipeline."""
    return default_lesson_generation_pipeline.validate_lessons(state=state)


async def save_to_db(state: LessonPipelineState) -> LessonPipelineState:
    """Save generated lessons using the default lesson generation pipeline."""
    return await default_lesson_generation_pipeline.save_to_db(state=state)


def build_lesson_graph() -> LessonGraph:
    """Build lesson generation LangGraph with production defaults."""
    return LessonGenerationPipeline().graph


async def generate_lesson(user_id: int) -> dict[str, Any]:
    """Generate lesson for user using the default lesson generation pipeline."""
    return await default_lesson_generation_pipeline.generate_lesson(user_id=user_id)


async def run_lesson_generation_pipeline(user_id: int) -> list[int]:
    """Run the default lesson generation pipeline and return persisted lesson IDs."""
    return await default_lesson_generation_pipeline.run(user_id=user_id)


if __name__ == "__main__":
    asyncio.run(generate_lesson(user_id=2))
