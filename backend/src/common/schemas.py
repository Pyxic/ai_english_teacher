from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ApiSchema(BaseModel):
    """Base schema for all API DTOs."""

    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        str_strip_whitespace=True,
        from_attributes=True,
    )


class EmailSchema(ApiSchema):
    """Email validation schema.

    Validates email addresses and normalizes to lowercase.
    """

    email: EmailStr = Field(description="The user's email.")

    @field_validator("email")
    @classmethod
    def email_to_lower(cls, v: EmailStr) -> EmailStr:
        """Convert email to lower case."""
        return v.lower()
