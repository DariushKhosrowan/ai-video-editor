"""Offline subject finder for photo callouts (zoom_to_detail) — Pillow only, no models, deterministic.

Why: the AI that writes video.yaml never sees the generated pictures, so its `focus: {x, y}` guesses often land on
an empty wall or sky and the ring circles nothing. This module looks at the picture and finds where the subject is.

How (frequency-tuned + contrast saliency, tuned for painted/cinematic stills):
  * work on the part of the image the 16:9 frame actually shows (object-fit: cover crop), downscaled to 192×108
  * saliency = colour distinctness from the frame's mean colour (chroma weighted over lightness, so a dark painting's
    torches and lamps don't win just by being bright) × local detail (edge density), with a mild centre prior and
    strong penalties for tiny blown-out highlights (flames, candles, lamps, windows) and the frame border
  * the subject = the circle (several radii) that holds the most saliency mass relative to its area; its "contrast"
    = mean saliency inside ÷ mean saliency of the frame tells how clear the subject is

Results are cached per image (size + mtime) in <project>/.khordegir-cache/focus.json; ~0.1–0.3 s per new image.
Every coordinate this module returns is in % of the 16:9 FRAME (what the viewer sees), not of the source image.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

GW, GH = 192, 108          # analysis grid (16:9)
VERSION = 3                # bump when the algorithm changes (invalidates caches)
CLEAR = 1.9                # contrast at or above which a subject counts as clear (big windows only)
EMPTY = 0.85               # a ring whose (detail + distinctness)/2 is below this circles empty wall/sky/floor


def _cover_crop(w: int, h: int, fw: int = 16, fh: int = 9) -> Tuple[float, float, float, float]:
    """The part of a w×h image that object-fit: cover (centred) shows in a fw:fh frame, as (x0, y0, cw, ch) px."""
    if w * fh > h * fw:  # wider than the frame: sides cropped
        cw = h * fw / fh
        return ((w - cw) / 2, 0.0, cw, float(h))
    ch = w * fh / fw
    return (0.0, (h - ch) / 2, float(w), ch)


def image_to_frame(w: int, h: int, x_pct: float, y_pct: float) -> Tuple[float, float]:
    """% of the source image → % of the 16:9 frame (cover crop)."""
    x0, y0, cw, ch = _cover_crop(w, h)
    return ((x_pct / 100 * w - x0) / cw * 100, (y_pct / 100 * h - y0) / ch * 100)


def _box_blur(a: List[float], w: int, h: int, r: int) -> List[float]:
    if r <= 0:
        return a[:]
    # separable running-sum blur with edge clamp
    tmp = [0.0] * (w * h)
    for y in range(h):
        row = a[y * w:(y + 1) * w]
        s = row[0] * (r + 1) + sum(row[min(i, w - 1)] for i in range(1, r + 1))
        for x in range(w):
            tmp[y * w + x] = s / (2 * r + 1)
            s += row[min(x + r + 1, w - 1)] - row[max(x - r, 0)]
    out = [0.0] * (w * h)
    for x in range(w):
        col = [tmp[y * w + x] for y in range(h)]
        s = col[0] * (r + 1) + sum(col[min(i, h - 1)] for i in range(1, r + 1))
        for y in range(h):
            out[y * w + x] = s / (2 * r + 1)
            s += col[min(y + r + 1, h - 1)] - col[max(y - r, 0)]
    return out


_MAPS: Dict[str, Any] = {}


def saliency_map(path: str | Path) -> Tuple[List[float], int, int]:
    """Saliency over the visible 16:9 crop of an image, GW×GH, normalised to mean 1. Also returns the source size."""
    m = maps(path)
    return m["sal"], m["w"], m["h"]


def maps(path: str | Path) -> Dict[str, Any]:
    """All analysis maps for an image (memoised per path+mtime): sal (mean 1), detail (mean 1), halo (0..1)."""
    p = Path(path)
    key = f"{p.resolve()}:{p.stat().st_mtime}"
    if key not in _MAPS:
        if len(_MAPS) > 16:
            _MAPS.clear()
        _MAPS[key] = _compute_maps(p)
    return _MAPS[key]


def _compute_maps(path: Path) -> Dict[str, Any]:
    from PIL import Image, ImageFilter  # Pillow is already used by stills/golden

    im = Image.open(path)
    im.load()
    W, H = im.size
    x0, y0, cw, ch = _cover_crop(W, H)
    im = im.convert("RGB").crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((GW, GH), Image.BILINEAR)
    sm = im.filter(ImageFilter.GaussianBlur(1.2))
    px = list(sm.get_flattened_data()) if hasattr(sm, "get_flattened_data") else list(sm.getdata())
    n = GW * GH
    # perceptual-ish opponent space: L, red-green, yellow-blue (0..1)
    L, A, B = [0.0] * n, [0.0] * n, [0.0] * n
    for i, (r, g, b) in enumerate(px):
        r, g, b = r / 255, g / 255, b / 255
        L[i] = 0.299 * r + 0.587 * g + 0.114 * b
        A[i] = r - g
        B[i] = 0.5 * (r + g) - b
    mL, mA, mB = sum(L) / n, sum(A) / n, sum(B) / n
    # distinctness: chroma counts more than lightness (bright lamps in dark paintings shouldn't dominate)
    dist = [math.sqrt(0.45 * (L[i] - mL) ** 2 + (A[i] - mA) ** 2 + (B[i] - mB) ** 2) for i in range(n)]
    # local detail: gradient magnitude, blurred into "busy-ness"
    grad = [0.0] * n
    for y in range(1, GH - 1):
        for x in range(1, GW - 1):
            i = y * GW + x
            gx = L[i + 1] - L[i - 1]
            gy = L[i + GW] - L[i - GW]
            grad[i] = math.hypot(gx, gy)
    detail = _box_blur(grad, GW, GH, 4)
    mdist = sum(dist) / n or 1e-6
    mdet = sum(detail) / n or 1e-6
    # light sources (flames, candles, lamps, sun, lit windows): bright AND brighter than their surroundings, plus the
    # warm glow around them. They are the #1 false subject in dark paintings, so they and their halo are suppressed.
    loc = _box_blur(L, GW, GH, 10)
    emis = [1.0 if (L[i] > 0.5 and L[i] - loc[i] > 0.1) or (L[i] > 0.62 and A[i] > 0.08 and B[i] > 0.22) else 0.0 for i in range(n)]
    halo = _box_blur(_box_blur(emis, GW, GH, 5), GW, GH, 4)
    sal = [0.0] * n
    for y in range(GH):
        for x in range(GW):
            i = y * GW + x
            s = (0.5 + dist[i] / mdist) * (0.35 + detail[i] / mdet)
            s *= 1.0 / (1.0 + 14.0 * halo[i] + 6.0 * emis[i])
            # centre prior (mild) + border falloff (subjects are rarely glued to the edge)
            cx, cy = (x + 0.5) / GW - 0.5, (y + 0.5) / GH - 0.5
            s *= 1.0 - 0.55 * (cx * cx / 0.25 + cy * cy / 0.25) * 0.5
            ex = min(x, GW - 1 - x) / GW
            ey = min(y, GH - 1 - y) / GH
            if ex < 0.05 or ey < 0.06:
                s *= 0.55
            sal[i] = max(0.0, s)
    sal = _box_blur(sal, GW, GH, 2)
    m = sum(sal) / n or 1e-6
    return {"sal": [v / m for v in sal], "detail": [v / mdet for v in detail], "halo": [min(1.0, v * 2.5) for v in halo],
            "w": W, "h": H}


def _integral(sal: List[float]) -> List[List[float]]:
    I = [[0.0] * (GW + 1) for _ in range(GH + 1)]
    for y in range(GH):
        row = 0.0
        for x in range(GW):
            row += sal[y * GW + x]
            I[y + 1][x + 1] = I[y][x + 1] + row
    return I


def _box_mean(I: List[List[float]], x0: int, y0: int, x1: int, y1: int) -> float:
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(GW, x1), min(GH, y1)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    return (I[y1][x1] - I[y0][x1] - I[y1][x0] + I[y0][x0]) / ((x1 - x0) * (y1 - y0))


def analyse(path: str | Path) -> Dict[str, Any]:
    """{x, y, r, contrast, clear, w, h}: subject centre in % of the frame, radius in frame px at 1× (1920×1080)."""
    sal, W, H = saliency_map(path)
    I = _integral(sal)
    best = None
    # candidate radii (grid cells); score favours dense regions, with a small bonus for size so the ring fits the
    # whole object instead of its single sharpest pixel
    for rr in (12, 16, 21):
        step = max(2, rr // 3)
        for cy in range(rr // 2 + 3, GH - rr // 2 - 3, step):
            for cx in range(rr // 2 + 4, GW - rr // 2 - 4, step):
                # ellipse ≈ box of half-size rr*1.18 × rr (the ring is drawn 1.18× wider than tall)
                inner = _box_mean(I, cx - int(rr * 1.18), cy - rr, cx + int(rr * 1.18) + 1, cy + rr + 1)
                ring = _box_mean(I, cx - int(rr * 2.0), cy - int(rr * 1.7), cx + int(rr * 2.0) + 1, cy + int(rr * 1.7) + 1)
                score = inner * (1.0 + 0.05 * rr) + 0.6 * (inner - ring)
                if best is None or score > best[0]:
                    best = (score, cx, cy, rr, inner)
    _, cx, cy, rr, inner = best
    contrast = inner / 1.0  # saliency is normalised to mean 1
    return {
        "x": round((cx + 0.5) / GW * 100, 1), "y": round((cy + 0.5) / GH * 100, 1),
        "r": int(round(rr / GH * 1080 * 1.05)), "contrast": round(contrast, 3), "clear": contrast >= CLEAR,
        "w": W, "h": H, "v": VERSION,
    }


def region_stats(path: str | Path, x_pct: float, y_pct: float, r_px: float = 150) -> Dict[str, float]:
    """What a ring at a FRAME position circles: mean saliency, detail (both frame-normalised) and light-halo share."""
    m = maps(path)
    cx, cy = x_pct / 100 * GW, y_pct / 100 * GH
    rr = max(3.0, r_px / 1080 * GH)
    acc = {"sal": 0.0, "detail": 0.0, "halo": 0.0}
    n = 0
    for yy in range(int(cy - rr), int(cy + rr) + 1):
        for xx in range(int(cx - rr * 1.18), int(cx + rr * 1.18) + 1):
            if 0 <= xx < GW and 0 <= yy < GH and ((xx - cx) / (rr * 1.18)) ** 2 + ((yy - cy) / rr) ** 2 <= 1:
                i = yy * GW + xx
                for k in acc:
                    acc[k] += m[k][i]
                n += 1
    out = {k: round(v / max(1, n), 3) for k, v in acc.items()}
    out["fill"] = round((out["sal"] + out["detail"]) / 2, 3)
    return out


def local_saliency(path: str | Path, x_pct: float, y_pct: float, r_px: float = 150) -> float:
    return region_stats(path, x_pct, y_pct, r_px)["sal"]


# ------------------------------------------------------------------ cache
class FocusCache:
    def __init__(self, pdir: Path):
        self.path = Path(pdir) / ".khordegir-cache" / "focus.json"
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - missing/corrupt cache = empty
            self.data = {}
        self.dirty = False

    def _key(self, p: Path) -> str:
        st = p.stat()
        return f"{p.name}:{st.st_size}:{int(st.st_mtime)}:v{VERSION}"

    def get(self, p: Path, kind: str = "subject", extra: str = "", fn=None) -> Any:
        k = self._key(p) + (f":{kind}:{extra}" if kind != "subject" else "")
        if k not in self.data:
            self.data[k] = fn() if fn else analyse(p)
            self.dirty = True
        return self.data[k]

    def save(self) -> None:
        if not self.dirty:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.data, indent=0, sort_keys=True), encoding="utf-8")
        except OSError:
            pass


# ------------------------------------------------------------------ policy for one zoom_to_detail beat
def _num(v: Any) -> Optional[float]:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def resolve_callout(slide: Dict[str, Any], img_path: Optional[Path], cache: Optional[FocusCache] = None) -> Dict[str, Any]:
    """Decide where the callout ring goes. Returns {x, y, r, ring, reason} in FRAME % / px, or {} when the image
    can't be analysed (the template then keeps its old behaviour).

    * focus_lock: true      → the typed coordinates, exactly (mapped from image % to frame %)
    * focus: auto / missing → the detected subject (ring sized to it); no clear subject → push-in, no ring
    * typed focus           → kept when it sits on something (local saliency high enough), else moved to the
                              subject; with no clear subject the ring is dropped (gentle push-in only)
    """
    if img_path is None or not Path(img_path).is_file():
        return {}
    try:
        from PIL import Image  # noqa: F401
    except Exception:  # noqa: BLE001 - Pillow missing: keep old behaviour
        return {}
    cache = cache or FocusCache(Path(img_path).parent)
    try:
        sub = cache.get(Path(img_path))
    except Exception:  # noqa: BLE001 - unreadable image
        return {}
    f = slide.get("focus")
    auto = f is None or (isinstance(f, str) and f.strip().lower() in ("", "auto"))
    fx = fy = None
    if isinstance(f, dict):
        fx, fy = _num(f.get("x")), _num(f.get("y"))
    if fx is None and slide.get("focus_x") is not None:
        fx, fy = _num(slide.get("focus_x")), _num(slide.get("focus_y", 50))
        auto = False
    if not auto and (fx is None or fy is None):
        auto = True
    W, H = int(sub["w"]), int(sub["h"])
    user_r = _num(slide.get("radius"))
    subject = {"x": sub["x"], "y": sub["y"], "r": int(max(110, min(300, user_r or sub["r"]))), "ring": True}
    if not auto:
        tx, ty = image_to_frame(W, H, fx, fy)
        tx, ty = max(3.0, min(97.0, tx)), max(3.0, min(97.0, ty))
        r_px = user_r or 150
        if slide.get("focus_lock"):
            return {"x": round(tx, 2), "y": round(ty, 2), "r": int(r_px), "ring": True, "reason": "locked"}
        st = cache.get(Path(img_path), "region", f"{tx:.1f},{ty:.1f},{r_px:.0f}", lambda: region_stats(img_path, tx, ty, r_px))
        if st["fill"] >= EMPTY:
            return {"x": round(tx, 2), "y": round(ty, 2), "r": int(r_px), "ring": True, "reason": "typed focus, on something", "fill": st["fill"]}
        if sub["clear"]:
            return dict(subject, reason="typed focus circled an empty area → moved to the detected subject", fill=st["fill"],
                        typed=[round(tx, 1), round(ty, 1)])
        return {"x": round(tx, 2), "y": round(ty, 2), "r": int(r_px), "ring": False, "fill": st["fill"],
                "reason": "typed focus circled an empty area and no clear subject → push-in, no ring"}
    if sub["clear"]:
        return dict(subject, reason="auto: detected subject")
    return {"x": sub["x"], "y": sub["y"], "r": int(user_r or 150), "ring": False, "reason": "auto: no clear subject → push-in, no ring"}
