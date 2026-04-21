from backend.presentation.api.schemas import ApiSchema


class RedisValueDTO(ApiSchema):
    """DTO for redis values."""

    key: str
    value: str | None
