"""Performance budget of a crowded history_map (Phase 2.4).

Stress fixture: the history-territories scene (changing territories, 2.3) + the trade network (4.2) + the Gaugamela
units, phases and battle moves (3.1 / 3.2) + an animated route (2.2), then crowded on purpose: +80 labelled cities,
+24 units, +24 hubs and +40 links between them, +6 animated routes. Measured (2-CPU arm64 sandbox, Playwright
Chromium; 112 labels of which 19 placed at 16:9 / 55 at 9:16, 36 units, 51 links, 7 routes; see HANDOFF "Phase 2.4
checkpoint"): Python ``map_plan.plan`` 33 ms, stage ``Stage.load`` (plan + build) 332 ms (16:9) / 305 ms (9:16), per
frame ``Stage.seek`` (all per-frame state + forced style / layout) median 18.0 / 19.5 ms (p95 24 / 31 ms), and seek +
screenshot (what a png-seq render does per frame) median 318 / 303 ms — the raster and PNG encode dominate, the
history code is ~6 % of a frame, so nothing was optimised. The budgets below are ~4× the measurements: a real
regression is caught, a slower CI machine is not.
"""
from __future__ import annotations

import copy
import random
import re
import statistics
import time
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "khordegir" / "stage"
EX = ROOT / "examples"
FPS = 30

# budgets, milliseconds (see the module docstring for the measured values)
BUDGET_PY_PLAN = 200        # measured 33 ms
BUDGET_LOAD = 1500          # measured 305–332 ms
BUDGET_SEEK_MEDIAN = 80     # measured 18.0 ms (16:9) / 19.5 ms (9:16)
BUDGET_SEEK_P95 = 150       # measured 24 / 31 ms
BUDGET_FRAME_MEDIAN = 1200  # measured 318 / 303 ms (seek + mediaReady + PNG screenshot)

N_CITIES, N_UNITS, N_HUBS, N_LINKS, N_ROUTES = 80, 24, 24, 40, 6


def _y(name):
    return yaml.safe_load((EX / name / "video.yaml").read_text(encoding="utf-8"))


def stress_slide():
    """(raw slide for the Python plan, territories project) — every round-two layer, crowded."""
    from khordegir.history import battle as B
    from khordegir.history import network as NW
    raw = _y("history-territories")["slides"][0]
    nraw = _y("history-trade-network")["slides"][0]
    braw = _y("history-battle-phases")["slides"][0]
    tids = {f["id"] for f in raw["features"]}
    sites = {h["site"] for h in nraw["hubs"]}
    raw["features"] = raw["features"] + [f for f in nraw["features"] if f["id"] in sites and f["id"] not in tids]
    lon0, lat0, lon1, lat1 = raw["map"]["bounds"]
    rnd = random.Random(2024)
    cities = []
    for i in range(N_CITIES):
        cities.append({"id": f"site.stress{i:03d}", "kind": "city", "label": f"Stress town {i}", "certainty": "low",
                       "geometry": {"type": "point", "coordinates": [round(lon0 + (lon1 - lon0) * rnd.uniform(0.05, 0.95), 3),
                                                                    round(lat0 + (lat1 - lat0) * rnd.uniform(0.05, 0.95), 3)]}})
    routes = []
    for i in range(N_ROUTES + 1):
        pts = [[round(lon0 + (lon1 - lon0) * rnd.uniform(0.1, 0.9), 3), round(lat0 + (lat1 - lat0) * rnd.uniform(0.1, 0.9), 3)]
               for _ in range(4)]
        routes.append({"id": f"route.stress{i}", "kind": "trade_route", "label": f"Stress road {i}", "certainty": "medium",
                       "priority": "secondary", "geometry": {"type": "line", "coordinates": pts}})
    raw["features"] += cities + routes
    for k in ("network", "hubs", "links"):
        raw[k] = copy.deepcopy(nraw[k])
    src = (nraw["hubs"][0].get("source_refs") or [])[:1]
    for i in range(N_HUBS):
        raw["hubs"].append({"id": f"hub.stress{i:02d}", "site": cities[i]["id"], "importance": "minor", "kind": "market",
                            "certainty": "low", "source_refs": src})
    hub_ids = [h["id"] for h in raw["hubs"]]
    for i in range(N_LINKS):
        a, b = rnd.sample(hub_ids, 2)
        raw["links"].append({"id": f"link.stress{i:02d}", "from": a, "to": b, "certainty": "low", "direction": "forward",
                             "goods": ["stress goods"], "source_refs": src})
    for k in ("unit_pack", "sides", "units", "phases"):
        raw[k] = copy.deepcopy(braw[k])
    base_units = list(raw["units"])
    for i in range(N_UNITS):
        u = copy.deepcopy(base_units[i % len(base_units)])
        u["id"] = f"u.stress{i:02d}"
        u["label"] = f"Stress unit {i}"
        u["anchor"] = [round(rnd.uniform(0.1, 0.9), 3), round(rnd.uniform(0.15, 0.85), 3)]
        raw["units"].append(u)
    bevs = [copy.deepcopy(e) for e in braw["events"] if e.get("action") in B.BATTLE_ACTIONS and float(e.get("at_s", 0)) < 22]
    raw["events"] = raw["events"] + [e for e in nraw["events"] if e["action"] in NW.NETWORK_ACTIONS] + bevs + [
        {"id": f"ev.rt{i}", "action": "reveal_route", "target": r["id"], "at_s": 1 + i, "duration_s": 12} for i, r in enumerate(routes)]
    raw["phases"] = [ph for ph in raw["phases"] if float(ph["at_s"]) + float(ph["duration_s"]) <= 22]
    lay = raw["layers"]
    raw["layers"] = lay[:lay.index("territories") + 1] + ["routes"] + lay[lay.index("territories") + 1:]
    return raw


def _counts(p):
    return {"labels": len(p["labels"]), "placed": sum(1 for x in p["labels"] if x["placed"]),
            "units": len(p["battle"]["units"]) if p["battle"] else 0,
            "links": len(p["network"]["links"]) if p["network"] else 0, "routes": len(p["routes"] or [])}


def test_stress_fixture_is_crowded_and_python_plan_is_in_budget():
    from khordegir.history import map_plan as MP
    raw = stress_slide()
    t0 = time.perf_counter()
    p = MP.plan(raw, 1920, 1080)
    ms = (time.perf_counter() - t0) * 1000
    c = _counts(p)
    assert c["labels"] >= N_CITIES and c["units"] >= N_UNITS and c["links"] >= N_LINKS and c["routes"] >= N_ROUTES, c
    assert ms <= BUDGET_PY_PLAN, f"map_plan.plan took {ms:.0f} ms (budget {BUDGET_PY_PLAN})"


def measure(fmt="16:9", times=None):
    """Load the stress slide in a real stage and time load / seek / seek+screenshot. Returns a dict of ms numbers."""
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.browser import launch_chromium
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EX / "history-territories", auto_lipsync=False, fps=FPS)
    raw = stress_slide()
    slide = copy.deepcopy(proj["slides"][0])
    for k in ("layers", "features", "network", "hubs", "links", "events", "unit_pack", "sides", "units", "phases"):
        slide[k] = copy.deepcopy(raw[k])
    w, h = (1080, 1920) if fmt == "9:16" else (1920, 1080)
    slide = _prepare_stage_slide(slide, fmt, fps=FPS)
    times = times or [i * 0.7 for i in range(30)]
    with pw.sync_playwright() as p:
        b = launch_chromium(p)
        page = b.new_page(viewport={"width": w, "height": h})
        page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route(re.compile(r"^https?://"), lambda r: r.abort())
        page.goto((STAGE / "stage.html").as_uri() + f"?format={fmt}", wait_until="load")
        load_ms = page.evaluate("""async ([s, th, f]) => { const t0 = performance.now();
            await Stage.load(s, {theme: th, format: f, fps: 30}); return performance.now() - t0; }""", [slide, proj["theme"], fmt])
        err = page.evaluate("document.body.innerText.includes('history_map:')")
        seek, frame = [], []
        for t in times:
            t0 = time.perf_counter()
            seek.append(page.evaluate("""async t => { const t0 = performance.now(); Stage.seek(t);
                document.querySelector('#stage').getBoundingClientRect(); const d = performance.now() - t0;
                if (Stage.mediaReady) await Stage.mediaReady(); return d; }""", t))
            page.screenshot(type="png")
            frame.append((time.perf_counter() - t0) * 1000)
        units = page.evaluate("document.querySelectorAll('#stage [data-unit]').length")
        b.close()
    assert not errors and not err, errors
    q = lambda xs, f: sorted(xs)[min(len(xs) - 1, int(f * len(xs)))]  # noqa: E731
    return {"load": load_ms, "seek_median": statistics.median(seek), "seek_p95": q(seek, 0.95), "seek_max": max(seek),
            "frame_median": statistics.median(frame), "frame_p95": q(frame, 0.95), "units_drawn": units}


@pytest.mark.parametrize("fmt", ["16:9", "9:16"])
def test_stage_load_and_per_frame_time_are_in_budget(fmt):
    try:
        m = measure(fmt)
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    print(fmt, {k: round(v, 1) for k, v in m.items()})
    assert m["units_drawn"] >= N_UNITS
    assert m["load"] <= BUDGET_LOAD, m
    assert m["seek_median"] <= BUDGET_SEEK_MEDIAN, m
    assert m["seek_p95"] <= BUDGET_SEEK_P95, m
    assert m["frame_median"] <= BUDGET_FRAME_MEDIAN, m
