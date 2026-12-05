"""Singleton command history."""


class CommandHistory:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.entries = []
        return cls._instance

    def add(self, command):
        value = str(command)
        if value and (not self.entries or self.entries[-1] != value):
            self.entries.append(value)

    def clear(self):
        self.entries.clear()
