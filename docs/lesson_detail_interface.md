# Lesson Detail Interface

## Purpose

Урок должен иметь один понятный интерфейс для двух режимов:

- активный голосовой урок, где студент видит текущий план, слова и live transcript;
- завершенный урок, где студент может открыть историю урока и посмотреть задания, слова, транскрипцию и report.

Сейчас `lesson-voice-session` показывает аудио-контролы и transcript из LiveKit session messages, а `lesson-report` показывает только `lessons.report`. Для нового UI нужен стабильный lesson detail contract, потому что `GET /lessons/queue` возвращает только счетчики `task_count` / `vocabulary_count`, а `GET /lessons/{id}/report` не содержит задач, слов и сохраненных сообщений.

## Target UX

### Active lesson

Активный урок должен быть рабочим экраном, а не только voice-call shell.

```
+--------------------------------------------------------------+
| Travel small talk                                      Live   |
| Past Simple questions / 30 min                               |
+-----------------------------------+--------------------------+
| Voice area                        | Transcript               |
| - agent state                     | You: ...                 |
| - microphone controls             | Teacher: ...             |
| - start/end lesson                | You: ...                 |
|                                   | auto-scrolls to latest   |
+-----------------------------------+--------------------------+
| Tasks                                                        |
| [1] Warm up                  5 min       completed/current    |
| [2] Vocabulary practice      8 min       pending              |
| [3] Free talk               17 min       pending              |
+--------------------------------------------------------------+
| Vocabulary                                                   |
| itinerary / accommodation / landmark / souvenir ...           |
+--------------------------------------------------------------+
```

Required UI behavior:

1. The lesson title area shows `topic`, `grammar_focus`, `duration`, and status.
2. The task panel shows all generated lesson tasks in order.
3. The current task should be visually distinguishable when the backend/agent can provide that state.
4. Completed tasks should be marked from persisted `lesson_tasks.completed`.
5. The vocabulary panel shows lesson-specific words, translation, and optional example/CEFR metadata when available.
6. The transcript panel on the right auto-scrolls to the newest committed message while the user is already near the bottom.
7. If the user manually scrolls upward, auto-scroll should pause so they can read earlier messages.
8. A small "jump to latest" control should appear when auto-scroll is paused and new transcript messages arrive.
9. Ending the lesson keeps the deterministic completion flow from `docs/lesson_completion_process.md`.

### Completed lesson

Completed lessons should be openable as read-only lesson details.

```
+--------------------------------------------------------------+
| Travel small talk                              Completed      |
| Past Simple questions / 30 min / May 27, 2026                 |
+--------------------------------------------------------------+
| Report                                                       |
| Compact generated feedback from lesson analysis               |
+-------------------------------+------------------------------+
| Tasks                         | Vocabulary                   |
| completed task list           | lesson words and statuses     |
+-------------------------------+------------------------------+
| Transcript                                                   |
| Ordered saved lesson_messages, not lessons.transcript         |
+--------------------------------------------------------------+
```

Required UI behavior:

1. The dashboard should allow opening `finished` and `analyzed` lessons.
2. `finished` lessons show the same detail screen, but the report section displays a preparing state and polls report readiness.
3. `analyzed` lessons show the persisted report.
4. Completed lesson pages must not show voice controls, microphone controls, or actions that can reconnect to the agent.
5. The transcript must be loaded from saved `lesson_messages` in sequence order.
6. Empty sections should use bounded empty states:
   - no transcript yet;
   - report still preparing;
   - no vocabulary saved for this lesson;
   - no tasks saved for this lesson.

## Data Contract

Add a lesson detail response for owned lessons.

Recommended endpoint:

```http
GET /api/lessons/{lesson_id}
```

Response:

```json
{
  "id": 42,
  "topic": "Travel small talk",
  "grammar_focus": "Past Simple questions",
  "duration": 30,
  "status": "analyzed",
  "started_at": "2026-05-27T10:00:00",
  "finished_at": "2026-05-27T10:30:00",
  "report": "Strong speaking practice...",
  "tasks": [
    {
      "id": 101,
      "order": 0,
      "task_type": "speaking_warmup",
      "title": "Warm up",
      "description": "Talk about the last trip.",
      "duration": 5,
      "completed": true
    }
  ],
  "vocabulary": [
    {
      "id": 201,
      "word": "itinerary",
      "lemma": "itinerary",
      "translation": "маршрут / план поездки",
      "cefr_level": "B1",
      "topic_tags": ["travel"],
      "examples": ["We planned a flexible itinerary."],
      "user_status": "learning"
    }
  ],
  "messages": [
    {
      "id": 301,
      "role": "user",
      "content": "I went to Lviv last summer.",
      "sequence": 0,
      "transcript_confidence": 0.94,
      "source_created_at": "2026-05-27T10:01:10"
    }
  ]
}
```

Ownership rules:

- unauthenticated requests are rejected;
- lessons owned by another user are not exposed;
- archived lessons can be hidden from dashboard, but direct access should follow the product decision explicitly;
- `new`, `in_progress`, `finished`, and `analyzed` can use the same endpoint with different UI modes.

## Backend Requirements

### Lesson detail service

Add a read service that loads one owned lesson with:

- `LessonModel`;
- ordered `LessonTaskModels`;
- lesson-specific vocabulary via `lesson_vocabulary -> vocabulary`;
- user vocabulary status for the same user and vocabulary IDs;
- ordered `LessonMessagesModel`;
- `report` and `finished_at`.

Do not use `lessons.transcript`. The canonical transcript source remains `lesson_messages`.

### API schema

Add typed DTOs:

```python
class LessonTaskDTO(ApiSchema):
    id: int
    order: int
    task_type: TaskTypeEnum
    title: str
    description: str | None
    duration: int
    completed: bool

class LessonVocabularyDTO(ApiSchema):
    id: int
    word: str
    lemma: str | None
    translation: str
    cefr_level: LevelEnum | None
    topic_tags: list[str] | None
    examples: list[str] | None
    user_status: UserVocabularyStatusEnum | None

class LessonMessageDTO(ApiSchema):
    id: int
    role: str
    content: str
    sequence: int
    transcript_confidence: float | None
    source_created_at: datetime | None

class LessonDetailDTO(ApiSchema):
    id: int
    topic: str
    grammar_focus: str
    duration: int
    status: LessonStatusEnum
    started_at: datetime | None
    finished_at: datetime | None
    report: str | None
    tasks: list[LessonTaskDTO]
    vocabulary: list[LessonVocabularyDTO]
    messages: list[LessonMessageDTO]
```

### Query shape

Avoid N+1 queries. Use eager loading or repository methods that fetch detail collections in bounded queries.

Minimum repository support:

- get owned lesson by ID;
- get tasks by lesson ID ordered by `order`;
- get lesson vocabulary joined to `vocabulary`;
- get user vocabulary statuses for the user and vocabulary IDs;
- get lesson messages by lesson ID ordered by `sequence`.

### Report readiness

`GET /lessons/{id}/report` can stay as the lightweight polling endpoint.

The detail endpoint may also include `report`, but report polling should still use the existing readiness endpoint so the active lesson flow does not repeatedly refetch tasks, vocabulary, and messages while only waiting for report analysis.

## Frontend Requirements

### Types and services

Add frontend types matching `LessonDetailDTO`:

- `LessonDetailDto`;
- `LessonTaskDto`;
- `LessonVocabularyDto`;
- `LessonMessageDto`.

Add service and hook:

```ts
getLessonDetail(lessonId: number): Promise<LessonDetailDto>
useLessonDetailQuery(lessonId, options)
```

The voice page and completed lesson page should consume this typed hook rather than using raw axios calls.

### Active lesson layout

`LessonVoiceSessionPage` should load lesson detail before or alongside session setup.

Recommended layout:

- top lesson summary strip;
- main voice area;
- right transcript panel;
- lower task and vocabulary panels.

For the transcript:

- live messages come from `useSessionMessages()` while the voice session is active;
- persisted messages may be shown as initial history if the backend returns any;
- duplicate messages should be avoided by comparing `source_message_id` when available or by stable fallback keys;
- after completion, the page should prefer persisted `lesson_messages` once refetched.

### Transcript auto-scroll

Implement auto-scroll with a scroll container ref.

Behavior:

1. On every new committed message, if the user is within a small threshold from the bottom, scroll to bottom.
2. If the user scrolls above the threshold, set `autoScroll=false`.
3. When `autoScroll=false` and new messages arrive, show a "latest" icon button.
4. Clicking the button scrolls to bottom and re-enables auto-scroll.

The scroll effect should run after the DOM renders new messages. A `useLayoutEffect` or `requestAnimationFrame` inside `useEffect` is acceptable.

### Completed lesson route

Use one route for lesson history/detail, separate from the active voice route.

Recommended routes:

```text
/lessons/:lessonId/live
/lessons/:lessonId
```

`/lessons/:lessonId` is read-only and supports `finished` / `analyzed` lessons. It can also show a stable preview for `new` lessons if useful, but it must not start LiveKit.

The existing `lesson-report` page can be either:

- replaced by the read-only lesson detail page; or
- kept as a redirect/alias to `/lessons/:lessonId` with the report section focused.

### Dashboard integration

Lesson cards should distinguish:

| Status | Primary action |
| --- | --- |
| `new` | Start lesson |
| `in_progress` | Continue lesson |
| `finished` | View lesson |
| `analyzed` | View lesson |
| `archived` | Hidden unless archive view exists |

For completed lessons, the dashboard should not send the user back into the voice session route.

## MVP Scope

Implement first:

1. `GET /api/lessons/{lesson_id}` with tasks, vocabulary, messages, and report.
2. Frontend lesson detail types/service/hook.
3. Active lesson page: task list, vocabulary list, transcript auto-scroll.
4. Read-only completed lesson page with report, tasks, vocabulary, transcript.
5. Dashboard action routing by status.

Defer:

- rich structured report schema;
- task progress timeline beyond `completed`;
- transcript search/filtering;
- editing vocabulary from the completed lesson page;
- archived lesson browsing.

## Acceptance Criteria

- Active lesson UI shows generated tasks and vocabulary for the current owned lesson.
- Transcript panel auto-scrolls to the latest message while the user is reading the bottom.
- Manual scroll up pauses auto-scroll and exposes a jump-to-latest control when new messages arrive.
- A `finished` lesson can be opened without starting LiveKit and shows report preparation plus tasks, vocabulary, and transcript.
- An `analyzed` lesson can be opened without starting LiveKit and shows persisted report plus tasks, vocabulary, and transcript.
- Completed lesson pages never render voice or microphone controls.
- Backend detail endpoint enforces ownership and returns ordered tasks/messages.
- Report polling continues to use the existing completion/report readiness flow.
