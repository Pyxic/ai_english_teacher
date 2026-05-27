from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Query
from fastapi.security import HTTPAuthorizationCredentials
from httpx import ASGITransport, AsyncClient
from starlette import status

from src.auth.dependencies import jwt_http_bearer


async def test_unauthorized_error_contract(fastapi_app: FastAPI, client: AsyncClient) -> None:
    """Test 401 unauthorized error response contract."""

    async def protected_route(
        _: HTTPAuthorizationCredentials = Depends(jwt_http_bearer),
    ) -> dict[str, str]:
        return {"status": "ok"}

    fastapi_app.add_api_route(
        "/api/test/protected",
        protected_route,
        methods=["GET"],
        name="test_protected_route",
    )

    response = await client.get(
        "/api/test/protected",
        headers={"Authorization": "Basic token", "X-Request-ID": "req-401"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.headers["X-Request-ID"] == "req-401"
    assert response.json() == {
        "error": {
            "code": "unauthorized",
            "message": "Invalid authentication format.",
        },
        "request_id": "req-401",
    }


async def test_not_found_error_contract(client: AsyncClient) -> None:
    """Test 404 not found error response contract."""
    response = await client.get(
        "/api/does-not-exist",
        headers={"X-Request-ID": "req-404"},
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.headers["X-Request-ID"] == "req-404"
    assert response.json() == {
        "error": {
            "code": "not_found",
            "message": "Resource not found.",
        },
        "request_id": "req-404",
    }


async def test_validation_error_contract(
    fastapi_app: FastAPI,
    client: AsyncClient,
    make_auth_headers: Callable[[dict[str, Any]], dict[str, str]],
) -> None:
    """Test 422 validation error response contract."""

    async def validation_route(limit: Annotated[int, Query(ge=1)]) -> dict[str, int]:
        return {"limit": limit}

    fastapi_app.add_api_route(
        "/api/test/validation",
        validation_route,
        methods=["GET"],
        name="test_validation_route",
    )

    url = fastapi_app.url_path_for("test_validation_route")
    response = await client.get(
        url,
        params={"limit": 0},
        headers=make_auth_headers({"id": 123, "email": "user@example.com"}) | {"X-Request-ID": "req-422"},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert response.headers["X-Request-ID"] == "req-422"
    payload = response.json()
    assert payload["error"]["code"] == "validation_error"
    assert payload["error"]["message"] == "Request validation failed."
    assert payload["request_id"] == "req-422"
    assert payload["error"]["details"] == [
        {
            "location": ["query", "limit"],
            "message": "Input should be greater than or equal to 1",
            "code": "greater_than_equal",
        },
    ]


async def test_internal_server_error_contract(fastapi_app: FastAPI) -> None:
    """Test 500 internal server error response contract."""

    async def boom() -> None:
        raise RuntimeError("sensitive runtime details")

    fastapi_app.add_api_route(
        "/api/test/boom",
        boom,
        methods=["GET"],
        name="test_boom_route",
    )

    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app, raise_app_exceptions=False),
        base_url="http://test",
        timeout=2.0,
    ) as client:
        response = await client.get(
            "/api/test/boom",
            headers={"X-Request-ID": "req-500"},
        )

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.headers["X-Request-ID"] == "req-500"
    assert response.json() == {
        "error": {
            "code": "internal_server_error",
            "message": "Internal server error.",
        },
        "request_id": "req-500",
    }
