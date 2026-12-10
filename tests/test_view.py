import curses

from myvim.model import EditorModel
from myvim.view import (
    EditorView,
    PlainTextRenderer,
    SyntaxHighlightingDecorator,
)


class DummyWindow:
    def __init__(self):
        self.writes = []
        self.moves = []
        self.highlights = []

    def getmaxyx(self):
        return 24, 80

    def erase(self):
        pass

    def addstr(self, y, x, text, attr=0):
        self.writes.append((y, x, text, attr))

    def chgat(self, y, x, count, attr):
        self.highlights.append((y, x, count, attr))

    def move(self, y, x):
        self.moves.append((y, x))

    def refresh(self):
        pass


def make_view(model, window=None):
    view = EditorView(window or DummyWindow())
    model.add_observer(view)
    return view


def test_plain_renderer_keeps_text_unchanged():
    renderer = PlainTextRenderer()
    assert renderer.render("line") == [("line", 0)]


def test_syntax_decorator_splits_keyword_and_plain_text():
    renderer = SyntaxHighlightingDecorator(PlainTextRenderer())
    parts = renderer.render("return value")
    assert parts[0][0] == "return"
    assert parts[1] == (" value", 0)


def test_view_switches_cursor_shape_between_normal_and_insert(monkeypatch):
    model = EditorModel()
    view = make_view(model)
    events = []
    monkeypatch.setattr(
        view.output,
        "set_cursor_style",
        lambda shape, blink=True: events.append(("style", shape, blink)),
    )
    monkeypatch.setattr(
        view.output,
        "refresh",
        lambda: events.append("refresh"),
    )

    view.draw("NORMAL")
    assert events[-2:] == ["refresh", ("style", "block", True)]

    view.draw("INSERT")
    assert events[-2:] == ["refresh", ("style", "line", True)]


def test_tabs_expand_to_fixed_tab_stops():
    expanded, column = EditorView._expand_tabs("a\tb\tc")

    assert expanded == "a       b       c"
    assert column == 17


def test_cursor_position_accounts_for_tabs_in_insert_mode(monkeypatch):
    window = DummyWindow()
    model = EditorModel()
    model.insert_bytes(b"a\tb")
    model.move(0, 2)

    view = make_view(model, window)
    monkeypatch.setattr(view.output, "show_cursor", lambda visible: None)
    monkeypatch.setattr(view.output, "set_cursor_style", lambda shape, blink=True: None)

    view.draw("INSERT")

    assert (0, 0, "a       b", 0) in window.writes
    assert model.current_line.to_bytes() == b"a\tb"
    assert window.moves[-1] == (0, 8)


def test_cursor_position_accounts_for_tabs_after_number_gutter(monkeypatch):
    window = DummyWindow()
    model = EditorModel()
    model.numbered = True
    model.insert_bytes(b"a\tb")
    model.move(0, 2)

    view = make_view(model, window)
    monkeypatch.setattr(view.output, "show_cursor", lambda visible: None)
    monkeypatch.setattr(view.output, "set_cursor_style", lambda shape, blink=True: None)

    view.draw("INSERT")

    assert window.moves[-1] == (0, 14)


def test_help_mode_uses_a_separate_screen(monkeypatch):
    window = DummyWindow()
    model = EditorModel()
    model.insert_bytes(b"file contents")

    view = make_view(model, window)
    cursor_visibility = []
    monkeypatch.setattr(
        view.output,
        "show_cursor",
        lambda visible: cursor_visibility.append(visible),
    )

    view.draw("HELP")

    rendered_lines = [text for _, _, text, _ in window.writes]
    assert rendered_lines == list(EditorView.HELP_TEXT)
    assert not any("file contents" in line for line in rendered_lines)
    assert cursor_visibility == [False]
    assert window.moves == []


def test_view_receives_model_updates_without_querying_model(monkeypatch):
    window = DummyWindow()
    model = EditorModel()
    view = make_view(model, window)
    monkeypatch.setattr(view.output, "show_cursor", lambda visible: None)
    monkeypatch.setattr(view.output, "set_cursor_style", lambda shape, blink=True: None)

    assert view.snapshot.lines == (b"",)
    model.insert_bytes(b"observer update")
    assert view.snapshot.lines == (b"observer update",)
    assert not hasattr(view, "model")

    view.draw("NORMAL")
    assert any("observer update" in text for _, _, text, _ in window.writes)


def test_view_does_not_store_controller_mode_input_or_transient_state(monkeypatch):
    model = EditorModel()
    view = make_view(model)
    monkeypatch.setattr(view.output, "show_cursor", lambda visible: None)
    monkeypatch.setattr(view.output, "set_cursor_style", lambda shape, blink=True: None)

    view.draw(
        "COMMAND",
        "w output.txt",
        status_message="Ready",
        guideline_column=80,
    )

    assert not hasattr(view, "mode")
    assert not hasattr(view, "command_buffer")
    assert not hasattr(view, "search_buffer")
    assert not hasattr(view, "status_message")
    assert not hasattr(view, "guideline_column")
    assert not hasattr(view, "read_key")
    assert not hasattr(view, "page_height")
    assert any(
        text.startswith(":w output.txt")
        for _, _, text, _ in view.output.window.writes
    )


def test_guideline_is_drawn_at_one_based_text_column(monkeypatch):
    window = DummyWindow()
    model = EditorModel()
    model.insert_bytes(b"line contents")

    view = make_view(model, window)
    monkeypatch.setattr(view.output, "show_cursor", lambda visible: None)
    monkeypatch.setattr(view.output, "set_cursor_style", lambda shape, blink=True: None)

    view.draw("NORMAL", guideline_column=80)

    assert window.highlights == [
        (row, 79, 1, curses.A_REVERSE)
        for row in range(window.getmaxyx()[0] - 1)
    ]


def test_guideline_accounts_for_line_number_gutter(monkeypatch):
    window = DummyWindow()
    model = EditorModel()
    model.numbered = True

    view = make_view(model, window)
    monkeypatch.setattr(view.output, "show_cursor", lambda visible: None)
    monkeypatch.setattr(view.output, "set_cursor_style", lambda shape, blink=True: None)

    view.draw("NORMAL", guideline_column=4)

    assert window.highlights == [
        (row, 9, 1, curses.A_REVERSE)
        for row in range(window.getmaxyx()[0] - 1)
    ]
