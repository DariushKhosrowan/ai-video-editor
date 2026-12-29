"""Phase 2.1 — cartographic data model, projections, layer stack and labels (history_map map mode).

Python side: khordegir/history/{projection,cartography,labels,map_plan}.py. Stage side: stage/history-carto.js, run in
node (vm sandbox, with the generated history-contract.js / history-geodata.js and history-core.js) and compared:
natural_earth and everything downstream of it (frame, normalised coordinates, camera samples, symbol and label
positions) bit-identical; equirectangular / web_mercator within 1e-12 (libm cos / log / tan / atan / exp).
"""
from __future__ import annotations

import copy
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from khordegir.history import cartography as K
from khordegir.history import contract as C
from khordegir.history import labels as L
from khordegir.history import map_plan as MP
from khordegir.history import projection as P
from khordegir.history import stage_export as X
from khordegir.history import stage_math as M
from khordegir.history.registry import BUILTIN_REGISTRY, load_registry_file
from khordegir.history.validate import SceneContext, validate_scene

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "khordegir"
STAGE = PKG / "stage"
TPL = PKG / "templates" / "history_map"
EXAMPLE = ROOT / "examples" / "history-map-layers"
SMOKE = ROOT / "examples" / "history-stage-smoke"
TOL = 1e-12
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

LONLAT = [(-180, -85), (-179.5, 0), (0, 0), (23.73, 37.97), (35.5, 33.9), (44.42, 32.54), (52.89, 29.93),
          (179.99, 85.0), (-73.98, 40.75), (151.2, -33.87), (12.3456789, -0.000001)]
BOUNDS = [[17.5, 24, 54.5, 43.5], [-10, 35, 30, 60], [-180, -60, 180, 80], [100, -45, 160, -10], [-20, -10, 20, 10]]


def _example_slide():
    return yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))["slides"][0]


def _ctx():
    from khordegir.history.registry import load_for_project
    return SceneContext(sources={"src.a", "src.b"}, registry=load_for_project(ROOT, {}),
                        source_types={"src.a": "scholarly_source", "src.b": "primary_source"})


def _scene(**kw):
    s = {"id": "scene.t", "contract": "hsd/1.2.0", "map": {"projection": "natural_earth", "bounds": [20, 25, 50, 42]}}
    s.update(kw)
    return s


def _errors(issues, level="ERROR"):
    return " | ".join(f"{p}: {m}" for lv, p, m in issues if lv == level)


# ------------------------------------------------------------------------------------------- projections
def test_natural_earth_matches_reference_values():
    # Šavrič et al. 2011 polynomials: equator x-scale 0.8707, pole y = 1.4224 (d3-geo geoNaturalEarth1Raw)
    x, y = P.project("natural_earth", 180, 0)
    assert abs(x - math.pi * 0.8707) < 1e-15 and y == 0.0
    assert abs(P.project("natural_earth", 0, 90)[1] - 1.4223905067305962) < 1e-12
    assert P.project("natural_earth", -30, 40) == (-P.project("natural_earth", 30, 40)[0], P.project("natural_earth", 30, 40)[1])


def test_web_mercator_and_equirectangular_reference_values():
    assert P.project("web_mercator", 0, 0)[0] == 0.0 and abs(P.project("web_mercator", 0, 0)[1]) < 1e-15
    assert abs(P.project("web_mercator", 0, P.MERCATOR_MAX_LAT)[1] - math.pi) < 1e-8  # square world
    assert P.project("equirectangular", 90, 45, 0, 0.5) == (math.pi / 4, math.pi / 4)
    with pytest.raises(P.ProjectionError):
        P.project("web_mercator", 0, 86)
    with pytest.raises(P.ProjectionError):
        P.project("robinson", 0, 0)


@pytest.mark.parametrize("proj", P.PROJECTIONS)
def test_projection_round_trip(proj):
    for lon, lat in LONLAT:
        if proj == "web_mercator" and abs(lat) > P.MERCATOR_MAX_LAT:
            continue
        x, y = P.project(proj, lon, lat, 10.0, 0.8)
        lon2, lat2 = P.unproject(proj, x, y, 10.0, 0.8)
        assert abs(lon2 - lon) < 1e-9 and abs(lat2 - lat) < 1e-9, (proj, lon, lat, lon2, lat2)


@pytest.mark.parametrize("proj", P.PROJECTIONS)
def test_frame_maps_bounds_into_unit_square(proj):
    for b in BOUNDS:
        if proj == "web_mercator" and (abs(b[1]) > 85 or abs(b[3]) > 85):
            continue
        f = P.MapFrame({"projection": proj, "bounds": b})
        w, s, e, n = b
        samples = [(w + (e - w) * i / 8, s + (n - s) * j / 8) for i in range(9) for j in range(9)]
        us = [f.to_unit(lon, lat) for lon, lat in samples]
        assert min(u for u, _ in us) >= -1e-12 and max(u for u, _ in us) <= 1 + 1e-12
        assert min(v for _, v in us) == pytest.approx(0.0, abs=1e-12) and max(v for _, v in us) == pytest.approx(1.0, abs=1e-12)
        assert f.to_unit(f.center_lon, n)[1] == pytest.approx(0.0, abs=1e-12)  # north up, origin top-left
        assert f.to_unit(f.center_lon, s)[1] == pytest.approx(1.0, abs=1e-12)
        assert f.width == P.MAP_WIDTH and f.height == pytest.approx(P.MAP_WIDTH * (f.y1 - f.y0) / (f.x1 - f.x0))
        for lon, lat in samples[::7]:
            lo, la = f.from_unit(*f.to_unit(lon, lat))
            assert abs(lo - lon) < 1e-9 and abs(la - lat) < 1e-9
        if proj != "natural_earth":  # rectangular: the corners are the unit corners
            assert f.to_unit(w, n) == pytest.approx((0.0, 0.0), abs=1e-12)
            assert f.to_unit(e, s) == pytest.approx((1.0, 1.0), abs=1e-12)


def test_frame_defaults_are_explicit_and_the_chain_reaches_the_viewport():
    f = P.MapFrame({"projection": "equirectangular", "bounds": [20, 30, 40, 40]})
    assert f.center_lon == 30 and f.standard_parallel == 35 and f.k == math.cos(35 * P.DEG)
    assert f.graticule_step == P.DEFAULT_GRATICULE_STEP
    vp = M.viewport(1920, 1080, f.width, f.height)
    cam = M.clamp_camera({"x": 0.5, "y": 0.5, "zoom": 1}, vp)
    u, v = f.to_unit(30, 35)  # the frame centre lands in the viewport centre
    x, y = M.to_viewport(u, v, cam, vp)
    assert abs(x - 960) < 1e-9 and abs(y - 540) < 1e-9
    lines = f.graticule()
    assert len(lines) == 5 + 3 and all(len(ln) >= 2 for ln in lines)  # meridians 20..40, parallels 30..40


def test_frame_issues():
    assert K.frame_issues({"projection": "natural_earth", "bounds": [20, 25, 50, 42], "basemap": "x"}) == []
    msgs = _errors(K.frame_issues({"projection": "albers", "bounds": [50, 42, 20, 25], "zoom": 2}))
    for frag in ("unknown map field 'zoom'", "projection must be one of", "west (50.0) must be less than east",
                 "south (42.0) must be less than north"):
        assert frag in msgs
    assert "±85.05112878" in _errors(K.frame_issues({"projection": "web_mercator", "bounds": [0, 0, 10, 88]}))
    assert "bounds must be" in _errors(K.frame_issues({"projection": "natural_earth", "bounds": [0, 0, 10]}))
    assert "longitudes" in _errors(K.frame_issues({"projection": "natural_earth", "bounds": [0, 0, 190, 10]}))
    assert K.frame_issues("map") and K.frame_issues({"projection": "natural_earth", "bounds": [0, 0, 1, 1], "graticule_step": 0})


# ------------------------------------------------------------------------------------------- validation
def test_valid_feature_set_has_no_errors():
    feats = [
        {"id": "c.a", "kind": "city", "label": "A", "certainty": "medium", "source_refs": ["src.a"],
         "geometry": {"type": "point", "coordinates": [30, 35]}},
        {"id": "e.a", "kind": "empire", "label": "E", "certainty": "low", "date": "c. 500 BCE",
         "geometry": {"type": "multipolygon", "coordinates": [[[[25, 30], [30, 30], [30, 35], [25, 30]]]]}},
        {"id": "r.a", "kind": "river", "geometry": {"type": "multiline", "coordinates": [[[30, 30], [31, 31]], [[32, 32], [33, 33]]]}},
        {"id": "n.a", "kind": "annotation", "label": "note", "geometry": {"type": "point", "coordinates": [0.5, 0.5], "space": "normalized"}},
        {"id": "w.a", "kind": "water", "label": "Sea", "geometry": {"type": "point", "coordinates": [28, 33]}},
        {"id": "t.a", "kind": "trade_route", "certainty": "unknown", "style": {"color": "atlasGold", "line": "dotted", "width": 3},
         "geometry": {"type": "line", "coordinates": [[25, 30], [35, 35]]}},
    ]
    issues = validate_scene(_scene(features=feats, layers=["water", "land", {"id": "rivers", "opacity": 0.5}, "symbols", "labels"],
                                   legend={"show": True, "position": "top_right", "title": "Key"}), _ctx())
    assert _errors(issues) == "" and _errors(issues, "WARN") == ""


@pytest.mark.parametrize("feature, fragment", [
    ({"id": "x.a", "kind": "city", "certainty": "low", "geometry": {"type": "point", "coordinates": [200, 30]}}, "longitude 200.0 is outside"),
    ({"id": "x.a", "kind": "city", "certainty": "low", "geometry": {"type": "point", "coordinates": [30, -95]}}, "latitude -95.0 is outside"),
    ({"id": "x.a", "kind": "city", "certainty": "low", "geometry": {"type": "point", "coordinates": [30, float("nan")]}}, "position must be [x, y] numbers"),
    ({"id": "x.a", "kind": "city", "certainty": "low", "geometry": {"type": "point", "coordinates": ["30", 30]}}, "position must be [x, y] numbers"),
    ({"id": "x.a", "kind": "city", "certainty": "low", "geometry": {"type": "point", "coordinates": [1.5, 0.5], "space": "normalized"}}, "normalized position must lie in [0, 1]"),
    ({"id": "x.a", "kind": "citty", "certainty": "low", "geometry": {"type": "point", "coordinates": [30, 30]}}, "unknown feature kind 'citty' (did you mean 'city'?)"),
    ({"id": "x.a", "kind": "empire", "certainty": "low", "geometry": {"type": "polygon", "coordinates": [[[25, 30], [30, 30], [30, 35], [25, 31]]]}}, "polygon ring is not closed"),
    ({"id": "x.a", "kind": "empire", "certainty": "low", "geometry": {"type": "polygon", "coordinates": [[[25, 30], [30, 30], [25, 30]]]}}, "needs at least 4 positions"),
    ({"id": "x.a", "kind": "empire", "certainty": "low", "geometry": {"type": "line", "coordinates": [[25, 30], [30, 30]]}}, "a empire must be a polygon / multipolygon, not a line"),
    ({"id": "x.a", "kind": "road", "certainty": "low", "geometry": {"type": "line", "coordinates": [[25, 30]]}}, "needs at least 2 positions"),
    ({"id": "x.a", "kind": "road", "certainty": "low", "geometry": {"type": "spline", "coordinates": []}}, "geometry type must be one of"),
    ({"id": "x.a", "kind": "road", "certainty": "low", "geometry": {"type": "line", "coordinates": [[25, 30], [26, 31]], "space": "pixels"}}, "space must be lonlat or normalized"),
    ({"id": "x.a", "kind": "road", "certainty": "low", "geometry": {"type": "line", "coordinates": [25, 30]}}, "do not have the shape"),
    ({"id": "x.a", "kind": "battle", "geometry": {"type": "point", "coordinates": [30, 30]}}, "is a battle (a historical claim) and needs certainty"),
    ({"id": "x.a", "kind": "battle", "certainty": "low", "date": "0 BCE", "geometry": {"type": "point", "coordinates": [30, 30]}}, "invalid date"),
    ({"id": "x.a", "kind": "battle", "certainty": "low", "date": "331 BCE/333 BCE", "geometry": {"type": "point", "coordinates": [30, 30]}}, "invalid date"),
    ({"id": "x.a", "kind": "battle", "certainty": "high", "geometry": {"type": "point", "coordinates": [30, 30]}}, "without source_refs"),
    ({"id": "x.a", "kind": "city", "certainty": "low", "style": {"color": "#ff0000"}, "geometry": {"type": "point", "coordinates": [30, 30]}}, "color must be an atlas token"),
    ({"id": "x.a", "kind": "city", "certainty": "low", "priority": "top", "geometry": {"type": "point", "coordinates": [30, 30]}}, "priority must be one of"),
    ({"id": "x.a", "kind": "city", "certainty": "low", "zoom": 3, "geometry": {"type": "point", "coordinates": [30, 30]}}, "unknown field 'zoom' for features"),
    ({"id": "X A", "kind": "city", "certainty": "low", "geometry": {"type": "point", "coordinates": [30, 30]}}, "invalid id 'X A'"),
    ({"id": "x.a", "kind": "city", "certainty": "low"}, "missing required field 'geometry'"),
])
def test_feature_validation_errors(feature, fragment):
    msgs = _errors(validate_scene(_scene(features=[feature]), _ctx()))
    assert fragment in msgs, msgs


def test_scene_level_map_rules():
    feat = {"id": "c.a", "kind": "city", "certainty": "low", "geometry": {"type": "point", "coordinates": [30, 30]}}
    msgs = _errors(validate_scene({"id": "s.a", "features": [feat], "layers": ["land"], "legend": {}}, _ctx()))
    assert "'features' needs a map: frame" in msgs and "'layers' needs" in msgs and "'legend' needs" in msgs
    msgs = _errors(validate_scene(_scene(map_asset="map.synthetic.open_valley"), _ctx()))
    assert "either map_asset" in msgs
    msgs = _errors(validate_scene(_scene(map={"projection": "natural_earth", "bounds": [20, 25, 50, 42],
                                              "basemap": "map.synthetic.open_valley"}), _ctx()))
    assert "a basemap must be a map_base in geojson format" in msgs
    msgs = _errors(validate_scene(_scene(map={"projection": "natural_earth", "bounds": [20, 25, 50, 42], "basemap": "geo.ne50m.east_mad"}), _ctx()))
    assert "did you mean 'geo.ne50m.east_med'" in msgs
    # a 1.1 scene may not use 1.2 fields
    msgs = _errors(validate_scene(_scene(contract="hsd/1.1.0"), _ctx()))
    assert "'map' needs contract hsd/1.2" in msgs
    far = dict(feat, geometry={"type": "point", "coordinates": [-100, 10]})
    assert "lies entirely outside the map bounds" in _errors(validate_scene(_scene(features=[far]), _ctx()), "WARN")
    # lon/lat needs a frame: a normalized-only feature list without map is refused at scene level anyway
    assert "lon/lat coordinates need" in _errors(K.feature_issues(feat, "f", None))


def test_layer_and_legend_issues():
    assert K.layer_issues(list(K.LAYERS)) == []
    msgs = _errors(K.layer_issues(["water", "rivrs", "water", {"id": "land", "opacity": 2, "visible": "yes", "z": 1}, 3]))
    for frag in ("unknown layer 'rivrs' (did you mean 'rivers'?)", "listed twice", "opacity must be", "visible must be",
                 "unknown layer field 'z'", "a layer is an id"):
        assert frag in msgs
    assert K.layer_issues([]) and K.layer_issues("water")
    warns = _errors(K.layer_issues(["land", "water", "labels", "rivers"]), "WARN")
    assert "hidden under it" in warns and "list labels last" in warns
    assert K.legend_issues({"show": True, "title": "T", "position": "bottom_left"}) == []
    msgs = _errors(K.legend_issues({"show": "yes", "position": "middle", "size": 3}))
    assert "show must be" in msgs and "position must be" in msgs and "unknown legend field 'size'" in msgs


# ------------------------------------------------------------------------------------------- layer stack
def test_default_layer_order_and_explicit_stack():
    st = K.layer_stack(None)
    assert [x["id"] for x in st] == list(K.DEFAULT_LAYER_ORDER) and all(x["visible"] and x["opacity"] == 1.0 for x in st)
    assert K.DEFAULT_LAYER_ORDER.index("water") < K.DEFAULT_LAYER_ORDER.index("land") < K.DEFAULT_LAYER_ORDER.index("territories") \
        < K.DEFAULT_LAYER_ORDER.index("symbols") < K.DEFAULT_LAYER_ORDER.index("labels") < K.DEFAULT_LAYER_ORDER.index("legend")
    st = K.layer_stack(["labels", {"id": "land", "visible": False}, {"id": "rivers", "opacity": 0.4}, "bogus", "labels"])
    assert st == [{"id": "labels", "visible": True, "opacity": 1.0, "z": 0}, {"id": "land", "visible": False, "opacity": 1.0, "z": 1},
                  {"id": "rivers", "visible": True, "opacity": 0.4, "z": 2}]
    assert set(K.KINDS[k]["layer"] for k in K.KINDS) <= set(K.LAYERS)
    assert set(K.LAYER_STYLES) == set(K.LAYERS)
    for st in list(K.LAYER_STYLES.values()) + list(K.KIND_STYLES.values()) + list(K.LABEL_CLASSES.values()):
        for key in ("fill", "stroke", "color", "hatch", "stipple", "dots", "halo"):
            if st.get(key):
                assert st[key] in C.ATLAS_TOKENS, (key, st[key])  # styles come from atlas tokens only


def test_hidden_layers_draw_no_labels_symbols_or_legend_rows():
    s = _example_slide()
    full = MP.plan(s, 1920, 1080)
    s2 = dict(s, layers=[x for x in s["layers"] if x not in ("symbols", "routes")])
    part = MP.plan(s2, 1920, 1080)
    assert part["symbols"] == [] and full["symbols"]
    keys = [r["key"] for r in part["legend"]["rows"]]
    assert "city" not in keys and "trade_route" not in keys and "rivers" in keys
    assert {"route.xerxes", "route.phoenician"} & {x["id"] for x in part["labels"]} == set()
    s3 = dict(s, layers=[x for x in s["layers"] if x != "labels"])
    assert MP.plan(s3, 1920, 1080)["labels"] == []


# ------------------------------------------------------------------------------------------- labels
def test_text_width_uses_bundled_font_metrics():
    m = L.metrics()
    assert m["upm"] == 2048 and set(m["weights"]) == {"400", "600"}
    assert L.text_width("", 30) == 0.0
    assert L.text_width("A", 2048, 400) == m["weights"]["400"]["advances"]["A"]
    assert L.text_width("AB", 20, 600) > L.text_width("AB", 20, 400) > 0
    assert L.text_width("ab", 10, 400, 0.1) == L.text_width("ab", 10, 400) + 1.0
    assert L.text_width("خرده", 20) == 4 * m["weights"]["400"]["fallback"] * 20 / 2048  # other scripts: measured, never 0


def _boxes_overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1080, 1080)])
def test_example_labels_never_overlap_and_stay_inside_at_every_camera_sample(size):
    W, H = size
    s = _example_slide()
    p = MP.plan(s, W, H)
    frame = P.MapFrame(s["map"])
    vp = M.viewport(W, H, frame.width, frame.height)
    reqs = {q["id"]: q for q in K.label_requests({"features": s["features"]}, frame, [x["id"] for x in p["stack"]])}
    placed = [x for x in p["labels"] if x["placed"]]
    fixed = [b for b in (p["cartouche"], p["legend"]["box"]) if b]
    # also check between the samples (the real eased camera at many times)
    move = {"from": s["camera"]["from"], "to": s["camera"]["to"], "at_s": s["camera"]["at_s"],
            "duration_s": s["camera"]["duration_s"], "ease": s["camera"]["ease"]}
    for t in [i / 10 for i in range(0, 51)]:
        cam = M.camera_at(t, move, vp)
        boxes = []
        for x in placed:
            ax, ay = M.to_viewport(reqs[x["id"]]["u"], reqs[x["id"]]["v"], cam, vp)
            boxes.append((ax + x["dx"], ay + x["dy"], x["w"], x["h"]))
        for i, a in enumerate(boxes):
            assert a[0] >= 0 and a[1] >= 0 and a[0] + a[2] <= W and a[1] + a[3] <= H
            for b in boxes[i + 1:] + fixed:
                assert not _boxes_overlap(a, b), (t, placed[i]["id"], a, b)
    if size == (1920, 1080):
        assert [x["id"] for x in p["labels"] if not x["placed"]] == []  # the example is authored to fit 16:9


def test_label_placement_is_deterministic_and_order_independent():
    s = _example_slide()
    a = MP.plan(s, 1920, 1080)
    b = MP.plan(copy.deepcopy(s), 1920, 1080)
    assert a == b
    s2 = copy.deepcopy(s)
    s2["features"] = list(reversed(s2["features"]))
    c = MP.plan(s2, 1920, 1080)
    key = lambda p: sorted((x["id"], x["placed"], x["slot"], x["x"], x["y"]) for x in p["labels"])  # noqa: E731
    assert key(a) == key(c)


def test_crowded_labels_are_dropped_by_rank_never_overlapped():
    reqs = [{"id": f"p.{i:02d}", "text": "Crowded place", "cls": "point", "rank": 30 + (i % 3), "mode": "point", "r": 10.0,
             "pts": [[500.0 + i * 0.5, 400.0]]} for i in range(20)]
    out = L.place(reqs, 1920, 1080)
    placed = [x for x in out if x["placed"]]
    assert 1 <= len(placed) <= 8 and len(placed) < len(out)
    assert [x["id"] for x in out] == sorted((q["id"] for q in reqs), key=lambda i: (30 + int(i[2:]) % 3, i))
    for i, a in enumerate(placed):
        for b in placed[i + 1:]:
            assert not _boxes_overlap((a["x"], a["y"], a["w"], a["h"]), (b["x"], b["y"], b["w"], b["h"]))
    # a label that cannot fit inside the safe frame is dropped
    edge = L.place([{"id": "e", "text": "Edge", "cls": "point", "rank": 1, "mode": "area", "r": 0.0, "pts": [[5.0, 5.0]]}], 1920, 1080)
    assert edge[0]["placed"] is False
    # first free slot order: E before W before NE …
    one = L.place([{"id": "o", "text": "One", "cls": "point", "rank": 1, "mode": "point", "r": 10.0, "pts": [[900.0, 500.0]]}], 1920, 1080)
    assert one[0]["slot"] == "E" and one[0]["dx"] == 16.0


def test_lint_reports_dropped_labels(tmp_path):
    from khordegir.lint import lint_video
    doc = yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))
    s = doc["slides"][0]
    for i in range(12):
        s["features"].append({"id": f"site.extra{i:02d}", "kind": "city", "label": f"Extra settlement {i}", "certainty": "low",
                              "geometry": {"type": "point", "coordinates": [35.3 + i * 0.01, 33.4]}})
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    msgs = [m for _, lvl, m in lint_video(tmp_path / "p") if lvl == "WARN"]
    assert any("have no free position at 16:9" in m for m in msgs), msgs


# ------------------------------------------------------------------------------------------- basemap asset
def test_natural_earth_basemap_is_registered_local_small_and_current():
    reg = load_registry_file(BUILTIN_REGISTRY)
    a = reg.assets["geo.ne50m.east_med"]
    r = a.record
    assert reg.issues == [] and r["kind"] == "map_base" and r["format"] == "geojson" and r["rights_status"] == "verified"
    assert "public domain" in r["license"].lower() and r["source_url"].startswith("https://github.com/nvkelso/natural-earth-vector/tree/")
    assert r["license_url"].startswith("https://www.naturalearthdata.com/") and "modern" in r["period"]
    assert a.path.stat().st_size < 300_000
    feats = K.load_basemap(a.path)
    kinds = {f["kind"] for f in feats}
    assert kinds == set(K.BASEMAP_KINDS)
    for f in feats:  # every basemap geometry passes the same validation as scene data
        assert K.geometry_issues(f["geometry"], f["id"], "natural_earth", True) == [], f["id"]
    names = json.dumps(json.loads(a.path.read_text(encoding="utf-8"))["features"])
    for modern in ("Suez Canal", "Lake Nasser"):
        assert modern not in names  # modern artificial features are excluded from the historical basemap
    ok, msg = X.is_current()
    assert ok, msg
    g = X.geodata_payload()
    assert list(g) == ["geo.ne50m.east_med"] and g["geo.ne50m.east_med"]["sha256"] == r["sha256"]


def test_basemap_build_tool_is_deterministic(tmp_path):
    """Re-running the tool on its recorded inputs reproduces the checked-in asset byte for byte (skipped without the
    Natural Earth source files, which are not in the repository: set NATURAL_EARTH_DIR to a folder holding the three
    ne_50m_*.geojson inputs from the commit in the registry's source_url)."""
    import os
    src = Path(os.environ.get("NATURAL_EARTH_DIR", "/nonexistent"))
    if not (src / "ne_50m_land.geojson").is_file():
        pytest.skip("NATURAL_EARTH_DIR not set (Natural Earth source files are not in the repository)")
    tool = ROOT / "docs" / "historical-visual-system" / "tools" / "build_naturalearth_geodata.py"
    out = tmp_path / "x.geojson"
    r = subprocess.run(["python3", str(tool), str(src), str(out)], capture_output=True, text=True, timeout=100)
    assert r.returncode == 0, r.stderr
    assert out.read_bytes() == (PKG / "assets" / "history" / "naturalearth" / "ne50m-east-med.geojson").read_bytes()


# ------------------------------------------------------------------------------------------- example + versions
def test_versions_bumped_for_phase_2_1():
    # 2.1 introduced hsd/1.2 + engine 1.3; later phases bump further (Phase 2.2: hsd/1.4.0, engine 1.5.0)
    assert C.parse_version(C.CONTRACT_VERSION) >= (1, 2, 0) and C.parse_version(C.ENGINE_VERSION) >= (1, 3, 0)
    assert C.FIELD_SINCE[("scene", "map")] == (1, 2) and "features" in C.SCENE_COLLECTIONS


def test_example_lints_clean_and_fingerprint_is_stable(tmp_path):
    from khordegir.lint import lint_video
    shutil.copytree(EXAMPLE, tmp_path / "ex", ignore=shutil.ignore_patterns("script.md", "out"))
    assert [i for i in lint_video(tmp_path / "ex") if i[1] != "INFO"] == []
    from khordegir.history import project_report
    a = project_report(tmp_path / "ex")
    b = project_report(tmp_path / "ex")
    assert a["fingerprint"] == b["fingerprint"] and a["engine_version"] == "1.3.0" if "engine_version" in a else True
    s = _example_slide()
    hist = [f for f in s["features"] if K.KINDS[f["kind"]]["historical"]]
    assert hist and all(f.get("certainty") for f in hist)  # every historical feature states its certainty
    assert all(f.get("source_refs") for f in hist if f["certainty"] in ("high", "medium"))


def test_smoke_example_unchanged_image_mode():
    """The Phase 1.3 smoke project keeps image mode (no map frame), so its frames are untouched by map mode."""
    doc = yaml.safe_load((SMOKE / "video.yaml").read_text(encoding="utf-8"))
    s = doc["slides"][0]
    assert "map" not in s and s["map_asset"] == "map.synthetic.open_valley" and doc["history"]["contract"] == "hsd/1.0.0"
    src = (TPL / "template.js").read_text(encoding="utf-8")
    assert "if (s.map != null && s.map !== \"\") { buildMapMode(s, A, fail); return; }" in src


@pytest.mark.parametrize("path", [STAGE / "history-carto.js"])
def test_carto_js_has_no_clock_randomness_or_network(path):
    src = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(encoding="utf-8"), flags=re.S)
    for bad in ("Math.random", "Date.now", "new Date", "performance.now", "fetch(", "XMLHttpRequest", "getBBox",
                "measureText", "getComputedTextLength"):
        assert bad not in src, f"{path.name} uses {bad}"


# ------------------------------------------------------------------------------------------- Python ↔ JS parity
def _node(js: str):
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=90)
    assert out.returncode == 0, out.stderr[-3000:]
    return json.loads(out.stdout)


def _harness(body: str) -> str:
    files = json.dumps([str(STAGE / "history-contract.js"), str(STAGE / "history-geodata.js"),
                        str(STAGE / "history-core.js"), str(STAGE / "history-carto.js")])
    return ("const vm=require('vm'),fs=require('fs');"
            "const sb={console,Math,JSON,Object,Array,Number,String,Error,URL,Promise};sb.window=sb;"
            "sb.Stage={fx:{rngFor:()=>()=>0}};vm.createContext(sb);"
            f"for(const f of {files}) vm.runInContext(fs.readFileSync(f,'utf8'),sb,{{filename:f}});"
            "const H=sb.Stage.history,Cc=H.carto;" + body)


@needs_node
def test_projection_and_frame_parity():
    js = _harness(
        f"const pts={json.dumps(LONLAT)},bs={json.dumps(BOUNDS)},projs={json.dumps(list(P.PROJECTIONS))};const out={{}};"
        "for(const pr of projs){out[pr]={fwd:[],inv:[],frames:[]};"
        " for(const [lo,la] of pts){ if(pr==='web_mercator'&&Math.abs(la)>85.05112878) continue;"
        "  const xy=Cc.project(pr,lo,la,10.0,0.8); out[pr].fwd.push(xy); out[pr].inv.push(Cc.unproject(pr,xy[0],xy[1],10.0,0.8)); }"
        " for(const b of bs){ if(pr==='web_mercator'&&(Math.abs(b[1])>85||Math.abs(b[3])>85)) continue;"
        "  const f=Cc.frame({projection:pr,bounds:b}); out[pr].frames.push({d:f.describe(),u:pts.filter(p=>pr!=='web_mercator'||Math.abs(p[1])<=85.05112878).map(([lo,la])=>f.toUnit(lo,la)),g:f.graticule()}); }}"
        "console.log(JSON.stringify(out));")
    out = _node(js)
    for pr in P.PROJECTIONS:
        pts = [p for p in LONLAT if pr != "web_mercator" or abs(p[1]) <= P.MERCATOR_MAX_LAT]
        exact = pr == "natural_earth"
        for (lo, la), jf, ji in zip(pts, out[pr]["fwd"], out[pr]["inv"]):
            pf = list(P.project(pr, lo, la, 10.0, 0.8))
            pi_ = list(P.unproject(pr, pf[0], pf[1], 10.0, 0.8))
            if exact:
                assert jf == pf and ji == pi_, (lo, la)
            else:
                assert max(abs(a - b) for a, b in zip(jf, pf)) <= TOL and max(abs(a - b) for a, b in zip(ji, pi_)) <= 1e-9
        bs = [b for b in BOUNDS if pr != "web_mercator" or not (abs(b[1]) > 85 or abs(b[3]) > 85)]
        for b, row in zip(bs, out[pr]["frames"]):
            f = P.MapFrame({"projection": pr, "bounds": b})
            d = f.describe()
            us = [list(f.to_unit(lo, la)) for lo, la in pts]
            g = [[list(q) for q in ln] for ln in f.graticule()]
            assert row["g"] == g
            if exact:
                assert row["d"] == json.loads(json.dumps(d)) and row["u"] == us
            else:
                assert row["d"]["size"][0] == d["size"][0] and abs(row["d"]["size"][1] - d["size"][1]) <= 1e-9
                assert max(abs(a - b) for ju, pu in zip(row["u"], us) for a, b in zip(ju, pu)) <= 1e-9


@needs_node
def test_layer_stack_text_width_and_placement_parity():
    stacks = [None, ["labels", {"id": "land", "visible": False}, {"id": "rivers", "opacity": 0.4}, "bogus", "labels"],
              [{"id": "water", "opacity": 7}], "water"]
    texts = [("Persepolis", 34, 600, 0.0), ("ACHAEMENID EMPIRE", 28, 600, 0.12), ("Mediterranean Sea", 26, 400, 0.08),
             ("خرده‌گیر", 20, 400, 0.0), ("Xerxes' march, 480 BCE", 22, 400, 0.0), ("", 30, 400, 0.0)]
    reqs = [{"id": f"p.{i:02d}", "text": "Crowded place", "cls": ["point", "water", "territory"][i % 3], "rank": 30 + (i % 3),
             "mode": "point" if i % 2 else "area", "r": 10.0, "pts": [[500.0 + i * 37.3, 400.0 + i * 11.1], [510.0 + i * 37.3, 390.0 + i * 11.1]]}
            for i in range(24)]
    obstacles = [[[64.0, 56.0, 600.0, 130.0], [64.0, 56.0, 600.0, 130.0]]]
    js = _harness(
        f"const stacks={json.dumps(stacks)},texts={json.dumps(texts)},reqs={json.dumps(reqs)},obs={json.dumps(obstacles)};"
        "console.log(JSON.stringify({stacks:stacks.map(s=>Cc.layerStack(s)),widths:texts.map(([t,s,w,l])=>Cc.textWidth(t,s,w,l)),"
        "placed:Cc.place(reqs,1920,1080,obs)}));")
    out = _node(js)
    assert out["stacks"] == [K.layer_stack(s) for s in stacks]
    assert out["widths"] == [L.text_width(t, s, w, l) for t, s, w, l in texts]
    assert out["placed"] == json.loads(json.dumps(L.place(reqs, 1920, 1080, obstacles)))


@needs_node
@pytest.mark.parametrize("size", [(1920, 1080), (1080, 1920), (1280, 720)])
def test_whole_map_plan_parity_on_the_example(size):
    W, H = size
    s = _example_slide()
    js = _harness(f"const s={json.dumps(s)};const p=Cc.plan(s,{W},{H});"
                  "delete p._frame;delete p._vp;delete p._requests;console.log(JSON.stringify(p));")
    out = _node(js)
    py = json.loads(json.dumps(MP.plan(s, W, H)))  # tuples → lists, as JSON
    assert out == py  # natural_earth: bit-identical end to end


@needs_node
def test_js_basemap_lookup_is_exact_and_hash_checked():
    js = _harness("const d=sb.HISTORY_GEODATA;console.log(JSON.stringify({ok:Cc.basemap(d,'geo.ne50m.east_med').features.length,"
                  "a:Cc.basemap(d,'geo.ne50m.east_mad'),b:Cc.basemap(d,'map.synthetic.open_valley'),"
                  "c:Cc.basemap({'geo.ne50m.east_med':{sha256:'0',features:[]}},'geo.ne50m.east_med')}));")
    out = _node(js)
    assert out["ok"] == len(X.geodata_payload()["geo.ne50m.east_med"]["features"])
    assert "never substituted" in out["a"]["error"] and "not a geojson map_base" in out["b"]["error"]
    assert "does not match the registry sha256" in out["c"]["error"]


# ------------------------------------------------------------------------------------------- real browser (optional)
def test_real_stage_draws_the_example_plan():
    pw = pytest.importorskip("playwright.sync_api")
    from khordegir.project import load_project
    from khordegir.render import _prepare_stage_slide
    proj = load_project(EXAMPLE, auto_lipsync=False, fps=30)
    slide = _prepare_stage_slide(proj["slides"][0], "16:9", fps=30)
    try:
        with pw.sync_playwright() as p:
            from khordegir.browser import launch_chromium
            b = launch_chromium(p)
            page = b.new_page(viewport={"width": 1920, "height": 1080})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.route(re.compile(r"^https?://"), lambda r: r.abort())  # no network at runtime
            page.goto((STAGE / "stage.html").as_uri() + "?format=16:9", wait_until="load")
            page.evaluate("async ([s, th]) => await Stage.load(s, {theme: th, format: '16:9', fps: 30})", [slide, proj["theme"]])
            page.evaluate("t => Stage.seek(t)", 4.9)
            got = page.evaluate("""() => ({
              labels: Stage._historyPlan.labels.map(l => [l.id, l.placed, l.slot]),
              layers: Array.from(document.querySelectorAll('#stage svg > g[data-layer]')).map(g => g.getAttribute('data-layer')),
              paths: document.querySelectorAll('#stage path').length,
              drawn: Array.from(document.querySelectorAll('#stage [data-label]')).map(g => g.getAttribute('data-label')),
              err: document.body.innerText.includes('history_map:')})""")
            b.close()
    except Exception as exc:
        if "Executable doesn't exist" in str(exc) or "playwright install" in str(exc):
            pytest.skip("Playwright Chromium not installed")
        raise
    py = MP.plan(_example_slide(), 1920, 1080)
    assert got["labels"] == [[x["id"], x["placed"], x["slot"]] for x in py["labels"]]
    assert got["layers"] == [x["id"] for x in py["stack"] if x["visible"]]
    assert sorted(got["drawn"]) == sorted(x["id"] for x in py["labels"] if x["placed"])
    assert got["paths"] > 150 and not got["err"]  # basemap (geodata) + features drawn
    assert [e for e in errors if "net::ERR" not in e and "Failed to load resource" not in e] == []


def test_history_map_needs_an_image_or_a_frame(tmp_path):
    from khordegir.lint import lint_video
    doc = yaml.safe_load((EXAMPLE / "video.yaml").read_text(encoding="utf-8"))
    s = doc["slides"][0]
    for k in ("map", "features", "layers", "legend"):
        s.pop(k)
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "video.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    errs = [m for _, lvl, m in lint_video(tmp_path / "p") if lvl == "ERROR"]
    assert any("give map_asset (a registry base image) or map (a projected frame)" in m for m in errs), errs


def test_source_coverage_counts_historical_features_only():
    from khordegir.history import project_report
    rep = project_report(EXAMPLE)
    cov = rep["source_coverage"]["summary"]
    hist = [f for f in _example_slide()["features"] if K.KINDS[f["kind"]]["historical"]]
    assert cov["claims"] == len(hist) and cov["invalid"] == 0 and cov["covered"] is True
