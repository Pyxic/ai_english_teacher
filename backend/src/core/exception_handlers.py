import logging
from collections.abc import Sequence
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException as FastAPIHTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette import status
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.common.errors import ErrorPayload, ErrorResponse, ValidationErrorDetail

logger = logging.getLogger(__name__)


def _get_request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


def _build_response(
    *,
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: object | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorPayload(
            code=code,
            message=message,
            details=details,
        ),
        request_id=_get_request_id(request),
    )
    response_headers = dict(headers or {})
    request_id = _get_request_id(request)
    if request_id is not None:
        response_headers["X-Request-ID"] = request_id
    return JSONResponse(
        status_code=status_code,
        content=body.model_dump(exclude_none=True),
        headers=response_headers or None,
    )


def _normalize_validation_errors(errors: Sequence[dict[str, Any]]) -> list[ValidationErrorDetail]:
    normalized_errors = []
    for error in errors:
        normalized_errors.append(
            ValidationErrorDetail(
                location=list(error.get("loc", [])),
                message=str(error.get("msg", "Invalid value.")),
                code=str(error.get("type", "validation_error")),
            ),
        )
    return normalized_errors


def _map_http_error_code(status_code: int) -> str:
    if status_code == status.HTTP_401_UNAUTHORIZED:
        return "unauthorized"
    if status_code == status.HTTP_403_FORBIDDEN:
        return "forbidden"
    if status_code == status.HTTP_404_NOT_FOUND:
        return "not_found"
    return "http_error"


def _map_http_message(status_code: int, detail: object) -> str:
    if status_code == status.HTTP_401_UNAUTHORIZED:
        return "Authentication failed."
    if status_code == status.HTTP_403_FORBIDDEN:
        return "You do not have permission to perform this action."
    if status_code == status.HTTP_404_NOT_FOUND:
        return "Resource not found."
    if isinstance(detail, str) and detail.strip():
        return detail
    return "Request failed."


def _add_request_id_to_http_exception(
    request: Request,
    exc: FastAPIHTTPException,
) -> JSONResponse:
    """Add request_id to HTTPException responses.

    Including our AppHTTPException subclass. The detail is already a dict
    from our AppHTTPException, but we may need to add request_id.
    """
    detail: object = exc.detail
    request_id = _get_request_id(request)

    # If detail is already a dict with our structure, add request_id if missing
    if isinstance(detail, dict) and "error" in detail:
        if request_id and "request_id" not in detail:
            detail = {**detail, "request_id": request_id}
    else:
        # Convert standard HTTPException to our format
        detail = ErrorResponse(
            error=ErrorPayload(
                code=_map_http_error_code(exc.status_code),
                message=_map_http_message(exc.status_code, exc.detail),
                details=None if isinstance(exc.detail, str) else exc.detail,
            ),
            request_id=request_id,
        ).model_dump(exclude_none=True)

    headers = dict(exc.headers or {})
    if request_id is not None:
        headers["X-Request-ID"] = request_id

    return JSONResponse(
        status_code=exc.status_code,
        content=detail,
        headers=headers or None,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers for the FastAPI application.

    Configures handlers for:
    - FastAPI HTTPException (including custom AppHTTPException)
    - RequestValidationError (Pydantic validation errors)
    - ValidationError (Pydantic model validation)
    - Starlette HTTPException
    - Generic Exception (unexpected errors)

    Args:
        app: The FastAPI application instance.
    """

    @app.exception_handler(FastAPIHTTPException)
    async def handle_http_exception(request: Request, exc: FastAPIHTTPException) -> JSONResponse:
        return _add_request_id_to_http_exception(request, exc)

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = [item.model_dump() for item in _normalize_validation_errors(exc.errors())]
        return _build_response(
            request=request,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="validation_error",
            message="Request validation failed.",
            details=details,
        )

    @app.exception_handler(ValidationError)
    async def handle_pydantic_validation_error(request: Request, exc: ValidationError) -> JSONResponse:
        details = [item.model_dump() for item in _normalize_validation_errors(exc.errors())]  # type: ignore[arg-type]
        return _build_response(
            request=request,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="validation_error",
            message="Request validation failed.",
            details=details,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_starlette_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        details = exc.detail if not isinstance(exc.detail, str) else None
        return _build_response(
            request=request,
            status_code=exc.status_code,
            code=_map_http_error_code(exc.status_code),
            message=_map_http_message(exc.status_code, exc.detail),
            details=details,
            headers=dict(exc.headers) if exc.headers else None,  # type: ignore[arg-type]
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "Unhandled exception request_id=%s method=%s path=%s",
            _get_request_id(request),
            request.method,
            request.url.path,
            exc_info=(type(exc), exc, exc.__traceback__),
        )
        return _build_response(
            request=request,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_server_error",
            message="Internal server error.",
        )
