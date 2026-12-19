"""Offline dictionary + English→Persian translator for the Studio prompter (tap a word, select a sentence).

Everything runs on this machine after a one-time ``python3 -m khordegir dictionary --install`` that downloads the data
into ``~/.cache/khordegir/dictionary/`` (``KHORDEGIR_CACHE`` moves it), checks each file's SHA-256 and test-looks-up a
few words. Sources (all open; see LICENSES in the repo root of the Studio):

* **Open English WordNet 2024** (``wn`` package, lexicon ``oewn:2024``, CC BY 4.0) — part of speech, definitions,
  examples, synonyms; lemmatisation (``running`` → ``run``) with wn's Morphy.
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
import urllib.request
import zipfile
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Optional

INSTALL_CMD = "python3 -m khordegir dictionary --install"
WN_LEXICON = "oewn:2024"
ARGOS_DIR = "translate-en_fa-1_5"
MAX_TRANSLATE = 2000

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
    "wordnet": {"license": "CC BY 4.0 (Open English WordNet 2024, via the MIT-licensed wn package)"},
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


def fa_ready() -> bool:
    return _db_path().is_file() and (data_dir() / "en-fa.ok").is_file()


def argos_ready() -> bool:
    a = _argos_path()
    return (a / "model" / "model.bin").is_file() and (a / "sentencepiece.model").is_file()


def status() -> Dict[str, Any]:
    m = _mods()
    st = {
        "dir": str(data_dir()),
        "wordnet": wordnet_ready() and m["wn"],
        "persian_dictionary": fa_ready(),
        "translator": argos_ready() and m["ctranslate2"] and m["sentencepiece"],
        "packages": m,
    }
    st["ok"] = bool(st["wordnet"] or st["persian_dictionary"] or st["translator"])
    st["complete"] = bool(st["wordnet"] and st["persian_dictionary"] and st["translator"])
    if not st["complete"]:
        missing = [k for k, v in m.items() if not v]
        st["hint"] = (f"pip install {' '.join(missing)} && " if missing else "") + INSTALL_CMD
    return st


def _need(what: str) -> NotInstalled:
    m = [k for k, v in _mods().items() if not v]
    pip = f"pip install {' '.join(m)} && " if m else ""
    return NotInstalled(f"The offline {what} is not installed — run once: {pip}{INSTALL_CMD}")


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
        en = wn.Wordnet(WN_LEXICON)  # exact lookups; Morphy only proposes the base forms
        _wn["morphy"] = Morphy()  # unbound: instant (bound to the lexicon it indexes every lemma, ~5 s); forms are checked below
        _wn["en"] = en
        return en


def _fa_db() -> sqlite3.Connection:
    with _lock:
        if "fa" not in _db:
            if not fa_ready():
                raise _need("English–Persian dictionary")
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
            raise _need("translator (Argos en→fa model)")
        try:
            import ctranslate2  # type: ignore
            import sentencepiece  # type: ignore
        except ImportError:
            raise _need("translator (Argos en→fa model)")
        a = _argos_path()
        _mt["tr"] = ctranslate2.Translator(str(a / "model"), device="cpu", inter_threads=1,
                                           intra_threads=max(1, min(4, os.cpu_count() or 1)))
        _mt["sp"] = sentencepiece.SentencePieceProcessor(model_file=str(a / "sentencepiece.model"))
        return _mt["tr"], _mt["sp"]


# ---------------------------------------------------------------- words
_WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")


def normalize(word: str) -> str:
    w = str(word or "").replace("’", "'").replace("‘", "'").strip()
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
    cands = {word}
    for fs in (_wn["morphy"](word) or {}).values():
        cands |= set(fs)
    pairs: List[tuple] = []
    for f in sorted(cands, key=lambda x: (x != word, x)):
        for x in en.words(f):
            if x.lemma().isupper() and len(x.lemma()) > 1:  # it ≠ IT, us ≠ US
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


def lookup(word: str) -> Dict[str, Any]:
    w = normalize(word)
    if not w:
        raise ValueError("no English word given")
    with _lock:
        if w in _lru:
            _lru.move_to_end(w)
            return dict(_lru[w], cached=True)
    t0 = time.perf_counter()
    have_wn, have_fa, have_mt = wordnet_ready(), fa_ready(), argos_ready()
    if not (have_wn or have_fa or have_mt):
        raise _need("dictionary")
    lemmas = _lemmas(w)
    res: Dict[str, Any] = {"ok": True, "word": w, "lemma": w, "lemmas": lemmas, "ipa": "", "pos": [], "senses": [],
                           "examples": [], "synonyms": [], "fa": [], "fa_source": "", "sources": []}
    # English senses (WordNet): the word and its base forms
    if have_wn:
        try:
            en = _wordnet()
            seen, senses = set(), []
            # an inflected form (running, years) means its base word first: run (verb), year
            for form, wpos in _forms(w):
                for s in _synsets(form, wpos):
                    if s.id in seen:
                        continue
                    seen.add(s.id)
                    pos = {"s": "adj", "a": "adj", "n": "noun", "v": "verb", "r": "adv"}.get(s.pos, s.pos)
                    senses.append({"pos": pos, "lemma": form, "definition": s.definition() or "",
                                   "examples": list(s.examples())[:2],
                                   "synonyms": [x for x in s.lemmas() if x.lower() not in (w, form)][:5]})
            res["senses"] = senses[:8]
            res["pos"] = list(dict.fromkeys(x["pos"] for x in senses))
            res["examples"] = list(dict.fromkeys(e for x in senses for e in x["examples"]))[:3]
            res["synonyms"] = list(dict.fromkeys(y for x in senses for y in x["synonyms"]))[:8]
            if senses:
                res["sources"].append("Open English WordNet 2024 (CC BY 4.0)")
                res["lemma"] = senses[0]["lemma"]
        except NotInstalled:
            pass
    # Persian meanings: the word as written first (running = دویدن، جاری…), then its lemma
    if have_fa:
        rows, ipa, ipa_word = {}, "", ""
        for form in dict.fromkeys([w, res["lemma"]] + lemmas):
            r = _fa_rows(form)
            if r.get("ipa") and not ipa:
                ipa, ipa_word = r["ipa"], form
            if r and not rows and (r["mit"] or r["wikt"]):
                rows = dict(r, form=form)
        res["ipa"], res["ipa_word"] = ipa, ipa_word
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
    if not res["senses"] and not res["fa"]:
        res.update(ok=False, error=f"“{w}” is not in the offline dictionary")
    res["ms"] = round((time.perf_counter() - t0) * 1000, 1)
    res["installed"] = {"wordnet": have_wn, "persian_dictionary": have_fa, "translator": have_mt}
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
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(s["url"], headers={"User-Agent": "khordegir-studio"})
    with urllib.request.urlopen(req, timeout=60) as r, tmp.open("wb") as fh:
        shutil.copyfileobj(r, fh, 1 << 20)
    got = _sha256(tmp)
    if got != s["sha256"]:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"{s['file']}: checksum mismatch (got {got[:12]}…, want {s['sha256'][:12]}…) — the upstream file changed")
    os.replace(tmp, dest)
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


def install(log=print, parts=("wordnet", "persian", "translator")) -> Dict[str, Any]:
    """Download, convert and verify everything (idempotent). Returns sizes in bytes."""
    d = data_dir(); d.mkdir(parents=True, exist_ok=True)
    reset()
    sizes: Dict[str, Any] = {}
    if "wordnet" in parts:
        log("WordNet (Open English WordNet 2024, CC BY 4.0)")
        import wn  # type: ignore
        wn.config.data_directory = str(d / "wn")
        if not wordnet_ready():
            t0 = time.time()
            wn.download(WN_LEXICON, progress_handler=None)
            (d / "wn" / "ok").write_text(WN_LEXICON)
            log(f"  ✓ downloaded + indexed in {time.time() - t0:.1f} s")
        sizes["wordnet"] = _du(d / "wn")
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
    sizes["downloads"] = _du(d / "downloads") + _du(d / "wn" / "downloads")
    sizes["total_on_disk"] = _du(d)
    reset()
    return sizes


def verify(log=print) -> Dict[str, Any]:
    """Look up a few words and translate one sentence; raises when anything is missing."""
    out: Dict[str, Any] = {}
    for w in ("remarkable", "running"):
        t0 = time.perf_counter(); r = lookup(w); out[w] = dict(r, wall_ms=round((time.perf_counter() - t0) * 1000, 1))
        if not r.get("ok"):
            raise RuntimeError(f"lookup {w!r} failed: {r.get('error')}")
    s = "For 167 years it beat every mathematician."
    t0 = time.perf_counter(); r = translate(s); out["sentence"] = dict(r, wall_ms=round((time.perf_counter() - t0) * 1000, 1))
    t0 = time.perf_counter(); translate(s); out["sentence_cached_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    return out


# ---------------------------------------------------------------- personal word list (per user, beside prefs.json)
class WordList:
    FIELDS = ("word", "lemma", "fa", "definition", "context", "added")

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

    def add(self, item: Dict[str, Any]) -> Dict[str, Any]:
        word = normalize(item.get("word", ""))
        if not word:
            raise ValueError("no English word to save")
        with _lock:
            words = [w for w in self.all() if w["word"] != word]
            entry = {"word": word, "lemma": str(item.get("lemma") or word)[:80], "fa": str(item.get("fa") or "")[:400],
                     "definition": str(item.get("definition") or "")[:400], "context": str(item.get("context") or "")[:400],
                     "added": time.strftime("%Y-%m-%d %H:%M")}
            words.insert(0, entry)
            self._save(words)
        return entry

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
            wr.writerow([w.get(k, "") for k in self.FIELDS])
        return ("\ufeff" + buf.getvalue()).encode("utf-8")  # BOM: Excel opens the Persian column correctly
