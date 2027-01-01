"""One versioned store for the Studio's settings and its last state — in the user's config folder, not in a project.

    ~/.khordegir/prefs.json   {"schema": 2, "savedAt": <unix>, "prefs": {...every Studio preference...}}
    ~/.khordegir/state.json   {"schema": 1, "lastProject": "/abs/project", "recent": [...], "projects": {"/abs/project": {...}}}

(``KHORDEGIR_CONFIG_DIR`` moves the folder — the tests use it; on Windows it is ``%USERPROFILE%\\.khordegir``.)

* **prefs** are the truth for every page: the Studio keeps a cache in localStorage and writes here (debounced) on every
  change. Reading merges in the defaults the server knows (logo / voice / music / export) without ever overwriting a
  value the user set; unknown keys (newer app, page-only settings) are kept as they are.
* **migration**: older files are upgraded on read — schema 0 is the old flat ``<project>/studio-prefs.json`` (imported
  once, the first time no prefs.json exists), schema 1 is a wrapped dict without the v2 fixes. ``migrate`` is pure.
* **atomic writes**: write a temp file in the same folder, fsync, ``os.replace``; the previous good copy is kept as
  ``<file>.bak`` and used when the main file is unreadable (power loss mid-write on an old file system …).
* **state** (snapshot of the last session, per project): the beat the prompter/stage was on, the selected recording,
  which dialog/tab was open; plus ``recent`` — recently opened projects and recordings (max 10 each, missing ones pruned).
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

SCHEMA = 2
STATE_SCHEMA = 1
PROJECT_SCHEMA = 1
# Settings a project may keep for itself (View menu + prompter speed/font): ~/.khordegir/project-prefs.json
PROJECT_KEYS = ("layout", "split", "topH", "mirror", "nextLine", "thumb", "dictTap", "dictLine", "labels", "visualsOff",
                "fs", "font", "lh", "readRate", "readGap", "readStop")
RECENT_MAX = 10
ENV = "KHORDEGIR_CONFIG_DIR"
_LOCK = threading.RLock()


def config_dir() -> Path:
    d = os.environ.get(ENV)
    return Path(d).expanduser() if d else Path.home() / ".khordegir"


def server_defaults() -> Dict[str, Any]:
    """The defaults the server-side tools rely on (the page has the rest — fonts, keys, layout …)."""
    from . import branding, music, natural_look, voice_enhance, watermark
    d: Dict[str, Any] = {}
    d.update(watermark.DEFAULTS)
    d["readyBeforeTake"] = False  # Record → Run Ready check before every take (ready-check.js)
    d.update(natural_look.DEFAULTS)  # framing guide, camera lock, anti-flicker, room & echo reduction — all off
    d.update(branding.DEFAULTS)  # Channel branding (crest intro / lower-third / end screen), all off by default
    d.update(voice_enhance.PREFS_DEFAULTS)
    d.update(music.PREFS_DEFAULTS)
    d.update(music.VIBE_DEFAULTS)  # Vibe music while recording: the Studio's own setting, kept with the rest
    # Preferences → Performance (perf.py reads perfMode; the desktop app reads perfAppGpu before it starts)
    d.update({"perfMode": "auto", "perfAppGpu": "auto"})
    d.update({"exportSource": "auto", "exportVideo": "recorded", "exportQuality": "smallest", "exportExtras": "", "exportOpen": False,
              "exportWhenPlugged": False})
    return d


# ---------------------------------------------------------------- files
def atomic_write_json(path: Path, obj: Any) -> None:
    """Write ``obj`` as JSON so a reader sees the old file or the new one, never half of one."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(obj, ensure_ascii=False, indent=1).encode("utf-8")
    fd, tmp = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if path.is_file():  # keep the last good copy as <file>.bak (itself replaced atomically)
            try:
                old = path.read_bytes()
                json.loads(old.decode("utf-8"))
                bak_tmp = path.with_name(path.name + ".bak.tmp")
                bak_tmp.write_bytes(old)
                os.replace(bak_tmp, path.with_name(path.name + ".bak"))
            except (OSError, ValueError, UnicodeDecodeError):
                pass
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def read_json(path: Path) -> Optional[Any]:
    """The file's JSON, else its ``.bak``, else None."""
    for f in (Path(path), Path(path).with_name(Path(path).name + ".bak")):
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
    return None


# ---------------------------------------------------------------- prefs: migration + merge
def merge_defaults(user: Dict[str, Any], defaults: Dict[str, Any]) -> Dict[str, Any]:
    """Defaults fill only what is missing (nested dicts too); every user value and unknown key is kept."""
    out = dict(user or {})
    for k, v in (defaults or {}).items():
        if k not in out or out[k] is None and v is not None:
            out[k] = json.loads(json.dumps(v))
        elif isinstance(v, dict) and isinstance(out[k], dict):
            out[k] = merge_defaults(out[k], v)
    return out


def migrate(raw: Any) -> Dict[str, Any]:
    """Any older prefs document -> the current ``{"schema": 2, "savedAt", "prefs"}``. Pure; never drops a user value."""
    if not isinstance(raw, dict):
        return {"schema": SCHEMA, "savedAt": 0.0, "prefs": {}}
    if "schema" not in raw or not isinstance(raw.get("prefs"), dict):  # schema 0: the flat studio-prefs.json
        doc = {"schema": 0, "savedAt": float(raw.get("savedAt") or 0) if isinstance(raw.get("savedAt"), (int, float)) else 0.0,
               "prefs": {k: v for k, v in raw.items() if k not in ("schema", "savedAt")}}
    else:
        doc = {"schema": int(raw.get("schema") or 0), "savedAt": float(raw.get("savedAt") or 0), "prefs": dict(raw["prefs"])}
    p = doc["prefs"]
    if doc["schema"] < 1:
        # v0 -> v1: the old fixed 12 Mbps default became Auto (0) — only when the page never saw that change (perfV)
        if p.get("mbps") == 12 and not p.get("perfV"):
            p["mbps"] = 0
        doc["schema"] = 1
    if doc["schema"] < 2:
        # v1 -> v2: playlist stored as a list -> "a,b,c"; legacy voiceStrength (0-1) -> voiceAiMix (%) when that is unset
        if isinstance(p.get("musicTracks"), list):
            p["musicTracks"] = ",".join(str(x).strip() for x in p["musicTracks"] if str(x).strip())
        vs = p.get("voiceStrength")
        if isinstance(vs, (int, float)) and p.get("voiceAiMix") in (None, "auto"):
            p["voiceAiMix"] = round(float(vs) * 100)
        doc["schema"] = 2
    qv = p.get("exportQualityV") or 0
    if qv < 2:
        # Smallest upload became the default: the earlier defaults ("high" before v1, "upload" in v1) follow it, once
        # (the page sets exportQualityV too, so a level chosen since then stays)
        if (qv < 1 and p.get("exportQuality") == "high") or p.get("exportQuality") == "upload":
            p["exportQuality"] = "smallest"
        if p:
            p["exportQualityV"] = 2
    return doc


class PrefsStore:
    """prefs.json + state.json in ``folder`` (default: the user's config folder)."""

    def __init__(self, folder: Optional[Path] = None) -> None:
        self.folder = Path(folder) if folder else config_dir()

    @property
    def prefs_file(self) -> Path:
        return self.folder / "prefs.json"

    @property
    def state_file(self) -> Path:
        return self.folder / "state.json"

    # ---- prefs
    def load(self, legacy: Optional[Path] = None) -> Dict[str, Any]:
        """The stored document, migrated. ``legacy``: an old ``<project>/studio-prefs.json`` imported (once) when there is
        no prefs.json yet."""
        with _LOCK:
            raw = read_json(self.prefs_file)
            if raw is None and legacy is not None and Path(legacy).is_file():
                old = read_json(Path(legacy))
                if isinstance(old, dict) and old:
                    doc = migrate(old)
                    doc["savedAt"] = doc["savedAt"] or time.time()
                    doc["importedFrom"] = str(legacy)
                    atomic_write_json(self.prefs_file, doc)
                    return doc
            doc = migrate(raw)
            if raw is not None and (not isinstance(raw, dict) or raw.get("schema") != SCHEMA):
                atomic_write_json(self.prefs_file, doc)  # upgraded on disk once
            return doc

    def get(self, legacy: Optional[Path] = None) -> Dict[str, Any]:
        """The prefs, merged with the server defaults (stored values always win)."""
        return merge_defaults(self.load(legacy)["prefs"], server_defaults())

    def save(self, prefs: Dict[str, Any], saved_at: Optional[float] = None) -> Dict[str, Any]:
        if not isinstance(prefs, dict):
            raise ValueError("prefs must be an object")
        clean = {k: v for k, v in prefs.items() if k not in ("schema", "savedAt")}
        doc = {"schema": SCHEMA, "savedAt": float(saved_at or time.time()), "prefs": clean}
        with _LOCK:
            atomic_write_json(self.prefs_file, doc)
        return doc

    def reset(self, keys: Optional[List[str]] = None) -> Dict[str, Any]:
        """Back to the defaults (the old file stays as prefs.json.bak). ``keys``: only those (one Preferences
        section's "Reset to defaults"); the server defaults fill them in again on the next read."""
        if keys is None:
            return self.save({})
        with _LOCK:
            cur = self.load()
            drop = {str(k) for k in keys}
            p = {k: v for k, v in cur["prefs"].items() if k not in drop}
            if "keys" in cur["prefs"] and any(k.startswith("keys.") for k in drop) and isinstance(cur["prefs"]["keys"], dict):
                p["keys"] = {k: v for k, v in cur["prefs"]["keys"].items() if f"keys.{k}" not in drop}
            return self.save(p)

    def export_doc(self) -> Dict[str, Any]:
        doc = self.load()
        return {"app": "khordegir-studio", "kind": "prefs", **doc, "projectPrefs": self.all_project_prefs()}

    def import_doc(self, doc: Any) -> Dict[str, Any]:
        if not isinstance(doc, dict):
            raise ValueError("not a settings file")
        if doc.get("kind") not in (None, "prefs") or (doc.get("app") not in (None, "khordegir-studio")):
            raise ValueError("this file is not Khordegir Studio settings")
        pp = doc.get("projectPrefs")
        m = migrate({k: v for k, v in doc.items() if k not in ("app", "kind", "projectPrefs")})
        if isinstance(pp, dict):
            for proj, view in pp.items():
                if isinstance(view, dict):
                    self.save_project_prefs(Path(proj), view)
        return self.save(m["prefs"])

    # ---- per-project View + prompter settings (they win over the global prefs for that project only)
    @property
    def project_prefs_file(self) -> Path:
        return self.folder / "project-prefs.json"

    def all_project_prefs(self) -> Dict[str, Dict[str, Any]]:
        raw = read_json(self.project_prefs_file)
        projects = raw.get("projects") if isinstance(raw, dict) and isinstance(raw.get("projects"), dict) else {}
        return {k: {kk: vv for kk, vv in v.items() if kk in PROJECT_KEYS} for k, v in projects.items() if isinstance(v, dict)}

    def project_prefs(self, project: Path) -> Dict[str, Any]:
        return dict(self.all_project_prefs().get(str(Path(project).resolve())) or {})

    def save_project_prefs(self, project: Path, view: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """``view`` = this project's own View/prompter settings (only PROJECT_KEYS are kept); None or {} = use the
        global ones again (Reset to my defaults)."""
        key = str(Path(project).resolve())
        clean = {k: v for k, v in (view or {}).items() if k in PROJECT_KEYS}
        with _LOCK:
            allp = self.all_project_prefs()
            if clean:
                allp[key] = clean
            else:
                allp.pop(key, None)
            atomic_write_json(self.project_prefs_file, {"schema": PROJECT_SCHEMA, "savedAt": time.time(), "projects": allp})
        return clean

    # ---- state: last session per project + recent
    def state(self) -> Dict[str, Any]:
        raw = read_json(self.state_file)
        st = raw if isinstance(raw, dict) else {}
        st.setdefault("schema", STATE_SCHEMA)
        st["recent"] = [r for r in st.get("recent") or [] if isinstance(r, dict) and r.get("path")]
        st["projects"] = st.get("projects") if isinstance(st.get("projects"), dict) else {}
        return st

    def _write_state(self, st: Dict[str, Any]) -> None:
        st["schema"] = STATE_SCHEMA
        atomic_write_json(self.state_file, st)

    def snapshot(self, project: Path) -> Dict[str, Any]:
        s = self.state()["projects"].get(str(Path(project).resolve()))
        return dict(s) if isinstance(s, dict) else {}

    def save_snapshot(self, project: Path, snap: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(snap, dict):
            raise ValueError("snapshot must be an object")
        key = str(Path(project).resolve())
        allowed = {k: v for k, v in snap.items() if k in SNAPSHOT_KEYS}
        with _LOCK:
            st = self.state()
            cur = st["projects"].get(key) if isinstance(st["projects"].get(key), dict) else {}
            cur.update(allowed)
            cur["savedAt"] = time.time()
            st["projects"][key] = cur
            st["lastProject"] = key
            # keep the snapshots of the 30 most recent projects
            if len(st["projects"]) > 30:
                keep = sorted(st["projects"].items(), key=lambda kv: kv[1].get("savedAt", 0) if isinstance(kv[1], dict) else 0)[-30:]
                st["projects"] = dict(keep)
            self._write_state(st)
        return cur

    def touch_recent(self, kind: str, path: Path, name: str = "", project: Optional[Path] = None) -> None:
        if kind not in ("project", "recording"):
            raise ValueError(f"unknown recent kind {kind!r}")
        p = str(Path(path).resolve())
        entry = {"kind": kind, "path": p, "name": name or Path(p).name, "at": time.time()}
        if project is not None:
            entry["project"] = str(Path(project).resolve())
        with _LOCK:
            st = self.state()
            rest = [r for r in st["recent"] if not (r.get("kind") == kind and r.get("path") == p)]
            st["recent"] = [entry] + rest
            if kind == "project":
                st["lastProject"] = p
            st["recent"] = _cap(st["recent"])
            self._write_state(st)

    def recent(self) -> List[Dict[str, Any]]:
        """Recent entries whose file or folder still exists (the missing ones are pruned from the file too), newest first."""
        with _LOCK:
            st = self.state()
            alive = [r for r in st["recent"] if _exists(r)]
            if len(alive) != len(st["recent"]):
                st["recent"] = alive
                self._write_state(st)
            # newest first, whatever order an older file kept them in
            return sorted(alive, key=lambda r: -float(r.get("at") or 0))

    def clear_recent(self) -> None:
        with _LOCK:
            st = self.state()
            st["recent"] = []
            self._write_state(st)

    def last_project(self) -> Optional[Path]:
        p = self.state().get("lastProject")
        if p and _exists({"kind": "project", "path": p}):
            return Path(p)
        for r in self.recent():
            if r["kind"] == "project":
                return Path(r["path"])
        return None


# what a snapshot may hold (never mid-recording state: no takes in progress, no countdowns, no device handles)
SNAPSHOT_KEYS = ("beat", "recording", "dialog", "prefsTab", "exportSource", "exportPick", "exportName", "timelineAt", "voiceFileOff")


def _exists(r: Dict[str, Any]) -> bool:
    p = Path(str(r.get("path") or ""))
    if r.get("kind") == "project":
        return (p / "video.yaml").is_file() or (p / "video.yml").is_file()
    return p.is_file()


def _cap(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out, n = [], {"project": 0, "recording": 0}
    for r in items:
        k = r.get("kind")
        if k in n and n[k] < RECENT_MAX:
            n[k] += 1
            out.append(r)
    return out
