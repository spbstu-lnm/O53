"""Output adapter isolating curses rendering calls from the MVC components."""

import curses
import os
import sys

from .display_style import DisplayStyle
from .output_port import ScreenOutput


class CursesOutputAdapter(ScreenOutput):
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
        self._attributes = {
            DisplayStyle.DEFAULT: 0,
            DisplayStyle.DIM: curses.A_DIM,
            DisplayStyle.STATUS: curses.A_REVERSE,
            DisplayStyle.GUIDELINE: curses.A_REVERSE,
        }
        try:
            curses.start_color()
            curses.use_default_colors()
            curses.init_pair(1, curses.COLOR_CYAN, -1)
            curses.init_pair(2, curses.COLOR_GREEN, -1)
            curses.init_pair(3, curses.COLOR_YELLOW, -1)
            self._attributes.update({
                DisplayStyle.KEYWORD: curses.color_pair(1),
                DisplayStyle.COMMENT: curses.color_pair(2),
                DisplayStyle.NUMBER: curses.color_pair(3),
            })
        except curses.error:
            self._attributes.update({
                DisplayStyle.KEYWORD: 0,
                DisplayStyle.COMMENT: 0,
                DisplayStyle.NUMBER: 0,
            })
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

    def clear(self):
        self.window.erase()

    def write(self, y, x, text, style=DisplayStyle.DEFAULT):
        if not 0 <= y < self.height or x >= self.width:
            return
        attribute = self._attributes.get(style, 0)
        try:
            self.window.addstr(
                y,
                max(0, x),
                text[:max(0, self.width - x)],
                attribute,
            )
        except curses.error:
            pass

    def highlight(self, y, x, style=DisplayStyle.GUIDELINE):
        """Apply a display style to one cell without replacing its character."""
        if not (0 <= y < self.height and 0 <= x < self.width):
            return
        attribute = self._attributes.get(style, 0)
        try:
            self.window.chgat(y, x, 1, attribute)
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
