from dataclasses import dataclass


@dataclass(slots=True)
class DummyEntity:
    """Domain entity for dummy records."""

    id: int
    name: str
