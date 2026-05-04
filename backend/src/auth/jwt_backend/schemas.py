from pydantic import Field, field_validator

from src.common.schemas import ApiSchema


class AccessTokenSchema(ApiSchema):
    """Access token schema."""

    access: str


class RefreshTokenSchema(ApiSchema):
    """Refresh token schema."""

    refresh: str


class AccessRefreshTokensSchema(AccessTokenSchema, RefreshTokenSchema):
    """Access and refresh token schema."""


class EmailSchema(ApiSchema):
    """Email validation schema.

    Validates and normalizes email addresses.
    """

    email: str = Field(description="The user's email.")

    @field_validator("email")
    @classmethod
    def email_to_lower(cls, value: str) -> str:
        """Convert email to lower case and validate format."""
        normalized_email = value.strip().lower()
        if "@" not in normalized_email or normalized_email.startswith("@") or normalized_email.endswith("@"):
            raise ValueError("Invalid email address.")
        local_part, _, domain_part = normalized_email.partition("@")
        if not local_part or "." not in domain_part:
            raise ValueError("Invalid email address.")
        return normalized_email
