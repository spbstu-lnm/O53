"""Controller translates keys to model actions and command objects."""

import curses

from .commands import (
    ForceQuitCommand, HelpCommand, NumberCommand, OpenCommand, QuitCommand,
    RevertCommand, SaveCommand, SyntaxCommand, ToggleNumberCommand, WriteQuitCommand,
)
from .history import CommandHistory


class EditorController:
    def __init__(self, model, view):
        self.model, self.view = model, view
        self.history = CommandHistory()
        self.pending = ""
        self.last_search = b""
        self.last_search_forward = True
        self.commands = {
            "w": SaveCommand(), "o": OpenCommand(), "number": NumberCommand(),
            "set num": ToggleNumberCommand(), "sy": SyntaxCommand(), "h": HelpCommand(),
            "q": QuitCommand(), "q!": ForceQuitCommand(), "x": WriteQuitCommand(),
            "wq!": WriteQuitCommand(), "e!": RevertCommand(),
        }

    def _insert_mode(self, mode="INSERT"):
        self.view.mode = mode
        self.view.set_message(f"-- {mode} --")

    def _run_ex(self, raw):
        command = raw.strip()
        if not command: self.view.mode = "NORMAL"; return
        self.history.add(command)
        if command == "set num":
            self.commands[command].execute(self)
            self.view.mode = "NORMAL"
            return
        if command.isdigit() and int(command) > 0:
            self.model.move(int(command) - 1, 0)
            self.view.mode = "NORMAL"
            return
        if command == "wq!":
            self.commands[command].execute(self)
            return
        parts = command.split(maxsplit=1)
        name = parts[0]
        argument = parts[1] if len(parts) > 1 else ""
        if name == "w" and argument:
            self.commands["w"].execute(self, argument)
        elif name in self.commands:
            self.commands[name].execute(self, argument)
        else:
            raise ValueError(f"Not an editor command: {command}")
        if self.view.mode not in ("HELP", "QUIT"): self.view.mode = "NORMAL"

    def handle_key(self, key):
        mode = self.view.mode
        if mode == "QUIT": return
        if mode == "HELP":
            if key in (27, ord("q")): self.view.mode = "NORMAL"
        elif mode == "COMMAND": self._command_key(key)
        elif mode in ("SEARCH_FORWARD", "SEARCH_BACKWARD"): self._search_key(key)
        elif mode == "INSERT": self._insert_key(key)
        elif mode == "REPLACE": self._replace_key(key)
        else: self._normal_key(key)

    def _command_key(self, key):
        if key == 27:
            self.view.mode = "NORMAL"; self.view.command_buffer = ""
        elif key in (10, 13, curses.KEY_ENTER):
            command = self.view.command_buffer
            self.view.command_buffer = ""
            try: self._run_ex(command)
            except (OSError, ValueError, IndexError) as error:
                self.view.set_message(str(error)); self.view.mode = "NORMAL"
        elif key in (curses.KEY_BACKSPACE, 127, 8): self.view.command_buffer = self.view.command_buffer[:-1]
        elif 32 <= key <= 255: self.view.command_buffer += chr(key)

    def _search_key(self, key):
        if key == 27:
            self.view.mode = "NORMAL"; self.view.search_buffer = ""
        elif key in (10, 13, curses.KEY_ENTER):
            needle = self.view.search_buffer.encode("latin-1")
            forward = self.view.mode == "SEARCH_FORWARD"
            self.last_search, self.last_search_forward = needle, forward
            self.view.search_buffer = ""
            if not self.model.search(needle, forward, include_cursor=True):
                self.view.set_message("Pattern not found")
            else: self.view.set_message("")
            self.view.mode = "NORMAL"
        elif key in (curses.KEY_BACKSPACE, 127, 8): self.view.search_buffer = self.view.search_buffer[:-1]
        elif 32 <= key <= 255: self.view.search_buffer += chr(key)

    def _insert_key(self, key):
        if key == 27: self.view.mode = "NORMAL"; self.view.set_message("")
        elif key in (curses.KEY_BACKSPACE, 127, 8): self.model.backspace()
        elif key in (10, 13, curses.KEY_ENTER): self.model.insert_newline()
        elif key == 9: self.model.insert_bytes(b"\t")
        elif 32 <= key <= 255: self.model.insert_bytes(bytes([key]))

    def _replace_key(self, key):
        if key == 27: self.view.mode = "NORMAL"
        elif 32 <= key <= 255:
            self.model.replace_char(key)
            self.view.mode = "NORMAL"

    def _normal_key(self, key):
        if self.pending == "g" and key == ord("g"):
            self.model.move(0, 0); self.pending = ""; return
        if self.pending == "d" and key == ord("d"):
            self.model.delete_line(); self.pending = ""; return
        if self.pending == "d" and key == ord("i"):
            self.pending = "di"; return
        if self.pending == "di" and key == ord("w"):
            self.model.delete_word(); self.pending = ""; return
        if self.pending == "y" and key == ord("y"):
            self.model.copy_line(); self.pending = ""; return
        if self.pending == "y" and key == ord("w"):
            self.model.copy_word(); self.pending = ""; return
        if self.pending.isdigit():
            if key == ord("G"):
                self.model.move(int(self.pending)-1, 0); self.pending = ""; return
            if ord("0") <= key <= ord("9"):
                self.pending += chr(key); return
            self.pending = ""

        if key == ord(":"):
            self.view.mode = "COMMAND"; self.view.command_buffer = ""
        elif key == ord("/"):
            self.view.mode = "SEARCH_FORWARD"; self.view.search_buffer = ""
        elif key == ord("?"):
            self.view.mode = "SEARCH_BACKWARD"; self.view.search_buffer = ""
        elif key in (curses.KEY_RIGHT, ord("l")): self.model.move_horizontal(1)
        elif key in (curses.KEY_LEFT, ord("h")): self.model.move_horizontal(-1)
        elif key in (curses.KEY_UP, ord("k")): self.model.move_vertical(-1)
        elif key in (curses.KEY_DOWN, ord("j")): self.model.move_vertical(1)
        elif key in (ord("0"), ord("^")): self.model.line_start()
        elif key == ord("$"): self.model.line_end()
        elif key == ord("w"): self.model.word_end()
        elif key == ord("b"): self.model.word_start()
        elif key == ord("i"): self._insert_mode()
        elif key == ord("I"): self.model.line_start(); self._insert_mode()
        elif key == ord("A"): self.model.move(self.model.cursor_line, len(self.model.current_line)); self._insert_mode()
        elif key == ord("o"): self.model.open_line_below(); self._insert_mode()
        elif key == ord("S"): self.model.clear_line(); self._insert_mode()
        elif key == ord("r"): self._insert_mode("REPLACE")
        elif key == ord("x"): self.model.delete_char()
        elif key == ord("d"): self.pending = "d"
        elif key == ord("y"): self.pending = "y"
        elif key == ord("p"): self.model.paste()
        elif key == ord("u"): self.model.undo()
        elif key == ord("U"): self.model.undo_line()
        elif key == ord("n") and self.last_search:
            if not self.model.search(self.last_search, self.last_search_forward, False):
                self.view.set_message("Pattern not found")
        elif key == ord("N") and self.last_search:
            if not self.model.search(self.last_search, not self.last_search_forward, False):
                self.view.set_message("Pattern not found")
        elif key == curses.KEY_PPAGE: self.model.move_vertical(-max(1, self.view.ui.height-2))
        elif key == curses.KEY_NPAGE: self.model.move_vertical(max(1, self.view.ui.height-2))
        elif key == ord("g"): self.pending = "g"
        elif key == ord("G"): self.model.move(self.model.line_count-1, 0)
        elif ord("1") <= key <= ord("9"): self.pending = chr(key)
        else: self.pending = ""

    def run(self):
        while self.view.mode != "QUIT":
            self.view.draw()
            try: key = self.view.ui.read_key()
            except KeyboardInterrupt:
                if self.model.modified:
                    self.view.set_message("Unsaved changes: use :q! to discard")
                    continue
                break
            self.handle_key(key)
