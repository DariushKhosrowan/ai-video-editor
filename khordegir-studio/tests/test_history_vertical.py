"""Vertical (9:16) history_map frames (Phase 2.4).

* plan parity at 1080×1920 — the WHOLE Python map plan (``map_plan.plan``: layout, cartouche, chip, legend, phase card,
  labels, engagement labels, cameras, territories, network, battle …) equals the stage's ``H.carto.plan`` bit for bit,
  on every map-mode slide of every history example;
* the sides key — ``layout.units_key_box`` (what the 9:16 layout lint checks) is the box template.js draws, and every
  text drawn in it stays inside it;
* every feature draws at 9:16 — every history_map slide of every example (map and image mode; territories, routes,
  units / battle, networks, map transitions) loads and seeks in a real 1080×1920 stage without a page error, and the
  layers its plan has are in the DOM.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EXAMPLES = ROOT / "examples"
W, H = 1080, 1920
FPS = 30

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _map_slides(map_mode_only=True):
    out = []
    for p in sorted(EXAMPLES.glob("history-*")):
        doc = yaml.safe_load((p / "video.yaml").read_text(encoding="utf-8")) or {}
        for i, s in enumerate(doc.get("slides") or []):
            if isinstance(s, dict) and s.get("template") == "history_map" and (s.get("map") or not map_mode_only):
                out.append((p.name, i, s))
    return out


def _harness(body: str) -> str:
    files = json.dumps([str(STAGE / f) for f in ("history-contract.js", "history-geodata.js", "history-core.js",
                                                  "history-carto.js", "history-units.js", "history-territories.js",
                                                  "history-network.js")])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history;" + body)


@needs_node
@pytest.mark.parametrize("size", [(1080, 1920), (1920, 1080)])
def test_whole_map_plan_parity(size):
    from khordegir.history import map_plan as MP
    cases = _map_slides()
    assert len(cases) >= 10
    w, h = size
    js = _harness(f"const S={json.dumps([s for _, _, s in cases])};"
                  f"console.log(JSON.stringify(S.map(s=>{{const p=H.carto.plan(s,{w},{h}),o={{}};"
                  "for(const k of Object.keys(p)) if(!k.startsWith('_')) o[k]=p[k]; return o;})));")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-3000:]
    got = json.loads(r.stdout)
    for (name, i, s), g in zip(cases, got):
        p = json.loads(json.dumps(MP.plan(s, w, h)))
        assert sorted(p) == sorted(g), (name, i)
        for k in p:
            assert p[k] == g[k], (name, i, k)
        if h > w:
            assert p["layout"]["portrait"] is True


def test_sequence_example_has_no_vertical_layout_overflow():
    from khordegir.history.layout import layout_issues
    for name, i, s in _map_slides():
        if name != "history-map-sequence":
            continue
        for fmt in ("16:9", "9:16"):
            bad = [m for _, m in layout_issues(s, fmt) if "overflows" in m or "overlap" in m]
            assert not bad, (i, fmt, bad)


# ------------------------------------------------------------------------------------------------ real stage
def _open(b, slide, theme, fmt="9:16"):
    w, h = (W, H) if fmt == "9:16" else (H, W)
    page = b.new_page(viewport={"width": w, "height": h})
    page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route(re.compile(r"^https?://"), lambda r: r.abort())
    page.goto((STAGE / "stage.html").as_uri() + f"?format={fmt}", wait_until="load")
    info = page.evaluate("async ([s, th, f]) => await Stage.load(s, {theme: th, format: f, fps: 30})", [slide, theme, fmt])
    return page, info, errors


def _seek(page, t):
    page.evaluate("async t => { Stage.seek(t); if (Stage.mediaReady) await Stage.mediaReady(); }", t)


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


KEY_JS = """() => {
  const g = document.querySelector('#stage [data-units-key]');
  if (!g) return null;
  const m = /translate\\(([-\\d.]+),([-\\d.]+)\\)/.exec(g.getAttribute('transform'));
  const r = g.querySelector('rect');
  const texts = Array.from(g.querySelectorAll('text')).map((t) => { const bb = t.getBBox(); return [t.textContent, bb.x, bb.y, bb.width, bb.height]; });
  return { box: [+m[1], +m[2], +r.getAttribute('width'), +r.getAttribute('height')], texts };
}"""


def test_sides_key_box_is_the_drawn_box_at_9_16():
    from khordegir.history import map_plan as MP
    from khordegir.history.layout import units_key_box
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    cases = [(n, i, s) for n, i, s in _map_slides() if s.get("sides") and s.get("units")]
    assert {n for n, _, _ in cases} >= {"history-battle-phases", "history-units-formations", "history-map-sequence"}

    def body(b):
        checked = 0
        for name, i, raw in cases:
            proj = load_project(EXAMPLES / name, auto_lipsync=False, fps=FPS)
            for fmt in ("9:16", "16:9"):
                w, h = (W, H) if fmt == "9:16" else (H, W)
                page, _, errors = _open(b, _prepare_stage_slide(proj["slides"][i], fmt, fps=FPS), proj["theme"], fmt)
                _seek(page, 0.0)
                got = page.evaluate(KEY_JS)
                page.close()
                assert not errors, (name, fmt, errors)
                want = units_key_box(raw, MP.plan(raw, w, h), w, h)
                assert got is not None and want is not None, (name, i, fmt)
                for a, c in zip(want, got["box"]):
                    assert abs(a - c) <= 0.006, (name, i, fmt, want, got["box"])   # f2() rounding in the template
                x, y, bw, bh = got["box"]
                assert x >= 0 and y >= 0 and x + bw <= w and y + bh <= h, (name, fmt, got["box"])
                for txt, tx, ty, tw, th in got["texts"]:       # drawn glyphs stay inside the key (font metrics vs raster)
                    assert tx >= -0.5 and tx + tw <= bw + 0.5 and ty >= -0.5 and ty + th <= bh + 0.5, (name, fmt, txt, tx, tw, bw)
                checked += 1
        return checked

    assert _run(body) == 2 * len(cases)


def test_every_history_map_slide_draws_at_9_16_without_page_errors():
    from khordegir.history import map_plan as MP
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    cases = _map_slides(map_mode_only=False)
    assert any(not s.get("map") for _, _, s in cases)   # image mode is covered too
    probe = """() => ({
      err: document.body.innerText.includes('history_map:'),
      layers: Array.from(document.querySelectorAll('#stage g[data-layer]')).map((g) => g.getAttribute('data-layer')),
      units: document.querySelectorAll('#stage [data-unit]').length,
      key: !!document.querySelector('#stage [data-units-key]'),
      overlay: !!document.querySelector('#stage [data-map-overlay]'),
      terr: !!Stage._historyTerritories, net: !!Stage._historyNetwork, routes: (Stage._historyRoutes || []).length,
      plan: Stage._historyPlan ? { portrait: !!(Stage._historyPlan.layout || {}).portrait } : null })"""

    def body(b):
        projs = {}
        seen = set()
        for name, i, raw in cases:
            proj = projs.setdefault(name, load_project(EXAMPLES / name, auto_lipsync=False, fps=FPS))
            page, info, errors = _open(b, _prepare_stage_slide(proj["slides"][i], "9:16", fps=FPS), proj["theme"])
            dur = float(info.get("duration") or raw.get("duration") or 6)
            states = []
            for t in (0.0, dur * 0.35, dur * 0.7, dur - 1 / FPS, dur * 0.35):
                _seek(page, t)
                states.append(page.evaluate(probe))
            page.close()
            assert not errors, (name, i, errors)
            assert not any(st["err"] for st in states), (name, i)
            st = states[2]
            if raw.get("map"):
                p = MP.plan(raw, W, H)
                assert st["plan"] and st["plan"]["portrait"], (name, i)
                if p["territories"]:
                    assert st["terr"] and "territories" in st["layers"]; seen.add("territories")
                if p["network"]:
                    assert st["net"] and "network" in st["layers"]; seen.add("network")
                if p["routes"]:
                    assert st["routes"] == len(p["routes"]); seen.add("routes")
                if raw.get("units"):
                    assert st["units"] > 0 and (st["key"] or not raw.get("sides")); seen.add("units")
                if p["battle"]:
                    seen.add("battle")
                if raw.get("map_transition"):
                    assert st["overlay"]; seen.add("map_transition")
            else:
                seen.add("image")
        return seen

    seen = _run(body)
    assert seen >= {"territories", "network", "routes", "units", "battle", "map_transition", "image"}, seen
