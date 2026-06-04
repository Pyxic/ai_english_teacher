import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from typing import Any

from livekit import agents, rtc
from livekit.agents import (
    Agent,
    AgentSession,
    ConversationItemAddedEvent,
    RoomInputOptions,
    RunContext,
    function_tool,
    llm,
)
from livekit.plugins import silero

from config import settings
from src.infrastructure.database.session import get_standalone_db_session
from src.lessons.realtime_agents.context_service import AgentContextService
from src.lessons.realtime_agents.persistence_service import TeacherPersistenceService
from src.lessons.realtime_agents.prompts import LEVEL_INSTRUCTIONS, system_prompt
from src.lessons.realtime_agents.session_factory import build_agent_session
from src.lessons.uow import SqlAlchemyLessonUnitOfWork
from src.users.uow import SqlAlchemyUserUnitOfWork

logger = logging.getLogger("agent")
LOCAL_USER_ID_ENV = "TEACHER_AGENT_USER_ID"
LOCAL_LESSON_ID_ENV = "TEACHER_AGENT_LESSON_ID"
LESSON_PROGRESS_TOPIC = "lesson-progress"


class EnglishTeacherAgent(Agent):
    """LiveKit voice agent that conducts and persists an English lesson."""

    def __init__(
        self,
        lesson_context: dict[str, Any],
        persistence: TeacherPersistenceService,
        user_id: int = 0,
        lesson_id: int = 0,
    ) -> None:
        """Initialize the English teacher agent with lesson context.

        Args:
            lesson_context: Dictionary containing lesson parameters.
            user_id: Database user ID for persistence.
            lesson_id: Database lesson ID for persistence.
            persistence: Optional persistence service for DB writes.
        """
        level = lesson_context.get("level", "b1")
        level_instructions = LEVEL_INSTRUCTIONS.get(level, LEVEL_INSTRUCTIONS["b1"])

        instructions = system_prompt.format(
            name=lesson_context.get("name", "Student"),
            native_language=lesson_context.get("native_language", "unknown"),
            level=level.upper(),
            goal=lesson_context.get("goal", "improve English"),
            interests=", ".join(lesson_context.get("interests", [])),
            weak_areas=", ".join(lesson_context.get("weak_areas", [])),
            known_grammar=", ".join(lesson_context.get("known_grammar", [])),
            notes=lesson_context.get("notes", ""),
            topic=lesson_context.get("topic", "general conversation"),
            duration_minutes=lesson_context.get("duration_minutes", 30),
            grammar_focus=lesson_context.get("grammar_focus", "general"),
            agent_tone=lesson_context.get("agent_tone", "friendly"),
            objectives="\n".join(f"- {obj}" for obj in lesson_context.get("objectives", [])),
            vocabulary_list="\n".join(f"- {word}" for word in lesson_context.get("vocabulary_list", [])),
            task_sequence="\n".join(
                f"{i + 1}. {task}" for i, task in enumerate(lesson_context.get("task_sequence", []))
            ),
            level_instructions=level_instructions,
            warmup_duration=lesson_context.get("warmup_duration", 5),
        )
        logger.info(
            "Built English teacher prompt",
            extra={
                "lesson_topic": lesson_context.get("topic"),
                "lesson_level": level,
                "lesson_id": lesson_id,
                "user_id": user_id,
            },
        )

        super().__init__(instructions=instructions)
        self.lesson_context = lesson_context
        self.user_id = user_id
        self.lesson_id = lesson_id
        self._persistence = persistence
        self._agent_session: AgentSession[Any] | None = None
        self._room: rtc.Room | None = None
        self._pending_message_saves: set[asyncio.Task[None]] = set()
        self._message_sequence = 0
        self._lesson_end_requested = False
        self.grammar_corrections_count = 0
        self.exchange_count = 0

    @function_tool()
    async def correct_grammar(
        self,
        context: RunContext[Any],
        original: str,
        corrected: str,
        explanation: str,
    ) -> str:
        """Record a grammar correction when the same error appears 2+ times."""
        self.grammar_corrections_count += 1

        if self.grammar_corrections_count > 3:
            logger.warning(f"Grammar correction limit exceeded ({self.grammar_corrections_count}/3)")
            return "Grammar correction limit reached for this lesson."

        logger.info(
            f"Grammar correction #{self.grammar_corrections_count}: '{original}' -> '{corrected}' - {explanation}"
        )

        await self._persistence.save_mistake(original, corrected, explanation)

        return f"Noted grammar correction: '{original}' should be '{corrected}'."

    @function_tool()
    async def note_vocabulary(
        self,
        context: RunContext[Any],
        word: str,
        translation: str,
        student_sentence: str,
    ) -> None:
        """Silently record when student successfully uses a vocabulary word."""
        logger.info(f"Vocabulary noted: '{word}' ({translation}) - Context: '{student_sentence}'")

        await self._persistence.save_vocabulary(word, translation)

    @function_tool()
    async def end_lesson(
        self,
        context: RunContext[Any],
        summary: str,
        errors_count: int,
    ) -> str:
        """End the lesson when all tasks are completed or duration is reached."""
        logger.info(f"Lesson ended. Summary: {summary}. Total errors: {errors_count}")

        await self.drain_message_saves()
        await self._persistence.finish_lesson(summary)
        await self.close_voice_session_after_lesson()

        return "Lesson has been marked finished and the voice session is closing."

    @function_tool()
    async def update_student_level(
        self,
        context: RunContext[Any],
        detected_level: str,
        reasoning: str,
    ) -> str:
        """Update the student's assessed CEFR level."""
        valid_levels = ["a1", "a2", "b1", "b2", "c1"]

        if detected_level.lower() not in valid_levels:
            raise ValueError(f"Invalid level: {detected_level}. Must be one of {valid_levels}")

        if self.exchange_count < 5:
            logger.warning(
                f"update_student_level called with only {self.exchange_count} exchanges (minimum 5 required)"
            )
            return "Need more exchanges to assess level (minimum 5 required)."

        logger.info(f"Student level updated to {detected_level.upper()}. Reasoning: {reasoning}")

        return await self._persistence.update_level(detected_level)

    @function_tool()
    async def complete_task(
        self,
        context: RunContext[Any],
        task_id: int,
    ) -> str:
        """Complete the lesson task."""
        result = await self._persistence.complete_task(task_id, self.lesson_id)
        await self._publish_lesson_progress_event(
            {
                "type": "lesson.task.completed",
                "lesson_id": self.lesson_id,
                "task_id": task_id,
                "completed": True,
            }
        )
        return result

    async def _publish_lesson_progress_event(self, payload: dict[str, object]) -> None:
        """Notify connected clients that durable lesson progress changed."""
        if self._room is None:
            return

        try:
            await self._room.local_participant.publish_data(
                json.dumps(payload),
                reliable=True,
                topic=LESSON_PROGRESS_TOPIC,
            )
        except Exception:
            logger.warning("Failed to publish lesson progress data event", exc_info=True)

    async def on_user_turn_completed(self, turn_ctx: llm.ChatContext, new_message: llm.ChatMessage) -> None:
        """Track exchange count for level assessment."""
        self.exchange_count += 1
        logger.debug(f"Exchange count: {self.exchange_count}")

    def _next_message_sequence(self) -> int:
        """Return the next lesson-local message sequence number."""
        self._message_sequence += 1
        return self._message_sequence

    def track_message_save(self, task: asyncio.Task[None]) -> None:
        """Track an async message-save task scheduled from a sync LiveKit callback."""
        self._pending_message_saves.add(task)

        def _clear_completed_save(completed_task: asyncio.Task[None]) -> None:
            self._pending_message_saves.discard(completed_task)
            try:
                completed_task.result()
            except Exception:
                logger.warning("Dialog message persistence failed", exc_info=True)

        task.add_done_callback(_clear_completed_save)

    async def drain_message_saves(self) -> None:
        """Wait for all scheduled dialog message writes before lesson analysis."""
        if not self._pending_message_saves:
            return

        await asyncio.gather(*list(self._pending_message_saves), return_exceptions=True)

    async def close_voice_session_after_lesson(self) -> None:
        """Say a final message and stop the LiveKit agent session."""
        if self._lesson_end_requested:
            return

        self._lesson_end_requested = True
        if self._agent_session is None:
            return

        try:
            await self._agent_session.say(
                "Great work today. The lesson is complete, and your feedback is being prepared. See you next time.",
                allow_interruptions=False,
            )
        except Exception:
            logger.warning("Failed to say final lesson message before closing session", exc_info=True)
        finally:
            self._agent_session.shutdown()

    def capture_conversation_message(self, event: ConversationItemAddedEvent) -> None:
        """Schedule persistence for one committed text chat-history item."""
        if not isinstance(event.item, llm.ChatMessage):
            return

        message = event.item
        if not message.text_content:
            return

        sequence = self._next_message_sequence()
        source_created_at = datetime.fromtimestamp(message.created_at)
        task = asyncio.create_task(
            self._persistence.save_message(
                role=message.role,
                content=message.text_content,
                sequence=sequence,
                source_message_id=message.id,
                transcript_confidence=message.transcript_confidence,
                message_metadata={
                    "event_created_at": event.created_at,
                    "interrupted": message.interrupted,
                },
                source_created_at=source_created_at,
            )
        )
        self.track_message_save(task)

    async def on_enter(self) -> None:
        """Initialize the agent session."""
        logger.info("Agent entered the room")

    async def on_exit(self) -> None:
        """Called when the task is exited."""
        logger.info("Agent exited the room")


def prewarm(proc: agents.JobProcess) -> None:
    """Prewarm function to load VAD model before job assignment."""
    proc.userdata["vad"] = silero.VAD.load()


async def _start_session(agent: EnglishTeacherAgent, room: rtc.Room, vad: silero.VAD) -> None:
    """Wire the agent to a LiveKit room and generate the opening greeting."""
    agent_session = build_agent_session(vad)
    agent._agent_session = agent_session  # noqa: SLF001
    agent._room = room  # noqa: SLF001

    @agent_session.on("conversation_item_added")
    def _on_conversation_item_added(event: ConversationItemAddedEvent) -> None:
        agent.capture_conversation_message(event)

    logger.info("Starting agent session...")
    await agent_session.start(
        room=room,
        agent=agent,
        room_input_options=RoomInputOptions(),
    )
    logger.info("Agent session started")

    logger.info("Generating initial greeting...")
    await agent_session.generate_reply(
        instructions="Greet the student by name and briefly introduce today's lesson topic."
    )
    logger.info("Initial greeting generated")


def _resolve_job_metadata(metadata: str | None) -> tuple[int, int]:
    """Resolve lesson identifiers from LiveKit dispatch metadata or local env vars."""
    try:
        parsed_metadata = json.loads(metadata or "{}")
    except json.JSONDecodeError as exc:
        raise ValueError("Job metadata must be valid JSON") from exc

    user_id = parsed_metadata.get("user_id") or os.getenv(LOCAL_USER_ID_ENV)
    lesson_id = parsed_metadata.get("lesson_id") or os.getenv(LOCAL_LESSON_ID_ENV)

    if user_id is None:
        raise ValueError("user_id is required in job metadata")
    if lesson_id is None:
        raise ValueError("lesson_id is required in job metadata")

    return int(user_id), int(lesson_id)


async def entrypoint(ctx: agents.JobContext) -> None:
    """Entry point for the English teacher agent session."""
    await ctx.connect()

    user_id, lesson_id = _resolve_job_metadata(ctx.job.metadata)
    ctx.log_context_fields = {
        "room_name": ctx.room.name,
        "user_id": str(user_id),
        "lesson_id": str(lesson_id),
    }

    logger.info("Loading lesson context for dispatched teacher job")
    async with get_standalone_db_session() as session:
        user_uow = SqlAlchemyUserUnitOfWork(session=session)
        lesson_uow = SqlAlchemyLessonUnitOfWork(session=session)
        context_service = AgentContextService(user_uow, lesson_uow)
        lesson_context = await context_service.load_lesson_context(
            user_id=user_id,
            lesson_id=lesson_id,
        )
        if lesson_context.get("lesson_status") is None:
            raise ValueError(f"Lesson {lesson_id} for user {user_id} was not found")

    persistence = TeacherPersistenceService(
        user_id=user_id,
        lesson_id=lesson_id,
    )
    agent = EnglishTeacherAgent(
        lesson_context=lesson_context,
        user_id=user_id,
        lesson_id=lesson_id,
        persistence=persistence,
    )

    logger.info(
        "Starting English teacher session",
        extra={
            "lesson_topic": lesson_context.get("topic"),
            "lesson_status": lesson_context.get("lesson_status"),
        },
    )

    vad: silero.VAD = ctx.proc.userdata["vad"]
    await _start_session(agent, ctx.room, vad)


def _extract_local_lesson_args(argv: list[str]) -> list[str]:
    """Extract local console user/lesson options before LiveKit CLI parses argv."""
    cleaned_argv = [argv[0]]
    index = 1
    while index < len(argv):
        arg = argv[index]
        if arg in {"--user-id", "--lesson-id"}:
            if index + 1 >= len(argv):
                raise ValueError(f"{arg} requires a value")
            env_name = LOCAL_USER_ID_ENV if arg == "--user-id" else LOCAL_LESSON_ID_ENV
            os.environ[env_name] = argv[index + 1]
            index += 2
            continue
        if arg.startswith("--user-id="):
            os.environ[LOCAL_USER_ID_ENV] = arg.split("=", 1)[1]
            index += 1
            continue
        if arg.startswith("--lesson-id="):
            os.environ[LOCAL_LESSON_ID_ENV] = arg.split("=", 1)[1]
            index += 1
            continue
        cleaned_argv.append(arg)
        index += 1
    return cleaned_argv


if __name__ == "__main__":
    sys.argv = _extract_local_lesson_args(sys.argv)
    agents.cli.run_app(
        agents.WorkerOptions(
            entrypoint_fnc=entrypoint,
            prewarm_fnc=prewarm,
            ws_url=settings.livekit_url,
            api_key=settings.livekit_api_key,
            api_secret=settings.livekit_api_secret,
            agent_name="english-teacher",
        )
    )
