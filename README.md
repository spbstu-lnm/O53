# MyVim

A Vim-like TUI text editor for OOP Lab 3. The application follows MVC:
EditorModel stores document data, EditorController handles input and commands,
and EditorView renders the screen through a curses adapter.

## Build and run

Python 3.10+, a C++17 compiler and pybind11 are required.

    python3 -m venv .venv
    . .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m pip install -e .
    python -m myvim [filename]

## Commands

Normal mode: arrows or h/j/k/l, ^/0, $, w, b, gg, G, NG, PageUp/PageDown,
x, diw, dd, yy, yw, p, u, U.

Insert mode: i, I, A, o, S, r; Esc returns to normal mode.

Search: /text and ?text followed by Enter; n and N repeat in the direct
and opposite directions.

Ex commands: :o filename, :w [filename], :x, :wq!, :q, :q!, :e!,
:number, :set num, :sy, :h.

The editor reads and writes raw bytes. Python strings are used only through a
Latin-1 one-to-one mapping. The MyString implementation is C-string based and
cannot store embedded NUL bytes; ByteString reports this limitation when the
native extension is active.

## Tests

Run pytest. UML class diagram: docs/class_diagram.puml.
