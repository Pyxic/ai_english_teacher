from src.common.schemas import ApiSchema


class Message(ApiSchema):
    """Simple message model."""

    message: str
