from src.common.errors import AppHTTPException


class InvalidRegistrationDataException(AppHTTPException):
    """400 Bad Request - Invalid registration data.

    Raised when user registration data fails validation.
    """

    code = "invalid_registration_data"
    message = "Invalid registration data."
    status_code = 400
