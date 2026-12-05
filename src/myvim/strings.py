"""One-byte string adapter backed by the OOP51 MyString class."""

try:
    from mystring import MyString as NativeMyString
except ImportError:
    NativeMyString = None


class Fallback:
    def __init__(self, value=b""):
        self.data = bytearray(value)

    def __len__(self): return len(self.data)
    def to_bytes(self): return bytes(self.data)
    def insert_bytes(self, i, value): self.data[i:i] = value
    def erase(self, i, n): del self.data[i:i+n]
    def replace_bytes(self, i, n, value): self.data[i:i+n] = value
    def find_bytes(self, value, i=0): return bytes(self.data).find(value, i)
    def clear(self): self.data.clear()


class ByteString:
    """Mutable byte string, using native MyString after the extension is built."""

    def __init__(self, value=b""):
        raw = value.encode("latin-1") if isinstance(value, str) else bytes(value)
        if NativeMyString:
            if b"\0" in raw:
                raise ValueError("MyString cannot represent embedded NUL bytes")
            self.value = NativeMyString(raw)
        else:
            self.value = Fallback(raw)

    def __len__(self): return len(self.value)

    def to_bytes(self):
        if NativeMyString and isinstance(self.value, NativeMyString):
            return bytes(self.value.to_bytes())
        return self.value.to_bytes()

    def insert(self, index, value):
        raw = value.encode("latin-1") if isinstance(value, str) else bytes(value)
        if not 0 <= index <= len(self):
            raise IndexError("insert index out of range")
        if NativeMyString and isinstance(self.value, NativeMyString) and b"\0" in raw:
            raise ValueError("MyString cannot represent embedded NUL bytes")
        self.value.insert_bytes(index, raw)

    def erase(self, index, count):
        if index < 0 or count < 0 or index + count > len(self):
            raise IndexError("erase range out of range")
        self.value.erase(index, count)

    def replace(self, index, count, value):
        raw = value.encode("latin-1") if isinstance(value, str) else bytes(value)
        if index < 0 or count < 0 or index + count > len(self):
            raise IndexError("replace range out of range")
        if NativeMyString and isinstance(self.value, NativeMyString) and b"\0" in raw:
            raise ValueError("MyString cannot represent embedded NUL bytes")
        self.value.replace_bytes(index, count, raw)

    def clear(self): self.value.clear()

    def find(self, value, start=0):
        raw = value.encode("latin-1") if isinstance(value, str) else bytes(value)
        if not 0 <= start <= len(self):
            raise IndexError("search index out of range")
        if NativeMyString and isinstance(self.value, NativeMyString):
            if b"\0" in raw: return -1
            return self.value.find_bytes(raw, start)
        return self.value.find_bytes(raw, start)


class StringOperations:
    """Decorator that adds word operations without modifying MyString."""

    def __init__(self, wrapped): self.wrapped = wrapped

    def word_bounds(self, index):
        data = self.wrapped.to_bytes()
        if not data: return 0, 0
        is_word = lambda c: chr(c).isalnum() or c == ord("_")
        i = min(max(index, 0), len(data)-1)
        while i < len(data) and not is_word(data[i]): i += 1
        if i == len(data): return len(data), len(data)
        start = end = i
        while start and is_word(data[start-1]): start -= 1
        while end < len(data) and is_word(data[end]): end += 1
        return start, end
