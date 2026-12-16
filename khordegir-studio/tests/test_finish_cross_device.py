"""Finish moves files from the system temp folder into the project; that must work across disks (EXDEV)."""
import errno
from pathlib import Path

from khordegir import finish


def test_move_falls_back_to_copy_across_devices(tmp_path, monkeypatch):
    src = tmp_path / "a" / "stitched.beats.json"; src.parent.mkdir(); src.write_text('{"ok": 1}')
    dst = tmp_path / "b" / "take-final.beats.json"; dst.parent.mkdir()
    real = Path.replace

    def fake_replace(self, target):
        if self == src:
            raise OSError(errno.EXDEV, "Invalid cross-device link")
        return real(self, target)

    monkeypatch.setattr(Path, "replace", fake_replace)
    finish._move(src, dst)
    assert dst.read_text() == '{"ok": 1}' and not src.exists()
    assert not list(dst.parent.glob(".moving-*"))


def test_move_missing_sidecar_is_a_no_op(tmp_path):
    finish._move(tmp_path / "nope.json", tmp_path / "x.json")
    assert not (tmp_path / "x.json").exists()


def test_move_other_errors_still_raise(tmp_path, monkeypatch):
    src = tmp_path / "s.json"; src.write_text("1")
    monkeypatch.setattr(Path, "replace", lambda self, t: (_ for _ in ()).throw(OSError(errno.EACCES, "denied")))
    try:
        finish._move(src, tmp_path / "d.json")
    except OSError as e:
        assert e.errno == errno.EACCES
    else:
        raise AssertionError("expected OSError")
