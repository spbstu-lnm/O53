# MyVim

A Vim-like terminal text editor for OOP Laboratory Work 3. The application
follows the Model-View-Controller (MVC) architecture:

- EditorModel stores and edits document data and publishes immutable EditorSnapshot
  updates to registered ModelObserver instances.
- EditorView implements ModelObserver, retains the latest snapshot, and renders
  through the injected `ScreenOutput` port. It has no reference to EditorModel
  or to a concrete curses adapter.
- EditorController owns the active mode, command/search input buffers, status
  message, and guideline setting. It receives normalized key events through
  `KeyInput` and uses `PageMetrics` for page navigation.
- EditorView receives model snapshots through Observer and only renders. It has
  no keyboard-reading methods and does not store controller presentation state.
- Terminal input, viewport metrics, and output are separate adapters:
  `CursesKeyInput`, `CursesPageMetrics`, and `CursesOutputAdapter`.

## Requirements

- Python 3.10 or newer
- A C++17 compiler
- Python development headers
- pybind11
- pytest for tests

The editor uses the MyString implementation from OOP51. Its C++ source and
Python binding are included in native/ so the extension can be built with the
project rather than relying on an external checkout.

## Installation

On Linux:

    python3 -m venv .venv
    . .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m pip install -e .

Run the editor:

    python -m myvim [filename]

or:

    myvim [filename]

When no filename is provided, the editor opens a new buffer named
`untitled`; the default save target has no file extension.

## Normal mode

Navigation: arrow keys or h, j, k, l; ^ or 0 to move to the beginning of a
line; $ to move to its end; w and b for word navigation; gg for the first
line; G for the last line; NG for line N; PageUp and PageDown for screen
navigation.

Editing: x deletes a character; r followed by a character replaces the
character under the cursor; diw deletes a word and following spaces; dd
deletes a line; yy copies a line; yw copies a word; p pastes; u undoes the
last operation; U restores the current line to its checkpoint.

## Insert mode

- i: insert before the cursor.
- I: insert at the beginning of the line.
- A: insert at the end of the line.
- o: open a new line below and insert.
- S: clear the current line and insert.

Use the arrow keys to move the cursor and PageUp/PageDown to navigate by a
screenful without leaving insert mode. Tab characters are stored as tabs and
displayed using 8-column tab stops. The cursor is a blinking block in
normal mode and a blinking vertical bar in insert mode when supported by the
terminal.

Press Esc to return to normal mode.

## Search

/text searches forward and ?text searches backward. Press Enter to run a
search. n repeats in the same direction and N repeats in the opposite
direction. Press Esc to cancel search input.

## Ex commands

- :o filename: open a file.
- :w [filename]: save to the current or specified file.
- :x and :wq!: save and quit.
- :q: quit only when there are no unsaved changes.
- :q!: quit without saving.
- :e!: discard changes and restore the saved document.
- :number: jump to the specified line.
- :set num: toggle line numbering.
- :set line col: toggle a vertical guideline at the specified 1-based text
  column. Repeating the command for the active column disables the guideline;
  specifying another column moves it. The column is measured in displayed
  character cells, with tab characters expanded to 8-column tab stops.
- :sy: enable lightweight syntax highlighting.
- :h: show help.

## Architecture and design patterns

The project uses MVC with Observer notifications between the Model and
View: EditorModel pushes immutable EditorSnapshot objects to observers, and
EditorView implements ModelObserver. The Controller owns interaction state
and consumes platform-independent Key events from KeyInput. Page navigation
uses a separate PageMetrics interface. CursesKeyInput normalizes curses key
codes, CursesPageMetrics reports the usable viewport height, and
CursesOutputAdapter maps toolkit-independent display styles to curses output.
The project also uses Command objects, Decorators, and the Singleton
(CommandHistory).

The class diagram is in docs/class_diagram.puml.

## Tests

Run the unit tests:

    python -m pytest -q

The suite covers byte-oriented editing, navigation in normal and insert
modes, search, undo/revert, command handling, cursor presentation, line-ending
preservation, and round-tripping a text file larger than 512 KiB.

## Byte handling

Documents are read and written in binary mode. Each byte is mapped one-to-one
to a Python character with Latin-1 only for terminal presentation, so no
multibyte decoding changes the underlying document. The OOP51 MyString
implementation is C-string based and therefore cannot represent embedded NUL
bytes; the editor adapter rejects them consistently with both storage backends.
