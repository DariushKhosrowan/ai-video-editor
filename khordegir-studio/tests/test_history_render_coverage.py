"""Render-coverage round (2026-12-29): feature combinations that only browser tests had seen, rendered in full by
examples/history-showcase (territory MORPH + simultaneous cross-fade + animated route + units; network + battle). The
render showed three bugs; these are their regression tests.

1. A morph's gain / loss highlight showed the END state the moment the morph began (the gold "territory gained" area
   lay beyond the moving outline for the whole morph). Now the highlight follows the moving outline.
2. A morph's moving fill used the OLD state's fill opacity, then stepped to the new state's at the end (a visible pop
   when the certainty — and so the fill — differs; a claim would even have been drawn filled). Now it eases between the
   two.
3. The date chip cross-faded its dates over half of the event each: a 6.5 s morph left an empty chip for seconds.
   Each fade now lasts at most ``CHIP_FADE_MAX_S`` (every example with d/2 ≤ 1.3 s is unchanged).
4. Unit tokens were label obstacles at every camera sample, even before their ``place`` event: tokens placed after
   the camera moves in dropped the Tyre label at the wide opening view. Obstacles now respect when a placed unit is on
   the map (map_plan.unit_obstacles + choreo.track_sample_windows, JS twins).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from khordegir.history import choreo as CH
from khordegir.history import map_plan as MP
from khordegir.history import territories as T
from khordegir.history.projection import MapFrame

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EXAMPLE = ROOT / "examples" / "history-showcase"
BUILD_TOOL = ROOT / "docs" / "historical-visual-system" / "tools" / "build_showcase_example.py"
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _doc():
    return yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))


def _node(js: str):
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=90)
    assert out.returncode == 0, out.stderr[-3000:]
    return json.loads(out.stdout)


def _harness(body: str) -> str:
    files = json.dumps([str(STAGE / n) for n in ("history-contract.js", "history-geodata.js", "history-core.js",
                                                  "history-carto.js", "history-territories.js", "history-network.js",
                                                  "history-units.js")])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history,Cc=H.carto,TR=H.territories;" + body)


# ------------------------------------------------------------------------------------------- the example
def test_example_lints_clean_every_claim_sourced_and_no_label_dropped():
    from khordegir.lint import lint_video
    items = lint_video(EXAMPLE)
    (EXAMPLE / "script.md").unlink(missing_ok=True)
    assert [m for _, lvl, m in items if lvl == "ERROR"] == []
    assert all("opening (first 60 s)" in m for _, lvl, m in items if lvl == "WARN"), items
    doc = _doc()
    srcs = {s["id"]: s for s in doc["history"]["sources"]}
    assert all(s.get("url", "").startswith("https://") and s.get("supports") for s in srcs.values()
               if s["type"] != "editorial_note")
    s1, s2 = doc["slides"]
    # the combinations this example exists for
    evs1 = {e["id"]: e for e in s1["events"]}
    assert evs1["ev.grow"]["mode"] == "morph" and evs1["ev.shrink"]["mode"] == "crossfade"
    assert evs1["ev.grow"]["at_s"] == evs1["ev.shrink"]["at_s"]          # morph and cross-fade at the same time
    assert "routes" in s1["layers"] and "territories" in s1["layers"] and s1["units"]
    assert s2["network"] and s2["links"] and s2["phases"] and {"move_unit", "engage", "unit_state"} <= {
        e["action"] for e in s2["events"]}
    for sl in (s1, s2):
        p = MP.plan(sl, 1920, 1080)
        assert [x["id"] for x in p["labels"] if not x["placed"]] == []


def test_example_build_tool_is_reproducible():
    r = subprocess.run(["python3", str(BUILD_TOOL), "--check"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr


# ------------------------------------------------------------------------------------------- 3. date chip
def test_chip_fades_are_capped_and_short_events_are_unchanged():
    def old(tp, t):   # the formula before the cap
        out, ch = [], tp["chip"]
        for k, c in enumerate(ch):
            a = T.alpha_at({"t0": c["t0"] + c["d"] / 2, "d": c["d"] / 2, "ease": c["ease"]}, t)
            if k + 1 < len(ch):
                n = ch[k + 1]
                a = a * (1.0 - T.alpha_at({"t0": n["t0"], "d": n["d"] / 2, "ease": n["ease"]}, t))
            out.append(a)
        return out
    short = {"chip": [{"t0": 0.8, "d": 1.0, "ease": "soft_in_out", "text": "a"},
                      {"t0": 4.0, "d": 2.6, "ease": "soft_in_out", "text": "b"}]}
    for i in range(0, 900):
        t = i / 100
        assert T.chip_alphas(short, t) == old(short, t)
    long = {"chip": [{"t0": 0.8, "d": 1.0, "ease": "soft_in_out", "text": "a"},
                     {"t0": 4.0, "d": 6.5, "ease": "soft_in_out", "text": "b"}]}
    mid = 4.0 + 6.5 / 2
    a = T.chip_alphas(long, mid - T.CHIP_FADE_MAX_S - 0.01)
    assert a[0] == 1.0 and a[1] == 0.0                       # the old date still shows until just before the middle
    assert T.chip_alphas(long, mid + T.CHIP_FADE_MAX_S) == [0.0, 1.0]
    # empty-chip time (both dates below 0.3): under a second, was over two seconds
    blank = sum(1 for i in range(0, 1200) if max(T.chip_alphas(long, i / 100)) < 0.3 and i / 100 > 2)
    assert blank / 100 < 1.0 < sum(1 for i in range(0, 1200) if max(old(long, i / 100)) < 0.3 and i / 100 > 2) / 100


@needs_node
def test_chip_alphas_parity_with_the_cap():
    tp = {"chip": [{"t0": 0.8, "d": 1.0, "ease": "soft_in_out", "text": "a"},
                   {"t0": 4.0, "d": 6.5, "ease": "slow_in_out", "text": "b"},
                   {"t0": 12.0, "d": 2.0, "ease": "linear", "text": "c"}]}
    ts = [i / 10 for i in range(0, 160)]
    out = _node(_harness(f"const tp={json.dumps(tp)};console.log(JSON.stringify({json.dumps(ts)}.map(t=>TR.chipAlphas(tp,t))));"))
    assert out == [T.chip_alphas(tp, t) for t in ts]


# ------------------------------------------------------------------------------------------- 4. unit obstacles
def test_units_placed_after_the_camera_moves_in_do_not_block_labels_at_the_wide_view():
    s2 = _doc()["slides"][1]
    p = MP.plan(s2, 1920, 1080)
    assert {x["id"]: x["placed"] for x in p["labels"]}["site.tyre"] is True
    frame = MapFrame(s2["map"])
    windows = CH.track_sample_windows(p["track"], MP.slide_viewport(MP.active_camera(s2, 1920, 1080), 1920, 1080, frame))
    assert len(windows) == len(p["cameras"])
    assert windows[0] == (0.0, p["track"]["segs"][0]["t0"]) and windows[-1][1] == float("inf")
    # without windows (the old rule) the same scene loses the Tyre label
    old = MP.unit_obstacles
    try:
        MP.unit_obstacles = lambda slide, frame, bp, cams, vp, windows=None: old(slide, frame, bp, cams, vp, None)
        q = MP.plan(s2, 1920, 1080)
    finally:
        MP.unit_obstacles = old
    assert {x["id"]: x["placed"] for x in q["labels"]}["site.tyre"] is False


def test_unit_obstacles_without_place_events_are_unchanged():
    """Units without a place event (on the map from the start) block labels at every sample, as before."""
    doc = yaml.safe_load((ROOT / "examples" / "history-battle-phases" / "video.yaml").read_text(encoding="utf-8"))
    s = doc["slides"][0]
    frame = MapFrame(s["map"])
    p = MP.plan(s, 1920, 1080)
    vp = MP.slide_viewport(MP.active_camera(s, 1920, 1080), 1920, 1080, frame)
    bp = MP.battle_plan(s, frame)
    placed = {e["target"] for e in s["events"] if e.get("action") == "place"}
    a = MP.unit_obstacles(s, frame, bp, p["cameras"], vp, None)
    b = MP.unit_obstacles(s, frame, bp, p["cameras"], vp, CH.track_sample_windows(p["track"], vp))
    order = [u for u in bp["order"]]
    i = 0
    for uid in order:
        n = 1 + len(bp["units"][uid]["moves"])
        for _ in range(n):
            if uid not in placed:
                assert a[i] == b[i], uid
            i += 1


@needs_node
@pytest.mark.parametrize("k", [0, 1])
def test_whole_map_plan_parity_on_the_showcase(k):
    s = _doc()["slides"][k]
    js = _harness(f"const s={json.dumps(s)};const p=Cc.plan(s,1920,1080);"
                  "delete p._frame;delete p._vp;delete p._requests;console.log(JSON.stringify(p));")
    out = _node(js)
    py = json.loads(json.dumps(MP.plan(s, 1920, 1080)))
    for key in ("labels", "legend", "chip", "territories", "symbols", "network"):
        assert out[key] == py[key], key


# ------------------------------------------------------------------------------------------- 1 + 2. morph drawing
def _stage(slide_index, times):
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EXAMPLE, auto_lipsync=False, fps=30)
    slide = _prepare_stage_slide(proj["slides"][slide_index], "16:9", fps=30)
    out = []
    try:
        with pw.sync_playwright() as p:
            from khordegir.browser import launch_chromium
            b = launch_chromium(p)
            page = b.new_page(viewport={"width": 1920, "height": 1080})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.route(re.compile(r"^https?://"), lambda r: r.abort())
            page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load", timeout=90000)
            page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})", [slide, proj["theme"]])
            for t in times:
                page.evaluate("t => Stage.seek(t)", t)
                out.append(page.evaluate("""() => {
                  const g = document.querySelector('#stage [data-highlight="gain"]');
                  const m = document.querySelector('#stage [data-morph]');
                  const paths = m ? m.querySelectorAll('path') : [];
                  return { gain: g ? g.querySelector('path').getAttribute('d') : null,
                           gainOp: g ? +g.querySelector('path').getAttribute('fill-opacity') : null,
                           morphD: paths.length ? paths[0].getAttribute('d') : null,
                           morphVis: paths.length ? paths[0].getAttribute('visibility') : null,
                           morphOp: paths.length ? +paths[0].getAttribute('fill-opacity') : null,
                           labels: Array.from(document.querySelectorAll('#stage [data-label]')).map(x => x.getAttribute('data-label')) };
                }"""))
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    return out, [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e]


def test_real_stage_morph_highlight_follows_the_moving_outline_and_fill_eases():
    s1 = _doc()["slides"][0]
    ev = next(e for e in s1["events"] if e["id"] == "ev.grow")
    t0, d = ev["at_s"], ev["duration_s"]
    times = [t0 + d * 0.25, t0 + d * 0.6, t0 + d + 0.2]
    got, errors = _stage(0, times)
    assert errors == []
    frame = MapFrame(s1["map"])
    tp = T.plan(s1, frame, frame.width, frame.height)
    a = next(x for x in tp["states"] if x["id"] == "st.mac.334")
    b = next(x for x in tp["states"] if x["id"] == "st.mac.333")
    fa = T.DRAW["fill_opacity"]   # the old state (medium certainty) fills at the plain opacity
    for t, g in zip(times[:2], got[:2]):
        assert g["morphVis"] == "visible" and g["gain"] is not None
        assert g["gain"] == g["morphD"], t                     # the gain area is the moving shape (masked by the old)
        assert g["gainOp"] > 0
    # fill opacity moves monotonically from the old state's towards the new state's (no step at either end)
    assert a["uncertain"] is False and b["uncertain"] is True
    assert got[0]["morphOp"] > got[1]["morphOp"]
    assert abs(got[0]["morphOp"] - fa) < fa                   # still near the old fill early on
    # after the morph: hidden moving shape, the highlight back on the new outline
    assert got[2]["morphVis"] == "hidden" and got[2]["gain"] != got[1]["gain"]
    for k in ("pol.macedon", "pol.achaemenid", "battle.issus", "battle.granicus", "route.alexander"):
        assert k in got[0]["labels"]


def test_existing_example_label_plans_are_unchanged_by_time_aware_obstacles():
    """No other example places a unit after the camera has left a view, so their map plans (and renders) are the
    same with and without sample windows."""
    old = MP.unit_obstacles
    for path in sorted((ROOT / "examples").glob("history-*/video.yaml")):
        if path.parent.name == "history-showcase":
            continue
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        for s in doc["slides"]:
            if s.get("template") != "history_map" or not s.get("map") or not s.get("units"):
                continue
            for w, h in ((1920, 1080), (1080, 1920)):
                a = MP.plan(s, w, h)
                try:
                    MP.unit_obstacles = lambda slide, frame, bp, cams, vp, windows=None: old(slide, frame, bp, cams, vp, None)
                    b = MP.plan(s, w, h)
                finally:
                    MP.unit_obstacles = old
                assert a["labels"] == b["labels"], (path.parent.name, w, h)


def test_showcase_key_sites_are_never_under_a_fixed_box_where_the_camera_rests():
    """Render inspection (merge with the legend/key layout round): at the wide opening view of beat 2 the Rhodes hub
    ring sat half under the title cartouche (map north edge 37.6; now 38.1). framing_issues only reports key sites across
    formats (a site under a box in the reference format is not reported), so check them here directly."""
    from khordegir.history.layout import framing_state
    for i, s in enumerate(_doc()["slides"]):
        for fmt in ("16:9", "9:16"):
            st = framing_state(s, fmt)
            for sid, whys in st["sites"].items():
                assert not any(w and w.startswith("under") for w in whys), (i, fmt, sid, whys)
