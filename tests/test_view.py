from myvim.view import PlainTextRenderer, SyntaxHighlightingDecorator


def test_plain_renderer_keeps_text_unchanged():
    renderer = PlainTextRenderer()
    assert renderer.render("line") == [("line", 0)]


def test_syntax_decorator_splits_keyword_and_plain_text():
    renderer = SyntaxHighlightingDecorator(PlainTextRenderer())
    parts = renderer.render("return value")
    assert parts[0][0] == "return"
    assert parts[1] == (" value", 0)

class DummyWindow:
    def getmaxyx(self):
        return 24, 80

    def erase(self):
        pass

    def addstr(self, y, x, text, attr=0):
        pass

    def move(self, y, x):
        pass

    def refresh(self):
        pass


def test_view_switches_cursor_shape_between_normal_and_insert(monkeypatch):
    from myvim.model import EditorModel
    from myvim.view import EditorView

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

