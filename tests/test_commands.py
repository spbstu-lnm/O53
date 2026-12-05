from myvim.commands import (
    SetLineGuideCommand,
    SyntaxCommand,
    ToggleNumberCommand,
  )
from myvim.history import CommandHistory
from myvim.model import EditorModel


class View:
    mode = "NORMAL"

    def __init__(self):
        self.guideline_column = None

    def set_message(self, value):
        self.message = value

    def toggle_guideline(self, column):
        if self.guideline_column == column:
            self.guideline_column = None
            return False
        self.guideline_column = column
        return True


def test_command_objects_and_history_singleton():
    controller = type("Controller", (), {"model": EditorModel(), "view": View()})()
    ToggleNumberCommand().execute(controller)
    SyntaxCommand().execute(controller)
    assert controller.model.numbered and controller.model.syntax_highlight
    a, b = CommandHistory(), CommandHistory()
    a.clear()
    a.add("w")
    assert a is b and b.entries == ["w"]
    a.clear()


def test_set_line_guide_command():
    view = View()
    controller = type(
        "Controller",
        (),
        {"model": EditorModel(), "view": view},
    )()

    command = SetLineGuideCommand()
    command.execute(controller, "line 80")
    assert view.guideline_column == 80
    assert view.message == "Guideline enabled at column 80"

    command.execute(controller, "line 80")
    assert view.guideline_column is None
    assert view.message == "Guideline disabled"
