# 📖 Vocabulary Bank — Vocabulary Tracking

# Что это

Словарный банк — это персональный список всех слов, с которыми студент встретился во время уроков. Система знает какое слово студент уже знает, какое учит, а какое забыл — и учитывает это при генерации каждого следующего урока.

---

# Откуда появляются слова

Слова попадают в банк двумя путями:

## Путь 1: из плана урока

При генерации LangGraph пайплайн выбирает 6–10 слов по теме урока. Узел `save_to_db` сохраняет их в `vocabulary` (связанные с lesson_id) и создаёт `user_vocabulary_state` со статусом `new`.

## Путь 2: во время урока

Агент вызывает `note_vocabulary` tool в двух случаях:

1. Студент **успешно использовал** слово из vocabulary_list
2. Студент спросил значение, агент объяснил — фиксирует контакт со словом

---

# Жизненный цикл слова

```
new ──► seen ──► learning ──► known
                             ▲              │
                             └────────────── forgotten
```

| Статус | Триггер | mastery_score |
| --- | --- | --- |
| `new` | Слово добавлено в plan, студент ещё не встретил | 0.0 |
| `seen` | Агент ввёл слово в разговор, студент слышал | 0.0–0.2 |
| `learning` | Студент использовал 1–2 раза правильно | 0.2–0.7 |
| `known` | 3+ правильных употреблений в разных уроках | > 0.7 |
| `forgotten` | Было `known`/`learning`, но 30+ дней без употребления | снижается на 0.2 |

---

---

# Как vocab state влияет на генерацию урока

Узел `analyze_gaps` (LangGraph) читает `user_vocabulary_state` и передаёт в LLM:

---

# VocabService — вся логика в одном месте

---

# API Endpoints

```python
# api/routers/vocabulary.py

GET  /api/v1/vocabulary
     ?status=learning|known|new|forgotten|seen   # фильтр
     ?search=itinerary                            # поиск
     ?limit=50&offset=0                           # пагинация
     -> list[VocabItemResponse]

GET  /api/v1/vocabulary/stats
     -> {
          total: 147,
          by_status: { new:12, seen:23, learning:45, known:60, forgotten:7 }
        }

DELETE /api/v1/vocabulary/{vocab_id}
       -> удаляет слово из банка (по желанию студента)
```

# Фронтенд: страница Vocabulary Bank

```
┌─────────────────────────────────────────────────────┐
│  📖 My Vocabulary      147 words             │
├─────────────────────────────────────────────────────┤
│  Stats: [New 12] [Learning 45] [Known 60] [Forgotten 7]  │
├─────────────────────────────────────────────────────┤
│  Filter: [All] [Learning] [Known] [Forgotten]            │
│  Search: [ itinerary...                           ]     │
├─────────────────────────────────────────────────────┤
│                                                         │
│  itinerary                            [learning] 🟡      │
│  итинерарий (план поездки)                          │
│  «Did you have a tight itinerary or were you more        │
│    spontaneous?»                                         │   │
│                                                         │
│  proficient                              [known] 🟢       │
│  опытный, владеющий                                 │
│  «I’m proficient in Python and distributed systems»     │
│                                                         │
│  departure                          [forgotten] 🔴       │
│  отправление                                          │
│  «The departure was delayed by 2 hours»                 |       │
│                                                         │
└─────────────────────────────────────────────────────┘
```

**Cтатус-цвета:**

| Статус | Цвет | Emoji |
| --- | --- | --- |
| `new` | `--muted` | — |
| `seen` | `--primary-dim` | 🔵 |
| `learning` | `--warning` | 🟡 |
| `known` | `--success` | 🟢 |
| `forgotten` | `--error` | 🔴 |

## MVP

- 5 статусов: new, seen, learning, known, forgotten
- mastery_score через times_seen + times_used_correctly
- note_vocabulary tool в агенте
- Влияние на генерацию: words_to_reinforce в analyze_gaps
- Страница vocabulary bank (список + фильтры)
- API: GET /vocabulary, GET /vocabulary/stats, DELETE