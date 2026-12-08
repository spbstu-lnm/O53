"""Document model for MyVim."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .strings import ByteString, StringOperations


@dataclass(frozen=True)
class EditorSnapshot:
    """Immutable document state published to observers."""

    lines: tuple[bytes, ...]
    filename: str
    cursor_line: int
    cursor_column: int
    modified: bool
    numbered: bool
    syntax_highlight: bool

    @property
    def line_count(self):
        return len(self.lines)


class ModelObserver(Protocol):
    """Observer interface for changes to the editor document."""

    def on_model_changed(self, snapshot: EditorSnapshot) -> None:
        ...


def _is_word_byte(value):
    return chr(value).isalnum() or value == ord("_")


class EditorModel:
    def __init__(self, filename=None):
        self._observers: list[ModelObserver] = []
        self.filename = str(filename) if filename is not None else "untitled"
        self.lines = [ByteString()]
        self.cursor_line = 0
        self.cursor_column = 0
        self.preferred_column = 0
        self.modified = False
        self._numbered = False
        self._syntax_highlight = False
        self.trailing_newline = False
        self.line_ending = b"\n"
        self.yank = b""
        self.undo_stack = []
        self.redo_stack = []
        self.saved_state = self._state()
        self._checkpoint_line = 0
        self._checkpoint_data = b""

        if filename is not None:
            self.open(filename)
        else:
            self._capture_line_checkpoint()

    @property
    def numbered(self):
        return self._numbered

    @numbered.setter
    def numbered(self, value):
        value = bool(value)
        if value != self._numbered:
            self._numbered = value
            self._notify_observers()

    @property
    def syntax_highlight(self):
        return self._syntax_highlight

    @syntax_highlight.setter
    def syntax_highlight(self, value):
        value = bool(value)
        if value != self._syntax_highlight:
            self._syntax_highlight = value
            self._notify_observers()

    def add_observer(self, observer: ModelObserver):
        """Register an observer and immediately publish the current state."""
        if observer not in self._observers:
            self._observers.append(observer)
            observer.on_model_changed(self.snapshot())

    def remove_observer(self, observer: ModelObserver):
        """Unregister an observer if it is currently subscribed."""
        if observer in self._observers:
            self._observers.remove(observer)

    def snapshot(self):
        """Return an immutable copy of the state required by the view."""
        return EditorSnapshot(
            lines=tuple(line.to_bytes() for line in self.lines),
            filename=self.filename,
            cursor_line=self.cursor_line,
            cursor_column=self.cursor_column,
            modified=self.modified,
            numbered=self.numbered,
            syntax_highlight=self.syntax_highlight,
        )

    def _notify_observers(self):
        """Push the latest state to a stable copy of the observer list."""
        if not self._observers:
            return
        snapshot = self.snapshot()
        for observer in tuple(self._observers):
            observer.on_model_changed(snapshot)

    @property
    def current_line(self):
        return self.lines[self.cursor_line]

    @property
    def line_count(self):
        return len(self.lines)

    def _state(self):
        rows = tuple(line.to_bytes() for line in self.lines)
        return rows, self.trailing_newline, self.line_ending

    def _remember(self):
        self.undo_stack.append(self._state())
        self.undo_stack = self.undo_stack[-500:]
        self.redo_stack.clear()

    def _update_modified(self):
        self.modified = self._state() != self.saved_state
        self._notify_observers()

    def _restore(self, state):
        rows, self.trailing_newline, self.line_ending = state
        self.lines = [ByteString(row) for row in rows] or [ByteString()]
        self.cursor_line = min(self.cursor_line, len(self.lines) - 1)
        self.cursor_column = min(self.cursor_column, len(self.current_line))
        self.preferred_column = self.cursor_column
        self._update_modified()

    def open(self, filename):
        raw = Path(filename).read_bytes()
        self.line_ending = b"\r\n" if b"\r\n" in raw else b"\n"
        self.trailing_newline = raw.endswith(b"\n")

        rows = raw.split(b"\n")
        if self.trailing_newline:
            rows.pop()

        self.lines = [
            ByteString(row[:-1] if row.endswith(b"\r") else row)
            for row in rows
        ] or [ByteString()]
        self.filename = str(filename)
        self.cursor_line = 0
        self.cursor_column = 0
        self.preferred_column = 0
        self.saved_state = self._state()
        self.modified = False
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._capture_line_checkpoint()
        self._notify_observers()

    def save(self, filename=None):
        target = filename or self.filename or "untitled"
        data = self.line_ending.join(line.to_bytes() for line in self.lines)
        if self.trailing_newline:
            data += self.line_ending

        Path(target).write_bytes(data)
        self.filename = str(target)
        self.saved_state = self._state()
        self.modified = False
        self._notify_observers()

    def _capture_line_checkpoint(self):
        self._checkpoint_line = self.cursor_line
        self._checkpoint_data = self.current_line.to_bytes()

    def move(self, line, column):
        old_line = self.cursor_line
        self.cursor_line = min(max(line, 0), len(self.lines) - 1)
        self.cursor_column = min(max(column, 0), len(self.current_line))
        self.preferred_column = self.cursor_column

        if self.cursor_line != old_line:
            self._capture_line_checkpoint()
        self._notify_observers()

    def move_horizontal(self, offset):
        self.move(self.cursor_line, self.cursor_column + offset)

    def move_vertical(self, offset):
        old_line = self.cursor_line
        self.cursor_line = min(
            max(self.cursor_line + offset, 0),
            len(self.lines) - 1,
        )
        self.cursor_column = min(self.preferred_column, len(self.current_line))

        if self.cursor_line != old_line:
            self._capture_line_checkpoint()
        self._notify_observers()

    def line_start(self):
        self.cursor_column = 0
        self.preferred_column = 0
        self._notify_observers()

    def line_end(self):
        self.cursor_column = max(0, len(self.current_line) - 1)
        self.preferred_column = self.cursor_column
        self._notify_observers()

    def word_end(self):
        data = self.current_line.to_bytes()
        if not data:
            self.cursor_column = 0
            self.preferred_column = 0
            self._notify_observers()
            return

        index = min(self.cursor_column, len(data) - 1)
        if _is_word_byte(data[index]):
            end = index + 1
            while end < len(data) and _is_word_byte(data[end]):
                end += 1

            if index != end - 1:
                self.cursor_column = end - 1
                self.preferred_column = self.cursor_column
                self._notify_observers()
                return
            index = end

        while index < len(data) and not _is_word_byte(data[index]):
            index += 1

        if index == len(data):
            self.cursor_column = len(data) - 1
            self.preferred_column = self.cursor_column
            self._notify_observers()
            return

        end = index
        while end < len(data) and _is_word_byte(data[end]):
            end += 1

        self.cursor_column = end - 1
        self.preferred_column = self.cursor_column
        self._notify_observers()

    def word_start(self):
        data = self.current_line.to_bytes()
        if not data:
            self.cursor_column = 0
            self.preferred_column = 0
            self._notify_observers()
            return

        index = min(self.cursor_column, len(data) - 1)
        if _is_word_byte(data[index]):
            start = index
            while start > 0 and _is_word_byte(data[start - 1]):
                start -= 1

            if start != index:
                self.cursor_column = start
                self.preferred_column = start
                self._notify_observers()
                return
            index = start - 1
        else:
            index -= 1

        while index >= 0 and not _is_word_byte(data[index]):
            index -= 1

        if index < 0:
            self.cursor_column = 0
            self.preferred_column = 0
            self._notify_observers()
            return

        while index > 0 and _is_word_byte(data[index - 1]):
            index -= 1

        self.cursor_column = index
        self.preferred_column = index
        self._notify_observers()

    def insert_bytes(self, value):
        if not value:
            return

        self._remember()
        self.current_line.insert(self.cursor_column, value)
        self.cursor_column += len(value)
        self.preferred_column = self.cursor_column
        self._update_modified()

    def insert_newline(self):
        self._remember()
        row = self.current_line.to_bytes()
        self.lines[self.cursor_line] = ByteString(row[:self.cursor_column])
        self.lines.insert(
            self.cursor_line + 1,
            ByteString(row[self.cursor_column:]),
        )
        self.cursor_line += 1
        self.cursor_column = 0
        self.preferred_column = 0
        self._update_modified()
        self._capture_line_checkpoint()

    def open_line_below(self):
        self._remember()
        self.lines.insert(self.cursor_line + 1, ByteString())
        self.cursor_line += 1
        self.cursor_column = 0
        self.preferred_column = 0
        self._update_modified()
        self._capture_line_checkpoint()

    def backspace(self):
        if self.cursor_column:
            self._remember()
            self.current_line.erase(self.cursor_column - 1, 1)
            self.cursor_column -= 1
            self.preferred_column = self.cursor_column
        elif self.cursor_line:
            self._remember()
            previous_length = len(self.lines[self.cursor_line - 1])
            self.lines[self.cursor_line - 1].insert(
                previous_length,
                self.current_line.to_bytes(),
            )
            del self.lines[self.cursor_line]
            self.cursor_line -= 1
            self.cursor_column = previous_length
            self.preferred_column = previous_length
            self._checkpoint_line = self.cursor_line
            self._checkpoint_data = (
                self.lines[self.cursor_line].to_bytes()[:previous_length]
            )
        else:
            return

        self._update_modified()

    def delete_char(self):
        if self.cursor_column >= len(self.current_line):
            return

        self._remember()
        self.current_line.erase(self.cursor_column, 1)
        self._update_modified()

    def delete_word(self):
        row = self.current_line.to_bytes()
        if not row:
            return

        first, last = StringOperations(self.current_line).word_bounds(
            self.cursor_column
        )
        while last < len(row) and row[last] in b" \t":
            last += 1

        if last > first:
            self._remember()
            self.current_line.erase(first, last - first)
            self.cursor_column = first
            self.preferred_column = first
            self._update_modified()

    def delete_line(self):
        self._remember()
        if len(self.lines) == 1:
            self.lines[0].clear()
        else:
            del self.lines[self.cursor_line]
            self.cursor_line = min(self.cursor_line, len(self.lines) - 1)

        self.cursor_column = min(self.cursor_column, len(self.current_line))
        self.preferred_column = self.cursor_column
        self._update_modified()
        self._capture_line_checkpoint()

    def copy_line(self):
        self.yank = self.current_line.to_bytes() + b"\n"

    def copy_word(self):
        first, last = StringOperations(self.current_line).word_bounds(
            self.cursor_column
        )
        self.yank = self.current_line.to_bytes()[first:last]

    def paste(self):
        if not self.yank:
            return

        self._remember()
        if self.yank.endswith(b"\n"):
            self.lines.insert(
                self.cursor_line + 1,
                ByteString(self.yank[:-1]),
            )
            self.cursor_line += 1
            self.cursor_column = 0
            self.preferred_column = 0
            self._capture_line_checkpoint()
        else:
            index = min(self.cursor_column + 1, len(self.current_line))
            self.current_line.insert(index, self.yank)
            self.cursor_column = index + len(self.yank) - 1
            self.preferred_column = self.cursor_column

        self._update_modified()

    def replace_char(self, value):
        if self.cursor_column >= len(self.current_line):
            return

        self._remember()
        self.current_line.replace(
            self.cursor_column,
            1,
            bytes([value]),
        )
        self._update_modified()

    def clear_line(self):
        self._remember()
        self.current_line.clear()
        self.cursor_column = 0
        self.preferred_column = 0
        self._update_modified()

    def search(self, needle, forward=True, include_cursor=True):
        if not needle:
            return False

        if forward:
            indexes = range(self.cursor_line, len(self.lines))
        else:
            indexes = range(self.cursor_line, -1, -1)

        for row_index in indexes:
            row = self.lines[row_index].to_bytes()
            if row_index == self.cursor_line:
                start = self.cursor_column + (0 if include_cursor else 1)
                end = self.cursor_column + (1 if include_cursor else 0)
            else:
                start, end = 0, len(row)

            if forward:
                found = row.find(needle, start)
            else:
                found = row.rfind(needle, 0, end)

            if found >= 0:
                self.move(row_index, found)
                return True

        return False

    def undo(self):
        if not self.undo_stack:
            return

        self.redo_stack.append(self._state())
        self._restore(self.undo_stack.pop())
        self._capture_line_checkpoint()

    def undo_line(self):
        if self._checkpoint_line != self.cursor_line:
            self._capture_line_checkpoint()
            return

        if self.current_line.to_bytes() == self._checkpoint_data:
            return

        self._remember()
        self.lines[self.cursor_line] = ByteString(self._checkpoint_data)
        self.cursor_column = min(self.cursor_column, len(self.current_line))
        self.preferred_column = self.cursor_column
        self._update_modified()
        self._capture_line_checkpoint()

    def revert(self):
        self._restore(self.saved_state)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._capture_line_checkpoint()

    def numbered_lines(self):
        width = len(str(len(self.lines)))
        return [
            f"{index:>{width}}  {line.to_bytes().decode('latin-1')}"
            for index, line in enumerate(self.lines, 1)
        ]
