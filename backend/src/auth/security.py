from fastapi import Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.security.utils import get_authorization_scheme_param

from src.common.errors import UnauthorizedException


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
jwt_http_bearer_no_error = JwtHTTPBearer(auto_error=False)
