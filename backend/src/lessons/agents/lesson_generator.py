import asyncio
import json
import logging
from typing import Any

from langchain_core.output_parsers import JsonOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from config import settings
from src.infrastructure.database.session import get_standalone_db_session
from src.lessons.agents.prompts import CURRICULUM_PROMPT, GAP_PROMPT
from src.lessons.agents.schemas import (
    CurriculumPlanSchema,
    GapAnalysis,
    LessonPipelineState,
    StudentProfileSchema,
    UserGrammarSnapshot,
)
from src.lessons.enums import LessonStatusEnum
from src.lessons.uow import SqlAlchemyLessonUnitOfWork
from src.users.dependencies import get_user_service, get_user_uow
from src.users.models import StudentProfileModel

logger = logging.getLogger(__name__)

LESSON_BATCH_SIZE = 3


def _build_grammar_state(profile: StudentProfileModel) -> list[UserGrammarSnapshot]:
    snapshots: list[UserGrammarSnapshot] = []
    known_grammar = set(profile.known_grammar or [])

    for slug in known_grammar:
        snapshots.append(
            UserGrammarSnapshot(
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
            UserGrammarSnapshot(
                slug=slug,
                mastery_score=0.3,
                times_practiced=1,
                times_failed=1,
            ),
        )

    return snapshots


async def load_learning_context(state: LessonPipelineState) -> LessonPipelineState:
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

    state["profile"] = StudentProfileSchema(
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


def _get_llm_strict() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model="gemini-3.1-flash-lite-preview",
        temperature=0.3,
        api_key=settings.gemini_api_key,
    )


async def analyze_gaps(state: LessonPipelineState) -> LessonPipelineState:
    """Analyze learning gaps using LLM."""
    preanalysis = _deterministic_preanalysis(state)
    profile = state["profile"]
    if profile is None:
        raise ValueError("Profile is required for gap analysis")

    chain = GAP_PROMPT | _get_llm_strict() | JsonOutputParser()
    result = await chain.ainvoke(
        {
            "profile_json": profile.model_dump_json(),
            "mistakes_json": json.dumps(state.get("past_mistakes") or []),
            "past_topics": json.dumps(state.get("past_lessons") or []),
            "preanalysis_json": json.dumps(preanalysis),
        }
    )
    state["gap_analysis"] = GapAnalysis(**result)
    return state


async def plan_curriculum(state: LessonPipelineState) -> LessonPipelineState:
    """Plan curriculum using LLM based on gap analysis."""
    profile: StudentProfileSchema | None = state["profile"]
    if profile is None:
        raise ValueError("Profile is required for curriculum planning")
    chain = CURRICULUM_PROMPT | _get_llm_strict() | JsonOutputParser()
    result = await chain.ainvoke(
        {
            "lesson_batch_size": LESSON_BATCH_SIZE,
            "level": profile.level,
            "goal": profile.goal,
            "interests": profile.interests,
            "weak_areas": profile.weak_areas,
            "past_topics": state.get("past_lessons", []),
            "gap_json": json.dumps(state["gap_analysis"].model_dump_json()),
        }
    )
    state["curriculum"] = CurriculumPlanSchema(**result)
    return state


def build_lesson_graph() -> CompiledStateGraph[LessonPipelineState, None, LessonPipelineState, LessonPipelineState]:
    """Build lesson generation LangGraph."""
    builder = StateGraph(LessonPipelineState)

    builder.add_node("load_learning_context", load_learning_context)
    builder.add_node("analyze_gaps", analyze_gaps)
    builder.add_node("plan_curriculum", plan_curriculum)
    builder.add_edge(START, "load_learning_context")
    builder.add_edge("load_learning_context", "analyze_gaps")
    builder.add_edge("analyze_gaps", "plan_curriculum")
    builder.add_edge("plan_curriculum", END)
    return builder.compile()


graph = build_lesson_graph()


async def generate_lesson(user_id: int) -> dict[str, Any]:
    """Generate lesson for user using the graph."""
    result: dict[str, Any] = await graph.ainvoke(
        {
            "user_id": user_id,
        }
    )
    logger.info(result["profile"].model_dump_json(indent=2))
    logger.info(result["gap_analysis"].model_dump_json(indent=2))
    logger.info(result["curriculum"].model_dump_json(indent=2))
    return result


if __name__ == "__main__":
    asyncio.run(generate_lesson(user_id=1))
