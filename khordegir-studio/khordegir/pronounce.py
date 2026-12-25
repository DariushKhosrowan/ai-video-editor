"""🌐 Online pronunciation: real speakers' recordings of a word, from free sources that need no key.

Only the AUDIO comes from the network, and only when the user asks for it (🌐, or Preferences → Prompter → Dictionary →
Pronunciation source = "Online sample when available"); the dictionary text stays fully offline.

The chain (each source is asked only while the ones before it found nothing in the preferred accent):

1. **Wiktionary / Wikimedia Commons** — the word's English section (``{{audio|en|File|caption|a=US}}`` templates):
   accent from ``a=`` / the file name (en-us-, en-gb-…), part of speech from the section the recording sits in or the
   file name ("en-us-record-noun.ogg", "(verb)"). Every case variant in ONE request (warsaw → Warsaw, nasa → NASA).
   Pages without templates fall back to the page's English audio files (the old rule).
2. **Lingua Libre** — volunteers' recordings on Commons, "LL-Q1860 (eng)-<speaker>-<word>.wav" (one Commons search).
3. **dictionaryapi.dev** (Free Dictionary API) — ``phonetics[].audio`` (accent from "-us.mp3" / "-uk.mp3" …).

Nothing found for the word as written → the same chain for its base form(s) from the offline dictionary data
(the simple pack's inflection table: tomatoes → tomato, children → child; else plain suffix rules / WordNet Morphy:
recorded → record, running → run), labelled "base form: …".

Words with more than one recording keep them all (``variants``): record → noun · US, verb · US; the preferred accent
(US / UK / any) comes first.

Rate limits: a 429 / 503 is retried with backoff (Retry-After honoured up to a few seconds); a source that keeps
refusing is left alone for a while (its cool-down) and the answer is **busy** ("try again in a moment"), never
"offline". Answers are cached on disk with a TTL: found recordings (their URLs) ``FOUND_TTL_DAYS``, misses
``MISS_TTL_DAYS``; busy / offline answers are never cached. Each clip is downloaded once and kept (``say-cache/``).
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

WIKT_API = "https://en.wiktionary.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
FREEDICT_API = "https://api.dictionaryapi.dev/api/v2/entries/en/"
UA = "KhordegirStudio/1.0 (dictionary pronunciation; https://github.com/DariushKhosrowan/ai-video-editor)"
SOURCES = ("wiktionary", "lingualibre", "dictionaryapi")
SOURCE_NAMES = {"wiktionary": "Wiktionary / Wikimedia Commons", "lingualibre": "Lingua Libre (Wikimedia Commons)",
                "dictionaryapi": "Free Dictionary API (dictionaryapi.dev)"}
ACCENTS = ("us", "uk", "any")
DEFAULT_ACCENT = "us"     # matches the US IPA (CMUdict) the popup shows and the old en-us-first order
FOUND_TTL_DAYS = 60       # a found recording's URL is remembered this long
MISS_TTL_DAYS = 7         # "no recording anywhere" is remembered this long, then asked again
AUDIO_HOSTS = ("upload.wikimedia.org", "commons.wikimedia.org", "api.dictionaryapi.dev")
MAX_WAIT = 6.0            # seconds of rate-limit backoff per request before the answer is "busy"
COOLDOWN = 30.0           # a source that stays busy is not asked again for this long (or its Retry-After)
_AUDIO_EXT = (".ogg", ".oga", ".opus", ".mp3", ".wav", ".flac")
_WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")

CACHE_ENABLED = True      # the coverage benchmark turns the disk cache off
_sleep: Callable[[float], None] = time.sleep  # tests replace these
_now: Callable[[], float] = time.time
_rng = random.Random()
_cool: Dict[str, float] = {}  # host → busy until (epoch s)
_cool_lock = threading.Lock()
_busy_locks: Dict[str, threading.Lock] = {}


class Busy(Exception):
    def __init__(self, host: str, retry_after: float) -> None:
        super().__init__(f"{host} is busy (rate limited)")
        self.host, self.retry_after = host, retry_after


class Offline(Exception):
    pass


# ---------------------------------------------------------------- HTTP with rate-limit backoff
def _host(url: str) -> str:
    return urllib.parse.urlsplit(url).netloc.lower()


def reset_cooldowns() -> None:
    with _cool_lock:
        _cool.clear()


def _retry_after(headers: Dict[str, str]) -> float:
    ra = str(headers.get("retry-after", "") or "").strip()
    try:
        return max(0.0, float(ra))
    except ValueError:
        return 0.0


def http_get(url: str, timeout: float, max_bytes: int = 2_000_000, accept_404: bool = False) -> Tuple[int, bytes]:
    """GET with the Studio's network layer. 429 / 503 → backoff + retry (≤ MAX_WAIT s), then Busy; a network failure
    → Offline; 404 → (404, b"") when accept_404; any other HTTP error → Offline-like (the source is skipped)."""
    from . import net
    host = _host(url)
    with _cool_lock:
        until = _cool.get(host, 0.0)
    if until > _now():
        raise Busy(host, round(until - _now(), 1))
    waited, attempt = 0.0, 0
    while True:
        attempt += 1
        try:
            r = net.request("GET", url, {"User-Agent": UA, "Accept": "application/json, audio/*;q=0.9, */*;q=0.5"},
                            attempts=1, stall=timeout, max_bytes=max_bytes, what=host, retry_status=())
        except Exception as e:  # noqa: BLE001 — dropped / unreachable / too slow
            if getattr(e, "status", 0) in (429, 503):
                r = None
                ra = getattr(e, "retry_after", 0.0) or 0.0
            else:
                raise Offline(str(e)) from e
        else:
            ra = _retry_after(r.headers) if r.status in (429, 503) else 0.0
        if r is not None and r.status not in (429, 503):
            if r.status == 404 and accept_404:
                return 404, b""
            if r.status >= 400:
                raise Offline(f"{host}: HTTP {r.status}")
            return r.status, r.body[:max_bytes] if max_bytes else r.body
        # rate limited (429) or overloaded (503): back off and retry, a little
        wait = ra if ra else min(4.0, 0.8 * (2 ** (attempt - 1))) * (0.5 + 0.5 * _rng.random())
        if attempt >= 3 or waited + wait > MAX_WAIT:
            with _cool_lock:
                _cool[host] = _now() + max(COOLDOWN if not ra else ra, ra)
            raise Busy(host, round(max(ra, 5.0), 1))
        _sleep(wait)
        waited += wait


def _api(url: str, params: Dict[str, str], timeout: float) -> Dict[str, Any]:
    q = urllib.parse.urlencode(dict(params, format="json", formatversion="2"))
    _st, body = http_get(f"{url}?{q}", timeout)
    try:
        return json.loads(body.decode("utf-8", "replace"))
    except ValueError:
        return {}


def audio_allowed(url: str) -> bool:
    try:
        u = urllib.parse.urlsplit(str(url or ""))
    except ValueError:
        return False
    return u.scheme == "https" and u.netloc.lower() in AUDIO_HOSTS


# ---------------------------------------------------------------- accents and labels
_ACCENT_WORDS = [
    (r"\b(us|ga|gen ?am|general american|american|usa|en-us)\b", "us"),
    (r"\b(uk|rp|gb|ssb|british|received pronunciation|england|english|en-gb|en-uk|southern england)\b", "uk"),
    (r"\b(au|aus|australia|australian|gen ?aus|en-au)\b", "au"),
    (r"\b(ca|canada|canadian|en-ca)\b", "ca"),
    (r"\b(nz|new zealand|ie|ireland|irish|scotland|scottish|india|indian|sa|south africa|nigeria|en-nz|en-ie|en-in)\b", "other"),
]
ACCENT_LABEL = {"us": "US", "uk": "UK", "au": "Australia", "ca": "Canada", "other": "other English", "": ""}
_POS = ("Proper noun", "Noun", "Verb", "Adjective", "Adverb", "Pronoun", "Preposition", "Conjunction", "Interjection",
        "Determiner", "Numeral", "Article", "Particle", "Prefix", "Suffix", "Contraction", "Phrase")
_POS_RE = re.compile(r"^=+\s*(" + "|".join(_POS) + r")\s*=+\s*$", re.I)
_POS_SHORT = {"n": "noun", "v": "verb", "adj": "adjective", "adv": "adverb"}


def accent_of(text: str) -> str:
    t = str(text or "").lower().replace("_", " ")
    for rx, acc in _ACCENT_WORDS:
        if re.search(rx, t):
            return acc
    return ""


def _file_accent(fname: str) -> str:
    m = re.match(r"(?:file:)?en-(us|gb|uk|au|ca|nz|ie|in|za|sc)[- ]", fname.lower())
    if not m:
        return ""
    return {"us": "us", "gb": "uk", "uk": "uk", "au": "au", "ca": "ca"}.get(m.group(1), "other")


def _file_pos(fname: str, word: str) -> str:
    """"en-us-record-noun.ogg" / "En-us-record (verb).ogg" / "en-us-present-adj.ogg" → the part of speech, else ""."""
    stem = re.sub(r"\.[a-z0-9]+$", "", fname.split(":", 1)[-1].lower()).replace("_", " ")
    m = re.search(re.escape(word.lower()) + r"(?:[- ]\(?|\s*\()(noun|verb|adjective|adj|adverb|adv|n|v)\)?(?:[- ]\d+)?$", stem)
    if m:
        return _POS_SHORT.get(m.group(1), m.group(1))
    m = re.search(r"\((noun|verb|adjective|adverb)\)", stem)
    return m.group(1) if m else ""


def _file_is_word(fname: str, word: str) -> bool:
    """An English recording whose name is this word (en-us-word, en-gb-word-noun, LL-Q1860 (eng)-X-word…)."""
    t = fname.split(":", 1)[-1].lower()
    if not t.endswith(_AUDIO_EXT):
        return False
    stem = re.sub(r"\.[a-z0-9]+$", "", t).replace("_", " ")
    w = re.escape(word.lower())
    tail = r"(?:[- ]?\(?(?:noun|verb|adjective|adj|adverb|adv|n|v)\)?)?(?:[- ]?\d+)?"
    if re.fullmatch(r"en(?:-[a-z]{2,3})*-" + w + tail, stem):
        return True
    return bool(re.fullmatch(r"ll-q1860 \(eng\)-[^-]+-" + w, stem))


# ---------------------------------------------------------------- source 1: Wiktionary (wikitext) + Commons
def _english_section(text: str) -> str:
    m = re.search(r"^==\s*English\s*==\s*$", text, re.M)
    if not m:
        return ""
    rest = text[m.end():]
    n = re.search(r"^==[^=].*?==\s*$", rest, re.M)
    return rest[: n.start()] if n else rest


def _template_params(inner: str) -> Tuple[List[str], Dict[str, str]]:
    pos, named = [], {}
    for part in inner.split("|"):
        if "=" in part and re.match(r"^\s*[a-z0-9]+\s*=", part):
            k, v = part.split("=", 1)
            named[k.strip()] = v.strip()
        else:
            pos.append(part.strip())
    return pos, named


def parse_wikitext(text: str, title: str) -> List[Dict[str, Any]]:
    """English audio recordings of a Wiktionary page: [{file, accent, pos, caption}] in page order."""
    sec = _english_section(text)
    if not sec:
        return []
    blocks: List[Dict[str, Any]] = [{"audios": [], "pos": []}]
    for line in sec.splitlines():
        s = line.strip()
        if re.match(r"^=+\s*(Etymology|Pronunciation)\s+\d+\s*=+$", s, re.I):
            blocks.append({"audios": [], "pos": []})
            continue
        pm = _POS_RE.match(s)
        if pm:
            p = pm.group(1).lower()
            if p not in blocks[-1]["pos"]:
                blocks[-1]["pos"].append(p)
            continue
        line_acc = ""
        am = re.search(r"\{\{\s*(?:a|accent|lb)\s*\|([^{}]*)\}\}", s)
        if am:
            line_acc = accent_of(am.group(1).replace("|", " "))
        for tm in re.finditer(r"\{\{\s*(audio|audio-IPA)\s*\|([^{}]*)\}\}", s):
            args, named = _template_params(tm.group(2))
            if len(args) < 2 or args[0].lower() != "en" or not args[1].lower().endswith(_AUDIO_EXT):
                continue
            fname = args[1]
            caption = args[2] if len(args) > 2 and tm.group(1) == "audio" else ""
            acc = accent_of(named.get("a", "") or named.get("aa", "")) or line_acc or _file_accent(fname) or accent_of(caption)
            cpos = ""
            cm = re.search(r"\b(noun|verb|adjective|adverb)\b", caption.lower())
            if cm:
                cpos = cm.group(1)
            blocks[-1]["audios"].append({"file": fname, "accent": acc, "pos": _file_pos(fname, title) or cpos, "caption": caption})
    # a recording's part of speech: its own (file name / caption), else its section's when the page has recordings in
    # sections with different parts of speech (record: Etymology 1 → noun, Etymology 2 → verb)
    with_audio = [b for b in blocks if b["audios"]]
    distinct = len({tuple(b["pos"]) for b in with_audio}) > 1
    out, seen = [], set()
    for b in with_audio:
        for a in b["audios"]:
            key = a["file"].replace(" ", "_").lower()
            if key in seen:
                continue
            seen.add(key)
            if not a["pos"] and distinct and b["pos"]:
                a["pos"] = "/".join(b["pos"][:2])
            out.append(a)
    return out


def _resolve_files(files: List[str], timeout: float) -> Dict[str, str]:
    """Commons file name → its upload.wikimedia.org URL (one request for up to 50 files)."""
    urls: Dict[str, str] = {}
    names = list(dict.fromkeys("File:" + f.split(":", 1)[-1].replace("_", " ") for f in files))[:50]
    if not names:
        return urls
    info = _api(COMMONS_API, {"action": "query", "prop": "imageinfo", "iiprop": "url", "titles": "|".join(names)}, timeout)
    norm = {n.get("to", ""): n.get("from", "") for n in (info.get("query", {}).get("normalized") or [])}
    for p in info.get("query", {}).get("pages", []) or []:
        u = (p.get("imageinfo") or [{}])[0].get("url")
        t = p.get("title", "")
        if u and audio_allowed(u):
            for k in (t, norm.get(t, "")):
                if k:
                    urls[k.split(":", 1)[-1].replace("_", " ").lower()] = u.split("?", 1)[0]
    return urls


def case_forms(word: str) -> List[str]:
    w = str(word or "").strip()
    forms = [w, w.lower(), w[:1].upper() + w[1:].lower()]
    if len(w) <= 5:
        forms.append(w.upper())  # nasa → NASA
    return list(dict.fromkeys(f for f in forms if f))


def src_wiktionary(word: str, timeout: float) -> List[Dict[str, Any]]:
    forms = case_forms(word)
    data = _api(WIKT_API, {"action": "query", "prop": "revisions|images", "rvprop": "content", "rvslots": "main",
                           "imlimit": "200", "redirects": "1", "titles": "|".join(forms)}, timeout)
    pages = [p for p in data.get("query", {}).get("pages", []) or [] if not p.get("missing")]
    order = {f: i for i, f in enumerate(forms)}
    pages.sort(key=lambda p: order.get(p.get("title", ""), 99))
    found: List[Dict[str, Any]] = []
    for p in pages:
        title = p.get("title", "") or word
        text = ""
        revs = p.get("revisions") or []
        if revs:
            r0 = revs[0]
            text = (r0.get("slots", {}).get("main", {}) or {}).get("content", "") or r0.get("content", "") or ""
        auds = parse_wikitext(text, title) if text else []
        files_in_text = {a["file"].replace("_", " ").lower() for a in auds}
        # the page's English audio files that no template named (older pages, other sections) — the old rule
        for img in p.get("images", []) or []:
            f = img.get("title", "").split(":", 1)[-1]
            if f.replace("_", " ").lower() in files_in_text or not (_file_is_word(f, title) or _file_is_word(f, word)):
                continue
            if f.lower().startswith("ll-q1860"):
                auds.append({"file": f, "accent": "", "pos": "", "caption": "", "ll": True})
            else:
                auds.append({"file": f, "accent": _file_accent(f), "pos": _file_pos(f, title) or _file_pos(f, word), "caption": ""})
        for a in auds:
            a["title"] = title
        found += auds
    if not found:
        return []
    urls = _resolve_files([a["file"] for a in found], timeout)
    out = []
    for a in found:
        u = urls.get(a["file"].replace("_", " ").lower())
        if not u:
            continue
        out.append({"url": u, "accent": a["accent"], "pos": a["pos"], "source": "lingualibre" if a.get("ll") else "wiktionary",
                    "form": a["title"], "file": a["file"].replace("_", " ")})
    return out


# ---------------------------------------------------------------- source 2: Lingua Libre (Commons)
def src_lingualibre(word: str, timeout: float) -> List[Dict[str, Any]]:
    data = _api(COMMONS_API, {"action": "query", "generator": "search", "gsrnamespace": "6", "gsrlimit": "30",
                              "gsrsearch": f'intitle:"LL-Q1860 (eng)" intitle:"{word}"', "prop": "imageinfo", "iiprop": "url"}, timeout)
    out = []
    for p in data.get("query", {}).get("pages", []) or []:
        t = p.get("title", "")
        u = (p.get("imageinfo") or [{}])[0].get("url", "")
        if not _file_is_word(t, word) or not t.split(":", 1)[-1].lower().startswith("ll-q1860") or not audio_allowed(u):
            continue
        speaker = re.match(r"(?:File:)?LL-Q1860 \(eng\)-([^-]+)-", t, re.I)
        out.append({"url": u.split("?", 1)[0], "accent": "", "pos": "", "source": "lingualibre", "form": word,
                    "file": t.split(":", 1)[-1], "speaker": speaker.group(1) if speaker else ""})
    return sorted(out, key=lambda v: v["file"])[:4]


# ---------------------------------------------------------------- source 3: Free Dictionary API (dictionaryapi.dev)
def src_dictionaryapi(word: str, timeout: float) -> List[Dict[str, Any]]:
    st, body = http_get(FREEDICT_API + urllib.parse.quote(word.lower()), timeout, accept_404=True)
    if st == 404:
        return []
    try:
        entries = json.loads(body.decode("utf-8", "replace"))
    except ValueError:
        return []
    out, seen = [], set()
    for e in entries if isinstance(entries, list) else []:
        if not isinstance(e, dict):
            continue
        for ph in e.get("phonetics") or []:
            u = str((ph or {}).get("audio") or "")
            if not u or u in seen or not audio_allowed(u):
                continue
            seen.add(u)
            m = re.search(r"-(us|uk|au|ca)\.mp3$", u.lower())
            out.append({"url": u, "accent": {"us": "us", "uk": "uk", "au": "au", "ca": "ca"}[m.group(1)] if m else "",
                        "pos": "", "source": "dictionaryapi", "form": e.get("word") or word, "file": u.rsplit("/", 1)[-1]})
    return out


SOURCE_FUNCS: Dict[str, Callable[[str, float], List[Dict[str, Any]]]] = {
    "wiktionary": src_wiktionary, "lingualibre": src_lingualibre, "dictionaryapi": src_dictionaryapi}


# ---------------------------------------------------------------- base forms (offline dictionary data)
def lemma_forms(word: str) -> List[str]:
    """Base forms from the offline data, most likely first: the simple pack's inflection table (tomatoes → tomato,
    children → child, ran → run), then WordNet Morphy / suffix rules (recorded → record), kept only when the pack knows
    the base word (when the pack is installed)."""
    from . import dictionary as dic
    w = word.lower()
    out: List[str] = []
    c = dic._pack_db("simple")
    if c is not None:
        with dic._lock:
            r = c.execute("SELECT word FROM form WHERE form = ?", (w,)).fetchone()
        if r and r[0] != w:
            out.append(r[0])
    try:
        cands = dic._lemmas(w)
    except Exception:  # noqa: BLE001
        cands = []
    for b in cands:
        if b == w or b in out:
            continue
        if c is not None:
            with dic._lock:
                known = c.execute("SELECT 1 FROM entry WHERE word = ? UNION SELECT 1 FROM headword WHERE word = ?", (b, b)).fetchone()
            if not known:
                continue
        out.append(b)
    return out[:2]


# ---------------------------------------------------------------- the chain
def _rank(v: Dict[str, Any], accent: str) -> tuple:
    a = v.get("accent", "")
    pref = 0 if accent in ("any", "") or a == accent else 1 if a in ("us", "uk") else 2
    if accent == "any":
        pref = 0
    return (pref, {"exact": 0, "case": 0, "lemma": 1}.get(v.get("via", ""), 0), SOURCES.index(v["source"]))


def _label(v: Dict[str, Any]) -> str:
    bits = [x for x in (v.get("pos", ""), ACCENT_LABEL.get(v.get("accent", ""), "")) if x]
    if v.get("source") == "lingualibre":
        bits.append("Lingua Libre" + (f" · {v['speaker']}" if v.get("speaker") else ""))
    if v.get("via") == "lemma":
        bits.append(f"base form “{v.get('form', '')}”")
    return " · ".join(bits)


def find_variants(word: str, timeout: float = 10.0, accent: str = DEFAULT_ACCENT,
                  sources: Iterable[str] = SOURCES, lemmas: bool = True) -> Dict[str, Any]:
    """{"status": "found" | "none" | "busy" | "offline", "variants": [...], "retry_after"?, "error"?} — every recording
    found, the preferred accent first. Network only; no cache (see variants())."""
    accent = accent if accent in ACCENTS else DEFAULT_ACCENT
    t_end = _now() + max(8.0, timeout * 2.5)
    busy: List[Busy] = []
    offline: List[str] = []
    found: List[Dict[str, Any]] = []
    answered: List[str] = []
    srcs = [s for s in sources if s in SOURCE_FUNCS]

    def run_chain(form: str, via: str) -> None:
        for s in srcs:
            if found and (accent == "any" or any(v["accent"] == accent for v in found)):
                return  # the preferred accent is there: no need to ask the next source
            if _now() > t_end:
                offline.append("too slow")
                return
            try:
                got = SOURCE_FUNCS[s](form, timeout)
            except Busy as e:
                busy.append(e)
                continue
            except Offline as e:
                offline.append(f"{s}: {e}")
                continue
            except Exception as e:  # noqa: BLE001 — a source that answers nonsense is skipped
                offline.append(f"{s}: {type(e).__name__}")
                continue
            have = {v["url"] for v in found}
            for v in got:
                if v["url"] in have:
                    continue
                v["via"] = "lemma" if via == "lemma" else "case" if v.get("form") and v["form"] != form else "exact"
                found.append(v)
                have.add(v["url"])
            answered.append(s)

    run_chain(word, "exact")
    if not found and lemmas and not busy:
        for base in lemma_forms(word):
            run_chain(base, "lemma")
            if found:
                break
    if not found:
        if busy:
            ra = max(b.retry_after for b in busy)
            return {"status": "busy", "variants": [], "retry_after": ra,
                    "error": f"the pronunciation servers are busy ({', '.join(sorted({b.host for b in busy}))}) — try again in a moment"}
        if offline and not answered:
            return {"status": "offline", "variants": [], "error": "; ".join(offline[:3])}
        return {"status": "none", "variants": [], "partial": bool(offline)}  # partial: not remembered
    found.sort(key=lambda v: _rank(v, accent))
    seen: Dict[str, int] = {}
    for v in found:
        v["id"] = hashlib.sha1(v["url"].encode()).hexdigest()[:10]
        lab = _label(v) or "recording"
        seen[lab] = seen.get(lab, 0) + 1
        v["label"] = lab if seen[lab] == 1 else f"{lab} ({seen[lab]})"  # two speakers, same accent: "UK", "UK (2)"
        v["source_name"] = SOURCE_NAMES[v["source"]]
    return {"status": "found", "variants": found, "partial": bool(busy or offline)}


# ---------------------------------------------------------------- disk cache (answers with a TTL, clips for good)
def cache_dir() -> Path:
    from . import dictionary as dic
    return dic.say_cache_dir()


def _key(word: str, accent: str) -> str:
    return hashlib.sha256(f"{word.lower()}|{accent}".encode("utf-8")).hexdigest()[:32]


def _clip_path(url: str) -> Path:
    return cache_dir() / f"clip-{hashlib.sha256(url.encode('utf-8')).hexdigest()[:32]}.audio"


def _lock_for(k: str) -> threading.Lock:
    with _cool_lock:
        return _busy_locks.setdefault(k, threading.Lock())


def variants(word: str, timeout: float = 10.0, accent: str = DEFAULT_ACCENT, cached_only: bool = False) -> Dict[str, Any]:
    """find_variants() through the disk cache: found → FOUND_TTL_DAYS, none → MISS_TTL_DAYS; busy / offline are never
    remembered. cached_only: never the network ("not_cached" when nothing is known)."""
    w = str(word or "").strip()
    if not _WORD.fullmatch(w) or len(w) > 40:
        return {"status": "invalid", "variants": []}
    accent = accent if accent in ACCENTS else DEFAULT_ACCENT
    k = _key(w, accent)
    f = cache_dir() / "index" / f"{k}.json"
    with _lock_for(k):
        if CACHE_ENABLED:
            try:
                doc = json.loads(f.read_text())
                ttl = (FOUND_TTL_DAYS if doc.get("status") == "found" else MISS_TTL_DAYS) * 86400
                if _now() - float(doc.get("t", 0)) < ttl:
                    return dict(doc, cached=True)
            except (OSError, ValueError):
                pass
        if cached_only:
            return {"status": "not_cached", "variants": []}
        got = find_variants(w, timeout, accent)
        if CACHE_ENABLED and (got["status"] == "found" or got["status"] == "none" and not got.get("partial")):
            try:
                f.parent.mkdir(parents=True, exist_ok=True)
                tmp = f.with_suffix(f".{os.getpid()}.{threading.get_ident()}.part")
                tmp.write_text(json.dumps(dict(got, t=_now(), word=w, accent=accent)))
                os.replace(tmp, f)
            except OSError:
                pass
        return got


def audio_type(data: bytes) -> str:
    if data.startswith(b"OggS"):
        return "audio/ogg"
    if data.startswith(b"ID3") or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "audio/mpeg"
    if data.startswith(b"RIFF"):
        return "audio/wav"
    if data.startswith(b"fLaC"):
        return "audio/flac"
    return ""


def clip(url: str, timeout: float = 10.0, cached_only: bool = False) -> Dict[str, Any]:
    """{"status": "hit" | "miss" | "not_cached" | "busy" | "offline" | "none", "data"?, "type"?} for one recording."""
    p = _clip_path(url)
    try:
        data = p.read_bytes()
        os.utime(p, None)
        return {"status": "hit", "data": data, "type": audio_type(data) or "audio/ogg"}
    except OSError:
        pass
    if cached_only:
        return {"status": "not_cached"}
    if not audio_allowed(url):
        return {"status": "none"}
    try:
        _st, data = http_get(url, timeout, max_bytes=3_000_000)
    except Busy as e:
        return {"status": "busy", "retry_after": e.retry_after}
    except Offline:
        return {"status": "offline"}
    ct = audio_type(data)
    if not ct:
        return {"status": "none"}
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(f".{os.getpid()}.{threading.get_ident()}.part")
        tmp.write_bytes(data)
        os.replace(tmp, p)
    except OSError:
        pass
    return {"status": "miss", "data": data, "type": ct}


PUBLIC = ("id", "accent", "pos", "label", "source", "source_name", "form", "via", "file", "url")


def public(vs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [{k: v.get(k, "") for k in PUBLIC} for v in vs]


def sample(word: str, timeout: float = 10.0, cached_only: bool = False, accent: str = DEFAULT_ACCENT,
           variant: Optional[str] = None) -> Dict[str, Any]:
    """The audio of one recording of a word (the preferred one, or ``variant`` by id) →
    {"status": "hit" | "miss" | "none" | "busy" | "offline" | "not_cached" | "invalid", "data"?, "type"?, "variant"?,
    "variants": [...public...], "retry_after"?}."""
    vs = variants(word, timeout, accent, cached_only)
    st = vs["status"]
    if st != "found":
        return {k: vs[k] for k in ("status", "retry_after", "error") if k in vs} | {"variants": []}
    lst = vs["variants"]
    pick = [v for v in lst if v.get("id") == variant] if variant else []
    order = pick + [v for v in lst if v not in pick]
    last: Dict[str, Any] = {"status": "none"}
    for v in order[:3]:
        got = clip(v["url"], timeout, cached_only)
        if got.get("data"):
            return dict(got, variant=public([v])[0], variants=public(lst))
        last = got
        if got["status"] in ("busy", "offline", "not_cached"):
            break
    return dict(last, variants=public(lst))
