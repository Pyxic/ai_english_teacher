from datetime import datetime, timedelta
from types import SimpleNamespace

from src.lessons.services.active_timer import LessonActiveTimer


def _lesson(**overrides: object) -> SimpleNamespace:
    data: dict[str, object] = {
        "active_duration_seconds": 0,
        "active_started_at": None,
        "active_last_seen_at": None,
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def test_start_or_resume_opens_first_active_segment() -> None:
    """Test first start initializes aggregate timing fields."""
    lesson = _lesson(active_duration_seconds=None)
    now = datetime(2026, 6, 24, 10, 0, 0)

    state = LessonActiveTimer(stale_after=timedelta(seconds=30)).start_or_resume(lesson, now=now)

    assert lesson.active_duration_seconds == 0
    assert lesson.active_started_at == now
    assert lesson.active_last_seen_at == now
    assert state.active_elapsed_seconds == 0


def test_start_or_resume_is_idempotent_for_current_segment() -> None:
    """Test reconnecting to a current segment preserves its start."""
    started_at = datetime(2026, 6, 24, 10, 0, 0)
    now = datetime(2026, 6, 24, 10, 0, 20)
    lesson = _lesson(
        active_duration_seconds=90,
        active_started_at=started_at,
        active_last_seen_at=started_at,
    )

    state = LessonActiveTimer(stale_after=timedelta(seconds=30)).start_or_resume(lesson, now=now)

    assert lesson.active_duration_seconds == 90
    assert lesson.active_started_at == started_at
    assert lesson.active_last_seen_at == now
    assert state.active_elapsed_seconds == 110


def test_start_or_resume_closes_stale_segment_before_opening_new_one() -> None:
    """Test stale disconnected time is excluded before a new segment opens."""
    started_at = datetime(2026, 6, 24, 10, 0, 0)
    last_seen_at = datetime(2026, 6, 24, 10, 1, 0)
    now = datetime(2026, 6, 24, 10, 5, 0)
    lesson = _lesson(
        active_duration_seconds=120,
        active_started_at=started_at,
        active_last_seen_at=last_seen_at,
    )

    state = LessonActiveTimer(stale_after=timedelta(seconds=30)).start_or_resume(lesson, now=now)

    assert lesson.active_duration_seconds == 180
    assert lesson.active_started_at == now
    assert lesson.active_last_seen_at == now
    assert state.active_elapsed_seconds == 180


def test_heartbeat_updates_last_seen_and_returns_server_elapsed_time() -> None:
    """Test heartbeat refreshes last-seen state without closing the segment."""
    started_at = datetime(2026, 6, 24, 10, 0, 0)
    now = datetime(2026, 6, 24, 10, 0, 15)
    lesson = _lesson(
        active_duration_seconds=45,
        active_started_at=started_at,
        active_last_seen_at=started_at,
    )

    state = LessonActiveTimer(stale_after=timedelta(seconds=30)).heartbeat(lesson, now=now)

    assert lesson.active_duration_seconds == 45
    assert lesson.active_started_at == started_at
    assert lesson.active_last_seen_at == now
    assert state.active_elapsed_seconds == 60


def test_read_state_closes_stale_segment_at_last_seen_without_counting_disconnect_time() -> None:
    """Test stale reads close at the last heartbeat timestamp."""
    started_at = datetime(2026, 6, 24, 10, 0, 0)
    last_seen_at = datetime(2026, 6, 24, 10, 0, 40)
    now = datetime(2026, 6, 24, 10, 3, 0)
    lesson = _lesson(
        active_duration_seconds=20,
        active_started_at=started_at,
        active_last_seen_at=last_seen_at,
    )

    state = LessonActiveTimer(stale_after=timedelta(seconds=30)).read_state(lesson, now=now)

    assert lesson.active_duration_seconds == 60
    assert lesson.active_started_at is None
    assert lesson.active_last_seen_at == last_seen_at
    assert state.active_elapsed_seconds == 60


def test_close_current_segment_adds_elapsed_time_once() -> None:
    """Test clean segment close adds elapsed time once."""
    started_at = datetime(2026, 6, 24, 10, 0, 0)
    now = datetime(2026, 6, 24, 10, 2, 5)
    lesson = _lesson(
        active_duration_seconds=30,
        active_started_at=started_at,
        active_last_seen_at=datetime(2026, 6, 24, 10, 1, 0),
    )

    state = LessonActiveTimer(stale_after=timedelta(seconds=30)).close_current_segment(lesson, now=now)

    assert lesson.active_duration_seconds == 155
    assert lesson.active_started_at is None
    assert lesson.active_last_seen_at == now
    assert state.active_elapsed_seconds == 155
