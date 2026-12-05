"""Command objects for ex-mode operations."""

from abc import ABC, abstractmethod


class Command(ABC):
    @abstractmethod
    def execute(self, controller, argument=""):
        raise NotImplementedError


class SaveCommand(Command):
    def execute(self, controller, argument=""):
        controller.model.save(argument or None)
        controller.view.set_message(f'"{controller.model.filename}" written')


class OpenCommand(Command):
    def execute(self, controller, argument=""):
        if not argument: raise ValueError("Usage: :o filename")
        controller.model.open(argument)
        controller.view.set_message(f'"{argument}" opened')


class NumberCommand(Command):
    def execute(self, controller, argument=""):
        if not argument.isdigit() or int(argument) < 1:
            raise ValueError("Usage: :number")
        controller.model.move(int(argument)-1, 0)


class ToggleNumberCommand(Command):
    def execute(self, controller, argument=""):
        controller.model.numbered = not controller.model.numbered
        state = "enabled" if controller.model.numbered else "disabled"
        controller.view.set_message(f"Line numbering {state}")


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
