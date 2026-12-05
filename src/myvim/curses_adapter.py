"""Adapter isolating curses calls from the MVC components."""

import curses
import os
import sys


class CursesAdapter:
    CURSOR_STYLES = {
        ("block", True): 1,  # Blinking block.
        ("block", False): 2,  # Steady block.
        ("line", True): 5,  # Blinking vertical bar.
        ("line", False): 6,  # Steady vertical bar.
    }
    DEC_SCUSR_TERMINALS = (
        "xterm", "rxvt", "alacritty", "kitty", "foot", "wezterm",
        "konsole", "vte", "iterm", "putty", "st-", "eterm", "mlterm",
    )

    def __init__(self, window):
        self.window = window
        self.refresh_size()
        self._cursor_style_code = None
        try:
            self._terminal_fd = sys.stdout.fileno()
        except (AttributeError, OSError, ValueError):
            self._terminal_fd = None

        try:
            self._cursor_style_capability = curses.tigetstr("Ss")
            self._cursor_reset_capability = curses.tigetstr("Se")
        except curses.error:
            self._cursor_style_capability = None
            self._cursor_reset_capability = None

        term = os.environ.get("TERM", "").lower()
        self._supports_decscusr = (
            self._cursor_style_capability is not None
            or any(term.startswith(prefix) for prefix in self.DEC_SCUSR_TERMINALS)
        )

    def refresh_size(self):
        self.height, self.width = self.window.getmaxyx()

    def read_key(self):
        return self.window.getch()

    def clear(self):
        self.window.erase()

    def write(self, y, x, text, attr=0):
        if not 0 <= y < self.height or x >= self.width:
            return
        try:
            self.window.addstr(
                y,
                max(0, x),
                text[:max(0, self.width - x)],
                attr,
            )
        except curses.error:
            pass

    def highlight(self, y, x, attr=curses.A_REVERSE):
        """Apply an attribute to one cell without replacing its character."""
        if not (0 <= y < self.height and 0 <= x < self.width):
            return
        try:
            self.window.chgat(y, x, 1, attr)
        except (AttributeError, curses.error):
            pass

    def move_cursor(self, y, x):
        if self.height and self.width:
            row = min(max(y, 0), self.height - 1)
            column = min(max(x, 0), self.width - 1)
            self.window.move(row, column)

    def _emit_terminal(self, sequence):
        """Write a control sequence immediately, outside curses' buffered output."""
        if self._terminal_fd is None or not sequence:
            return False
        try:
            sys.stdout.flush()
            remaining = memoryview(sequence)
            while remaining:
                written = os.write(self._terminal_fd, remaining)
                if written <= 0:
                    return False
                remaining = remaining[written:]
            return True
        except (OSError, ValueError):
            return False

    def _style_sequence(self, style_code):
        if self._cursor_style_capability is not None:
            try:
                return curses.tparm(self._cursor_style_capability, style_code)
            except curses.error:
                return None
        if self._supports_decscusr:
            return f"\x1b[{style_code} q".encode("ascii")
        return None

    def set_cursor_style(self, shape, blink=True):
        """Set a blinking block or vertical-bar cursor immediately."""
        style_code = self.CURSOR_STYLES.get((shape, blink))
        if (
            style_code is None
            or style_code == self._cursor_style_code
            or not self._supports_decscusr
        ):
            return
        sequence = self._style_sequence(style_code)
        if self._emit_terminal(sequence):
            self._cursor_style_code = style_code

    def reset_cursor_style(self):
        """Restore the terminal's default cursor style after curses has ended."""
        if self._cursor_style_code is None:
            return
        sequence = self._cursor_reset_capability or b"\x1b[0 q"
        self._emit_terminal(sequence)
        self._cursor_style_code = None

    def show_cursor(self, visible):
        try:
            curses.curs_set(1 if visible else 0)
        except curses.error:
            pass

    def refresh(self):
        self.window.refresh()
