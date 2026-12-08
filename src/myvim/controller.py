"""Controller translates keys to model actions and command objects."""

import curses

from .commands import (
    ForceQuitCommand,
    HelpCommand,
    ModelActionCommand,
    NumberCommand,
    OpenCommand,
    QuitCommand,
    RevertCommand,
    SaveCommand,
    SetLineGuideCommand,
    SyntaxCommand,
    ToggleNumberCommand,
    WriteQuitCommand,
)
from .history import CommandHistory


class EditorController:
    def __init__(self, model, view):
        self.model = model
        self.view = view
        self.history = CommandHistory()
        self.mode = "NORMAL"
        self.command_buffer = ""
        self.search_buffer = ""
        self.pending = ""
        self.last_search = b""
        self.last_search_forward = True
        self.commands = {
            "w": SaveCommand(),
            "o": OpenCommand(),
            "number": NumberCommand(),
            "set num": ToggleNumberCommand(),
            "set": SetLineGuideCommand(),
            "sy": SyntaxCommand(),
            "h": HelpCommand(),
            "q": QuitCommand(),
            "q!": ForceQuitCommand(),
            "x": WriteQuitCommand(),
            "wq!": WriteQuitCommand(),
            "e!": RevertCommand(),
        }

    def _execute_action(self, method_name, *args):
        command = ModelActionCommand(method_name, *args)
        result = command.execute(self)
        self.history.add(command)
        return result

    def _move_page(self, direction):
        self._execute_action(
            "move_vertical",
            direction * self.view.page_height,
        )

    def _insert_mode(self, mode="INSERT"):
        self.mode = mode
        self.view.set_message(f"-- {mode} --")

    def _run_ex(self, raw):
        command = raw.strip()
        if not command:
            self.mode = "NORMAL"
            return

        self.history.add(command)
        if command == "set num":
            self.commands[command].execute(self)
            self.mode = "NORMAL"
            return

        if command.isdigit() and int(command) > 0:
            self._execute_action("move", int(command) - 1, 0)
            self.mode = "NORMAL"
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

        if self.mode not in ("HELP", "QUIT"):
            self.mode = "NORMAL"

    def handle_key(self, key):
        mode = self.mode
        if mode == "QUIT":
            return
        if mode == "HELP":
            if key in (27, ord("q")):
                self.mode = "NORMAL"
        elif mode == "COMMAND":
            self._command_key(key)
        elif mode in ("SEARCH_FORWARD", "SEARCH_BACKWARD"):
            self._search_key(key)
        elif mode == "INSERT":
            self._insert_key(key)
        elif mode == "REPLACE":
            self._replace_key(key)
        else:
            self._normal_key(key)

    def _command_key(self, key):
        if key == 27:
            self.mode = "NORMAL"
            self.command_buffer = ""
        elif key in (10, 13, curses.KEY_ENTER):
            command = self.command_buffer
            self.command_buffer = ""
            try:
                self._run_ex(command)
            except (OSError, ValueError, IndexError) as error:
                self.view.set_message(str(error))
                self.mode = "NORMAL"
        elif key in (curses.KEY_BACKSPACE, 127, 8):
            self.command_buffer = self.command_buffer[:-1]
        elif 32 <= key <= 255:
            self.command_buffer += chr(key)

    def _search_key(self, key):
        if key == 27:
            self.mode = "NORMAL"
            self.search_buffer = ""
        elif key in (10, 13, curses.KEY_ENTER):
            needle = self.search_buffer.encode("latin-1")
            forward = self.mode == "SEARCH_FORWARD"
            self.last_search = needle
            self.last_search_forward = forward
            self.search_buffer = ""

            if not self._execute_action("search", needle, forward, True):
                self.view.set_message("Pattern not found")
            else:
                self.view.set_message("")
            self.mode = "NORMAL"
        elif key in (curses.KEY_BACKSPACE, 127, 8):
            self.search_buffer = self.search_buffer[:-1]
        elif 32 <= key <= 255:
            self.search_buffer += chr(key)

    def _insert_key(self, key):
        if key == 27:
            self.mode = "NORMAL"
            self.view.set_message("")
        elif key == curses.KEY_RIGHT:
            self._execute_action("move_horizontal", 1)
        elif key == curses.KEY_LEFT:
            self._execute_action("move_horizontal", -1)
        elif key == curses.KEY_UP:
            self._execute_action("move_vertical", -1)
        elif key == curses.KEY_DOWN:
            self._execute_action("move_vertical", 1)
        elif key == curses.KEY_PPAGE:
            self._move_page(-1)
        elif key == curses.KEY_NPAGE:
            self._move_page(1)
        elif key in (curses.KEY_BACKSPACE, 127, 8):
            self._execute_action("backspace")
        elif key in (10, 13, curses.KEY_ENTER):
            self._execute_action("insert_newline")
        elif key == 9:
            self._execute_action("insert_bytes", b"\t")
        elif 32 <= key <= 255:
            self._execute_action("insert_bytes", bytes([key]))

    def _replace_key(self, key):
        if key == 27:
            self.mode = "NORMAL"
        elif 32 <= key <= 255:
            self._execute_action("replace_char", key)
            self.mode = "NORMAL"

    def _normal_key(self, key):
        if self.pending == "g" and key == ord("g"):
            self._execute_action("move", 0, 0)
            self.pending = ""
            return

        if self.pending == "d" and key == ord("d"):
            self._execute_action("delete_line")
            self.pending = ""
            return

        if self.pending == "d" and key == ord("i"):
            self.pending = "di"
            return

        if self.pending == "di" and key == ord("w"):
            self._execute_action("delete_word")
            self.pending = ""
            return

        if self.pending == "y" and key == ord("y"):
            self._execute_action("copy_line")
            self.pending = ""
            return

        if self.pending == "y" and key == ord("w"):
            self._execute_action("copy_word")
            self.pending = ""
            return

        if self.pending.isdigit():
            if key == ord("G"):
                self._execute_action("move", int(self.pending) - 1, 0)
                self.pending = ""
                return
            if ord("0") <= key <= ord("9"):
                self.pending += chr(key)
                return
            self.pending = ""

        # A non-matching key starts a fresh command after abandoning
        # an incomplete multi-key prefix (g, d, di, or y).
        if self.pending:
            self.pending = ""

        if key == ord(":"):
            self.mode = "COMMAND"
            self.command_buffer = ""
        elif key == ord("/"):
            self.mode = "SEARCH_FORWARD"
            self.search_buffer = ""
        elif key == ord("?"):
            self.mode = "SEARCH_BACKWARD"
            self.search_buffer = ""
        elif key in (curses.KEY_RIGHT, ord("l")):
            self._execute_action("move_horizontal", 1)
        elif key in (curses.KEY_LEFT, ord("h")):
            self._execute_action("move_horizontal", -1)
        elif key in (curses.KEY_UP, ord("k")):
            self._execute_action("move_vertical", -1)
        elif key in (curses.KEY_DOWN, ord("j")):
            self._execute_action("move_vertical", 1)
        elif key in (ord("0"), ord("^")):
            self._execute_action("line_start")
        elif key == ord("$"):
            self._execute_action("line_end")
        elif key == ord("w"):
            self._execute_action("word_end")
        elif key == ord("b"):
            self._execute_action("word_start")
        elif key == ord("i"):
            self._insert_mode()
        elif key == ord("I"):
            self._execute_action("line_start")
            self._insert_mode()
        elif key == ord("A"):
            self._execute_action(
                "move",
                self.model.cursor_line,
                len(self.model.current_line),
            )
            self._insert_mode()
        elif key == ord("o"):
            self._execute_action("open_line_below")
            self._insert_mode()
        elif key == ord("S"):
            self._execute_action("clear_line")
            self._insert_mode()
        elif key == ord("r"):
            self._insert_mode("REPLACE")
        elif key == ord("x"):
            self._execute_action("delete_char")
        elif key == ord("d"):
            self.pending = "d"
        elif key == ord("y"):
            self.pending = "y"
        elif key == ord("p"):
            self._execute_action("paste")
        elif key == ord("u"):
            self._execute_action("undo")
        elif key == ord("U"):
            self._execute_action("undo_line")
        elif key == ord("n") and self.last_search:
            if not self._execute_action(
                "search",
                self.last_search,
                self.last_search_forward,
                False,
            ):
                self.view.set_message("Pattern not found")
        elif key == ord("N") and self.last_search:
            if not self._execute_action(
                "search",
                self.last_search,
                not self.last_search_forward,
                False,
            ):
                self.view.set_message("Pattern not found")
        elif key == curses.KEY_PPAGE:
            self._move_page(-1)
        elif key == curses.KEY_NPAGE:
            self._move_page(1)
        elif key == ord("g"):
            self.pending = "g"
        elif key == ord("G"):
            self._execute_action("move", self.model.line_count - 1, 0)
        elif ord("1") <= key <= ord("9"):
            self.pending = chr(key)
        else:
            self.pending = ""

    def _input_text(self):
        if self.mode == "COMMAND":
            return self.command_buffer
        if self.mode in ("SEARCH_FORWARD", "SEARCH_BACKWARD"):
            return self.search_buffer
        return ""

    def run(self):
        while self.mode != "QUIT":
            self.view.draw(self.mode, self._input_text())
            try:
                key = self.view.read_key()
            except KeyboardInterrupt:
                if self.model.modified:
                    self.view.set_message(
                        "Unsaved changes: use :q! to discard"
                    )
                    continue
                break
            self.handle_key(key)
