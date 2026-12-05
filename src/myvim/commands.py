"""Command objects for ex-mode operations."""

from abc import ABC, abstractmethod


class Command(ABC):
    @abstractmethod
    def execute(self, controller, argument=""):
        raise NotImplementedError


class ModelActionCommand(Command):
    """Wrap a model operation in the Command interface."""

    def __init__(self, method_name, *args):
        self.method_name = method_name
        self.args = args

    def execute(self, controller, argument=""):
        return getattr(controller.model, self.method_name)(*self.args)

    def __str__(self):
        return self.method_name


class SaveCommand(Command):
    def execute(self, controller, argument=""):
        controller.model.save(argument or None)
        controller.view.set_message(f'"{controller.model.filename}" written')


class OpenCommand(Command):
    def execute(self, controller, argument=""):
        if not argument:
            raise ValueError("Usage: :o filename")
        controller.model.open(argument)
        controller.view.set_message(f'"{argument}" opened')


class NumberCommand(Command):
    def execute(self, controller, argument=""):
        if not argument.isdigit() or int(argument) < 1:
            raise ValueError("Usage: :number")
        controller.model.move(int(argument) - 1, 0)


class ToggleNumberCommand(Command):
    def execute(self, controller, argument=""):
        controller.model.numbered = not controller.model.numbered
        state = "enabled" if controller.model.numbered else "disabled"
        controller.view.set_message(f"Line numbering {state}")


class SetPositionCommand(Command):
    """Move the cursor to a one-based line and column."""

    def execute(self, controller, argument=""):
        parts = argument.split()
        if len(parts) != 2:
            raise ValueError("Usage: :set line col")

        try:
            line, column = (int(part, 10) for part in parts)
        except ValueError as error:
            raise ValueError("Usage: :set line col") from error

        if line < 1 or column < 1:
            raise ValueError("Usage: :set line col (positive integers required)")

        controller.model.move(line - 1, column - 1)
        actual_line = controller.model.cursor_line + 1
        actual_column = controller.model.cursor_column + 1
        controller.view.set_message(
            f"Cursor moved to line {actual_line}, column {actual_column}"
        )


class SyntaxCommand(Command):
    def execute(self, controller, argument=""):
        controller.model.syntax_highlight = True
        controller.view.set_message("Syntax highlighting enabled")


class HelpCommand(Command):
    def execute(self, controller, argument=""):
        controller.view.mode = "HELP"


class QuitCommand(Command):
    def execute(self, controller, argument=""):
        if controller.model.modified:
            raise ValueError("No write since last change (use :q!)")
        controller.view.mode = "QUIT"


class ForceQuitCommand(Command):
    def execute(self, controller, argument=""):
        controller.view.mode = "QUIT"


class WriteQuitCommand(Command):
    def execute(self, controller, argument=""):
        controller.model.save()
        controller.view.mode = "QUIT"


class RevertCommand(Command):
    def execute(self, controller, argument=""):
        controller.model.revert()
        controller.view.set_message("Changes discarded")
