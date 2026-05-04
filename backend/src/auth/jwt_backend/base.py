import logging
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from src.auth.jwt_backend.schemas import AccessRefreshTokensSchema

logger = logging.getLogger(__name__)


class JWTBackend:
    """Set up the JWT Backend with the given cache backend and private key."""

    def __init__(
        self,
        access_expiration: int,
        refresh_expiration: int,
        jwt_secret: str,
        jwt_algorithm: str,
    ) -> None:
        self._access_expiration = access_expiration
        self._refresh_expiration = refresh_expiration
        self._jwt_secret = jwt_secret
        self._jwt_algorithm = jwt_algorithm

    async def decode_token(self, token: str, leeway: int = 0) -> dict[str, Any] | None:
        """Decode and validate JWT token."""
        if token:
            try:
                return jwt.decode(
                    token,
                    self._jwt_secret,
                    leeway=leeway,
                    algorithms=[self._jwt_algorithm],
                )
            except Exception as err:
                logger.warning(err)
                return None
        return None

    def _create_token(
        self,
        payload: dict[str, Any],
        token_type: str,
        expiration_delta: int | None = None,
    ) -> str:
        """Create JWT token with given payload."""
        iat = datetime.now(tz=UTC)
        if not expiration_delta:
            expiration_delta = 60
        exp = datetime.now(tz=UTC) + timedelta(seconds=expiration_delta)

        payload |= {"type": token_type, "exp": exp, "iat": iat}
        return jwt.encode(payload, self._jwt_secret, algorithm=self._jwt_algorithm)

    def create_access_token(self, payload: dict[str, Any]) -> str:
        """Create access token."""
        return self._create_token(payload, "access", self._access_expiration)

    def create_refresh_token(self, payload: dict[str, Any]) -> str:
        """Create refresh token."""
        return self._create_token(payload, "refresh", self._refresh_expiration)

    def create_tokens(self, payload: dict[str, Any]) -> AccessRefreshTokensSchema:
        """Create both access and refresh tokens."""
        access = self.create_access_token(payload)
        refresh = self.create_refresh_token(payload)

        return AccessRefreshTokensSchema(access=access, refresh=refresh)
