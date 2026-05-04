from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict
from starlette import status


class ValidationErrorDetail(BaseModel):
    """Detail of a validation error.

    Contains location, message, and code for a single validation error.
    """

    model_config = ConfigDict(
        extra="forbid",
    )

    location: list[str | int]
    message: str
    code: str


class ErrorPayload(BaseModel):
    """Error payload in API responses.

    Contains error code, message, and optional details.
    """

    model_config = ConfigDict(
        extra="forbid",
    )

    code: str
    message: str
    details: object | None = None


class ErrorResponse(BaseModel):
    """Standard error response format.

    Contains error payload and optional request_id for tracing.
    """

    model_config = ConfigDict(
        extra="forbid",
    )

    error: ErrorPayload
    request_id: str | None = None


class AppHTTPException(HTTPException):
    """
    Base HTTP exception with structured error response.

    The detail field contains a dict with 'error' (code, message, details)
    and optional 'request_id'. FastAPI converts this to JSON response.
    """

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    code: str = "internal_server_error"
    message: str = "Internal server error."

    def __init__(
        self,
        message: str | None = None,
        details: object | None = None,
        headers: dict[str, str] | None = None,
        request_id: str | None = None,
    ) -> None:
        self.code = getattr(self, "code", self.__class__.code)
        self.message = message or getattr(self, "message", self.__class__.message)  # type: ignore[assignment]
        self.details = details

        error_payload = ErrorPayload(
            code=self.code,
            message=self.message,
            details=details,
        )
        error_response = ErrorResponse(
            error=error_payload,
            request_id=request_id,
        )

        super().__init__(
            status_code=getattr(self, "status_code", self.__class__.status_code),
            detail=error_response.model_dump(exclude_none=True),
            headers=headers,
        )

    @classmethod
    def example(cls) -> dict[int, dict[str, Any]]:
        """
        Generate OpenAPI response example for this exception.

        Usage:
            @app.get("/items/{id}", responses=NotFoundException.example())
            async def get_item(id: int): ...
        """
        status_code = getattr(cls, "status_code", status.HTTP_500_INTERNAL_SERVER_ERROR)
        code = getattr(cls, "code", "error")
        message = getattr(cls, "message", "Error message.")

        error_response = ErrorResponse(
            error=ErrorPayload(
                code=code,
                message=message,
                details=None,
            ),
        )

        return {
            status_code: {
                "model": ErrorResponse,
                "description": message,
                "content": {
                    "application/json": {
                        "example": error_response.model_dump(exclude_none=True),
                    },
                },
            },
        }


class UnauthorizedException(AppHTTPException):
    """401 Unauthorized - Authentication required."""

    status_code = status.HTTP_401_UNAUTHORIZED
    code = "unauthorized"
    message = "Authentication credentials were not provided."

    def __init__(
        self,
        message: str | None = None,
        details: object | None = None,
        request_id: str | None = None,
    ) -> None:
        super().__init__(
            message=message,
            details=details,
            headers={"WWW-Authenticate": "Bearer"},
            request_id=request_id,
        )


class InvalidCredentialsException(AppHTTPException):
    """401 Unauthorized - Invalid credentials."""

    status_code = status.HTTP_401_UNAUTHORIZED
    code = "invalid_credentials"
    message = "Invalid authentication credentials."

    def __init__(
        self,
        message: str | None = None,
        details: object | None = None,
        request_id: str | None = None,
    ) -> None:
        super().__init__(
            message=message,
            details=details,
            headers={"WWW-Authenticate": "Bearer"},
            request_id=request_id,
        )


class ForbiddenException(AppHTTPException):
    """403 Forbidden - Access denied."""

    status_code = status.HTTP_403_FORBIDDEN
    code = "forbidden"
    message = "You do not have permission to perform this action."


class NotFoundException(AppHTTPException):
    """404 Not Found - Resource not found."""

    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"
    message = "Resource not found."
