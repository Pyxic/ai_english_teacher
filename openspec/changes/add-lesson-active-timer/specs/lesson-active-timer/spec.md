## ADDED Requirements

### Requirement: Aggregate Active Lesson Timing
The system SHALL track active voice lesson duration as aggregate lesson state without storing every connection interval.

#### Scenario: New active timer starts
- **WHEN** an authenticated user has an active LiveKit session and sends the first active-timer heartbeat for an eligible lesson
- **THEN** the backend MUST initialize `active_duration_seconds` to zero when it is missing
- **AND** the backend MUST set `active_started_at` to the current backend timestamp
- **AND** the backend MUST set `active_last_seen_at` to the current backend timestamp
- **AND** the backend MUST NOT reset `started_at`, lesson status, tasks, messages, or previously persisted lesson data

#### Scenario: Active timer resumes after a closed segment
- **WHEN** an authenticated user sends an active-timer heartbeat after a previous active segment was closed
- **THEN** the backend MUST preserve the existing `active_duration_seconds`
- **AND** the backend MUST set a new `active_started_at` for the current active segment
- **AND** the displayed elapsed time MUST continue from the preserved aggregate duration

#### Scenario: Active timer start is idempotent
- **WHEN** an authenticated user sends an active-timer heartbeat while `active_started_at` is already set and not stale
- **THEN** the backend MUST leave `active_duration_seconds` unchanged
- **AND** the backend MUST NOT replace `active_started_at`
- **AND** the backend MUST update `active_last_seen_at`

### Requirement: Active Timer Heartbeat
The system SHALL use authenticated client heartbeats to keep the current active timing segment fresh while the voice lesson is connected.

#### Scenario: Connected lesson sends heartbeat
- **WHEN** the lesson voice page has an active LiveKit session for an owned `in_progress` lesson
- **THEN** the frontend MUST periodically send an authenticated active-timer heartbeat
- **AND** the backend MUST update `active_last_seen_at` to the current backend timestamp
- **AND** the backend MUST return the current server-computed `active_elapsed_seconds`

#### Scenario: Heartbeat is sent for a completed lesson
- **WHEN** a heartbeat request targets a lesson with status `finished`, `analyzed`, or `archived`
- **THEN** the backend MUST reject or ignore the heartbeat without reopening the active timer
- **AND** the backend MUST NOT change the final `active_duration_seconds`

#### Scenario: Heartbeat is sent for another user's lesson
- **WHEN** a heartbeat request targets a lesson not owned by the authenticated user
- **THEN** the backend MUST NOT expose the lesson
- **AND** the backend MUST NOT change active timing fields

### Requirement: Stale Active Segment Closure
The system SHALL close stale active timing segments so disconnected time is not counted indefinitely.

#### Scenario: Open active segment is stale
- **WHEN** the backend reads, heartbeats, or completes a lesson whose `active_started_at` is set
- **AND** `active_last_seen_at` is older than the configured heartbeat timeout
- **THEN** the backend MUST add only the elapsed seconds from `active_started_at` through `active_last_seen_at` to `active_duration_seconds`
- **AND** the backend MUST clear `active_started_at`
- **AND** the backend MUST preserve `active_last_seen_at` for diagnostics

#### Scenario: Open active segment is current
- **WHEN** the backend reads active timing for a lesson whose current segment is not stale
- **THEN** the backend MUST calculate `active_elapsed_seconds` as `active_duration_seconds + now - active_started_at`
- **AND** the backend MUST NOT persist the open segment into `active_duration_seconds` until the segment is closed

### Requirement: Active Timer Read Model
The system SHALL expose server-owned active timing data for lesson views and completion state.

#### Scenario: Lesson detail includes active timing
- **WHEN** an authenticated user requests detail for an owned lesson
- **THEN** the response MUST include `active_duration_seconds`
- **AND** the response MUST include `active_elapsed_seconds`
- **AND** the response MUST include `active_started_at`
- **AND** the response MUST include `active_last_seen_at`
- **AND** `duration` MUST continue to represent the planned lesson duration

#### Scenario: Finished lesson exposes final active duration
- **WHEN** an authenticated user requests detail or completion state for a finished or analyzed lesson
- **THEN** `active_started_at` MUST be `null`
- **AND** `active_elapsed_seconds` MUST equal the final `active_duration_seconds`
- **AND** the response MUST expose the final active duration separately from the planned `duration`
