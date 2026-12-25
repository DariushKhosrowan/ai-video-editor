"""Every finished video of an episode, remembered: file, date, duration, resolution, size and how it was made.

The registry is ``videos/<slug>/.khordegir-exports.json`` (paths relative to the episode, so the folder can move; it is
git-ignored). It is filled two ways:

* ``record()`` — called by ``khordegir finish`` (Studio → Export…) right after an MP4 is written, with the settings used
  (source take, slides as recorded / re-rendered, quality, Podcast voice, music, logo, profile);
* ``list_exports()`` — scans the episode for MP4s already on disk (``final.mp4``, ``exports/``, ``out/``, finished takes
  in ``recordings/``), probes the new ones (ffprobe), fills settings from the ``.provenance.json`` / music-credits
  sidecars when the registry has none, and drops entries whose file was deleted.

Raw takes (a file with its own ``.beats.json`` sidecar), ``.part.mp4`` temp files and the upload kit are not exports.
The newest full-length export is the default file to upload (Channel → Publish); Shorts (9:16) are listed but never
pre-selected.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

REG = ".khordegir-exports.json"
PATTERNS = ("final.mp4", "*.mp4", "exports/**/*.mp4", "out/**/*.mp4", "recordings/*.mp4", "render/**/*.mp4")
SKIP_DIRS = {"upload-kit", ".khordegir-jobs", ".parts", "golden", "slides", "clips"}
FINISHED_RX = re.compile(r"(final|crisp|music|voice|export|render|episode|master|youtube)", re.I)


def _reg_path(folder: Path) -> Path:
    return Path(folder) / REG


def _load(folder: Path) -> Dict[str, Any]:
    f = _reg_path(folder)
    if not f.is_file():
        return {"version": 1, "exports": {}}
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        d.setdefault("exports", {})
        return d
    except ValueError:
        return {"version": 1, "exports": {}}


def _save(folder: Path, d: Dict[str, Any]) -> None:
    from .steps import atomic_write_json
    try:
        atomic_write_json(_reg_path(folder), d)
    except OSError:
        pass


def _is_export(folder: Path, p: Path) -> bool:
    rel = p.relative_to(folder)
    if any(part in SKIP_DIRS or part.startswith(".") for part in rel.parts[:-1]):
        return False
    n = p.name
    if n.endswith(".part.mp4") or n.startswith((".moving-", ".")) or ".tmp" in n:
        return False
    if p.with_name(p.stem + ".beats.json").is_file():
        return False  # a raw take, not an export
    if rel.parts[0] == "recordings":
        return bool(FINISHED_RX.search(p.stem))
    return True


def scan(folder: Path) -> List[Path]:
    folder = Path(folder)
    seen, out = set(), []
    for pat in PATTERNS:
        for p in folder.glob(pat):
            if p.is_file() and p.suffix.lower() == ".mp4" and p.resolve() not in seen and _is_export(folder, p):
                seen.add(p.resolve())
                out.append(p)
    return out


def _probe(p: Path) -> Dict[str, Any]:
    from .youtube_preflight import probe
    m = probe(p)
    return {k: m[k] for k in ("duration", "width", "height", "vcodec", "fps", "acodec") if k in m}


def _settings_from_sidecars(p: Path) -> Dict[str, Any]:
    s: Dict[str, Any] = {}
    pv = p.with_name(p.stem + ".provenance.json")
    if pv.is_file():
        try:
            j = json.loads(pv.read_text(encoding="utf-8"))
            s["source"] = j.get("source", "")
            s["slides"] = j.get("slides", "")
        except ValueError:
            pass
    if p.with_name(p.stem + ".music-credits.txt").is_file() or p.stem.endswith("-music"):
        s["music"] = True
    if p.stem.endswith("-voice") or "-voice" in p.stem:
        s["voice"] = "Podcast voice"
    if "crisp" in p.stem:
        s.setdefault("slides", "re-rendered")
    if p.parent.name == "shorts" or re.match(r"short-\d+", p.stem):
        s["kind"] = "short"
    return s


def _kind(e: Dict[str, Any]) -> str:
    if (e.get("settings") or {}).get("kind") == "short":
        return "short"
    w, h = e.get("width") or 0, e.get("height") or 0
    return "short" if w and h and h > w else "full"


def record(video: str | Path, settings: Optional[Dict[str, Any]] = None, folder: Optional[str | Path] = None) -> Optional[Dict[str, Any]]:
    """Remember a freshly written export with the settings that made it. ``folder`` defaults to the episode the file
    lives in (the nearest parent with video.yaml)."""
    v = Path(video).resolve()
    if not v.is_file():
        return None
    if folder is None:
        folder = next((d for d in v.parents if (d / "video.yaml").is_file()), None)
        if folder is None:
            return None
    folder = Path(folder).resolve()
    try:
        rel = str(v.relative_to(folder))
    except ValueError:
        return None
    d = _load(folder)
    st = v.stat()
    e = {"file": rel, "size": st.st_size, "mtime": st.st_mtime, "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
         "settings": {**_settings_from_sidecars(v), **{k: x for k, x in (settings or {}).items() if x not in (None, "", [], {})}}}
    e.update(_probe(v))
    d["exports"][rel] = e
    _save(folder, d)
    if _kind(e) == "full":
        try:  # a finished full-length export of a playlist episode: → exported (forward only, never back)
            from . import playlists as _pls
            _pls.auto_status(folder, "exported")
        except Exception:  # noqa: BLE001 — bookkeeping never fails an export
            pass
    return e


def list_exports(folder: str | Path, probe: bool = True) -> List[Dict[str, Any]]:
    """Registry + disk, deleted files dropped, newest first. Each: file, path, name, date, size, duration, width, height,
    kind (full / short), settings, newest (the default upload choice), uploaded (youtube-upload.json names it)."""
    folder = Path(folder).resolve()
    d = _load(folder)
    reg = d["exports"]
    changed = False
    for rel in list(reg):
        if not (folder / rel).is_file():
            del reg[rel]
            changed = True
    for p in scan(folder):
        rel = str(p.relative_to(folder))
        st = p.stat()
        e = reg.get(rel)
        if e is None or e.get("size") != st.st_size or abs(float(e.get("mtime", 0)) - st.st_mtime) > 1:
            old_settings = (e or {}).get("settings") or {}
            e = {"file": rel, "size": st.st_size, "mtime": st.st_mtime, "settings": {**_settings_from_sidecars(p), **old_settings},
                 "recorded_at": (e or {}).get("recorded_at", "")}
            if probe:
                e.update(_probe(p))
            reg[rel] = e
            changed = True
    if changed:
        _save(folder, d)
    up = {}
    uf = folder / "youtube-upload.json"
    if uf.is_file():
        try:
            up = json.loads(uf.read_text(encoding="utf-8"))
        except ValueError:
            up = {}
    out = []
    for rel, e in reg.items():
        x = dict(e, path=str(folder / rel), name=Path(rel).name,
                 date=dt.datetime.fromtimestamp(e["mtime"], dt.timezone.utc).isoformat(timespec="seconds"))
        x["kind"] = _kind(x)
        x["uploaded"] = bool(up.get("video") and Path(rel).name == up.get("video"))
        if x["uploaded"]:
            x["url"] = up.get("url", "")
        out.append(x)
    out.sort(key=lambda x: -x["mtime"])
    first = next((x for x in out if x["kind"] == "full"), None)
    for x in out:
        x["newest"] = x is first
    return out


def default_export(folder: str | Path) -> Optional[Path]:
    for e in list_exports(folder):
        if e["newest"]:
            return Path(e["path"])
    return None


def resolve_choice(folder: str | Path, choice: str) -> Path:
    """A file the Studio may upload: only one of this episode's listed exports (never an arbitrary path)."""
    folder = Path(folder).resolve()
    for e in list_exports(folder, probe=False):
        if choice in (e["file"], e["path"], e["name"]):
            return Path(e["path"])
    raise ValueError(f"{choice} is not one of this episode's exports")


def _hms(s: float) -> str:
    s = int(round(s or 0))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def settings_text(st: Dict[str, Any]) -> str:
    bits = []
    if st.get("slides"):
        bits.append(f"slides {st['slides']}")
    if st.get("quality"):
        bits.append(str(st["quality"]))
    elif st.get("crf"):
        bits.append(f"CRF {st['crf']}")
    if st.get("voice"):
        bits.append(f"voice: {st['voice']}")
    if st.get("music"):
        bits.append("music" if st["music"] is True else f"music: {st['music']}")
    if st.get("logo"):
        bits.append("logo")
    if st.get("profile"):
        bits.append(f"profile {st['profile']}")
    if st.get("source"):
        bits.append(f"from {st['source']}")
    return " · ".join(bits) or "settings not recorded (found on disk)"


def describe(e: Dict[str, Any]) -> str:
    res = f"{e.get('width', '?')}×{e.get('height', '?')}" if e.get("width") else "?"
    return (f"{'★' if e.get('newest') else ' '} {e['file']:<48} {e['date'][:16].replace('T', ' ')}  {_hms(e.get('duration', 0)):>7}  "
            f"{res:>9}  {e['size'] / 1048576:7.1f} MB  {e['kind']:<5}  {settings_text(e.get('settings') or {})}"
            + ("  [uploaded]" if e.get("uploaded") else ""))
