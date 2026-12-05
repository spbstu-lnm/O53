import curses

from myvim.__main__ import _configure_curses


def test_configure_curses_uses_short_escape_delay(monkeypatch):
    delays = []
    monkeypatch.setattr(
        curses,
        "set_escdelay",
        lambda milliseconds: delays.append(milliseconds),
        raising=False,
    )

    _configure_curses()

    assert delays == [50]
