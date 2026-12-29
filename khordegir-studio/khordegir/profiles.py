"""Export profiles (brand presets): one switch for every export setting of a channel.

A profile bundles the logo watermark (file, position, size, opacity, margin), intro/outro, music defaults, captions
(font, direction), theme, channel name/handle, end screen, quality (CRF), resolution and output folder. Built-ins:

* **Mazda Podcast** — English videos: the gold flame-crest "M" logo, theme ``mazda-media``, LTR captions.
* **Sleep Stories** — English "history stories for sleep" (slow, ~2 h narration): Background music switched on with
  the ``sleep`` preset (calm piano bed ``sleep-relaxing-piano``, constant ~-30 LUFS, no ducking, 5 s / 10 s fades,
  seamless 8 s loop crossfades). Chosen by hand (Studio → Export → Profile), never automatically by language. No logo yet.
* **Khordegir** — Persian / Farsi videos: theme ``khordegir-dark``, RTL captions (Vazirmatn). Its own logo is a
  placeholder until you set one (Studio → Export → Profile → Logo, or ``khordegir profiles --set-logo khordegir FILE``):
  no Khordegir channel logo ships in the repo, so its watermark stays off rather than showing another brand's logo.

Which profile: the project's override (chosen in the Studio, remembered per project) → else **auto** from the video's
language: the project's ``language:`` field if set, else detected from the narration (Persian/Arabic-script letters vs
Latin) → the language→profile map (Preferences; default fa→khordegir, en→mazda-media).

Layers (``effective_prefs``): global Studio prefs ⊕ the profile's export settings ⊕ the project's own overrides.

Stored in ``~/.khordegir/profiles.json`` (schema 1, atomic writes; missing keys of a newer profile format get their
defaults on read, so old files keep working).
"""
from __future__ import annotations

import copy
import json
import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .steps import atomic_write_json, config_dir

SCHEMA = 1
_LOCK = threading.RLock()

# every key a profile carries, with its default (a newly added key gets its default in old files)
PROFILE_DEFAULTS: Dict[str, Any] = {
    "name": "", "languages": [], "builtin": False,
    "logo": True, "logoFile": "", "logoPos": "br", "logoSize": 12.0, "logoOpacity": 0.35, "logoMargin": 2.5,
    "intro": "", "outro": "",
    "music": None, "musicTracks": "", "musicLevel": None, "musicDuck": None, "musicFadeIn": None, "musicFadeOut": None,
    "musicAuto": None, "musicStrength": "",
    "captionsFont": "", "captionsDirection": "ltr",
    "theme": "", "channelName": "", "channelHandle": "", "endScreen": True,
    "exportQuality": "smallest", "resolution": "1920x1080", "outputFolder": "",
    "note": "",
}
# profile key → Studio prefs key (the Export page reads prefs)
PREFS_KEYS = {"logo": "logo", "logoFile": "logoFile", "logoPos": "logoPos", "logoSize": "logoSize", "logoOpacity": "logoOpacity",
              "logoMargin": "logoMargin", "exportQuality": "exportQuality", "musicTracks": "musicTracks",
              "musicLevel": "musicLevel", "musicDuck": "musicDuck", "outputFolder": "exportFolder",
              "music": "music", "musicFadeIn": "musicFadeIn", "musicFadeOut": "musicFadeOut",
              "musicAuto": "musicAuto", "musicStrength": "musicStrength"}

BUILTINS: Dict[str, Dict[str, Any]] = {
    "mazda-media": {"name": "Mazda Podcast", "languages": ["en"], "builtin": True, "logo": True, "logoFile": "default",
                    "theme": "mazda-media", "captionsFont": "Inter", "captionsDirection": "ltr",
                    "channelName": "Mazda Podcast", "endScreen": True,
                    "note": "English videos · gold flame-crest M logo (assets/logos/mazda-media-512.png)"},
    "sleep-stories": {"name": "Sleep Stories", "languages": [], "builtin": True, "logo": False, "logoFile": "",
                      "captionsFont": "Inter", "captionsDirection": "ltr", "endScreen": True,
                      "music": True, "musicTracks": "sleep", "musicLevel": -14.0, "musicDuck": 0.0, "musicFadeIn": 5.0, "musicFadeOut": 10.0,
                      "musicAuto": False,  # a constant bed by design: the Smart mix would duck it
                      "note": "English sleep stories · calm piano bed at ~-30 LUFS, no ducking, long fades, loops to any length · credits in the description (see assets/music/MUSIC-LICENSES.md)"},
    "khordegir": {"name": "Khordegir", "languages": ["fa"], "builtin": True, "logo": False, "logoFile": "",
                  "theme": "khordegir-dark", "captionsFont": "Vazirmatn", "captionsDirection": "rtl",
                  "channelName": "Khordegir", "endScreen": True,
                  "note": "Persian / Farsi videos · RTL captions · LOGO NOT SET YET — choose your Khordegir logo (the watermark stays off until then)"},
}
DEFAULT_MAP = {"fa": "khordegir", "ar": "khordegir", "en": "mazda-media"}
LANG_NAMES = {"fa": "Persian", "ar": "Arabic", "en": "English"}


def store_path() -> Path:
    return config_dir() / "profiles.json"


# a profile saved before the Upload level stored the old default "high" in every profile, and one saved with x-qualityV 1
# the next default "upload": no choice of yours, so it reads as the new default, Smallest upload (a profile saved since
# carries x-qualityV 2 and keeps whatever you chose)
QUALITY_V = 2


def _norm(p: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(PROFILE_DEFAULTS)
    p = p or {}
    out.update({k: v for k, v in p.items() if k in PROFILE_DEFAULTS or k.startswith("x-")})
    v = p.get("x-qualityV") or 0
    if (v < 1 and p.get("exportQuality") == "high") or (v < 2 and p.get("exportQuality") == "upload"):
        out["exportQuality"] = PROFILE_DEFAULTS["exportQuality"]
    out["x-qualityV"] = QUALITY_V
    return out


def load() -> Dict[str, Any]:
    """{schema, profiles: {id: profile}, map: {lang: id}, projects: {abs project: id}} — built-ins always present (a
    built-in the user edited keeps the edits)."""
    with _LOCK:
        try:
            raw = json.loads(store_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = {}
        if not isinstance(raw, dict):
            raw = {}
        doc = {"schema": SCHEMA, "profiles": {}, "map": dict(DEFAULT_MAP), "projects": {}, "overrides": {}}
        doc["overrides"].update({k: v for k, v in (raw.get("overrides") or {}).items() if isinstance(v, dict)})
        doc["map"].update({k: v for k, v in (raw.get("map") or {}).items() if isinstance(v, str)})
        doc["projects"].update({k: v for k, v in (raw.get("projects") or {}).items() if isinstance(v, str)})
        for pid, p in BUILTINS.items():
            edits = {k: v for k, v in ((raw.get("profiles") or {}).get(pid) or {}).items() if k != "builtin"}
            doc["profiles"][pid] = _norm(dict(p, **edits))
            doc["profiles"][pid]["builtin"] = True
        for pid, p in (raw.get("profiles") or {}).items():
            if pid not in BUILTINS and isinstance(p, dict):
                doc["profiles"][pid] = _norm({**p, "builtin": False})
        return doc


def save(doc: Dict[str, Any]) -> None:
    with _LOCK:
        atomic_write_json(store_path(), {"schema": SCHEMA, "profiles": doc["profiles"], "map": doc["map"], "projects": doc["projects"],
                                         "overrides": doc.get("overrides") or {}})


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-") or "profile"


# ---------------------------------------------------------------- language detection
_ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
_LATIN = re.compile(r"[A-Za-z]")
_PERSIAN_ONLY = re.compile(r"[پچژگکی]")


def detect_text_language(text: str) -> Tuple[str, float]:
    """('fa'|'ar'|'en', confidence 0-1) from the share of Arabic-script vs Latin letters."""
    a, l = len(_ARABIC.findall(text or "")), len(_LATIN.findall(text or ""))
    if a + l == 0:
        return "", 0.0
    if a > l:
        # Persian unless the text is clearly Arabic (Arabic-only letters and none of the Persian-only ones)
        lang = "ar" if not _PERSIAN_ONLY.search(text) and re.search(r"[ةىإأ]", text) else "fa"
        return lang, round(a / (a + l), 3)
    return "en", round(l / (a + l), 3)


def project_text(pdir: Path) -> str:
    """Narration + titles of a project (video.yaml), without loading the whole project."""
    try:
        import yaml  # type: ignore
        y = yaml.safe_load((Path(pdir) / "video.yaml").read_text(encoding="utf-8")) or {}
    except Exception:
        return ""
    parts: List[str] = [str(y.get("title") or "")]
    for s in y.get("slides") or y.get("beats") or []:
        if isinstance(s, dict):
            for k in ("say", "title", "text", "headline", "subtitle"):
                if isinstance(s.get(k), str):
                    parts.append(s[k])
    return "\n".join(parts)


def project_language(pdir: Path) -> Tuple[str, str]:
    """(lang, how): the project's ``language:``/``lang:`` field, else detected from the narration."""
    try:
        import yaml  # type: ignore
        y = yaml.safe_load((Path(pdir) / "video.yaml").read_text(encoding="utf-8")) or {}
    except Exception:
        y = {}
    for k in ("language", "lang"):
        v = str(y.get(k) or "").strip().lower()
        if v:
            v = {"persian": "fa", "farsi": "fa", "english": "en", "arabic": "ar", "fa-ir": "fa", "en-us": "en", "en-gb": "en"}.get(v, v[:2])
            return v, "project language"
    lang, _conf = detect_text_language(project_text(pdir))
    return lang or "en", "detected" if lang else "default"


# ---------------------------------------------------------------- which profile
def resolve(pdir: Optional[Path], choice: Optional[str] = "auto", doc: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """{id, profile, auto, lang, reason, badge}. ``choice``: auto | <id> | none."""
    doc = doc or load()
    if choice and choice not in ("auto", "none") and choice in doc["profiles"]:
        return {"id": choice, "profile": doc["profiles"][choice], "auto": False, "reason": "chosen",
                "badge": doc["profiles"][choice]["name"]}
    if choice == "none":
        return {"id": "", "profile": None, "auto": False, "reason": "no profile", "badge": "No profile"}
    if pdir is not None:
        key = str(Path(pdir).resolve())
        ov = doc["projects"].get(key)
        if ov and ov in doc["profiles"]:
            return {"id": ov, "profile": doc["profiles"][ov], "auto": False, "reason": "chosen for this project",
                    "badge": doc["profiles"][ov]["name"] + " (this project)"}
    lang, how = project_language(pdir) if pdir is not None else ("en", "default")
    pid = doc["map"].get(lang) or next((i for i, p in doc["profiles"].items() if lang in (p.get("languages") or [])), None) or "mazda-media"
    if pid not in doc["profiles"]:
        pid = "mazda-media"
    lname = LANG_NAMES.get(lang, lang)
    why = f"{how} {lname}" if how == "detected" else f"{how}: {lname}"
    return {"id": pid, "profile": doc["profiles"][pid], "auto": True, "lang": lang, "reason": why,
            "badge": f"Auto: {doc['profiles'][pid]['name']} ({why})"}


def set_project_override(pdir: Path, pid: Optional[str]) -> Dict[str, Any]:
    """Remember the profile for this project (None / 'auto' = back to auto-detect)."""
    with _LOCK:
        doc = load()
        key = str(Path(pdir).resolve())
        if pid in (None, "", "auto"):
            doc["projects"].pop(key, None)
        else:
            if pid not in doc["profiles"]:
                raise ValueError(f"no profile {pid!r}")
            doc["projects"][key] = pid
        save(doc)
        return doc


def overrides(pdir: Optional[Path]) -> Dict[str, Any]:
    """This project's own export settings (on top of its profile)."""
    if pdir is None:
        return {}
    return dict(load().get("overrides", {}).get(str(Path(pdir).resolve())) or {})


def set_override(pdir: Path, key: str, value: Any) -> Dict[str, Any]:
    """Remember one export setting for this project only (None removes it: back to the profile's value)."""
    with _LOCK:
        doc = load()
        k = str(Path(pdir).resolve())
        ov = doc["overrides"].setdefault(k, {})
        if value is None:
            ov.pop(key, None)
        else:
            ov[key] = value
        if not ov:
            doc["overrides"].pop(k, None)
        save(doc)
        return ov


def clear_overrides(pdir: Path) -> None:
    """Reset to profile: drop this project's own export settings."""
    with _LOCK:
        doc = load()
        doc["overrides"].pop(str(Path(pdir).resolve()), None)
        save(doc)


# ---------------------------------------------------------------- applying a profile
def prefs_from_profile(profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The Studio prefs a profile sets (only keys it has a value for)."""
    if not profile:
        return {}
    out: Dict[str, Any] = {}
    for k, pk in PREFS_KEYS.items():
        v = profile.get(k)
        # a value still at the profile default is not a choice: your own Studio settings stay in charge of it
        if k == "logo":
            continue  # on/off stays your choice (Export → Logo); a profile only switches it off when it has no logo
        if v is None or v == "" or v == PROFILE_DEFAULTS.get(k):
            continue
        out[pk] = v
    if not profile.get("logo"):
        out["logo"] = False
    elif not profile.get("logoFile"):
        out["logo"] = False  # a profile without a logo file never borrows another brand's logo
    if profile.get("logoFile") == "default":
        out["logoFile"] = ""  # the bundled Mazda Podcast crest (watermark.DEFAULT_LOGO)
    return out


def effective_prefs(global_prefs: Dict[str, Any], pdir: Optional[Path], choice: Optional[str] = "auto",
                    project_overrides: Optional[Dict[str, Any]] = None) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """(prefs, resolved): global prefs ⊕ the profile ⊕ the project's own overrides."""
    r = resolve(pdir, choice)
    prefs = dict(global_prefs or {})
    prefs.update(prefs_from_profile(r["profile"]))
    prefs.update(overrides(pdir) if project_overrides is None else project_overrides)
    return prefs, r


def set_logo(pid: str, data: bytes, ext: str = ".png") -> Dict[str, Any]:
    """Store a profile's own logo in ~/.khordegir/profile-logos/ and switch its watermark on."""
    ext = ext.lower() if ext.lower() in (".png", ".webp", ".jpg", ".jpeg") else ".png"
    d = config_dir() / "profile-logos"
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{_slug(pid)}{ext}"
    from .steps import part_path
    tmp = part_path(f)
    tmp.write_bytes(data)
    import os as _os
    _os.replace(tmp, f)
    return update(pid, logoFile=str(f), logo=True)


def watermark_for(profile: Optional[Dict[str, Any]], pdir: Optional[Path]) -> Optional[Dict[str, Any]]:
    from . import watermark as wm
    p = prefs_from_profile(profile)
    if not profile or not p.get("logo", profile.get("logo")):
        return None
    try:
        return wm.from_prefs(dict(wm.DEFAULTS, **p), pdir or Path("."))
    except FileNotFoundError:
        return None


# ---------------------------------------------------------------- managing profiles
def create(name: str, base: Optional[str] = None, **fields: Any) -> str:
    with _LOCK:
        doc = load()
        pid = _slug(name)
        k = 2
        while pid in doc["profiles"]:
            pid = f"{_slug(name)}-{k}"; k += 1
        src = copy.deepcopy(doc["profiles"].get(base) or {}) if base else {}
        src.update(fields, name=name, builtin=False)
        doc["profiles"][pid] = _norm(src)
        save(doc)
        return pid


def duplicate(pid: str, name: Optional[str] = None) -> str:
    doc = load()
    if pid not in doc["profiles"]:
        raise ValueError(f"no profile {pid!r}")
    return create(name or doc["profiles"][pid]["name"] + " copy", base=pid)


def update(pid: str, **fields: Any) -> Dict[str, Any]:
    with _LOCK:
        doc = load()
        if pid not in doc["profiles"]:
            raise ValueError(f"no profile {pid!r}")
        doc["profiles"][pid] = _norm(dict(doc["profiles"][pid], **{k: v for k, v in fields.items() if k in PROFILE_DEFAULTS and k != "builtin"}))
        save(doc)
        return doc["profiles"][pid]


def rename(pid: str, name: str) -> Dict[str, Any]:
    return update(pid, name=name)


def delete(pid: str) -> None:
    with _LOCK:
        doc = load()
        if pid in BUILTINS:
            raise ValueError("a built-in profile cannot be deleted (duplicate it, or edit it)")
        doc["profiles"].pop(pid, None)
        doc["map"] = {k: v for k, v in doc["map"].items() if v != pid}
        doc["projects"] = {k: v for k, v in doc["projects"].items() if v != pid}
        save(doc)


def set_language(lang: str, pid: str) -> None:
    with _LOCK:
        doc = load()
        if pid not in doc["profiles"]:
            raise ValueError(f"no profile {pid!r}")
        doc["map"][str(lang).lower()[:5]] = pid
        save(doc)


def reset_map() -> Dict[str, str]:
    """Language → profile back to the built-in defaults (Persian/Arabic → Khordegir, English → Mazda Podcast)."""
    with _LOCK:
        doc = load()
        doc["map"] = dict(DEFAULT_MAP)
        save(doc)
        return dict(doc["map"])


def unmap(lang: str) -> None:
    """Forget a language you added (a built-in language goes back to its default)."""
    with _LOCK:
        doc = load()
        doc["map"].pop(str(lang).lower()[:5], None)
        save(doc)


def export_json(pid: str) -> Dict[str, Any]:
    doc = load()
    if pid not in doc["profiles"]:
        raise ValueError(f"no profile {pid!r}")
    p = dict(doc["profiles"][pid])
    p.pop("builtin", None)
    return {"khordegirProfile": 1, "id": pid, "profile": p}


def import_json(data: Any) -> str:
    if isinstance(data, str):
        data = json.loads(data)
    if not isinstance(data, dict) or not isinstance(data.get("profile"), dict):
        raise ValueError("not a Khordegir profile file (expects {khordegirProfile: 1, profile: {...}})")
    p = data["profile"]
    return create(str(p.get("name") or data.get("id") or "Imported"), **{k: v for k, v in p.items() if k in PROFILE_DEFAULTS and k != "name"})
