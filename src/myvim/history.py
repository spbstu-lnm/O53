"""Singleton command history."""

class CommandHistory:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.entries = []
        return cls._instance

    def add(self, command):
        if command and (not self.entries or self.entries[-1] != command):
            self.entries.append(command)

    def clear(self): self.entries.clear()
