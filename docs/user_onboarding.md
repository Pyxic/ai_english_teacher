# Overview

Onboarding — первое взаимодействие пользователя с продуктом. Цель: за 2–3 минуты получить достаточно данных для генерации первого урока. Никакого теста на 40 вопросов. Никакого регистрационного бюрократизма.

Пайплайн состоит из двух версий:

- **MVP** — статическая форма с checkboxes и textarea, без голоса
- **V2** — живой 3-минутный голосовой разговор с агентом

# Архитектура пайплайна

```
[Регистрация]
     ↓
[Шаг 1: Базовая инфо]  ← имя, цель, интересы
     ↓
[Шаг 2: Самооценка уровня]  ← A1–C1 + описание
     ↓
[Шаг 3: Грамматика + словарь]  ← checkboxes по темам
     ↓
[Шаг 4: Слабые стороны]  ← что хочет прокачать
     ↓
[Сохранение профиля в БД]
     ↓
[LLM генерирует lesson_plan для первого урока]
     ↓
[Dashboard — «Start your first lesson»]
```

---

# Данные которые мы собираем

| Поле | Тип | Обязательно | Где используется |
| --- | --- | --- | --- |
| `name` | string | ✅ | Обращение агента |
| `goal` | enum | ✅ | System prompt, тематика уроков |
| `level_self` | enum A1–C1 | ✅ | Стартовый уровень |
| `level_confidence` | enum | ✅ | Калибровка агрессивности урока |
| `interests` | string[] | ✅ | Темы разговоров |
| `weak_areas` | string[] | ✅ | Фокус grammar drill |
| `known_grammar` | string[] | ❌ | Что пропускать в объяснениях |
| `study_frequency` | enum | ✅ | Напоминания, streak-логика |
| `lesson_duration` | enum | ✅ | Длина генерируемого плана |
| `native_language` | enum | ❌ | Языковая интерференция (ошибки типичные для RU) |
| `notes` | textarea | ❌ | Свободный ввод — любой контекст |

---

# Все options для каждого поля

## goal — Цель обучения

| Value | Label | Пример урока |
| --- | --- | --- |
| `business` | 💼 Business English | Переговоры, email, презентации |
| `travel` | ✈️ Travel & Lifestyle | Отель, аэропорт, туристический small talk |
| `exam` | 🎓 Exam Preparation | IELTS, TOEFL, Cambridge |
| `conversation` | 💬 General Conversation | Повседневный small talk |
| `relocation` | 🏠 Relocation / Expat life | Аренда жилья, банк, документы |
| `career` | 🚀 Career & Interview | Job interview, LinkedIn, networking |

## level_self — Самооценка уровня

| Value | Label | Описание для пользователя |
| --- | --- | --- |
| `a1` | A1 — Beginner | Знаю только базовые слова, практически не говорю |
| `a2` | A2 — Elementary | Понимаю простые фразы, говорю с паузами |
| `b1` | B1 — Intermediate | Могу объяснить большинство ситуаций, но делаю ошибки |
| `b2` | B2 — Upper-Intermediate | Говорю свободно, иногда запинаюсь на сложных темах |
| `c1` | C1 — Advanced | Говорю почти без усилий, хочу убрать акцент и ошибки |

## level_confidence — Уверенность в своей оценке

| Value | Label |
| --- | --- |
| `sure` | Я точно знаю свой уровень |
| `approx` | Примерно, могу ошибаться |
| `no_idea` | Понятия не имею, определите сами |

> **Логика:** если `no_idea` → агент в первом уроке задаёт calibration questions и обновляет `level_self`
> 

## interests — Интересы (multi-select)

| Value | Label |
| --- | --- |
| `tech` | 💻 Technology & Startups |
| `travel` | ✈️ Travel |
| `sport` | ⚽ Sports |
| `film` | 🎬 Movies & Series |
| `music` | 🎵 Music |
| `business` | 📈 Business & Finance |
| `science` | 🔬 Science |
| `food` | 🍜 Food & Cooking |
| `art` | 🎨 Art & Culture |
| `news` | 📰 Current Events |

## weak_areas — Слабые стороны (multi-select)

| Value | Label | Что делает агент |
| --- | --- | --- |
| `grammar_tenses` | Времена глаголов | Drill на Present Perfect, Past Simple и т.д. |
| `grammar_articles` | Артикли a/the/- | Мониторинг и коррекция |
| `grammar_prepositions` | Предлоги | Целевые упражнения |
| `grammar_conditionals` | Условные предложения | If-clauses в разговоре |
| `vocabulary` | Маленький словарный запас | Активное введение новых слов |
| `pronunciation` | Произношение | Фонетический фидбек (V2) |
| `fluency` | Беглость / паузы | Упражнения на скорость речи |
| `listening` | Понимание на слух | Агент варьирует темп и акцент |
| `writing` | Грамматика письменная | (не для MVP voice) |

## known_grammar — Что уже знаю (multi-select)

| Value | Label |
| --- | --- |
| `present_simple` | Present Simple |
| `present_continuous` | Present Continuous |
| `past_simple` | Past Simple |
| `present_perfect` | Present Perfect |
| `future` | Future (will / going to) |
| `conditionals_1` | First Conditional |
| `conditionals_2` | Second Conditional |
| `passive` | Passive Voice |
| `reported` | Reported Speech |
| `modal_verbs` | Modal Verbs (can, must, should…) |

## study_frequency — Как часто хочет заниматься

| Value | Label |
| --- | --- |
| `daily` | Каждый день |
| `3x_week` | 3 раза в неделю |
| `1x_week` | Раз в неделю |
| `whenever` | Когда получается |

## lesson_duration — Длина урока

| Value | Label | Кол-во задач в плане |
| --- | --- | --- |
| `15min` | 15 минут — быстрый урок | 2 задачи |
| `30min` | 30 минут — стандарт | 4 задачи |
| `45min` | 45 минут — углублённый | 5–6 задач |

## native_language — Родной язык

| Value | Типичные ошибки носителя |
| --- | --- |
| `ru` | Артикли, порядок слов, предлоги |
| `uk` | Похоже на ru |
| `de` | Порядок слов, Denglish |
| `fr` | Liaison переносится в EN |
| `other` | Без специфической логики |

---

# MVP: Форма онбординга (шаги)

> Реализация: multi-step form, без голоса, без API-запросов к LLM во время заполнения.
> 

> Сохранение в PostgreSQL `profiles` после последнего шага.

После регистрации или авторизации если пользователь не проходил онбординг то сразу редиректим его на него.

После онбординга переводим на страницу с уроками где будет кнопка сгенерировать