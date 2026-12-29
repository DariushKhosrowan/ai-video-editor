"""File → Open project: what the Projects dialog shows about each video folder, and which ones are pinned / archived.

Pinned and archived project names live in ``videos/.studio-projects.json`` (next to the projects, so every Studio
that opens one of them sees the same list)::

    {"schema": 1, "archived": ["old-video"], "pinned": ["medieval-christmas-en"]}

Archiving never moves or deletes anything: an archived project is only hidden from the default view of the dialog
and from File → Open recent (and shown under the dialog's *Archived* filter).

The per-project details (title, language, word count, runtime estimate, playlist + episode number + status,
thumbnail) are cheap reads of ``video.yaml`` and ``playlists/*.yaml``, cached by file mtime.
"""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .prefs_store import atomic_write_json

STORE_FILE = ".studio-projects.json"
ACTIONS = ("archive", "unarchive", "pin", "unpin")
WPM = {"en": 150, "fa": 130}           # spoken words per minute — a rough runtime estimate from the narration
THUMB_CANDIDATES = ("thumbnails/preview-320.jpg", "thumbnail.jpg", "thumbnail.png", "thumbnails/thumbnail.jpg")
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp")
_PERSIAN = re.compile(r"[\u0600-\u06FF]")
_lock = threading.Lock()
_meta_cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}


def is_project(d: Path) -> bool:
    return d.is_dir() and ((d / "video.yaml").is_file() or (d / "video.yml").is_file())


def check_name(videos: Path, name: str) -> Path:
    """``name`` must be a project folder right inside ``videos`` (no paths, no ``..``)."""
    name = str(name or "").strip()
    if not name or name != Path(name).name or name in (".", "..") or "/" in name or "\\" in name:
        raise ValueError(f"not a project name: {name!r}")
    d = (videos / name)
    if d.resolve().parent != videos.resolve() or not is_project(d):
        raise ValueError(f"no project {name!r} next to this one")
    return d


# ---------------------------------------------------------------- the archived / pinned store
def store_path(videos: Path) -> Path:
    return Path(videos) / STORE_FILE


def load_marks(videos: Path) -> Dict[str, List[str]]:
    p = store_path(videos)
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = {}
    if not isinstance(doc, dict):
        doc = {}
    out = {}
    for k in ("archived", "pinned"):
        v = doc.get(k)
        out[k] = sorted({str(x) for x in v if isinstance(x, str) and x and x == Path(x).name}) if isinstance(v, list) else []
    return out


def mark(videos: Path, name: str, action: str) -> Dict[str, List[str]]:
    """archive / unarchive / pin / unpin one project; returns the new store."""
    if action not in ACTIONS:
        raise ValueError(f"action must be one of {', '.join(ACTIONS)}")
    check_name(videos, name)
    key = "archived" if action.endswith("archive") else "pinned"
    with _lock:
        doc = load_marks(videos)
        s = set(doc[key])
        if action in ("archive", "pin"):
            s.add(name)
        else:
            s.discard(name)
        doc[key] = sorted(s)
        if action == "archive":  # an archived project is not pinned any more
            doc["pinned"] = [x for x in doc["pinned"] if x != name]
        atomic_write_json(store_path(videos), {"schema": 1, **doc})
        bak = store_path(videos).with_name(STORE_FILE + ".bak")
        try:
            bak.unlink()
        except OSError:
            pass
    return doc


def archived_paths(videos: Path) -> set:
    return {str((Path(videos) / n).resolve()) for n in load_marks(videos)["archived"]}


# ---------------------------------------------------------------- what the dialog shows about a project
def _lang(data: Dict[str, Any], title: str) -> str:
    lang = str(data.get("lang") or "").strip().lower()
    if lang:
        return lang
    theme = str(data.get("theme") or "")
    if theme.endswith("-fa") or theme == "khordegir-dark" or _PERSIAN.search(title):
        return "fa"
    return "en"


def _words(data: Dict[str, Any]) -> int:
    n = 0
    for s in data.get("slides") or []:
        if not isinstance(s, dict):
            continue
        say = s.get("say")
        if not say and isinstance(s.get("mascot"), dict):
            say = s["mascot"].get("say")
        if isinstance(say, str):
            n += len(say.split())
        for t in (s.get("dialogue") or {}).get("turns") or [] if isinstance(s.get("dialogue"), dict) else []:
            if isinstance(t, dict) and isinstance(t.get("say"), str):
                n += len(t["say"].split())
    return n


def thumb_of(d: Path) -> Optional[Path]:
    """A small picture for the row: a prepared preview / thumbnail, else the first picture in img/."""
    for c in THUMB_CANDIDATES:
        f = d / c
        if f.is_file():
            return f
    th = d / "thumbnails"
    if th.is_dir():
        for f in sorted(th.iterdir()):
            if f.suffix.lower() in IMG_EXT and f.is_file():
                return f
    img = d / "img"
    if img.is_dir():
        try:
            for f in sorted(img.iterdir()):
                if f.suffix.lower() in IMG_EXT and f.is_file():
                    return f
        except OSError:
            pass
    return None


def video_meta(d: Path) -> Dict[str, Any]:
    """title, lang, words, runtime estimate (seconds), slides — from video.yaml, cached by its mtime."""
    y = d / "video.yaml" if (d / "video.yaml").is_file() else d / "video.yml"
    try:
        mt = y.stat().st_mtime
    except OSError:
        return {"title": d.name, "lang": "", "words": 0, "runtime": 0, "slides": 0}
    key = str(y.resolve())
    hit = _meta_cache.get(key)
    if hit and hit[0] == mt:
        return dict(hit[1])
    try:
        from .project import load_yaml
        data = load_yaml(y.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 — a broken video.yaml still lists the folder
        data = {}
    yt = data.get("youtube") if isinstance(data.get("youtube"), dict) else {}
    title = str(yt.get("title") or data.get("title") or d.name).strip()
    lang = _lang(data, title)
    words = _words(data)
    out = {"title": title, "lang": lang, "words": words, "runtime": round(words / WPM.get(lang, 140) * 60) if words else 0,
           "slides": len(data.get("slides") or []) if isinstance(data.get("slides"), list) else 0}
    _meta_cache[key] = (mt, out)
    return dict(out)


def playlist_index(root: Path) -> Dict[str, Dict[str, Any]]:
    """slug → {playlist, playlist_title, episode (1-based), status, title} for every episode in playlists/*.yaml."""
    out: Dict[str, Dict[str, Any]] = {}
    pdir = Path(root) / "playlists"
    if not pdir.is_dir():
        return out
    try:
        from . import playlists as pls
        lists = pls.list_all(root)
    except Exception:  # noqa: BLE001 — a broken playlist file must not break File → Open project
        return out
    for pl in lists:
        for i, e in enumerate(pl.get("episodes") or [], 1):
            if e.get("slug") and e["slug"] not in out:
                out[e["slug"]] = {"playlist": pl.get("slug") or "", "playlist_title": pl.get("title") or "", "episode": i,
                                  "status": e.get("status") or "", "episode_title": e.get("title") or ""}
    return out


def derived_status(d: Path, words: int) -> str:
    """For a project in no playlist: recorded when it has a take or an export, else scripted / planned."""
    for sub in ("exports", "recordings"):
        f = d / sub
        if f.is_dir():
            try:
                if any(x.suffix.lower() in (".mp4", ".webm", ".mov") for x in f.iterdir()):
                    return "recorded"
            except OSError:
                pass
    return "scripted" if words else "planned"


def describe(d: Path, current: Path, marks: Dict[str, List[str]], plidx: Dict[str, Dict[str, Any]], mtime: float) -> Dict[str, Any]:
    m = video_meta(d)
    pl = plidx.get(d.name) or {}
    th = thumb_of(d)
    return {"name": d.name, "dir": str(d), "current": d.resolve() == current, "mtime": mtime,
            "template": d.name.startswith("_"), "title": m["title"], "lang": m["lang"], "words": m["words"],
            "runtime": m["runtime"], "slides": m["slides"],
            "playlist": pl.get("playlist") or "", "playlist_title": pl.get("playlist_title") or "",
            "episode": pl.get("episode") or 0,
            "status": pl.get("status") or derived_status(d, m["words"]), "status_from": "playlist" if pl else "folder",
            "archived": d.name in marks["archived"], "pinned": d.name in marks["pinned"],
            "thumb": str(th.relative_to(d)) if th else ""}
