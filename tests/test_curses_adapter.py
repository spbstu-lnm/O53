import curses

from myvim.curses_adapter import CursesAdapter


class DummyWindow:
    def getmaxyx(self):
        return 24, 80


def test_cursor_style_switches_between_blinking_block_and_line(monkeypatch):
    output = []
    monkeypatch.setattr(curses, "tigetstr", lambda name: b"style" if name == "Ss" else b"reset")
    monkeypatch.setattr(curses, "tparm", lambda capability, style: bytes([style]))
    monkeypatch.setattr(curses, "putp", output.append)

    adapter = CursesAdapter(DummyWindow())
    adapter.set_cursor_style("block", blink=True)
    adapter.set_cursor_style("block", blink=True)
    adapter.set_cursor_style("line", blink=True)

    assert output == [b"\x01", b"\x05"]

    adapter.reset_cursor_style()
    assert output[-1] == b"reset"
