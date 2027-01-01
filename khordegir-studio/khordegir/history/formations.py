"""Formation geometry (Phase 3.1): a unit's formation laid out deterministically into sub-unit blocks.

A formation is a **layout primitive, not a historical fact** (VISUAL-SYSTEM-SPEC §7): the scene must source whether
a named formation was used. ``layout(spec, facing)`` turns a formation spec into rectangles ("blocks") around the
unit's anchor:

* units: **map-width units** — fractions of the map's width (so a block keeps its shape on any map aspect);
  screen axes: x to the right, y downwards. ``units.py`` converts to map_viewbox ``u, v`` (v scaled by width/height).
* the anchor is the centre of the formation's local bounding box before rotation.
* local frame before rotation: the formation faces **up** (its front is at negative y), x runs along the front.
* ``facing``: degrees clockwise from up (SCENE-DATA-CONTRACT §6: 0° up, 90° right, 180° down, 270° left).
  Multiples of 90° rotate exactly (no libm); other angles use ``cos``/``sin`` (JS twin ≤ 1e-12).
* block = ``{x, y, w, h, a}``: centre, width along its own front, depth, and its rotation in degrees (``a`` = facing
  plus the block's own turn in crescents and squares), every value rounded by nothing — the JS twin
  (``stage/history-units.js``, ``Stage.history.units.layout``) performs the same operations in the same order.

Presets (``FORMATIONS``) give explicit defaults; a mapping overrides ``blocks``, ``frontage``, ``depth``,
``spacing`` (gap / block size), ``ranks`` (phalanx rows) and ``curve`` (crescent arc, degrees).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Tuple

# preset → explicit defaults (map-width units; spacing = gap as a fraction of the block size)
FORMATIONS: Dict[str, Dict[str, float]] = {
    "single":   {"blocks": 1, "frontage": 0.040, "depth": 0.014, "spacing": 0.0, "ranks": 1, "curve": 0.0},
    "line":     {"blocks": 4, "frontage": 0.080, "depth": 0.012, "spacing": 0.12, "ranks": 1, "curve": 0.0},
    "column":   {"blocks": 4, "frontage": 0.016, "depth": 0.064, "spacing": 0.12, "ranks": 1, "curve": 0.0},
    "wedge":    {"blocks": 6, "frontage": 0.048, "depth": 0.030, "spacing": 0.12, "ranks": 1, "curve": 0.0},
    "phalanx":  {"blocks": 8, "frontage": 0.080, "depth": 0.020, "spacing": 0.04, "ranks": 2, "curve": 0.0},
    "crescent": {"blocks": 6, "frontage": 0.090, "depth": 0.012, "spacing": 0.10, "ranks": 1, "curve": 70.0},
    "square":   {"blocks": 8, "frontage": 0.040, "depth": 0.008, "spacing": 0.10, "ranks": 1, "curve": 0.0},
    "skirmish": {"blocks": 8, "frontage": 0.090, "depth": 0.016, "spacing": 0.0, "ranks": 1, "curve": 0.0},
}
FORMATION_TYPES = tuple(FORMATIONS)
DEFAULT_FORMATION = "single"  # a unit without `formation:` is one block (explicit, documented default)
FORMATION_KEYS = ("type", "blocks", "frontage", "depth", "spacing", "ranks", "curve")
LIMITS = {"blocks": (1, 64), "ranks": (1, 16), "frontage": (0.002, 0.5), "depth": (0.002, 0.5),
          "spacing": (0.0, 1.0), "curve": (10.0, 180.0)}
# compass words accepted for `facing` (screen convention; "north" = up)
COMPASS = {"north": 0.0, "northeast": 45.0, "east": 90.0, "southeast": 135.0, "south": 180.0,
           "southwest": 225.0, "west": 270.0, "northwest": 315.0}
SKIRMISH_FILL = 0.45   # block width as a fraction of each skirmisher's slot
SKIRMISH_STAGGER = 0.25  # alternate blocks sit ±this × depth from the centre line


class FormationError(ValueError):
    pass


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def parse_facing(value: Any) -> float:
    """Degrees in [0, 360). Numbers or compass words; anything else raises."""
    if value is None:
        return 0.0
    if isinstance(value, str) and value.strip().lower() in COMPASS:
        return COMPASS[value.strip().lower()]
    if _num(value):
        f = float(value) % 360.0
        return f + 0.0  # -0.0 → 0.0
    raise FormationError(f"facing must be degrees (0 = up, 90 = right) or one of {', '.join(COMPASS)}, got {value!r}")


def parse(value: Any) -> Dict[str, float]:
    """A formation value (preset name or mapping) → a full spec with explicit defaults. Raises FormationError."""
    if value is None:
        value = DEFAULT_FORMATION
    if isinstance(value, str):
        value = {"type": value}
    if not isinstance(value, Mapping):
        raise FormationError(f"formation must be a preset name or a mapping, got {value!r}")
    t = value.get("type")
    if t not in FORMATIONS:
        raise FormationError(f"unknown formation '{t}' (expected {', '.join(FORMATION_TYPES)})")
    for k in value:
        if k not in FORMATION_KEYS:
            raise FormationError(f"unknown formation field '{k}' (expected {', '.join(FORMATION_KEYS)})")
    out: Dict[str, Any] = {"type": t}
    for k, dflt in FORMATIONS[t].items():
        v = value.get(k, dflt)
        if not _num(v):
            raise FormationError(f"formation {k} must be a number, got {v!r}")
        lo, hi = LIMITS[k]
        if k in ("blocks", "ranks"):
            if float(v) != int(v):
                raise FormationError(f"formation {k} must be a whole number, got {v!r}")
            v = int(v)
        else:
            v = float(v)
        if k == "curve" and t != "crescent":
            out[k] = v
            continue
        if not (lo <= v <= hi):
            raise FormationError(f"formation {k} {v!r} is outside [{lo:g}, {hi:g}]")
        out[k] = v
    if t == "phalanx" and out["ranks"] > out["blocks"]:
        raise FormationError(f"phalanx ranks ({out['ranks']}) cannot exceed blocks ({out['blocks']})")
    if t == "square" and out["blocks"] % 4 != 0:
        raise FormationError(f"a square needs a multiple of 4 blocks (one side each), got {out['blocks']}")
    if t == "single" and out["blocks"] != 1:
        raise FormationError("a single formation has exactly 1 block")
    return out


def cos_sin(deg: float) -> Tuple[float, float]:
    """cos, sin of an angle in degrees; exact at multiples of 90° (no libm), libm otherwise."""
    d = deg % 360.0
    if d == 0.0:
        return 1.0, 0.0
    if d == 90.0:
        return 0.0, 1.0
    if d == 180.0:
        return -1.0, 0.0
    if d == 270.0:
        return 0.0, -1.0
    r = d * math.pi / 180.0
    return math.cos(r), math.sin(r)


def _row(n: int, size: float, gap: float) -> List[float]:
    """Centres of n equal cells of `size` separated by `gap`, centred on 0."""
    step = size + gap
    half = (n - 1) / 2.0
    return [(i - half) * step for i in range(n)]


def _local(f: Mapping[str, Any]) -> List[List[float]]:
    """Blocks [x, y, w, h, a] in the local frame (front up, centred on the bbox centre)."""
    t = f["type"]
    n = int(f["blocks"])
    W = float(f["frontage"])
    D = float(f["depth"])
    s = float(f["spacing"])
    if t == "single":
        return [[0.0, 0.0, W, D, 0.0]]
    if t == "line":
        bw = W / (n + s * (n - 1))
        return [[x, 0.0, bw, D, 0.0] for x in _row(n, bw, s * bw)]
    if t == "column":
        bh = D / (n + s * (n - 1))
        return [[0.0, y, W, bh, 0.0] for y in _row(n, bh, s * bh)]
    if t == "phalanx":
        r = int(f["ranks"])
        c = (n + r - 1) // r
        bw = W / (c + s * (c - 1))
        bh = D / (r + s * (r - 1))
        ys = _row(r, bh, s * bh)
        out = []
        left = n
        for j in range(r):
            cnt = c if left >= c else left
            left = left - cnt
            for x in _row(cnt, bw, s * bw):
                out.append([x, ys[j], bw, bh, 0.0])
        return out
    if t == "wedge":
        rows = 1
        while rows * (rows + 1) // 2 < n:
            rows += 1
        bw = W / (rows + s * (rows - 1))
        bh = D / (rows + s * (rows - 1))
        ys = _row(rows, bh, s * bh)
        out = []
        left = n
        for k in range(rows):
            cnt = k + 1 if left >= k + 1 else left
            left = left - cnt
            for x in _row(cnt, bw, s * bw):
                out.append([x, ys[k], bw, bh, 0.0])
        return out
    if t == "skirmish":
        slot = W / n
        bw = slot * SKIRMISH_FILL
        bh = D * 0.5 if D * 0.5 < bw else bw
        out = []
        for i, x in enumerate(_row(n, slot, 0.0)):
            y = -D * SKIRMISH_STAGGER if i % 2 == 0 else D * SKIRMISH_STAGGER
            out.append([x, y, bw, bh, 0.0])
        return out
    if t == "square":
        k = n // 4
        L = W
        th = D
        seg = L - th                       # pinwheel: each side covers its length minus one corner
        bw = seg / (k + s * (k - 1))
        xs = _row(k, bw, s * bw)
        out = []
        # front (faces up), right (faces right), rear (faces down), left (faces left); blocks face outwards
        for x in xs:
            out.append([x - th / 2.0, -L / 2.0 + th / 2.0, bw, th, 0.0])
        for y in xs:
            out.append([L / 2.0 - th / 2.0, y - th / 2.0, bw, th, 90.0])
        for x in xs:
            out.append([-x + th / 2.0, L / 2.0 - th / 2.0, bw, th, 180.0])
        for y in xs:
            out.append([-L / 2.0 + th / 2.0, -y + th / 2.0, bw, th, 270.0])
        return out
    if t == "crescent":
        half = float(f["curve"]) / 2.0
        rad = half * math.pi / 180.0
        R = (W / 2.0) / math.sin(rad)       # chord across the horns = frontage
        arc = R * 2.0 * rad
        bw = arc / (n + s * (n - 1))
        out = []
        ys = []
        for i in range(n):
            phi = -half + float(f["curve"]) * (i + 0.5) / n
            c, sn = cos_sin(phi)
            # arc centre ahead of the line (negative y): the horns reach forward, the centre is held back
            out.append([R * sn, R * c, bw, D, -phi])
            ys.append(R * c)
        lo = min(ys)
        hi = max(ys)
        mid = (lo + hi) / 2.0
        for b in out:
            b[1] = b[1] - mid
        return out
    raise FormationError(f"unknown formation '{t}'")


def layout(value: Any, facing: Any = 0.0) -> List[Dict[str, float]]:
    """Formation (preset name / mapping) + facing → blocks [{x, y, w, h, a}] around the anchor (map-width units)."""
    f = parse(value)
    fa = parse_facing(facing)
    c, s = cos_sin(fa)
    out = []
    for x, y, w, h, a in _local(f):
        out.append({"x": (x * c - y * s) + 0.0, "y": (x * s + y * c) + 0.0, "w": w, "h": h, "a": (fa + a) % 360.0 + 0.0})
    return out


def corners(b: Mapping[str, float]) -> List[Tuple[float, float]]:
    """The 4 corners of a block (same units as the block), clockwise from its front-left."""
    c, s = cos_sin(b["a"])
    hw = b["w"] / 2.0
    hh = b["h"] / 2.0
    out = []
    for lx, ly in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
        out.append((b["x"] + lx * c - ly * s, b["y"] + lx * s + ly * c))
    return out


def polygons_overlap(p: List[Tuple[float, float]], q: List[Tuple[float, float]], eps: float = 1e-12) -> bool:
    """Separating-axis test for two convex polygons (touching edges do not count)."""
    for poly in (p, q):
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            ax, ay = y1 - y2, x2 - x1
            pa = [ax * x + ay * y for x, y in p]
            qa = [ax * x + ay * y for x, y in q]
            if max(pa) <= min(qa) + eps or max(qa) <= min(pa) + eps:
                return False
    return True


def footprint(blocks: List[Mapping[str, float]]) -> Optional[Tuple[float, float, float, float]]:
    """Axis-aligned bounds (x0, y0, x1, y1) of every block corner."""
    pts = [pt for b in blocks for pt in corners(b)]
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)
