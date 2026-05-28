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
- reinforcement_from must contain previous lesson order_index values only
- Reinforcement should feel intentional, not repetitive
""",
        )
    ]
)


LESSON_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "user",
            """
Generate a detailed lesson plan for lesson {lesson_num} of {lesson_batch_size}.
Return ONLY JSON, no markdown.

STUDENT:
- Level: {level} | Goal: {goal} | Duration: {duration} seconds
- Tone: {tone} | Native language: {native_lang}

THIS LESSON (from curriculum):
{lesson_summary}

PREVIOUS LESSON CONTEXT (if any):
{prev_context}

SKIP THESE GRAMMAR TOPICS (student knows them):
{skip_grammar}

Return:
{{
  "topic": "...",
  "duration": {duration},
  "objectives": ["...", "..."],
  "grammar_focus": "...",
  "agent_tone": "{tone}",
  "skip_grammar": [...],
  "vocabulary": [
    {{"word": "...", "translation": "...", "example": "..."}}
  ],
  "tasks": [
    {{
      "order": 0,
      "task_type": "speaking_warmup",
      "title": "...",
      "description": "...",
      "duration": 300,
      "agent_openers": ["...", "..."]
    }}
  ]
}}

TASK RULES:
- First task MUST be speaking_warmup (180-300 seconds)
- Last task MUST be free_talk (300 seconds)
- Total task duration MUST equal duration exactly
- Include 6-10 vocabulary words
- Grammar drill task must target grammar_focus and its description MUST include:
  teaching_point: exact sub-rule to teach;
  form: target pattern;
  example: one model sentence connected to the topic;
  common_error: likely mistake for this student;
  controlled_prompts: 2-3 short oral prompts with sentence frames;
  personalized_prompt: 1 realistic speaking prompt.
- Grammar drill should teach the rule first, then move from controlled practice
  to personalized speaking practice.
- The "task_type" field MUST be exactly one of:
  - "speaking_warmup"
  - "grammar_drill"
  - "vocabulary"
  - "free_talk"
- Do NOT invent task type names such as matching, role-play, gap fill, email drafting, or oral presentation.
- Put those activity details in "title" or "description", not in "task_type".
""",
        )
    ]
)
