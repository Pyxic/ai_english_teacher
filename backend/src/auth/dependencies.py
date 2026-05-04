from fastapi import Depends, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.security.utils import get_authorization_scheme_param

from src.auth.jwt_backend.base import JWTBackend
from src.auth.jwt_backend.dependencies import get_jwt_backend
from src.auth.services import AuthService
from src.common.errors import InvalidCredentialsException, UnauthorizedException
from src.users.dependencies import get_user_service, get_user_uow
from src.users.models import UserModel
from src.users.schemas import UserPayload
from src.users.services import UserService
from src.users.uow import UserUnitOfWork


class JwtHTTPBearer(HTTPBearer):
    """Custom HTTP Bearer security scheme for JWT tokens.

    Extends FastAPI's HTTPBearer to use custom UnauthorizedException.
    """

    async def __call__(
        self,
        request: Request,
    ) -> HTTPAuthorizationCredentials | None:
        """Extract and validate JWT token from Authorization header."""
        authorization: str | None = request.headers.get("Authorization")
        scheme, credentials = get_authorization_scheme_param(authorization)
        if not (authorization and scheme and credentials):
            if self.auto_error:
                raise UnauthorizedException
            return None
        if scheme.lower() != "bearer":
            if self.auto_error:
                raise UnauthorizedException(message="Invalid authentication format.")
            return None
        return HTTPAuthorizationCredentials(scheme=scheme, credentials=credentials)


jwt_http_bearer = JwtHTTPBearer()


def get_auth_service(
    jwt_backend: JWTBackend = Depends(get_jwt_backend),
    uow: UserUnitOfWork = Depends(get_user_uow),
) -> AuthService:
    """Dependency provider for authentication service."""
    return AuthService(jwt_backend=jwt_backend, uow=uow)


class UserAuthBearer(JwtHTTPBearer):
    """Bearer authentication dependency that resolves user from JWT token.

    Extracts Bearer token from Authorization header, validates it,
    and returns the authenticated user if valid. Returns None if
    no token or invalid token when auto_error=False.
    """

    def __init__(self, auto_error: bool = False) -> None:
        """Initialize bearer authentication."""
        super().__init__(auto_error=auto_error)

    async def __call__(  # type: ignore[override]
        self,
        request: Request,
        auth_service: AuthService = Depends(get_auth_service),
        user_service: UserService = Depends(get_user_service),
    ) -> UserModel | None:
        """Resolve user from Bearer token.

        Args:
            request: FastAPI request.
            auth_service: Authentication service.
            user_service: User service.

        Returns:
            User model if token valid, None otherwise.

        Raises:
            InvalidCredentialsException: If token invalid and auto_error=True.
        """
        credentials = await super().__call__(request)
        if credentials is None:
            return None

        payload = await auth_service.get_user_payload_from_access_token(credentials.credentials)
        user = await user_service.get_user_by_id(payload.id, raise_not_found=False)
        if user is None:
            raise InvalidCredentialsException
        return user


class AuthenticatedUser(UserAuthBearer):
    """Require authenticated user dependency.

    Always raises error if authentication fails (auto_error=True).
    Use for endpoints that require mandatory authentication.
    """

    def __init__(self) -> None:
        """Initialize with auto_error=True to enforce authentication."""
        super().__init__(auto_error=True)


async def get_bearer_token(
    credentials: HTTPAuthorizationCredentials | None = Security(jwt_http_bearer),
) -> HTTPAuthorizationCredentials | None:
    """Extract Bearer token from request."""
    if credentials is None:
        raise UnauthorizedException
    return credentials


async def get_user_payload(
    credentials: HTTPAuthorizationCredentials = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserPayload:
    """Get user payload from access token.

    Legacy compatibility dependency. Use get_current_user_payload for new code.
    """
    if not credentials.credentials:
        raise UnauthorizedException
    return await auth_service.get_user_payload_from_access_token(credentials.credentials)


async def get_current_user_payload(
    credentials: HTTPAuthorizationCredentials = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserPayload:
    """Get current user payload from access token."""
    return await get_user_payload(credentials=credentials, auth_service=auth_service)


async def get_current_user(
    payload: UserPayload = Depends(get_current_user_payload),
    user_service: UserService = Depends(get_user_service),
) -> UserModel:
    """Get current authenticated user from access token.

    Args:
        payload: User payload from token.
        user_service: User service.

    Returns:
        Authenticated user model.

    Raises:
        UnauthorizedException: If user not found or token invalid.
    """
    user = await user_service.get_user_by_id(payload.id, raise_not_found=False)
    if user is None:
        raise UnauthorizedException
    return user
