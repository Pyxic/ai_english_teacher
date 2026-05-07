from src.common.errors import AppHTTPException


class OnboardingAlreadyCompletedException(AppHTTPException):
    """Exception raised when onboarding is already completed."""

    code = "onboarding_already_completed"
    message = "Onboarding already completed."
    status_code = 400
