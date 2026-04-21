from pydantic import BaseModel, ConfigDict


class ApiSchema(BaseModel):
    """Base schema for all API DTOs."""

    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        str_strip_whitespace=True,
    )


class ApiReadSchema(ApiSchema):
    """Base schema for DTOs returned from ORM/domain entities."""

    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        str_strip_whitespace=True,
        from_attributes=True,
    )
