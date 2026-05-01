from dataclasses import dataclass

from fastapi import Query


@dataclass(slots=True, frozen=True)
class Pagination:
    """Pagination parameters for list endpoints."""

    limit: int
    offset: int


def get_pagination(
    limit: int = Query(default=10, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> Pagination:
    """Build validated pagination params from query args."""
    return Pagination(limit=limit, offset=offset)
