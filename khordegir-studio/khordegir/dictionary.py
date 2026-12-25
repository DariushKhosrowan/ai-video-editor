"""Offline English dictionary for the Studio prompter (tap a word), with optional English→Persian extras.

Everything runs on this machine after a one-time ``python3 -m khordegir dictionary --install`` that downloads the data
into ``~/.cache/khordegir/dictionary/`` (``KHORDEGIR_CACHE`` moves it), checks each file's SHA-256 and test-looks-up a
few words. The default install is **English only** (WordNet + CMUdict + the v2 simple-definition and picture packs, ~34 MB download); ``--with-persian`` adds the
Persian dictionaries and the sentence translator (~143 MB more). Sources (all open; see LICENSES):

* **Open English WordNet 2024** (``wn`` package, lexicon ``oewn:2024``, CC BY 4.0) — part of speech, definitions,
  examples, synonyms, antonyms; lemmatisation (``running`` → ``run``) with wn's Morphy.
* **CMU Pronouncing Dictionary** (cmusphinx/cmudict, BSD-2-Clause; 135k words) — IPA (US), converted from ARPAbet.

Learner extras (part of the default install, v2 data packs built by ``tools/build_dictionary_v2.py`` and published as
assets of the GitHub release ``dictionary-data-v2``, SHA-256 pinned below):

* **Simple definitions** (``en-simple.sqlite``, ~18 MB download): Simple English Wiktionary (kaikki.org wiktextract,
  CC BY-SA 4.0) first, English Wiktionary glosses (kaikki.org, CC BY-SA 4.0) where Simple Wiktionary lacks the word or
  a part of speech, an inflection index (ran → run) and a frequency band (wordfreq data, CC BY-SA 4.0). Fully offline.
* **Pictures** (``en-pictures.sqlite``): per WordNet sense — Wikidata items with a WordNet 3.1 synset ID (P8814) and an
  image (P18), mapped to OEWN 2024 through CILI; only public-domain / CC files, with author + licence. The index is
  offline; the images load from Wikimedia Commons (thumbnails) when online. OpenMoji icons (CC BY-SA 4.0) are stored
  in the pack for an offline picture where an emoji matches the sense.

Optional (``--with-persian``; the Studio shows them only with Preferences → Prompter → "Show Persian translations"):

* **English–Persian Dictionary v3.1** (shahabahreini, MIT; 164k entries) — the Persian meanings of single words.
* **koreader-dicts en-fa v1.5.0** (English Wiktionary via kaikki.org + PWN 3.0, CC BY-SA 4.0) — IPA, and Persian
  meanings for words the first one lacks.
* **Argos Translate en→fa 1.5** model (OPUS-trained, run directly with CTranslate2 + SentencePiece, both MIT) — whole
  phrases and sentences, and a last resort for single words. argostranslate's own runtime is not needed (it pulls in
  stanza + torch, ~1-2 GB, and an AGPL sentence splitter); a simple sentence splitter is used instead.

The live server exposes ``GET /dict?word=…`` (alias ``/live/dict``), ``GET /translate?text=…&to=fa`` (alias
``/live/translate``) and ``GET /live/dict/status``; errors are JSON with a ``hint`` naming the install command.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import html
import io
import json
import os
import re
import shutil
import sqlite3
import struct
import threading
import time
import urllib.parse
import urllib.request
import zipfile
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Optional

INSTALL_CMD = "python3 -m khordegir dictionary --install"
WN_LEXICON = "oewn:2024"
ARGOS_DIR = "translate-en_fa-1_5"
MAX_TRANSLATE = 2000
DATA_RELEASE = "https://github.com/DariushKhosrowan/ai-video-editor/releases/download/dictionary-data-v2"
COMMONS = "https://commons.wikimedia.org/wiki/"
THUMB_W, FULL_W = 330, 1280  # Wikimedia's standard thumbnail steps

SOURCES: Dict[str, Dict[str, Any]] = {
    "fa_mit": {
        "file": "English-Persian.v3.1.tsv",
        "url": "https://github.com/shahabahreini/English-Persian-Dictionary/releases/download/v3.1.0/English-Persian.v3.1.tsv",
        "sha256": "4301b77a73dd476c61937d16fdc0ed5c859495da49779aa18df1b12d65ad45d2", "size": 17899907,
        "license": "MIT (shahabahreini/English-Persian-Dictionary v3.1; upstream hossein1376, MIT)",
    },
    "fa_wikt": {
        "file": "koreader-en-fa.zip",
        "url": "https://github.com/DanielGregorini/koreader-dicts/releases/download/v1.5.0/en-fa.zip",
        "sha256": "afb7ca8586bc0178acea8c8bafb64c77cc2b7591981855bf7e33299696fe71a8", "size": 1346652,
        "license": "CC BY-SA 4.0 (English Wiktionary via kaikki.org; Princeton WordNet 3.0)",
    },
    "argos": {
        "file": "translate-en_fa-1_5.argosmodel",
        "url": "https://argos-net.com/v1/translate-en_fa-1_5.argosmodel",
        "sha256": "9960466e7c3ea1732ef8a2260e8f25581498e9b4c3319b442ee1ea8ba0264466", "size": 124013736,
        "license": "Argos Translate model package (argosopentech; trained on OPUS corpora — see its README.md)",
    },
    "cmudict": {
        "file": "cmudict.dict",
        "url": "https://raw.githubusercontent.com/cmusphinx/cmudict/74790861f652b15e4ac49015a90074ad62a27690/cmudict.dict",
        "sha256": "81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22", "size": 3618488,
        "license": "BSD-2-Clause (CMU Pronouncing Dictionary, Carnegie Mellon University; cmusphinx/cmudict @7479086)",
    },
    "wordnet": {"license": "CC BY 4.0 (Open English WordNet 2024, via the MIT-licensed wn package)"},
    "simple": {
        "file": "en-simple.sqlite.gz", "unpacked": "en-simple.sqlite",
        "url": f"{DATA_RELEASE}/en-simple.sqlite.gz",
        "sha256": "92c5bb1259119ab9fc3e9ca817860cb72820c1e57145a735e82fd8a1ca4b70ce", "size": 15420374,
        "unpacked_sha256": "8c148a23dc688fd5cf1f7ec091a95ce7a650d99836a5c720c59429f8de11c9ce", "unpacked_size": 52867072,
        "license": "CC BY-SA 4.0 (Simple English Wiktionary + English Wiktionary via kaikki.org/wiktextract; wordfreq data CC BY-SA 4.0)",
    },
    "pictures": {
        "file": "en-pictures.sqlite.gz", "unpacked": "en-pictures.sqlite",
        "url": f"{DATA_RELEASE}/en-pictures.sqlite.gz",
        "sha256": "bd052fe8e33df4d08de073c338c88aca81bdefef0d0780d43e34cafb3211271b", "size": 2288573,
        "unpacked_sha256": "0706e6de30a0ea8045599e50e921fcf440338c7cb068f2eb73586750aeb34c1f", "unpacked_size": 5992448,
        "license": "index: CC0 (Wikidata) + CC BY 4.0 (CILI); images: each file's own PD / CC licence (Wikimedia Commons); icons CC BY-SA 4.0 (OpenMoji)",
    },
}

_lock = threading.RLock()
_wn: Dict[str, Any] = {}
_db: Dict[str, sqlite3.Connection] = {}
_mt: Dict[str, Any] = {}
_lru: "OrderedDict[str, Any]" = OrderedDict()
LRU_MAX = 2000


class NotInstalled(RuntimeError):
    """The offline data for this request is not installed yet."""


def cache_root() -> Path:
    return Path(os.environ.get("KHORDEGIR_CACHE") or Path.home() / ".cache" / "khordegir")


def data_dir() -> Path:
    return Path(os.environ.get("KHORDEGIR_DICT_DIR") or cache_root() / "dictionary")


def _db_path() -> Path:
    return data_dir() / "en-fa.sqlite"


def _cache_db_path() -> Path:
    return data_dir() / "cache.sqlite"


def _ipa_db_path() -> Path:
    return data_dir() / "en-ipa.sqlite"


def _pack_path(key: str) -> Path:
    return data_dir() / SOURCES[key]["unpacked"]


def simple_ready() -> bool:
    return _pack_path("simple").is_file() and (data_dir() / "en-simple.ok").is_file()


def pictures_ready() -> bool:
    return _pack_path("pictures").is_file() and (data_dir() / "en-pictures.ok").is_file()


def _argos_path() -> Path:
    return data_dir() / "argos" / ARGOS_DIR


def reset() -> None:
    """Forget loaded models and caches (tests; after an install)."""
    with _lock:
        for c in _db.values():
            try:
                c.close()
            except Exception:
                pass
        _db.clear(); _wn.clear(); _mt.clear(); _lru.clear()


# ---------------------------------------------------------------- status
def _mods() -> Dict[str, bool]:
    out = {}
    for m in ("wn", "ctranslate2", "sentencepiece"):
        try:
            __import__(m)
            out[m] = True
        except ImportError:
            out[m] = False
    return out


def wordnet_ready() -> bool:
    return (data_dir() / "wn" / "wn.db").is_file() and (data_dir() / "wn" / "ok").is_file()


def ipa_ready() -> bool:
    return _ipa_db_path().is_file() and (data_dir() / "en-ipa.ok").is_file()


def fa_ready() -> bool:
    return _db_path().is_file() and (data_dir() / "en-fa.ok").is_file()


def argos_ready() -> bool:
    a = _argos_path()
    return (a / "model" / "model.bin").is_file() and (a / "sentencepiece.model").is_file()


def status() -> Dict[str, Any]:
    m = _mods()
    st = {
        "pictureCache": img_cache_stats(),
        "dir": str(data_dir()),
        "wordnet": wordnet_ready() and m["wn"],
        "ipa": ipa_ready(),
        "persian_dictionary": fa_ready(),
        "translator": argos_ready() and m["ctranslate2"] and m["sentencepiece"],
        "simple": simple_ready(),
        "pictures": pictures_ready(),
        "packages": m,
    }
    st["ok"] = bool(st["wordnet"] or st["persian_dictionary"] or st["translator"])
    st["english"] = bool(st["wordnet"] and st["ipa"])  # what the popup needs
    st["persian"] = bool(st["persian_dictionary"] and st["translator"])  # optional (--with-persian)
    st["learner"] = bool(st["simple"] and st["pictures"])  # v2: simple definitions + the picture index
    st["complete"] = bool(st["english"] and st["learner"])
    for k in ("simple", "pictures"):
        if st[k]:
            st[k + "_stats"] = pack_stats(k)
    if not st["complete"]:
        missing = [k for k, v in m.items() if not v and k == "wn"]
        st["hint"] = ("python3 -m khordegir setup  (installs wn into .venv), then " if missing else "") + INSTALL_CMD
    return st


def _need(what: str, persian: bool = False) -> NotInstalled:
    m = [k for k, v in _mods().items() if not v and (persian or k == "wn")]
    pip = ("python3 -m khordegir setup && " if m == ["wn"] else f".venv/bin/python -m pip install {' '.join(m)} && ") if m else ""
    return NotInstalled(f"The offline {what} is not installed — run once: {pip}{INSTALL_CMD}{' --with-persian' if persian else ''}")


# ---------------------------------------------------------------- loaders
def _wordnet():
    with _lock:
        if "en" in _wn:
            return _wn["en"]
        if not wordnet_ready():
            raise _need("English dictionary (WordNet)")
        try:
            import wn  # type: ignore
            from wn.morphy import Morphy  # type: ignore
        except ImportError:
            raise _need("English dictionary (WordNet)")
        wn.config.data_directory = str(data_dir() / "wn")
        # The Studio server answers each request on its own thread; wn pools one sqlite connection, which by
        # default refuses use from any other thread. Every wn call here runs under _lock, so sharing it is safe.
        wn.config.allow_multithreading = True
        en = wn.Wordnet(WN_LEXICON)  # exact lookups; Morphy only proposes the base forms
        _wn["morphy"] = Morphy()  # unbound: instant (bound to the lexicon it indexes every lemma, ~5 s); forms are checked below
        _wn["en"] = en
        return en


def _fa_db() -> sqlite3.Connection:
    with _lock:
        if "fa" not in _db:
            if not fa_ready():
                raise _need("English–Persian dictionary", True)
            _db["fa"] = sqlite3.connect(f"file:{_db_path()}?mode=ro", uri=True, check_same_thread=False)
        return _db["fa"]


def _cache_db() -> Optional[sqlite3.Connection]:
    with _lock:
        if "cache" not in _db:
            try:
                data_dir().mkdir(parents=True, exist_ok=True)
                c = sqlite3.connect(str(_cache_db_path()), check_same_thread=False)
                c.execute("CREATE TABLE IF NOT EXISTS tr (k TEXT PRIMARY KEY, v TEXT, at REAL)")
                _db["cache"] = c
            except sqlite3.Error:
                return None
        return _db["cache"]


def _translator():
    with _lock:
        if "tr" in _mt:
            return _mt["tr"], _mt["sp"]
        if not argos_ready():
            raise _need("translator (Argos en→fa model)", True)
        try:
            import ctranslate2  # type: ignore
            import sentencepiece  # type: ignore
        except ImportError:
            raise _need("translator (Argos en→fa model)", True)
        a = _argos_path()
        _mt["tr"] = ctranslate2.Translator(str(a / "model"), device="cpu", inter_threads=1,
                                           intra_threads=max(1, min(4, os.cpu_count() or 1)))
        _mt["sp"] = sentencepiece.SentencePieceProcessor(model_file=str(a / "sentencepiece.model"))
        return _mt["tr"], _mt["sp"]


def _pack_db(key: str) -> Optional[sqlite3.Connection]:
    with _lock:
        if key not in _db:
            if not (simple_ready() if key == "simple" else pictures_ready()):
                return None
            _db[key] = sqlite3.connect(f"file:{_pack_path(key)}?mode=ro", uri=True, check_same_thread=False)
        return _db[key]


def pack_stats(key: str) -> Dict[str, str]:
    c = _pack_db(key)
    if c is None:
        return {}
    with _lock:
        try:
            return dict(c.execute("SELECT k, v FROM meta").fetchall())
        except sqlite3.Error:
            return {}


# ---------------------------------------------------------------- simple definitions (Simple English Wiktionary first)
LEVELS = ((5.0, "very common"), (4.0, "common"), (3.0, "less common"), (0.01, "rare"))


def level_of(zipf: Optional[float]) -> Dict[str, Any]:
    """wordfreq Zipf frequency → a learner band (very common ≥ 5, common ≥ 4, less common ≥ 3, rare)."""
    if zipf is None or zipf <= 0:
        return {}
    for lo, band in LEVELS:
        if zipf >= lo:
            return {"zipf": round(float(zipf), 2), "band": band}
    return {}


SIMPLE_SRC = {"simple": "Simple English Wiktionary (CC BY-SA 4.0)", "wikt": "English Wiktionary (CC BY-SA 4.0)"}


def _simple_row(word: str):
    c = _pack_db("simple")
    if c is None:
        return None
    with _lock:
        r = c.execute("SELECT word, simple, wikt, zipf FROM entry WHERE word = ?", (word,)).fetchone()
        if not r:
            f = c.execute("SELECT word FROM form WHERE form = ?", (word,)).fetchone()
            if f:
                r = c.execute("SELECT word, simple, wikt, zipf FROM entry WHERE word = ?", (f[0],)).fetchone()
    return r


def simple_entry(word: str, lemmas: Optional[List[str]] = None) -> Dict[str, Any]:
    """Learner definitions for a word: its base form first (running → run), then the word itself.
    → {simple: [{pos, word, source, senses: [{id, pos, definition, examples, labels}]}], level, form}"""
    out: Dict[str, Any] = {"simple": [], "level": {}}
    seen = set()
    own = _simple_row(word)
    c = _pack_db("simple")
    with _lock:
        known = c.execute("SELECT word FROM form WHERE form = ?", (word,)).fetchone() if c is not None else None
    if own is not None and own[0] == word and own[1] and not known:
        lemmas = []  # "news" has its own Simple entry: not "new" + s
    for form in dict.fromkeys(list(lemmas or []) + [word]):
        r = _simple_row(form)
        if not r or r[0] in seen:
            continue
        seen.add(r[0])
        if not out["level"]:
            out["level"] = level_of(r[3] if form == word or r[0] == word else _zipf(word) or r[3])
        for col, src in ((1, "simple"), (2, "wikt")):
            for g in json.loads(r[col]) if r[col] else []:
                senses = [{"id": f"{src}:{r[0]}:{g['pos']}:{i}", "pos": g["pos"], "definition": x.get("d", ""),
                           "examples": list(x.get("x") or [])[:2], "labels": list(x.get("t") or [])[:3]}
                          for i, x in enumerate(g.get("senses") or []) if x.get("d")]
                if senses:
                    out["simple"].append({"pos": g["pos"], "word": g.get("word") or r[0], "lemma": r[0], "source": src,
                                          "source_name": SIMPLE_SRC[src], "senses": senses})
    out["simple"] = out["simple"][:6]
    return out


def _zipf(word: str) -> Optional[float]:
    c = _pack_db("simple")
    if c is None:
        return None
    with _lock:
        r = c.execute("SELECT zipf FROM headword WHERE word = ?", (word,)).fetchone()
    return r[0] if r else None


def suggest(prefix: str, limit: int = 8) -> List[str]:
    """Offline autocomplete: headwords starting with ``prefix`` (the exact word first, then the most frequent)."""
    p = re.sub(r"\s+", " ", str(prefix or "").replace("’", "'")).strip().lower()
    limit = max(1, min(30, int(limit or 8)))
    if not p or len(p) > 50:
        return []
    c = _pack_db("simple")
    with _lock:
        if c is not None:
            rows = c.execute("SELECT word, zipf FROM (SELECT word, zipf FROM headword WHERE word >= ? AND word < ? LIMIT 20000) "
                             "ORDER BY (word = ?) DESC, (instr(word, ' ') > 0), zipf DESC, length(word), word LIMIT ?", (p, p + "\uffff", p, limit)).fetchall()
            return [r[0] for r in rows]
        ic = _ipa_db()
        if ic is None:
            return []
        rows = ic.execute("SELECT word FROM ipa WHERE word >= ? AND word < ? ORDER BY length(word), word LIMIT ?",
                          (p, p + "\uffff", limit)).fetchall()
    return [r[0] for r in rows]


# ---------------------------------------------------------------- pictures (per WordNet sense)
def commons_urls(file: str) -> Dict[str, str]:
    q = urllib.parse.quote(file.replace(" ", "_"), safe="")
    return {"thumb": f"{COMMONS}Special:FilePath/{q}?width={THUMB_W}", "full": f"{COMMONS}Special:FilePath/{q}?width={FULL_W}",
            "page": f"{COMMONS}File:{q}"}


def pictures_for(synset_ids: List[str]) -> Dict[str, Dict[str, Any]]:
    """{synset id: {"pictures": [...], "emoji": {...}}} for the senses that have any."""
    c = _pack_db("pictures")
    out: Dict[str, Dict[str, Any]] = {}
    if c is None or not synset_ids:
        return out
    ids = list(dict.fromkeys(synset_ids))
    marks = ",".join("?" * len(ids))
    with _lock:
        pics = c.execute(f"SELECT synset, file, item, w, h, licence, licence_url, artist FROM pic WHERE synset IN ({marks}) ORDER BY synset, n", ids).fetchall()
        emo = c.execute(f"SELECT synset, hex, name FROM emoji WHERE synset IN ({marks})", ids).fetchall()
    for sid, f, item, w, h, lic, lurl, artist in pics:
        out.setdefault(sid, {}).setdefault("pictures", []).append(dict(
            commons_urls(f), file=f, w=w, h=h, licence=lic or "", licence_url=lurl or "", artist=artist or "",
            wikidata=f"https://www.wikidata.org/wiki/{item}" if item else "",
            credit=f"{artist or 'Unknown author'} · {lic} · Wikimedia Commons"))
    for sid, hx, name in emo:
        out.setdefault(sid, {})["emoji"] = {"hex": hx, "name": name, "url": f"/live/dict/emoji/{hx}.svg",
                                            "credit": "OpenMoji (CC BY-SA 4.0)"}
    return out


# ---------------------------------------------------------------- picture cache (Wikimedia images, saved once)
# Each picture the dictionary or Word Play shows is downloaded once and kept on disk; later it is served from the disk
# (no data used, works offline too). Least-recently-used files are pruned when the cache passes its size cap.
IMG_HOSTS = ("commons.wikimedia.org", "upload.wikimedia.org")
IMG_CACHE_MAX = int(os.environ.get("KHORDEGIR_IMG_CACHE_MB") or 500) * 1024 * 1024
IMG_MAX_FILE = 15 * 1024 * 1024
_img_lock = threading.Lock()
_img_fetching: Dict[str, threading.Lock] = {}
_IMG_TYPES = ((b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG", "image/png"), (b"GIF8", "image/gif"), (b"RIFF", "image/webp"))


def img_cache_dir() -> Path:
    return data_dir() / "img-cache"


def _img_type(data: bytes) -> str:
    for magic, t in _IMG_TYPES:
        if data.startswith(magic):
            return t
    head = data[:512].lstrip().lower()
    return "image/svg+xml" if head.startswith(b"<?xml") or head.startswith(b"<svg") else "application/octet-stream"


def img_allowed(url: str) -> bool:
    try:
        u = urllib.parse.urlsplit(str(url or ""))
    except ValueError:
        return False
    return u.scheme == "https" and (u.hostname or "") in IMG_HOSTS


def img_cache_stats() -> Dict[str, Any]:
    d = img_cache_dir()
    files = [f for f in d.glob("*.img")] if d.is_dir() else []
    return {"dir": str(d), "files": len(files), "bytes": sum(f.stat().st_size for f in files if f.exists()), "max_bytes": IMG_CACHE_MAX}


def _img_prune(keep: Optional[Path] = None) -> None:
    d = img_cache_dir()
    files = []
    for f in d.glob("*.img"):
        try:
            st = f.stat()
        except OSError:
            continue
        files.append((st.st_mtime, st.st_size, f))
    total = sum(s for _m, s, _f in files)
    for _m, size, f in sorted(files):  # oldest use first
        if total <= IMG_CACHE_MAX:
            break
        if keep is not None and f == keep:
            continue
        f.unlink(missing_ok=True)
        total -= size


def cached_image(url: str, timeout: float = 20.0) -> Optional[tuple]:
    """(bytes, content type, "hit" | "miss") of a Wikimedia picture: from the disk cache when it was downloaded before
    (its use time is refreshed), else downloaded once, saved, and the cache pruned to its cap. None when it is not a
    Wikimedia https address or cannot be downloaded (offline): the page then shows the sense's icon."""
    if not img_allowed(url):
        return None
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()
    path = img_cache_dir() / f"{key}.img"
    with _img_lock:
        lk = _img_fetching.setdefault(key, threading.Lock())
    with lk:  # one download per picture, even when several popups ask at once
        if path.is_file():
            try:
                data = path.read_bytes()
                os.utime(path, None)
                return data, _img_type(data), "hit"
            except OSError:
                pass
        try:
            from . import net  # a short, retried GET (popups must never wait long); offline → None (the icon)
            r = net.request("GET", url, {"User-Agent": "KhordegirStudio/1.0 (dictionary pictures; https://github.com/DariushKhosrowan/ai-video-editor)"},
                            attempts=2, stall=timeout, max_bytes=IMG_MAX_FILE + 1, what="Wikimedia")
            if r.status >= 400 or not img_allowed(r.url or url):
                return None
            data = r.body[:IMG_MAX_FILE + 1]
        except Exception:
            return None
        if not data or len(data) > IMG_MAX_FILE or not _img_type(data).startswith("image/"):
            return None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.part")
            tmp.write_bytes(data)
            os.replace(tmp, path)
            _img_prune(keep=path)
        except OSError:
            pass  # a full / read-only disk: still show the picture
        return data, _img_type(data), "miss"


# ---------------------------------------------------------------- online pronunciation sample (human recordings)
# The default pronunciation (▶) is OFFLINE: the Studio's own voice (/live/tts: Piper / espeak-ng) — it never waits on
# the network. Only when the user asks for it (🌐 Online sample, or Preferences → Prompter → Dictionary → Pronunciation
# source: "Online sample when available") a real speaker's recording from Wiktionary / Wikimedia Commons (en-us first,
# then en-gb / en-uk, then other English ones) is fetched through net.py; it is downloaded once and kept on disk like
# the pictures, so the next time it plays offline and uses no data. A failed / slow network is reported, never waited on
# by the offline path.
WIKT_API = "https://en.wiktionary.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
SAY_NEG_DAYS = 30  # "no recording" answers are remembered this long, then asked again
_AUDIO_EXT = (".ogg", ".oga", ".opus", ".mp3", ".wav", ".flac")
_say_lock = threading.Lock()
_say_busy: Dict[str, threading.Lock] = {}


def say_cache_dir() -> Path:
    return data_dir() / "say-cache"


def _api_json(url: str, params: Dict[str, str], timeout: float) -> Dict[str, Any]:
    q = urllib.parse.urlencode(dict(params, format="json", formatversion="2"))
    from . import net
    r = net.request("GET", f"{url}?{q}", {"User-Agent": "KhordegirStudio/1.0 (dictionary pronunciation; https://github.com/DariushKhosrowan/ai-video-editor)"},
                    attempts=2, stall=timeout, max_bytes=2_000_000, what="Wiktionary", raise_for_status=True)
    return json.loads(r.body[:2_000_000].decode("utf-8", "replace"))


def _say_rank(title: str, word: str) -> Optional[int]:
    """Lower is better; None: not an English recording of this word."""
    t = title.split(":", 1)[-1].lower()
    if not t.endswith(_AUDIO_EXT):
        return None
    stem = re.sub(r"\.[a-z0-9]+$", "", t).replace("_", " ")
    w = word.lower()
    for k, pre in enumerate(("en-us-", "en-gb-", "en-uk-", "en-ca-", "en-au-", "en-")):
        if stem == pre + w or stem.startswith(pre) and stem.endswith("-" + w) and len(stem) - len(w) <= len(pre) + 8:
            return k
    if stem.startswith("ll-q1860 (eng)") and stem.endswith("-" + w):  # Lingua Libre, English
        return 6
    return None


def _say_find(word: str, timeout: float) -> Optional[str]:
    """The best English recording's file URL on Wikimedia, or None."""
    files: List[str] = []
    for title in dict.fromkeys((word, word.lower())):
        pages = _api_json(WIKT_API, {"action": "query", "prop": "images", "imlimit": "100", "titles": title}, timeout).get("query", {}).get("pages", [])
        for p in pages:
            files += [i["title"] for i in p.get("images", []) or []]
    ranked = sorted((r, f) for f in dict.fromkeys(files) if (r := _say_rank(f, word)) is not None)
    if not ranked:
        return None
    info = _api_json(COMMONS_API, {"action": "query", "prop": "imageinfo", "iiprop": "url|mime|size",
                                   "titles": "|".join(f"File:{f.split(':', 1)[-1]}" for _r, f in ranked[:6])}, timeout)
    urls = {p.get("title", "").lower(): (p.get("imageinfo") or [{}])[0].get("url") for p in info.get("query", {}).get("pages", [])}
    for _r, f in ranked:
        u = urls.get(("File:" + f.split(":", 1)[-1]).lower())
        if u and img_allowed(u):
            return u.split("?", 1)[0]
    return None


def _audio_type(data: bytes) -> str:
    if data.startswith(b"OggS"):
        return "audio/ogg"
    if data.startswith(b"ID3") or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "audio/mpeg"
    if data.startswith(b"RIFF"):
        return "audio/wav"
    if data.startswith(b"fLaC"):
        return "audio/flac"
    return ""


def pronunciation(word: str, timeout: float = 12.0, cached_only: bool = False) -> Optional[tuple]:
    """(bytes, content type, "hit" | "miss") of a human recording of an English word, or None (no recording, or
    offline and not downloaded before). Recordings and "none" answers are cached on disk. cached_only: never touch the
    network (a clip already on disk, else None)."""
    got = pronunciation_sample(word, timeout, cached_only)
    return (got["data"], got["type"], got["status"]) if got.get("data") else None


def pronunciation_sample(word: str, timeout: float = 12.0, cached_only: bool = False) -> Dict[str, Any]:
    """{"status": "hit" | "miss" | "none" | "offline" | "not_cached" | "invalid", "data"?, "type"?} — like
    pronunciation(), but says WHY there is no clip: "none" = Wiktionary has no recording of the word (remembered for
    SAY_NEG_DAYS), "offline" = the network failed or was too slow (not remembered: asked again next time),
    "not_cached" = cached_only and nothing on disk yet."""
    w = str(word or "").strip()
    if not _WORD.fullmatch(w) or len(w) > 40:
        return {"status": "invalid"}
    key = hashlib.sha256(w.lower().encode("utf-8")).hexdigest()[:32]
    d = say_cache_dir()
    clip, neg = d / f"{key}.audio", d / f"{key}.none"
    with _say_lock:
        lk = _say_busy.setdefault(key, threading.Lock())
    with lk:
        if clip.is_file():
            try:
                data = clip.read_bytes()
                os.utime(clip, None)
                return {"status": "hit", "data": data, "type": _audio_type(data) or "audio/ogg"}
            except OSError:
                pass
        try:
            if neg.is_file() and time.time() - neg.stat().st_mtime < SAY_NEG_DAYS * 86400:
                return {"status": "none"}
        except OSError:
            pass
        if cached_only:
            return {"status": "not_cached"}
        try:
            url = _say_find(w, timeout)
            if not url:
                d.mkdir(parents=True, exist_ok=True)
                neg.write_text(str(time.time()))
                return {"status": "none"}
            from . import net
            r = net.request("GET", url, {"User-Agent": "KhordegirStudio/1.0 (dictionary pronunciation)"}, attempts=2,
                            stall=timeout, max_bytes=3_000_000, what="Wikimedia", raise_for_status=True)
            if not img_allowed(r.url or url):
                return {"status": "none"}
            data = r.body[:3_000_000]
        except Exception:
            return {"status": "offline"}  # offline / blocked / too slow: not remembered, asked again next time
        ct = _audio_type(data)
        if not ct:
            return {"status": "none"}
        try:
            d.mkdir(parents=True, exist_ok=True)
            tmp = clip.with_suffix(f".{os.getpid()}.{threading.get_ident()}.part")
            tmp.write_bytes(data)
            os.replace(tmp, clip)
        except OSError:
            pass
        return {"status": "miss", "data": data, "type": ct}


def emoji_svg(hexcode: str) -> Optional[bytes]:
    c = _pack_db("pictures")
    if c is None or not re.fullmatch(r"[0-9A-Fa-f\-]{2,40}", str(hexcode or "")):
        return None
    with _lock:
        r = c.execute("SELECT svg FROM emoji WHERE hex = ?", (hexcode.upper(),)).fetchone()
    return gzip.decompress(r[0]) if r else None


# ---------------------------------------------------------------- words
_WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")


PHRASE_MAX = 5  # words: a selected phrase (thin out, look up, ice cream) is looked up as one entry


def normalize(word: str) -> str:
    w = str(word or "").replace("’", "'").replace("‘", "'").strip()
    toks = [t.strip("'-").lower() for t in _WORD.findall(w)]
    toks = [t[:-2] if t.endswith("'s") else t for t in toks if t]
    if 1 < len(toks) <= PHRASE_MAX:
        return " ".join(toks)
    m = _WORD.search(w)
    if not m:
        return ""
    w = m.group(0).strip("'-")
    if w.lower().endswith("'s"):
        w = w[:-2]
    return w.lower()


def _forms(word: str) -> List[tuple]:
    """(lemma, pos) pairs for a word as written, base forms of an inflection first: running → (run, v), …, (running, n).
    OEWN lists irregular and inflected forms itself (ran → run); Morphy's suffix rules cover the rest."""
    en = _wordnet()
    cands = {word: None}  # form → the parts of speech Morphy proposed it for (None: any)
    if " " in word:  # a phrase: thinned out → thin out (base forms of its first word)
        first, rest = word.split(" ", 1)
        for f, _ in _forms(first):
            cands.setdefault(f + " " + rest, None)
    else:
        for mpos, fs in (_wn["morphy"](word) or {}).items():
            for f in fs:
                if f != word:
                    cands.setdefault(f, set()).add("a" if mpos == "s" else mpos)
    pairs: List[tuple] = []
    for f in sorted(cands, key=lambda x: (x != word, x)):
        found = en.words(f)
        exact = {x.lemma() for x in found}
        for x in found:
            if x.lemma().isupper() and len(x.lemma()) > 1:  # it ≠ IT, us ≠ US
                continue
            if x.lemma() != f and x.lemma()[:1].isupper() and f in exact:  # new, not New (Testament)
                continue
            if cands[f] is not None and ("a" if x.pos == "s" else x.pos) not in cands[f]:  # news ≠ new + s (Morphy's noun rule, not an adjective)
                continue
            pos = "a" if x.pos == "s" else x.pos
            if (x.lemma(), pos) not in pairs:
                pairs.append((x.lemma(), pos))
    order = {"v": 0, "n": 1, "a": 2, "r": 3}
    return sorted(pairs, key=lambda p: (p[0] == word, order.get(p[1], 9)))


def _synsets(form: str, pos: str) -> list:
    en = _wordnet()
    return en.synsets(form, pos="a") + en.synsets(form, pos="s") if pos == "a" else en.synsets(form, pos=pos)


def _lemmas(word: str) -> List[str]:
    """Base forms, most likely first (running → run); [] when the word is itself a base form."""
    try:
        return list(dict.fromkeys(f for f, _ in _forms(word) if f != word))
    except NotInstalled:
        pass
    out: List[str] = []  # no WordNet: plain suffix rules
    for suf, rep in (("ies", "y"), ("ied", "y"), ("ing", ""), ("ing", "e"), ("ed", ""), ("ed", "e"), ("es", ""), ("s", "")):
        if word.endswith(suf) and len(word) - len(suf) >= 2:
            b = word[: -len(suf)] + rep
            if len(b) > 3 and b[-1] == b[-2] and rep == "":  # running -> runn -> run
                out.append(b[:-1])
            out.append(b)
    return list(dict.fromkeys(out))


def _fa_rows(word: str) -> Dict[str, Any]:
    c = _fa_db()
    with _lock:
        r = c.execute("SELECT mit, wikt, ipa FROM entry WHERE word = ?", (word,)).fetchone()
        if not r:
            a = c.execute("SELECT target FROM alias WHERE form = ?", (word,)).fetchone()
            if a:
                r = c.execute("SELECT mit, wikt, ipa FROM entry WHERE word = ?", (a[0],)).fetchone()
    if not r:
        return {}
    return {"mit": json.loads(r[0]) if r[0] else [], "wikt": json.loads(r[1]) if r[1] else [], "ipa": r[2] or ""}


# ---------------------------------------------------------------- IPA (CMUdict ARPAbet → IPA, US)
_ARPA = {"AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ", "EH": "ɛ", "ER": "ɝ", "EY": "eɪ", "IH": "ɪ",
         "IY": "i", "OW": "oʊ", "OY": "ɔɪ", "UH": "ʊ", "UW": "u", "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f",
         "G": "ɡ", "HH": "h", "JH": "dʒ", "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "ɹ", "S": "s",
         "SH": "ʃ", "T": "t", "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ"}
_ONSET2 = {("P", "L"), ("P", "R"), ("B", "L"), ("B", "R"), ("T", "R"), ("D", "R"), ("K", "L"), ("K", "R"), ("G", "L"),
           ("G", "R"), ("F", "L"), ("F", "R"), ("TH", "R"), ("SH", "R"), ("S", "P"), ("S", "T"), ("S", "K"), ("S", "M"),
           ("S", "N"), ("S", "L"), ("S", "W"), ("T", "W"), ("D", "W"), ("K", "W"), ("G", "W"), ("P", "Y"), ("B", "Y"),
           ("F", "Y"), ("V", "Y"), ("M", "Y"), ("K", "Y"), ("HH", "Y"), ("S", "F")}
_ONSET3 = {("S", "P", "L"), ("S", "P", "R"), ("S", "T", "R"), ("S", "K", "L"), ("S", "K", "R"), ("S", "K", "W"), ("S", "P", "Y"), ("S", "K", "Y")}


def _onset(cons: List[str]) -> int:
    """How many of these consonants (from the end) start the next syllable (maximal legal English onset)."""
    if len(cons) >= 3 and tuple(cons[-3:]) in _ONSET3:
        return 3
    if len(cons) >= 2 and tuple(cons[-2:]) in _ONSET2:
        return 2
    return 1 if cons and cons[-1] != "NG" else 0


def arpabet_to_ipa(phones: str) -> str:
    """'R IH0 M AA1 R K AH0 B AH0 L' → '/ɹɪˈmɑɹkəbəl/' (stress marks before the syllable, none on one-syllable words)."""
    ph = phones.split()
    vowels = [i for i, x in enumerate(ph) if x[-1:].isdigit()]
    out: List[str] = []
    cons: List[str] = []
    for i, x in enumerate(ph):
        base, st = (x[:-1], x[-1]) if x[-1:].isdigit() else (x, "")
        if not st:
            cons.append(base); continue
        k = _onset(cons) if out else len(cons)
        out.extend(_ARPA.get(c, "") for c in cons[:len(cons) - k])
        mark = {"1": "ˈ", "2": "ˌ"}.get(st, "") if len(vowels) > 1 else ""
        v = _ARPA.get(base, "")
        if st == "0":
            v = {"AH": "ə", "ER": "ɚ"}.get(base, v)
        elif base == "ER":
            v = "ɝ"
        out.append(mark + "".join(_ARPA.get(c, "") for c in cons[len(cons) - k:]) + v)
        cons = []
    out.extend(_ARPA.get(c, "") for c in cons)
    return "/" + "".join(out) + "/" if out else ""


def _ipa_db() -> Optional[sqlite3.Connection]:
    with _lock:
        if "ipa" not in _db:
            if not ipa_ready():
                return None
            _db["ipa"] = sqlite3.connect(f"file:{_ipa_db_path()}?mode=ro", uri=True, check_same_thread=False)
        return _db["ipa"]


def ipa_of(word: str) -> List[str]:
    """Every CMUdict pronunciation of a word as IPA (increase → noun /ˈɪnˌkɹis/ and verb /ɪnˈkɹis/), [] when unknown."""
    c = _ipa_db()
    if c is None:
        return []
    if " " in word.strip():  # a phrase: each word's first pronunciation (thin out → θɪn aʊt)
        parts = [ipa_of(x) for x in word.split()]
        return [" ".join(p[0].strip("/") for p in parts).join("//")] if parts and all(parts) else []
    with _lock:
        r = c.execute("SELECT ipa FROM ipa WHERE word = ?", (word.lower(),)).fetchone()
    return r[0].split("\t") if r else []


def _build_ipa_db(src: Path, log=print) -> None:
    out = _ipa_db_path()
    tmp = out.with_suffix(".tmp"); tmp.unlink(missing_ok=True)
    rows: "OrderedDict[str, List[str]]" = OrderedDict()
    for line in src.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or " " not in line:
            continue
        w, phones = line.split(" ", 1)
        w = re.sub(r"\(\d+\)$", "", w).lower()
        ipa = arpabet_to_ipa(phones)
        if ipa and ipa not in rows.setdefault(w, []):
            rows[w].append(ipa)
    c = sqlite3.connect(str(tmp))
    c.execute("CREATE TABLE ipa (word TEXT PRIMARY KEY, ipa TEXT) WITHOUT ROWID")
    c.executemany("INSERT INTO ipa VALUES (?, ?)", [(w, "\t".join(v)) for w, v in rows.items()])
    c.commit(); c.execute("VACUUM"); c.close()
    os.replace(tmp, out)
    log(f"  ✓ en-ipa.sqlite: {len(rows):,} words ({out.stat().st_size / 1e6:.1f} MB)")


# ---------------------------------------------------------------- antonyms
_POSNAME = {"s": "adj", "a": "adj", "n": "noun", "v": "verb", "r": "adv"}
SYN_MAX, ANT_MAX = 24, 16  # like the dicio tray dictionary: every lemma of the matched synsets / sense antonyms


def _antonyms(sense, form: str, pos: str) -> List[str]:
    """Antonyms of one sense: WordNet's own (sense level); for a satellite adjective WordNet keeps them on its head
    adjective (remarkable → extraordinary ↔ ordinary), so those count too; plus un-<adjective> when WordNet has it
    (remarkable → unremarkable)."""
    out: List[str] = [a.word().lemma() for a in sense.get_related("antonym")]
    ss = sense.synset()
    if pos == "adj":
        if not out and form.isalpha():
            try:
                if _wordnet().words("un" + form, pos="a") or _wordnet().words("un" + form, pos="s"):
                    out.append("un" + form)
            except Exception:
                pass
        if ss.pos == "s":
            for head in ss.get_related("similar"):
                for hs in head.senses():
                    out += [a.word().lemma() for a in hs.get_related("antonym")]
    elif not out:  # a derived word's antonym (decrease ↔ increase are stored on every sense; this catches the rest)
        for d in sense.get_related("derivation"):
            if d.word().lemma() == form:
                out += [a.word().lemma() for a in d.get_related("antonym")]
    return [x for x in dict.fromkeys(out) if x.lower() != form.lower()]


def lookup(word: str) -> Dict[str, Any]:
    # One lookup at a time: wn shares one sqlite connection across the server's request threads.
    with _lock:
        return _lookup(word)


def _lookup(word: str) -> Dict[str, Any]:
    w = normalize(word)
    if not w:
        raise ValueError("no English word given")
    with _lock:
        if w in _lru:
            _lru.move_to_end(w)
            return dict(_lru[w], cached=True)
    t0 = time.perf_counter()
    have_wn, have_fa, have_mt = wordnet_ready(), fa_ready(), argos_ready()
    if not (have_wn or have_fa or have_mt or simple_ready()):
        raise _need("English dictionary (WordNet)")
    lemmas = _lemmas(w)
    res: Dict[str, Any] = {"ok": True, "word": w, "lemma": w, "lemmas": lemmas, "ipa": "", "ipa_all": [], "pos": [],
                           "groups": [], "senses": [], "examples": [], "synonyms": [], "antonyms": [],
                           "fa": [], "fa_source": "", "sources": []}
    # English senses (WordNet): the word and its base forms
    if have_wn:
        try:
            en = _wordnet()
            seen, senses = set(), []
            # an inflected form (running, years) means its base word first: run (verb), year
            groups: "OrderedDict[tuple, Dict[str, Any]]" = OrderedDict()
            for form, wpos in _forms(w):
                for sn in en.senses(form, pos=wpos) + (en.senses(form, pos="s") if wpos == "a" else []):
                    s = sn.synset()
                    if s.id in seen:
                        continue
                    seen.add(s.id)
                    pos = _POSNAME.get(s.pos, s.pos)
                    x = {"id": s.id, "pos": pos, "lemma": form, "definition": s.definition() or "",
                         "examples": list(s.examples())[:2],
                         "synonyms": [y for y in s.lemmas() if y.lower() not in (w, form)],
                         "antonyms": _antonyms(sn, form, pos)}
                    senses.append(x)
                    groups.setdefault((form, pos), {"pos": pos, "lemma": form, "senses": []})["senses"].append(x)
            for g in groups.values():
                g["synonyms"] = list(dict.fromkeys(y for x in g["senses"] for y in x["synonyms"]))[:SYN_MAX]
                g["antonyms"] = list(dict.fromkeys(y for x in g["senses"] for y in x["antonyms"]))[:ANT_MAX]
                g["examples"] = list(dict.fromkeys(e for x in g["senses"] for e in x["examples"]))[:2]
            res["groups"] = list(groups.values())
            res["senses"] = senses[:8]
            res["pos"] = list(dict.fromkeys(x["pos"] for x in senses))
            res["examples"] = list(dict.fromkeys(e for x in senses for e in x["examples"]))[:3]
            res["synonyms"] = list(dict.fromkeys(y for x in senses for y in x["synonyms"]))[:SYN_MAX]
            res["antonyms"] = list(dict.fromkeys(y for x in senses for y in x["antonyms"]))[:ANT_MAX]
            if senses:
                res["sources"].append("Open English WordNet 2024 (CC BY 4.0)")
                res["lemma"] = senses[0]["lemma"]
        except NotInstalled:
            pass
    # pictures per WordNet sense (index offline; images from Wikimedia Commons, OpenMoji icons offline)
    if res["groups"] and pictures_ready():
        allsenses = [x for g in res["groups"] for x in g["senses"]]
        pics = pictures_for([x["id"] for x in allsenses])
        gallery = []
        for x in allsenses:
            pk = pics.get(x["id"]) or {}
            x["pictures"] = pk.get("pictures", [])[:3]
            if pk.get("emoji"):
                x["emoji"] = pk["emoji"]
            if pk and len(gallery) < 6:
                gallery.append({"id": x["id"], "pos": x["pos"], "lemma": x["lemma"], "definition": x["definition"],
                                "picture": (x["pictures"] or [None])[0], "emoji": x.get("emoji")})
        res["pictures"] = gallery
        if gallery:
            res["sources"].append("Pictures: Wikimedia Commons via Wikidata (PD / CC, credited per image)"
                                  + ("; icons: OpenMoji (CC BY-SA 4.0)" if any(g["emoji"] for g in gallery) else ""))
    else:
        res["pictures"] = []
    # simple, learner-friendly definitions (offline): the base form first, then the word as written
    res["simple"], res["level"] = [], {}
    if simple_ready():
        se = simple_entry(w, [x for x in [res["lemma"]] + lemmas if x != w])
        res["simple"], res["level"] = se["simple"], se["level"]
        for src in dict.fromkeys(g["source"] for g in res["simple"]):
            res["sources"].insert(0 if src == "simple" else len(res["sources"]), SIMPLE_SRC[src])
        if res["simple"] and not res["senses"]:
            res["lemma"] = res["simple"][0]["lemma"]
    # IPA (CMUdict): the word as written, else its base form
    for form in dict.fromkeys([w, res["lemma"]] + lemmas):
        ip = ipa_of(form)
        if ip:
            res.update(ipa=ip[0], ipa_all=ip, ipa_word=form)
            res["sources"].append("IPA: CMU Pronouncing Dictionary (BSD)")
            break
    # Persian meanings (optional, --with-persian; the Studio hides them unless asked): the word as written first (running = دویدن، جاری…), then its lemma
    if have_fa:
        rows, ipa, ipa_word = {}, "", ""
        for form in dict.fromkeys([w, res["lemma"]] + lemmas):
            r = _fa_rows(form)
            if r.get("ipa") and not ipa:
                ipa, ipa_word = r["ipa"], form
            if r and not rows and (r["mit"] or r["wikt"]):
                rows = dict(r, form=form)
        if ipa and not res["ipa"]:
            res["ipa"], res["ipa_word"], res["ipa_all"] = ipa, ipa_word, [ipa]
        else:
            ipa = ""
        if rows.get("mit"):
            res["fa"] = rows["mit"][:6]
            res["fa_source"] = "English–Persian Dictionary v3.1 (MIT)"
        elif rows.get("wikt"):
            res["fa"] = rows["wikt"][:6]
            res["fa_source"] = "English Wiktionary (CC BY-SA 4.0)"
        if res["fa"]:
            res["fa_word"] = rows.get("form", w)
            res["sources"].append(res["fa_source"])
        if ipa:
            res["sources"].append("IPA: English Wiktionary (CC BY-SA 4.0)")
    if not res["fa"] and have_mt:
        try:
            t = translate(res["lemma"])["translation"]
            if t:
                res["fa"] = [{"pos": "", "text": t}]
                res["fa_source"] = "Argos Translate (machine translation)"
                res["sources"].append(res["fa_source"])
        except (NotInstalled, ValueError):
            pass
    if not res["senses"] and not res["fa"] and not res["simple"]:
        res.update(ok=False, error=f"“{w}” is not in the offline dictionary")
    res["ms"] = round((time.perf_counter() - t0) * 1000, 1)
    res["installed"] = {"wordnet": have_wn, "ipa": ipa_ready(), "persian_dictionary": have_fa, "translator": have_mt,
                        "simple": simple_ready(), "pictures": pictures_ready()}
    with _lock:
        _lru[w] = res
        while len(_lru) > LRU_MAX:
            _lru.popitem(last=False)
    return res


# ---------------------------------------------------------------- sentences
_SENT = re.compile(r"(?<=[.!?…])[\"'”’»)\]]*\s+(?=[\"'“‘«(\[]?[A-Z0-9])")


def split_sentences(text: str) -> List[str]:
    text = re.sub(r"\(pause\)", " ", str(text or ""), flags=re.I)
    text = re.sub(r"\s+", " ", text).strip()
    return [s.strip() for s in _SENT.split(text) if s.strip()]


def _run_mt(sentences: List[str]) -> List[str]:
    tr, sp = _translator()
    toks = [sp.encode(s, out_type=str) for s in sentences]
    with _lock:  # one translation at a time: the model uses every core it was given
        out = tr.translate_batch(toks, beam_size=4, max_decoding_length=256, replace_unknowns=True)
    return [sp.decode(o.hypotheses[0]).replace("▁", " ").strip() for o in out]


def translate(text: str, to: str = "fa", source: str = "en") -> Dict[str, Any]:
    to, source = (to or "fa").lower(), (source or "en").lower()
    if (source, to) != ("en", "fa"):
        raise ValueError(f"only English → Persian (en → fa) is installed, not {source} → {to}")
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if not text:
        raise ValueError("no text to translate")
    if len(text) > MAX_TRANSLATE:
        raise ValueError(f"text too long ({len(text)} characters, at most {MAX_TRANSLATE})")
    t0 = time.perf_counter()
    key = hashlib.sha1(json.dumps([ARGOS_DIR, text]).encode("utf-8")).hexdigest()
    with _lock:
        if key in _lru:
            return dict(_lru[key], cached=True, ms=0.0)
    c = _cache_db()
    if c is not None:
        with _lock:
            r = c.execute("SELECT v FROM tr WHERE k = ?", (key,)).fetchone()
        if r:
            res = json.loads(r[0])
            with _lock:
                _lru[key] = res
            return dict(res, cached=True, ms=round((time.perf_counter() - t0) * 1000, 1))
    sents = split_sentences(text) or [text]
    out = _run_mt(sents)
    res = {"ok": True, "text": text, "to": "fa", "translation": " ".join(o for o in out if o),
           "sentences": [{"en": a, "fa": b} for a, b in zip(sents, out)], "engine": "argos en→fa 1.5 (ctranslate2)"}
    with _lock:
        _lru[key] = res
        while len(_lru) > LRU_MAX:
            _lru.popitem(last=False)
        if c is not None:
            try:
                c.execute("INSERT OR REPLACE INTO tr VALUES (?, ?, ?)", (key, json.dumps(res, ensure_ascii=False), time.time()))
                c.commit()
            except sqlite3.Error:
                pass
    return dict(res, cached=False, ms=round((time.perf_counter() - t0) * 1000, 1))


# ---------------------------------------------------------------- install
def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _fetch(key: str, log=print) -> Path:
    s = SOURCES[key]
    dl = data_dir() / "downloads"
    dl.mkdir(parents=True, exist_ok=True)
    dest = dl / s["file"]
    if dest.is_file() and dest.stat().st_size == s["size"] and _sha256(dest) == s["sha256"]:
        log(f"  ✓ {s['file']} already downloaded ({s['size'] / 1e6:.1f} MB)")
        return dest
    log(f"  ↓ {s['url']} ({s['size'] / 1e6:.1f} MB)")
    t0 = time.time()
    from .steps import download  # resumable (HTTP Range on <file>.part), size + SHA-256 checked, transient retries
    download(s["url"], dest, sha256=s["sha256"], size=s["size"], log=log)
    log(f"  ✓ {s['file']} {dest.stat().st_size / 1e6:.1f} MB in {time.time() - t0:.1f} s, SHA-256 verified")
    return dest


_POS = {"[n.]": "noun", "[v.]": "verb", "[adj.]": "adj", "[adv.]": "adv", "[prep.]": "prep", "[conj.]": "conj",
        "[pron.]": "pron", "[interj.]": "interj", "[det.]": "det", "[abbr.]": "abbr"}


def _parse_mit(defn: str) -> List[Dict[str, str]]:
    out = []
    for part in str(defn).split(" | "):
        part = part.strip()
        m = re.match(r"^(\[[^\]]+\])\s*(.*)$", part)
        tag, text = (m.group(1), m.group(2)) if m else ("", part)
        if text:
            out.append({"pos": _POS.get(tag, tag.strip("[]").rstrip(".")), "text": text})
    return out


def _parse_wikt(h: str):
    ipa = ""
    m = re.search(r'<div style="color:#666666">(/[^<]+/)</div>', h)
    if m:
        ipa = html.unescape(m.group(1))
    out = []
    for blk in re.findall(r"<div><i>([^<]+)</i>(.*?)</div>", h, flags=re.S):
        pos = {"n.": "noun", "v.": "verb", "adj.": "adj", "adv.": "adv"}.get(blk[0], blk[0].rstrip("."))
        for fa, gloss in re.findall(r"<b>(.*?)</b>\s*<span[^>]*>&mdash;\s*(.*?)</span>", blk[1], flags=re.S):
            out.append({"pos": pos, "text": html.unescape(re.sub("<[^>]+>", "", fa)).replace(", ", "، "),
                        "gloss": html.unescape(re.sub("<[^>]+>", "", gloss))})
    return ipa, out[:6]


def _build_db(tsv: Path, wzip: Path, log=print) -> None:
    out = _db_path()
    tmp = out.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    c = sqlite3.connect(str(tmp))
    c.execute("CREATE TABLE entry (word TEXT PRIMARY KEY, mit TEXT, wikt TEXT, ipa TEXT)")
    c.execute("CREATE TABLE alias (form TEXT PRIMARY KEY, target TEXT)")
    rows: Dict[str, List[Any]] = {}
    aliases: Dict[str, str] = {}
    with tsv.open(encoding="utf-8", newline="") as f:
        rd = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        next(rd, None)
        for r in rd:
            if len(r) < 2:
                continue
            w = r[0].strip().lower()
            senses = _parse_mit(r[1])
            if not w or not senses:
                continue
            e = rows.setdefault(w, [[], [], ""])
            e[0].extend(senses)
            for alt in (r[4] if len(r) > 4 else "").split(","):
                alt = alt.strip().lower()
                if alt and alt != w:
                    aliases.setdefault(alt, w)
    with zipfile.ZipFile(wzip) as z:
        names = {Path(n).name: n for n in z.namelist()}
        idx = z.read(names["en-fa.idx"]); syn = z.read(names["en-fa.syn"])
        data = gzip.GzipFile(fileobj=io.BytesIO(z.read(names["en-fa.dict.dz"]))).read()
    p, order = 0, []
    while p < len(idx):
        e = idx.index(b"\0", p)
        w = idx[p:e].decode("utf-8"); o, s = struct.unpack(">II", idx[e + 1:e + 9]); p = e + 9
        order.append(w.lower())
        ipa, senses = _parse_wikt(data[o:o + s].decode("utf-8", "replace"))
        en = rows.setdefault(w.lower(), [[], [], ""])
        en[1].extend(senses); en[2] = en[2] or ipa
    p = 0
    while p < len(syn):
        e = syn.index(b"\0", p)
        f = syn[p:e].decode("utf-8").lower(); k, = struct.unpack(">I", syn[e + 1:e + 5]); p = e + 5
        if k < len(order) and f != order[k]:
            aliases.setdefault(f, order[k])
    c.executemany("INSERT INTO entry VALUES (?, ?, ?, ?)",
                  [(w, json.dumps(v[0], ensure_ascii=False) if v[0] else None,
                    json.dumps(v[1], ensure_ascii=False) if v[1] else None, v[2] or None) for w, v in rows.items()])
    c.executemany("INSERT OR IGNORE INTO alias VALUES (?, ?)", [(a, t) for a, t in aliases.items() if a not in rows])
    c.commit(); c.execute("VACUUM"); c.close()
    os.replace(tmp, out)
    log(f"  ✓ en-fa.sqlite: {len(rows):,} headwords, {len(aliases):,} inflected forms ({out.stat().st_size / 1e6:.1f} MB)")


def _du(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.exists() else 0


ENGLISH_PARTS = ("wordnet", "ipa", "simple", "pictures")
ALL_PARTS = ENGLISH_PARTS + ("persian", "translator")
PACK_OK = {"simple": "en-simple.ok", "pictures": "en-pictures.ok"}


def _install_pack(key: str, log=print) -> int:
    """Download a v2 pack (.sqlite.gz, SHA-256 checked), unpack it (SHA-256 checked again), mark it ready."""
    s = SOURCES[key]
    ok = data_dir() / PACK_OK[key]
    dest = _pack_path(key)
    if dest.is_file() and ok.is_file() and ok.read_text().strip() == s["unpacked_sha256"]:
        log(f"  ✓ {dest.name} already installed ({dest.stat().st_size / 1e6:.1f} MB)")
        return dest.stat().st_size
    ok.unlink(missing_ok=True)
    gz = _fetch(key, log)
    tmp = dest.with_suffix(".tmp")
    h = hashlib.sha256()
    with gzip.open(gz, "rb") as f, tmp.open("wb") as o:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b); o.write(b)
    if h.hexdigest() != s["unpacked_sha256"]:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"{dest.name}: checksum mismatch after unpacking")
    with _lock:
        c = _db.pop(key, None)
        if c is not None:
            c.close()
    os.replace(tmp, dest)
    ok.write_text(s["unpacked_sha256"])
    gz.unlink(missing_ok=True)  # the unpacked copy is checked; the download is not needed any more
    st = pack_stats(key)
    log(f"  ✓ {dest.name} {dest.stat().st_size / 1e6:.1f} MB unpacked, SHA-256 verified · "
        + ", ".join(f"{k} {v}" for k, v in st.items() if k not in ("version",)))
    return dest.stat().st_size


def _wn_progress(progress):
    """A wn ProgressHandler class that reports download (0–60 %) and indexing (60–90 %) to ``progress(frac, what)``."""
    import wn.util  # type: ignore

    class P(wn.util.ProgressHandler):
        def update(self, n: int = 1, force: bool = False) -> None:
            super().update(n, force)
            k = self.kwargs
            tot = k.get("total") or 0
            frac = (k.get("count") or 0) / tot if tot else 0.0
            msg = str(k.get("message") or "")
            lo, hi = (0.0, 0.6) if "download" in msg.lower() else (0.6, 0.9)
            try:
                progress(lo + (hi - lo) * min(1.0, frac), msg)
            except Exception:
                pass

        def flash(self, message: str) -> None:
            pass

        def close(self, *a, **kw) -> None:
            pass
    return P


def install(log=print, parts=ENGLISH_PARTS, progress=None) -> Dict[str, Any]:
    """Download, convert and verify (idempotent). English only by default; ALL_PARTS adds Persian. Sizes in bytes.
    ``progress(frac, what)`` (optional) is called as the English part advances (the Studio's setup banner)."""
    d = data_dir(); d.mkdir(parents=True, exist_ok=True)
    reset()
    sizes: Dict[str, Any] = {}
    if "wordnet" in parts:
        log("WordNet (Open English WordNet 2024, CC BY 4.0)")
        import wn  # type: ignore
        wn.config.data_directory = str(d / "wn")
        if not wordnet_ready():
            t0 = time.time()
            wn.download(WN_LEXICON, progress_handler=_wn_progress(progress) if progress else None)
            (d / "wn" / "ok").write_text(WN_LEXICON)
            log(f"  ✓ downloaded + indexed in {time.time() - t0:.1f} s")
        sizes["wordnet"] = _du(d / "wn")
    if "ipa" in parts:
        log("Pronunciation (CMU Pronouncing Dictionary, BSD-2-Clause) → IPA")
        if progress:
            progress(0.92, "pronunciation")
        src = _fetch("cmudict", log)
        if not ipa_ready():
            (d / "en-ipa.ok").unlink(missing_ok=True)
            _build_ipa_db(src, log)
            (d / "en-ipa.ok").write_text("cmudict@7479086")
        sizes["ipa"] = _ipa_db_path().stat().st_size
    if "simple" in parts:
        log("Simple definitions (Simple English Wiktionary + English Wiktionary via kaikki.org, CC BY-SA 4.0)")
        if progress:
            progress(0.94, "simple definitions")
        sizes["simple"] = _install_pack("simple", log)
    if "pictures" in parts:
        log("Picture index (Wikidata + Wikimedia Commons, PD / CC; OpenMoji icons CC BY-SA 4.0)")
        if progress:
            progress(0.97, "picture index")
        sizes["pictures"] = _install_pack("pictures", log)
    if "persian" in parts:
        log("English→Persian word dictionaries (MIT + CC BY-SA 4.0)")
        tsv, wz = _fetch("fa_mit", log), _fetch("fa_wikt", log)
        if not fa_ready():
            (d / "en-fa.ok").unlink(missing_ok=True)
            _build_db(tsv, wz, log)
            (d / "en-fa.ok").write_text("v3.1+1.5.0")
        sizes["persian_dictionary"] = _db_path().stat().st_size
    if "translator" in parts:
        log("Argos Translate en→fa 1.5 (sentences)")
        z = _fetch("argos", log)
        if not argos_ready():
            dest = d / "argos"; dest.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(z) as zf:
                for n in zf.namelist():
                    if n.startswith(ARGOS_DIR + "/") and "/stanza/" not in n:  # stanza: argostranslate's own splitter, unused
                        zf.extract(n, dest)
            log(f"  ✓ unpacked to {_argos_path()}")
        sizes["translator"] = _du(_argos_path())
    sizes["downloads"] = sum(SOURCES[k]["size"] for k, part in (("cmudict", "ipa"), ("fa_mit", "persian"), ("fa_wikt", "persian"),
                                                                  ("argos", "translator"), ("simple", "simple"), ("pictures", "pictures")) if part in parts) + _du(d / "wn" / "downloads")
    sizes["total_on_disk"] = _du(d)
    reset()
    return sizes


def verify(log=print, persian: bool = False) -> Dict[str, Any]:
    """Look up a few words (and, with Persian, translate one sentence); raises when anything is missing."""
    out: Dict[str, Any] = {}
    for w in ("remarkable", "running", "happy", "increase"):
        t0 = time.perf_counter(); r = lookup(w); out[w] = dict(r, wall_ms=round((time.perf_counter() - t0) * 1000, 1))
        if not r.get("ok"):
            raise RuntimeError(f"lookup {w!r} failed: {r.get('error')}")
    if simple_ready():
        for w in ("remarkable", "running"):
            if not out[w].get("simple"):
                raise RuntimeError(f"no simple definition for {w!r}")
    if pictures_ready():
        t0 = time.perf_counter(); r = lookup("apple"); out["apple"] = dict(r, wall_ms=round((time.perf_counter() - t0) * 1000, 1))
        if not r.get("pictures"):
            raise RuntimeError("no picture for 'apple'")
    if not persian:
        return out
    s = "For 167 years it beat every mathematician."
    t0 = time.perf_counter(); r = translate(s); out["sentence"] = dict(r, wall_ms=round((time.perf_counter() - t0) * 1000, 1))
    t0 = time.perf_counter(); translate(s); out["sentence_cached_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    return out


# ---------------------------------------------------------------- personal word list (per user, beside prefs.json)
class WordList:
    FIELDS = ("word", "lemma", "definition", "pinned", "context", "fa", "added")

    def __init__(self, folder: Path) -> None:
        self.path = Path(folder) / "words.json"

    def all(self) -> List[Dict[str, Any]]:
        try:
            doc = json.loads(self.path.read_text(encoding="utf-8"))
            return [w for w in doc.get("words", []) if isinstance(w, dict) and w.get("word")]
        except (OSError, ValueError):
            return []

    def _save(self, words: List[Dict[str, Any]]) -> None:
        from .prefs_store import atomic_write_json
        atomic_write_json(self.path, {"schema": 1, "words": words})
        try:  # Preferences → Cloud sync: the change goes to Google Drive a few seconds later (cloud_sync.py)
            from .cloud_sync import local_changed
            local_changed(self.path.parent)
        except Exception:  # noqa: BLE001 — sync never gets in the way of saving a word
            pass

    def add(self, item: Dict[str, Any]) -> Dict[str, Any]:
        word = normalize(item.get("word", ""))
        if not word:
            raise ValueError("no English word to save")
        with _lock:
            old = next((w for w in self.all() if w["word"] == word), {})
            words = [w for w in self.all() if w["word"] != word]
            entry = {"word": word, "lemma": str(item.get("lemma") or old.get("lemma") or word)[:80],
                     "fa": str(item.get("fa") or old.get("fa") or "")[:400],
                     "definition": str(item.get("definition") or old.get("definition") or "")[:400],
                     "context": str(item.get("context") or old.get("context") or "")[:400],
                     "added": old.get("added") or time.strftime("%Y-%m-%d %H:%M")}
            pin = item["pinned"] if "pinned" in item else old.get("pinned")
            if isinstance(pin, dict) and pin.get("definition"):
                entry["pinned"] = {"id": str(pin.get("id") or "")[:80], "pos": str(pin.get("pos") or "")[:12],
                                   "definition": str(pin["definition"])[:400]}
                entry["definition"] = entry["pinned"]["definition"]
            words.insert(0, entry)
            self._save(words)
        return entry

    def get(self, word: str) -> Dict[str, Any]:
        word = normalize(word)
        return next((w for w in self.all() if w["word"] == word), {})

    def pin(self, word: str, pinned: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Remember a favourite definition for a word (saves the word too); pinned=None un-pins it."""
        old = self.get(word)
        item = dict(old, word=word, pinned=pinned or None)
        if not pinned:
            item.pop("pinned")
            with _lock:
                words = [dict(w) for w in self.all()]
                for w in words:
                    if w["word"] == normalize(word):
                        w.pop("pinned", None)
                if old:
                    self._save(words)
            return self.get(word) or {"word": normalize(word)}
        return self.add(item)

    def remove(self, word: str) -> bool:
        word = normalize(word)
        with _lock:
            words = self.all(); keep = [w for w in words if w["word"] != word]
            if len(keep) != len(words):
                self._save(keep)
            return len(keep) != len(words)

    def csv(self) -> bytes:
        buf = io.StringIO()
        wr = csv.writer(buf)
        wr.writerow(self.FIELDS)
        for w in self.all():
            wr.writerow([(w.get(k) or {}).get("definition", "") if k == "pinned" else w.get(k, "") for k in self.FIELDS])
        return ("\ufeff" + buf.getvalue()).encode("utf-8")  # BOM: Excel opens the Persian column correctly
