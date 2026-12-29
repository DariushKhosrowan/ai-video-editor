"""Preview ↔ export parity of history_map (Phase 2.4).

The Studio preview is stage.html inside the editor's <iframe>: not capture mode (``window.parent !== window``), driven
by the editor bridge (``postMessage({cmd: "load", …, at})`` then ``{cmd: "seek", t}`` → ``Stage.stop(); Stage.seek(t)``
with no ``mediaReady`` wait). The export is ``khordegir render --format-type png-seq`` (top-level capture page,
``Stage.seek`` + ``mediaReady`` per frame). Both must give the SAME picture at the same time: this test renders frames
of examples/history-map-sequence (copied to a folder with the example's name: the name seeds the grain) with the real
CLI, then drives a 1920×1080 iframe exactly as the editor does and compares the screenshots pixel by pixel. Measured:
identical (max difference 0) at every sampled frame of every beat — including frames inside the carry fade-in and the
clear fade-out of the map transitions. Times are sampled in shuffled order (no dependence on earlier seeks).

The editor's slide payload (``editor.js`` ``buildStagePayload``) sets ``_seed`` / ``_num`` with the same formula as
``project.py``; ``test_editor_and_export_seed_formula_match`` guards that (a different ``_seed`` would change the grain).
"""
from __future__ import annotations

import io
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EX_NAME = "history-map-sequence"
FPS = 30
# slide-local frame indices: 12 = 0.4 s (inside the carry fade-in), 201 = mid beat, 357 = inside the clear fade-out of
# beat 1 (12 s), still inside beats 2–4
FRAMES = (12, 201, 357)
TOL = 0          # max |preview − export| per channel, levels (measured 0)


def test_editor_and_export_seed_formula_match():
    ed = (ROOT / "khordegir" / "editor" / "editor.js").read_text(encoding="utf-8")
    pj = (ROOT / "khordegir" / "project.py").read_text(encoding="utf-8")
    assert 'copy._seed = `${state.projectName || "demo"}:${projSeed}:${idx + 1}`;' in ed
    assert "copy._num = idx + 1;" in ed
    assert 's["_seed"] = f"{pdir.name}:{proj_seed}:{idx + 1}"' in pj
    assert 's["_num"] = idx + 1' in pj


def _arr(png):
    import numpy as np
    from PIL import Image
    return np.asarray(Image.open(io.BytesIO(png) if isinstance(png, bytes) else png).convert("RGB")).astype(int)


def _export_frames(tmp_path):
    src = tmp_path / "src" / EX_NAME
    shutil.copytree(ROOT / "examples" / EX_NAME, src)
    out = {}
    for f in FRAMES:
        o = tmp_path / f"out{f}"
        r = subprocess.run([sys.executable, "-m", "khordegir", "render", str(src), "--fps", str(FPS), "-o", str(o),
                            "--no-frame-cache", "--format-type", "png-seq", "--start-frame", str(f), "--end-frame", str(f + 1)],
                           cwd=ROOT, capture_output=True, text=True, timeout=600)
        assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]
        for d in sorted(o.glob("slide-*-frames")):
            k = int(re.search(r"slide-(\d+)-frames", d.name).group(1))
            png = d / f"frame_{f:05d}.png"
            assert png.is_file(), png
            out[(k, f)] = png.read_bytes()
    return src, out


PARENT = """<!doctype html><html><body style="margin:0;background:#000">
<iframe id="f" src="{src}" style="border:0;width:1920px;height:1080px;display:block"></iframe></body></html>"""


def _preview_frames(src):
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.browser import launch_chromium
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(src, auto_lipsync=False, fps=FPS)
    parent = src.parent / "preview-parent.html"
    parent.write_text(PARENT.format(src=(STAGE / "stage.html").as_uri() + "?studio=1"), encoding="utf-8")
    out, errors = {}, []
    import random
    order = [(k, f) for k in range(1, len(proj["slides"]) + 1) for f in FRAMES]
    with pw.sync_playwright() as p:
        b = launch_chromium(p)
        page = b.new_page(viewport={"width": 1920, "height": 1080})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route(re.compile(r"^https?://"), lambda r: r.abort())
        page.goto(parent.as_uri(), wait_until="load")
        fr = None
        for _ in range(100):
            fr = next((x for x in page.frames if "/stage/stage.html" in x.url), None)
            if fr and fr.evaluate("document.title") == "ready":
                break
            page.wait_for_timeout(100)
        assert fr is not None
        assert fr.evaluate("window.parent !== window && !window.__KHORDEGIR_CAPTURE__")   # the preview, not capture mode
        for k in range(1, len(proj["slides"]) + 1):
            slide = _prepare_stage_slide(proj["slides"][k - 1], "16:9", fps=FPS)
            fs = [f for f in FRAMES]
            random.Random(k).shuffle(fs)
            # editor reloadStage(): load with `at` (the playhead), wait for the bridge's "loaded"
            fr.evaluate("""([s, th]) => { window.postMessage({cmd: 'load', loadSeq: 1, slide: s, theme: th, format: '16:9',
                fps: 30, autoPlay: false, at: 0.5}, '*'); }""", [slide, proj["theme"]])
            # (the bridge answers the parent with "loaded"; file:// frames cannot listen on their parent, so poll the
            # state the bridge leaves: this slide loaded and seeked to `at`)
            fr.wait_for_function("""seed => window.Stage && Stage.slide && Stage.slide._seed === seed && Stage._t === 0.5
                && Stage._historyPlan""", arg=slide["_seed"], timeout=60000)
            for f in fs:
                # editor scrub: postMessage({cmd: "seek", t, fireSfx: false}) → Stage.stop(); Stage.seek(t, false)
                fr.evaluate("""t => new Promise((res) => {
                    window.postMessage({cmd: 'seek', t, fireSfx: false}, '*');
                    setTimeout(() => requestAnimationFrame(() => requestAnimationFrame(res)), 0);
                })""", f / FPS)
                assert abs(fr.evaluate("Stage._t") - f / FPS) < 1e-9
                out[(k, f)] = page.locator("#f").screenshot(type="png")
        b.close()
    assert not errors, errors
    return out


def test_preview_seek_path_matches_png_seq_export(tmp_path):
    pytest.importorskip("playwright.sync_api")
    try:
        src, exp = _export_frames(tmp_path)
        prev = _preview_frames(src)
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert set(exp) == set(prev) and len(exp) == 4 * len(FRAMES)
    worst = {}
    for key in sorted(exp):
        a, b = _arr(exp[key]), _arr(prev[key])
        assert a.shape == b.shape == (1080, 1920, 3), key
        worst[key] = int(abs(a - b).max())
    assert max(worst.values()) <= TOL, worst
