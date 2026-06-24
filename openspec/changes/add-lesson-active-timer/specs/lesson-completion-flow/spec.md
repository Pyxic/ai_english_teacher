## ADDED Requirements

### Requirement: Completion Finalizes Active Duration
The deterministic student completion flow SHALL close active lesson timing before returning completion state or scheduling report analysis.

#### Scenario: Student ends lesson with an open active timer
- **WHEN** an authenticated user completes their own `in_progress` lesson
- **AND** the lesson has an open active timing segment
- **THEN** the backend MUST close the open active timing segment
- **AND** the backend MUST persist final `active_duration_seconds`
- **AND** the backend MUST clear `active_started_at`
- **AND** the completion response MUST include the final active duration

#### Scenario: Student completion is repeated
- **WHEN** an authenticated user repeats completion for a lesson that is already `finished` or `analyzed`
- **THEN** the backend MUST return the existing final active duration
- **AND** the backend MUST NOT add additional seconds to `active_duration_seconds`
- **AND** the backend MUST NOT schedule duplicate completion-side work

#### Scenario: Report polling reads completed lesson timing
- **WHEN** an authenticated user polls report readiness for a finished or analyzed lesson
- **THEN** the response MUST include the final active duration
- **AND** the response MUST NOT reopen or advance active timing
