from backend.presentation.api.schemas import ApiReadSchema, ApiSchema


class DummyModelDTO(ApiReadSchema):
    """DTO for dummy models."""

    id: int
    name: str


class DummyModelInputDTO(ApiSchema):
    """DTO for creating new dummy model."""

    name: str
