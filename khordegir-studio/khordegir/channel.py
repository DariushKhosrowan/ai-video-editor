"""Channel profile (``khordegir-studio/channel.yaml``): who publishes, in what format, with which defaults, and when.

One machine-readable file that every publishing step reads instead of asking:

* the master prompt (``khordegir prompt --context`` / Studio → Create → Copy master prompt) embeds it so the AI fills the
  whole ``youtube:`` block of a new video.yaml;
* ``khordegir publish`` takes the category, language, made-for-kids, default tags, description footer and — when no
  ``--when`` is given — the next free posting slot from ``schedule.slots`` (weekday + time, UTC);
* ``khordegir playlist compile`` takes the default music profile.

Edit the YAML by hand; every key has a default here so an older or partial file still works.
"""
from __future__ import annotations

import datetime as dt
import os
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

PKG = Path(__file__).resolve().parent
DEFAULT_ROOT = PKG.parent            # khordegir-studio/
CHANNEL_FILE = "channel.yaml"
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

DEFAULTS: Dict[str, Any] = {
    "name": "Asho History",
    "language": "en",
    "goal": "Controversial, debate-driven history: a contested claim on trial, both sides, the verdict at the end.",
    "format": {"type": "debate", "min_minutes": 12, "max_minutes": 20, "upload_max_minutes": 720, "words": [1800, 3000],
               "wpm": 150, "chapters": [4, 7]},
    "title_pattern": "{story}",
    "title_suffix": "",
    "default_tags": ["history debate", "controversial history", "history explained", "asho history"],
    "category_id": "27",
    "made_for_kids": False,
    "synthetic_media_default": False,
    "privacy": "private",
    "notify_subscribers": True,
    "music_profile": "documentary",
    # the default episode format since 2027-01-01 (khordegir/debate.py); calm stays an engine option (series_types.calm)
    "debate": {"episode_format": "debate", "style": "viral-v2", "hook_within_s": 3, "sign_on_within_s": 20,
               "both_sides_by_s": 45, "rehook_every_chapter": True, "verdict_at_end": True,
               "closing_question": "either-or", "shorts_min": 3,
               "on_camera": ["hook", "sign_on", "verdict", "closing_question"]},
    "calm": {"edit_style": "calm", "transition": "auto", "film_grain": True, "shot_seconds": [8, 14],
             "chapter_cards": True, "ambient": "dust"},  # calm cinema engine defaults, only for episodes that opt in (khordegir/calm.py)
    "description": {
        "welcome": "I'm Dariush, and this is Asho History, where we put history's biggest arguments on trial.",
        "subscribe": "Subscribe to Asho History for the next debate, and tell me in the comments which side you are on.",
        "hashtags": ["#history", "#historydebate", "#ashohistory"],
        "sections": ["welcome", "summary", "chapters", "sources", "music", "images", "subscribe", "hashtags"],
    },
    "schedule": {"timezone": "UTC", "slots": [{"day": d, "time": "20:00"} for d in ("mon", "wed", "fri", "sun")],
                 "min_lead_hours": 2},
    "rules": [],
    # authentic host + variety (PRINCIPLES.md #26–#30, khordegir/authenticity.py): host, hook types, checks, checklist
    "authenticity": {"host": {"name": "Dariush", "show": "Asho History", "on_camera": True}, "rules": [], "checklist": []},
    # the host's declared viewpoint — Iran-related episodes ONLY (PRINCIPLES.md #35, khordegir/debate.py)
    "editorial_stance": {"applies_to": "iran-related", "perspective": "", "guardrails": [], "keywords": []},
}


def find_root(start: Optional[str | Path] = None) -> Path:
    """The studio root (the folder with ``videos/``, ``playlists/`` and ``channel.yaml``).

    ``KHORDEGIR_ROOT`` wins; else walk up from ``start`` (a video folder, a playlist file, the cwd) to the first folder
    holding ``channel.yaml`` or ``playlists/`` or ``videos/``; else the folder this package lives in."""
    env = os.environ.get("KHORDEGIR_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    p = Path(start or Path.cwd()).expanduser().resolve()
    if p.is_file():
        p = p.parent
    for d in [p, *p.parents]:
        if (d / CHANNEL_FILE).is_file() or (d / "playlists").is_dir():
            return d
    for d in [p, *p.parents]:
        if (d / "videos").is_dir():
            return d
    return DEFAULT_ROOT


def _yaml_load(text: str) -> Dict[str, Any]:
    from .project import load_yaml
    return load_yaml(text)


def _merge(base: Dict[str, Any], over: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load(root: Optional[str | Path] = None) -> Dict[str, Any]:
    """channel.yaml merged over the defaults."""
    f = (Path(root) if root else find_root()) / CHANNEL_FILE
    data = _yaml_load(f.read_text(encoding="utf-8")) if f.is_file() else {}
    ch = _merge(DEFAULTS, data)
    ch["_file"] = str(f)
    return ch


# ------------------------------------------------------------------ posting slots
YOUTUBE_MAX_MINUTES = 720  # YouTube's own ceiling (12 h, verified channels)


def upload_max_seconds(ch: Dict[str, Any]) -> float:
    """The longest video pre-flight lets through: ``format.upload_max_minutes`` (default 720 = YouTube's own 12 h
    ceiling). ``format.max_minutes`` is only the script-length target for new episodes, not an upload limit."""
    v = ((ch.get("format") or {}).get("upload_max_minutes")) or YOUTUBE_MAX_MINUTES
    try:
        return min(float(v), YOUTUBE_MAX_MINUTES) * 60
    except (TypeError, ValueError):
        return YOUTUBE_MAX_MINUTES * 60


def parse_when(s: str) -> dt.datetime:
    """'2026-12-23T20:00Z', '2026-12-23 20:00', '2026-12-23T20:00:00+00:00' → aware UTC datetime."""
    t = str(s).strip().replace(" ", "T")
    if t.endswith("Z") or t.endswith("z"):
        t = t[:-1] + "+00:00"
    if re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", t):
        t += ":00"
    d = dt.datetime.fromisoformat(t)
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def iso(d: dt.datetime) -> str:
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slots(ch: Dict[str, Any]) -> List[tuple]:
    out = []
    for s in (ch.get("schedule") or {}).get("slots") or []:
        day = str(s.get("day", "")).strip().lower()[:3]
        m = re.fullmatch(r"(\d{1,2}):(\d\d)", str(s.get("time", "")).strip())
        if day in DAYS and m:
            out.append((DAYS.index(day), int(m.group(1)), int(m.group(2))))
    return sorted(set(out))


def next_free_slot(ch: Dict[str, Any], taken: Iterable[Any] = (), now: Optional[dt.datetime] = None,
                   horizon_days: int = 120) -> Optional[dt.datetime]:
    """The first schedule slot (UTC) at least ``min_lead_hours`` from now that no scheduled / published episode uses.

    A slot counts as used when an episode is set within 60 minutes of it (a hand-picked 20:15 still blocks 20:00)."""
    now = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    lead = dt.timedelta(hours=float((ch.get("schedule") or {}).get("min_lead_hours", 2)))
    used = []
    for t in taken:
        try:
            used.append(t if isinstance(t, dt.datetime) else parse_when(str(t)))
        except (ValueError, TypeError):
            continue
    sl = slots(ch)
    if not sl:
        return None
    day0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
    for k in range(horizon_days + 1):
        day = day0 + dt.timedelta(days=k)
        for wd, h, m in sl:
            if day.weekday() != wd:
                continue
            cand = day.replace(hour=h, minute=m)
            if cand < now + lead:
                continue
            if any(abs((cand - u).total_seconds()) < 3600 for u in used):
                continue
            return cand
    return None


# ------------------------------------------------------------------ titles + description
def apply_title_pattern(ch: Dict[str, Any], story: str) -> str:
    story = str(story or "").strip()
    suf = str(ch.get("title_suffix") or "")
    if suf and story.endswith(suf.strip()):
        return story
    return str(ch.get("title_pattern") or "{story}").replace("{story}", story)


def story_of(ch: Dict[str, Any], title: str) -> str:
    suf = str(ch.get("title_suffix") or "").strip()
    t = str(title or "").strip()
    return t[: -len(suf)].rstrip(" |") if suf and t.endswith(suf) else t


def render_description(ch: Dict[str, Any], parts: Dict[str, str]) -> str:
    """Join the description sections in ``description.sections`` order. ``parts`` gives summary / chapters / sources /
    music / images text (any may be empty); welcome / subscribe / hashtags come from the channel profile."""
    d = ch.get("description") or {}
    fixed = {"welcome": str(d.get("welcome") or ""), "subscribe": str(d.get("subscribe") or ""),
             "hashtags": " ".join(d.get("hashtags") or [])}
    heads = {"chapters": "Chapters", "sources": "Sources", "music": "", "images": "Images"}
    blocks = []
    for sec in d.get("sections") or DEFAULTS["description"]["sections"]:
        body = (parts.get(sec) if sec in parts else fixed.get(sec, "")) or ""
        body = str(body).strip()
        if not body:
            continue
        h = heads.get(sec, "")
        if h and not body.lower().startswith(h.lower()):
            body = h + "\n" + body
        blocks.append(body)
    return "\n\n".join(blocks).strip() + "\n"


# ------------------------------------------------------------------ series types (per-playlist format exceptions)
# channel.yaml `series_types:` holds named overrides of this profile (e.g. `documentary` for "One Past, Two Memories": no
# "| Calm History for Bedtime" suffix, documentary tags, ~145 wpm, its own music bed and rules). A playlist opts in with
# `series_type: <name>`; every episode of that playlist is then checked and published with the merged profile. Since
# 2027-01-01 the channel default is the debate format; the calm playlists declare `series_type: calm` (series_types.calm
# holds the retired calm night-time profile), playlists without a series type get the debate profile.
def series_type_names(ch: Dict[str, Any]) -> List[str]:
    return sorted((ch.get("series_types") or {}).keys())


def for_series(ch: Dict[str, Any], series_type: Optional[str]) -> Dict[str, Any]:
    """The channel profile with the named series type merged over it (lists such as tags and rules are replaced).
    Unknown or empty names return ``ch`` unchanged; applying the same type twice is a no-op."""
    name = str(series_type or "").strip().lower()
    if not name or ch.get("_series_type") == name:
        return ch
    over = (ch.get("series_types") or {}).get(name)
    if not isinstance(over, dict):
        return ch
    out = _merge(ch, over)
    out["_series_type"] = name
    return out


def series_type_of(folder: str | Path, root: Optional[str | Path] = None) -> str:
    """The series type of the playlist an episode folder belongs to ('' when none). Looks the folder name up in
    playlists/*.yaml, then falls back to the playlist slug in its video.yaml `youtube.playlist`."""
    from . import playlists as pls
    folder = Path(folder)
    r = Path(root) if root else find_root(folder)
    try:
        pl = pls.playlist_of(folder.resolve().name, r)
        if not pl:
            vy = folder / "video.yaml"
            if vy.is_file():
                yt = (_yaml_load(vy.read_text(encoding="utf-8")) or {}).get("youtube") or {}
                slug = yt.get("playlist") if isinstance(yt, dict) else None
                pl = pls.load(str(slug), r) if slug else None
    except (OSError, ValueError):
        return ""
    return str((pl or {}).get("series_type") or "").strip().lower()


def for_episode(ch: Dict[str, Any], folder: Optional[str | Path], root: Optional[str | Path] = None) -> Dict[str, Any]:
    """The profile an episode is published with: the channel profile, plus its playlist's series type when it has one."""
    if not folder:
        return ch
    return for_series(ch, series_type_of(folder, root))
