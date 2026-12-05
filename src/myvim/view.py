"""Curses view, including status line and lightweight syntax coloring."""

import curses
import re

from .curses_adapter import CursesAdapter


class PlainTextRenderer:
    """Base text renderer."""

    def render(self, text):
        return [(text, 0)]


class SyntaxHighlightingDecorator:
    """Decorator that adds lightweight syntax coloring to a text renderer."""

    TOKEN = re.compile(
        r"""(#.*$|\b(?:def|class|return|if|else|elif|for|while|import|from|"""
        r"""True|False|None)\b|\b\d+\b|'[^']*'|"[^"]*")"""
    )

    def __init__(self, wrapped):
        self.wrapped = wrapped

    def render(self, text):
        parts = []
        position = 0
        for match in self.TOKEN.finditer(text):
            if match.start() > position:
                parts.extend(self.wrapped.render(text[position:match.start()]))
            token = match.group()
            color = 2 if token.startswith("#") else 3 if token[0].isdigit() else 1
            try:
                attribute = curses.color_pair(color)
            except curses.error:
                attribute = 0
            parts.append((token, attribute))
            position = match.end()
        if position < len(text):
            parts.extend(self.wrapped.render(text[position:]))
        return parts


class EditorView:
    TAB_WIDTH = 8
    HELP_TEXT = (
        "MyVim help: press q or ESC to close",
        "Navigation: arrows, h j k l, ^ 0 $, w b gg G NG, PgUp PgDn",
        "Edit: i I A o S r x diw dd yy yw p u U",
        "Search: /text<Enter>, ?text<Enter>, n, N",
        "Ex: :o file, :w [file], :x, :wq!, :q, :q!, :e!, :number",
        "Options: :set num, :set line col, :sy, :h",
    )

    @classmethod
    def _expand_tabs(cls, text, column=0):
        """Expand tabs to spaces using fixed-width tab stops."""
        expanded = []
        for character in text:
            if character == "\t":
                width = cls.TAB_WIDTH - column % cls.TAB_WIDTH
                expanded.append(" " * width)
                column += width
            else:
                expanded.append(character)
                column += 1
        return "".join(expanded), column

    @classmethod
    def _display_column(cls, text, column=0):
        """Return the terminal column after displaying text."""
        for character in text:
            if character == "\t":
                column += cls.TAB_WIDTH - column % cls.TAB_WIDTH
            else:
                column += 1
        return column

    def __init__(self, window, model):
        self.ui = CursesAdapter(window)
        self.model = model
        self.top_line = 0
        self.mode = "NORMAL"
        self.status_message = ""
        self.command_buffer = ""
        self.search_buffer = ""
        self.guideline_column = None
        self.plain_renderer = PlainTextRenderer()
        self.syntax_renderer = SyntaxHighlightingDecorator(self.plain_renderer)
        try:
            curses.start_color()
            curses.use_default_colors()
            curses.init_pair(1, curses.COLOR_CYAN, -1)
            curses.init_pair(2, curses.COLOR_GREEN, -1)
            curses.init_pair(3, curses.COLOR_YELLOW, -1)
        except curses.error:
            pass

    def set_message(self, message):
        self.status_message = message

    def toggle_guideline(self, column):
        """Toggle the vertical guideline at a one-based text column."""
        if self.guideline_column == column:
            self.guideline_column = None
            return False
        self.guideline_column = column
        return True

    def _segments(self, text):
        renderer = self.syntax_renderer if self.model.syntax_highlight else self.plain_renderer
        return renderer.render(text)

    def _draw_help(self):
        """Render help as a separate screen instead of over the file buffer."""
        for row, line in enumerate(self.HELP_TEXT):
            if row >= self.ui.height:
                break
            self.ui.write(row, 0, line[:self.ui.width])

        self.ui.show_cursor(False)
        self.ui.refresh()

    def draw(self):
        self.ui.refresh_size()
        self.ui.clear()
        height, width = self.ui.height, self.ui.width
        if height < 2 or width < 8:
            self.ui.write(0, 0, "Terminal too small")
            self.ui.show_cursor(False)
            self.ui.refresh()
            return
        if self.mode == "HELP":
            self._draw_help()
            return

        command_mode = self.mode in ("COMMAND", "SEARCH_FORWARD", "SEARCH_BACKWARD")
        visible = height - (2 if command_mode else 1)
        if self.model.cursor_line < self.top_line:
            self.top_line = self.model.cursor_line
        if self.model.cursor_line >= self.top_line + visible:
            self.top_line = self.model.cursor_line - visible + 1
        for screen_row in range(visible):
            index = self.top_line + screen_row
            prefix = f"{index+1:>5} " if self.model.numbered else ""
            if index < self.model.line_count:
                text = self.model.lines[index].to_bytes().decode("latin-1")
                self.ui.write(screen_row, 0, prefix, curses.A_DIM)
                text_column = 0
                for part, attr in self._segments(text):
                    expanded, next_column = self._expand_tabs(
                        part,
                        text_column,
                    )
                    self.ui.write(
                        screen_row,
                        len(prefix) + text_column,
                        expanded,
                        attr,
                    )
                    text_column = next_column

            if self.guideline_column is not None:
                guideline_x = len(prefix) + self.guideline_column - 1
                self.ui.highlight(screen_row, guideline_x)

        name = self.model.filename or "untitled"
        status = (f" {self.mode}  {name}  {self.model.cursor_line+1}/"
                  f"{self.model.line_count}  col {self.model.cursor_column+1} "
                  f"{'[+]' if self.model.modified else ''}")
        if self.status_message:
            status += f" | {self.status_message}"
        status_row = height - 2 if command_mode else height - 1
        self.ui.write(status_row, 0, status.ljust(width)[:width], curses.A_REVERSE)

        if command_mode:
            prompt = {
                "COMMAND": ":",
                "SEARCH_FORWARD": "/",
                "SEARCH_BACKWARD": "?",
            }[self.mode]
            value = self.command_buffer if self.mode == "COMMAND" else self.search_buffer
            prompt_text = (prompt + value).ljust(width)[:width]
            self.ui.write(height - 1, 0, prompt_text, curses.A_REVERSE)
            self.ui.move_cursor(height-1, min(len(prompt+value), width-1))
        else:
            offset = (
                len(f"{self.model.cursor_line + 1:>5} ")
                if self.model.numbered
                else 0
            )
            screen_row = self.model.cursor_line - self.top_line
            line_text = self.model.current_line.to_bytes().decode("latin-1")
            screen_column = offset + self._display_column(
                line_text[:self.model.cursor_column]
            )
            self.ui.move_cursor(screen_row, screen_column)

        cursor_visible = self.mode != "HELP"
        if cursor_visible:
            cursor_shape = (
                "line"
                if self.mode in ("INSERT", "COMMAND", "SEARCH_FORWARD", "SEARCH_BACKWARD")
                else "block"
            )
        else:
            cursor_shape = None

        self.ui.show_cursor(cursor_visible)
        self.ui.refresh()
        # Apply the cursor style after curses has flushed the screen update.
        if cursor_shape is not None:
            self.ui.set_cursor_style(cursor_shape, blink=True)

    def restore_terminal_cursor(self):
        self.ui.reset_cursor_style()
