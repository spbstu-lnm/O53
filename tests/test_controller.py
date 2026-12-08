import curses

from myvim.controller import EditorController
from myvim.model import EditorModel
from myvim.history import CommandHistory
from myvim.strings import ByteString


class DummyView:
    def __init__(self):
        self.status_message = ""
        self.guideline_column = None
        self.page_height = 22
        self.draw_calls = []

    def draw(self, mode, input_text=""):
        self.draw_calls.append((mode, input_text))

    def read_key(self):
        return 27

    def set_message(self, value):
        self.status_message = value

    def toggle_guideline(self, column):
        if self.guideline_column == column:
            self.guideline_column = None
            return False
        self.guideline_column = column
        return True


def setup():
    CommandHistory().clear()
    model, view = EditorModel(), DummyView()
    return model, view, EditorController(model, view)


def test_insert_mode():
    model, view, controller = setup()
    for key in map(ord, "iabc"):
        controller.handle_key(key)
    controller.handle_key(27)
    assert model.current_line.to_bytes() == b"abc"
    assert controller.mode == "NORMAL"


def test_insert_mode_supports_arrows_and_page_navigation():
    model, view, controller = setup()
    model.lines = [ByteString(f"line-{index:02}".encode()) for index in range(50)]
    model.move(0, 2)

    controller.handle_key(ord("i"))
    controller.handle_key(curses.KEY_RIGHT)
    controller.handle_key(curses.KEY_DOWN)
    controller.handle_key(curses.KEY_NPAGE)
    controller.handle_key(curses.KEY_PPAGE)
    controller.handle_key(curses.KEY_LEFT)
    controller.handle_key(curses.KEY_UP)
    controller.handle_key(curses.KEY_DOWN)

    assert controller.mode == "INSERT"
    assert (model.cursor_line, model.cursor_column) == (1, 2)

    controller.handle_key(ord("X"))
    assert model.lines[1].to_bytes() == b"liXne-01"
    assert (model.cursor_line, model.cursor_column) == (1, 3)


def test_command_write(tmp_path):
    model, view, controller = setup()
    target = tmp_path / "file.txt"
    model.insert_bytes(b"payload")
    controller.mode, controller.command_buffer = "COMMAND", f"w {target}"
    controller.handle_key(10)
    assert target.read_bytes() == b"payload"


def test_quit_refuses_modified_document():
    model, view, controller = setup()
    model.insert_bytes(b"x")
    controller.mode, controller.command_buffer = "COMMAND", "q"
    controller.handle_key(10)
    assert controller.mode == "NORMAL"
    assert "No write" in view.status_message


def test_set_num_and_force_quit():
    model, view, controller = setup()
    controller.mode, controller.command_buffer = "COMMAND", "set num"
    controller.handle_key(10)
    assert model.numbered
    controller.mode, controller.command_buffer = "COMMAND", "q!"
    controller.handle_key(10)
    assert controller.mode == "QUIT"


def test_set_line_command_toggles_and_moves_guideline():
    model, view, controller = setup()

    controller.mode, controller.command_buffer = "COMMAND", "set line 80"
    controller.handle_key(10)
    assert view.guideline_column == 80
    assert view.status_message == "Guideline enabled at column 80"
    assert (model.cursor_line, model.cursor_column) == (0, 0)
    assert controller.mode == "NORMAL"

    controller.mode, controller.command_buffer = "COMMAND", "set line 100"
    controller.handle_key(10)
    assert view.guideline_column == 100
    assert view.status_message == "Guideline enabled at column 100"

    controller.mode, controller.command_buffer = "COMMAND", "set line 100"
    controller.handle_key(10)
    assert view.guideline_column is None
    assert view.status_message == "Guideline disabled"


def test_set_line_command_rejects_invalid_arguments():
    _, view, controller = setup()

    for command in (
        "set",
        "set line",
        "set foo 80",
        "set line 0",
        "set line eighty",
        "set line 80 extra",
    ):
        controller.mode, controller.command_buffer = "COMMAND", command
        controller.handle_key(10)
        assert controller.mode == "NORMAL"
        assert view.status_message.startswith("Usage: :set line col")


def test_ng_gg_dd_and_r():
    model, view, controller = setup()
    model.lines = [ByteString(str(i).encode()) for i in range(1, 12)]
    controller.handle_key(ord("1"))
    controller.handle_key(ord("0"))
    controller.handle_key(ord("G"))
    assert model.cursor_line == 9
    controller.handle_key(ord("g"))
    controller.handle_key(ord("g"))
    assert model.cursor_line == 0
    controller.handle_key(ord("d"))
    controller.handle_key(ord("d"))
    assert model.lines[0].to_bytes() == b"2"
    controller.handle_key(ord("r"))
    controller.handle_key(ord("X"))
    assert model.lines[0].to_bytes() == b"X"
    assert controller.mode == "NORMAL"


def test_numeric_ex_command_jumps_to_line():
    model, view, controller = setup()
    model.lines = [ByteString(str(i).encode()) for i in range(1, 15)]
    controller.mode, controller.command_buffer = "COMMAND", "12"
    controller.handle_key(10)
    assert model.cursor_line == 11


def test_command_prefix_is_cleared_after_invalid_continuation():
    model, view, controller = setup()
    model.insert_bytes(b"abc")
    model.move(0, 0)

    controller.handle_key(ord("g"))
    controller.handle_key(ord("x"))
    controller.handle_key(ord("g"))

    assert model.current_line.to_bytes() == b"bc"
    assert controller.pending == "g"


def test_history_records_normal_mode_commands():
    _, _, controller = setup()
    controller.handle_key(ord("l"))
    assert CommandHistory().entries[-1] == "move_horizontal"


def test_insert_mode_keeps_tab_as_a_single_byte():
    model, view, controller = setup()

    controller.handle_key(ord("i"))
    controller.handle_key(9)

    assert controller.mode == "INSERT"
    assert model.current_line.to_bytes() == b"\t"
    assert model.cursor_column == 1


def test_command_input_is_owned_by_controller():
    _, view, controller = setup()

    controller.handle_key(ord(":"))
    for character in "w result.txt":
        controller.handle_key(ord(character))

    assert controller.mode == "COMMAND"
    assert controller.command_buffer == "w result.txt"
    assert not hasattr(view, "command_buffer")
    assert not hasattr(view, "search_buffer")


def test_controller_passes_transient_input_to_view(monkeypatch):
    _, view, controller = setup()
    controller.mode = "COMMAND"
    controller.command_buffer = "w result.txt"

    def interrupt_input():
        raise KeyboardInterrupt

    monkeypatch.setattr(view, "read_key", interrupt_input)
    controller.run()

    assert view.draw_calls[0] == ("COMMAND", "w result.txt")
    assert not hasattr(view, "command_buffer")


def test_search_input_is_owned_by_controller():
    _, view, controller = setup()

    controller.handle_key(ord("/"))
    for character in "needle":
        controller.handle_key(ord(character))

    assert controller.mode == "SEARCH_FORWARD"
    assert controller.search_buffer == "needle"
    assert not hasattr(view, "search_buffer")
