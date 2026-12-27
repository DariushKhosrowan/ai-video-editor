"""Cartographic data model and layer stack (Phase 2.1, HSD 1.2) — the Python side of ``history_map``'s map mode.

A scene with a ``map:`` frame (``projection.MapFrame``) draws vector layers from data instead of a registry image:

    map:      {projection: natural_earth, bounds: [20, 24.5, 52, 43], basemap: geo.ne50m.east_med}
    features: [{id, kind, geometry: {type, coordinates, space}, label?, priority?, label_at?, certainty?, date?,
                date_label?, source_refs?, style?}]
    layers:   [water, land, {id: rivers, opacity: 0.8}, …]     # optional: the explicit, ordered stack
    legend:   {show: true, title: "Legend", position: bottom_right}

* **Kinds** (``KINDS``): every feature kind, the geometry types it may have, the layer it draws in, whether it is a
  historical claim (``historical`` → ``certainty`` required and the certainty ↔ sources rule applies) and its label
  class. Physical kinds (land, water, coastline, river, lake, mountain, forest, desert, modern border) are not
  claims; their ``certainty``/``source_refs`` are optional.
* **Label-only points**: a land / water / lake / river / forest / desert feature with a point geometry draws no
  shape, only its label (e.g. a sea name); point symbols exist for SYMBOL_KINDS only.
* **Geometry**: GeoJSON-like ``point | line | multiline | polygon | multipolygon``; ``space: lonlat`` (default,
  [lon, lat] degrees through the frame's projection) or ``normalized`` (map_viewbox [0, 1]). Polygon rings need
  ≥ 4 positions and must be closed (first = last).
* **Layers** (``LAYERS``): a fixed vocabulary with a default order (``DEFAULT_LAYER_ORDER``); ``layers:`` replaces
  it with an explicit list (only the listed layers are drawn, in that order).
* **Styles** come from the theme's atlas tokens only (``LAYER_STYLES``; a feature may pick another atlas token).
* **Basemap**: a registry asset of kind ``map_base`` and format ``geojson`` whose features carry
  ``properties.kind`` in land | coastline | river | lake (``load_basemap``).

The Stage twin is ``stage/history-carto.js``; the tables below are exported to it by ``stage_export``.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from . import contract as C
from . import projection as _P
from .projection import MapFrame, MERCATOR_MAX_LAT

frame_issues = _P.frame_issues  # re-exported: the scene validator checks the `map` frame through this module
PROJECTIONS = _P.PROJECTIONS

Issue3 = Tuple[str, str, str]

POINT, LINE, MULTILINE, POLYGON, MULTIPOLYGON = "point", "line", "multiline", "polygon", "multipolygon"
GEOMETRY_TYPES = (POINT, LINE, MULTILINE, POLYGON, MULTIPOLYGON)
LINES = (LINE, MULTILINE)
AREAS = (POLYGON, MULTIPOLYGON)
SPACES = ("lonlat", "normalized")

LAYERS = ("water", "land", "terrain", "desert", "forest", "lakes", "rivers", "coastline", "graticule", "territories",
          "borders_modern", "borders_historical", "roads", "routes", "symbols", "labels", "legend")
DEFAULT_LAYER_ORDER = LAYERS
LAYER_KEYS = ("id", "visible", "opacity")

# kind → geometry types, layer, historical claim?, label class
KINDS: Dict[str, Dict[str, Any]] = {
    "land": {"geom": (POINT,) + AREAS, "layer": "land", "historical": False, "label": "area"},
    "water": {"geom": (POINT,) + AREAS, "layer": "water", "historical": False, "label": "water"},
    "coastline": {"geom": LINES, "layer": "coastline", "historical": False, "label": "water"},
    "river": {"geom": (POINT,) + LINES, "layer": "rivers", "historical": False, "label": "water"},
    "lake": {"geom": (POINT,) + AREAS, "layer": "lakes", "historical": False, "label": "water"},
    "mountain": {"geom": (POINT,) + LINES + AREAS, "layer": "terrain", "historical": False, "label": "area"},
    "forest": {"geom": (POINT,) + AREAS, "layer": "forest", "historical": False, "label": "area"},
    "desert": {"geom": (POINT,) + AREAS, "layer": "desert", "historical": False, "label": "area"},
    "border_historical": {"geom": LINES, "layer": "borders_historical", "historical": True, "label": "area"},
    "border_modern": {"geom": LINES, "layer": "borders_modern", "historical": False, "label": "area"},
    "empire": {"geom": AREAS, "layer": "territories", "historical": True, "label": "territory"},
    "province": {"geom": AREAS, "layer": "territories", "historical": True, "label": "territory_minor"},
    "city": {"geom": (POINT,), "layer": "symbols", "historical": True, "label": "point"},
    "capital": {"geom": (POINT,), "layer": "symbols", "historical": True, "label": "point_major"},
    "port": {"geom": (POINT,), "layer": "symbols", "historical": True, "label": "point"},
    "fortress": {"geom": (POINT,), "layer": "symbols", "historical": True, "label": "point"},
    "road": {"geom": LINES, "layer": "roads", "historical": True, "label": "route"},
    "trade_route": {"geom": LINES, "layer": "routes", "historical": True, "label": "route"},
    "military_route": {"geom": LINES, "layer": "routes", "historical": True, "label": "route"},
    "battle": {"geom": (POINT,), "layer": "symbols", "historical": True, "label": "point_battle"},
    "annotation": {"geom": (POINT,), "layer": "labels", "historical": False, "label": "annotation"},
}
FEATURE_KINDS = tuple(KINDS)
HISTORICAL_KINDS = tuple(k for k, v in KINDS.items() if v["historical"])
BASEMAP_KINDS = ("land", "coastline", "river", "lake")
SYMBOL_KINDS = ("capital", "city", "port", "fortress", "battle", "mountain")
# the `places` collection drawn in map mode: place kind → symbol kind
PLACE_SYMBOL = {"city": "city", "settlement": "city", "port": "port", "fort": "fortress", "camp": "fortress",
                "landmark": "city", "region": "city"}
UNCERTAIN = ("low", "disputed", "unknown")
LINE_STYLES = ("solid", "dashed", "dotted")
STYLE_KEYS = ("color", "line", "width")
PRIORITIES = ("primary", "secondary", "minor")
LEGEND_KEYS = ("show", "title", "position")
LEGEND_POSITIONS = ("bottom_right", "bottom_left", "top_right", "top_left")

# Layer styles: atlas token names (theme value, else contract default) + screen-pixel widths and dashes.
# Strokes are non-scaling (constant on screen while the camera zooms); dashes are in screen pixels.
LAYER_STYLES: Dict[str, Dict[str, Any]] = {
    "water": {"fill": "atlasWater", "stroke": "atlasSea", "width": 1.2, "fill_opacity": 1.0},
    "land": {"fill": "atlasLand", "stroke": None, "width": 0, "fill_opacity": 1.0},
    "terrain": {"fill": None, "hatch": "atlasInkSoft", "stroke": "atlasInkSoft", "width": 1.6, "fill_opacity": 0.55},
    "desert": {"fill": None, "stipple": "atlasGold", "stroke": None, "width": 0, "fill_opacity": 0.75},
    "forest": {"fill": None, "dots": "atlasOlive", "stroke": None, "width": 0, "fill_opacity": 0.7},
    "lakes": {"fill": "atlasWater", "stroke": "atlasSea", "width": 1.2, "fill_opacity": 1.0},
    "rivers": {"fill": None, "stroke": "atlasSea", "width": 2.0},
    "coastline": {"fill": None, "stroke": "atlasInkSoft", "width": 1.6},
    "graticule": {"fill": None, "stroke": "atlasLine", "width": 0.8, "dash": [2, 6], "opacity": 0.55},
    "territories": {"fill": "atlasRust", "stroke": "atlasRust", "width": 2.6, "fill_opacity": 0.2},
    "borders_modern": {"fill": None, "stroke": "atlasUncertain", "width": 1.4, "dash": [2, 5]},
    "borders_historical": {"fill": None, "stroke": "atlasInk", "width": 2.4, "dash": [10, 6]},
    "roads": {"fill": None, "stroke": "atlasLine", "width": 2.2, "dash": [6, 4]},
    "routes": {"fill": None, "stroke": "atlasRust", "width": 4.0},
    "symbols": {"fill": "atlasRust", "stroke": "atlasRust", "halo": "atlasPaperLight", "width": 4.0},
    "labels": {"color": "atlasInk", "halo": "atlasPaperLight"},
    "legend": {"fill": "atlasPaperLight", "stroke": "atlasInk", "color": "atlasInk", "width": 2.0},
}
# per-kind refinements inside a layer
KIND_STYLES: Dict[str, Dict[str, Any]] = {
    "province": {"fill": "atlasOlive", "stroke": "atlasOlive", "fill_opacity": 0.16, "width": 2.0},
    "trade_route": {"stroke": "atlasGold", "width": 4.0, "dash": [14, 8]},
    "military_route": {"stroke": "atlasRust", "width": 4.0},
    "battle": {"fill": "atlasRust", "stroke": "atlasRust"},
}
UNCERTAIN_DASH = [3, 6]          # lines and outlines of low / disputed / unknown features
UNCERTAIN_FILL_FACTOR = 0.6      # their fills are lighter

# Label classes: font weight (bundled Inter 400/600 only), size px, letter-spacing (em), colour token, italic, rank
LABEL_CLASSES: Dict[str, Dict[str, Any]] = {
    "point_major": {"weight": 600, "size": 34, "ls": 0.0, "color": "atlasInk", "italic": False, "rank": 10},
    "annotation": {"weight": 400, "size": 24, "ls": 0.0, "color": "atlasInk", "italic": True, "rank": 15},
    "point_battle": {"weight": 600, "size": 26, "ls": 0.0, "color": "atlasRust", "italic": False, "rank": 20},
    "point": {"weight": 400, "size": 28, "ls": 0.0, "color": "atlasInk", "italic": False, "rank": 30},
    "territory": {"weight": 600, "size": 28, "ls": 0.12, "color": "atlasRust", "italic": False, "rank": 50},
    "territory_minor": {"weight": 600, "size": 22, "ls": 0.1, "color": "atlasInkSoft", "italic": False, "rank": 55},
    "water": {"weight": 400, "size": 26, "ls": 0.08, "color": "atlasSea", "italic": True, "rank": 60},
    "route": {"weight": 400, "size": 22, "ls": 0.0, "color": "atlasInkSoft", "italic": True, "rank": 70},
    "area": {"weight": 400, "size": 24, "ls": 0.1, "color": "atlasInkSoft", "italic": False, "rank": 80},
}
PRIORITY_RANK = {"primary": 0, "secondary": 1000, "minor": 2000}
DEFAULT_PRIORITY = "secondary"
SYMBOL_RADIUS = {"capital": 13.0, "city": 10.0, "port": 10.0, "fortress": 10.0, "battle": 12.0, "mountain": 11.0}
LEGEND_TEXT = {
    "water": "Sea", "land": "Land", "terrain": "Mountains", "desert": "Desert", "forest": "Forest", "lakes": "Lake",
    "rivers": "River", "coastline": "Coastline (modern)", "graticule": "Graticule", "territories": "Territory",
    "borders_modern": "Modern border", "borders_historical": "Historical border", "roads": "Road",
    "trade_route": "Trade route", "military_route": "Military route", "capital": "Capital", "city": "City",
    "port": "Port", "fortress": "Fortress", "battle": "Battle", "empire": "Empire", "province": "Province",
    "uncertain": "Dashed: uncertain / disputed",
    "route_uncertain": "Uncertain stretch of route",
}
ROUTE_KINDS_ANIMATED = ("road", "trade_route", "military_route")  # = routes.ROUTE_KINDS (routes.py imports this module)


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


# ------------------------------------------------------------------------------------------- geometry validation
def _position_issue(p: Any, space: str, proj: Optional[str]) -> Optional[str]:
    if not (isinstance(p, (list, tuple)) and len(p) == 2 and all(_num(v) for v in p)):
        return f"position must be [x, y] numbers, got {p!r}"
    x, y = float(p[0]), float(p[1])
    if space == "normalized":
        if not (0 <= x <= 1 and 0 <= y <= 1):
            return f"normalized position must lie in [0, 1], got {list(p)!r}"
        return None
    if not -180 <= x <= 180:
        return f"longitude {x} is outside [-180, 180]"
    if not -90 <= y <= 90:
        return f"latitude {y} is outside [-90, 90]"
    if proj == "web_mercator" and abs(y) > MERCATOR_MAX_LAT:
        return f"latitude {y} is outside web_mercator's ±{MERCATOR_MAX_LAT}°"
    return None


def iter_parts(gtype: str, coords: Any) -> List[Tuple[str, Any]]:
    """Split coordinates into ('pos', p) / ('line', pts) / ('ring', pts) parts (no validation)."""
    if gtype == POINT:
        return [("pos", coords)]
    if gtype == LINE:
        return [("line", coords)]
    if gtype == MULTILINE:
        return [("line", ln) for ln in coords]
    if gtype == POLYGON:
        return [("ring", r) for r in coords]
    if gtype == MULTIPOLYGON:
        return [("ring", r) for poly in coords for r in poly]
    return []


def geometry_issues(geom: Any, p: str, proj: Optional[str], has_frame: bool) -> List[Issue3]:
    out: List[Issue3] = []
    if not isinstance(geom, Mapping):
        return [("ERROR", p, "geometry must be a mapping {type, coordinates, space}")]
    for k in geom:
        if k not in ("type", "coordinates", "space"):
            out.append(("ERROR", f"{p}.{k}", f"unknown geometry field '{k}' (expected type, coordinates, space)"))
    gtype = geom.get("type")
    if gtype not in GEOMETRY_TYPES:
        return out + [("ERROR", f"{p}.type", f"geometry type must be one of {', '.join(GEOMETRY_TYPES)}, got {gtype!r}")]
    space = geom.get("space", "lonlat")
    if space not in SPACES:
        return out + [("ERROR", f"{p}.space", f"space must be lonlat or normalized, got {space!r}")]
    if space == "lonlat" and not has_frame:
        out.append(("ERROR", f"{p}.space", "lon/lat coordinates need the scene's map: frame (projection + bounds)"))
    coords = geom.get("coordinates")
    c = f"{p}.coordinates"
    shape_ok = True
    if gtype == POINT:
        shape_ok = isinstance(coords, (list, tuple))
    elif gtype == LINE:
        shape_ok = isinstance(coords, list) and all(isinstance(q, (list, tuple)) for q in coords)
    elif gtype in (MULTILINE, POLYGON):
        shape_ok = isinstance(coords, list) and len(coords) > 0 and all(isinstance(q, list) for q in coords)
    elif gtype == MULTIPOLYGON:
        shape_ok = isinstance(coords, list) and len(coords) > 0 and all(
            isinstance(pl, list) and pl and all(isinstance(r, list) for r in pl) for pl in coords)
    if not shape_ok or coords is None:
        return out + [("ERROR", c, f"coordinates do not have the shape of a {gtype}")]
    for i, (what, part) in enumerate(iter_parts(gtype, coords)):
        where = c if gtype in (POINT, LINE) else f"{c}[part {i}]"
        if what == "pos":
            msg = _position_issue(part, space, proj)
            if msg:
                out.append(("ERROR", where, msg))
            continue
        if not isinstance(part, list):
            out.append(("ERROR", where, f"{'ring' if what == 'ring' else 'line'} must be a list of positions"))
            continue
        need = 4 if what == "ring" else 2
        if len(part) < need:
            out.append(("ERROR", where, f"a {'polygon ring' if what == 'ring' else 'line'} needs at least {need} positions, "
                                        f"got {len(part)}"))
            continue
        bad = False
        for j, q in enumerate(part):
            msg = _position_issue(q, space, proj)
            if msg:
                out.append(("ERROR", f"{where}[{j}]", msg))
                bad = True
                break
        if not bad and what == "ring" and [float(v) for v in part[0]] != [float(v) for v in part[-1]]:
            out.append(("ERROR", where, f"polygon ring is not closed: first position {list(part[0])!r} differs from "
                                        f"last {list(part[-1])!r}"))
    return out


def _style_issues(style: Any, p: str) -> List[Issue3]:
    if not isinstance(style, Mapping):
        return [("ERROR", p, "style must be a mapping {color, line, width}")]
    out: List[Issue3] = []
    for k in style:
        if k not in STYLE_KEYS:
            out.append(("ERROR", f"{p}.{k}", f"unknown style field '{k}' (expected {', '.join(STYLE_KEYS)})"))
    if "color" in style and style["color"] not in C.ATLAS_TOKENS:
        out.append(("ERROR", f"{p}.color", f"color must be an atlas token ({', '.join(sorted(C.ATLAS_TOKENS))}); "
                                           "raw colours bypass the theme"))
    if "line" in style and style["line"] not in LINE_STYLES:
        out.append(("ERROR", f"{p}.line", f"line must be one of {', '.join(LINE_STYLES)}"))
    if "width" in style and not (_num(style["width"]) and 0.5 <= float(style["width"]) <= 12):
        out.append(("ERROR", f"{p}.width", "width must be a number of pixels in [0.5, 12]"))
    return out


def feature_issues(it: Mapping[str, Any], p: str, frame_spec: Optional[Mapping[str, Any]]) -> List[Issue3]:
    """Kind / geometry / label / style rules of one feature. The generic collection loop in validate.py has already
    checked ids, unknown keys, dates, source references and the certainty ↔ sources rule."""
    out: List[Issue3] = []
    kind = it.get("kind")
    spec = KINDS.get(kind) if isinstance(kind, str) else None
    if spec is None:
        if kind is not None:
            import difflib
            close = difflib.get_close_matches(str(kind), FEATURE_KINDS, n=1, cutoff=0.6)
            out.append(("ERROR", f"{p}.kind", f"unknown feature kind '{kind}'" + (f" (did you mean '{close[0]}'?)" if close else "")
                        + f"; expected one of {', '.join(FEATURE_KINDS)}"))
    proj = frame_spec.get("projection") if isinstance(frame_spec, Mapping) else None
    geom = it.get("geometry")
    if geom is not None:
        out.extend(geometry_issues(geom, f"{p}.geometry", proj, frame_spec is not None))
        gtype = geom.get("type") if isinstance(geom, Mapping) else None
        if spec is not None and gtype in GEOMETRY_TYPES and gtype not in spec["geom"]:
            out.append(("ERROR", f"{p}.geometry.type", f"a {kind} must be a {' / '.join(spec['geom'])}, not a {gtype}"))
    if spec is not None and spec["historical"] and it.get("certainty") in (None, ""):
        out.append(("ERROR", p, f"'{it.get('id')}' is a {kind} (a historical claim) and needs certainty "
                                "(high | medium | low | disputed | unknown)"))
    if "label" in it and not (isinstance(it["label"], str) and it["label"].strip()):
        out.append(("ERROR", f"{p}.label", "label must be non-empty text"))
    if "priority" in it and it["priority"] not in PRIORITIES:
        out.append(("ERROR", f"{p}.priority", f"priority must be one of {', '.join(PRIORITIES)}"))
    if "label_at" in it:
        space = geom.get("space", "lonlat") if isinstance(geom, Mapping) else "lonlat"
        msg = _position_issue(it["label_at"], space if space in SPACES else "lonlat", proj)
        if msg:
            out.append(("ERROR", f"{p}.label_at", msg))
        if "label" not in it:
            out.append(("WARN", f"{p}.label_at", "label_at without a label is ignored"))
    if "style" in it:
        out.extend(_style_issues(it["style"], f"{p}.style"))
    return out


def outside_frame_issue(it: Mapping[str, Any], frame: MapFrame, p: str) -> Optional[Issue3]:
    """WARN when every position of a lon/lat feature lies outside the frame's bounds (it would not be seen)."""
    geom = it.get("geometry")
    if not isinstance(geom, Mapping) or geom.get("space", "lonlat") != "lonlat":
        return None
    w, s, e, n = frame.bounds
    pts = positions(geom)
    if pts and not any(w <= x <= e and s <= y <= n for x, y in pts):
        return ("WARN", f"{p}.geometry", f"'{it.get('id')}' lies entirely outside the map bounds {list(frame.bounds)}")
    return None


def positions(geom: Mapping[str, Any]) -> List[Tuple[float, float]]:
    out: List[Tuple[float, float]] = []
    for what, part in iter_parts(str(geom.get("type")), geom.get("coordinates")):
        if what == "pos":
            out.append((float(part[0]), float(part[1])))
        else:
            out.extend((float(q[0]), float(q[1])) for q in part)
    return out


# ------------------------------------------------------------------------------------------- layers
def layer_issues(value: Any) -> List[Issue3]:
    if not isinstance(value, list) or not value:
        return [("ERROR", "layers", "layers must be a non-empty list of layer ids or {id, visible, opacity}")]
    out: List[Issue3] = []
    seen: Dict[str, int] = {}
    for i, it in enumerate(value):
        p = f"layers[{i}]"
        lid = it if isinstance(it, str) else it.get("id") if isinstance(it, Mapping) else None
        if isinstance(it, Mapping):
            for k in it:
                if k not in LAYER_KEYS:
                    out.append(("ERROR", f"{p}.{k}", f"unknown layer field '{k}' (expected {', '.join(LAYER_KEYS)})"))
            if "visible" in it and not isinstance(it["visible"], bool):
                out.append(("ERROR", f"{p}.visible", "visible must be true or false"))
            if "opacity" in it and not (_num(it["opacity"]) and 0 <= float(it["opacity"]) <= 1):
                out.append(("ERROR", f"{p}.opacity", "opacity must be a number in [0, 1]"))
        elif not isinstance(it, str):
            out.append(("ERROR", p, "a layer is an id or a mapping {id, visible, opacity}"))
            continue
        if lid not in LAYERS:
            import difflib
            close = difflib.get_close_matches(str(lid), LAYERS, n=1, cutoff=0.6)
            out.append(("ERROR", p, f"unknown layer '{lid}'" + (f" (did you mean '{close[0]}'?)" if close else "")
                        + f"; layers: {', '.join(LAYERS)}"))
        elif lid in seen:
            out.append(("ERROR", p, f"layer '{lid}' is listed twice (also layers[{seen[lid]}])"))
        else:
            seen[lid] = i
    order = [x for x in seen]
    for a, b in (("land", "water"),):
        if a in seen and b in seen and seen[a] < seen[b]:
            out.append(("WARN", "layers", f"'{a}' is drawn before '{b}' and will be hidden under it"))
    if "labels" in seen and any(seen[x] > seen["labels"] for x in order if x not in ("legend",)):
        out.append(("WARN", "layers", "layers after 'labels' can cover labels; list labels last (before legend)"))
    return out


def layer_stack(value: Any = None) -> List[Dict[str, Any]]:
    """Resolved stack: [{id, visible, opacity, z}] in drawing order. None → every layer, default order, visible.
    Invalid entries are skipped (lint reports them)."""
    if value is None:
        return [{"id": lid, "visible": True, "opacity": 1.0, "z": i} for i, lid in enumerate(DEFAULT_LAYER_ORDER)]
    out: List[Dict[str, Any]] = []
    seen = set()
    for it in value if isinstance(value, list) else []:
        lid = it if isinstance(it, str) else it.get("id") if isinstance(it, Mapping) else None
        if lid not in LAYERS or lid in seen:
            continue
        seen.add(lid)
        vis = it.get("visible", True) if isinstance(it, Mapping) else True
        op = it.get("opacity", 1.0) if isinstance(it, Mapping) else 1.0
        out.append({"id": lid, "visible": vis is True, "opacity": float(op) if _num(op) and 0 <= float(op) <= 1 else 1.0,
                    "z": len(out)})
    return out


def legend_issues(value: Any) -> List[Issue3]:
    if not isinstance(value, Mapping):
        return [("ERROR", "legend", "legend must be a mapping {show, title, position}")]
    out: List[Issue3] = []
    for k in value:
        if k not in LEGEND_KEYS:
            out.append(("ERROR", f"legend.{k}", f"unknown legend field '{k}' (expected {', '.join(LEGEND_KEYS)})"))
    if "show" in value and not isinstance(value["show"], bool):
        out.append(("ERROR", "legend.show", "show must be true or false"))
    if "title" in value and not isinstance(value["title"], str):
        out.append(("ERROR", "legend.title", "title must be text"))
    if "position" in value and value["position"] not in LEGEND_POSITIONS:
        out.append(("ERROR", "legend.position", f"position must be one of {', '.join(LEGEND_POSITIONS)}"))
    return out


# ------------------------------------------------------------------------------------------- basemap (registry geojson)
def basemap_issues(asset_record: Mapping[str, Any]) -> List[str]:
    if asset_record.get("kind") != "map_base" or asset_record.get("format") != "geojson":
        return [f"asset '{asset_record.get('id')}' is a {asset_record.get('kind')}/{asset_record.get('format')}, "
                "a basemap must be a map_base in geojson format"]
    return []


def load_basemap(path: Path) -> List[Dict[str, Any]]:
    """Registry GeoJSON → features in this module's model (space lonlat). Only BASEMAP_KINDS are kept; order kept."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for f in doc.get("features", []):
        props = f.get("properties") or {}
        kind = props.get("kind")
        g = f.get("geometry") or {}
        t = {"Polygon": POLYGON, "MultiPolygon": MULTIPOLYGON, "LineString": LINE, "MultiLineString": MULTILINE}.get(g.get("type"))
        if kind in BASEMAP_KINDS and t:
            out.append({"id": props.get("id"), "kind": kind, "geometry": {"type": t, "coordinates": g["coordinates"], "space": "lonlat"}})
    return out


# ------------------------------------------------------------------------------------------- planning (Stage twin)
def to_unit_fn(frame: Optional[MapFrame], space: str):
    if space == "normalized" or frame is None:
        return lambda x, y: (float(x), float(y))
    return frame.to_unit


def label_anchor(it: Mapping[str, Any], frame: Optional[MapFrame]) -> Optional[Tuple[float, float]]:
    """Normalised anchor of a feature's label: label_at; a point; the middle vertex of the longest line part; the
    bounding-box centre of the polygon part with the largest bounding box. Same rule in history-carto.js."""
    geom = it.get("geometry") or {}
    space = geom.get("space", "lonlat")
    f = to_unit_fn(frame, space)
    if it.get("label_at") is not None:
        return f(it["label_at"][0], it["label_at"][1])
    gtype = geom.get("type")
    coords = geom.get("coordinates")
    if gtype == POINT:
        return f(coords[0], coords[1])
    if gtype in LINES:
        lines = [coords] if gtype == LINE else coords
        best = lines[0]
        for ln in lines[1:]:
            if len(ln) > len(best):
                best = ln
        m = best[len(best) // 2]
        return f(m[0], m[1])
    if gtype in AREAS:
        rings = [coords[0]] if gtype == POLYGON else [poly[0] for poly in coords]
        best_box, best_area = None, -1.0
        for ring in rings:
            us = [f(q[0], q[1]) for q in ring]
            x0 = min(u for u, _ in us)
            x1 = max(u for u, _ in us)
            y0 = min(v for _, v in us)
            y1 = max(v for _, v in us)
            area = (x1 - x0) * (y1 - y0)
            if area > best_area:
                best_box, best_area = (x0, y0, x1, y1), area
        x0, y0, x1, y1 = best_box
        return (x0 + x1) / 2, (y0 + y1) / 2
    return None


def map_items(scene: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Features plus `places` (as point features with their symbol kind) in data order — what map mode draws."""
    items: List[Dict[str, Any]] = []
    for pl in scene.get("places") or []:
        if isinstance(pl, Mapping) and _num(pl.get("x")) and _num(pl.get("y")):
            items.append({"id": pl.get("id"), "kind": PLACE_SYMBOL.get(pl.get("kind") or "city", "city"),
                          "label": pl.get("label"), "priority": pl.get("priority") or "primary",
                          "certainty": pl.get("certainty"),
                          "geometry": {"type": POINT, "coordinates": [pl["x"], pl["y"]], "space": "normalized"}})
    for ft in scene.get("features") or []:
        if isinstance(ft, Mapping) and ft.get("kind") in KINDS and isinstance(ft.get("geometry"), Mapping):
            items.append(dict(ft))
    return items


def label_requests(scene: Mapping[str, Any], frame: Optional[MapFrame], visible_layers: Sequence[str]) -> List[Dict[str, Any]]:
    """One request per labelled item whose layer is visible (labels layer must be visible too)."""
    if "labels" not in visible_layers:
        return []
    out = []
    for it in map_items(scene):
        text = it.get("label")
        if not isinstance(text, str) or not text.strip():
            continue
        spec = KINDS[it["kind"]]
        gtype = (it.get("geometry") or {}).get("type")
        if spec["layer"] not in visible_layers and it["kind"] != "annotation":
            continue
        cls = "point_major" if it["kind"] == "capital" else spec["label"]
        if it["kind"] == "mountain" and gtype == POINT:
            cls = "point"
        lc = LABEL_CLASSES[cls]
        pr = it.get("priority") or DEFAULT_PRIORITY
        anchor = label_anchor(it, frame)
        if anchor is None:
            continue
        is_point = gtype == POINT and it["kind"] in SYMBOL_KINDS
        out.append({"id": str(it.get("id")), "text": text, "cls": cls, "u": anchor[0], "v": anchor[1],
                    "rank": PRIORITY_RANK.get(pr, PRIORITY_RANK[DEFAULT_PRIORITY]) + lc["rank"],
                    "mode": "point" if is_point else "area",
                    "r": SYMBOL_RADIUS.get(it["kind"], 0.0) if is_point else 0.0})
    return out


def symbol_items(scene: Mapping[str, Any], frame: Optional[MapFrame], visible_layers: Sequence[str]) -> List[Dict[str, Any]]:
    """Point symbols drawn in viewport space (symbols layer; mountain points in terrain)."""
    out = []
    for it in map_items(scene):
        geom = it.get("geometry") or {}
        if geom.get("type") != POINT or it["kind"] not in SYMBOL_KINDS:
            continue
        if KINDS[it["kind"]]["layer"] not in visible_layers:
            continue
        u, v = to_unit_fn(frame, geom.get("space", "lonlat"))(geom["coordinates"][0], geom["coordinates"][1])
        out.append({"id": str(it.get("id")), "kind": it["kind"], "u": u, "v": v, "r": SYMBOL_RADIUS[it["kind"]],
                    "uncertain": it.get("certainty") in UNCERTAIN})
    return out


def legend_items(scene: Mapping[str, Any], visible_layers: Sequence[str], basemap: bool) -> List[Dict[str, str]]:
    """Legend rows in stack order: one per visible layer / symbol kind present in the data; + the uncertainty key."""
    present: Dict[str, bool] = {}
    uncertain = False
    for it in map_items(scene):
        present[it["kind"]] = True
        if KINDS[it["kind"]]["historical"] and it.get("certainty") in UNCERTAIN:
            uncertain = True
    if basemap:
        for k in BASEMAP_KINDS:
            present[k] = True
    rows: List[Dict[str, str]] = []
    for lid in visible_layers:
        if lid in ("water", "land", "graticule", "labels", "legend"):
            continue
        if lid == "symbols":
            for k in ("capital", "city", "port", "fortress", "battle"):
                if present.get(k):
                    rows.append({"key": k, "layer": lid, "text": LEGEND_TEXT[k]})
            continue
        if lid == "routes":
            for k in ("trade_route", "military_route"):
                if present.get(k):
                    rows.append({"key": k, "layer": lid, "text": LEGEND_TEXT[k]})
            continue
        if lid == "territories":
            for k in ("empire", "province"):
                if present.get(k):
                    rows.append({"key": k, "layer": lid, "text": LEGEND_TEXT[k]})
            continue
        kinds = [k for k, v in KINDS.items() if v["layer"] == lid]
        if any(present.get(k) for k in kinds):
            rows.append({"key": lid, "layer": lid, "text": LEGEND_TEXT[lid]})
    if route_uncertain_present(scene, visible_layers):
        rows.append({"key": "route_uncertain", "layer": "routes", "text": LEGEND_TEXT["route_uncertain"]})
    if uncertain:
        rows.append({"key": "uncertain", "layer": "legend", "text": LEGEND_TEXT["uncertain"]})
    return rows


def route_uncertain_present(scene: Mapping[str, Any], visible_layers: Sequence[str]) -> bool:
    """Phase 2.2: an animated route (target of a reveal_route / follow_route event) on a visible layer has an
    uncertain stretch — its own certainty or a `segments` entry low / disputed / unknown. Those stretches are drawn
    dashed over a soft band, so the legend gets one extra row for that style (the solid route row keys the rest)."""
    events = scene.get("events") if isinstance(scene.get("events"), list) else []
    animated = set()
    for ev in events:
        if isinstance(ev, Mapping) and ev.get("action") in ("reveal_route", "follow_route"):
            tg = ev.get("targets") if isinstance(ev.get("targets"), list) else [ev.get("target")]
            animated.update(str(x) for x in tg if isinstance(x, str))
    for f in scene.get("features") or []:
        if not (isinstance(f, Mapping) and f.get("kind") in ROUTE_KINDS_ANIMATED and str(f.get("id")) in animated):
            continue
        if KINDS[f["kind"]]["layer"] not in visible_layers:
            continue
        if f.get("certainty") in UNCERTAIN:
            return True
        for sg in f.get("segments") or []:
            if isinstance(sg, Mapping) and sg.get("certainty") in UNCERTAIN:
                return True
    return False
