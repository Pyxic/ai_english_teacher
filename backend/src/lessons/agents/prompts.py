from langchain_core.prompts import ChatPromptTemplate

GAP_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "user",
            """
Analyse this student's profile and recent mistake history.
Return ONLY a JSON object, no markdown.

PROFILE:
{profile_json}

RECENT MISTAKES (last 30):
{mistakes_json}

PAST LESSON TOPICS:
{past_topics}

DETERMINISTIC PRE-ANALYSIS (already computed, use as signal):
{preanalysis_json}

Return:
{{
  "priority_grammar": ["..."],      // top 3 grammar issues to drill
  "priority_vocabulary": ["..."],   // vocabulary themes based on goal + interests
  "fluency_issues": ["..."],        // pausing, filler words patterns
  "known_well": ["..."],            // grammar to skip (from preanalysis + known_grammar)
  "suggested_tone": "encouraging"   // based on level + goal
}}
""",
        )
    ]
)


CURRICULUM_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "user",
            """
Create a curriculum plan for this student.
The number of lessons is defined by LESSON_BATCH_SIZE.
Each lesson must progressively build on previous lessons.
Return ONLY JSON, no markdown.

PROFILE SUMMARY:
- Level: {level} | Goal: {goal} | Interests: {interests}
- Weak areas: {weak_areas}
- Past topics covered: {past_topics}

GAP ANALYSIS:
{gap_json}

Return:
{{
  "progression_note": "...",
  "reinforcement_strategy": "...",
  "lessons": [
    {{
      "order_index": 0,
      "topic": "...",
      "grammar_focus": "...",
      "vocabulary_theme": "...",
      "task_types": ["..."],
      "reinforcement_from": [],
      "difficulty_delta": 0.0
    }}
  ]
}}

RULES:
- Generate exactly {lesson_batch_size} lessons
- Topics must relate to goal ({goal}) and interests ({interests})
- Never repeat topics from past_topics
- Grammar focus must rotate across the batch
- Each lesson progressively increases complexity
- Some vocabulary/items from previous lessons may intentionally reappear for reinforcement
- Reinforcement should feel intentional, not repetitive
""",
        )
    ]
)
