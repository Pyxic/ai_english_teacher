## Why

Students need to see how long the current voice lesson has been active, and the displayed time must survive page reloads and connection interruptions. Lesson completion and report generation also need a backend-owned active duration so final lesson length is based on connected study time rather than browser-local stopwatch state.

## What Changes

- Add backend-owned active lesson timing state that accumulates active voice-session seconds without storing every interval.
- Start or resume the active timer only after the browser has an active LiveKit connection and sends heartbeat.
- Keep the timer resilient to disconnects by tracking the current active segment start and last client heartbeat.
- Expose active timing fields through lesson detail so the voice lesson page can render a synchronized stopwatch.
- Close any open active timer segment when a lesson is completed by the student or the agent.
- Use the accumulated active duration as the lesson's actual duration for completion/report context while preserving planned lesson duration separately.

## Capabilities

### New Capabilities
- `lesson-active-timer`: Store, expose, and finalize backend-owned active voice lesson duration.

### Modified Capabilities
- `livekit-voice-lessons`: Voice lesson startup and reconnect behavior now maintains active timer state and renders a server-synchronized stopwatch.
- `lesson-completion-flow`: Completion now closes active timing before report preparation and exposes final active duration.
- `agent-lesson-persistence`: Agent-driven lesson completion now finalizes active timing through the shared completion path.

## Impact

- `LessonModel` gains aggregate active timing fields such as `active_duration_seconds`, `active_started_at`, and `active_last_seen_at`.
- Lesson detail and completion DTOs expose active timing data needed by the voice page and report flow.
- Voice-session startup may prepare credentials for owned `new` or `in_progress` lessons, but active timing starts from connected heartbeats so token prefetch time is not counted.
- The voice lesson frontend adds a stopwatch derived from backend timing data and a lightweight heartbeat while the LiveKit session is connected.
- Lesson completion services close any open active timer before marking the lesson finished and scheduling report analysis.
- Backend tests need coverage for first start, reconnect without reset, disconnect/timeout accounting, idempotent completion, and agent/student completion parity.
- Frontend tests need coverage for elapsed-time formatting, continued stopwatch display after refetch, and completed-state behavior.
