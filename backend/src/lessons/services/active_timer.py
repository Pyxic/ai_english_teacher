from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

DEFAULT_ACTIVE_TIMER_STALE_AFTER = timedelta(seconds=30)


class ActiveTimerLesson(Protocol):
    """Minimal lesson attributes required by the active timer."""

    active_duration_seconds: int
    active_started_at: datetime | None
    active_last_seen_at: datetime | None


@dataclass(frozen=True)
class ActiveTimerState:
    """Server-computed active timing snapshot."""

    active_duration_seconds: int
    active_elapsed_seconds: int
    active_started_at: datetime | None
    active_last_seen_at: datetime | None


class LessonActiveTimer:
    """Aggregate active lesson timer math."""

    def __init__(self, *, stale_after: timedelta = DEFAULT_ACTIVE_TIMER_STALE_AFTER) -> None:
        self._stale_after = stale_after

    def start_or_resume(self, lesson: ActiveTimerLesson, *, now: datetime) -> ActiveTimerState:
        """Open the current active timing segment without resetting accumulated time."""
        self._ensure_duration(lesson)
        self._close_stale_segment_if_needed(lesson, now=now)
        if lesson.active_started_at is None:
            lesson.active_started_at = now
        lesson.active_last_seen_at = now
        return self.read_state(lesson, now=now)

    def heartbeat(self, lesson: ActiveTimerLesson, *, now: datetime) -> ActiveTimerState:
        """Refresh the current active segment and return server-computed elapsed time."""
        self._ensure_duration(lesson)
        self._close_stale_segment_if_needed(lesson, now=now)
        if lesson.active_started_at is None:
            lesson.active_started_at = now
        lesson.active_last_seen_at = now
        return self.read_state(lesson, now=now)

    def close_current_segment(self, lesson: ActiveTimerLesson, *, now: datetime) -> ActiveTimerState:
        """Close a known active segment at the provided timestamp."""
        self._ensure_duration(lesson)
        if lesson.active_started_at is not None:
            lesson.active_duration_seconds = self._duration(lesson) + self._elapsed_seconds(
                start=lesson.active_started_at,
                end=now,
            )
            lesson.active_started_at = None
            lesson.active_last_seen_at = now
        return self.read_state(lesson, now=now)

    def read_state(self, lesson: ActiveTimerLesson, *, now: datetime) -> ActiveTimerState:
        """Return a timing snapshot, closing stale open segments first."""
        self._ensure_duration(lesson)
        self._close_stale_segment_if_needed(lesson, now=now)
        active_duration_seconds = self._duration(lesson)
        active_elapsed_seconds = active_duration_seconds
        if lesson.active_started_at is not None:
            active_elapsed_seconds += self._elapsed_seconds(start=lesson.active_started_at, end=now)
        return ActiveTimerState(
            active_duration_seconds=active_duration_seconds,
            active_elapsed_seconds=active_elapsed_seconds,
            active_started_at=lesson.active_started_at,
            active_last_seen_at=lesson.active_last_seen_at,
        )

    def _close_stale_segment_if_needed(self, lesson: ActiveTimerLesson, *, now: datetime) -> None:
        if lesson.active_started_at is None:
            return
        last_seen_at = lesson.active_last_seen_at or lesson.active_started_at
        if now - last_seen_at <= self._stale_after:
            return
        lesson.active_duration_seconds = self._duration(lesson) + self._elapsed_seconds(
            start=lesson.active_started_at,
            end=last_seen_at,
        )
        lesson.active_started_at = None

    def _ensure_duration(self, lesson: ActiveTimerLesson) -> None:
        if lesson.active_duration_seconds is None:
            lesson.active_duration_seconds = 0

    def _duration(self, lesson: ActiveTimerLesson) -> int:
        return int(lesson.active_duration_seconds or 0)

    def _elapsed_seconds(self, *, start: datetime, end: datetime) -> int:
        return max(0, int((end - start).total_seconds()))
