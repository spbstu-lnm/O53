"""Output port consumed by the editor View."""

from typing import Protocol

from .display_style import DisplayStyle


class ScreenOutput(Protocol):
    """Minimal screen operations required by the View."""

    height: int
    width: int

    def refresh_size(self) -> None:
        ...

    def clear(self) -> None:
        ...

    def write(
        self,
        y: int,
        x: int,
        text: str,
        style: DisplayStyle = DisplayStyle.DEFAULT,
    ) -> None:
        ...

    def highlight(
        self,
        y: int,
        x: int,
        style: DisplayStyle = DisplayStyle.GUIDELINE,
    ) -> None:
        ...

    def move_cursor(self, y: int, x: int) -> None:
        ...

    def show_cursor(self, visible: bool) -> None:
        ...

    def set_cursor_style(self, shape: str, blink: bool = True) -> None:
        ...

    def reset_cursor_style(self) -> None:
        ...

    def refresh(self) -> None:
        ...
