import uuid
from collections.abc import Callable
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.users.enums import GoalEnum, LessonDurationEnum, LevelConfidenceEnum, LevelEnum, StudyFrequencyEnum
from src.users.models import StudentProfileModel, UserModel


async def _create_user(dbsession: AsyncSession, email: str | None = None) -> UserModel:
    user = UserModel(
        email=email or f"{uuid.uuid4().hex}@example.com",
        first_name="John",
        last_name="Doe",
        password="hashed-password",  # noqa: S106
    )
    dbsession.add(user)
    await dbsession.flush()
    await dbsession.refresh(user)
    return user


async def _create_profile(dbsession: AsyncSession, user: UserModel) -> StudentProfileModel:
    profile = StudentProfileModel(
        user_id=user.id,
        goal=GoalEnum.conversation,
        study_frequency=StudyFrequencyEnum.thrice,
        level=LevelEnum.b1,
        level_confidence=LevelConfidenceEnum.approx,
        weak_areas=["grammar_tenses", "vocabulary"],
        interests=["tech", "travel"],
        lesson_duration=LessonDurationEnum.standard,
        known_grammar=["present_simple"],
        native_language="uk",
        notes="Initial profile note",
        onboarding_done=True,
    )
    dbsession.add(profile)
    await dbsession.flush()
    await dbsession.refresh(profile)
    return profile


async def test_user_model_persistence(dbsession: AsyncSession) -> None:
    """Test user model persistence and timestamp population."""
    email = f"{uuid.uuid4().hex}@example.com"
    user = UserModel(
        email=email,
        first_name="John",
        last_name="Doe",
        password="hashed-password",  # noqa: S106
    )

    dbsession.add(user)
    await dbsession.flush()
    await dbsession.refresh(user)

    result = await dbsession.execute(select(UserModel).where(UserModel.email == email))
    stored_user = result.scalar_one()

    assert stored_user.id is not None
    assert stored_user.email == email
    assert stored_user.first_name == "John"
    assert stored_user.last_name == "Doe"
    assert stored_user.password == "hashed-password"  # noqa: S105
    assert stored_user.created_at is not None


async def test_get_profile_returns_authenticated_user_profile(
    client: AsyncClient,
    dbsession: AsyncSession,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Test current user profile retrieval."""
    user = await _create_user(dbsession)
    profile = await _create_profile(dbsession, user)

    response = await client.get(
        "/api/users/profile",
        headers=make_auth_headers({"id": user.id, "email": user.email}),
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "id": profile.id,
        "goal": "conversation",
        "level": "b1",
        "level_confidence": "approx",
        "interests": ["tech", "travel"],
        "weak_areas": ["grammar_tenses", "vocabulary"],
        "known_grammar": ["present_simple"],
        "lesson_duration": "30min",
        "study_frequency": "3x_week",
        "native_language": "uk",
        "notes": "Initial profile note",
    }


async def test_get_profile_returns_not_found_when_profile_missing(
    client: AsyncClient,
    dbsession: AsyncSession,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Test missing current user profile returns not found."""
    user = await _create_user(dbsession)

    response = await client.get(
        "/api/users/profile",
        headers=make_auth_headers({"id": user.id, "email": user.email}),
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json()["error"]["code"] == "not_found"
    assert response.json()["error"]["message"] == "Profile not found."


async def test_patch_profile_updates_submitted_fields_and_preserves_omitted_fields(
    client: AsyncClient,
    dbsession: AsyncSession,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Test partial profile updates preserve omitted fields."""
    user = await _create_user(dbsession)
    profile = await _create_profile(dbsession, user)

    response = await client.patch(
        "/api/users/profile",
        json={
            "goal": "career",
            "interests": ["business", "science"],
            "notes": "Updated note",
        },
        headers=make_auth_headers({"id": user.id, "email": user.email}),
    )
    await dbsession.refresh(profile)

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["goal"] == "career"
    assert response.json()["interests"] == ["business", "science"]
    assert response.json()["notes"] == "Updated note"
    assert response.json()["level"] == "b1"
    assert response.json()["weak_areas"] == ["grammar_tenses", "vocabulary"]
    assert profile.goal == GoalEnum.career
    assert profile.level == LevelEnum.b1


async def test_patch_profile_rejects_invalid_values_without_persisting(
    client: AsyncClient,
    dbsession: AsyncSession,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Test invalid profile updates are rejected."""
    user = await _create_user(dbsession)
    profile = await _create_profile(dbsession, user)

    response = await client.patch(
        "/api/users/profile",
        json={"interests": []},
        headers=make_auth_headers({"id": user.id, "email": user.email}),
    )
    await dbsession.refresh(profile)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert profile.interests == ["tech", "travel"]


async def test_patch_profile_rejects_service_managed_fields_and_scopes_to_current_user(
    client: AsyncClient,
    dbsession: AsyncSession,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Test service-managed fields are rejected and updates are current-user scoped."""
    user = await _create_user(dbsession)
    profile = await _create_profile(dbsession, user)
    other_user = await _create_user(dbsession)
    other_profile = await _create_profile(dbsession, other_user)

    service_field_response = await client.patch(
        "/api/users/profile",
        json={"id": other_profile.id, "goal": "travel"},
        headers=make_auth_headers({"id": user.id, "email": user.email}),
    )

    scoped_response = await client.patch(
        "/api/users/profile",
        json={"goal": "exam"},
        headers=make_auth_headers({"id": other_user.id, "email": other_user.email}),
    )
    await dbsession.refresh(profile)
    await dbsession.refresh(other_profile)

    assert service_field_response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert scoped_response.status_code == status.HTTP_200_OK
    assert profile.goal == GoalEnum.conversation
    assert other_profile.goal == GoalEnum.exam
    assert other_profile.id != profile.id


async def test_profile_endpoints_require_authentication(client: AsyncClient) -> None:
    """Test profile endpoints require authentication."""
    get_response = await client.get("/api/users/profile")
    patch_response = await client.patch("/api/users/profile", json={"goal": "travel"})

    assert get_response.status_code == status.HTTP_401_UNAUTHORIZED
    assert patch_response.status_code == status.HTTP_401_UNAUTHORIZED
