"""host_cam — the host on camera from his own recorded clip (fullframe · pip · split; owner decision 2027-01-01,
PRINCIPLES.md #26, docs/host-cam.md)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir import catalog as C  # noqa: E402
from khordegir.debate import on_camera  # noqa: E402
from khordegir.lint import lint_video  # noqa: E402
from khordegir.project import PKG_DIR, load_project  # noqa: E402

TPL = PKG_DIR / "templates" / "host_cam"
DEMO = ROOT / "examples" / "host-cam-demo"


def test_schema_has_the_few_yaml_params():
    sch = json.loads((TPL / "schema.json").read_text(encoding="utf-8"))
    keys = {f["key"] for f in sch["fields"]}
    assert {"clip", "mode", "position", "size", "start", "end", "crop", "mirror", "photo", "caption", "name_tag"} <= keys
    mode = next(f for f in sch["fields"] if f["key"] == "mode")
    assert [o[0] for o in mode["options"]] == ["fullframe", "pip", "split"]
    assert "facecam" in sch["aliases"] and "AI likeness" in sch["description"]


def test_template_engine_contract():
    js = (TPL / "template.js").read_text(encoding="utf-8")
    assert 'name: "host_cam"' in js
    for frag in ('"fullframe", "pip", "split"', "vid.muted = true", "S._mediaPending", "S._mediaWait", "S.onSeek(",
                 "__KHORDEGIR_CAPTURE__", "objectPosition", "scaleX(-1)"):
        assert frag in js, frag
    if shutil.which("node"):
        assert subprocess.run(["node", "--check", str(TPL / "template.js")], capture_output=True).returncode == 0


def test_listed_in_index_and_viral_v2_catalog_and_prompt():
    assert '"host_cam"' in (PKG_DIR / "templates" / "_index.js").read_text(encoding="utf-8")
    cat = C.build_catalog("viral-v2")
    assert "host_cam" in cat["components"] and cat["components"]["host_cam"]["params"]["clip"]["required"]
    assert C.check_lock("viral-v2") == [] and C.check_lock("viral-v1") == []
    assert "template: host_cam" in (ROOT / "MASTER-PROMPT.md").read_text(encoding="utf-8")


def test_demo_project_resolves_the_clip_and_lints_clean():
    proj = load_project(DEMO, auto_lipsync=False)
    assert proj["theme"] == "mazda-media"                       # the asho-history alias resolves to the kept theme id
    modes = [s.get("mode") for s in proj["slides"]]
    assert modes == ["fullframe", "pip", "split"]
    for s in proj["slides"]:
        assert s["template"] == "host_cam" and Path(s["_clip_path"]).is_file() and on_camera(s)
    issues = lint_video(DEMO)
    assert [i for i in issues if i[1] == "ERROR"] == [], issues


def test_missing_clip_is_an_error(tmp_path):
    v = tmp_path / "hc"
    v.mkdir()
    doc = {"title": "x", "slides": [{"template": "host_cam", "layout": "SLIDE", "clip": "cam/nope.mp4", "say": "Liberator or conqueror?"}]}
    (v / "video.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    errs = [i for i in lint_video(v) if i[1] == "ERROR"]
    assert any("missing camera clip 'cam/nope.mp4'" in i[2] for i in errs), errs


def test_docs_explain_recording_and_import():
    d = (ROOT / "docs" / "host-cam.md").read_text(encoding="utf-8")
    for frag in ("fullframe", "pip", "split", "<take>.camera.webm", "never an AI-generated likeness", "Camera & cutout"):
        assert frag in d, frag
