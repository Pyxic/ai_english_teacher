import asyncio

from slugify import slugify

from src.infrastructure.database.model_loader import load_all_models
from src.infrastructure.database.session import get_standalone_db_session
from src.lessons.seed_data import GRAMMAR_CONCEPT_SEEDS
from src.lessons.uow import SqlAlchemyLessonUnitOfWork


async def init_grammar_concepts() -> int:
    """Initialize technical grammar concepts."""
    load_all_models()
    created_count = 0
    async with get_standalone_db_session() as db, SqlAlchemyLessonUnitOfWork(session=db) as uow:
        for concept in GRAMMAR_CONCEPT_SEEDS:
            existing = await uow.grammar_concepts.get_by_slug(slug=slugify(concept["name"]))
            if existing is not None:
                continue
            await uow.grammar_concepts.create(**concept)
            created_count += 1
        await uow.commit()
    return created_count


if __name__ == "__main__":
    asyncio.run(init_grammar_concepts())
