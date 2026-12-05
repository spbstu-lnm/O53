"""Curses view, including status line and lightweight syntax coloring."""

import curses
import re

from .curses_adapter import CursesAdapter


class EditorView:
    def __init__(self, window, model):
        self.ui = CursesAdapter(window)
        self.model = model
        self.top_line = 0
        self.mode = "NORMAL"
        self.status_message = ""
        self.command_buffer = ""
        self.search_buffer = ""
        try:
            curses.start_color()
            curses.use_default_colors()
            curses.init_pair(1, curses.COLOR_CYAN, -1)
            curses.init_pair(2, curses.COLOR_GREEN, -1)
            curses.init_pair(3, curses.COLOR_YELLOW, -1)
        except curses.error:
            pass

    def set_message(self, message): self.status_message = message

    def _segments(self, text):
        if not self.model.syntax_highlight: return [(text, 0)]
        pattern = re.compile(r"(#.*$|\b(?:def|class|return|if|else|elif|for|while|import|from|True|False|None)\b|\b\d+\b|'[^']*'|\"[^\"]*\")")
        parts, pos = [], 0
        for match in pattern.finditer(text):
            if match.start() > pos: parts.append((text[pos:match.start()], 0))
            token = match.group()
            color = 2 if token.startswith("#") else 1 if token[0].isalpha() else 3
            parts.append((token, curses.color_pair(color)))
            pos = match.end()
        if pos < len(text): parts.append((text[pos:], 0))
        return parts

    def draw(self):
        self.ui.refresh_size()
        self.ui.clear()
        height, width = self.ui.height, self.ui.width
        if height < 2 or width < 8:
            self.ui.write(0, 0, "Terminal too small")
            self.ui.refresh()
            return
        visible = height-1
        if self.model.cursor_line < self.top_line: self.top_line = self.model.cursor_line
        if self.model.cursor_line >= self.top_line+visible: self.top_line = self.model.cursor_line-visible+1
        for screen_row in range(visible):
            index = self.top_line+screen_row
            if index >= self.model.line_count: break
            text = self.model.lines[index].to_bytes().decode("latin-1")
            prefix = f"{index+1:>5} " if self.model.numbered else ""
            self.ui.write(screen_row, 0, prefix, curses.A_DIM)
            column = len(prefix)
            for part, attr in self._segments(text):
                self.ui.write(screen_row, column, part, attr)
                column += len(part)

        name = self.model.filename or "[No Name]"
        status = (f" {self.mode}  {name}  {self.model.cursor_line+1}/"
                  f"{self.model.line_count}  col {self.model.cursor_column+1} "
                  f"{'[+]' if self.model.modified else ''}")
        self.ui.write(height-1, 0, status.ljust(width)[:width], curses.A_REVERSE)
        if self.status_message: self.ui.write(height-1, 0, self.status_message[:width], curses.A_REVERSE)

        if self.mode in ("COMMAND", "SEARCH_FORWARD", "SEARCH_BACKWARD"):
            prompt = ":" if self.mode == "COMMAND" else "/" if self.mode == "SEARCH_FORWARD" else "?"
            value = self.command_buffer if self.mode == "COMMAND" else self.search_buffer
            self.ui.write(height-1, 0, (prompt+value)[:width], curses.A_REVERSE)
            self.ui.move_cursor(height-1, min(len(prompt+value), width-1))
        elif self.mode == "HELP":
            help_text = [
                "MyVim help: press q or ESC to close",
                "Navigation: arrows, h j k l, ^ 0 $, w b gg G NG, PgUp PgDn",
                "Edit: i I A o S r x diw dd yy yw p u U",
                "Search: /text<Enter>, ?text<Enter>, n, N",
                "Ex: :o file, :w [file], :x, :wq!, :q, :q!, :e!, :number",
                "Options: :set num, :sy, :h",
            ]
            for y, line in enumerate(help_text[:visible]): self.ui.write(y, 0, line[:width])
            self.ui.show_cursor(False)
        else:
            offset = 5 if self.model.numbered else 0
            self.ui.move_cursor(self.model.cursor_line-self.top_line, self.model.cursor_column+offset)
        self.ui.show_cursor(True if self.mode != "HELP" else False)
        self.ui.refresh()
