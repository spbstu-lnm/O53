"""Presentation port used by the editor Controller."""

from typing import Protocol


class EditorDisplay(Protocol):
    """Minimal rendering interface required by the Controller."""

    def draw(
        self,
        mode: str,
        input_text: str = "",
        status_message: str = "",
        guideline_column: int | None = None,
    ) -> None:
        ...
