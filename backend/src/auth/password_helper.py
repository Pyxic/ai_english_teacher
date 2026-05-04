from argon2 import PasswordHasher

PASSWORD_VALIDATIONS = [
    {
        "message": "Password must be has minimum 8 characters.",
        "regex": r"^(?=.{8,})",
    },
    {
        "message": "At least one lowercase and uppercase characters.",
        "regex": r"(?=.*[a-z])(?=.*[A-Z])",
    },
    {
        "message": "At least one number.",
        "regex": r"(?=.*[0-9])",
    },
]


class PasswordHelper:
    """Password hashing and verification helper using Argon2.

    Provides secure password hashing and verification operations.
    """

    def __init__(
        self,
        context: PasswordHasher | None = None,
    ) -> None:
        """Initialize password helper.

        Args:
            context: Optional PasswordHasher instance for testing.
        """
        if context is None:
            self.context = PasswordHasher()
        else:
            self.context = context

    def verify_and_update(
        self,
        plain_password: str,
        hashed_password: str,
    ) -> tuple[bool, str]:
        """Verify password against hash.

        Args:
            plain_password: Plain text password.
            hashed_password: Hashed password.

        Returns:
            Tuple of (is_valid, error_message_or_original_hash).
        """
        try:
            self.context.verify(hashed_password, plain_password)
            return True, hashed_password
        except Exception as e:
            return False, str(e)

    def hash(
        self,
        password: str,
    ) -> str:
        """Hash password using Argon2.

        Args:
            password: Plain text password.

        Returns:
            Hashed password string.
        """
        return self.context.hash(password)


password_helper = PasswordHelper()
