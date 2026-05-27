import asyncio
import logging
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from celery import Task
from langchain_core.messages import HumanMessage, SystemMessage

from config import settings
from config_celery.app import celery_app
from src.infrastructure.database.session import get_standalone_db_session
from src.lessons.agents.lesson_generator import _get_llm_strict
from src.lessons.enums import LessonStatusEnum
from src.lessons.models import LessonMessagesModel
from src.lessons.repository import SqlAlchemyLessonRepository
from src.lessons.uow import SqlAlchemyLessonUnitOfWork

logger = logging.getLogger(__name__)
MAX_TRANSCRIPT_CHARS = 20_000


def _format_transcript(messages: Sequence[LessonMessagesModel]) -> str:
    """Format saved dialog for analysis input only."""
    transcript = "\n".join(f"{message.role}: {message.content}" for message in messages)
    if len(transcript) <= MAX_TRANSCRIPT_CHARS:
        return transcript
    return transcript[-MAX_TRANSCRIPT_CHARS:]


def _fallback_report(summary: str) -> str:
    """Build a minimal report when LLM analysis is unavailable."""
    return "\n".join(
        [
            "Lesson analysis",
            "",
            summary,
            "",
            "Detailed AI analysis is unavailable right now.",
        ]
    )


async def _build_report(summary: str, messages: Sequence[LessonMessagesModel]) -> str:
    """Analyze the lesson dialog and return a compact report without transcript copy."""
    if not settings.gemini_api_key:
        return _fallback_report(summary)

    transcript = _format_transcript(messages)
    prompt = (
        "Create a concise English lesson report for the student. "
        "Do not include or copy the raw transcript. "
        "Use these sections: Summary, Strengths, Mistakes to practice, Recommended next step. "
        "Keep it under 220 words.\n\n"
        f"Agent summary:\n{summary}\n\n"
        f"Transcript for analysis only:\n{transcript}"
    )
    response = await _get_llm_strict().ainvoke(
        [
            SystemMessage(content="You are an English teacher writing concise post-lesson feedback."),
            HumanMessage(content=prompt),
        ]
    )
    content = getattr(response, "content", "")
    if isinstance(content, str) and content.strip():
        return content.strip()
    return _fallback_report(summary)


async def analyze_lesson_report(user_id: int, lesson_id: int, summary: str) -> None:
    """Generate and persist lesson report asynchronously."""
    async with get_standalone_db_session() as session:
        lesson_uow = SqlAlchemyLessonUnitOfWork(session=session)
        async with lesson_uow:
            lesson = await lesson_uow.lessons.get_by_id(lesson_id, filters={"user_id": user_id})
            if lesson is None:
                logger.warning("Lesson %s for user %s not found for report analysis", lesson_id, user_id)
                return
            if lesson.status not in (LessonStatusEnum.finished, LessonStatusEnum.analyzed):
                logger.info("Lesson %s status is %s; report analysis skipped", lesson_id, lesson.status)
                return

            messages = await lesson_uow.lesson_messages.get_by_lesson_id(lesson_id)
            report = await _build_report(summary=summary, messages=messages)
            await lesson_uow.lessons.update(
                lesson_id,
                status=LessonStatusEnum.analyzed,
                report=report,
            )
            await lesson_uow.commit()


@celery_app.task(
    name="src.lessons.analyze_lesson_report",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
)
def analyze_lesson_report_task(self: Task, user_id: int, lesson_id: int, summary: str) -> None:
    """Celery entrypoint for asynchronous lesson report analysis."""
    try:
        asyncio.run(analyze_lesson_report(user_id=user_id, lesson_id=lesson_id, summary=summary))
    except Exception as e:
        logger.exception("Task failed for lesson %s, user %s", lesson_id, user_id)
        raise self.retry(exc=e) from e


async def _analyze_stale_lessons() -> int:
    """Find and queue analysis for stale finished lessons."""
    async with get_standalone_db_session() as session:
        lesson_repo = SqlAlchemyLessonRepository(session)
        stale_lessons = await lesson_repo.get_stale_finished_lessons(hours=24)

        count = 0
        for lesson in stale_lessons:
            summary = f"Lesson finished at {lesson.finished_at.isoformat() if lesson.finished_at else 'unknown'}"
            analyze_lesson_report_task.delay(
                user_id=lesson.user_id,
                lesson_id=lesson.id,
                summary=summary,
            )
            count += 1
            logger.info("Queued analysis for stale lesson %s (user %s)", lesson.id, lesson.user_id)

        return count


@celery_app.task(name="src.lessons.analyze_stale_lessons")
def analyze_stale_lessons_task() -> dict[str, Any]:
    """Periodic task to analyze lessons that haven't been analyzed within 24 hours."""
    logger.info("Starting stale lessons analysis task")
    count = asyncio.run(_analyze_stale_lessons())
    logger.info("Queued %s stale lessons for analysis", count)
    return {"queued": count, "timestamp": datetime.now().isoformat()}
