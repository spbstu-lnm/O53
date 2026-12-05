"""One-byte string adapter backed by the OOP51 MyString class."""

try:
    from mystring import MyString as NativeMyString
except ImportError:
    NativeMyString = None


def _as_bytes(value):
    return value.encode("latin-1") if isinstance(value, str) else bytes(value)


def _reject_embedded_nul(value):
    if b"\0" in value:
        raise ValueError("MyString cannot represent embedded NUL bytes")


class Fallback:
    """Pure-Python implementation used when the native extension is unavailable."""

    def __init__(self, value=b""):
        self.data = bytearray(value)

    def __len__(self):
        return len(self.data)

    def to_bytes(self):
        return bytes(self.data)

    def insert_bytes(self, index, value):
        self.data[index:index] = value

    def erase(self, index, count):
        del self.data[index:index + count]

    def replace_bytes(self, index, count, value):
        self.data[index:index + count] = value

    def find_bytes(self, value, index=0):
        return bytes(self.data).find(value, index)

    def clear(self):
        self.data.clear()


class ByteString:
    """Mutable byte string, using native MyString after the extension is built."""

    def __init__(self, value=b""):
        raw = _as_bytes(value)
        _reject_embedded_nul(raw)
        self.value = NativeMyString(raw) if NativeMyString else Fallback(raw)

    def __len__(self):
        return len(self.value)

    def to_bytes(self):
        return bytes(self.value.to_bytes())

    def insert(self, index, value):
        raw = _as_bytes(value)
        if not 0 <= index <= len(self):
            raise IndexError("insert index out of range")
        _reject_embedded_nul(raw)
        self.value.insert_bytes(index, raw)

    def erase(self, index, count):
        if index < 0 or count < 0 or index + count > len(self):
            raise IndexError("erase range out of range")
        self.value.erase(index, count)

    def replace(self, index, count, value):
        raw = _as_bytes(value)
        if index < 0 or count < 0 or index + count > len(self):
            raise IndexError("replace range out of range")
        _reject_embedded_nul(raw)
        self.value.replace_bytes(index, count, raw)

    def clear(self):
        self.value.clear()

    def find(self, value, start=0):
        raw = _as_bytes(value)
        if not 0 <= start <= len(self):
            raise IndexError("search index out of range")
        if b"\0" in raw:
            return -1
        return self.value.find_bytes(raw, start)


class StringOperations:
    """Decorator that adds word operations without modifying MyString."""

    def __init__(self, wrapped):
        self.wrapped = wrapped

    def word_bounds(self, index):
        data = self.wrapped.to_bytes()
        if not data:
            return 0, 0

        is_word = lambda character: chr(character).isalnum() or character == ord("_")
        position = min(max(index, 0), len(data) - 1)

        while position < len(data) and not is_word(data[position]):
            position += 1
        if position == len(data):
            return len(data), len(data)

        start = end = position
        while start and is_word(data[start - 1]):
            start -= 1
        while end < len(data) and is_word(data[end]):
            end += 1
        return start, end
