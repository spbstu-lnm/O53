import curses

from myvim import __main__ as app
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


def test_terminal_cursor_is_restored_after_curses_wrapper(monkeypatch):
    events = []

    class DummyWindow:
        def keypad(self, enabled):
            assert enabled

    class DummyView:
        def on_model_changed(self, snapshot):
            events.append("subscribe")

        def restore_terminal_cursor(self):
            events.append("restore")

    class DummyController:
        def __init__(self, model, view):
            self.view = view

        def run(self):
            events.append("editor")

    class DummyModel:
        def add_observer(self, observer):
            observer.on_model_changed(object())

    monkeypatch.setattr(app, "EditorModel", lambda filename: DummyModel())
    monkeypatch.setattr(app, "EditorView", lambda window: DummyView())
    monkeypatch.setattr(app, "EditorController", DummyController)

    def fake_wrapper(callback):
        callback(DummyWindow())
        events.append("endwin")

    monkeypatch.setattr(curses, "wrapper", fake_wrapper)
    monkeypatch.setattr("sys.argv", ["myvim"])

    app.main()

    assert events == ["subscribe", "editor", "endwin", "restore"]
