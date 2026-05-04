from fastapi.encoders import jsonable_encoder
from pydantic import ValidationError

from src.auth.exceptions import InvalidRegistrationDataException
from src.auth.jwt_backend.base import JWTBackend
from src.auth.jwt_backend.schemas import AccessRefreshTokensSchema
from src.auth.password_helper import password_helper
from src.auth.schemas import RegistrationResponseDTO
from src.common.errors import InvalidCredentialsException
from src.users.models import UserModel
from src.users.schemas import UserCreateDTO, UserPayload
from src.users.uow import UserUnitOfWork


class AuthService:
    """Authentication service for user operations.

    Handles registration, login, token generation, and token refresh.
    """

    def __init__(
        self,
        jwt_backend: JWTBackend,
        uow: UserUnitOfWork,
    ) -> None:
        """Initialize authentication service.

        Args:
            jwt_backend: JWT backend instance.
            uow: User unit of work instance.
        """
        self._uow = uow
        self._jwt_backend = jwt_backend

    async def _get_user_payload_from_token(self, token: str, token_type: str) -> UserPayload:
        """Extract and validate user payload from JWT token.

        Args:
            token: JWT token string.
            token_type: Expected token type (access or refresh).

        Returns:
            User payload from token.

        Raises:
            InvalidCredentialsException: If token invalid or wrong type.
        """
        payload = await self._jwt_backend.decode_token(token)
        if payload is None:
            raise InvalidCredentialsException

        if payload.get("type") != token_type:
            raise InvalidCredentialsException(message="Invalid token type.")

        try:
            user_payload = UserPayload(**payload)
        except ValidationError as exc:
            raise InvalidCredentialsException from exc

        return user_payload

    async def get_user_payload_from_access_token(self, token: str) -> UserPayload:
        """Get user payload from access token.

        Args:
            token: Access token string.

        Returns:
            User payload from token.

        Raises:
            InvalidCredentialsException: If token invalid.
        """
        return await self._get_user_payload_from_token(token=token, token_type="access")  # noqa: S106

    async def get_user_payload_from_refresh_token(self, token: str) -> UserPayload:
        """Get user payload from refresh token.

        Args:
            token: Refresh token string.

        Returns:
            User payload from token.

        Raises:
            InvalidCredentialsException: If token invalid.
        """
        return await self._get_user_payload_from_token(token=token, token_type="refresh")  # noqa: S106

    async def register_new_user(self, data: UserCreateDTO) -> RegistrationResponseDTO:
        """Register a new user.

        Args:
            data: User registration data.

        Returns:
            Registration response with success message.

        Raises:
            InvalidRegistrationDataException: If email already exists.
        """
        if await self._check_user_email_exist(data.email):
            raise InvalidRegistrationDataException(message="Email already exists.")

        await self._create_user(data)

        return RegistrationResponseDTO(
            message="Success",
        )

    async def _check_user_email_exist(self, email: str) -> bool:
        """Check if user with given email exists.

        Args:
            email: User email address.

        Returns:
            True if user exists, False otherwise.
        """
        return bool(await self._uow.users.get_by_email(email))

    async def _create_user(self, data: UserCreateDTO) -> None:
        """Create user in database.

        Args:
            data: User creation data with hashed password.
        """
        await self._uow.users.create(
            email=data.email,
            first_name=data.first_name,
            last_name=data.last_name,
            password=password_helper.hash(data.password),
        )

    async def login(self, email: str, password: str) -> UserModel:
        """Login user with username and password."""
        user: UserModel | None = await self._uow.users.get_by_email(
            email=email,
        )
        if user is None:
            raise InvalidCredentialsException

        is_valid: bool = password_helper.verify_and_update(password, user.password)[0]

        if not is_valid:
            raise InvalidCredentialsException

        return user

    async def get_jwt_tokens(self, user: UserModel) -> AccessRefreshTokensSchema:
        """Generate access and refresh tokens for user.

        Args:
            user: User model.

        Returns:
            Schema containing access and refresh tokens.
        """
        payload = UserPayload.model_validate(user)
        user_data = jsonable_encoder(payload)
        return self._jwt_backend.create_tokens(user_data)

    async def refresh_tokens(self, refresh_token: str) -> AccessRefreshTokensSchema:
        """Refresh access token using refresh token.

        Args:
            refresh_token: Valid refresh token string.

        Returns:
            Schema containing new access and refresh tokens.

        Raises:
            InvalidCredentialsException: If refresh token invalid or user not found.
        """
        payload = await self.get_user_payload_from_refresh_token(refresh_token)
        user = await self._uow.users.get_by_id(payload.id)
        if user is None:
            raise InvalidCredentialsException
        return await self.get_jwt_tokens(user)
