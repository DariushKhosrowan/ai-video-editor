"""Timeline edits (trim, split, ripple delete, cut a range, crop): the edit model, its migration, the Python/JS parity.

The export side (a session with edits finished to an MP4 of the right length, A/V in sync, cropped) is in
tests/test_timeline_edits_export.py.
"""
import copy
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from khordegir import timeline_edits as te

ROOT = Path(__file__).resolve().parents[1]
FX = json.loads((ROOT / "tests" / "fixtures" / "timeline_edits_cases.json").read_text(encoding="utf-8"))


def _apply(e, op):
    name, *a = op
    if name == "split":
        return te.split(e, a[0])
    if name == "delete":
        return te.delete_clip(e, a[0])
    if name == "cut":
        return te.cut_range(e, a[0], a[1])
    if name == "trim":
        return te.trim(e, a[0], a[1], a[2], a[3] if len(a) > 3 else None)
    if name == "trim_to":
        return te.trim_to(e, a[0], a[1])
    if name == "crop":
        return te.set_crop(e, a[0])
    if name == "crop_preset":
        return te.set_crop(e, te.crop_preset(a[0]))
    raise AssertionError(name)


def _clips(e):
    return [[c["part"], c["in"], c["out"]] for c in e["clips"]]


def _py_results():
    parts = te.parts_of(FX["session"])
    out = {"cases": [], "normalize": [], "locate": []}
    for c in FX["cases"]:
        e = te.empty(parts)
        for op in c["ops"]:
            e = _apply(e, op)
        out["cases"].append({"name": c["name"], "clips": _clips(e), "total": te.total(e), "crop": e["crop"]})
    for c in FX["normalize"]:
        m = te.migrate(c["session"])
        out["normalize"].append({"name": c["name"], "clips": _clips(m["edits"]) if m.get("edits") else None,
                                 "identity": te.is_identity(m.get("edits"), te.parts_of(c["session"]))})
    base = te.empty(parts)
    for loc in FX["locate"]:
        out["locate"].append(te.locate(base, loc["t"]))
    return out


@pytest.mark.parametrize("case", FX["cases"], ids=[c["name"] for c in FX["cases"]])
def test_edit_operations(case):
    e = te.empty(te.parts_of(FX["session"]))
    for op in case["ops"]:
        before = copy.deepcopy(e)
        e = _apply(e, op)
        assert before == copy.deepcopy(before)  # pure: the input is never changed
    assert _clips(e) == case["clips"]
    assert te.total(e) == pytest.approx(case["total"], abs=1e-9)
    assert e["crop"] == case["crop"]


@pytest.mark.parametrize("case", FX["normalize"], ids=[c["name"] for c in FX["normalize"]])
def test_normalize_and_migrate(case):
    m = te.migrate(case["session"])
    assert (_clips(m["edits"]) if m.get("edits") else None) == case["clips"]
    assert te.is_identity(m.get("edits"), te.parts_of(case["session"])) is case["identity"]


def test_locate_and_to_program():
    base = te.empty(te.parts_of(FX["session"]))
    for loc in FX["locate"]:
        assert te.locate(base, loc["t"]) == {"i": loc["i"], "part": loc["part"], "src": loc["src"]}
    e = te.cut_range(base, 8, 11)          # A 0–8, B 1–5
    assert te.to_program(e, "A.webm", 4) == 4
    assert te.to_program(e, "A.webm", 9) is None  # cut out
    assert te.to_program(e, "B.webm", 3) == 10
    assert te.locate(te.delete_clip(te.delete_clip(base, 0), 0), 1) is None  # empty program


def test_old_session_is_unchanged_by_migration():
    old = {"name": "s1", "segments": [{"name": "take-001.webm", "duration": 3, "keep": None}], "flags": []}
    assert te.migrate(old) == old
    assert "edits" not in te.migrate(old)
    assert te.session_edits(old) is None and te.stitch_plan(old) is None and te.session_crop(old) is None


def test_newer_schema_is_refused():
    s = dict(FX["session"], edits={"v": 2, "clips": []})
    with pytest.raises(ValueError, match="schema v2"):
        te.migrate(s)


def test_stitch_plan_from_edits():
    s = dict(FX["session"], edits=te.trim_to(te.empty(te.parts_of(FX["session"])), 12, "end"))
    assert te.stitch_plan(s) == [{"name": "A.webm", "start": 0.0, "keep": 10.0, "offset": 0.0},
                                 {"name": "B.webm", "start": 0.0, "keep": 2.0, "offset": 10.0}]
    assert "12.00 s of 15.00 s" in te.summary(s)
    gone = dict(FX["session"], edits={"v": 1, "clips": [], "known": ["A.webm", "B.webm"]})
    with pytest.raises(ValueError, match="everything was cut"):
        te.stitch_plan(gone)
    crop_only = dict(FX["session"], edits=te.set_crop(te.empty(te.parts_of(FX["session"])), te.crop_preset("1:1")))
    assert te.stitch_plan(crop_only) is None  # the parts are joined as before …
    assert te.crop_filter(te.session_crop(crop_only)) == "crop=1080:1080:420:0"  # … and cropped


def test_finish_session_plan_uses_the_edits():
    from khordegir import finish
    s = dict(FX["session"])
    legacy = finish.session_plan(s)
    assert legacy == [{"name": "A.webm", "keep": 10.0, "offset": 0.0}, {"name": "B.webm", "keep": None, "offset": 10.0}]
    s["edits"] = te.cut_range(te.empty(te.parts_of(s)), 8, 11)
    assert finish.session_plan(s) == [{"name": "A.webm", "start": 0.0, "keep": 8.0, "offset": 0.0},
                                      {"name": "B.webm", "start": 1.0, "keep": 4.0, "offset": 8.0}]


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_js_twin_gives_exactly_the_same_results():
    js = json.loads(subprocess.run(["node", str(ROOT / "tests" / "timeline_edits_cases.cjs")], capture_output=True, text=True,
                                   check=True).stdout)
    assert js == json.loads(json.dumps(_py_results()))


def test_save_session_keeps_only_valid_edits(tmp_path):
    """The Studio server normalises the edits it is sent (a clip of a part that is not in the session is dropped)."""
    from khordegir.live import Recorder
    proj = tmp_path / "proj"; proj.mkdir(); (proj / "video.yaml").write_text("title: t\nslides: []\n", encoding="utf-8")
    rec = Recorder.__new__(Recorder)
    rec.folder = proj / "recordings"; rec.project = proj
    sess = {"name": "s1", "segments": [{"name": "a.webm", "duration": 4, "keep": None}],
            "edits": {"v": 1, "clips": [{"part": "a.webm", "in": 0, "out": 3}, {"part": "nope.webm", "in": 0, "out": 1}],
                      "crop": {"x": 1, "y": 1, "w": 1081, "h": 1081}}}
    rec.save_session(sess)
    saved = json.loads((rec.folder / "s1.session.json").read_text(encoding="utf-8"))
    assert saved["edits"]["clips"] == [{"part": "a.webm", "in": 0.0, "out": 3.0}]
    assert saved["edits"]["crop"] == {"x": 0, "y": 0, "w": 1080, "h": 1080}
    plain = {"name": "s2", "segments": [{"name": "a.webm", "duration": 4, "keep": None}]}
    rec.save_session(plain)
    assert "edits" not in json.loads((rec.folder / "s2.session.json").read_text(encoding="utf-8"))
