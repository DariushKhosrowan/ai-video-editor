"""Presenter visibility ("hide me"): presenter: hidden removes the camera from the whole presentation."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir import cli  # noqa: E402
from khordegir.lint import lint_video  # noqa: E402
from khordegir.outputs import export_obs_bundle  # noqa: E402
from khordegir.presenter import (  # noqa: E402
    apply_presenter_to_slide,
    effective_layout,
    normalize_presenter,
    resolve_project_presenter,
)
from khordegir.project import load_project  # noqa: E402
from khordegir.render import plan_render_jobs  # noqa: E402

SLIDES = [
    {"template": "title_card", "title": "Hello", "layout": "SCAM", "say": "Opening line."},
    {"template": "cam", "layout": "CAM", "say": "Just me talking to camera. Second sentence."},
    {"template": "big_number", "number": "36.8", "suffix": "%", "layout": "SLIDE", "say": "A number."},
    {"template": "quote", "text": "Steps", "layout": "SCAM", "say": "One.", "steps": [{"layout": "CAM", "say": "Two."}]},
]


def _project(tmp_path: Path, presenter=None) -> Path:
    vdir = tmp_path / "demo"
    vdir.mkdir(parents=True, exist_ok=True)
    doc = {"title": "Demo", "theme": "english-convey", "slides": SLIDES}
    if presenter is not None:
        doc["presenter"] = presenter
    (vdir / "video.yaml").write_text(json.dumps(doc), encoding="utf-8")
    return vdir


@pytest.mark.parametrize("raw,expected", [
    (None, "visible"), ("", "visible"), ("visible", "visible"), ("show", "visible"), (True, "visible"),
    ("hidden", "hidden"), ("HIDE", "hidden"), ("hide-me", "hidden"), ("off", "hidden"), (False, "hidden"),
    ("voice-only", "hidden"), ("مخفی", "hidden"), ({"visible": False}, "hidden"), ({"mode": "hidden"}, "hidden"),
])
def test_normalize_presenter(raw, expected):
    assert normalize_presenter(raw) == expected


def test_effective_layout_rules():
    assert effective_layout("SCAM", "hidden") == "SLIDE"
    assert effective_layout("cam", "hidden") == "SLIDE"
    assert effective_layout("SLIDE", "hidden") == "SLIDE"
    assert effective_layout("SCAM", "visible") == "SCAM"
    assert effective_layout("CAM", None) == "CAM"


def test_camera_only_slide_gets_full_frame_visual():
    s = apply_presenter_to_slide({"template": "cam", "layout": "CAM", "say": "Just me talking. More."}, "hidden")
    assert s["template"] == "kinetic_text" and s["layout"] == "SLIDE"
    assert s["text"] == "Just me talking." and s["say"].startswith("Just me")
    assert s["_presenter_fallback"] is True and s["_layout_authored"] == "CAM"
    s2 = apply_presenter_to_slide({"template": "cam", "say": "x", "hidden_text": "*Custom* card"}, "hidden")
    assert s2["text"] == "*Custom* card"


def test_default_keeps_current_behaviour(tmp_path):
    proj = load_project(_project(tmp_path), auto_lipsync=False)
    assert proj["presenter"] == "visible"
    assert [s["layout"] for s in proj["slides"]] == ["SCAM", "CAM", "SLIDE", "SCAM"]
    assert proj["slides"][1]["template"] == "cam"
    jobs = plan_render_jobs(proj)
    assert [j["index"] for j in jobs] == [1, 3, 4]  # CAM step renders no clip


def test_yaml_hidden_reflows_every_slide(tmp_path):
    proj = load_project(_project(tmp_path, "hidden"), auto_lipsync=False)
    assert proj["presenter"] == "hidden"
    assert all(s["layout"] == "SLIDE" for s in proj["slides"])
    assert all(s["presenter"] == "hidden" for s in proj["slides"])
    assert proj["slides"][1]["template"] == "kinetic_text"
    assert proj["slides"][3]["steps"][0]["layout"] == "SLIDE"
    assert [s["say"] for s in proj["slides"]][0] == "Opening line."  # narration untouched
    jobs = plan_render_jobs(proj)
    assert [j["index"] for j in jobs] == [1, 2, 3, 4]  # former camera step now has a visual


def test_cli_override_wins_over_yaml(tmp_path):
    vdir = _project(tmp_path, "hidden")
    assert load_project(vdir, auto_lipsync=False, presenter="visible")["slides"][0]["layout"] == "SCAM"
    assert resolve_project_presenter({"presenter": "visible"}, "hidden") == "hidden"
    args = cli.build_parser().parse_args(["build", str(vdir), "--presenter", "hidden", "--dry-run"])
    assert args.presenter == "hidden"
    stills = cli.build_parser().parse_args(["stills", str(vdir), "--presenter", "visible"])
    assert stills.presenter == "visible"


def test_obs_outputs_have_no_camera_scenes(tmp_path):
    vdir = _project(tmp_path, "hidden")
    proj = load_project(vdir, auto_lipsync=False)
    out = tmp_path / "out"
    files = export_obs_bundle(proj, out)
    steps = json.loads((out / "steps.json").read_text(encoding="utf-8"))
    assert {st["layout"] for st in steps} == {"SLIDE"}
    assert all(st["presenter"] == "hidden" and st["file"] for st in steps)
    lua = (out / "steps_data.lua").read_text(encoding="utf-8")
    assert "presenter = hidden" in lua and 'layout = "SCAM"' not in lua and 'layout = "CAM"' not in lua
    html = (out / "prompter.html").read_text(encoding="utf-8")
    assert "text-align:left" in html  # English (LTR) theme -> left-aligned prompter
    assert any(f.endswith("prompter.html") for f in files)


def test_cli_dry_run_build_hidden(tmp_path, capsys):
    vdir = _project(tmp_path)
    rc = cli.main(["build", str(vdir), "--presenter", "hidden", "--dry-run", "-o", str(tmp_path / "o")])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["presenter"] == "hidden" and out["jobs"] == 4


def test_lint_accepts_presenter_and_rejects_typos(tmp_path):
    vdir = _project(tmp_path, "hidden")
    assert not [i for i in lint_video(vdir) if "presenter" in i[2]]
    bad = _project(tmp_path / "b", "invisible-ish")
    assert any(lvl == "ERROR" and "presenter" in msg for _, lvl, msg in lint_video(bad))


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs Chromium via Playwright")
def test_stage_reflows_full_frame_when_hidden(tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    stage = (ROOT / "khordegir" / "stage" / "stage.html").as_uri()
    slide = {"template": "title_card", "title": "Hide me", "layout": "SCAM", "say": "x"}
    try:
        with pw.sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            page.goto(stage, wait_until="load")
            res = {}
            for mode in ("visible", "hidden"):
                page.evaluate("async ([s, m]) => { await Stage.load(s, { theme: 'english-convey', presenter: m, camGuide: true }); Stage.seek(3); }", [slide, mode])
                res[mode] = page.evaluate("() => ({ cls: document.getElementById('stage').className, guide: !!document.querySelector('.camguide') && getComputedStyle(document.querySelector('.camguide')).display !== 'none', layout: Stage.slide.layout })")
            browser.close()
    except Exception as exc:  # pragma: no cover - environment without Chromium
        pytest.skip(f"Chromium unavailable: {exc}")
    assert res["visible"]["layout"] == "SCAM" and "layout-scam" in res["visible"]["cls"] and res["visible"]["guide"]
    assert res["hidden"]["layout"] == "SLIDE" and "layout-slide" in res["hidden"]["cls"] and not res["hidden"]["guide"]
