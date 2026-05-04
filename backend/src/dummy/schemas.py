from src.common.schemas import ApiSchema


class DummyModelDTO(ApiSchema):
    """DTO for dummy models."""

    id: int
    name: str


class DummyModelInputDTO(ApiSchema):
    """DTO for creating new dummy model."""

    name: str
