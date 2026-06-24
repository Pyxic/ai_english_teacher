## ADDED Requirements

### Requirement: Server-Synchronized Lesson Stopwatch
The lesson voice-session page SHALL show a stopwatch based on backend active timing state rather than browser-local start time.

#### Scenario: Voice page renders active elapsed time
- **WHEN** the lesson voice-session page has lesson detail containing active timing fields
- **THEN** the page MUST render the current active elapsed time as a visible stopwatch
- **AND** the stopwatch MUST use `active_elapsed_seconds` from the backend as its initial value
- **AND** the stopwatch MUST continue ticking locally while the lesson is actively connected

#### Scenario: Voice page reloads during an active lesson
- **WHEN** the student reloads or reopens the voice-session page for an `in_progress` lesson
- **THEN** the page MUST fetch backend lesson detail and voice-session credentials
- **AND** the stopwatch MUST continue from backend active timing data instead of starting from zero

#### Scenario: Voice page reconnects after a disconnected segment
- **WHEN** the student reconnects to an `in_progress` lesson after the previous segment was closed
- **THEN** the stopwatch MUST display the preserved active duration plus the current active segment
- **AND** disconnected wall-clock time after the last accepted heartbeat MUST NOT be added to the displayed active duration

#### Scenario: Voice page observes lesson completion
- **WHEN** the voice page observes the lesson status is `finished` or `analyzed`
- **THEN** the stopwatch MUST stop ticking
- **AND** the displayed value MUST come from the final backend `active_elapsed_seconds`

### Requirement: Voice Session Active Timer Lifecycle
The system SHALL integrate active timer updates with the existing lesson voice-session lifecycle.

#### Scenario: Credentials are issued for an owned active lesson
- **WHEN** the backend issues LiveKit voice-session credentials for an owned `new` or `in_progress` lesson
- **THEN** the backend MUST NOT start or resume active timing until a connected heartbeat is received
- **AND** token prefetch time before LiveKit connection MUST NOT be counted as active lesson duration
- **AND** the backend MUST NOT reset existing accumulated active duration

#### Scenario: LiveKit connection is intentionally ended by the browser
- **WHEN** the voice page intentionally ends or disconnects an active LiveKit session before lesson completion
- **THEN** the frontend MUST ask the backend to close the current active timing segment
- **AND** the backend MUST add the current open segment to `active_duration_seconds` and clear `active_started_at`

#### Scenario: LiveKit connection is lost unexpectedly
- **WHEN** the browser cannot notify the backend that the LiveKit session ended
- **THEN** the backend MUST rely on heartbeat staleness to close the current active timing segment
- **AND** the active duration MUST be bounded by the latest accepted heartbeat timestamp
