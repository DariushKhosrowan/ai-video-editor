"""Timeline edits of a recording session: trim, split, ripple delete, cut a range, crop — non-destructive.

A session (``recordings/<name>.session.json``, see finish.py) lists its parts (takes), each cut at the flag the next
part was recorded from (``keep``). Without any edit, Finish joins the parts in that order, each up to its cut. The
Timeline's editing tools store what you changed in one optional key, ``edits``, next to the parts; the takes on disk are
never touched, so every edit can be undone or reset and old sessions open unchanged.

Schema (``edits.v`` = 1; the full contract and the migration rules: docs/timeline-editing.md)::

    "edits": {
      "v": 1,
      "clips": [{"part": "take-…-p1.webm", "in": 0.0, "out": 41.2}, …],   # the program, in order, no gaps
      "known": ["take-…-p1.webm", …],                                     # the parts the clips were made from
      "crop": {"x": 0, "y": 0, "w": 608, "h": 1080, "aspect": "9:16"}      # on the 1920×1080 finish frame, or null
    }

* A clip is a piece of one part, ``in``..``out`` seconds on that part's own clock. The program (what Finish writes)
  is the clips back to back, so deleting a clip closes the gap (ripple) and trimming an edge shifts what follows.
* A part the clips were not made from (a new take recorded after the edit) is appended whole at the end; a part that
  is gone (dropped by a retake from an earlier flag) loses its clips; a clip is clamped to its part's cut.
* Crop is one rectangle for the whole video on the normalised 1920×1080 frame Finish works on; the finished MP4 is
  exactly ``w``×``h`` (even sizes).

No ``edits`` key (schema v0, every session made before this) = no edits: Finish works exactly as before.

JS twin: ``live_ui/timeline-edits.js`` (same functions, same rounding; tests/test_timeline_edits.py runs the shared
cases in tests/fixtures/timeline_edits_cases.json through both).
"""
from __future__ import annotations

import copy
import math
from typing import Any, Dict, List, Optional

SCHEMA_VERSION = 1
FRAME_W, FRAME_H = 1920, 1080
MIN_CLIP = 0.04      # seconds: the shortest clip kept (a bit more than one frame at 30 fps)
PART_MIN = 0.02      # a part shorter than this is dropped (as finish.session_plan does)
MIN_CROP = 64        # px: the smallest crop side
ASPECTS = {"16:9": (16, 9), "9:16": (9, 16), "1:1": (1, 1), "4:5": (4, 5), "4:3": (4, 3)}


def _r(x: float) -> float:
    """Milliseconds, rounded half up — exactly JS ``Math.round(x * 1000) / 1000`` (the twin must agree)."""
    return math.floor(float(x) * 1000 + 0.5) / 1000 + 0.0


def _ri(x: float) -> int:
    """Nearest integer, halves up (JS ``Math.round``; Python's ``round`` rounds halves to even)."""
    return int(math.floor(float(x) + 0.5))


def _num(v: Any, default: Optional[float] = None) -> Optional[float]:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    return f if math.isfinite(f) else default


# ------------------------------------------------------------------ parts
def parts_of(session: Dict[str, Any]) -> List[Dict[str, Any]]:
    """[{name, len}] of the session's surviving parts, in order. ``len`` = the part's cut (keep), else its duration,
    else None (not known yet). Same rules as finish.session_plan."""
    out: List[Dict[str, Any]] = []
    for seg in (session or {}).get("segments") or []:
        if not isinstance(seg, dict) or not seg.get("name"):
            continue
        keep, dur = _num(seg.get("keep")), _num(seg.get("duration"))
        length = keep if keep is not None else dur
        if length is not None and length <= PART_MIN:
            continue
        out.append({"name": str(seg["name"]), "len": None if length is None else _r(length)})
    return out


def default_clips(parts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [{"part": p["name"], "in": 0.0, "out": p["len"]} for p in parts]


def empty(parts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """The edits that change nothing: every part whole, no crop."""
    return {"v": SCHEMA_VERSION, "clips": default_clips(parts), "known": [p["name"] for p in parts], "crop": None}


# ------------------------------------------------------------------ crop
def clamp_crop(crop: Any) -> Optional[Dict[str, Any]]:
    """A crop rectangle inside the 1920×1080 frame with even integer sizes, or None (no crop / the full frame)."""
    if not isinstance(crop, dict):
        return None
    x, y, w, h = (_num(crop.get(k)) for k in ("x", "y", "w", "h"))
    if None in (x, y, w, h):
        return None
    w = max(MIN_CROP, min(FRAME_W, _ri(w)))
    h = max(MIN_CROP, min(FRAME_H, _ri(h)))
    w -= w % 2
    h -= h % 2
    x = max(0, min(FRAME_W - w, _ri(x)))
    y = max(0, min(FRAME_H - h, _ri(y)))
    x -= x % 2
    y -= y % 2
    if w >= FRAME_W and h >= FRAME_H:
        return None
    out: Dict[str, Any] = {"x": x, "y": y, "w": w, "h": h}
    a = crop.get("aspect")
    if isinstance(a, str) and a in ASPECTS:
        out["aspect"] = a
    return out


def crop_preset(aspect: str, cx: float = 0.5, cy: float = 0.5) -> Optional[Dict[str, Any]]:
    """The largest ``aspect`` rectangle (16:9, 9:16, 1:1, 4:5, 4:3) in the frame, centred on (cx, cy) as fractions of
    the frame. 16:9 on the 16:9 frame is the full frame = None."""
    if aspect not in ASPECTS:
        raise ValueError(f"unknown aspect {aspect!r} (one of {', '.join(ASPECTS)})")
    aw, ah = ASPECTS[aspect]
    if FRAME_W * ah <= FRAME_H * aw:   # as wide as the frame
        w, h = FRAME_W, FRAME_W * ah / aw
    else:                              # as tall as the frame
        w, h = FRAME_H * aw / ah, FRAME_H
    w, h = int(w) - int(w) % 2, int(h) - int(h) % 2
    return clamp_crop({"x": cx * FRAME_W - w / 2, "y": cy * FRAME_H - h / 2, "w": w, "h": h, "aspect": aspect})


# ------------------------------------------------------------------ normalise / migrate
def normalize(edits: Any, parts: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """``edits`` checked against the session's parts now (see the module doc), or None when there are none."""
    if not isinstance(edits, dict):
        return None
    lens = {p["name"]: p["len"] for p in parts}
    raw = edits.get("clips")
    if not isinstance(raw, list):  # crop only (or a hand-written file): every part whole
        raw = default_clips(parts)
    clips: List[Dict[str, Any]] = []
    for c in raw:
        if not isinstance(c, dict) or str(c.get("part") or "") not in lens:
            continue
        name = str(c["part"])
        ln = lens[name]
        a = max(0.0, _num(c.get("in"), 0.0) or 0.0)
        b = _num(c.get("out"))
        if b is None:
            b = ln
        elif ln is not None:
            b = min(b, ln)
        if ln is not None and a >= ln:
            continue
        if b is not None and b - a < MIN_CLIP - 1e-9:
            continue
        clips.append({"part": name, "in": _r(a), "out": None if b is None else _r(b)})
    known = set(str(k) for k in (edits.get("known") or []) if isinstance(k, str)) | {c["part"] for c in raw if isinstance(c, dict) and c.get("part")}
    for p in parts:
        if p["name"] not in known:  # recorded after the edit: appended whole
            clips.append({"part": p["name"], "in": 0.0, "out": p["len"]})
    return {"v": SCHEMA_VERSION, "clips": clips, "known": [p["name"] for p in parts], "crop": clamp_crop(edits.get("crop"))}


def migrate(session: Dict[str, Any]) -> Dict[str, Any]:
    """A copy of ``session`` on the current schema. v0 (no ``edits``) stays as it is: no edits is the v0 meaning, so an
    old session is byte-for-byte what it was. v1: ``edits`` normalised against the parts. A newer ``v`` than this code
    knows is refused (ValueError) rather than half-applied."""
    s = copy.deepcopy(session or {})
    e = s.get("edits")
    if e is None:
        s.pop("edits", None)
        return s
    v = int(_num(e.get("v") if isinstance(e, dict) else None, 1) or 1)
    if v > SCHEMA_VERSION:
        raise ValueError(f"the session's timeline edits are schema v{v}; this Studio reads up to v{SCHEMA_VERSION} — update the Studio")
    n = normalize(e, parts_of(s))
    if n is None:
        s.pop("edits", None)
    else:
        s["edits"] = n
    return s


def is_identity(edits: Optional[Dict[str, Any]], parts: List[Dict[str, Any]]) -> bool:
    """True when ``edits`` (normalised) change nothing: every part whole, in order, no crop."""
    if not edits:
        return True
    if edits.get("crop"):
        return False
    want = default_clips(parts)
    got = edits.get("clips") or []
    if len(got) != len(want):
        return False
    for g, w in zip(got, want):
        if g["part"] != w["part"] or abs(g["in"]) > 1e-3:
            return False
        if (g["out"] is None) != (w["out"] is None) or (g["out"] is not None and abs(g["out"] - w["out"]) > 1e-3):
            return False
    return True


def session_edits(session: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The session's edits normalised, or None when it has none or they change nothing."""
    parts = parts_of(session)
    e = migrate(session).get("edits")
    return None if is_identity(e, parts) else e


# ------------------------------------------------------------------ the program
def clip_len(c: Dict[str, Any]) -> float:
    return max(0.0, (c["out"] if c.get("out") is not None else c["in"]) - c["in"])


def program(edits: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The clips with ``off`` (where each starts on the program clock) and ``len``."""
    off, out = 0.0, []
    for i, c in enumerate(edits.get("clips") or []):
        ln = clip_len(c)
        out.append(dict(c, i=i, off=_r(off), len=_r(ln)))
        off += ln
    return out


def total(edits: Dict[str, Any]) -> float:
    return _r(sum(clip_len(c) for c in edits.get("clips") or []))


def locate(edits: Dict[str, Any], t: float) -> Optional[Dict[str, Any]]:
    """Program time → {i, part, src} (clip index, part name, seconds on the part's clock); None on an empty program.
    A time on a cut belongs to the clip that starts there; the program's end to the last clip."""
    pr = program(edits)
    if not pr:
        return None
    t = max(0.0, float(t))
    for c in pr:
        if t < c["off"] + c["len"] - 1e-9 or c is pr[-1]:
            dt = min(max(0.0, t - c["off"]), c["len"])
            return {"i": c["i"], "part": c["part"], "src": _r(c["in"] + dt)}
    return None


def to_program(edits: Dict[str, Any], part: str, src: float) -> Optional[float]:
    """A moment of a part (seconds on its clock) → program time, or None when that moment was cut out."""
    for c in program(edits):
        if c["part"] == part and c["in"] - 1e-6 <= src <= c["in"] + c["len"] + 1e-6:
            return _r(c["off"] + (src - c["in"]))
    return None


def _with(edits: Dict[str, Any], clips: List[Dict[str, Any]]) -> Dict[str, Any]:
    e = copy.deepcopy(edits)
    e["clips"] = [{"part": c["part"], "in": _r(c["in"]), "out": None if c.get("out") is None else _r(c["out"])} for c in clips
                  if clip_len(c) >= MIN_CLIP - 1e-9]
    e["v"] = SCHEMA_VERSION
    return e


# ------------------------------------------------------------------ edit operations (pure: each returns new edits)
def split(edits: Dict[str, Any], t: float) -> Dict[str, Any]:
    """Cut the clip under program time ``t`` in two there. Nothing changes on (or within MIN_CLIP of) a cut."""
    clips = copy.deepcopy(edits.get("clips") or [])
    for c in program(edits):
        if c["off"] + MIN_CLIP <= t <= c["off"] + c["len"] - MIN_CLIP:
            at = _r(c["in"] + (t - c["off"]))
            i = c["i"]
            clips[i:i + 1] = [dict(clips[i], out=at), dict(clips[i], **{"in": at})]
            break
    return _with(edits, clips)


def delete_clip(edits: Dict[str, Any], i: int) -> Dict[str, Any]:
    """Remove clip ``i``; what follows moves up to close the gap (ripple delete)."""
    clips = copy.deepcopy(edits.get("clips") or [])
    if 0 <= i < len(clips):
        del clips[i]
    return _with(edits, clips)


def cut_range(edits: Dict[str, Any], a: float, b: float) -> Dict[str, Any]:
    """Remove program time ``a``..``b`` (in either order) and close the gap: everything after moves left by b − a."""
    a, b = sorted((max(0.0, float(a)), max(0.0, float(b))))
    if b - a < 1e-6:
        return _with(edits, edits.get("clips") or [])
    out: List[Dict[str, Any]] = []
    for c in program(edits):
        s, e = c["off"], c["off"] + c["len"]
        base = {"part": c["part"], "in": c["in"], "out": c["out"]}
        if e <= a + 1e-9 or s >= b - 1e-9:
            out.append(base)
            continue
        if s < a:
            out.append(dict(base, out=c["in"] + (a - s)))
        if e > b:
            out.append(dict(base, **{"in": c["in"] + (b - s)}))
    return _with(edits, out)


def trim(edits: Dict[str, Any], i: int, edge: str, src: float, part_len: Optional[float] = None) -> Dict[str, Any]:
    """Move clip ``i``'s ``edge`` ("in" = its start, "out" = its end) to ``src`` seconds on its part's clock, kept at
    least MIN_CLIP long and inside the part (0 .. ``part_len``). Ripple: what follows shifts with it."""
    clips = copy.deepcopy(edits.get("clips") or [])
    if not 0 <= i < len(clips):
        return _with(edits, clips)
    c = clips[i]
    src = float(src)
    if edge == "in":
        hi = (c["out"] if c.get("out") is not None else src + MIN_CLIP) - MIN_CLIP
        c["in"] = max(0.0, min(src, hi))
    elif edge == "out":
        v = max(c["in"] + MIN_CLIP, src)
        if part_len is not None:
            v = min(v, float(part_len))
        c["out"] = v
    else:
        raise ValueError("edge is 'in' or 'out'")
    return _with(edits, clips)


def trim_to(edits: Dict[str, Any], t: float, side: str) -> Dict[str, Any]:
    """Ripple trim at the playhead ``t``: side "start" removes from the start of the clip under ``t`` up to ``t``,
    side "end" removes from ``t`` to the end of that clip (the quickest way to cut off the end of a video). The clip
    under a cut is the one that starts there (as in ``locate``)."""
    if side not in ("start", "end"):
        raise ValueError("side is 'start' or 'end'")
    at = locate(edits, t)
    if at is None:
        return _with(edits, edits.get("clips") or [])
    c = program(edits)[at["i"]]
    t = min(max(float(t), c["off"]), c["off"] + c["len"])
    if side == "start":
        return cut_range(edits, c["off"], t)
    return cut_range(edits, t, c["off"] + c["len"])


def set_crop(edits: Dict[str, Any], crop: Any) -> Dict[str, Any]:
    e = _with(edits, edits.get("clips") or [])
    e["crop"] = clamp_crop(crop)
    return e


# ------------------------------------------------------------------ what Finish uses
def stitch_plan(session: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
    """The edited program as finish.stitch_session's plan: [{name, start, keep, offset}] (``keep`` = seconds from
    ``start``, None = to the part's end), or None when the session has no edits that change the order or the times
    (then the flag plan is used unchanged). Raises ValueError when everything was cut."""
    e = session_edits(session)
    if e is None:
        return None
    if not e["clips"]:
        raise ValueError("everything was cut on the timeline — nothing is left to finish (Undo or Reset edits)")
    if is_identity(dict(e, crop=None), parts_of(session)):
        return None  # only a crop: the parts are joined as before
    plan, off = [], 0.0
    for c in e["clips"]:
        keep = None if c["out"] is None else _r(c["out"] - c["in"])
        plan.append({"name": c["part"], "start": _r(c["in"]), "keep": keep, "offset": _r(off)})
        off += keep or 0.0
    return plan


def session_crop(session: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The session's crop rectangle (1920×1080 frame) or None."""
    e = session_edits(session)
    return (e or {}).get("crop") or None


def crop_filter(crop: Optional[Dict[str, Any]]) -> str:
    """ffmpeg ``crop=`` for the rectangle ('' for none). Applied on the normalised 1920×1080 picture."""
    if not crop:
        return ""
    return f"crop={crop['w']}:{crop['h']}:{crop['x']}:{crop['y']}"


def summary(session: Dict[str, Any]) -> str:
    """One line for logs: what the edits do."""
    e = session_edits(session)
    if e is None:
        return "no timeline edits"
    parts = parts_of(session)
    before = sum(p["len"] or 0 for p in parts)
    bits = [f"{len(e['clips'])} clip(s), {total(e):.2f} s of {before:.2f} s"]
    if e.get("crop"):
        c = e["crop"]
        bits.append(f"crop {c['w']}×{c['h']} at {c['x']},{c['y']}")
    return "timeline edits: " + ", ".join(bits)
