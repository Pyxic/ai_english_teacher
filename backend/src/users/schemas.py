from datetime import datetime

from pydantic import ConfigDict

from src.common.schemas import ApiSchema, EmailSchema


class UserPayload(EmailSchema):
    """User payload schema for JWT tokens.

    Contains user identification data extracted from access/refresh tokens.
    """

    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    id: int


class UserReadDTO(ApiSchema):
    """User read DTO for API responses.

    Contains full user information for read operations.
    """

    id: int
    email: str
    first_name: str
    last_name: str
    created_at: datetime


class UserCreateDTO(EmailSchema):
    """User creation DTO for API requests.

    Contains user data required for registration.
    """

    first_name: str
    last_name: str
    password: str
