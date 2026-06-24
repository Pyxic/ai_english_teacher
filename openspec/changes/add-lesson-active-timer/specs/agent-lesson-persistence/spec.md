## MODIFIED Requirements

### Requirement: Lesson Summary Persistence

When the agent's `end_lesson` tool is called, the lesson MUST be marked as finished, active timing MUST be finalized, report generation MUST be scheduled, and the lesson completion MUST participate in automatic lesson-buffer refill. The `finished` status MUST represent a completed lesson whose report may still be pending; report generation later transitions the lesson to `analyzed`.

#### Scenario: Agent ends the lesson
- **WHEN** the agent calls `end_lesson(summary, errors_count)`
- **THEN** the `LessonModel` row for the current lesson is updated:
  - `status` = `finished`
  - `finished_at` = current timestamp
  - `active_duration_seconds` = final accumulated active voice lesson duration
  - `active_started_at` = `null`
  - `report` = `null` until asynchronous report analysis writes report content
- **AND** `StudentProfileModel.lessons_completed` is incremented by 1 only when the lesson transitions to finished for the first time
- **AND** after the updated lesson state is persisted, the backend MUST schedule asynchronous report analysis using the existing Celery-backed report task
- **AND** after the updated lesson state is persisted, the backend MUST evaluate whether automatic lesson generation should be started

#### Scenario: Report analysis completes
- **WHEN** asynchronous report analysis completes for a `finished` lesson
- **THEN** the backend MUST persist report content to `LessonModel.report`
- **AND** the backend MUST transition the lesson status to `analyzed`
- **AND** report analysis MUST use persisted `lesson_messages` as the transcript source for analysis
- **AND** report analysis MUST have access to both planned lesson duration and final active lesson duration
