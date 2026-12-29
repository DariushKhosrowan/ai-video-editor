"""Map projections and the map frame (Phase 2.1): lon/lat → projected → normalised ``map_viewbox`` → viewport.

One deterministic chain, written twice (here and in ``stage/history-carto.js``) with the same operations in the same
order; ``tests/test_history_map.py`` runs the JS in node and compares.

* **Projection** (``PROJECTIONS``): ``equirectangular`` (plate carrée with a standard parallel, x = λ·cos φ₁, y = φ),
  ``web_mercator`` (conformal, y = ln tan(π/4 + φ/2), |φ| ≤ 85.05112878°) and ``natural_earth`` (Natural Earth I,
  Šavrič et al. 2011, a compromise projection: polynomials in φ only). λ = lon − ``center_lon`` in radians.
* **Frame** (``MapFrame``): explicit geographic ``bounds`` [west, south, east, north] in degrees (no antimeridian
  crossing: west < east). Its projected bounding box is computed exactly (for natural_earth the x-scale is largest
  on the parallel nearest the equator and smallest on the one farthest from it) and maps to [0, 1] × [0, 1], origin
  top-left (north up). The map's pixel size is ``MAP_WIDTH`` × MAP_WIDTH·(projected height / projected width).
* **Viewport**: ``stage_math.viewport`` / ``camera_at`` / ``to_viewport`` (Phase 1.3) — unchanged.

Parity: equirectangular uses ``cos`` once per frame and web_mercator ``log``/``tan``/``atan``/``exp`` per point (libm,
≤ 1e-12 between CPython and V8); natural_earth forward uses only + − × ÷ (bit-identical). Inverses: closed form for
equirectangular / web_mercator, a fixed ``NE_INVERSE_STEPS``-step Newton iteration for natural_earth (deterministic,
no tolerance-based early exit).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

PROJECTIONS = ("equirectangular", "web_mercator", "natural_earth")
MERCATOR_MAX_LAT = 85.05112878
MAP_WIDTH = 1600.0
NE_INVERSE_STEPS = 12
DEG = math.pi / 180.0
FRAME_KEYS = ("projection", "bounds", "center_lon", "standard_parallel", "basemap", "graticule_step")
DEFAULT_GRATICULE_STEP = 5.0


class ProjectionError(ValueError):
    pass


# --------------------------------------------------------------------------------------------- natural earth I
def _ne_xscale(phi: float) -> float:
    p2 = phi * phi
    p4 = p2 * p2
    return 0.8707 - 0.131979 * p2 + p4 * (-0.013791 + p4 * p2 * (0.003971 - 0.001529 * p2))


def _ne_y(phi: float) -> float:
    p2 = phi * phi
    p6 = p2 * p2 * p2
    return phi * (1.007226 + 0.015085 * p2 + p6 * (-0.044475 + 0.028874 * p2 - 0.005916 * p2 * p2))


def _ne_dy(phi: float) -> float:
    p2 = phi * phi
    p6 = p2 * p2 * p2
    return 1.007226 + 3 * 0.015085 * p2 + p6 * (7 * -0.044475 + 9 * 0.028874 * p2 - 11 * 0.005916 * p2 * p2)


# --------------------------------------------------------------------------------------------- forward / inverse
def project(projection: str, lon: float, lat: float, center_lon: float = 0.0, k: float = 1.0) -> Tuple[float, float]:
    """(lon, lat) degrees → projected (x, y), y growing north. ``k`` = cos(standard parallel) for equirectangular."""
    lam = (lon - center_lon) * DEG
    phi = lat * DEG
    if projection == "equirectangular":
        return lam * k, phi
    if projection == "web_mercator":
        if lat > MERCATOR_MAX_LAT or lat < -MERCATOR_MAX_LAT:
            raise ProjectionError(f"latitude {lat} is outside web_mercator's ±{MERCATOR_MAX_LAT}°")
        return lam, math.log(math.tan(math.pi / 4 + phi / 2))
    if projection == "natural_earth":
        return lam * _ne_xscale(phi), _ne_y(phi)
    raise ProjectionError(f"unknown projection '{projection}' (expected {', '.join(PROJECTIONS)})")


def unproject(projection: str, x: float, y: float, center_lon: float = 0.0, k: float = 1.0) -> Tuple[float, float]:
    if projection == "equirectangular":
        return x / k / DEG + center_lon, y / DEG
    if projection == "web_mercator":
        return x / DEG + center_lon, (2 * math.atan(math.exp(y)) - math.pi / 2) / DEG
    if projection == "natural_earth":
        phi = y
        for _ in range(NE_INVERSE_STEPS):
            phi = phi - (_ne_y(phi) - y) / _ne_dy(phi)
        return x / _ne_xscale(phi) / DEG + center_lon, phi / DEG
    raise ProjectionError(f"unknown projection '{projection}' (expected {', '.join(PROJECTIONS)})")


# --------------------------------------------------------------------------------------------- frame
def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def frame_issues(spec: Any) -> List[Tuple[str, str, str]]:
    """Validation of a scene ``map:`` frame → (level, path, message)."""
    out: List[Tuple[str, str, str]] = []
    if not isinstance(spec, Mapping):
        return [("ERROR", "map", "map must be a mapping {projection, bounds, …}")]
    for k in spec:
        if k not in FRAME_KEYS:
            out.append(("ERROR", f"map.{k}", f"unknown map field '{k}' (expected {', '.join(FRAME_KEYS)})"))
    proj = spec.get("projection")
    if proj not in PROJECTIONS:
        out.append(("ERROR", "map.projection", f"projection must be one of {', '.join(PROJECTIONS)}, got {proj!r}"))
    b = spec.get("bounds")
    if not (isinstance(b, (list, tuple)) and len(b) == 4 and all(_num(v) for v in b)):
        out.append(("ERROR", "map.bounds", f"bounds must be [west, south, east, north] in degrees, got {b!r}"))
    else:
        w, s, e, n = (float(v) for v in b)
        if not (-180 <= w <= 180 and -180 <= e <= 180):
            out.append(("ERROR", "map.bounds", "longitudes must lie in [-180, 180]"))
        if not (-90 <= s <= 90 and -90 <= n <= 90):
            out.append(("ERROR", "map.bounds", "latitudes must lie in [-90, 90]"))
        if not w < e:
            out.append(("ERROR", "map.bounds", f"west ({w}) must be less than east ({e}); frames crossing the antimeridian "
                                              "are not supported"))
        if not s < n:
            out.append(("ERROR", "map.bounds", f"south ({s}) must be less than north ({n})"))
        if proj == "web_mercator" and (n > MERCATOR_MAX_LAT or s < -MERCATOR_MAX_LAT):
            out.append(("ERROR", "map.bounds", f"web_mercator is limited to ±{MERCATOR_MAX_LAT}° latitude"))
    for k, lo, hi in (("center_lon", -180, 180), ("standard_parallel", -89, 89)):
        if k in spec and not (_num(spec[k]) and lo <= float(spec[k]) <= hi):
            out.append(("ERROR", f"map.{k}", f"{k} must be a number in [{lo}, {hi}], got {spec[k]!r}"))
    if "standard_parallel" in spec and proj != "equirectangular":
        out.append(("WARN", "map.standard_parallel", f"standard_parallel is used only by equirectangular, not {proj}"))
    if "graticule_step" in spec and not (_num(spec["graticule_step"]) and 0.5 <= float(spec["graticule_step"]) <= 45):
        out.append(("ERROR", "map.graticule_step", "graticule_step must be a number of degrees in [0.5, 45]"))
    return out


class MapFrame:
    """A projection + explicit bounds. All defaults are explicit: ``center_lon`` = middle of the bounds,
    ``standard_parallel`` = middle latitude of the bounds (equirectangular only)."""

    def __init__(self, spec: Mapping[str, Any]):
        bad = [m for lvl, _, m in frame_issues(spec) if lvl == "ERROR"]
        if bad:
            raise ProjectionError("; ".join(bad))
        self.projection = str(spec["projection"])
        w, s, e, n = (float(v) for v in spec["bounds"])
        self.bounds = (w, s, e, n)
        self.center_lon = float(spec["center_lon"]) if "center_lon" in spec else (w + e) / 2
        sp = float(spec["standard_parallel"]) if "standard_parallel" in spec else (s + n) / 2
        self.standard_parallel = sp
        self.k = math.cos(sp * DEG) if self.projection == "equirectangular" else 1.0
        self.graticule_step = float(spec.get("graticule_step", DEFAULT_GRATICULE_STEP))
        # exact projected bounding box of the lon/lat rectangle
        if self.projection == "natural_earth":
            near = 0.0 if s <= 0 <= n else (s if abs(s) < abs(n) else n)
            far = s if abs(s) > abs(n) else n
            xs = [project(self.projection, lon, lat, self.center_lon, self.k)[0] for lon in (w, e) for lat in (near, far)]
        else:
            xs = [project(self.projection, lon, s, self.center_lon, self.k)[0] for lon in (w, e)]
        self.x0, self.x1 = min(xs), max(xs)
        self.y0 = project(self.projection, w, s, self.center_lon, self.k)[1]
        self.y1 = project(self.projection, w, n, self.center_lon, self.k)[1]
        self.width = MAP_WIDTH
        self.height = MAP_WIDTH * ((self.y1 - self.y0) / (self.x1 - self.x0))

    def to_unit(self, lon: float, lat: float) -> Tuple[float, float]:
        """lon/lat → normalised map_viewbox (u right, v down)."""
        x, y = project(self.projection, lon, lat, self.center_lon, self.k)
        return (x - self.x0) / (self.x1 - self.x0), (self.y1 - y) / (self.y1 - self.y0)

    def from_unit(self, u: float, v: float) -> Tuple[float, float]:
        x = self.x0 + u * (self.x1 - self.x0)
        y = self.y1 - v * (self.y1 - self.y0)
        return unproject(self.projection, x, y, self.center_lon, self.k)

    def dims(self) -> Tuple[float, float]:
        return self.width, self.height

    def describe(self) -> Dict[str, Any]:
        return {"projection": self.projection, "bounds": list(self.bounds), "center_lon": self.center_lon,
                "standard_parallel": self.standard_parallel, "k": self.k,
                "box": [self.x0, self.y0, self.x1, self.y1], "size": [self.width, self.height]}

    def graticule(self) -> List[List[Tuple[float, float]]]:
        """Meridians and parallels every ``graticule_step`` degrees (multiples of the step) inside the bounds, as
        lon/lat polylines sampled every step/8 degrees. Deterministic: integer multiples, no accumulation."""
        w, s, e, n = self.bounds
        st = self.graticule_step
        sub = st / 8
        lines: List[List[Tuple[float, float]]] = []
        i0, i1 = math.ceil(w / st), math.floor(e / st)
        j0, j1 = math.ceil(s / sub), math.floor(n / sub)
        for i in range(i0, i1 + 1):
            lines.append([(i * st, j * sub) for j in range(j0, j1 + 1)])
        k0, k1 = math.ceil(s / st), math.floor(n / st)
        m0, m1 = math.ceil(w / sub), math.floor(e / sub)
        for k in range(k0, k1 + 1):
            lines.append([(m * sub, k * st) for m in range(m0, m1 + 1)])
        return [ln for ln in lines if len(ln) >= 2]


def project_points(frame: MapFrame, pts: Sequence[Sequence[float]]) -> List[Tuple[float, float]]:
    return [frame.to_unit(float(p[0]), float(p[1])) for p in pts]


def frame_or_none(spec: Optional[Mapping[str, Any]]) -> Optional[MapFrame]:
    try:
        return MapFrame(spec) if spec is not None else None
    except ProjectionError:
        return None
