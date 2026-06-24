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
from src.lessons.agents.lesson_generator import get_report_llm
from src.lessons.enums import LessonStatusEnum
from src.lessons.models import LessonMessagesModel, LessonModel, LessonTaskModels, MistakeModel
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


def _format_tasks(tasks: Sequence[LessonTaskModels]) -> str:
    """Format lesson tasks for report analysis."""
    if not tasks:
        return "No lesson tasks were saved."

    lines: list[str] = []
    for task in sorted(tasks, key=lambda item: item.order):
        completion = "completed" if task.completed else "not completed"
        description = f" - {task.description}" if task.description else ""
        lines.append(
            f"- #{task.order} {task.title} ({task.task_type.value}, {task.duration}s, {completion}){description}",
        )
    return "\n".join(lines)


def _format_mistakes(mistakes: Sequence[MistakeModel]) -> str:
    """Format lesson mistakes for report analysis."""
    if not mistakes:
        return "No explicit mistakes were saved."

    lines: list[str] = []
    for mistake in mistakes:
        task = mistake.lesson_task
        task_label = f"task #{task.order} {task.title}" if task is not None else f"task #{mistake.task_id}"
        lines.append(
            "- "
            f"{task_label}: "
            f"{mistake.original_text} -> {mistake.corrected_text} "
            f"({mistake.mistake_type}) "
            f"{mistake.explanation}",
        )
    return "\n".join(lines)


def _build_analysis_prompt(
    *,
    summary: str,
    lesson: LessonModel,
    messages: Sequence[LessonMessagesModel],
    tasks: Sequence[LessonTaskModels],
    mistakes: Sequence[MistakeModel],
) -> str:
    """Build the report prompt from the lesson context."""
    transcript = _format_transcript(messages)
    tasks_text = _format_tasks(tasks)
    mistakes_text = _format_mistakes(mistakes)
    return (
        "Create a concise English lesson report for the student.\n"
        "Use the provided lesson context to analyze the lesson, not just the summary.\n"
        "Focus on the lesson topic, transcript, mistakes, task completion, "
        "and whether the student finished the planned work.\n"
        "Do not copy the raw transcript verbatim.\n"
        "Use these sections: Summary, Strengths, Mistakes to practice, Task completion, Recommended next step.\n"
        "Keep it under 260 words.\n\n"
        f"Lesson topic: {lesson.topic}\n"
        f"Grammar focus: {lesson.grammar_focus}\n"
        f"Planned duration: {lesson.duration} seconds\n"
        f"Active duration: {lesson.active_duration_seconds} seconds\n"
        f"Started at: {lesson.started_at.isoformat() if lesson.started_at else 'unknown'}\n"
        f"Finished at: {lesson.finished_at.isoformat() if lesson.finished_at else 'unknown'}\n"
        f"Lesson status: {lesson.status.value}\n\n"
        f"Agent summary:\n{summary}\n\n"
        f"Transcript:\n{transcript or 'No transcript was saved.'}\n\n"
        f"Mistakes:\n{mistakes_text}\n\n"
        f"Tasks:\n{tasks_text}\n"
    )


async def _build_report(
    *,
    summary: str,
    lesson: LessonModel,
    messages: Sequence[LessonMessagesModel],
    tasks: Sequence[LessonTaskModels],
    mistakes: Sequence[MistakeModel],
) -> str | None:
    """Analyze the lesson dialog and return a compact report without transcript copy."""
    if not settings.api_key_for_lesson_workflow_llm_provider(settings.lesson_report_llm_provider):
        logger.warning(
            "Lesson report analysis skipped: API key is not configured for %s",
            settings.lesson_report_llm_provider,
        )
        return None

    prompt = _build_analysis_prompt(
        summary=summary,
        lesson=lesson,
        messages=messages,
        tasks=tasks,
        mistakes=mistakes,
    )
    response = await get_report_llm().ainvoke(
        [
            SystemMessage(
                content=(
                    "You are an English teacher writing concise post-lesson feedback. "
                    "Use the structured lesson context to explain what happened in the lesson."
                ),
            ),
            HumanMessage(content=prompt),
        ]
    )
    text = str(getattr(response, "text", "")).strip()
    if text:
        return text

    logger.warning("Lesson report analysis returned empty content")
    return None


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

            tasks = await lesson_uow.lesson_tasks.get_by_lesson_id(lesson_id)
            mistakes = await lesson_uow.mistakes.get_by_lesson_id(lesson_id)
            messages = await lesson_uow.lesson_messages.get_by_lesson_id(lesson_id)
            report = await _build_report(
                summary=summary,
                lesson=lesson,
                messages=messages,
                tasks=tasks,
                mistakes=mistakes,
            )
            if report is None:
                return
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
