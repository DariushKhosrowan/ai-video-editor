"""Presenter Studio — looks, layouts, per-beat timeline and framing (docs/PRESENTER-STUDIO-PLAN.md).

The owner records himself in front of a plain white wall; this module decides *where and how* he appears in each part
of the video. The live engine (``live_ui/presenter/*.js``) and the export compositor (``presenter_composite.py``) both
read the same looks file (``assets/presenter/presets.json``) and the same rules, mirrored in
``live_ui/presenter/presenter-core.js`` (a test keeps both in step).

video.yaml keys (project level = default, per beat = from this beat on, until a beat changes it again):

* ``presenter``: ``off`` | ``corner`` | ``side`` | ``full`` (the old ``visible`` / ``hidden`` keep working: hidden = off)
* ``presenter_look``: a preset id or name — ``calm-study``, ``library-window``, ``modern-studio``, ``slide``,
  ``corner-bubble`` ("Calm study", "In front of the slide" … work too)
* ``presenter_bg``: ``stage`` | ``stage-blur`` | ``set:<id>`` | ``image:<file>`` | ``video:<file>`` | ``color:#hex`` | ``none``
* ``presenter_pos``: ``left`` | ``right`` | ``center`` (full / side) · ``tl`` | ``tr`` | ``bl`` | ``br`` (corner)
* ``presenter_size``: corner bubble size, 0.14–0.40 of the frame width
* ``presenter_capture`` (project level): how the owner is filmed — ``white-wall`` (a plain white wall, the default
  keying), ``dark-room`` (no wall: lit by one lamp in a dim room; the person model + the lamp light remove the room) or
  ``auto`` (the Studio tells them apart from the picture). The Camera panel's Mode overrides it live.
* ``presenter_bg: room`` keeps the natural dark room behind him (darkened / blurred, Camera panel → Room) instead of a set

A hotkey switch while recording (Studio Alt+1…5) holds until a later beat that sets its own presenter keys.
"""
from __future__ import annotations

import copy
import json
import math
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .project import PKG_DIR

PRESETS_FILE = PKG_DIR / "assets" / "presenter" / "presets.json"
SETS_DIR = PKG_DIR / "assets" / "presenter" / "sets"

LAYOUTS = ("off", "corner", "side", "full")
_LAYOUT_WORDS = {
    "off": "off", "hidden": "off", "hide": "off", "none": "off", "no": "off", "false": "off", "voice": "off",
    "voice-only": "off", "مخفی": "off", "پنهان": "off",
    "corner": "corner", "pip": "corner", "bubble": "corner", "picture-in-picture": "corner", "corner-bubble": "corner",
    "side": "side", "side-presenter": "side", "split": "side",
    "full": "full", "front": "full", "in-front": "full", "fullscreen": "full", "full-screen": "full", "presenter": "full",
}
BG_KINDS = ("stage", "stage-blur", "set", "image", "video", "color", "none")
FULL_POS = ("left", "right", "center")
CORNER_POS = ("tl", "tr", "bl", "br")
TRANSITION_S = {"normal": 0.6, "calm": 1.6}


# ---------------------------------------------------------------------------------------------------- looks
@lru_cache(maxsize=1)
def _presets_doc() -> Dict[str, Any]:
    return json.loads(PRESETS_FILE.read_text(encoding="utf-8"))


def presets() -> List[Dict[str, Any]]:
    return [copy.deepcopy(p) for p in _presets_doc()["presets"]]


def preset_ids() -> List[str]:
    return [p["id"] for p in _presets_doc()["presets"]]


def _slug(v: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(v or "").strip().lower()).strip("-")


def find_preset(v: Any) -> Optional[Dict[str, Any]]:
    """A look by id or by its name ("Calm study", "calm_study", "In front of the slide")."""
    k = _slug(v)
    if not k:
        return None
    aliases = {"dark-studio-warm-lamp": "dark-studio-warm", "warm-lamp": "dark-studio-warm", "dark-warm": "dark-studio-warm",
               "warm-studio": "dark-studio-warm", "dark-cool": "dark-studio-cool", "cool-studio": "dark-studio-cool",
               "studio-dark": "dark-studio", "dark-room": "dark-studio", "darkstudio": "dark-studio",
               "dark": "black", "noir": "black", "grey": "neutral", "gray": "neutral", "paper": "neutral",
               "charcoal": "neutral", "backdrop": "neutral", "study": "calm-study", "candle": "calm-study", "scriptorium": "calm-study", "library": "library-window",
               "window": "library-window", "studio": "modern-studio", "modern": "modern-studio",
               "in-front-of-the-slide": "slide", "stage": "slide", "slide-behind": "slide", "bubble": "corner-bubble",
               "corner": "corner-bubble", "blur-background": "blur-room", "background-blur": "blur-room", "meet": "blur-room",
               "real-room": "blur-room", "my-room": "blur-room", "dim-blur": "dim-room", "dim-and-blur": "dim-room",
               "dim": "dim-room", "background-dimmer": "dim-room", "dimmer": "dim-room"}
    k = aliases.get(k, k)
    for p in _presets_doc()["presets"]:
        if k in (p["id"], _slug(p["name"])):
            return copy.deepcopy(p)
    return None


def _merge(a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def resolve_look(look: Any) -> Dict[str, Any]:
    """The full parameter set of a look: the file's defaults with the preset on top (unknown → corner bubble)."""
    doc = _presets_doc()
    p = find_preset(look) or find_preset(doc["channelDefaults"]["default"])
    return _merge(doc["defaults"], p)


def default_look(data: Optional[Dict[str, Any]] = None) -> str:
    data = data or {}
    if data.get("presenter_look") and find_preset(data["presenter_look"]):
        return find_preset(data["presenter_look"])["id"]
    calm = str(data.get("edit_style") or "").strip().lower() == "calm"
    return _presets_doc()["channelDefaults"]["calm" if calm else "default"]


# ---------------------------------------------------------------------------------------------------- parsing
def normalize_layout(v: Any) -> Optional[str]:
    """off | corner | side | full, or None when the value does not name a layout (e.g. ``visible``)."""
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return None if v else "off"
    if isinstance(v, dict):
        return normalize_layout(v.get("layout") or v.get("mode"))
    return _LAYOUT_WORDS.get(_slug(v)) or _LAYOUT_WORDS.get(str(v).strip().lower())


def parse_bg(v: Any) -> Optional[Dict[str, str]]:
    """``stage-blur`` → {kind: stage-blur} · ``set:calm-study`` → {kind: set, ref: calm-study} · ``#223344`` → color."""
    if v is None or v == "":
        return None
    s = str(v).strip()
    low = s.lower()
    if low in ("stage", "slide"):
        return {"kind": "stage"}
    if low in ("stage-blur", "blur", "slide-blur", "blurred-stage", "stage_blur"):
        return {"kind": "stage-blur"}
    if low in ("none", "off", "transparent"):
        return {"kind": "none"}
    ds = _slug(s)
    # his real room behind him (the person-model matte): blurred, or blurred + dimmed + desaturated
    if ds in ("room-blur", "room", "blur-room", "blur-background", "background-blur", "real-room", "my-room"):
        return {"kind": "room", "ref": "blur"}
    if ds in ("room-dim", "dim-room", "dim-blur", "dim-and-blur", "background-dimmer", "dimmer"):
        return {"kind": "room", "ref": "dim"}
    if ds in ("natural-room", "keep-room", "camera-room", "room-natural"):  # dark-room capture: his own room, dimmed
        return {"kind": "room", "ref": "dim"}
    if ds in ("dark-studio", "studio-dark", "dark-room", "darkstudio"):  # the photographic dark rooms
        return {"kind": "set", "ref": "dark-studio"}
    if ds in ("dark-studio-warm", "dark-studio-warm-lamp", "warm-lamp", "dark-warm", "warm-studio"):
        return {"kind": "set", "ref": "dark-studio-warm"}
    if ds in ("dark-studio-cool", "dark-cool", "cool-studio"):
        return {"kind": "set", "ref": "dark-studio-cool"}
    if low in ("black", "neutral", "grey", "gray", "charcoal", "paper", "backdrop"):  # the simple, natural backdrops
        return {"kind": "set", "ref": "black" if low == "black" else "neutral"}
    if re.fullmatch(r"#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?", s):
        return {"kind": "color", "ref": s}
    m = re.match(r"(set|image|video|color|img|clip|loop|room)\s*:\s*(.+)$", s, re.I)
    if m and m.group(1).lower() == "room":
        return {"kind": "room", "ref": "dim" if m.group(2).strip().lower().startswith("dim") else "blur"}
    if m:
        kind = {"img": "image", "clip": "video", "loop": "video"}.get(m.group(1).lower(), m.group(1).lower())
        return {"kind": kind, "ref": m.group(2).strip()}
    if (SETS_DIR / _slug(s)).is_dir() or _slug(s) in ("calm-study", "library-window", "modern-studio", "black", "neutral", "dark-studio", "dark-studio-warm", "dark-studio-cool"):
        return {"kind": "set", "ref": _slug(s)}
    if re.search(r"\.(mp4|webm|mov|mkv)$", low):
        return {"kind": "video", "ref": s}
    if re.search(r"\.(png|jpe?g|webp|avif)$", low):
        return {"kind": "image", "ref": s}
    return None


def bg_string(bg: Optional[Dict[str, str]]) -> str:
    if not bg:
        return ""
    if bg["kind"] == "color":
        return bg.get("ref") or ""
    return bg["kind"] + (":" + bg["ref"] if bg.get("ref") else "")


def normalize_pos(v: Any, layout: str) -> Optional[str]:
    if v is None or v == "":
        return None
    k = _slug(v)
    k = {"top-left": "tl", "top-right": "tr", "bottom-left": "bl", "bottom-right": "br", "l": "left", "r": "right",
         "middle": "center", "centre": "center", "c": "center"}.get(k, k)
    if layout == "corner":
        return k if k in CORNER_POS else {"left": "bl", "right": "br"}.get(k)
    if k in FULL_POS:
        return k
    return {"tl": "left", "bl": "left", "tr": "right", "br": "right"}.get(k)


def beat_spec(raw: Dict[str, Any]) -> Dict[str, Any]:
    """The presenter keys a beat (or the project) sets explicitly — nothing filled in."""
    out: Dict[str, Any] = {}
    if not isinstance(raw, dict):
        return out
    lay = normalize_layout(raw.get("presenter"))
    if raw.get("presenter_layout") is not None:
        lay = normalize_layout(raw.get("presenter_layout")) or lay
    look = find_preset(raw.get("presenter_look")) if raw.get("presenter_look") else None
    if look:
        out["look"] = look["id"]
    if lay:
        out["layout"] = lay
    bg = parse_bg(raw.get("presenter_bg"))
    if bg:
        out["bg"] = bg_string(bg)
    pos = normalize_pos(raw.get("presenter_pos"), lay or (look or {}).get("layout") or "full")
    if pos:
        out["pos"] = pos
    if raw.get("presenter_size") not in (None, ""):
        try:
            out["size"] = max(0.14, min(0.40, float(raw["presenter_size"])))
        except (TypeError, ValueError):
            pass
    return out


def apply_spec(state: Dict[str, Any], spec: Dict[str, Any]) -> Dict[str, Any]:
    """Apply a beat's / a hotkey's explicit keys to the current presenter state. A new look brings its own layout,
    background and position unless the same spec names them too."""
    st = dict(state)
    if spec.get("look"):
        p = find_preset(spec["look"]) or {}
        st.update(look=p.get("id", spec["look"]), layout=p.get("layout", st.get("layout", "corner")),
                  bg=p.get("bg", "none"), pos=p.get("pos"), size=p.get("size", st.get("size", 0.24)))
    for k in ("layout", "bg", "pos", "size"):
        if spec.get(k) is not None:
            st[k] = spec[k]
    # going full screen from a look with no backdrop of its own (the corner bubble): the Neutral backdrop by default
    if st.get("layout") == "full" and not spec.get("bg") and st.get("bg") in (None, "", "none"):
        cd = _presets_doc()["channelDefaults"]
        st["bg"] = str(cd["fullBg"]) if cd.get("fullBg") else "set:" + str(cd.get("full", "dark-studio"))
    if st.get("layout") == "corner" and st.get("pos") not in CORNER_POS:
        st["pos"] = "br"
    if st.get("layout") in ("full", "side") and st.get("pos") not in FULL_POS:
        st["pos"] = "right"
    return st


def initial_state(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    data = data or {}
    look = default_look(data)
    st = apply_spec({"layout": "corner", "size": 0.24}, {"look": look})
    st = apply_spec(st, {k: v for k, v in beat_spec(data).items() if k != "look"})
    if normalize_layout(data.get("presenter")) is None and str(data.get("presenter") or "").strip().lower() in ("", "visible", "show", "on"):
        pass
    return st


CAPTURE_MODES = ("white-wall", "dark-room", "auto")
_CAPTURE_WORDS = {"white-wall": "white-wall", "wall": "white-wall", "white": "white-wall", "whitewall": "white-wall",
                  "dark-room": "dark-room", "dark": "dark-room", "lamp": "dark-room", "dark-room-lamp": "dark-room",
                  "dark-room-and-lamp": "dark-room", "no-wall": "dark-room", "darkroom": "dark-room", "auto": "auto",
                  "auto-detect": "auto", "detect": "auto", "automatic": "auto"}


def capture_mode(data: Optional[Dict[str, Any]], default: str = "") -> str:
    """video.yaml ``presenter_capture`` → ``white-wall`` | ``dark-room`` | ``auto`` ("" when not set)."""
    v = _slug((data or {}).get("presenter_capture") if isinstance(data, dict) else data)
    return _CAPTURE_WORDS.get(v, default)


def is_calm(data: Optional[Dict[str, Any]]) -> bool:
    return str((data or {}).get("edit_style") or "").strip().lower() == "calm"


def transition_seconds(data: Optional[Dict[str, Any]] = None, edit_style: Optional[str] = None) -> float:
    calm = (edit_style or "").strip().lower() == "calm" or is_calm(data)
    return TRANSITION_S["calm" if calm else "normal"]


# ---------------------------------------------------------------------------------------------------- timeline
def timeline(data: Dict[str, Any], beat_events: Sequence[Dict[str, Any]], overrides: Sequence[Dict[str, Any]] = (),
             duration: Optional[float] = None) -> List[Dict[str, Any]]:
    """The presenter state over a take: ``[{t0, t1, beat, look, layout, bg, pos, size, transition}]``.

    ``data`` is the raw video.yaml dict (project defaults + ``slides``), ``beat_events`` the take's beat sidecar events
    (``{t, beat, blank}``), ``overrides`` the hotkey switches recorded by the Studio (``{t, look?, layout?, bg?, pos?}``).
    A beat's explicit keys apply when it starts; a hotkey switch applies from its time; blank beats are ``off``."""
    slides = [s for s in (data.get("slides") or []) if isinstance(s, dict)]
    specs = [beat_spec(s) for s in slides]
    trans = transition_seconds(data)
    ev: List[Tuple[float, int, str, Dict[str, Any]]] = []
    for e in beat_events or []:
        if isinstance(e, dict):
            ev.append((float(e.get("t") or 0.0), 0, "beat", e))
    for o in overrides or []:
        if isinstance(o, dict):
            ev.append((float(o.get("t") or 0.0), 1, "override", o))
    ev.sort(key=lambda x: (x[0], x[1]))
    st = initial_state(data)
    st_beat = 1
    segs: List[Dict[str, Any]] = []
    blank = False

    def push(t: float) -> None:
        cur = dict(st, layout="off" if blank else st["layout"], beat=st_beat, t0=round(t, 3), transition=trans)
        if segs and abs(segs[-1]["t0"] - cur["t0"]) < 1e-6:
            segs[-1] = cur
        elif not segs or any(segs[-1].get(k) != cur.get(k) for k in ("look", "layout", "bg", "pos", "size")):
            segs.append(cur)
        else:
            segs[-1]["beat"] = st_beat

    if not ev or ev[0][0] > 0:
        spec0 = specs[0] if specs else {}
        st = apply_spec(st, spec0)
        push(0.0)
    for t, _, kind, e in ev:
        if kind == "beat":
            n = int(e.get("beat") or 1)
            blank = bool(e.get("blank"))
            if n != st_beat or not segs:
                # every beat between the last one and this one applies its keys in order (a jump of several beats)
                rng = range(st_beat + 1, n + 1) if n > st_beat else [n]
                for b in rng:
                    if 1 <= b <= len(specs):
                        st = apply_spec(st, specs[b - 1])
                st_beat = n
        else:
            spec = {k: e[k] for k in ("look", "layout", "bg", "pos", "size") if e.get(k) is not None}
            if spec.get("layout"):
                spec["layout"] = normalize_layout(spec["layout"]) or st["layout"]
            st = apply_spec(st, spec)
        push(t)
    for i, s in enumerate(segs):
        s["t1"] = round(segs[i + 1]["t0"], 3) if i + 1 < len(segs) else (round(float(duration), 3) if duration else None)
    return segs


def state_at(segs: Sequence[Dict[str, Any]], t: float) -> Dict[str, Any]:
    cur = segs[0] if segs else {"layout": "off"}
    for s in segs:
        if s["t0"] <= t + 1e-9:
            cur = s
        else:
            break
    return cur


# ---------------------------------------------------------------------------------------------------- framing
W, H = 1920, 1080


def side_panel(pos: str, frac: float = 0.38) -> Tuple[float, float, float, float]:
    """(x, y, w, h) of the presenter's panel in ``side`` (the stage shrinks into the rest)."""
    pw = W * frac
    return ((W - pw) if pos != "left" else 0.0, 0.0, pw, float(H))


def stage_rect(layout: str, pos: str, frac: float = 0.38) -> Tuple[float, float, float, float]:
    """Where the stage (slides) sits: full frame except in ``side``, where it is scaled into the other 62 %."""
    if layout != "side":
        return (0.0, 0.0, float(W), float(H))
    sw = W * (1 - frac) - 48
    sh = sw * 9 / 16
    x = 24.0 if pos != "left" else W * frac + 24.0
    return (x, (H - sh) / 2, sw, sh)


def corner_box(pos: str, size: float) -> Tuple[float, float, float, float]:
    w = W * size
    h = w * 1.0  # a cutout bubble is roughly square around head + shoulders
    m = 36.0
    x = W - w - m if pos in ("tr", "br") else m
    y = H - h if pos in ("bl", "br") else m  # bottom corners sit on the frame edge (shoulders run off it)
    return (x, y, w, h)


# ---------------------------------------------------------------------------------------------------- camera crop
# Same maths as presenter-core.js (normalizeCrop / cameraWindow / cropSource / cropPlacement); tests check both agree.
CROP_PRESETS: Dict[str, Dict[str, float]] = {"wide": {"zoom": 1.0, "cx": 0.5, "cy": 0.5},
                                             "medium": {"zoom": 1.35, "cx": 0.5, "cy": 0.45},
                                             "tight": {"zoom": 1.9, "cx": 0.5, "cy": 0.4}}
ZOOM_MIN, ZOOM_MAX = 1.0, 4.0


def _num(v: Any) -> Optional[float]:
    try:
        if v is None or v == "" or isinstance(v, bool):
            return None
        f = float(v)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def normalize_crop(c: Any) -> Dict[str, Any]:
    """{preset: wide|medium|tight|custom, zoom 1…4, cx, cy 0…1}; a preset name alone works too; nothing = Wide."""
    if isinstance(c, str):
        c = {"preset": c}
    c = c if isinstance(c, dict) else {}
    pk = _slug(c.get("preset"))
    base = CROP_PRESETS.get(pk, CROP_PRESETS["wide"])
    z = _num(c.get("zoom"))
    zoom = max(ZOOM_MIN, min(ZOOM_MAX, z)) if z is not None else base["zoom"]
    def c01(k: str) -> float:
        v = _num(c.get(k))
        return max(0.0, min(1.0, v)) if v is not None else base[k]
    custom = any(c.get(k) is not None for k in ("zoom", "cx", "cy"))
    return {"preset": pk if pk in CROP_PRESETS else ("custom" if custom else "wide"), "zoom": zoom, "cx": c01("cx"), "cy": c01("cy")}


def camera_window(state: Optional[Dict[str, Any]]) -> Tuple[float, float, float, float]:
    """The window the camera picture fills for a layout (x, y, w, h) in the 1920×1080 frame."""
    state = state or {}
    lay, pos = state.get("layout") or "full", state.get("pos")
    if lay == "corner":
        p = pos if pos in CORNER_POS else "br"
        b = corner_box(p, float(state.get("size") or 0.24))
        return (b[0], H - b[3] - 36.0, b[2], b[3]) if p in ("bl", "br") else b
    if lay == "side":
        return side_panel(pos if pos in FULL_POS else "right")
    return (0.0, 0.0, float(W), float(H))


def window_radius(state: Optional[Dict[str, Any]]) -> float:
    return float(round(camera_window(state)[2] * 0.14)) if (state or {}).get("layout") == "corner" else 0.0


def crop_source(crop: Any, cam_w: float, cam_h: float, win_aspect: float) -> Dict[str, float]:
    """The crop's source rectangle in camera pixels (window aspect; zoom 1 = the largest such rectangle)."""
    c = normalize_crop(crop)
    cam_w, cam_h, win_aspect = float(cam_w or 1280), float(cam_h or 720), float(win_aspect or 16 / 9)
    bw, bh = cam_w, cam_w / win_aspect
    if bh > cam_h:
        bh, bw = cam_h, cam_h * win_aspect
    w, h = bw / c["zoom"], bh / c["zoom"]
    x = max(0.0, min(cam_w - w, c["cx"] * cam_w - w / 2))
    y = max(0.0, min(cam_h - h, c["cy"] * cam_h - h / 2))
    return {"x": x, "y": y, "w": w, "h": h}


def crop_placement(crop: Any, cam_w: float, cam_h: float, win: Optional[Sequence[float]] = None) -> Dict[str, float]:
    """Where the whole camera picture goes so the crop's source rectangle fills the window exactly."""
    win = tuple(win) if win else (0.0, 0.0, float(W), float(H))
    cam_w, cam_h = float(cam_w or 1280), float(cam_h or 720)
    s = crop_source(crop, cam_w, cam_h, win[2] / win[3])
    k = win[2] / s["w"]
    return {"x": win[0] - s["x"] * k, "y": win[1] - s["y"] * k, "w": cam_w * k, "h": cam_h * k}


def zoom_placement(rect: Dict[str, float], win: Sequence[float], z: float, dx: float = 0.0, dy: float = 0.0) -> Dict[str, float]:
    """presenter-core.js zoomPlacement: zoomed by z about the window's centre, shifted, kept covering the window."""
    z = max(1.0, float(z or 1))
    cx, cy = win[0] + win[2] / 2, win[1] + win[3] / 2
    ux, uy = (cx - rect["x"]) / rect["w"], (cy - rect["y"]) / rect["h"]
    w, h = rect["w"] * z, rect["h"] * z
    x, y = cx - ux * w + dx, cy - uy * h + dy
    x = min(win[0], max(win[0] + win[2] - w, x))
    y = min(win[1], max(win[1] + win[3] - h, y))
    return {"x": x, "y": y, "w": w, "h": h}


MIN_PERSON_H, MIN_PERSON_W = 0.15, 0.05


def plausible_person(bbox: Sequence[float]) -> bool:
    """A matte box that can be a person: at least 15 % of the camera's height and 5 % of its width. A speck of matte
    noise used to be framed like a person (scaled ×2.4 around it), pushing the real person off the frame.
    Mirrored by ``plausiblePerson`` in presenter-core.js."""
    try:
        x0, y0, x1, y1 = [float(v) for v in bbox]
    except (TypeError, ValueError):
        return False
    return abs(y1 - y0) >= MIN_PERSON_H and abs(x1 - x0) >= MIN_PERSON_W


def frame_target(bbox: Sequence[float], cam_w: int, cam_h: int, state: Dict[str, Any], look: Optional[Dict[str, Any]] = None) -> Dict[str, float]:
    """Where to draw the camera frame so the person is composed: returns ``{x, y, w, h}`` of the whole camera picture
    in 1920×1080 output pixels. ``bbox`` = (x0, y0, x1, y1) of the matte in 0..1 camera coordinates.

    full / side: head top at the look's headroom (≈9 %), person on the left / right third or centred, scaled so the
    person reaches the bottom of the frame when the camera cuts them at the waist; corner: head + shoulders fill the
    bubble. Mirrored by ``frameTarget`` in presenter-core.js."""
    look = look or resolve_look(state.get("look"))
    fr = look.get("framing") or {}
    headroom = float(fr.get("headroom", 0.09))
    x0, y0, x1, y1 = [float(v) for v in bbox]
    x0, x1 = max(0.0, min(x0, x1)), min(1.0, max(x0, x1))
    y0, y1 = max(0.0, min(y0, y1)), min(1.0, max(y0, y1))
    if not plausible_person((x0, y0, x1, y1)):  # nobody (or a speck of matte noise): keep the camera centred as it is
        x0, y0, x1, y1 = 0.3, 0.15, 0.7, 1.0
    aspect = cam_w / float(cam_h or 1)
    layout = state.get("layout", "full")
    pos = state.get("pos") or "right"
    scale_k = float(look.get("scale", 1.0) or 1.0)
    cut = y1 > 0.97  # the camera cuts the person at the bottom (normal webcam framing)
    if layout == "corner":
        bx, by, bw, bh = corner_box(pos if pos in CORNER_POS else "br", float(state.get("size") or look.get("size") or 0.24))
        vis_h = (min(y1, y0 + (x1 - x0) * 1.15) - y0)  # head + shoulders: about as tall as the person is wide
        ch = bh * 0.94 / max(0.08, vis_h)
        cw = ch * aspect
        cx = (x0 + x1) / 2
        x = bx + bw / 2 - cx * cw
        y = by + bh * 0.06 - y0 * ch
        return {"x": x, "y": y, "w": cw, "h": ch}
    if layout == "side":
        px, py, pw, ph = side_panel(pos)
        tx = px + pw / 2
    else:
        px, py, pw, ph = 0.0, 0.0, float(W), float(H)
        tx = {"left": W / 3.0, "right": W * 2 / 3.0, "center": W / 2.0}.get(pos, W * 2 / 3.0)
    if cut:
        ch = (H * (1 - headroom)) / max(0.15, (1 - y0)) * scale_k
    else:  # the whole figure is in the camera: make it ~85 % of the frame tall, feet near the bottom
        ch = (H * 0.85) / max(0.15, (y1 - y0)) * scale_k
    ch = max(H * 0.8, min(H * 2.4, ch))
    cw = ch * aspect
    cx = (x0 + x1) / 2
    x = tx - cx * cw
    y = H * headroom - y0 * ch if cut else H * 0.97 - y1 * ch
    eye_line = fr.get("eyeLine")
    if cut and eye_line:
        # eyes on the upper third: the eyes sit about half a head below the head top, a head ≈ 0.45 × the shoulder
        # width (the matte box of a seated talking head); headroom kept between 4 % and 14 % of the frame
        eye = y0 + 0.5 * 0.45 * (x1 - x0) * aspect
        y = H * float(eye_line) - eye * ch
        y = min(H * 0.14 - y0 * ch, max(H * 0.04 - y0 * ch, y))
    if look.get("cover") or (parse_bg(state.get("bg")) or {}).get("kind") == "room":
        # his own room behind him: the camera picture always covers the whole frame (no empty edge)
        if ch < H or cw < (px + pw) - px:
            k = max(H / ch, pw / cw)
            ch, cw = ch * k, cw * k
            x = tx - cx * cw
            y = H * float(eye_line or 0.33) - (y0 + 0.5 * 0.45 * (x1 - x0) * aspect) * ch if cut else y * k
        x = min(px, max(px + pw - cw, x))
        y = min(0.0, max(H - ch, y))
    return {"x": x, "y": y, "w": cw, "h": ch}


class Reframer:
    """Slow, calm reframing: a critically damped follow of the framing target with a dead-zone, so small head moves
    never move the picture and a real move glides there (time constant ``tau``; calm episodes use ``tauCalm``)."""

    def __init__(self, tau: float = 1.2, deadzone: float = 0.03) -> None:
        self.tau, self.deadzone = max(0.05, float(tau)), float(deadzone)
        self.cur: Optional[Dict[str, float]] = None
        self.vel = {k: 0.0 for k in ("x", "y", "w", "h")}
        self.goal: Optional[Dict[str, float]] = None

    def update(self, target: Dict[str, float], dt: float) -> Dict[str, float]:
        if self.cur is None:
            self.cur, self.goal = dict(target), dict(target)
            return dict(self.cur)
        # a new goal only when the target left the dead-zone (fraction of the frame width / of the drawn height)
        g = self.goal or target
        far = (abs(target["x"] - g["x"]) > self.deadzone * W or abs(target["y"] - g["y"]) > self.deadzone * H
               or abs(target["h"] - g["h"]) > self.deadzone * 2 * g["h"])
        if far:
            self.goal = dict(target)
        omega = 2.0 / self.tau
        for k in ("x", "y", "w", "h"):
            # critically damped spring, exact step (stable for any dt)
            x, v, xt = self.cur[k], self.vel[k], self.goal[k]
            e = math.exp(-omega * dt)
            d = x - xt
            tmp = (v + omega * d) * dt
            self.vel[k] = (v - omega * tmp) * e
            self.cur[k] = xt + (d + tmp) * e
        return dict(self.cur)


def bbox_from_alpha(alpha, thresh: float = 0.5) -> Tuple[float, float, float, float]:
    """(x0, y0, x1, y1) in 0..1 of where alpha > thresh (numpy array H×W); the whole frame when empty."""
    import numpy as np
    a = np.asarray(alpha)
    ys = np.where((a > thresh).any(axis=1))[0]
    xs = np.where((a > thresh).any(axis=0))[0]
    if not len(ys) or not len(xs):
        return (0.0, 0.0, 1.0, 1.0)
    h, w = a.shape[:2]
    return (xs[0] / w, ys[0] / h, (xs[-1] + 1) / w, (ys[-1] + 1) / h)


def presets_for_ui() -> List[Dict[str, Any]]:
    return [{"id": p["id"], "name": p["name"], "for": p.get("for", ""), "layout": p["layout"], "bg": p.get("bg", "none")}
            for p in _presets_doc()["presets"]]


def describe(segs: Iterable[Dict[str, Any]]) -> str:
    return " · ".join(f"{s['t0']:.1f}s {s['layout']}{'/' + s['look'] if s['layout'] != 'off' else ''}" for s in segs)
