import pytest

from myvim.model import EditorModel
from myvim.strings import ByteString


def test_bytestring_one_byte_values():
    value = ByteString(b"abc\xff")
    assert len(value) == 4
    assert value.to_bytes() == b"abc\xff"


def test_new_document_uses_extensionless_untitled_name(tmp_path, monkeypatch):
    model = EditorModel()
    assert model.filename == "untitled"

    monkeypatch.chdir(tmp_path)
    model.save()

    assert (tmp_path / "untitled").read_bytes() == b""
    assert not (tmp_path / "untitled.txt").exists()


def test_insert_newline_and_backspace():
    model = EditorModel()
    model.insert_bytes(b"abcd")
    model.move(0, 2)
    model.insert_newline()
    assert [row.to_bytes() for row in model.lines] == [b"ab", b"cd"]
    model.backspace()
    assert [row.to_bytes() for row in model.lines] == [b"abcd"]
    assert (model.cursor_line, model.cursor_column) == (0, 2)


def test_save_open_preserves_bytes_and_final_newline(tmp_path):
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


def test_crlf_round_trip(tmp_path):
    source, target = tmp_path / "source.txt", tmp_path / "target.txt"
    source.write_bytes(b"first\r\nsecond\xff\r\n")
    model = EditorModel(str(source))
    model.save(str(target))
    assert target.read_bytes() == source.read_bytes()


def test_insert_newline_preserves_existing_final_newline(tmp_path):
    source = tmp_path / "source.txt"
    target = tmp_path / "target.txt"
    source.write_bytes(b"first\nsecond\n")

    model = EditorModel(str(source))
    model.move(0, 2)
    model.insert_newline()
    model.save(str(target))

    assert target.read_bytes() == b"fi\nrst\nsecond\n"


def test_open_line_below_preserves_existing_final_newline(tmp_path):
    source = tmp_path / "source.txt"
    target = tmp_path / "target.txt"
    source.write_bytes(b"first\nsecond\n")

    model = EditorModel(str(source))
    model.move(1, 0)
    model.open_line_below()
    model.save(str(target))

    assert target.read_bytes() == b"first\nsecond\n\n"


def test_embedded_nul_is_rejected_by_bytestring():
    with pytest.raises(ValueError, match="embedded NUL"):
        ByteString(b"left\0right")

    value = ByteString(b"abc")
    with pytest.raises(ValueError, match="embedded NUL"):
        value.insert(1, b"\0")
    with pytest.raises(ValueError, match="embedded NUL"):
        value.replace(0, 1, b"\0")
    assert value.find(b"\0") == -1


def test_vertical_motion_restores_preferred_column():
    model = EditorModel()
    model.lines = [ByteString(b"abcdefgh"), ByteString(b"xy"), ByteString(b"12345678")]
    model.move(0, 6)
    model.move_vertical(1)
    assert (model.cursor_line, model.cursor_column) == (1, 2)
    model.move_vertical(1)
    assert (model.cursor_line, model.cursor_column) == (2, 6)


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
    payload = (b"0123456789abcdef\n" * 40000) + (b"line\n" * 12000)
    assert len(payload) > 512 * 1024
    source.write_bytes(payload)
    model = EditorModel(str(source))
    assert model.line_count == 52000
    model.save(str(target))
    assert target.stat().st_size == len(payload)
    assert target.read_bytes() == payload


def test_undo_line_restores_checkpoint_without_undoing_other_lines():
    model = EditorModel()
    model.lines = [ByteString(b"first"), ByteString(b"second")]
    model.saved_state = model._state()
    model.move(1, 0)
    model.insert_bytes(b" changed")
    model.undo_line()
    assert model.lines[0].to_bytes() == b"first"
    assert model.lines[1].to_bytes() == b"second"
    assert not model.modified


def test_undo_line_checkpoint_survives_backspace():
    model = EditorModel()
    model.lines = [ByteString(b"original")]
    model._capture_line_checkpoint()
    model.move(0, len(model.current_line))
    model.insert_bytes(b" change")
    model.backspace()
    model.undo_line()
    assert model.current_line.to_bytes() == b"original"


class RecordingObserver:
    def __init__(self):
        self.snapshots = []

    def on_model_changed(self, snapshot):
        self.snapshots.append(snapshot)


def test_model_publishes_initial_and_updated_snapshots():
    model = EditorModel()
    observer = RecordingObserver()

    model.add_observer(observer)
    assert len(observer.snapshots) == 1
    assert observer.snapshots[-1].lines == (b"",)

    model.insert_bytes(b"hello")
    snapshot = observer.snapshots[-1]
    assert snapshot.lines == (b"hello",)
    assert snapshot.cursor_column == 5
    assert snapshot.modified


def test_model_notifies_observers_when_display_options_change():
    model = EditorModel()
    observer = RecordingObserver()
    model.add_observer(observer)

    model.numbered = True
    assert observer.snapshots[-1].numbered

    model.syntax_highlight = True
    assert observer.snapshots[-1].syntax_highlight


def test_model_can_unregister_observers():
    model = EditorModel()
    observer = RecordingObserver()
    model.add_observer(observer)
    model.remove_observer(observer)

    model.insert_bytes(b"after detach")

    assert len(observer.snapshots) == 1


def test_observer_snapshots_are_immutable():
    from dataclasses import FrozenInstanceError

    model = EditorModel()
    observer = RecordingObserver()
    model.add_observer(observer)

    with pytest.raises(FrozenInstanceError):
        observer.snapshots[0].cursor_line = 5
