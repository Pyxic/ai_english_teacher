from sqlalchemy.orm import DeclarativeBase

from src.infrastructure.database.meta import meta


class Base(DeclarativeBase):
    """Base for all models."""

    metadata = meta
