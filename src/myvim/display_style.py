"""Toolkit-independent display styles used by the View and output adapters."""

from enum import Enum, auto


class DisplayStyle(Enum):
    DEFAULT = auto()
    DIM = auto()
    STATUS = auto()
    KEYWORD = auto()
    COMMENT = auto()
    NUMBER = auto()
    GUIDELINE = auto()
