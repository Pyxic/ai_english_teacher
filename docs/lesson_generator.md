# Архитектурный принцип
Система думает с точки зрения **learning progression**, не статических уроков. Каждый батч из 3 уроков — это snapshot прогресса студента на момент генерации.

STEP 1 — Load Student State
Система загружает данные полезные для генерации уроков:
level - уровень английского
goal - цель обучения
study_frequency - частота обучения
level_confidence - уверенность в уровне
weak_areas - слабые области
interests - Интересы пользователя
lesson_duration - Длительность урока
known_grammar - Грамматику которую знает пользователь
native_language - родной язык
notes - заметки
lessons_completed - кол-во пройденных уроков
grammar_state - оценка каждой темы
past_lessons - данные о предыдущих уроках
past_mistakes - данные об ошибках

## STEP 2 — Analyze Learning Gaps (`analyze_gaps`)
Анализируется: recurring mistakes, weak grammar, vocabulary gaps, overused topics, fluency issues.

Здесь происходит llm анализ ошибок, слабых мест пользователя и тд

## STEP 3 — Plan Curriculum (`plan_curriculum`)

Curriculum в MVP — это `CurriculumPlan` из LangGraph state. Это **не персистентная сущность**, а high-level скелет трёх уроков, созданный на каждый батч генерации.

Curriculum **пересоздаётся при каждом запуске пайплайна** — потому что learning state студента меняется после каждого урока, и жёсткий roadmap быстро устаревает.

## STEP 4 — Generate Lessons

Буфер: **ровно 3 урока** (один вызов пайплайна).


Каждый урок знает:

- profile студента и gap analysis
- previous lesson context (для уроков 2 и 3)
- covered grammar из curriculum
- skip_grammar из known_grammar профиля

## STEP 5 — Validate (validate_lessons)

```python
def _validate_generated_lesson(lesson: GeneratedLessonSchema, index: int) -> list[str]:
    errors: list[str] = []
    total = sum(task.duration for task in lesson.tasks)
    if total != lesson.duration:
        errors.append(f"Lesson {index}: task duration {total} != {lesson.duration}")

    if not lesson.tasks or lesson.tasks[0].task_type != TaskTypeEnum.speaking_warmup:
        errors.append(f"Lesson {index}: first task must be speaking_warmup")

    if not lesson.tasks or lesson.tasks[-1].task_type != TaskTypeEnum.free_talk:
        errors.append(f"Lesson {index}: last task must be free_talk")

    if not 6 <= len(lesson.vocabulary) <= 10:
        errors.append(f"Lesson {index}: vocabulary count must be 6-10 ({len(lesson.vocabulary)})")

    task_orders = [task.order for task in lesson.tasks]
    if task_orders != list(range(len(lesson.tasks))):
        errors.append(f"Lesson {index}: task order must be sequential from 0")

    valid_task_types = set(TaskTypeEnum)
    invalid_task_types = [task.task_type for task in lesson.tasks if task.task_type not in valid_task_types]
    if invalid_task_types:
        errors.append(f"Lesson {index}: invalid task types {invalid_task_types}")

    return errors
```

## STEP 6 — Persist (save_to_db)

```python
async def save_to_db(state: LessonPipelineState) -> LessonPipelineState:
    """Save validated generated lessons to database."""
    validation_errors = state.get("validation_errors") or []
    if validation_errors:
        raise ValueError(f"Generated lessons failed validation: {validation_errors}")

    profile = state.get("profile")
    if profile is None:
        raise ValueError("Profile is required for saving lessons")

    async with get_standalone_db_session() as db:
        lesson_service = LessonService(uow=SqlAlchemyLessonUnitOfWork(session=db))
        saved_lessons = await lesson_service.save_generated_lessons(
            user_id=state["user_id"],
            profile=profile,
            generated_lessons=state.get("generated_lessons") or [],
        )
    state["saved_lesson_ids"] = [lesson.id for lesson in saved_lessons]
    return state
```

## Правила генерации уроков
1. Пользователь должен пройти онбординг чтобы иметь возможность генерировать уроки
2. Через API мы можем генерировать только первые уроки и до 10 уроков наперед от последнего пройденного
3. Когда остается один не пройденный урок, система запускает автоматическую генерацию новых 3 уроков
4. Уроки должны генерироваться в background, чтобы не держать долго http соединение. А получение результата генерации будет происходить через polling статуса генерации
