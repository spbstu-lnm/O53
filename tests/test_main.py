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


def test_terminal_adapters_are_injected_into_controller(monkeypatch):
    events = []

    class DummyWindow:
        def keypad(self, enabled):
            assert enabled
            events.append("keypad")

    class DummyOutput:
        pass

    class DummyView:
        def on_model_changed(self, snapshot):
            events.append("subscribe")

        def restore_terminal_cursor(self):
            events.append("restore")

    class DummyModel:
        def add_observer(self, observer):
            observer.on_model_changed(object())

    class DummyInput:
        pass

    class DummyMetrics:
        pass

    class DummyController:
        def __init__(self, model, view, key_input, page_metrics):
            assert isinstance(key_input, DummyInput)
            assert isinstance(page_metrics, DummyMetrics)
            self.view = view
            events.append("inject-input")

        def run(self):
            events.append("editor")

    monkeypatch.setattr(app, "EditorModel", lambda filename: DummyModel())
    monkeypatch.setattr(app, "CursesOutputAdapter", lambda window: DummyOutput())
    monkeypatch.setattr(app, "EditorView", lambda output: DummyView())
    monkeypatch.setattr(app, "CursesKeyInput", lambda window: DummyInput())
    monkeypatch.setattr(app, "CursesPageMetrics", lambda window: DummyMetrics())
    monkeypatch.setattr(app, "EditorController", DummyController)

    def fake_wrapper(callback):
        callback(DummyWindow())
        events.append("endwin")

    monkeypatch.setattr(curses, "wrapper", fake_wrapper)
    monkeypatch.setattr("sys.argv", ["myvim"])

    app.main()

    assert events == [
        "keypad",
        "subscribe",
        "inject-input",
        "editor",
        "endwin",
        "restore",
    ]
