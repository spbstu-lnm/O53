import curses

from myvim.input_adapter import CursesKeyInput, CursesPageMetrics
from myvim.input_port import Key


class DummyWindow:
    def __init__(self, keys=(), height=24, width=80):
        self.keys = list(keys)
        self.height = height
        self.width = width

    def getch(self):
        return self.keys.pop(0)

    def getmaxyx(self):
        return self.height, self.width


def test_curses_input_normalizes_special_keys():
    window = DummyWindow(
        [
            curses.KEY_UP,
            curses.KEY_LEFT,
            curses.KEY_NPAGE,
            curses.KEY_PPAGE,
            curses.KEY_BACKSPACE,
            curses.KEY_ENTER,
            27,
            ord("x"),
        ]
    )
    adapter = CursesKeyInput(window)

    assert adapter.read_key() is Key.UP
    assert adapter.read_key() is Key.LEFT
    assert adapter.read_key() is Key.PAGE_DOWN
    assert adapter.read_key() is Key.PAGE_UP
    assert adapter.read_key() is Key.BACKSPACE
    assert adapter.read_key() is Key.ENTER
    assert adapter.read_key() is Key.ESCAPE
    assert adapter.read_key() == ord("x")


def test_curses_page_metrics_reports_usable_rows():
    window = DummyWindow(height=24)
    metrics = CursesPageMetrics(window)

    assert metrics.page_height == 22

    window.height = 10
    assert metrics.page_height == 8


def test_curses_page_metrics_never_returns_zero():
    metrics = CursesPageMetrics(DummyWindow(height=1))

    assert metrics.page_height == 1
