from backend.presentation.api.schemas import ApiSchema


class RMQMessageDTO(ApiSchema):
    """DTO for publishing message in RabbitMQ."""

    exchange_name: str
    routing_key: str
    message: str
