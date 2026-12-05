"""Adapter isolating curses calls from the MVC components."""

import curses


class CursesAdapter:
    CURSOR_STYLES = {
        ("block", True): 1,  # Blinking block.
        ("block", False): 2,  # Steady block.
        ("line", True): 5,  # Blinking vertical bar.
        ("line", False): 6,  # Steady vertical bar.
    }

    def __init__(self, window):
        self.window = window
        self.refresh_size()
        self._cursor_style_code = None
        try:
            self._cursor_style_capability = curses.tigetstr("Ss")
            self._cursor_reset_capability = curses.tigetstr("Se")
        except curses.error:
            self._cursor_style_capability = None
            self._cursor_reset_capability = None

    def refresh_size(self):
        self.height, self.width = self.window.getmaxyx()

    def read_key(self): return self.window.getch()
    def clear(self): self.window.erase()

    def write(self, y, x, text, attr=0):
        if not 0 <= y < self.height or x >= self.width: return
        try:
            self.window.addstr(y, max(0, x), text[:max(0, self.width-x)], attr)
        except curses.error:
            pass

    def move_cursor(self, y, x):
        if self.height and self.width:
            self.window.move(min(max(y, 0), self.height-1), min(max(x, 0), self.width-1))

    def set_cursor_style(self, shape, blink=True):
        """Set a blinking block or vertical-bar cursor when terminfo supports it."""
        style_code = self.CURSOR_STYLES.get((shape, blink))
        if style_code is None or style_code == self._cursor_style_code:
            return
        if self._cursor_style_capability is None:
            return
        try:
            sequence = curses.tparm(self._cursor_style_capability, style_code)
            if sequence:
                curses.putp(sequence)
                self._cursor_style_code = style_code
        except (curses.error, TypeError):
            pass

    def reset_cursor_style(self):
        """Restore the terminal's default steady block cursor."""
        try:
            if self._cursor_reset_capability is not None:
                curses.putp(self._cursor_reset_capability)
                self._cursor_style_code = 2
            elif self._cursor_style_capability is not None:
                curses.putp(curses.tparm(self._cursor_style_capability, 2))
                self._cursor_style_code = 2
        except (curses.error, TypeError):
            pass

    def show_cursor(self, visible):
        try: curses.curs_set(1 if visible else 0)
        except curses.error: pass

    def refresh(self): self.window.refresh()
