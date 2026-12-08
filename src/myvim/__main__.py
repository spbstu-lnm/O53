"""Command-line entry point."""

from argparse import ArgumentParser
import curses

from .controller import EditorController
from .model import EditorModel
from .view import EditorView


def _configure_curses():
    """Avoid the default one-second wait when Esc is pressed."""
    set_escdelay = getattr(curses, "set_escdelay", None)
    if set_escdelay is not None:
        try:
            set_escdelay(50)
        except curses.error:
            pass


def main():
    _configure_curses()
    parser = ArgumentParser(prog="myvim", description="Vim-like TUI text editor")
    parser.add_argument("file", nargs="?", help="file to edit")
    args = parser.parse_args()

    editor_view = None

    def run(stdscr):
        nonlocal editor_view
        stdscr.keypad(True)
        model = EditorModel(args.file)
        editor_view = EditorView(stdscr)
        model.add_observer(editor_view)
        EditorController(model, editor_view).run()

    try:
        curses.wrapper(run)
    except (OSError, ValueError) as error:
        print(f"myvim: {error}")
        raise SystemExit(1)
    finally:
        # curses.wrapper() has called endwin() by this point.
        if editor_view is not None:
            editor_view.restore_terminal_cursor()


if __name__ == "__main__":
    main()
