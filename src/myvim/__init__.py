"""MyVim: an MVC-based terminal text editor."""

from .controller import EditorController
from .model import EditorModel
from .view import EditorView

__all__ = ["EditorController", "EditorModel", "EditorView"]
