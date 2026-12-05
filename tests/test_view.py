from myvim.view import PlainTextRenderer, SyntaxHighlightingDecorator


def test_plain_renderer_keeps_text_unchanged():
    renderer = PlainTextRenderer()
    assert renderer.render("line") == [("line", 0)]


def test_syntax_decorator_splits_keyword_and_plain_text():
    renderer = SyntaxHighlightingDecorator(PlainTextRenderer())
    parts = renderer.render("return value")
    assert parts[0][0] == "return"
    assert parts[1] == (" value", 0)
