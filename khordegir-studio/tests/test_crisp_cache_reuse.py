"""A crisp render is reused when only the sound / publish settings change (music, voice, YouTube, sources), and is
redone when the slides change. Renders cached under the old (full content hash) key are picked up, not redone."""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir import finish, provenance as prov  # noqa: E402

YAML = """title: Medieval Christmas
theme: calm
slides:
  - say: The longest night.
music:
  profile: sleep
  level: -14
sources: [a]
"""


def _proj(tmp_path: Path) -> Path:
    p = tmp_path / "ep"
    (p / "img").mkdir(parents=True)
    (p / "img" / "a.jpg").write_bytes(b"x")
    (p / "video.yaml").write_text(YAML, encoding="utf-8")
    return p


def test_sound_and_publish_changes_keep_the_slides_hash(tmp_path):
    p = _proj(tmp_path)
    h = prov.visuals_hash(p)
    (p / "video.yaml").write_text(YAML.replace("level: -14", "level: -20").replace("sources: [a]", "sources: [a, b]")
                                  + "youtube:\n  title: X\n# a comment\n", encoding="utf-8")
    (p / "music").mkdir()
    (p / "music" / "bed.mp3").write_bytes(b"m")
    assert prov.visuals_hash(p) == h


def test_slide_changes_change_the_hash(tmp_path):
    p = _proj(tmp_path)
    h = prov.visuals_hash(p)
    (p / "video.yaml").write_text(YAML.replace("The longest night.", "The shortest day."), encoding="utf-8")
    assert prov.visuals_hash(p) != h
    h2 = prov.visuals_hash(p)
    time.sleep(0.01)
    (p / "img" / "a.jpg").write_bytes(b"xy")
    assert prov.visuals_hash(p) != h2


def test_render_reuses_legacy_cached_visuals(tmp_path, monkeypatch):
    p = _proj(tmp_path)
    plan = {"pdir": p, "start": 1, "end": 1, "durations": {1: 5.0}, "note": ""}
    monkeypatch.setattr(finish, "rerender_plan", lambda rec, project=None: plan)
    import khordegir.reel as reel
    calls = []
    monkeypatch.setattr(reel, "render_reel", lambda *a, **k: calls.append(1))
    old = prov.cache_dir(p, "visuals") / (finish._visuals_key(p, 1, 1, {1: 5.0}, 18, legacy=True) + ".visuals.mp4")
    old.write_bytes(b"crisp")
    r = finish.render_visuals(tmp_path / "take.mp4", str(p), 18)
    assert calls == []
    assert Path(r["visuals"]).read_bytes() == b"crisp"
    # and a music change afterwards still hits the cache
    (p / "video.yaml").write_text(YAML.replace("profile: sleep", "profile: calm"), encoding="utf-8")
    r2 = finish.render_visuals(tmp_path / "take.mp4", str(p), 18)
    assert calls == [] and r2["visuals"] == r["visuals"]
