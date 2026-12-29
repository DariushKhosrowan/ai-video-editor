"""Polish round — collision-aware placement of the map overlays (legend + sides key) in history_map.

Before: the sides key was stacked above the legend whatever the legend's corner, so above a tall top-right legend it
went off the top of the frame (seen during camera zooms of a units + route + territories scene); the 3.2 fallback put
it beside the legend in the middle of the map; at 9:16 it could overlap the legend, and a top-corner legend could
overlap the date chip / phase card / cartouche. Map labels did not avoid the key.

Now (``layout.arrange_boxes`` / ``Stage.history.carto.arrangeBoxes``): the legend keeps its corner (moved under a top
box it would cover), shrinks to two columns or moves corner only when needed; the key is stacked on the legend's
inner side (above a bottom legend, below a top one), else beside it, else a free corner — always inside the safe frame
and clear of every other fixed box; labels avoid the key; everything is camera-independent (no jitter).

* plan math: example layouts unchanged (their 16:9 render hashes stay), every example + the combined scene clean at
  16:9 / 9:16 / 1:1, top-legend cases, two-column and corner fallbacks, the no-clean-layout fallback stays in frame,
  labels never under the key;
* Python ↔ JS twins bit-identical (random arrangements + whole plans of the combined scene variants);
* real stage across a camera zoom: the drawn key = plan box, constant across frames, inside the safe frame, clear of
  the drawn legend, chip and every drawn map label, at 16:9 and 9:16.
"""
from __future__ import annotations

import copy
import json
import random
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from khordegir.history import labels as L
from khordegir.history import layout as LY
from khordegir.history import map_plan as MP

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EXAMPLES = ROOT / "examples"
SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _map_slides():
    out = []
    for p in sorted(EXAMPLES.glob("history-*")):
        doc = yaml.safe_load((p / "video.yaml").read_text(encoding="utf-8")) or {}
        for i, s in enumerate(doc.get("slides") or []):
            if isinstance(s, dict) and s.get("template") == "history_map" and s.get("map"):
                out.append((p.name, i, s))
    return out


def _combo():
    """The scene the bug was seen in: route campaign + changing territories + units (tall top-right legend)."""
    from khordegir.history import territories as T
    route = yaml.safe_load((EXAMPLES / "history-route-campaign" / "video.yaml").read_text(encoding="utf-8"))
    terr = yaml.safe_load((EXAMPLES / "history-territories" / "video.yaml").read_text(encoding="utf-8"))["slides"][0]
    units = yaml.safe_load((EXAMPLES / "history-units-formations" / "video.yaml").read_text(encoding="utf-8"))["slides"][1]
    slide = copy.deepcopy(route["slides"][0])
    layers = list(slide["layers"])
    layers.insert(layers.index("graticule") + 1, "territories")
    slide["layers"] = layers
    slide["polities"] = copy.deepcopy(terr["polities"])
    slide["features"] = list(slide["features"]) + copy.deepcopy([f for f in terr["features"] if f.get("polity")])
    slide["events"] = list(slide["events"]) + copy.deepcopy([e for e in terr["events"] if e["action"] in T.ACTIONS])
    for k in ("unit_pack", "sides", "units"):
        slide[k] = copy.deepcopy(units[k])
    return slide


def _variants():
    out = []
    base = _combo()
    for title in ("", "Alexander"):
        for pos in ("top_right", "top_left", "bottom_right", "bottom_left"):
            s = copy.deepcopy(base)
            s["title"], s["period_label"] = title, ("334–330 BCE" if title else "")
            s["legend"] = dict(s.get("legend") or {}, position=pos)
            out.append(s)
    return out


def _inside(b, w, h, m=L.MARGIN):
    return b[0] >= m - 1e-9 and b[1] >= m - 1e-9 and b[0] + b[2] <= w - m + 1e-9 and b[1] + b[3] <= h - m + 1e-9


def _fixed(p):
    return [b for b in (p["cartouche"], p["chip"], p["phase_box"], p["legend"]["box"], p["units_key"]) if b]


# ------------------------------------------------------------------------------------------------ plan math
def test_example_layouts_are_unchanged():
    """The examples' legend / key boxes are the pre-polish ones (their render hashes must not move)."""
    want = {("history-battle-phases", 0, "16:9"): (None, [64, 816, 538, 200]),
            ("history-battle-phases", 0, "9:16"): (None, [64, 1480, 538, 200]),
            ("history-map-sequence", 2, "16:9"): ([40, 731, 376, 309], [40, 561, 458, 156]),
            ("history-map-sequence", 2, "9:16"): ([64, 1371, 376, 309], [64, 1201, 458, 156]),
            ("history-units-formations", 1, "16:9"): ([1525, 901, 355, 139], [1422, 731, 458, 156]),
            ("history-units-formations", 1, "9:16"): ([661, 1541, 355, 139], [558, 1371, 458, 156]),
            ("history-route-campaign", 0, "16:9"): ([1525, 40, 355, 411], None),
            ("history-trade-network", 0, "16:9"): ([1428, 527, 452, 513], None),
            ("history-territories", 0, "16:9"): ([40, 425, 355, 615], None)}
    seen = set()
    for name, i, s in _map_slides():
        for fmt in ("16:9", "9:16"):
            if (name, i, fmt) not in want:
                continue
            p = MP.plan(s, *SIZES[fmt])
            lb, kb = want[(name, i, fmt)]
            got_l = [round(x) for x in p["legend"]["box"]] if p["legend"]["box"] else None
            got_k = [round(x) for x in p["units_key"]] if p["units_key"] else None
            assert (got_l, got_k) == (lb, kb), (name, i, fmt)
            seen.add((name, i, fmt))
    assert seen == set(want)


@pytest.mark.parametrize("fmt", ["16:9", "9:16", "1:1"])
def test_every_layout_is_clean_and_inside_the_safe_frame(fmt):
    w, h = SIZES[fmt]
    cases = [(n, i, s) for n, i, s in _map_slides()] + [("combo", k, s) for k, s in enumerate(_variants())]
    for name, i, s in cases:
        p = MP.plan(s, w, h)
        boxes = _fixed(p)
        ours = [b for b in (p["legend"]["box"], p["units_key"]) if b]
        for b in ours:
            assert _inside(b, w, h), (name, i, fmt, b)
            for c in boxes:
                assert c is b or not L._hit(b, c), (name, i, fmt, b, c)
        # top boxes among themselves (cartouche vs phase card at 1:1) are placed by their own phases, not here
        bad = [m for _, m in LY.layout_issues(s, fmt) if ("overflows" in m or "overlap" in m)
               and ("legend" in m.split("—")[0] or "sides key" in m.split("—")[0])]
        assert not bad, (name, i, fmt, bad)


def test_key_goes_below_a_top_legend_and_stays_in_the_frame():
    """The reported bug: tall top-right legend + units → the key was placed above it (off the top) / mid-map."""
    s = _combo()
    p = MP.plan(s, 1920, 1080)
    lb, kb = p["legend"]["box"], p["units_key"]
    assert lb[1] == 40 and lb[3] > 700                               # tall top-right legend, kept in its corner
    assert kb[1] == lb[1] + lb[3] + L.KEY["gap"]                     # stacked below it
    assert abs((kb[0] + kb[2]) - (lb[0] + lb[2])) < 1e-9             # right edges aligned
    assert _inside(kb, 1920, 1080)
    p9 = MP.plan(s, 1080, 1920)                                      # 9:16: the top legend moves under the date chip
    chip, lb9, kb9 = p9["chip"], p9["legend"]["box"], p9["units_key"]
    assert lb9[1] == chip[1] + chip[3] + L.KEY["gap"] and kb9[1] == lb9[1] + lb9[3] + L.KEY["gap"]
    assert not L._hit(kb9, lb9) and not L._hit(lb9, chip)


def test_top_left_legend_moves_under_the_cartouche_and_chip():
    s = _combo()
    s["title"], s["period_label"], s["legend"] = "Alexander", "334–330 BCE", dict(s.get("legend") or {}, position="top_left")
    p = MP.plan(s, 1920, 1080)
    lb, chip = p["legend"]["box"], p["chip"]
    assert lb[0] == L.LEGEND_MARGIN and lb[1] == chip[1] + chip[3] + L.KEY["gap"]
    assert not any(L._hit(lb, b) for b in (p["cartouche"], chip))


def test_arrange_shrinks_to_two_columns_then_moves_corner():
    rows = [{"text": f"Legend row number {k}"} for k in range(26)]
    first = {"cols": 1, "w": 0.0, "h": 0.0, "col_w": None}
    lb0 = L.legend_box(rows, "Legend", "bottom_right", 1920, 1080)
    first["w"], first["h"] = lb0[2], lb0[3]
    var = L.legend_variants(rows, "Legend", first, 1920, 1080)
    assert [v["cols"] for v in var] == [1, 2] and var[1]["h"] < var[0]["h"]
    phase = [1201.0, 56.0, 654.0, 128.0]                             # a phase card top-right
    ar = LY.arrange_boxes(1920, 1080, [phase], {"position": "bottom_right", "variants": var}, (458.0, 156.0))
    assert ar["cost"] == 0 and ar["cols"] == 2 and ar["legend"][0] + ar["legend"][2] == 1920 - L.LEGEND_MARGIN
    assert not L._hit(ar["key"], ar["legend"]) and not L._hit(ar["key"], phase)
    # a top box covering the whole right side: one column does not fit there, two columns do not either → other corner
    wall = [1000.0, 24.0, 896.0, 1000.0]
    ar = LY.arrange_boxes(1920, 1080, [wall], {"position": "top_right", "variants": var[:1]}, None)
    assert ar["cost"] == 0 and ar["legend"][0] == L.LEGEND_MARGIN


def test_no_clean_layout_keeps_the_key_inside_the_frame():
    tops = [[24.0, 24.0, 1872.0, 1032.0]]                            # nothing is free
    ar = LY.arrange_boxes(1920, 1080, tops, None, (458.0, 156.0))
    assert ar["cost"] > 0 and _inside(ar["key"], 1920, 1080)          # least overlap, still inside the safe frame
    ar = LY.arrange_boxes(1920, 1080, [], None, (2400.0, 1400.0))     # larger than the frame: pinned to its top-left
    assert ar["key"][:2] == (L.MARGIN, L.MARGIN)


def test_labels_never_sit_under_the_sides_key():
    cases = [(n, i, s) for n, i, s in _map_slides() if s.get("sides")] + [("combo", k, s) for k, s in enumerate(_variants())]
    for name, i, s in cases:
        for fmt in ("16:9", "9:16"):
            p = MP.plan(s, *SIZES[fmt])
            kb = p["units_key"]
            assert kb
            for lab in p["labels"]:
                if lab["placed"]:
                    assert not L._hit((lab["x"], lab["y"], lab["w"], lab["h"]), kb), (name, i, fmt, lab["id"])


def test_layout_is_deterministic_and_camera_independent():
    s = _combo()
    a, b = MP.plan(s, 1920, 1080), MP.plan(copy.deepcopy(s), 1920, 1080)
    assert a["units_key"] == b["units_key"] and a["legend"] == b["legend"]
    s2 = copy.deepcopy(s)
    s2["camera"] = {"from": {"x": 0.2, "y": 0.3, "zoom": 3}, "to": {"x": 0.8, "y": 0.7, "zoom": 1}, "duration_s": 5}
    c = MP.plan(s2, 1920, 1080)
    assert c["units_key"] == a["units_key"] and c["legend"]["box"] == a["legend"]["box"]


# ------------------------------------------------------------------------------------------------ twins
def _harness(body):
    files = json.dumps([str(STAGE / f) for f in ("history-contract.js", "history-geodata.js", "history-core.js",
                                                  "history-carto.js", "history-units.js", "history-territories.js",
                                                  "history-network.js")])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history;" + body)


def _node(js):
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, timeout=120)   # stdin: long scripts
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout)


@needs_node
def test_twins_arrange_boxes_bit_identical():
    rnd = random.Random(11)
    cases = []
    for _ in range(300):
        w, h = rnd.choice(list(SIZES.values()))
        tops = [[rnd.uniform(0, w * 0.7), rnd.uniform(0, h * 0.3), rnd.uniform(80, w * 0.6), rnd.uniform(40, 260)]
                for _ in range(rnd.randint(0, 3))]
        n = rnd.randint(0, 30)
        rows = [{"text": "row " + "x" * rnd.randint(1, 30)} for _ in range(n)]
        pos = rnd.choice(["bottom_right", "bottom_left", "top_right", "top_left"])
        legend = None
        if n:
            lb0 = (L.legend_portrait(rows, "Legend", pos, w, h) if h > w else None)
            first = ({"cols": lb0["cols"], "w": lb0["box"][2], "h": lb0["box"][3], "col_w": lb0["col_w"]} if lb0 else None)
            if first is None:
                b = L.legend_box(rows, "Legend", pos, w, h)
                first = {"cols": 1, "w": b[2], "h": b[3], "col_w": None}
            legend = {"position": pos, "rows": rows, "first": first}
        key = [rnd.uniform(200, 700), rnd.uniform(80, 400)] if rnd.random() < 0.8 else None
        cases.append({"w": w, "h": h, "tops": tops, "legend": legend, "key": key})
    py = []
    for c in cases:
        lg = c["legend"]
        spec = ({"position": lg["position"], "variants": L.legend_variants(lg["rows"], "Legend", lg["first"], c["w"], c["h"])}
                if lg else None)
        py.append(LY.arrange_boxes(c["w"], c["h"], c["tops"], spec, tuple(c["key"]) if c["key"] else None))
    js = _harness(f"const S={json.dumps(cases)};const C=H.carto;"
                  "process.stdout.write(JSON.stringify(S.map(c=>{const lg=c.legend;"
                  "const spec=lg?{position:lg.position,variants:C.legendVariants(lg.rows,'Legend',lg.first,c.w,c.h)}:null;"
                  "return C.arrangeBoxes(c.w,c.h,c.tops,spec,c.key);})));")
    assert _node(js) == json.loads(json.dumps(py))


@needs_node
def test_twins_whole_plan_of_the_combined_scene():
    cases = _variants()
    js = _harness(f"const S={json.dumps(cases)};const out=[];"
                  "for(const s of S) for(const [w,h] of [[1920,1080],[1080,1920],[1080,1080]]){const p=H.carto.plan(s,w,h);"
                  "out.push({legend:p.legend.box,key:p.units_key,layout:p.layout,labels:p.labels});}"
                  "process.stdout.write(JSON.stringify(out));")
    got = _node(js)
    py = []
    for s in cases:
        for w, h in ((1920, 1080), (1080, 1920), (1080, 1080)):
            p = MP.plan(s, w, h)
            py.append({"legend": p["legend"]["box"], "key": p["units_key"], "layout": p["layout"], "labels": p["labels"]})
    assert got == json.loads(json.dumps(py))


# ------------------------------------------------------------------------------------------------ real stage
PROBE = """() => {
  const r = (e) => { const b = e.getBoundingClientRect(); return [b.x, b.y, b.width, b.height]; };
  const k = document.querySelector('#stage [data-units-key]');
  const kr = k ? k.querySelector('rect') : null;
  const m = k ? /translate\\(([-\\d.]+),([-\\d.]+)\\)/.exec(k.getAttribute('transform')) : null;
  const labels = Array.from(document.querySelectorAll('#stage g[data-label]'))
    .filter((g) => +getComputedStyle(g).opacity > 0.01 && g.getBoundingClientRect().width > 0)
    .map((g) => [g.getAttribute('data-label'), r(g)]);
  return { key: kr ? r(kr) : null, keyAttr: m ? [+m[1], +m[2], +kr.getAttribute('width'), +kr.getAttribute('height')] : null,
    labels, cam: Stage._historyCam, plan: { key: Stage._historyPlan.units_key, legend: Stage._historyPlan.legend.box,
    chip: Stage._historyPlan.chip, cart: Stage._historyPlan.cartouche } };
}"""


def _hit_px(a, b, tol=1.0):
    return a[0] + tol < b[0] + b[2] and b[0] + tol < a[0] + a[2] and a[1] + tol < b[1] + b[3] and b[1] + tol < a[1] + a[3]


@pytest.mark.parametrize("fmt", ["16:9", "9:16"])
def test_real_stage_key_is_fixed_in_frame_and_clear_across_a_zoom(fmt):
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.browser import launch_chromium
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    theme = load_project(EXAMPLES / "history-route-campaign", auto_lipsync=False, fps=30)["theme"]
    w, h = SIZES[fmt]
    slide = _prepare_stage_slide(_combo(), fmt, fps=30)
    times = [2.0, 4.0, 5.8, 8.0, 10.0, 14.0, 20.0, 5.8]   # through the zoom-ins, revisiting a frame
    out = []
    try:
        with pw.sync_playwright() as p:
            b = launch_chromium(p)
            page = b.new_page(viewport={"width": w, "height": h})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route(re.compile(r"^https?://"), lambda r: r.abort())
            page.goto((STAGE / "stage.html").as_uri() + f"?format={fmt}", wait_until="load", timeout=120000)   # slow shared CI
            page.evaluate("async ([s, th, f]) => await Stage.load(s, {theme: th, format: f, fps: 30})", [slide, theme, fmt])
            for t in times:
                page.evaluate("t => Stage.seek(t)", t)
                out.append(page.evaluate(PROBE))
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    assert errors == []
    zooms = {round(o["cam"]["zoom"], 3) for o in out}
    assert len(zooms) >= 2                                            # the camera does zoom over these frames
    first = out[0]
    for o in out:
        assert o["keyAttr"] is not None
        for a, c in zip(o["keyAttr"], o["plan"]["key"]):
            assert abs(a - c) <= 0.006                                # drawn where the planner put it
        assert o["key"] == first["key"]                               # no jitter: same pixels box every frame
        kb = o["key"]
        assert _inside(kb, w, h, L.MARGIN - 1.5)                      # stroke half-width
        for other in (o["plan"]["legend"], o["plan"]["chip"], o["plan"]["cart"]):
            if other:
                assert not _hit_px(kb, other)
        for lid, lb in o["labels"]:
            assert not _hit_px(kb, lb, 2.0), (fmt, lid, lb, kb)        # drawn labels (text halo incl.) avoid the key
