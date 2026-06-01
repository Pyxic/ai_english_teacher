# Lesson Completion Process

## Purpose

Завершение урока должно быть единым и предсказуемым независимо от причины:

- агент сам решил, что урок завершён;
- студент нажал `End lesson`;
- истекло время урока;
- соединение оборвалось или агент упал.

Ключевой инвариант: после завершения урока нельзя продолжать разговор с агентом, а статус урока должен перейти в состояние, из которого фронтенд может показать пользователю подготовку отчёта.

## Current Project Model

Текущие статусы урока:

```text
new -> in_progress -> finished -> analyzed -> archived
```

| Status | Meaning |
| --- | --- |
| `new` | Урок создан, голосовая сессия ещё не стартовала. |
| `in_progress` | Студент начал голосовую сессию. |
| `finished` | Урок зафиксирован как завершённый, отчёт ещё готовится. |
| `analyzed` | Отчёт сохранён и готов для показа. |
| `archived` | Урок скрыт из активного UI. |

Текущие поля и источники данных:

| Data | Current source |
| --- | --- |
| Начало урока | `lessons.started_at` |
| Завершение урока | `lessons.finished_at` |
| Статус | `lessons.status` |
| Отчёт | `lessons.report` |
| Диалог | `lesson_messages`, а не `lessons.transcript` |
| Комментарии по ошибкам | `mistakes` |
| Новая лексика | `user_vocabulary` / `vocabulary` |

Не возвращаем `lessons.transcript` как основное хранилище. Транскрипт для анализа собирается из `lesson_messages`.

## Completion Triggers

| Trigger | Required behavior |
| --- | --- |
| Agent calls `end_lesson` | Finish lesson, schedule report, say goodbye, close LiveKit agent session. |
| Student clicks `End session` | Ask for confirmation, call backend/agent completion path, then disconnect frontend session. |
| Lesson duration expires | Agent calls the same `end_lesson` tool. |
| Browser closes or network drops | Later: webhook/fallback can gracefully finish stale `in_progress` lessons. |
| Agent crashes | Later: webhook/fallback can finish or mark the lesson recoverable. |

The first two triggers are the MVP priority. Webhook recovery is useful but should be a separate change.

## Canonical Flow

```text
[Trigger]
  |
  v
[finish lesson once]
  - drain pending lesson message writes
  - set lessons.status = finished
  - set lessons.finished_at = now()
  - clear stale report
  - increment student_profiles.lessons_completed once
  |
  v
[background work]
  - schedule Celery analyze_lesson_report_task
  - maybe schedule lesson buffer generation
  |
  v
[voice shutdown]
  - final non-interruptible goodbye
  - AgentSession.shutdown()
  |
  v
[frontend]
  - disconnect local LiveKit session
  - show "Preparing report"
  - poll until status = analyzed
  - route to report view when ready
```

Completion must be idempotent. Repeated calls must not increment `lessons_completed` more than once and must not restart report generation unnecessarily.

## Backend Requirements

### Agent-owned completion

`EnglishTeacherAgent.end_lesson` is the path for agent-driven completion. It should:

1. Drain pending `lesson_messages` saves.
2. Call `TeacherPersistenceService.finish_lesson(summary)`.
3. Say a short final message with `allow_interruptions=False`.
4. Call `AgentSession.shutdown()`.

This is already the right direction. The important part is that `finish_lesson` is not just a database update; it also makes the active voice session stop accepting new turns.

### Student-owned completion

The frontend `End session` button must not only call `session.end()`. That only disconnects the browser from LiveKit and can leave the lesson unfinished.

Preferred implementation:

1. User clicks `End session`.
2. Frontend shows a confirmation state/modal.
3. Frontend calls a deterministic completion action:
   - either LiveKit RPC to the agent;
   - or a backend REST endpoint that finishes the lesson and asks the agent/session to close if active.
4. Frontend starts the ending/report flow regardless of whether the LiveKit disconnect event arrives immediately.

Avoid relying on prompt injection such as:

```python
await session.generate_reply(
    user_input="[SYSTEM: The student ended the lesson. Call end_lesson tool now.]"
)
```

That makes completion depend on the LLM choosing the correct tool. A user-clicked end action should be deterministic.

If RPC is used, the RPC handler should directly call shared completion code or a small agent method, not ask the LLM to decide.

### Persistence service

`TeacherPersistenceService.finish_lesson(summary)` should remain the single DB-level completion method.

Responsibilities:

- validate lesson ownership;
- return early for `finished` and `analyzed`;
- set `status=finished`;
- set `finished_at`;
- clear stale `report`;
- increment `lessons_completed` once;
- commit before scheduling background work;
- schedule report analysis through Celery;
- schedule auto-buffer generation as a background task.

Keep Celery for report generation. Do not replace it with `asyncio.create_task` from request/agent code; local asyncio tasks can be lost when the process exits or the worker is recycled.

### Report generation

Current report generation may stay text-based for now:

```text
finished -> Celery analyze_lesson_report_task -> analyzed
```

Later, `lessons.report` can be migrated to structured JSON if the report page needs score breakdowns, achievements, and next-focus data.

If structured reports are added, define the schema first and migrate deliberately. Do not silently store sometimes-text and sometimes-JSON in the same field without a compatibility layer.

### Report endpoint

Frontend needs a reliable way to poll report readiness.

Recommended API shape:

```http
GET /lessons/{lesson_id}/report
```

Response:

```json
{
  "lesson_id": 123,
  "status": "finished",
  "report": null,
  "finished_at": "2026-05-27T10:30:00"
}
```

When ready:

```json
{
  "lesson_id": 123,
  "status": "analyzed",
  "report": "...",
  "finished_at": "2026-05-27T10:30:00"
}
```

This endpoint should enforce user ownership.

## Frontend Requirements

### Voice page behavior

The lesson voice page should distinguish three actions:

| UI state | Behavior |
| --- | --- |
| Start voice session | Request voice credentials and connect to LiveKit. |
| End lesson | Confirm, finish the lesson through backend/agent completion, disconnect local session. |
| Lesson finished | Disable voice controls and show report preparation state. |

When polling shows `status === finished || status === analyzed`, the frontend should call `session.end()` if still connected. This is a client-side safety net, not the primary completion mechanism.

### Ending screen

After successful completion, show a bounded ending state:

```text
Great lesson.
Preparing your report...
```

Then poll the report endpoint every 2-3 seconds until:

- `status === analyzed`: navigate to the report view;
- timeout reached: show a fallback state with a retry button or link back to dashboard.

Do not keep the student on an active voice screen after `finished`.

### Handling disconnects

LiveKit `Disconnected` by itself does not prove the lesson is complete.

Frontend should treat disconnect reasons differently:

| Case | Behavior |
| --- | --- |
| User clicked end and completion request was sent | Show ending/report polling. |
| Backend/agent completed lesson and disconnected | Show ending/report polling. |
| Network dropped before completion | Show reconnect/error state. |
| Lesson already `finished/analyzed` on polling | End local session and show ending/report state. |

## Webhook Recovery

Webhook-based recovery is useful but should be implemented after deterministic normal completion.

Potential later behavior:

| Event | Behavior |
| --- | --- |
| `participant_disconnected` for student | Mark a short reconnect grace period, do not immediately finish. |
| Grace period expires and lesson still `in_progress` | Finish gracefully with available transcript/messages. |
| `room_finished` and lesson still `in_progress` | Finish gracefully or mark recoverable, depending on product decision. |
| Agent crashed | Do not increment completion blindly unless enough session data exists. |

Avoid claiming that a student can resume after closing unless the implementation actually supports re-dispatching the agent into the same lesson context safely.

## What Not To Implement As Written

Do not implement these parts from earlier drafts without redesign:

- `completed` status. Use `finished`.
- `lessons.ended_at`. Use `finished_at`.
- `lessons.transcript` as canonical transcript. Use `lesson_messages`.
- `asyncio.create_task` for report generation from API/agent code. Use Celery.
- `analyzed` with `report=null` as a normal success state. Prefer a fallback report or explicit analysis failure state.
- LLM-prompted completion for a user-clicked end action. Use deterministic code.
- Resume-after-close behavior via Redis TTL as part of MVP.

## Implementation Order

1. Keep and verify agent-driven completion:
   - `end_lesson` persists finish;
   - final message is spoken;
   - `AgentSession.shutdown()` is called;
   - frontend disconnects when it sees `finished/analyzed`.

2. Add deterministic student-driven completion:
   - confirmation UI;
   - RPC or REST completion action;
   - reuse the same backend finish path;
   - show ending/report preparation state.

3. Add report polling endpoint and report route:
   - `GET /lessons/{id}/report`;
   - poll until `analyzed`;
   - fallback after timeout.

4. Add webhook recovery:
   - reconnect grace period;
   - graceful finish for stale `in_progress` lessons;
   - tests for abnormal termination.

5. Consider structured reports:
   - define JSON schema;
   - migrate `lessons.report`;
   - update frontend report UI.

## Acceptance Criteria

- When the agent completes the lesson, the student cannot continue talking to the agent.
- When the student clicks end, the lesson becomes `finished` before the frontend leaves the voice flow.
- Repeated completion calls do not double-count completed lessons.
- A `finished` lesson eventually becomes `analyzed` when report generation succeeds.
- The frontend never shows active microphone controls for a `finished` or `analyzed` lesson.
- Report generation failure has a visible fallback and does not leave the user stuck forever.
