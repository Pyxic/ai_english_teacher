from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import FastAPI, Request, Response

REQUEST_ID_HEADER = "X-Request-ID"


def _resolve_request_id(request: Request) -> str:
    request_id = request.headers.get(REQUEST_ID_HEADER, "").strip()
    if request_id and len(request_id) <= 128:
        return request_id
    return uuid4().hex


def register_request_context_middleware(app: FastAPI) -> None:
    """Register middleware to add request context (request_id) to all requests.

    The middleware extracts or generates a request_id from the X-Request-ID header,
    stores it in request.state, and adds it to all response headers.

    Args:
        app: The FastAPI application instance.
    """

    @app.middleware("http")
    async def add_request_context(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request.state.request_id = _resolve_request_id(request)
        response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = request.state.request_id
        return response
