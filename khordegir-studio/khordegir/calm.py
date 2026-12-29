"""Calm cinema — the Mazda Podcast calm-history look (PRINCIPLES.md → "Calm cinema"; engine: stage/calm.js).

A calm episode (``edit_style: calm`` in video.yaml) stays bedtime-calm — no whooshes, hit FX, flashes, kinetic text or fast
cuts — but is never visually still. This module holds the measurable standard and checks it:

* ``calm_issues(vdir, doc, slides)`` — the WARNs `khordegir lint` prints for a calm episode;
* ``apply_defaults(doc, channel)`` — what a new calm episode gets by default (``khordegir new`` on a calm channel);
* the vocabularies (moves, transitions, ambient layers) mirrored from stage/calm.js (a test keeps them in sync).
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------- the standard (mirrors stage/calm.js)
MOVES = ("push-in", "pull-out", "pan-left", "pan-right", "tilt-up", "tilt-down", "drift-left", "drift-right",
         "traverse-left", "traverse-right", "traverse-up", "traverse-down", "hold")
TRAVERSES = ("traverse-left", "traverse-right", "traverse-up", "traverse-down")
TRANSITIONS = ("dissolve", "warm-dissolve", "push-dissolve", "blur-dissolve", "dip-warm")
ROTATION = ("dissolve", "warm-dissolve", "blur-dissolve", "push-dissolve")
AMBIENT = ("snow", "dust", "embers", "mist", "hearth", "candle", "frost", "none")
LEGACY_MOTION = {"zoom-in": "push-in", "zoom-out": "pull-out", "drift-up": "tilt-up", "push-drift": "drift-right", "static": "hold"}

SHOT_MIN_S, SHOT_MAX_S = 8.0, 14.0     # the picture changes about every 8–14 s
SHOT_TOLERANCE_S = 1.0
ZOOM_RANGE = (1.08, 1.15)              # a push / pull moves ~8–15 % (or the equivalent travel) end-to-end
SOURCE_ZOOM_LIMIT = 1.1                # never show a picture at more than ~1.1x its own pixels
VIDEO_EXT = (".webm", ".mp4", ".ogv", ".mov")
# still forbidden in a calm episode
FORBIDDEN_TEMPLATES = {"kinetic_text", "kinetic_words", "punch_in", "but_wait", "breaking_news", "rehook_card",
                       "subscribe_nudge", "glitch", "top_countdown", "stamp_sequence"}
FORBIDDEN_KEYS = ("cine_slam", "cine_tease", "cine_freeze", "cine_subscribe", "cine_impact", "sfx")
PHOTO_TEMPLATES = {"photo_beat", "viral_podcast"}

DEFAULTS: Dict[str, Any] = {           # channel.yaml `calm:` block falls back to these
    "edit_style": "calm",
    "transition": "auto",              # rotate dissolve / warm-dissolve / blur-dissolve / push-dissolve; dip-warm at chapters
    "film_grain": True,
    "shot_seconds": [SHOT_MIN_S, SHOT_MAX_S],
    "chapter_cards": True,
    "ambient": "dust",                 # the fallback scene layer when an episode gives none (pick per scene instead)
}


def is_calm(doc: Dict[str, Any]) -> bool:
    return str((doc or {}).get("edit_style") or "").strip().lower() == "calm"


def looks_calm(doc: Dict[str, Any]) -> bool:
    """A calm-history episode that does not use the calm cinema profile yet (sleep music bed / calm-history title)."""
    mus = (doc or {}).get("music") or {}
    title = str((doc or {}).get("title") or "")
    return (isinstance(mus, dict) and str(mus.get("profile") or "") == "sleep") or "Calm History" in title


# ---------------------------------------------------------------- shots of a beat (same rules as K.shots in calm.js)
def _is_video(ref: str) -> bool:
    return str(ref or "").lower().endswith(VIDEO_EXT)


def beat_shots(slide: Dict[str, Any]) -> List[Dict[str, Any]]:
    base_move = str(slide.get("move") or LEGACY_MOTION.get(str(slide.get("motion") or ""), slide.get("motion") or "")).strip().lower()
    out: List[Dict[str, Any]] = []
    raw = slide.get("shots")
    if isinstance(raw, list) and raw:
        for i, x in enumerate(raw):
            if isinstance(x, str):
                x = {"video": x} if _is_video(x) else {"photo": x}
            if not isinstance(x, dict):
                continue
            d = dict(x)
            if i == 0 and not d.get("move") and base_move:
                d["move"] = base_move
            out.append(d)
    else:
        if slide.get("photo") or slide.get("image"):
            out.append({"photo": slide.get("photo") or slide.get("image"), "move": base_move, "focus": slide.get("focus"), "zoom": slide.get("zoom")})
        for p in slide.get("photos") or []:
            out.append({"photo": p} if isinstance(p, str) else dict(p))
        v = slide.get("video")
        if v:
            out.append({"video": v} if isinstance(v, str) else dict(v))
    for d in out:
        mv = str(d.get("move") or LEGACY_MOTION.get(str(d.get("motion") or ""), d.get("motion") or "")).strip().lower()
        d["_move"] = mv if mv in MOVES else ""          # "" = picked by the engine (auto rotation, never repeats)
        d["_ref"] = str(d.get("video") or d.get("photo") or d.get("image") or d.get("src") or "")
        d["_video"] = bool(d.get("video")) or _is_video(d["_ref"])
    return [d for d in out if d["_ref"]]


def _beat_secs(slide: Dict[str, Any]) -> float:
    try:
        if slide.get("duration"):
            return float(slide["duration"])
    except (TypeError, ValueError):
        pass
    words = len(re.sub(r"\[pause[^\]]*\]", " ", str(slide.get("say") or "")).split())
    return max(4.0, words / 110 * 60)


def _find(vdir: Path, ref: str) -> Optional[Path]:
    clean = ref.lstrip("/")
    for base in (vdir, vdir / "img"):
        p = base / clean
        if p.is_file():
            return p
    return None


def _img_size(p: Path) -> Optional[Tuple[int, int]]:
    try:
        from PIL import Image
        with Image.open(p) as im:
            return im.size
    except Exception:
        return None


def calm_issues(vdir: Path, doc: Dict[str, Any], slides: List[Dict[str, Any]]) -> List[Tuple[int, str, str]]:
    """WARN (never ERROR, except a missing shot file) when a calm episode breaks the calm cinema rules."""
    vdir = Path(vdir)
    out: List[Tuple[int, str, str]] = []
    lic_path = vdir / "img" / "LICENSES.md"
    lic = lic_path.read_text(encoding="utf-8") if lic_path.is_file() else ""
    last_move = ""
    trs: List[str] = []
    prev_act = None
    sizes: Dict[str, Optional[Tuple[int, int]]] = {}
    for i, s in enumerate(slides, start=1):
        if not isinstance(s, dict):
            continue
        tpl = str(s.get("template") or "").replace("-", "_")
        act = s.get("act")
        first_of_chapter = act is not None and prev_act is not None and act != prev_act
        if act is not None:
            prev_act = act
        # forbidden devices
        if tpl in FORBIDDEN_TEMPLATES:
            out.append((i, "WARN", f"calm cinema: template '{tpl}' is not calm (kinetic text, hits or fast cuts) — use a photo beat"))
        for k in FORBIDDEN_KEYS:
            if s.get(k):
                out.append((i, "WARN", f"calm cinema: '{k}' (whooshes, hits, slams, freezes) is not allowed in a calm episode"))
        if str(s.get("edit_style") or "calm") not in ("calm",):
            out.append((i, "WARN", f"calm cinema: edit_style '{s.get('edit_style')}' on a calm episode — remove it"))
        if s.get("text") or s.get("stat_value"):
            out.append((i, "WARN", "calm cinema: on-screen text other than a chapter card — move it to `chapter_card:` or drop it"))
        # transitions: from the gentle set, rotating
        tr = str(s.get("transition") or doc.get("transition") or "auto").strip().lower()
        if tr not in TRANSITIONS and tr not in ("auto", "", "soft-fade"):
            out.append((i, "WARN", f"calm cinema: transition '{tr}' is not in the gentle set ({', '.join(TRANSITIONS)}) — whips, flashes and glitches are not calm"))
        eff = ("dip-warm" if s.get("chapter_card") else ROTATION[(i) % len(ROTATION)]) if tr in ("auto", "") else tr
        trs.append(eff)
        if len(trs) >= 3 and trs[-1] == trs[-2] == trs[-3] and eff != "dip-warm":
            out.append((i, "WARN", f"calm cinema: transition '{eff}' three beats in a row — rotate the gentle set (or use `transition: auto`)"))
        if eff == "dip-warm" and not s.get("chapter_card") and i > 1:
            out.append((i, "WARN", "calm cinema: dip-warm (dip to warm black) is for chapter changes — use a dissolve here"))
        # chapter cards
        if s.get("chapter_card") is None and first_of_chapter:
            out.append((i, "WARN", "calm cinema: first beat of a chapter has no `chapter_card:` (gentle animated title card)"))
        # ambient layer per scene
        amb = s.get("ambient")
        if amb in (None, "", []):
            out.append((i, "WARN", f"calm cinema: no ambient layer — add one that fits the scene ({', '.join(a for a in AMBIENT if a != 'none')})"))
        else:
            names = amb if isinstance(amb, list) else ([amb] if isinstance(amb, str) else list(amb))
            for a in names:
                nm = str(a.get("type") if isinstance(a, dict) else a).strip().lower()
                if nm and nm not in AMBIENT:
                    out.append((i, "WARN", f"calm cinema: unknown ambient '{nm}' (expected {', '.join(AMBIENT)})"))
        if tpl not in PHOTO_TEMPLATES:
            last_move = ""
            continue
        shots = beat_shots(s)
        if not shots:
            continue
        # the picture changes every 8–14 s
        seg = _beat_secs(s) / len(shots)
        if seg > SHOT_MAX_S + SHOT_TOLERANCE_S:
            need = math.ceil(_beat_secs(s) / SHOT_MAX_S)
            out.append((i, "WARN", f"calm cinema: one picture holds ~{seg:.0f} s (max {SHOT_MAX_S:.0f} s) — give this beat {need} shots (`shots:`)"))
        elif len(shots) > 1 and seg < SHOT_MIN_S - SHOT_TOLERANCE_S:
            out.append((i, "WARN", f"calm cinema: the picture changes every ~{seg:.0f} s (min {SHOT_MIN_S:.0f} s) — too fast for a calm episode"))
        # every shot has a visible move, never the same move twice in a row
        moves = [d["_move"] for d in shots]
        for k, d in enumerate(shots):
            if d["_move"] == "hold" and not d["_video"]:
                out.append((i, "WARN", f"calm cinema: shot {k + 1} holds still (`hold`) — every picture needs a visible slow move"))
        seq = [last_move] + moves
        for k in range(1, len(seq)):
            if seq[k] and seq[k] == seq[k - 1]:
                where = "the previous beat" if k == 1 else f"shot {k - 1}"
                out.append((i, "WARN", f"calm cinema: shot {k} repeats {where}'s move '{seq[k]}' — vary the camera"))
        last_move = moves[-1]
        # files, licences, resolution
        for k, d in enumerate(shots):
            ref = d["_ref"]
            if re.match(r"^(https?:|data:|/assets/|assets/)", ref):
                continue
            p = _find(vdir, ref)
            if p is None:
                out.append((i, "ERROR", f"missing {'clip' if d['_video'] else 'image'} file '{ref}' (shot {k + 1})"))
                continue
            if lic and p.name not in lic:
                out.append((i, "WARN", f"calm cinema: '{p.name}' is not logged in img/LICENSES.md (source, author, licence)"))
            if d["_video"]:
                continue
            if ref not in sizes:
                sizes[ref] = _img_size(p)
            sz = sizes[ref]
            if not sz:
                continue
            cover = max(1920 / sz[0], 1080 / sz[1])
            limit = max(1.0, SOURCE_ZOOM_LIMIT / cover)
            try:
                z = float(d.get("zoom") or 0)
            except (TypeError, ValueError):
                z = 0.0
            if z > limit + 0.02:
                out.append((i, "WARN", f"calm cinema: shot {k + 1} asks zoom {z:.2f} but '{p.name}' ({sz[0]}x{sz[1]}) only holds ~{limit:.2f} — "
                                       f"the engine caps it; use a higher-resolution original (img/hd/)"))
            if d["_move"] in TRAVERSES:
                horiz = d["_move"] in ("traverse-left", "traverse-right")
                aspect = sz[0] / sz[1]
                room_needed = (16 / 9) / aspect * 1.3 if horiz and aspect < 16 / 9 * 1.15 else (1.3 if not horiz and aspect > 16 / 9 / 1.15 else 1.0)
                if room_needed > limit + 0.02:
                    out.append((i, "WARN", f"calm cinema: '{d['_move']}' needs a wide (or tall) high-resolution picture; '{p.name}' "
                                           f"({sz[0]}x{sz[1]}) gives a short pan only — use the whole painting from img/hd/"))
    return out


def in_calm_playlist(vdir: Optional[Path]) -> bool:
    if vdir is None:
        return False
    try:
        from . import channel as chn
        from . import playlists as pls
        pl = pls.playlist_of(Path(vdir).resolve().name, chn.find_root(vdir))
        return bool(pl and str(pl.get("edit_style") or "") == "calm")
    except Exception:
        return False


def lint_hint(doc: Dict[str, Any], vdir: Optional[Path] = None) -> List[Tuple[int, str, str]]:
    if not is_calm(doc) and not (doc or {}).get("style") and (looks_calm(doc) or in_calm_playlist(vdir)):
        return [(0, "WARN", "calm-history episode without the calm cinema profile — add `edit_style: calm` (PRINCIPLES.md → Calm cinema): "
                            "slow camera moves, 2–3 cross-dissolving shots per beat, gentle transitions, ambient life, chapter cards")]
    return []


# ---------------------------------------------------------------- defaults for a new calm episode
def apply_defaults(doc: Dict[str, Any], channel: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Top-level calm defaults + a chapter card on the first beat of every chapter (never overrides the yaml)."""
    cfg = dict(DEFAULTS)
    cfg.update(((channel or {}).get("calm") or {}) if isinstance((channel or {}).get("calm"), dict) else {})
    doc.setdefault("edit_style", cfg["edit_style"])
    if str(doc.get("transition") or "") in ("", "soft-fade"):
        doc["transition"] = cfg["transition"]
    doc.setdefault("film_grain", cfg["film_grain"])
    chapters = doc.get("chapters") if isinstance(doc.get("chapters"), list) else []
    prev = None
    romans = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
    for s in doc.get("slides") or []:
        if not isinstance(s, dict):
            continue
        act = s.get("act")
        if cfg.get("chapter_cards") and act is not None and act != prev and "chapter_card" not in s and prev is not None:
            idx = int(act) - 1 if str(act).isdigit() else None
            ch = chapters[idx] if idx is not None and 0 <= idx < len(chapters) and isinstance(chapters[idx], dict) else {}
            title = ch.get("short") or ch.get("title") or s.get("chapter_title") or ""
            if title:
                s["chapter_card"] = {"number": romans[idx] if idx is not None and idx < len(romans) else "", "title": str(title)}
        prev = act if act is not None else prev
        if s.get("chapter_card") is not None and not s.get("transition"):
            s["transition"] = "dip-warm"
        if not s.get("ambient") and cfg.get("ambient"):
            s["ambient"] = [cfg["ambient"]]
    return doc
