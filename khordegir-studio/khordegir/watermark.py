"""Logo watermark for finished videos (``khordegir finish`` / Studio → Export → Finish … → MP4).

The logo sits in the bottom-right corner, semi-transparent, burned in once at export time — never into the raw takes,
so a take can be finished again with another logo or none. Settings live with the other studio preferences
(``<project>/studio-prefs.json``, Preferences → Logo):

    logo         on/off                                    (default on)
    logoFile     custom logo, relative to the project      (default: the bundled Mazda Podcast logo)
    logoOpacity  0 … 1                                     (default 0.35)
    logoSize     logo width, % of the video width          (default 12)
    logoMargin   gap to the edges, % of width               (default 2.5)
    logoPos      corner: br | bl | tr | tl                 (default br = bottom-right)

ffmpeg: ``[logo]format=rgba,scale=W:-1,colorchannelmixer=aa=OPACITY[wm];[video][wm]overlay=W-w-M:H-h-M``. The logo is
a single still image; overlay repeats its last frame, so it stays on screen for the whole video.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from .project import PKG_DIR

LOGO_DIR = PKG_DIR / "assets" / "logos"
DEFAULT_LOGO = LOGO_DIR / "mazda-media-512.png"  # the Mazda Podcast crest (English Convey logo kept for old videos)
LOGO_EXTS = (".png", ".webp", ".jpg", ".jpeg")
DEFAULTS: Dict[str, Any] = {"logo": True, "logoFile": "", "logoOpacity": 0.35, "logoSize": 12.0, "logoMargin": 2.5, "logoPos": "br"}
POSITIONS = {"br": "bottom-right", "bl": "bottom-left", "tr": "top-right", "tl": "top-left"}


def _pos(v: Any) -> str:
    v = str(v or "").strip().lower()
    return v if v in POSITIONS else "br"


def _num(v: Any, default: float, lo: float, hi: float) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return default if x != x else max(lo, min(hi, x))  # NaN -> default


def make(file: str | Path | None = None, opacity: Any = None, size: Any = None, margin: Any = None,
         position: Any = None) -> Dict[str, Any]:
    """A normalised watermark spec: {file, opacity 0-1, size 1-50 (% of width), margin 0-20 (% of width), position}."""
    f = Path(file).expanduser() if file and str(file) != "default" else DEFAULT_LOGO
    if not f.is_file():
        raise FileNotFoundError(f"logo not found: {f}")
    return {"file": str(f.resolve()), "opacity": round(_num(opacity, DEFAULTS["logoOpacity"], 0.0, 1.0), 3),
            "size": round(_num(size, DEFAULTS["logoSize"], 1.0, 50.0), 2), "margin": round(_num(margin, DEFAULTS["logoMargin"], 0.0, 20.0), 2),
            "position": _pos(position)}


def custom_logo(prefs: Dict[str, Any], project_dir: str | Path) -> Optional[Path]:
    """The project's own logo file from the prefs (``logoFile``, inside the project), or None for the bundled one."""
    name = str((prefs or {}).get("logoFile") or "").strip()
    if not name:
        return None
    if Path(name).expanduser().is_absolute():  # an export profile's own logo (kept in the user's config folder)
        f = Path(name).expanduser()
        if not f.is_file():
            raise FileNotFoundError(f"logo not found: {f} (Export → Profile → Logo)")
        return f
    root = Path(project_dir).resolve()
    f = (root / name).resolve()
    try:
        f.relative_to(root)
    except ValueError:
        return None
    return f if f.is_file() and f.suffix.lower() in LOGO_EXTS else None


def from_prefs(prefs: Dict[str, Any], project_dir: str | Path) -> Optional[Dict[str, Any]]:
    """Watermark spec from the studio prefs, or None when the logo is switched off (missing keys = defaults)."""
    p = dict(DEFAULTS, **(prefs or {}))
    if not p.get("logo"):
        return None
    return make(custom_logo(p, project_dir), p.get("logoOpacity"), p.get("logoSize"), p.get("logoMargin"), p.get("logoPos"))


def cli_args(wm: Optional[Dict[str, Any]]) -> List[str]:
    """``khordegir finish`` options that reproduce ``wm`` (empty = no logo)."""
    if not wm:
        return []
    return ["--logo", wm["file"], "--logo-opacity", str(wm["opacity"]), "--logo-size", str(wm["size"]), "--logo-margin", str(wm["margin"]),
            "--logo-position", _pos(wm.get("position"))]


def geometry(wm: Dict[str, Any], width: int) -> Dict[str, int]:
    """Logo width and edge margin in pixels for a video ``width`` px wide (logo width even, at least 2 px)."""
    w = max(2, int(round(width * wm["size"] / 100 / 2)) * 2)
    return {"w": w, "m": int(round(width * wm["margin"] / 100))}


def overlay_filter(src: str, logo_input: int, out: str, wm: Dict[str, Any], width: int = 1920) -> str:
    """filter_complex fragment: ``src`` (e.g. ``[0:v:0]`` or ``[v]``) + logo input ``logo_input`` -> ``out`` (yuv420p)."""
    g = geometry(wm, width)
    pos = _pos(wm.get("position"))
    x = f"{g['m']}" if pos[1] == "l" else f"W-w-{g['m']}"
    y = f"{g['m']}" if pos[0] == "t" else f"H-h-{g['m']}"
    return (f"[{logo_input}:v]format=rgba,scale={g['w']}:-1:flags=lanczos,colorchannelmixer=aa={wm['opacity']:.3f}[wmlogo];"
            f"{src}[wmlogo]overlay={x}:{y}:format=auto,format=yuv420p{out}")


def video_width(path: str | Path, default: int = 1920) -> int:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return default
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "default=nw=1:nk=1", str(path)],
                       capture_output=True, text=True)
    try:
        return int(r.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        return default
