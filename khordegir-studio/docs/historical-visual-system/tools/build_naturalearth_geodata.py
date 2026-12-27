#!/usr/bin/env python3
"""Build the regional Natural Earth base-map asset used by history_map (Phase 2.1). Developer tool, never run at
render time and never network-dependent: it reads Natural Earth GeoJSON files you downloaded yourself and writes
one small, simplified, clipped GeoJSON asset into the built-in history asset registry folder.

Natural Earth (https://www.naturalearthdata.com/) is public domain ("No permission is needed to use Natural Earth.
Crediting the authors is unnecessary." — https://www.naturalearthdata.com/about/terms-of-use/).

Inputs (1:50m, from https://github.com/nvkelso/natural-earth-vector/tree/<commit>/geojson; the commit and sha256
of each input are recorded in the output's `properties` and in registry.json `notes`):
    ne_50m_land.geojson, ne_50m_rivers_lake_centerlines.geojson, ne_50m_lakes.geojson

    python3 docs/historical-visual-system/tools/build_naturalearth_geodata.py /path/to/ne-dir \
        khordegir/assets/history/naturalearth/ne50m-east-med.geojson

Processing (deterministic, stdlib only): Douglas–Peucker simplification of every ring/line (tolerance TOL degrees),
then clipping to BBOX (polygons: Sutherland–Hodgman; coastlines and rivers: segment clipping, so the clip edge is
never drawn as a coast), coordinates rounded to ROUND decimals, modern artificial features removed (EXCLUDE_*).
Output features carry `properties: {id, kind, name}` with kind land | coastline | river | lake.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

BBOX = (16.0, 20.0, 56.0, 46.0)  # west, south, east, north (degrees)
TOL = 0.02                       # Douglas–Peucker tolerance, degrees (~2 km)
ROUND = 3                        # decimals kept (~100 m)
NE_COMMIT = "ca96624a56bd078437bca8184e78163e5039ad19"
# modern artificial waterways / reservoirs: never shown on a historical base map
EXCLUDE_RIVERS = {"Suez Canal", "Ismailiya Canal", "Gharraf Canal", "Ferenc Csatorna"}
EXCLUDE_LAKES = {"Lake Nasser", "Lake Tharthar", "Razzaza Lake", "Lake Habbaniyah"}
MIN_RING_POINTS = 4


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _perp(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
    return abs(dy * x - dx * y + x2 * y1 - y2 * x1) / (dx * dx + dy * dy) ** 0.5


def dp(pts, tol):
    if len(pts) < 3:
        return list(pts)
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        best, idx = -1.0, -1
        for k in range(i + 1, j):
            d = _perp(pts[k], pts[i], pts[j])
            if d > best:
                best, idx = d, k
        if idx >= 0 and best > tol:
            keep[idx] = True
            stack.append((i, idx))
            stack.append((idx, j))
    return [p for p, k in zip(pts, keep) if k]


def dp_ring(ring, tol):
    """Closed ring: split at the vertex farthest from the first, simplify both halves."""
    pts = ring[:-1] if ring[0] == ring[-1] else ring[:]
    if len(pts) < 4:
        return pts + [pts[0]]
    far = max(range(len(pts)), key=lambda k: (pts[k][0] - pts[0][0]) ** 2 + (pts[k][1] - pts[0][1]) ** 2)
    a = dp(pts[:far + 1], tol)
    b = dp(pts[far:] + [pts[0]], tol)
    out = a[:-1] + b
    return out


def clip_ring(ring, bbox):
    """Sutherland–Hodgman against the rectangle. Returns a closed ring or []."""
    w, s, e, n = bbox
    edges = [(lambda p: p[0] >= w, lambda a, b: _ix(a, b, 0, w)), (lambda p: p[0] <= e, lambda a, b: _ix(a, b, 0, e)),
             (lambda p: p[1] >= s, lambda a, b: _ix(a, b, 1, s)), (lambda p: p[1] <= n, lambda a, b: _ix(a, b, 1, n))]
    pts = ring[:-1] if ring and ring[0] == ring[-1] else list(ring)
    for inside, inter in edges:
        if not pts:
            break
        out = []
        prev = pts[-1]
        for cur in pts:
            if inside(cur):
                if not inside(prev):
                    out.append(inter(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(inter(prev, cur))
            prev = cur
        pts = out
    if len(pts) < 3:
        return []
    return pts + [pts[0]]


def _ix(a, b, axis, v):
    t = (v - a[axis]) / (b[axis] - a[axis])
    p = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
    p[axis] = v
    return p


def clip_segment(a, b, bbox):
    """Liang–Barsky: the part of segment a→b inside the rectangle, or None."""
    w, s, e, n = bbox
    t0, t1 = 0.0, 1.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    for p, q in ((-dx, a[0] - w), (dx, e - a[0]), (-dy, a[1] - s), (dy, n - a[1])):
        if p == 0:
            if q < 0:
                return None
            continue
        r = q / p
        if p < 0:
            if r > t1:
                return None
            t0 = max(t0, r)
        else:
            if r < t0:
                return None
            t1 = min(t1, r)
    return [a[0] + dx * t0, a[1] + dy * t0], [a[0] + dx * t1, a[1] + dy * t1]


def clip_line(pts, bbox):
    """Polyline → list of polylines inside the rectangle (pieces joined where they touch)."""
    pieces, cur = [], []
    for a, b in zip(pts, pts[1:]):
        seg = clip_segment(a, b, bbox)
        if seg is None:
            if cur:
                pieces.append(cur)
                cur = []
            continue
        p, q = seg
        if cur and cur[-1] == p:
            cur.append(q)
        else:
            if cur:
                pieces.append(cur)
            cur = [p, q]
        if q != b:  # left the box
            pieces.append(cur)
            cur = []
    if cur:
        pieces.append(cur)
    return pieces


def rnd(pts):
    out = []
    for x, y in pts:
        p = [round(x, ROUND), round(y, ROUND)]
        if not out or out[-1] != p:
            out.append(p)
    return out


def polys_of(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    if geom["type"] == "MultiPolygon":
        return geom["coordinates"]
    return []


def lines_of(geom):
    if geom["type"] == "LineString":
        return [geom["coordinates"]]
    if geom["type"] == "MultiLineString":
        return geom["coordinates"]
    return []


def touches(coords, bbox):
    w, s, e, n = bbox
    xs = [p[0] for p in coords]
    ys = [p[1] for p in coords]
    return not (max(xs) < w or min(xs) > e or max(ys) < s or min(ys) > n)


def build(src: Path):
    land = json.loads((src / "ne_50m_land.geojson").read_text())
    rivers = json.loads((src / "ne_50m_rivers_lake_centerlines.geojson").read_text())
    lakes = json.loads((src / "ne_50m_lakes.geojson").read_text())
    feats = []
    land_polys, coast = [], []
    for f in land["features"]:
        for poly in polys_of(f["geometry"]):
            if not touches(poly[0], BBOX):
                continue
            rings = []
            for ri, ring in enumerate(poly):
                if not touches(ring, BBOX):
                    continue
                simple = dp_ring(ring, TOL)
                for piece in clip_line(simple, BBOX):
                    piece = rnd(piece)
                    if len(piece) >= 2:
                        coast.append(piece)
                c = rnd(clip_ring(simple, BBOX))
                if c and c[0] != c[-1]:
                    c.append(c[0])
                if len(c) >= MIN_RING_POINTS:
                    rings.append(c)
                elif ri == 0:
                    break
            if rings and len(rings[0]) >= MIN_RING_POINTS:
                land_polys.append(rings)
    for i, rings in enumerate(land_polys):
        feats.append({"type": "Feature", "properties": {"id": f"ne.land.{i:03d}", "kind": "land", "name": None},
                      "geometry": {"type": "Polygon", "coordinates": rings}})
    for i, line in enumerate(coast):
        feats.append({"type": "Feature", "properties": {"id": f"ne.coast.{i:03d}", "kind": "coastline", "name": None},
                      "geometry": {"type": "LineString", "coordinates": line}})
    n = 0
    for f in sorted(lakes["features"], key=lambda f: (str(f["properties"].get("name")), json.dumps(f["geometry"])[:64])):
        name = f["properties"].get("name")
        if name in EXCLUDE_LAKES:
            continue
        for poly in polys_of(f["geometry"]):
            if not touches(poly[0], BBOX):
                continue
            rings = [r for r in (rnd(clip_ring(dp_ring(r, TOL / 4), BBOX)) for r in poly) if len(r) >= MIN_RING_POINTS]
            if rings:
                feats.append({"type": "Feature", "properties": {"id": f"ne.lake.{n:03d}", "kind": "lake", "name": name},
                              "geometry": {"type": "Polygon", "coordinates": rings}})
                n += 1
    n = 0
    for f in sorted(rivers["features"], key=lambda f: (str(f["properties"].get("name")), json.dumps(f["geometry"])[:64])):
        name = f["properties"].get("name")
        if name in EXCLUDE_RIVERS:
            continue
        for line in lines_of(f["geometry"]):
            if not touches(line, BBOX):
                continue
            for piece in clip_line(dp(line, TOL / 2), BBOX):
                piece = rnd(piece)
                if len(piece) >= 2:
                    feats.append({"type": "Feature", "properties": {"id": f"ne.river.{n:03d}", "kind": "river", "name": name},
                                  "geometry": {"type": "LineString", "coordinates": piece}})
                    n += 1
    return feats


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    src, out = Path(argv[1]), Path(argv[2])
    feats = build(src)
    inputs = {name: sha256(src / name) for name in
              ("ne_50m_land.geojson", "ne_50m_rivers_lake_centerlines.geojson", "ne_50m_lakes.geojson")}
    doc = {"type": "FeatureCollection",
           "properties": {"source": "Natural Earth 1:50m physical vectors (public domain)",
                          "source_url": f"https://github.com/nvkelso/natural-earth-vector/tree/{NE_COMMIT}/geojson",
                          "inputs_sha256": inputs, "bbox": list(BBOX), "simplify_deg": TOL, "round_decimals": ROUND,
                          "excluded_modern": sorted(EXCLUDE_RIVERS | EXCLUDE_LAKES),
                          "tool": "docs/historical-visual-system/tools/build_naturalearth_geodata.py"},
           "features": feats}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    kinds = {}
    for f in feats:
        kinds[f["properties"]["kind"]] = kinds.get(f["properties"]["kind"], 0) + 1
    print(out, out.stat().st_size, "bytes", kinds, "sha256", sha256(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
