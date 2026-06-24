## Context

The voice lesson flow already has a backend-owned lifecycle: `POST /api/lessons/{lesson_id}/voice-session` validates ownership, moves a `new` lesson to `in_progress`, and stamps `started_at`; completion sets `finished_at` and schedules report analysis. The frontend voice page already reads lesson detail and treats backend state as authoritative for finished/analyzed transitions.

The missing piece is actual active lesson duration. `LessonModel.duration` is the planned lesson duration, not the time the student was actively connected. A browser-local stopwatch would reset on reload and cannot be trusted for final lesson length. Storing every connection interval would solve this but is more detail than the product currently needs.

## Goals / Non-Goals

**Goals:**

- Display a lesson stopwatch that survives reloads and reconnects.
- Keep backend timing as the source of truth.
- Track active duration using aggregate fields rather than interval rows.
- Exclude disconnected time after the last accepted heartbeat from active duration.
- Finalize the active duration consistently for both student-driven and agent-driven completion.
- Preserve the existing planned `duration` field and expose actual active duration separately.

**Non-Goals:**

- Store a full audit trail of every connection interval.
- Build analytics for pause/resume history.
- Use LiveKit webhooks as the only source of timing truth.
- Change lesson task duration generation.
- Force the lesson to end automatically when planned duration is reached.

## Decisions

### 1. Store aggregate active timing on `LessonModel`

Add three persisted fields:

- `active_duration_seconds`: accumulated closed active time, default `0`.
- `active_started_at`: start timestamp of the currently open active segment, nullable.
- `active_last_seen_at`: latest accepted heartbeat/start timestamp for the current or most recent active segment, nullable.

`started_at` keeps its current meaning: the first time the lesson moved into progress. `duration` remains planned lesson duration. `active_duration_seconds` is the actual active duration once the lesson is completed.

Alternative considered: a `lesson_active_intervals` table. Rejected because the user explicitly prefers aggregate active duration and the first product need is a correct stopwatch/final duration, not interval analytics.

### 2. Centralize timing math in an active-timer service

Introduce a small backend service used by heartbeat/pause endpoints, detail reads, and completion. It should expose operations equivalent to:

- `heartbeat(lesson, now)`;
- `close_current_segment(lesson, now)`;
- `close_stale_segment_if_needed(lesson, now)`;
- `read_state(lesson, now)`.

The service must own all rounding and stale-segment rules so completion, detail, and connected-session heartbeat behavior do not drift.

Alternative considered: inline timing updates in the existing workflow and views. Rejected because the same rules are needed in several paths and timing bugs would be hard to test.

### 3. Use heartbeat staleness instead of interval rows

The frontend sends an authenticated heartbeat while the LiveKit session is connected. The first heartbeat for a connected segment opens active timing when needed; subsequent heartbeats update `active_last_seen_at` and return the current server-computed `active_elapsed_seconds`.

If an open segment is stale, the backend closes it by adding `active_last_seen_at - active_started_at` to `active_duration_seconds` and clearing `active_started_at`. This intentionally excludes wall-clock time after the last heartbeat. The heartbeat interval and stale timeout should be configurable backend constants, with tests using fixed clocks.

Alternative considered: count until the time the stale segment is discovered. Rejected because that would include disconnected time if the user closes the browser or loses network.

### 4. Add explicit pause/close path for known disconnects

The voice page should call a lightweight backend endpoint to close the current segment when the LiveKit session is intentionally ended or the page detects a clean disconnect before lesson completion. This reduces drift compared with waiting for stale timeout. Unexpected disconnects still rely on heartbeat staleness.

Alternative considered: only use heartbeat timeout. Rejected because normal user actions can close the active segment exactly and cheaply.

### 5. Expose both persisted and computed timing fields

Lesson detail should expose:

- `active_duration_seconds`: persisted closed active seconds;
- `active_elapsed_seconds`: server-computed total at response time;
- `active_started_at`;
- `active_last_seen_at`.

Completion/report state should expose final active duration as well. The frontend initializes the stopwatch from `active_elapsed_seconds` and advances locally while connected; backend refetches and heartbeat responses correct any drift. This avoids relying on the user's local wall clock to calculate server elapsed time.

Alternative considered: expose only timestamps and let the browser compute elapsed time. Rejected because clock skew would make the stopwatch less synchronized with backend truth.

### 6. Finalize timing through shared completion

Both student completion and agent `end_lesson` already use backend completion services. Completion should close stale/open active timing before marking the lesson finished, then return/report the final `active_duration_seconds`. Idempotent completion must never add time again after the lesson is already finished or analyzed.

Alternative considered: let the frontend send its elapsed time on completion. Rejected because the browser is not authoritative and can miss reconnect/disconnect edge cases.

## Risks / Trade-offs

- [Risk] The final duration can lose up to one heartbeat interval if a connection drops just after the last heartbeat. -> Mitigation: use a short heartbeat interval and explicit pause on known disconnects.
- [Risk] A heartbeat could arrive after completion. -> Mitigation: heartbeat rejects or ignores finished/analyzed/archived lessons and never reopens timing.
- [Risk] Multiple browser tabs could start the same lesson. -> Mitigation: active timer start is idempotent through heartbeat; heartbeat only advances `active_last_seen_at`, and completion closes the single aggregate segment once.
- [Risk] Existing generated lessons have no active timing fields. -> Mitigation: migration defaults `active_duration_seconds` to `0` and leaves timestamp fields nullable.
- [Risk] The current code has duplicate `backend/src/lessons/workflow.py` and `backend/src/lessons/workflows.py`-style paths. -> Mitigation: implementation must update the active import path and remove or synchronize duplicates only if tests prove both are used.

## Migration Plan

1. Add nullable timestamp columns and a non-null integer active duration column with default `0`.
2. Backfill existing lessons with `active_duration_seconds = 0`; leave active timestamps null.
3. Add backend service tests around timing math with fixed `now` values.
4. Wire connected-session heartbeat, pause, detail reads, and completion through the active-timer service.
5. Extend DTOs and frontend types.
6. Add the stopwatch UI and heartbeat/pause behavior on the lesson voice page.
7. Verify backend `make check` and frontend lint/test/build for touched areas.

Rollback removes the new timing endpoints/UI and drops the active timing columns. No interval data exists to preserve.

## Open Questions

- The exact heartbeat interval and stale timeout should be chosen during implementation, but they must be short enough to keep final duration drift acceptable.
