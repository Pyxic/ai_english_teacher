from collections.abc import Callable
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.lessons.enums import UserVocabularyStatusEnum
from src.lessons.models import UserVocabularyModel, VocabularyModel
from src.lessons.services import VocabularyBankService
from src.lessons.uow import SqlAlchemyLessonUnitOfWork
from src.users.enums import LevelEnum
from src.users.models import UserModel

pytestmark = pytest.mark.anyio


async def _create_user(dbsession: AsyncSession, *, email: str) -> UserModel:
    user = UserModel(
        email=email,
        first_name="Vocabulary",
        last_name="Student",
        password="hashed-password",  # noqa: S106
    )
    dbsession.add(user)
    await dbsession.flush()
    return user


async def _add_user_vocabulary(
    dbsession: AsyncSession,
    *,
    user_id: int,
    word: str,
    translation: str,
    status: UserVocabularyStatusEnum = UserVocabularyStatusEnum.new,
    lemma: str | None = None,
    topic_tags: list[str] | None = None,
    examples: list[str] | None = None,
) -> UserVocabularyModel:
    vocabulary = VocabularyModel(
        word=word,
        lemma=lemma or word.lower(),
        translation=translation,
        cerf_level=LevelEnum.a2,
        topic_tags=topic_tags or ["travel"],
        examples=examples or [f"Example with {word}."],
    )
    dbsession.add(vocabulary)
    await dbsession.flush()
    user_vocabulary = UserVocabularyModel(
        user_id=user_id,
        vocabulary_id=vocabulary.id,
        status=status,
    )
    dbsession.add(user_vocabulary)
    await dbsession.flush()
    return user_vocabulary


async def test_vocabulary_bank_lists_only_user_entries_with_details(dbsession: AsyncSession) -> None:
    """User vocabulary bank lists only user entries with details."""
    owner = await _create_user(dbsession, email="vocab-owner@example.com")
    other = await _create_user(dbsession, email="vocab-other@example.com")
    owner_entry = await _add_user_vocabulary(
        dbsession,
        user_id=owner.id,
        word="itinerary",
        translation="маршрут",
        status=UserVocabularyStatusEnum.learning,
        examples=["Our itinerary is flexible."],
    )
    await _add_user_vocabulary(
        dbsession,
        user_id=other.id,
        word="departure",
        translation="відправлення",
        status=UserVocabularyStatusEnum.known,
    )
    service = VocabularyBankService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))

    result = await service.list_user_vocabulary(user_id=owner.id)

    assert result.total == 1
    assert len(result.items) == 1
    item = result.items[0]
    assert item.id == owner_entry.id
    assert item.vocabulary_id == owner_entry.vocabulary_id
    assert item.word == "itinerary"
    assert item.translation == "маршрут"
    assert item.status == UserVocabularyStatusEnum.learning
    assert item.cefr_level == LevelEnum.a2
    assert item.topic_tags == ["travel"]
    assert item.examples == ["Our itinerary is flexible."]


async def test_vocabulary_bank_filters_searches_and_paginates(dbsession: AsyncSession) -> None:
    """User vocabulary bank filters, searches and paginates."""
    user = await _create_user(dbsession, email="vocab-filter@example.com")
    await _add_user_vocabulary(
        dbsession,
        user_id=user.id,
        word="Hotel",
        translation="готель",
        status=UserVocabularyStatusEnum.learning,
    )
    await _add_user_vocabulary(
        dbsession,
        user_id=user.id,
        word="journey",
        translation="подорож",
        status=UserVocabularyStatusEnum.learning,
    )
    await _add_user_vocabulary(
        dbsession,
        user_id=user.id,
        word="arrival",
        translation="прибуття",
        status=UserVocabularyStatusEnum.known,
    )
    service = VocabularyBankService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))

    filtered = await service.list_user_vocabulary(user_id=user.id, status=UserVocabularyStatusEnum.learning)
    searched = await service.list_user_vocabulary(user_id=user.id, search="HOT")
    combined = await service.list_user_vocabulary(
        user_id=user.id,
        status=UserVocabularyStatusEnum.learning,
        search="подор",
    )
    paginated = await service.list_user_vocabulary(user_id=user.id, limit=1, offset=1)

    assert filtered.total == 2
    assert {item.word for item in filtered.items} == {"Hotel", "journey"}
    assert searched.total == 1
    assert searched.items[0].word == "Hotel"
    assert combined.total == 1
    assert combined.items[0].word == "journey"
    assert paginated.total == 3
    assert paginated.limit == 1
    assert paginated.offset == 1
    assert len(paginated.items) == 1


async def test_vocabulary_bank_stats_include_zero_counts_and_scope_to_user(dbsession: AsyncSession) -> None:
    """User vocabulary bank stats include zero counts and scope to user."""
    owner = await _create_user(dbsession, email="vocab-stats@example.com")
    other = await _create_user(dbsession, email="vocab-stats-other@example.com")
    await _add_user_vocabulary(dbsession, user_id=owner.id, word="ticket", translation="квиток")
    await _add_user_vocabulary(
        dbsession,
        user_id=owner.id,
        word="boarding",
        translation="посадка",
        status=UserVocabularyStatusEnum.known,
    )
    await _add_user_vocabulary(
        dbsession,
        user_id=other.id,
        word="foreign",
        translation="чужий",
        status=UserVocabularyStatusEnum.forgotten,
    )
    service = VocabularyBankService(uow=SqlAlchemyLessonUnitOfWork(session=dbsession))

    result = await service.get_user_vocabulary_stats(user_id=owner.id)

    assert result.total == 2
    assert result.by_status == {
        "new": 1,
        "learning": 0,
        "known": 1,
        "forgotten": 0,
    }


async def test_vocabulary_bank_router_requires_authentication(client: AsyncClient) -> None:
    """User vocabulary bank router requires authentication."""
    response = await client.get("/api/vocabulary")

    assert response.status_code == 401


async def test_vocabulary_bank_router_returns_list_and_stats(
    client: AsyncClient,
    dbsession: AsyncSession,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """User vocabulary bank router returns list and stats."""
    user = await _create_user(dbsession, email="vocab-router@example.com")
    await _add_user_vocabulary(
        dbsession,
        user_id=user.id,
        word="proficient",
        translation="досвідчений",
        status=UserVocabularyStatusEnum.known,
    )
    await dbsession.commit()
    headers = make_auth_headers({"id": user.id, "email": user.email})

    list_response = await client.get("/api/vocabulary", params={"status": "known", "search": "prof"}, headers=headers)
    stats_response = await client.get("/api/vocabulary/stats", headers=headers)

    assert list_response.status_code == 200
    list_payload = list_response.json()
    assert list_payload["total"] == 1
    assert list_payload["limit"] == 50
    assert list_payload["offset"] == 0
    assert list_payload["items"][0]["word"] == "proficient"
    assert list_payload["items"][0]["status"] == "known"

    assert stats_response.status_code == 200
    assert stats_response.json()["by_status"] == {
        "new": 0,
        "learning": 0,
        "known": 1,
        "forgotten": 0,
    }
