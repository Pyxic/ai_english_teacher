from typing import TypedDict

from src.users.enums import LevelEnum


class GrammarConceptSeed(TypedDict):
    """Seed data for grammar concepts."""

    name: str
    cefr_level: LevelEnum
    description: str


GRAMMAR_CONCEPT_SEEDS: list[GrammarConceptSeed] = [
    {
        "name": "Present Simple",
        "cefr_level": LevelEnum.a1,
        "description": "Basic present tense for routines, facts, and habits.",
    },
    {
        "name": "Present Continuous",
        "cefr_level": LevelEnum.a1,
        "description": "Actions happening now and temporary situations.",
    },
    {
        "name": "Past Simple",
        "cefr_level": LevelEnum.a2,
        "description": "Completed actions and events in the past.",
    },
    {
        "name": "Future with Going To",
        "cefr_level": LevelEnum.a2,
        "description": "Plans, intentions, and predictions based on evidence.",
    },
    {
        "name": "Present Perfect",
        "cefr_level": LevelEnum.b1,
        "description": "Life experience, recent events, and past actions with present relevance.",
    },
    {
        "name": "First Conditional",
        "cefr_level": LevelEnum.b1,
        "description": "Real future conditions and likely results.",
    },
    {
        "name": "Second Conditional",
        "cefr_level": LevelEnum.b1,
        "description": "Hypothetical present or future situations and results.",
    },
    {
        "name": "Passive Voice",
        "cefr_level": LevelEnum.b2,
        "description": "Focus on actions, processes, or results rather than agents.",
    },
    {
        "name": "Reported Speech",
        "cefr_level": LevelEnum.b2,
        "description": "Reporting statements, questions, and requests with tense and pronoun shifts.",
    },
    {
        "name": "Relative Clauses",
        "cefr_level": LevelEnum.b2,
        "description": "Defining and non-defining clauses for adding information about nouns.",
    },
]
