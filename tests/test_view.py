import curses

from myvim.model import EditorModel
from myvim.view import (
    EditorView,
    PlainTextRenderer,
    SyntaxHighlightingDecorator,
)


def test_plain_renderer_keeps_text_unchanged():
    renderer = PlainTextRenderer()
    assert renderer.render("line") == [("line", 0)]


def test_syntax_decorator_splits_keyword_and_plain_text():
    renderer = SyntaxHighlightingDecorator(PlainTextRenderer())
    parts = renderer.render("return value")
    assert parts[0][0] == "return"
    assert parts[1] == (" value", 0)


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


def test_view_switches_cursor_shape_between_normal_and_insert(monkeypatch):
    view = EditorView(DummyWindow(), EditorModel())
    events = []
    monkeypatch.setattr(
        view.ui,
        "set_cursor_style",
        lambda shape, blink=True: events.append(("style", shape, blink)),
    )
    monkeypatch.setattr(view.ui, "refresh", lambda: events.append("refresh"))

    view.draw()
    assert events[-2:] == ["refresh", ("style", "block", True)]

    view.mode = "INSERT"
    view.draw()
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

    view = EditorView(window, model)
    view.mode = "INSERT"
    monkeypatch.setattr(view.ui, "show_cursor", lambda visible: None)
    monkeypatch.setattr(view.ui, "set_cursor_style", lambda shape, blink=True: None)

    view.draw()

    assert (0, 0, "a       b", 0) in window.writes
    assert model.current_line.to_bytes() == b"a\tb"
    assert window.moves[-1] == (0, 8)


def test_cursor_position_accounts_for_tabs_after_number_gutter(monkeypatch):
    window = DummyWindow()
    model = EditorModel()
    model.numbered = True
    model.insert_bytes(b"a\tb")
    model.move(0, 2)

    view = EditorView(window, model)
    view.mode = "INSERT"
    monkeypatch.setattr(view.ui, "show_cursor", lambda visible: None)
    monkeypatch.setattr(view.ui, "set_cursor_style", lambda shape, blink=True: None)

    view.draw()

    assert window.moves[-1] == (0, 14)



def test_help_mode_uses_a_separate_screen(monkeypatch):
    window = DummyWindow()
    model = EditorModel()
    model.insert_bytes(b"file contents")

    view = EditorView(window, model)
    view.mode = "HELP"
    cursor_visibility = []
    monkeypatch.setattr(
        view.ui,
        "show_cursor",
        lambda visible: cursor_visibility.append(visible),
    )

    view.draw()

    rendered_lines = [text for _, _, text, _ in window.writes]
    assert rendered_lines == list(EditorView.HELP_TEXT)
    assert not any("file contents" in line for line in rendered_lines)
    assert cursor_visibility == [False]
    assert window.moves == []


def test_guideline_is_drawn_at_one_based_text_column(monkeypatch):
    window = DummyWindow()
    model = EditorModel()
    model.insert_bytes(b"line contents")

    view = EditorView(window, model)
    view.toggle_guideline(80)
    monkeypatch.setattr(view.ui, "show_cursor", lambda visible: None)
    monkeypatch.setattr(view.ui, "set_cursor_style", lambda shape, blink=True: None)

    view.draw()

    assert window.highlights == [
        (row, 79, 1, curses.A_REVERSE)
        for row in range(window.getmaxyx()[0] - 1)
    ]


def test_guideline_accounts_for_line_number_gutter(monkeypatch):
    window = DummyWindow()
    model = EditorModel()
    model.numbered = True

    view = EditorView(window, model)
    view.toggle_guideline(4)
    monkeypatch.setattr(view.ui, "show_cursor", lambda visible: None)
    monkeypatch.setattr(view.ui, "set_cursor_style", lambda shape, blink=True: None)

    view.draw()

    assert window.highlights == [
        (row, 9, 1, curses.A_REVERSE)
        for row in range(window.getmaxyx()[0] - 1)
    ]
