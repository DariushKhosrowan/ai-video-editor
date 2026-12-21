"""Visual density rules (PRINCIPLES #20): every video is visually dense.

Shared by `khordegir lint` (the WARNs below) and the deck importer / `tools/visual_density.py` (which build videos that
pass them):

* a photo never sits on two consecutive beats, and no photo is used on more than MAX_USES beats in a video;
* the opening (the first OPENING_S seconds: hook through the title / chapter map) changes picture every 2–4 s:
  no image repeats there and no single shot (one beat on one picture) lasts longer than ~OPENING_SHOT_MAX_S.

Timing is the narration estimate the retention lint uses (150 wpm, (pause) = 1.4 s, 3 s minimum per beat).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

MAX_USES = 2                # a photo on at most this many beats per video
OPENING_S = 60.0            # the opening window (seconds of narration from the first beat)
OPENING_SHOT_MAX_S = 5.0    # longest single shot allowed inside the opening ("~5 s")
SHOT_TOLERANCE = 0.3        # ~5 s: a 12-word line (5.25 s) still passes

# keys that hold a beat's own picture, in the order the stage treats as "the" picture of the beat
PRIMARY_KEYS = ("photo", "image", "bg_image")
_LIST_KEYS = ("panels", "cards", "videos", "items")
_IMG_KEYS = {"photo", "image", "bg_image", "a_image", "b_image", "src"}
_IGNORE = {"thumbnail.jpg"}


def _norm(ref: Any) -> Optional[str]:
    if not isinstance(ref, str) or not ref.strip():
        return None
    s = ref.strip().replace("\\", "/")
    if s.startswith(("http:", "https:", "data:", "blob:")) or s.startswith(("assets/", "/assets/")):
        return None
    name = s.rsplit("/", 1)[-1]
    return None if name.lower() in _IGNORE else name


def primary_key(slide: Dict[str, Any]) -> Optional[str]:
    """The key that holds the beat's own picture (photo / image / bg_image / background.image), if any."""
    for k in PRIMARY_KEYS:
        if _norm(slide.get(k)):
            return k
    bg = slide.get("background")
    if isinstance(bg, dict) and _norm(bg.get("image")):
        return "background.image"
    return None


def get_primary(slide: Dict[str, Any]) -> Optional[str]:
    k = primary_key(slide)
    if k is None:
        return None
    if k == "background.image":
        return _norm(slide["background"]["image"])
    return _norm(slide[k])


def beat_images(slide: Dict[str, Any]) -> Set[str]:
    """Every project picture a beat shows (its own picture plus panel / card / split pictures)."""
    out: Set[str] = set()
    if not isinstance(slide, dict):
        return out
    for k in _IMG_KEYS:
        n = _norm(slide.get(k))
        if n:
            out.add(n)
    bg = slide.get("background")
    if isinstance(bg, dict) and _norm(bg.get("image")):
        out.add(_norm(bg["image"]))  # type: ignore[arg-type]
    for lk in _LIST_KEYS:
        for it in slide.get(lk) or []:
            if isinstance(it, dict):
                for k in _IMG_KEYS:
                    n = _norm(it.get(k))
                    if n:
                        out.add(n)
    return out


def beat_secs(slide: Dict[str, Any]) -> float:
    """Narration estimate at 150 wpm (same formula as the retention lint)."""
    if slide.get("reel_duration"):
        return float(slide["reel_duration"])
    say = str(slide.get("say") or "")
    return max(3.0, len(say.replace("(pause)", " ").split()) / 2.5 + 0.45 + 1.4 * say.count("(pause)"))


def shot_count(slide: Dict[str, Any]) -> int:
    """How many pictures a beat cuts between (a montage cuts once per panel)."""
    if str(slide.get("template") or "") == "montage" and isinstance(slide.get("panels"), list):
        return max(1, len(slide["panels"]))
    return 1


def opening_end(slides: List[Dict[str, Any]], window: float = OPENING_S) -> int:
    """Number of beats that START inside the opening window."""
    t, n = 0.0, 0
    for s in slides:
        if t >= window:
            break
        n += 1
        t += beat_secs(s)
    return n


CALM_MUSIC_PROFILES = {"sleep"}   # music.py PRESETS used by the calm night-time format


def is_calm(doc: Optional[Dict[str, Any]]) -> bool:
    """A calm-format episode (PRINCIPLES: Mazda Media calm night-time history, 2026-12-21): `edit: calm` in video.yaml,
    or the "Sleep Stories" music profile (`music: {profile: sleep}`). Calm episodes hold each picture 15–40 s on
    purpose, so the fast-cut opening rule of #20 does not apply to them (its scope note says so); the
    no-repeat rules still do."""
    if not isinstance(doc, dict):
        return False
    if str(doc.get("edit") or "").strip().lower() == "calm":
        return True
    music = doc.get("music")
    return isinstance(music, dict) and str(music.get("profile") or "").strip().lower() in CALM_MUSIC_PROFILES


def density_issues(slides: List[Dict[str, Any]], calm: bool = False) -> List[Tuple[int, str, str]]:
    """#20 density WARNs. `calm=True` (see is_calm) skips the fast-cut opening check (3.) only."""
    out: List[Tuple[int, str, str]] = []
    slides = [s if isinstance(s, dict) else {} for s in slides]
    imgs = [beat_images(s) for s in slides]
    # 1. the same photo on two consecutive beats
    for i in range(1, len(slides)):
        both = sorted(imgs[i] & imgs[i - 1])
        if both:
            out.append((i + 1, "WARN", f"visual density: photo '{both[0]}' is on beats {i} and {i + 1} in a row — give every beat its own picture"))
    # 2. a photo used on more than MAX_USES beats
    where: Dict[str, List[int]] = {}
    for i, ss in enumerate(imgs, start=1):
        for n in ss:
            where.setdefault(n, []).append(i)
    for n, beats in where.items():
        if len(beats) > MAX_USES:
            out.append((beats[MAX_USES], "WARN", f"visual density: photo '{n}' is used on {len(beats)} beats ({', '.join(map(str, beats[:8]))}{'…' if len(beats) > 8 else ''}) — max {MAX_USES} per video"))
    # 3. the opening: new picture every 2–4 s, nothing reused (fast formats only; calm episodes hold long on purpose)
    if calm:
        return out
    k = opening_end(slides)
    seen: Dict[str, int] = {}
    for i in range(k):
        for n in sorted(imgs[i]):
            if n in seen:
                out.append((i + 1, "WARN", f"opening (first {OPENING_S:.0f} s): photo '{n}' repeats (first on beat {seen[n]}) — no reused pictures in the opening"))
            else:
                seen[n] = i + 1
        shot = beat_secs(slides[i]) / shot_count(slides[i])
        if shot > OPENING_SHOT_MAX_S + SHOT_TOLERANCE:
            out.append((i + 1, "WARN", f"opening (first {OPENING_S:.0f} s): one shot lasts ~{shot:.1f} s (max ~{OPENING_SHOT_MAX_S:.0f} s) — split the beat so the picture changes every 2–4 s"))
    return out
