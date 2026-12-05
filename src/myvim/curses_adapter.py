"""Adapter isolating curses calls from the MVC components."""

import curses


class CursesAdapter:
    def __init__(self, window):
        self.window = window
        self.refresh_size()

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

    def show_cursor(self, visible):
        try: curses.curs_set(1 if visible else 0)
        except curses.error: pass

    def refresh(self): self.window.refresh()
