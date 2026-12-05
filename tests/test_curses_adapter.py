import curses
import os

from myvim.curses_adapter import CursesAdapter


class DummyWindow:
    def getmaxyx(self):
        return 24, 80


def test_cursor_style_switches_between_blinking_block_and_line(monkeypatch):
    output = []
    monkeypatch.setattr(curses, "tigetstr", lambda name: b"style" if name == "Ss" else b"reset")
    monkeypatch.setattr(curses, "tparm", lambda capability, style: bytes([style]))

    adapter = CursesAdapter(DummyWindow())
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

    adapter = CursesAdapter(DummyWindow())
    adapter._terminal_fd = 17

    def write_immediately(fd, sequence):
        output.append(bytes(sequence))
        return len(sequence)

    monkeypatch.setattr(os, "write", write_immediately)

    adapter.set_cursor_style("line", blink=True)
    adapter.reset_cursor_style()

    assert output == [b"\x1b[5 q", b"\x1b[0 q"]
