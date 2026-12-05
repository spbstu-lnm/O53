from myvim.commands import SetPositionCommand, SyntaxCommand, ToggleNumberCommand
from myvim.history import CommandHistory
from myvim.model import EditorModel


class View:
    mode = "NORMAL"

    def set_message(self, value):
        self.message = value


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
