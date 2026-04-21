from backend.presentation.api.schemas import ApiSchema


class Message(ApiSchema):
    """Simple message model."""

    message: str
