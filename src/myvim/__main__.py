"""Command-line entry point."""

from argparse import ArgumentParser
import curses

from .controller import EditorController
from .model import EditorModel
from .view import EditorView


def main():
    parser = ArgumentParser(prog="myvim", description="Vim-like TUI text editor")
    parser.add_argument("file", nargs="?", help="file to edit")
    args = parser.parse_args()

    def run(stdscr):
        stdscr.keypad(True)
        model = EditorModel(args.file)
        view = EditorView(stdscr, model)
        EditorController(model, view).run()

    try:
        curses.wrapper(run)
    except (OSError, ValueError) as error:
        print(f"myvim: {error}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
