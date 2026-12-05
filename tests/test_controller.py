import curses

from myvim.controller import EditorController
from myvim.model import EditorModel
from myvim.strings import ByteString
from myvim.history import CommandHistory


class DummyUI:
    height = 24


class DummyView:
    def __init__(self):
        self.mode = "NORMAL"
        self.command_buffer = ""
        self.search_buffer = ""
        self.status_message = ""
        self.ui = DummyUI()

    def set_message(self, value):
        self.status_message = value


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
    assert view.mode == "NORMAL"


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

    assert view.mode == "INSERT"
    assert (model.cursor_line, model.cursor_column) == (1, 2)

    controller.handle_key(ord("X"))
    assert model.lines[1].to_bytes() == b"liXne-01"
    assert (model.cursor_line, model.cursor_column) == (1, 3)


def test_command_write(tmp_path):
    model, view, controller = setup()
    target = tmp_path / "file.txt"
    model.insert_bytes(b"payload")
    view.mode, view.command_buffer = "COMMAND", f"w {target}"
    controller.handle_key(10)
    assert target.read_bytes() == b"payload"


def test_quit_refuses_modified_document():
    model, view, controller = setup()
    model.insert_bytes(b"x")
    view.mode, view.command_buffer = "COMMAND", "q"
    controller.handle_key(10)
    assert view.mode == "NORMAL"
    assert "No write" in view.status_message


def test_set_num_and_force_quit():
    model, view, controller = setup()
    view.mode, view.command_buffer = "COMMAND", "set num"
    controller.handle_key(10)
    assert model.numbered
    view.mode, view.command_buffer = "COMMAND", "q!"
    controller.handle_key(10)
    assert view.mode == "QUIT"


def test_set_command_moves_to_one_based_line_and_column():
    model, view, controller = setup()
    model.lines = [ByteString(b"first"), ByteString(b"second")]

    view.mode, view.command_buffer = "COMMAND", "set 2 4"
    controller.handle_key(10)

    assert (model.cursor_line, model.cursor_column) == (1, 3)
    assert view.status_message == "Cursor moved to line 2, column 4"
    assert view.mode == "NORMAL"


def test_set_command_clamps_position_to_document_bounds():
    model, view, controller = setup()
    model.lines = [ByteString(b"one"), ByteString(b"last")]

    view.mode, view.command_buffer = "COMMAND", "set 99 99"
    controller.handle_key(10)

    assert (model.cursor_line, model.cursor_column) == (1, 4)
    assert view.status_message == "Cursor moved to line 2, column 5"


def test_set_command_rejects_invalid_coordinates():
    model, view, controller = setup()
    model.lines = [ByteString(b"first"), ByteString(b"second")]

    for command in ("set", "set 2", "set 0 1", "set 1 0", "set two 3"):
        view.mode, view.command_buffer = "COMMAND", command
        controller.handle_key(10)
        assert view.mode == "NORMAL"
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
    assert view.mode == "NORMAL"


def test_numeric_ex_command_jumps_to_line():
    model, view, controller = setup()
    model.lines = [ByteString(str(i).encode()) for i in range(1, 15)]
    view.mode, view.command_buffer = "COMMAND", "12"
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

    assert view.mode == "INSERT"
    assert model.current_line.to_bytes() == b"\t"
    assert model.cursor_column == 1

