## 1. Backend Data Model

- [x] 1.1 Add `LessonModel` active timing fields: `active_duration_seconds`, `active_started_at`, and `active_last_seen_at`.
- [x] 1.2 Create an Alembic migration that adds the active timing columns with safe defaults/backfill for existing lessons.
- [x] 1.3 Extend backend lesson detail and completion schemas with active timing read fields.
- [x] 1.4 Update frontend lesson TypeScript DTOs to match the backend timing fields.

## 2. Backend Active Timer Service

- [x] 2.1 Implement a focused active-timer service with fixed-clock-testable `start_or_resume`, `heartbeat`, `close_current_segment`, stale closure, and read-state behavior.
- [x] 2.2 Add backend unit tests for first start, idempotent start, resume after closed segment, heartbeat update, stale closure, and final read-state calculations.
- [x] 2.3 Wire lesson detail reads through the active-timer read path so stale segments are closed and `active_elapsed_seconds` is server-computed.

## 3. Voice Session Runtime API

- [x] 3.1 Ensure voice-session credential creation does not start active timing before LiveKit connection; active timing starts or resumes on connected heartbeat without resetting accumulated duration.
- [x] 3.2 Add an authenticated heartbeat endpoint for owned active lessons that updates `active_last_seen_at` and returns current active timing.
- [x] 3.3 Add an authenticated pause/close endpoint for intentional browser disconnects before lesson completion.
- [x] 3.4 Cover voice-session startup, heartbeat, pause, unauthorized access, completed lesson rejection, and reconnect behavior in backend API tests.

## 4. Completion Integration

- [x] 4.1 Update student-driven completion to close stale/open active timing before marking the lesson finished.
- [x] 4.2 Update agent-driven completion to finalize active timing through the same shared completion path.
- [x] 4.3 Ensure idempotent completion never adds active seconds after a lesson is already `finished` or `analyzed`.
- [x] 4.4 Update report-analysis prompt/context to include planned duration and final active duration separately.
- [x] 4.5 Add regression tests for student completion, agent completion, repeated completion, and report polling active duration output.

## 5. Frontend Stopwatch

- [x] 5.1 Add elapsed-time formatting and a small hook/component that initializes from backend `active_elapsed_seconds` and ticks only while the lesson is active.
- [x] 5.2 Render the stopwatch in the lesson voice-session header near connection state and planned lesson duration.
- [x] 5.3 Send heartbeat requests while the LiveKit session is connected and reconcile the stopwatch with heartbeat/detail responses.
- [x] 5.4 Call the pause/close endpoint on intentional session end or clean disconnect before completion.
- [x] 5.5 Stop the stopwatch and show final backend active duration when the lesson reaches `finished` or `analyzed`.
- [x] 5.6 Add frontend tests for formatting, ticking from backend state, reconnect/refetch continuation, heartbeat reconciliation, and completed-state stop behavior.

## 6. Verification

- [x] 6.1 Run backend formatting and checks for touched backend code (`cd backend && make format`, `cd backend && make check`).
- [x] 6.2 Run frontend lint/tests/build for touched frontend code (`cd frontend && npm run lint`, `cd frontend && npm run test`, `cd frontend && npm run build`).
- [x] 6.3 Validate the OpenSpec change strictly and note any unrelated baseline validation failures separately.
- [ ] 6.4 Manually verify the voice lesson page: initial start, reload during lesson, clean disconnect/reconnect, unexpected disconnect timeout, and completion final duration.
