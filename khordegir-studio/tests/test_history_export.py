"""Phase 2.4 — map integration and export: pinned x264 threads, networks outside map mode, the clip-timing lint.

(Multi-beat projects, 9:16 layouts, preview ↔ export parity and large-layer performance have their own files:
test_history_multibeat.py, test_history_vertical.py, test_history_parity.py, test_history_perf.py.)"""
from __future__ import annotations

import copy
import shutil
from pathlib import Path

import pytest
import yaml

from khordegir.history import contract as C
from khordegir.history import timing as TM

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EXAMPLES = ROOT / "examples"
MAP_EXAMPLES = sorted(p.name for p in EXAMPLES.glob("history-*")
                      if any(isinstance(s, dict) and s.get("template") == "history_map"
                             for s in (yaml.safe_load((p / "video.yaml").read_text(encoding="utf-8")) or {}).get("slides") or []))


def _doc(name):
    return yaml.safe_load((EXAMPLES / name / "video.yaml").read_text(encoding="utf-8"))


def _lint_copy(tmp_path, name, mutate=None):
    from khordegir.lint import lint_video
    d = tmp_path / name
    shutil.copytree(EXAMPLES / name, d)
    if mutate:
        doc = _doc(name)
        mutate(doc)
        (d / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return lint_video(d)


# ------------------------------------------------------------------------------------------- x264 threads (item 6)
def test_x264_threads_default_and_override():
    assert C.X264_THREADS == 1
    assert C.x264_threads({}) == 1
    assert C.x264_threads({C.X264_THREADS_ENV: "3"}) == 3
    assert C.x264_threads({C.X264_THREADS_ENV: "0"}) is None   # 0 = unpinned (perf decides)
    for bad in ("x", "-1"):
        with pytest.raises(ValueError):
            C.x264_threads({C.X264_THREADS_ENV: bad})


def test_popen_stream_pins_cpu_x264_threads_whatever_perf_decides(monkeypatch):
    from khordegir import perf
    from khordegir.render import build_ffmpeg_command
    cmd = build_ffmpeg_command("ffmpeg", Path("/tmp/x.mp4"), fps=30)
    seen = []

    class FakePopen:
        def __init__(self, c, **kw):
            seen.append(list(c))

    monkeypatch.setattr(perf.subprocess, "Popen", FakePopen)
    gpu = {"backend": "nvenc", "encoder": "h264_nvenc", "device": None, "threads": 14, "api": "NVENC"}
    monkeypatch.setattr(perf, "current", lambda *_a, **_k: dict(gpu))
    perf.popen_stream(cmd)                      # unpinned: the GPU encoder perf chose
    _, d = perf.popen_stream(cmd, pin_threads=1)
    assert "libx264" not in seen[0]
    pinned = seen[1]
    assert "libx264" in pinned and pinned[pinned.index("-threads") + 1] == "1" and d["backend"] == "cpu"
    monkeypatch.setattr(perf, "current", lambda *_a, **_k: dict(gpu, backend="cpu", threads=7))
    perf.popen_stream(cmd, pin_threads=3)
    assert seen[2][seen[2].index("-threads") + 1] == "3"


def test_render_manifest_records_the_pinned_threads(tmp_path, monkeypatch):
    from khordegir.render import render_project
    monkeypatch.delenv(C.X264_THREADS_ENV, raising=False)
    d = tmp_path / "history-map-layers"
    shutil.copytree(EXAMPLES / "history-map-layers", d)
    r = render_project(d, dry_run=True, out_dir=tmp_path / "out")
    assert r["manifest"]["encoder"] == {"x264_threads": 1, "pinned": True}
    monkeypatch.setenv(C.X264_THREADS_ENV, "4")
    assert render_project(d, dry_run=True, out_dir=tmp_path / "out")["manifest"]["encoder"]["x264_threads"] == 4
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / "video.yaml").write_text("title: t\nslides:\n- {template: title_card, title: Hi}\n", encoding="utf-8")
    assert render_project(plain, dry_run=True, out_dir=tmp_path / "o2")["manifest"]["encoder"] == {"x264_threads": None, "pinned": False}


# ------------------------------------------------------------------------------------------- networks in image mode (item 4)
def test_network_in_image_mode_is_a_lint_error(tmp_path):
    def to_image(doc):
        s = doc["slides"][0]
        s.pop("map")
        s["map_asset"] = "map.synthetic.open_valley"
    items = _lint_copy(tmp_path, "history-trade-network", to_image)
    errs = [m for _, lvl, m in items if lvl == "ERROR"]
    assert any("networks (network / hubs / links) are drawn in map mode only" in m for m in errs), errs
    ok = _lint_copy(tmp_path / "b", "history-trade-network")
    assert not any("map mode only" in m for _, _, m in ok)


# ------------------------------------------------------------------------------------------- clip timing lint (item 7)
def test_timing_lint_warns_when_a_beat_plus_the_hold_overruns_the_slide(tmp_path):
    def late(doc):
        doc["slides"][0]["duration"] = 30   # battle ends at 33.6 s
    items = _lint_copy(tmp_path, "history-battle-phases", late)
    warn = [m for _, lvl, m in items if lvl == "WARN" and "theme's hold" in m]
    assert len(warn) == 1 and "ends at 33.6 s" in warn[0] and "set duration: 36" in warn[0], warn
    clean = _lint_copy(tmp_path / "b", "history-battle-phases")
    assert not [m for _, _, m in clean if "theme's hold" in m]


def test_theme_hold_is_read_from_the_theme():
    assert TM.theme_hold("mazda-living-atlas") == 2.4
    assert TM.theme_hold("no-such-theme") == TM.DEFAULT_HOLD_S


@pytest.mark.parametrize("name", MAP_EXAMPLES)
def test_every_history_map_example_ends_a_hold_before_its_slide_ends(name):
    doc = _doc(name)
    hold = TM.theme_hold(doc["theme"])
    for s in doc["slides"]:
        if s.get("template") != "history_map":
            continue
        assert TM.timing_issues(s, float(s["duration"]), hold) == [], (name, s.get("id"))


def test_timeline_end_equals_the_stage_timeline_on_every_example():
    """The Python estimate is exact: Stage.tl.duration() after Stage.load, for every history_map slide."""
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.browser import launch_chromium
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    with pw.sync_playwright() as p:
        b = launch_chromium(p)
        page = b.new_page(viewport={"width": 1920, "height": 1080})
        page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
        for name in MAP_EXAMPLES:
            proj = load_project(EXAMPLES / name, auto_lipsync=False, fps=30)
            for s in proj["slides"]:
                if s.get("template") != "history_map":
                    continue
                page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
                page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})",
                              [_prepare_stage_slide(s, "16:9", fps=30), proj["theme"]])
                got = page.evaluate("() => Stage._entrances")
                want, _ = TM.timeline_end(s)
                assert abs(got - max(want, 0.3)) < 1e-6, (name, s.get("id"), got, want)  # 0.3: the theme's clip fade
        b.close()
