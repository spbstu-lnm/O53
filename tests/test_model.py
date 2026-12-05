from myvim.model import EditorModel
from myvim.strings import ByteString


def test_bytestring_one_byte_values():
    value = ByteString(b"abc\xff")
    assert len(value) == 4
    assert value.to_bytes() == b"abc\xff"


def test_insert_newline_and_backspace():
    model = EditorModel()
    model.insert_bytes(b"abcd")
    model.move(0, 2)
    model.insert_newline()
    assert [row.to_bytes() for row in model.lines] == [b"ab", b"cd"]
    model.backspace()
    assert [row.to_bytes() for row in model.lines] == [b"abcd"]
    assert (model.cursor_line, model.cursor_column) == (0, 2)


def test_save_open_preserves_bytes_and_newline(tmp_path):
    source, target = tmp_path / "source.txt", tmp_path / "target.txt"
    source.write_bytes(b"one\nsecond\xff\n")
    model = EditorModel(str(source))
    model.save(str(target))
    assert target.read_bytes() == source.read_bytes()


def test_save_open_without_final_newline(tmp_path):
    source, target = tmp_path / "source.txt", tmp_path / "target.txt"
    source.write_bytes(b"one\ntwo")
    model = EditorModel(str(source))
    model.save(str(target))
    assert target.read_bytes() == b"one\ntwo"


def test_search_forward_and_backward():
    model = EditorModel()
    model.lines = [ByteString(b"alpha"), ByteString(b"beta"), ByteString(b"gamma")]
    model.move(0, 0)
    assert model.search(b"beta", True)
    assert model.search(b"alpha", False)
    assert (model.cursor_line, model.cursor_column) == (0, 0)


def test_delete_word_includes_following_spaces():
    model = EditorModel()
    model.lines = [ByteString(b"hello   world")]
    model.delete_word()
    assert model.current_line.to_bytes() == b"world"


def test_undo_and_revert(tmp_path):
    model = EditorModel()
    model.insert_bytes(b"before")
    model.save(str(tmp_path / "saved.txt"))
    model.insert_bytes(b" after")
    model.undo()
    assert model.current_line.to_bytes() == b"before"
    model.insert_bytes(b"!")
    model.revert()
    assert model.current_line.to_bytes() == b"before"
    assert not model.modified


def test_large_file_over_512_kib_is_preserved(tmp_path):
    source = tmp_path / "large.txt"
    target = tmp_path / "large-copy.txt"
    payload = (b"0123456789abcdef" * 4096) + b"\\n" + (b"line\\n" * 12000)
    assert len(payload) > 512 * 1024
    source.write_bytes(payload)
    model = EditorModel(str(source))
    model.save(str(target))
    assert target.stat().st_size == len(payload)
    assert target.read_bytes() == payload


def test_undo_line_restores_checkpoint_without_undoing_other_lines():
    model = EditorModel()
    model.lines = [ByteString(b"first"), ByteString(b"second")]
    model.move(1, 0)
    model.insert_bytes(b" changed")
    model.undo_line()
    assert model.lines[0].to_bytes() == b"first"
    assert model.lines[1].to_bytes() == b"second"
    assert not model.modified
