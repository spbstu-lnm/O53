import curses
import os

from myvim.curses_adapter import CursesOutputAdapter


class DummyWindow:
    def __init__(self):
        self.highlights = []

    def getmaxyx(self):
        return 24, 80

    def chgat(self, y, x, count, attr):
        self.highlights.append((y, x, count, attr))


def test_cursor_style_switches_between_blinking_block_and_line(monkeypatch):
    output = []
    monkeypatch.setattr(curses, "tigetstr", lambda name: b"style" if name == "Ss" else b"reset")
    monkeypatch.setattr(curses, "tparm", lambda capability, style: bytes([style]))

    adapter = CursesOutputAdapter(DummyWindow())
    adapter._terminal_fd = 17

    def write_immediately(fd, sequence):
        output.append(bytes(sequence))
        return len(sequence)

    monkeypatch.setattr(os, "write", write_immediately)

    adapter.set_cursor_style("block", blink=True)
    adapter.set_cursor_style("block", blink=True)
    adapter.set_cursor_style("line", blink=True)

    assert output == [b"\x01", b"\x05"]

    adapter.reset_cursor_style()
    assert output[-1] == b"reset"
    assert adapter._cursor_style_code is None


def test_cursor_style_uses_decscrusr_fallback_for_xterm(monkeypatch):
    output = []
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.setattr(curses, "tigetstr", lambda name: None)

    adapter = CursesOutputAdapter(DummyWindow())
    adapter._terminal_fd = 17

    def write_immediately(fd, sequence):
        output.append(bytes(sequence))
        return len(sequence)

    monkeypatch.setattr(os, "write", write_immediately)

    adapter.set_cursor_style("line", blink=True)
    adapter.reset_cursor_style()

    assert output == [b"\x1b[5 q", b"\x1b[0 q"]


def test_highlight_changes_cell_attributes_without_replacing_text():
    window = DummyWindow()
    adapter = CursesOutputAdapter(window)

    adapter.highlight(3, 79)

    assert window.highlights == [(3, 79, 1, curses.A_REVERSE)]



def test_output_adapter_does_not_read_keyboard_input():
    adapter = CursesOutputAdapter(DummyWindow())

    assert not hasattr(adapter, "read_key")


def test_output_adapter_does_not_read_keyboard_input():
    adapter = CursesOutputAdapter(DummyWindow())

    assert not hasattr(adapter, "read_key")
