from fastapi import APIRouter, Cookie, Depends, Response, status

from config.settings import settings
from src.auth.dependencies import get_auth_service, get_current_user_payload
from src.auth.jwt_backend.schemas import AccessTokenSchema
from src.auth.schemas import RegistrationResponseDTO, UserLoginDTO
from src.auth.services import AuthService
from src.common.errors import UnauthorizedException
from src.users.dependencies import get_user_service
from src.users.schemas import UserCreateDTO, UserPayload, UserReadDTO
from src.users.services import UserService

auth_router = APIRouter()


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    """Set refresh token as HttpOnly cookie.

    Args:
        response: FastAPI response object.
        refresh_token: Refresh token string.
    """
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.environment != "dev",
        samesite="lax",
        max_age=settings.jwt_refresh_expiration,
        expires=settings.jwt_refresh_expiration,
        path="/",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key="refresh_token",
        path="/",
        httponly=True,
        secure=settings.environment != "dev",
        samesite="lax",
    )


@auth_router.post(
    "/registration/",
    name="auth:registration",
    summary="Registration",
    description="Registration",
    status_code=status.HTTP_200_OK,
    response_model=RegistrationResponseDTO,
)
async def register_new_user(
    data: UserCreateDTO,
    auth_service: AuthService = Depends(get_auth_service),
) -> RegistrationResponseDTO:
    """Register a new user."""
    return await auth_service.register_new_user(data)


@auth_router.post(
    "/login/",
    name="auth:login",
    summary="Login with email and password",
    description="Login to the API with email and password.",
    status_code=status.HTTP_200_OK,
    response_model=AccessTokenSchema,
)
async def login(
    response: Response,
    data: UserLoginDTO,
    auth_service: AuthService = Depends(get_auth_service),
) -> AccessTokenSchema:
    """Authenticate user and return access token.

    Sets refresh token as HttpOnly cookie and returns access token in response body.
    """
    user = await auth_service.login(email=data.email, password=data.password)
    tokens = await auth_service.get_jwt_tokens(user)
    _set_refresh_cookie(response, tokens.refresh)
    return AccessTokenSchema(access=tokens.access)


@auth_router.get(
    "/me/",
    name="auth:me",
    summary="Get current authenticated user",
    description="Get current authenticated user from access token.",
    status_code=status.HTTP_200_OK,
    response_model=UserReadDTO,
)
async def get_current_user_profile(
    current_user: UserPayload = Depends(get_current_user_payload),
    user_service: UserService = Depends(get_user_service),
) -> UserReadDTO:
    """Get current authenticated user."""
    user = await user_service.get_user_by_id(user_id=current_user.id)
    return UserReadDTO.model_validate(user)


@auth_router.post(
    "/refresh/",
    name="auth:refresh",
    summary="Refresh access token",
    description="Refresh JWT tokens using refresh token from httpOnly cookie.",
    status_code=status.HTTP_200_OK,
    response_model=AccessTokenSchema,
)
async def refresh_tokens(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    auth_service: AuthService = Depends(get_auth_service),
) -> AccessTokenSchema:
    """Refresh access token using refresh token from cookie."""
    if refresh_token is None:
        raise UnauthorizedException

    tokens = await auth_service.refresh_tokens(refresh_token)
    _set_refresh_cookie(response, tokens.refresh)
    return AccessTokenSchema(access=tokens.access)


@auth_router.post(
    "/logout/",
    name="auth:logout",
    summary="Logout",
    description="Clear refresh token cookie.",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def logout() -> Response:
    """Logout user and clear refresh token cookie."""
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    _clear_refresh_cookie(response)
    return response
