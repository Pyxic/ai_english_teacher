from collections.abc import Callable
from typing import Any

from fastapi import Depends, FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.auth.dependencies import AuthenticatedUser, get_current_user, get_current_user_payload, get_user_payload
from src.auth.password_helper import password_helper
from src.users.models import UserModel
from src.users.schemas import UserPayload


async def test_get_current_user_payload_dependency(
    fastapi_app: FastAPI,
    client: AsyncClient,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Test get_current_user_payload dependency resolves user from access token."""

    async def current_payload_route(
        payload: UserPayload = Depends(get_current_user_payload),
    ) -> dict[str, str | int]:
        return {"id": payload.id, "email": str(payload.email)}

    fastapi_app.add_api_route(
        "/api/test/auth/payload",
        current_payload_route,
        methods=["GET"],
        name="test_current_user_payload_route",
    )

    response = await client.get(
        "/api/test/auth/payload",
        headers=make_auth_headers({"id": 123, "email": "USER@Example.COM"}),
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "id": 123,
        "email": "user@example.com",
    }


async def test_get_current_user_payload_dependency_exposes_bearer_security_in_openapi(
    fastapi_app: FastAPI,
) -> None:
    """Test protected route exposes bearer auth scheme in OpenAPI."""

    async def current_payload_route(
        payload: UserPayload = Depends(get_current_user_payload),
    ) -> dict[str, str | int]:
        return {"id": payload.id, "email": str(payload.email)}

    fastapi_app.add_api_route(
        "/api/test/auth/payload-openapi",
        current_payload_route,
        methods=["GET"],
        name="test_current_user_payload_openapi_route",
    )

    openapi_schema = fastapi_app.openapi()

    assert "securitySchemes" in openapi_schema["components"]
    assert "JwtHTTPBearer" in openapi_schema["components"]["securitySchemes"]
    assert openapi_schema["components"]["securitySchemes"]["JwtHTTPBearer"] == {
        "type": "http",
        "scheme": "bearer",
    }
    assert openapi_schema["paths"]["/api/test/auth/payload-openapi"]["get"]["security"] == [
        {"JwtHTTPBearer": []},
    ]


async def test_get_user_payload_legacy_dependency(
    fastapi_app: FastAPI,
    client: AsyncClient,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Test legacy get_user_payload dependency resolves user from access token."""

    async def user_payload_route(
        payload: UserPayload = Depends(get_user_payload),
    ) -> dict[str, str | int]:
        return {"id": payload.id, "email": str(payload.email)}

    fastapi_app.add_api_route(
        "/api/test/auth/payload-legacy",
        user_payload_route,
        methods=["GET"],
        name="test_user_payload_legacy_route",
    )

    response = await client.get(
        "/api/test/auth/payload-legacy",
        headers=make_auth_headers({"id": 456, "email": "LEGACY@Example.COM"}),
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "id": 456,
        "email": "legacy@example.com",
    }


async def test_get_current_user_dependency(
    fastapi_app: FastAPI,
    client: AsyncClient,
    dbsession: AsyncSession,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Test get_current_user dependency resolves authenticated user from access token."""
    user = UserModel(
        email="auth-user@example.com",
        first_name="Auth",
        last_name="User",
        password="hashed-password",  # noqa: S106
    )
    dbsession.add(user)
    await dbsession.flush()
    await dbsession.refresh(user)

    async def current_user_route(
        current_user: UserModel = Depends(get_current_user),
    ) -> dict[str, str | int]:
        return {
            "id": current_user.id,
            "email": current_user.email,
        }

    fastapi_app.add_api_route(
        "/api/test/auth/user",
        current_user_route,
        methods=["GET"],
        name="test_current_user_route",
    )

    response = await client.get(
        "/api/test/auth/user",
        headers=make_auth_headers({"id": user.id, "email": user.email}) | {"X-Request-ID": "req-auth-user"},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.headers["X-Request-ID"] == "req-auth-user"
    assert response.json() == {
        "id": user.id,
        "email": user.email,
    }


async def test_authenticated_user_class_dependency(
    fastapi_app: FastAPI,
    client: AsyncClient,
    dbsession: AsyncSession,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Test AuthenticatedUser class dependency resolves authenticated user from access token."""
    user = UserModel(
        email="class-auth-user@example.com",
        first_name="Class",
        last_name="Auth",
        password="hashed-password",  # noqa: S106
    )
    dbsession.add(user)
    await dbsession.flush()
    await dbsession.refresh(user)

    async def authenticated_user_route(
        current_user: UserModel = Depends(AuthenticatedUser()),
    ) -> dict[str, str | int]:
        return {
            "id": current_user.id,
            "email": current_user.email,
        }

    fastapi_app.add_api_route(
        "/api/test/auth/user-class",
        authenticated_user_route,
        methods=["GET"],
        name="test_authenticated_user_route",
    )

    response = await client.get(
        "/api/test/auth/user-class",
        headers=make_auth_headers({"id": user.id, "email": user.email}),
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "id": user.id,
        "email": user.email,
    }


async def test_refresh_token_is_rejected_by_access_user_payload_dependency(
    fastapi_app: FastAPI,
    client: AsyncClient,
    make_refresh_token: Callable[[dict[str, Any]], str],
) -> None:
    """Test that refresh token is rejected by access token dependency."""

    async def current_payload_route(
        payload: UserPayload = Depends(get_current_user_payload),
    ) -> dict[str, str | int]:
        return {"id": payload.id, "email": str(payload.email)}

    fastapi_app.add_api_route(
        "/api/test/auth/payload-refresh",
        current_payload_route,
        methods=["GET"],
        name="test_current_user_payload_refresh_route",
    )

    response = await client.get(
        "/api/test/auth/payload-refresh",
        headers={
            "Authorization": f"Bearer {make_refresh_token({'id': 123, 'email': 'user@example.com'})}",
            "X-Request-ID": "req-invalid-token",
        },
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.headers["X-Request-ID"] == "req-invalid-token"
    assert response.json() == {
        "error": {
            "code": "invalid_credentials",
            "message": "Invalid token type.",
        },
        "request_id": "req-invalid-token",
    }


async def test_login_sets_refresh_token_cookie(
    client: AsyncClient,
    dbsession: AsyncSession,
) -> None:
    """Test that login endpoint sets refresh token as HttpOnly cookie."""
    password = "Password123"  # noqa: S105
    user = UserModel(
        email="login-user@example.com",
        first_name="Login",
        last_name="User",
        password=password_helper.hash(password),
    )
    dbsession.add(user)
    await dbsession.flush()
    await dbsession.refresh(user)

    response = await client.post(
        "/api/auth/login/",
        json={"email": user.email, "password": password},
    )

    assert response.status_code == status.HTTP_200_OK
    assert "access" in response.json()
    assert "refresh" not in response.json()
    assert response.cookies.get("refresh_token") is not None
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "refresh_token=" in response.headers["set-cookie"]


async def test_refresh_endpoint_uses_refresh_token_cookie(
    client: AsyncClient,
    dbsession: AsyncSession,
) -> None:
    """Test that refresh endpoint uses refresh token from cookie."""
    password = "Password123"  # noqa: S105
    user = UserModel(
        email="refresh-user@example.com",
        first_name="Refresh",
        last_name="User",
        password=password_helper.hash(password),
    )
    dbsession.add(user)
    await dbsession.flush()
    await dbsession.refresh(user)

    login_response = await client.post(
        "/api/auth/login/",
        json={"email": user.email, "password": password},
    )

    refresh_token = login_response.cookies.get("refresh_token")
    assert refresh_token is not None

    response = await client.post(
        "/api/auth/refresh/",
        cookies={"refresh_token": refresh_token},
    )

    assert login_response.status_code == status.HTTP_200_OK
    assert response.status_code == status.HTTP_200_OK
    assert "access" in response.json()
    assert "refresh" not in response.json()
    assert response.cookies.get("refresh_token") is not None


async def test_me_endpoint_returns_authenticated_user(
    client: AsyncClient,
    dbsession: AsyncSession,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Test that auth me endpoint returns current authenticated user."""
    user = UserModel(
        email="me-user@example.com",
        first_name="Me",
        last_name="User",
        password="hashed-password",  # noqa: S106
    )
    dbsession.add(user)
    await dbsession.flush()
    await dbsession.refresh(user)

    response = await client.get(
        "/api/auth/me/",
        headers=make_auth_headers({"id": user.id, "email": user.email}) | {"X-Request-ID": "req-auth-me"},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.headers["X-Request-ID"] == "req-auth-me"
    assert response.json()["id"] == user.id
    assert response.json()["email"] == user.email
    assert response.json()["first_name"] == user.first_name
    assert response.json()["last_name"] == user.last_name
    assert response.json()["created_at"]


async def test_logout_clears_refresh_token_cookie(
    client: AsyncClient,
    dbsession: AsyncSession,
) -> None:
    """Test that logout endpoint clears refresh token cookie."""
    password = "Password123"  # noqa: S105
    user = UserModel(
        email="logout-user@example.com",
        first_name="Logout",
        last_name="User",
        password=password_helper.hash(password),
    )
    dbsession.add(user)
    await dbsession.flush()
    await dbsession.refresh(user)

    login_response = await client.post(
        "/api/auth/login/",
        json={"email": user.email, "password": password},
    )

    refresh_token = login_response.cookies.get("refresh_token")
    assert refresh_token is not None

    response = await client.post(
        "/api/auth/logout/",
        cookies={"refresh_token": refresh_token},
    )

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert "refresh_token=" in response.headers["set-cookie"]
    assert "Max-Age=0" in response.headers["set-cookie"]
