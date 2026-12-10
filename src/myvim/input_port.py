"""Application-level keyboard and viewport input ports."""

from enum import Enum, auto
from typing import Protocol


class Key(Enum):
    """Platform-independent special keyboard events."""

    ESCAPE = auto()
    ENTER = auto()
    BACKSPACE = auto()
    LEFT = auto()
    RIGHT = auto()
    UP = auto()
    DOWN = auto()
    PAGE_UP = auto()
    PAGE_DOWN = auto()


class KeyInput(Protocol):
    """Source of normalized keyboard events."""

    def read_key(self) -> int | Key:
        ...


class PageMetrics(Protocol):
    """Viewport information used for page navigation."""

    @property
    def page_height(self) -> int:
        ...
