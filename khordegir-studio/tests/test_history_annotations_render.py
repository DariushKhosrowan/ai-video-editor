"""Phase 5.2 render checks for annotated history_evidence slides (examples/history-annotations).

* **Determinism**: a frame's PNG is a pure function of its seek time. Before the fix, frame 140 of the courtyard beat
  (16:9, the arcade callout drawing on) gave a different PNG after the 20 frames before it had been painted than when it
  was painted cold (same DOM): the template re-inserted only its annotation layer each frame. history_evidence now
  re-inserts its paper, image group and caption every frame (the cure history_map got in
  fix/history-network-determinism), so every frame is rasterised like a first one.
* **Render match**: the real export path (``khordegir render --format-type png-seq``, a copy named like the example:
  the folder name seeds the paper grain) gives the same pixels as a cold capture page seeking the same time, at 16:9
  and 9:16, for frames inside a mark draw-on, a label reveal, a hide fade and the end hold (tolerance 0).
"""
from __future__ import annotations

import hashlib
import io
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EX_NAME = "history-annotations"
FPS = 30
SIZE = {"16:9": (1920, 1080), "9:16": (1080, 1920)}
# slide-local frames: 45 = 1.5 s (beat 1 iwan box drawing on, beat 2 underline), 140 = 4.67 s (beat 1 arcade label,
# beat 2 underline strip fading out), 200 = 6.67 s (beat 2 payment inset revealing), 285 = 9.5 s (beat 2 end hold)
FRAMES = (45, 140, 200, 285)


def _run(fn):
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.browser import launch_chromium
    try:
        with pw.sync_playwright() as p:
            b = launch_chromium(p)
            try:
                return fn(b)
            finally:
                b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise


def _slides(src, fmt):
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(src, auto_lipsync=False, fps=FPS)
    return [_prepare_stage_slide(s, fmt, fps=FPS) for s in proj["slides"]], proj["theme"]


def _shots(browser, slide, theme, fmt, frames):
    """A fresh capture page: seek + screenshot every frame in ``frames`` (as render.py does) → {frame: png bytes}."""
    w, h = SIZE[fmt]
    page = browser.new_page(viewport={"width": w, "height": h})
    page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route(re.compile(r"^https?://"), lambda r: r.abort())
    page.goto((STAGE / "stage.html").as_uri() + f"?format={fmt}", wait_until="load")
    page.evaluate("async ([s, th, f]) => await Stage.load(s, {theme: th, format: f, fps: 30, transparent: false})",
                  [slide, theme, fmt])
    out = {}
    for f in frames:
        page.evaluate("async t => { Stage.seek(t); if (Stage.mediaReady) await Stage.mediaReady(); }", f / FPS)
        out[f] = page.screenshot(type="png")
    page.close()
    assert not errors, errors
    return out


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def test_annotated_frames_do_not_depend_on_the_frames_drawn_before():
    """Failed before the fix: frame 140 of beat 1 at 16:9 gave b94acd2b… cold and c3d030a2… after frames 120…139."""
    cases = []
    for fmt, si, f in (("16:9", 0, 140), ("9:16", 1, 150), ("16:9", 1, 200)):
        slides, theme = _slides(ROOT / "examples" / EX_NAME, fmt)
        cases.append((fmt, slides[si], theme, f))

    def go(b):
        res = []
        for fmt, slide, theme, f in cases:
            hists = ([f], [f - 1, f], list(range(f - 20, f + 1)), [f + 60, f])
            res.append((fmt, f, [_sha(_shots(b, slide, theme, fmt, h)[f]) for h in hists]))
        return res

    for fmt, f, got in _run(go):
        assert len(set(got)) == 1, (fmt, f, got)


def test_template_reinserts_the_whole_slide_box_every_frame():
    js = (ROOT / "khordegir" / "templates" / "history_evidence" / "template.js").read_text(encoding="utf-8")
    assert "for (const n of [frame, group, cap])" in js and "par.insertBefore(n, nx)" in js


def _arr(png):
    import numpy as np
    from PIL import Image
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).astype(int)


@pytest.mark.parametrize("fmt", ["16:9", "9:16"])
def test_png_seq_export_matches_the_stage_at_the_same_time(tmp_path, fmt):
    pytest.importorskip("numpy")
    pytest.importorskip("PIL")
    pytest.importorskip("playwright.sync_api")
    src = tmp_path / "src" / EX_NAME
    shutil.copytree(ROOT / "examples" / EX_NAME, src)
    exp = {}
    for f in FRAMES:
        o = tmp_path / f"out{f}"
        r = subprocess.run([sys.executable, "-m", "khordegir", "render", str(src), "--fps", str(FPS), "-o", str(o),
                            "-f", fmt, "--no-frame-cache", "--format-type", "png-seq", "--start-frame", str(f),
                            "--end-frame", str(f + 1)], cwd=ROOT, capture_output=True, text=True, timeout=600)
        if r.returncode != 0 and ("Executable doesn't exist" in r.stderr or "playwright install" in r.stderr):
            pytest.skip("Playwright Chromium not installed")
        assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]
        for d in sorted(o.glob("slide-*-frames")):
            k = int(re.search(r"slide-(\d+)-frames", d.name).group(1))
            png = d / f"frame_{f:05d}.png"
            if png.is_file():
                exp[(k, f)] = png.read_bytes()
    slides, theme = _slides(src, fmt)
    assert len(slides) == 2

    def go(b):
        out = {}
        for k, s in enumerate(slides, 1):
            fs = [f for f in FRAMES if f / FPS < float(s["duration"])]
            for f, png in _shots(b, s, theme, fmt, list(reversed(fs))).items():
                out[(k, f)] = png
        return out
    live = _run(go)
    assert set(exp) == set(live) and len(exp) >= 7, (sorted(exp), sorted(live))
    w, h = SIZE[fmt]
    worst = {}
    for key in sorted(exp):
        a, b2 = _arr(exp[key]), _arr(live[key])
        assert a.shape == b2.shape == (h, w, 3), key
        worst[key] = int(abs(a - b2).max())
    assert max(worst.values()) == 0, worst
