from config.settings import settings
from src.auth.jwt_backend.base import JWTBackend

jwt_backend = JWTBackend(
    access_expiration=settings.jwt_access_expiration,
    refresh_expiration=settings.jwt_refresh_expiration,
    jwt_secret=settings.jwt_secret,
    jwt_algorithm=settings.jwt_algorithm,
)


def get_jwt_backend() -> JWTBackend:
    """Get JWT backend instance.

    Returns:
        Configured JWT backend singleton.
    """
    return jwt_backend
