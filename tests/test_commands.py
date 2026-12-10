from myvim.commands import (
    ForceQuitCommand,
    HelpCommand,
    SetLineGuideCommand,
    SyntaxCommand,
    ToggleNumberCommand,
)
from myvim.history import CommandHistory
from myvim.model import EditorModel


class Controller:
    def __init__(self):
        self.model = EditorModel()
        self.mode = "NORMAL"
        self.status_message = ""
        self.guideline_column = None

    def set_message(self, message):
        self.status_message = message

    def toggle_guideline(self, column):
        if self.guideline_column == column:
            self.guideline_column = None
            self.set_message("Guideline disabled")
            return False
        self.guideline_column = column
        self.set_message(f"Guideline enabled at column {column}")
        return True


def test_command_objects_and_history_singleton():
    controller = Controller()
    ToggleNumberCommand().execute(controller)
    SyntaxCommand().execute(controller)
    assert controller.model.numbered and controller.model.syntax_highlight

    first, second = CommandHistory(), CommandHistory()
    first.clear()
    first.add("w")
    assert first is second and second.entries == ["w"]
    first.clear()


def test_set_line_guide_command_updates_controller_state():
    controller = Controller()
    command = SetLineGuideCommand()

    command.execute(controller, "line 80")
    assert controller.guideline_column == 80
    assert controller.status_message == "Guideline enabled at column 80"

    command.execute(controller, "line 80")
    assert controller.guideline_column is None
    assert controller.status_message == "Guideline disabled"


def test_navigation_commands_update_controller_mode():
    controller = Controller()

    HelpCommand().execute(controller)
    assert controller.mode == "HELP"

    ForceQuitCommand().execute(controller)
    assert controller.mode == "QUIT"
