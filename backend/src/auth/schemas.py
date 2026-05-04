from src.common.schemas import ApiSchema, EmailSchema


class RegistrationResponseDTO(ApiSchema):
    """Registration response DTO.

    Contains success message after user registration.
    """

    message: str = "Success"


class UserLoginDTO(EmailSchema):
    """User login DTO for authentication requests.

    Contains email and password for login.
    """

    password: str
