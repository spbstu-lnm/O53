"""Terminal input and viewport metrics abstractions."""

from enum import Enum, auto
from typing import Protocol

import curses


class Key(Enum):
    """Platform-independent special keys returned by input adapters."""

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


class CursesKeyInput:
    """Translate curses key codes into application-level key events."""

    KEY_MAP = {
        27: Key.ESCAPE,
        10: Key.ENTER,
        13: Key.ENTER,
        curses.KEY_ENTER: Key.ENTER,
        8: Key.BACKSPACE,
        127: Key.BACKSPACE,
        curses.KEY_BACKSPACE: Key.BACKSPACE,
        curses.KEY_LEFT: Key.LEFT,
        curses.KEY_RIGHT: Key.RIGHT,
        curses.KEY_UP: Key.UP,
        curses.KEY_DOWN: Key.DOWN,
        curses.KEY_PPAGE: Key.PAGE_UP,
        curses.KEY_NPAGE: Key.PAGE_DOWN,
    }

    def __init__(self, window):
        self._window = window

    def read_key(self) -> int | Key:
        """Read one key and normalize terminal-specific special codes."""
        code = self._window.getch()
        return self.KEY_MAP.get(code, code)


class CursesPageMetrics:
    """Expose the usable editor height without involving the View."""

    def __init__(self, window, reserved_rows=2):
        self._window = window
        self._reserved_rows = reserved_rows

    @property
    def page_height(self) -> int:
        height, _ = self._window.getmaxyx()
        return max(1, height - self._reserved_rows)
