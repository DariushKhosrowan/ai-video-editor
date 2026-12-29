#!/usr/bin/env python3
"""Build the Studio dictionary's v2 data packs (pictures + simple definitions) from open sources.

Maintainers only — users never run this: ``python3 -m khordegir dictionary --install`` downloads the finished packs
(pinned by SHA-256, published as assets of the GitHub release ``dictionary-data-v2``). Rebuild with::

    python3 tools/build_dictionary_v2.py --work /tmp/dv2 all      # needs the English dictionary installed (WordNet)

Stages (each caches its downloads in --work, so a rerun is cheap):

* ``pictures`` → ``en-pictures.sqlite``: Wikidata items carrying a WordNet 3.1 synset ID (P8814) and an image (P18),
  mapped to Open English WordNet 2024 synsets through the Collaborative Interlingual Index (CILI ili-map-pwn31.tab), with
  each Commons file's author and licence (Commons API extmetadata). Only public-domain / CC0 / CC BY / CC BY-SA files
  are kept. The images themselves stay on Wikimedia Commons (loaded over the network, thumbnails); OpenMoji icons
  (CC BY-SA 4.0) matched to a sense by its emoji name + WordNet category are stored inside the pack (offline fallback).
* ``simple`` → ``en-simple.sqlite``: learner-friendly definitions — Simple English Wiktionary (kaikki.org wiktextract,
  CC BY-SA 4.0) first, English Wiktionary glosses (kaikki.org, CC BY-SA 4.0) for words Simple Wiktionary lacks, an
  inflection index (forms → headword), and a frequency band from wordfreq (data CC BY-SA 4.0).
* ``package`` → gzip each pack and print its size + SHA-256 for ``khordegir/dictionary.py`` SOURCES.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import html
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

UA = "KhordegirStudio-dictionary-build/2.0 (https://github.com/DariushKhosrowan/ai-video-editor; hark@users.noreply.github.com)"
WDQS = "https://query.wikidata.org/sparql"
CILI31 = "https://raw.githubusercontent.com/globalwordnet/cili/master/ili-map-pwn31.tab"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
SIMPLE_URL = "https://kaikki.org/simplewiktionary/raw-wiktextract-data.jsonl.gz"
ENWIKT_URL = "https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl.gz"
OPENMOJI_JSON = "https://raw.githubusercontent.com/hfg-gmuend/openmoji/15.1.0/data/openmoji.json"
OPENMOJI_SVG = "https://raw.githubusercontent.com/hfg-gmuend/openmoji/15.1.0/color/svg/{}.svg"
PACK_VERSION = "2"

FREE = re.compile(r"^(cc0|cc-zero|public domain|pd\b|pd-|cc by(-sa)?( \d(\.\d)?)?( [a-z]{2,})?$|cc-by(-sa)?-\d(\.\d)?)", re.I)
RASTER = {"image/jpeg", "image/png", "image/gif", "image/svg+xml", "image/webp", "image/tiff"}


def get(url, data=None, tries=5, timeout=120, accept=None):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **({"Accept": accept} if accept else {})})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 — transient network errors: back off and retry
            if i == tries - 1:
                raise
            wait = 5 * (i + 1)
            if getattr(e, "code", 0) == 429:
                wait = 30 * (i + 1)
            print(f"  … {e} — retry in {wait}s", file=sys.stderr)
            time.sleep(wait)


def cached(work: Path, name: str, url: str) -> Path:
    p = work / name
    if not p.is_file():
        print(f"↓ {url}")
        tmp = p.with_suffix(p.suffix + ".part")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=300) as r, tmp.open("wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        tmp.replace(p)
    return p


def wordnet():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from khordegir import dictionary as dic
    import wn  # type: ignore
    wn.config.data_directory = str(dic.data_dir() / "wn")
    return wn.Wordnet(dic.WN_LEXICON)


def strip_html(s: str) -> str:
    s = re.sub(r"<br\s*/?>", " ", str(s or ""))
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- pictures
def commons_meta(files, work: Path):
    out_p = work / "commons-meta.jsonl"
    have = {}
    if out_p.is_file():
        for line in out_p.read_text(encoding="utf-8").splitlines():
            d = json.loads(line); have[d["file"]] = d
    todo = [f for f in dict.fromkeys(files) if f not in have]
    print(f"Commons metadata: {len(have):,} cached, {len(todo):,} to fetch")
    batches = [todo[i:i + 50] for i in range(0, len(todo), 50)]

    def one(batch):
        q = {"action": "query", "format": "json", "formatversion": "2", "prop": "imageinfo",
             "iiprop": "extmetadata|size|mime", "iiextmetadatafilter": "LicenseShortName|Artist|LicenseUrl|UsageTerms|Credit",
             "titles": "|".join("File:" + f for f in batch)}
        j = json.loads(get(COMMONS_API, urllib.parse.urlencode(q).encode()))
        norm = {n["to"]: n["from"] for n in j.get("query", {}).get("normalized", [])}
        res = []
        for pg in j.get("query", {}).get("pages", []):
            t = pg.get("title", "")
            name = norm.get(t, t)[5:] if norm.get(t, t).startswith("File:") else t[5:]
            ii = (pg.get("imageinfo") or [{}])[0]
            em = ii.get("extmetadata") or {}
            v = lambda k: strip_html((em.get(k) or {}).get("value", ""))  # noqa: E731
            res.append({"file": name.replace("_", " "), "missing": bool(pg.get("missing")), "w": ii.get("width"), "h": ii.get("height"),
                        "mime": ii.get("mime"), "licence": v("LicenseShortName"), "licence_url": v("LicenseUrl"),
                        "artist": v("Artist")[:200], "credit": v("Credit")[:200]})
        return res

    with out_p.open("a", encoding="utf-8") as f, ThreadPoolExecutor(3) as ex:
        for i, res in enumerate(ex.map(one, batches)):
            for d in res:
                have[d["file"]] = d; f.write(json.dumps(d, ensure_ascii=False) + "\n")
            if i % 50 == 0:
                print(f"  {i * 50:,}/{len(todo):,}", flush=True); f.flush()
    return have


EMOJI_ROOTS = {  # OpenMoji group → OEWN 2024 root synsets a matched sense must descend from (precision over recall)
    "food-drink": ["00021445-n", "07571428-n", "07897775-n", "13155706-n", "07723196-n", "07572999-n", "00022119-n"],  # food, solid food, beverage, fruit, vegetable, dish, artifact
    "animals-nature": ["00015568-n", "00017402-n", "00004475-n", "00027365-n", "09310874-n", "11428673-n", "09262646-n"],  # animal, plant, organism, location, formation, phenomenon, celestial body
    "travel-places": ["00022119-n", "00027365-n", "09310874-n", "11428673-n", "09262646-n"],
    "objects": ["00022119-n"], "activities": ["00022119-n", "00408356-n", "00524569-n"],  # artifact; activity, sport
    "people-body": ["05227735-n", "00007846-n"],  # body part, person
    "symbols": ["06819327-n", "06806088-n"],
}
COLOURS = {"red", "green", "yellow", "blue", "black", "white", "brown", "orange", "purple", "grey", "gray", "pink"}


def emoji_matches(en, work: Path):
    try:
        data = json.loads(cached(work, "openmoji.json", OPENMOJI_JSON).read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"OpenMoji skipped: {e}"); return []
    roots = {g: [en.synset("oewn-" + o) for o in offs] for g, offs in EMOJI_ROOTS.items()}
    anc_cache = {}

    def ancestors(s):
        if s.id not in anc_cache:
            seen, todo = set(), [s]
            while todo:
                x = todo.pop()
                for h in x.hypernyms() + x.get_related("instance_hypernym"):
                    if h.id not in seen:
                        seen.add(h.id); todo.append(h)
            anc_cache[s.id] = seen
        return anc_cache[s.id]

    out, used = [], set()
    for e in data:
        if e.get("skintone") or not e.get("annotation") or e.get("group") in ("flags", "extras-openmoji", "extras-unicode", "component"):
            continue
        ann = e["annotation"].lower().strip()
        rs = roots.get(e.get("group"), [])
        if not rs:
            continue
        cands = [ann]
        words = ann.split()
        if len(words) == 2 and words[1] == "face" and e.get("group") == "animals-nature":  # "dog face" → dog
            cands.append(words[0])
        if len(words) == 2 and words[0] in COLOURS:  # "red apple" → apple
            cands.append(words[1])
        hints = {t.strip().lower() for t in (e.get("tags") or "").split(",") + (e.get("openmoji_tags") or "").split(",") if t.strip()}
        hints |= set(words)
        for c in cands:
            ss = [s for s in en.synsets(c, pos="n") if any(r.id in ancestors(s) or r.id == s.id for r in rs)
                  and not any(l[:1].isupper() for l in s.lemmas()[:1])]  # no towns / people for a common-noun emoji

            def score(s):
                text = set(re.findall(r"[a-z]+", (s.definition() or "").lower()))
                for h in s.hypernyms():
                    text |= {w for l in h.lemmas() for w in l.lower().split()}
                return len(hints & text)
            pick = max(ss, key=lambda s: (score(s), -ss.index(s))) if ss else None
            if pick and pick.id not in used:
                used.add(pick.id)
                out.append((pick.id, e["hexcode"], e["annotation"], c))
                break
    print(f"OpenMoji: {len(out):,} senses matched")
    return out


def _artist(a: str) -> str:
    a = re.sub(r"\s+", " ", a).strip()
    m = re.fullmatch(r"(.+?)\s*\1", a)  # "Unknown authorUnknown author" (Commons' HTML twice)
    return (m.group(1) if m else a)[:160]


def build_pictures(work: Path, out: Path):
    en = wordnet()
    q = "SELECT ?item ?ss ?img WHERE { ?item wdt:P8814 ?ss . ?item wdt:P18 ?img . }"
    p = work / "wd-p8814-p18.tsv"
    if not p.is_file():
        print("↓ Wikidata P8814 × P18 (WDQS)")
        p.write_bytes(get(WDQS + "?" + urllib.parse.urlencode({"query": q}), accept="text/tab-separated-values", timeout=300))
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines()[1:]:
        it, ss, img = line.split("\t")[:3]
        rows.append((it.rsplit("/", 1)[-1].rstrip(">"), ss.strip('"'), urllib.parse.unquote(img.rsplit("/", 1)[-1].rstrip(">"))))
    if len(rows) < 20000:
        raise SystemExit(f"WDQS answer looks truncated ({len(rows)} rows)")
    m31 = {}
    for line in cached(work, "ili-map-pwn31.tab", CILI31).read_text().splitlines():
        i, o = line.split()[:2]; m31[o] = i
    ili2 = {}
    for s in en.synsets():
        if s.ili:
            ili2[s.ili if isinstance(s.ili, str) else s.ili.id] = s.id
    # supplement: English noun lexemes whose sense names an item with a picture (P5137 → P18) but no WordNet ID; the
    # lexeme's lemma is matched to an OEWN noun sense — its only sense, or the one whose definition shares ≥ 2 content
    # words with the item's description (else skipped: a wrong picture is worse than none)
    lq = ("SELECT ?lemma ?item ?img ?desc WHERE { ?l dct:language wd:Q1860 ; wikibase:lexicalCategory wd:Q1084 ; wikibase:lemma ?lemma ;"
          " ontolex:sense ?s . ?s wdt:P5137 ?item . ?item wdt:P18 ?img . FILTER NOT EXISTS { ?item wdt:P8814 [] }"
          " OPTIONAL { ?item schema:description ?desc . FILTER(LANG(?desc) = \"en\") } }")
    lp = work / "wd-lexeme-p5137.tsv"
    if not lp.is_file():
        print("↓ Wikidata English noun lexemes P5137 × P18 (WDQS)")
        lp.write_bytes(get(WDQS + "?" + urllib.parse.urlencode({"query": lq}), accept="text/tab-separated-values", timeout=300))
    lex = []
    for line in lp.read_text(encoding="utf-8").splitlines()[1:]:
        f = line.split("\t")
        if len(f) < 3:
            continue
        lemma = re.sub(r'^"(.*)"@en.*$', r"\1", f[0])
        desc = re.sub(r'^"(.*)"@en.*$', r"\1", f[3]) if len(f) > 3 and f[3] else ""
        lex.append((lemma, f[1].rsplit("/", 1)[-1].rstrip(">"), urllib.parse.unquote(f[2].rsplit("/", 1)[-1].rstrip(">")), desc))
    meta = commons_meta([r[2] for r in rows] + [x[2] for x in lex], work)
    kept, why = collections.defaultdict(list), collections.Counter()
    for item, ss, f in rows:
        sid = ili2.get(m31.get(ss) or m31.get(ss.replace("-s", "-a"), ""))
        if not sid:
            why["no OEWN synset"] += 1; continue
        m = meta.get(f) or {}
        if m.get("missing") or not m.get("mime"):
            why["file missing on Commons"] += 1; continue
        if m["mime"] not in RASTER:
            why["not an image (" + m["mime"] + ")"] += 1; continue
        lic = m.get("licence", "")
        if not FREE.match(lic.strip()):
            why["licence not PD/CC: " + (lic or "?")] += 1; continue
        if any(x["file"] == f for x in kept[sid]) or len(kept[sid]) >= 3:
            continue
        kept[sid].append({"file": f, "item": item, **{k: m.get(k) for k in ("w", "h", "licence", "licence_url", "artist", "credit")}})
    n_wd = len(kept)
    STOP = {"a", "an", "the", "of", "or", "and", "in", "on", "to", "for", "with", "by", "as", "is", "that", "which", "from", "at",
            "any", "its", "it", "be", "used", "usually", "especially", "such", "other", "type", "kind", "form", "something", "one"}
    content = lambda t: {w for w in re.findall(r"[a-z]+", t.lower()) if w not in STOP and len(w) > 2}  # noqa: E731
    lex_n = collections.Counter()
    for lemma, item, f, desc in lex:
        ss = [x for x in en.synsets(lemma, pos="n") if x.lemmas() and not x.lemmas()[0][:1].isupper() or lemma[:1].isupper()]
        if not ss:
            lex_n["no OEWN noun"] += 1; continue
        if len(ss) == 1:
            pick = ss[0]
        else:
            d = content(desc + " " + lemma)
            sc = sorted(((len(d & (content(x.definition() or "") | {w for h in x.hypernyms() for l in h.lemmas() for w in content(l)})), -i, x)
                         for i, x in enumerate(ss)), key=lambda t: t[:2], reverse=True)
            if sc[0][0] < 2 or (len(sc) > 1 and sc[0][0] == sc[1][0]):
                lex_n["ambiguous"] += 1; continue
            pick = sc[0][2]
        if pick.id in kept:
            lex_n["sense already pictured"] += 1; continue
        m = meta.get(f) or {}
        if m.get("missing") or m.get("mime") not in RASTER or not FREE.match((m.get("licence") or "").strip()):
            lex_n["file / licence"] += 1; continue
        kept[pick.id].append({"file": f, "item": item, **{k: m.get(k) for k in ("w", "h", "licence", "licence_url", "artist", "credit")}})
        lex_n["added"] += 1
    print(f"Lexeme supplement: {dict(lex_n)}")
    print(f"Pictures: {len(kept):,} senses ({n_wd:,} via P8814), {sum(map(len, kept.values())):,} images; dropped: {dict(why.most_common(12))}")
    emo = emoji_matches(en, work)
    tmp = out.with_suffix(".tmp"); tmp.unlink(missing_ok=True)
    c = sqlite3.connect(str(tmp))
    c.executescript("""
      CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT);
      CREATE TABLE pic (synset TEXT, n INTEGER, file TEXT, item TEXT, w INTEGER, h INTEGER, licence TEXT, licence_url TEXT,
                        artist TEXT, PRIMARY KEY (synset, n)) WITHOUT ROWID;
      CREATE TABLE emoji (synset TEXT PRIMARY KEY, hex TEXT, name TEXT, svg BLOB) WITHOUT ROWID;
    """)
    for sid, imgs in kept.items():
        for n, x in enumerate(imgs):
            c.execute("INSERT INTO pic VALUES (?,?,?,?,?,?,?,?,?)", (sid, n, x["file"], x["item"], x["w"], x["h"], x["licence"],
                                                                     x["licence_url"], _artist(x["artist"] or x["credit"] or "")))

    def svg(hexcode):
        p = work / "openmoji" / f"{hexcode}.svg"
        if not p.is_file():
            p.parent.mkdir(exist_ok=True)
            p.write_bytes(get(OPENMOJI_SVG.format(hexcode)))
        return p.read_bytes()
    with ThreadPoolExecutor(8) as ex:
        svgs = list(ex.map(lambda e: (e, svg(e[1])), emo))
    for (sid, hx, name, _w), b in svgs:
        b = re.sub(rb"\s+", b" ", b)
        c.execute("INSERT OR IGNORE INTO emoji VALUES (?,?,?,?)", (sid, hx, name, gzip.compress(b, 9)))
    common = sum(1 for sid in kept if not en.synset(sid).lemmas()[0][:1].isupper())
    stats = {"senses_with_pictures": len(kept), "senses_via_wordnet_id": n_wd, "senses_via_lexemes": len(kept) - n_wd,
             "common_noun_senses_with_pictures": common, "images": sum(map(len, kept.values())), "senses_with_emoji": len(emo),
             "senses_with_any": len(set(kept) | {e[0] for e in emo}), "built": time.strftime("%Y-%m-%d"),
             "wordnet": "oewn:2024", "version": PACK_VERSION}
    words = set()
    for sid in set(kept) | {e[0] for e in emo}:
        words.update(en.synset(sid).lemmas())
    stats["words_with_pictures"] = len(words)
    for k, v in stats.items():
        c.execute("INSERT INTO meta VALUES (?,?)", (k, str(v)))
    c.commit(); c.execute("VACUUM"); c.close()
    tmp.replace(out)
    print(f"✓ {out.name} {out.stat().st_size / 1e6:.1f} MB {stats}")
    return stats


# ---------------------------------------------------------------- simple definitions
POS_MAP = {"noun": "noun", "verb": "verb", "adj": "adj", "adjective": "adj", "adv": "adv", "adverb": "adv", "name": "name",
           "pron": "pron", "pronoun": "pron", "prep": "prep", "preposition": "prep", "conj": "conj", "conjunction": "conj",
           "intj": "interj", "interjection": "interj", "det": "det", "determiner": "det", "num": "num", "phrase": "phrase",
           "prep_phrase": "phrase", "contraction": "contraction", "abbrev": "abbr", "particle": "particle", "article": "det"}
BAD_TAGS = {"obsolete", "archaic", "rare", "dated", "nonstandard", "misspelling", "historical", "uncommon", "vulgar", "offensive",
            "derogatory", "slur", "pejorative", "ethnic"}
SENSE_MAX, EX_MAX = 6, 2
# Simple Wiktionary writes inflections as ordinary senses: "The simple past of run." → an inflection, not a definition
FORM_OF = re.compile(r"^(?:it is |this is )?(?:the |an? )?(?:simple past(?: tense)?|past tense|past participle|present participle|"
                     r"third[- ]person singular(?: (?:simple )?present)?(?: (?:tense|form))?|(?:singular )?present(?: tense)?|plural(?: form)?|comparative|superlative|gerund|"
                     r"(?:simple )?past(?: form)?)(?: (?:form|tense))?(?: and past participle)?(?: form)? of (?:the (?:word|verb|noun|adjective) )?"
                     r"[\"“']?([a-z][a-z'\-]{0,30}(?: [a-z'\-]{1,20}){0,2}?)[\"”']?(?:[;,] .*)?\.?$", re.I)


def _clean(t: str) -> str:
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    return t[:400]


def _entries_simple(path: Path):
    for line in gzip.open(path, "rt", encoding="utf-8"):
        d = json.loads(line)
        if d.get("lang_code") != "en" or not d.get("word"):
            continue
        yield d


def _senses(d, simple: bool, forms=None):
    out = []
    for s in d.get("senses") or []:
        g0 = (s.get("glosses") or [""])[-1].strip()
        m = FORM_OF.match(g0) if simple else None
        if m:
            if forms is not None and m.group(1).lower() != str(d.get("word", "")).lower():
                forms.setdefault(str(d.get("word", "")).lower(), m.group(1).lower().strip())
            continue
        tags = set(s.get("tags") or []) | {t.lower() for t in s.get("raw_tags") or []}
        if tags & BAD_TAGS or "form-of" in tags or "alt-of" in tags or s.get("form_of") or s.get("alt_of"):
            continue
        g = s.get("glosses") or []
        if not g:
            continue
        gloss = _clean(g[-1])
        if not gloss or gloss.startswith("(") and gloss.endswith(")"):
            continue
        ex = [_clean(e.get("text")) for e in s.get("examples") or [] if e.get("text") and len(e.get("text")) < 220][:EX_MAX]
        labels = [t for t in (s.get("raw_tags") or [])[:3] if len(t) < 24] if simple else \
                 [t for t in (s.get("tags") or []) if t in ("informal", "slang", "formal", "British", "US", "figuratively", "countable", "uncountable", "transitive", "intransitive")][:3]
        out.append({"d": gloss, "x": ex, "t": labels})
    return out


def build_simple(work: Path, out: Path):
    en = wordnet()
    oewn_pos = collections.defaultdict(set)
    for x in en.words():
        oewn_pos[x.lemma().lower()].add({"n": "noun", "v": "verb", "a": "adj", "s": "adj", "r": "adv"}[x.pos])
    oewn_words = set(oewn_pos)
    sp = cached(work, "simplewiktionary.jsonl.gz", SIMPLE_URL)
    entries = collections.defaultdict(lambda: {"simple": [], "wikt": []})
    forms = {}
    n_simple = 0
    for d in _entries_simple(sp):
        w = d["word"].strip()
        pos = POS_MAP.get(d.get("pos"), d.get("pos") or "")
        if pos == "name" or len(w) > 60:
            continue
        ss = _senses(d, True, forms)
        if not ss:
            continue
        n_simple += 1
        entries[w.lower()]["simple"].append({"pos": pos, "word": w, "senses": ss[:SENSE_MAX]})
        for f in d.get("forms") or []:
            ff = str(f.get("form") or "").strip().lower()
            if ff and ff != w.lower() and len(ff) < 40 and " " not in ff and "tags" in f or (f.get("raw_tags") and ff and " " not in ff and ff != w.lower()):
                forms.setdefault(ff, w.lower())
    print(f"Simple English Wiktionary: {len(entries):,} words")
    ep = cached(work, "enwiktionary-English.jsonl.gz", ENWIKT_URL)
    keep_words = set(oewn_words) | set(entries)
    cmu = Path(os.path.expanduser("~/.cache/khordegir/dictionary/downloads/cmudict.dict"))
    if cmu.is_file():
        for line in cmu.read_text(encoding="utf-8", errors="replace").splitlines():
            if line and not line.startswith(";"):
                keep_words.add(re.sub(r"\(\d+\)$", "", line.split(" ", 1)[0]).lower())
    n = 0
    for line in gzip.open(ep, "rt", encoding="utf-8"):
        n += 1
        if n % 200000 == 0:
            print(f"  English Wiktionary: {n:,} entries read", flush=True)
        d = json.loads(line)
        if d.get("lang_code") != "en":
            continue
        w = str(d.get("word") or "").strip()
        lw = w.lower()
        if not w or len(w) > 60:
            continue
        pos = POS_MAP.get(d.get("pos"), "")
        # inflections: "ran" → run (form_of senses), plus the entry's own forms table
        for s in d.get("senses") or []:
            for fo in s.get("form_of") or []:
                tgt = str(fo.get("word") or "").strip().lower()
                if tgt and tgt != lw and tgt in keep_words and len(lw) < 40:
                    forms.setdefault(lw, tgt)
        if lw not in keep_words or not pos or pos == "name":
            continue
        # a word WordNet knows: only its parts of speech (no "to apple", no "ran" = yarn coils)
        if lw in oewn_pos and pos in ("noun", "verb", "adj", "adv") and pos not in oewn_pos[lw]:
            continue
        ss = _senses(d, False)
        if ss:
            entries[lw]["wikt"].append({"pos": pos, "word": w, "senses": ss[:SENSE_MAX]})
    print(f"Entries: {len(entries):,} words; {len(forms):,} inflected forms")
    try:
        from wordfreq import zipf_frequency  # type: ignore
    except ImportError:
        zipf_frequency = None
        print("wordfreq not installed: no frequency bands (pip install wordfreq)")
    tmp = out.with_suffix(".tmp"); tmp.unlink(missing_ok=True)
    c = sqlite3.connect(str(tmp))
    c.executescript("""
      CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT);
      CREATE TABLE entry (word TEXT PRIMARY KEY, simple TEXT, wikt TEXT, zipf REAL) WITHOUT ROWID;
      CREATE TABLE form (form TEXT PRIMARY KEY, word TEXT) WITHOUT ROWID;
      CREATE TABLE headword (word TEXT PRIMARY KEY, zipf REAL) WITHOUT ROWID;
    """)
    n_s = n_w = 0
    for w, e in entries.items():
        # keep English Wiktionary only for words Simple Wiktionary lacks, or for parts of speech it lacks
        sp_pos = {g["pos"] for g in e["simple"]}
        wk = [g for g in e["wikt"] if g["pos"] not in sp_pos]
        if w in forms and w not in oewn_pos:  # an inflection (ran → run): its own rare senses are noise
            wk = []
        if not e["simple"] and not wk:
            continue
        # merge groups of the same pos (Wiktionary splits etymologies)
        def merge(gs):
            m = collections.OrderedDict()
            for g in gs:
                x = m.setdefault((g["pos"], g["word"]), {"pos": g["pos"], "word": g["word"], "senses": []})
                x["senses"] = (x["senses"] + g["senses"])[:SENSE_MAX]
            return list(m.values())[:6]
        z = round(zipf_frequency(w, "en"), 2) if zipf_frequency else None
        n_s += bool(e["simple"]); n_w += bool(wk)
        c.execute("INSERT INTO entry VALUES (?,?,?,?)", (w, json.dumps(merge(e["simple"]), ensure_ascii=False, separators=(",", ":")) if e["simple"] else None,
                                                         json.dumps(merge(wk), ensure_ascii=False, separators=(",", ":")) if wk else None, z))
    have = {r[0] for r in c.execute("SELECT word FROM entry")}
    c.executemany("INSERT OR IGNORE INTO form VALUES (?,?)", [(f, t) for f, t in forms.items() if t in have and f not in have])
    # the autocomplete list: every headword the popup can show (entries + WordNet lemmas), with a frequency for ranking
    heads = have | {w for w in oewn_words if len(w) < 50}
    c.executemany("INSERT OR IGNORE INTO headword VALUES (?,?)",
                  [(w, round(zipf_frequency(w, "en"), 2) if zipf_frequency else 0.0) for w in heads])
    c.execute("CREATE INDEX headword_zipf ON headword (zipf)")
    stats = {"words_with_simple": n_s, "words_with_wiktionary": n_w, "words_total": len(have), "forms": c.execute("SELECT COUNT(*) FROM form").fetchone()[0],
             "headwords": len(heads), "simple_entries": n_simple, "built": time.strftime("%Y-%m-%d"), "version": PACK_VERSION,
             "simple_source": "kaikki.org simplewiktionary " + time.strftime("%Y-%m"), "frequency": "wordfreq" if zipf_frequency else ""}
    for k, v in stats.items():
        c.execute("INSERT INTO meta VALUES (?,?)", (k, str(v)))
    c.commit(); c.execute("VACUUM"); c.close()
    tmp.replace(out)
    print(f"✓ {out.name} {out.stat().st_size / 1e6:.1f} MB {stats}")
    return stats


def package(work: Path):
    for name in ("en-pictures.sqlite", "en-simple.sqlite"):
        p = work / name
        gz = work / (name + ".gz")
        with p.open("rb") as f, gzip.GzipFile(gz, "wb", 9, mtime=0) as g:
            shutil.copyfileobj(f, g, 1 << 20)
        h = hashlib.sha256(gz.read_bytes()).hexdigest()
        print(json.dumps({"file": gz.name, "size": gz.stat().st_size, "sha256": h, "unpacked": p.stat().st_size,
                          "unpacked_sha256": hashlib.sha256(p.read_bytes()).hexdigest()}))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("stage", choices=["pictures", "simple", "package", "all"])
    ap.add_argument("--work", default="/tmp/dictionary-v2")
    a = ap.parse_args(argv)
    work = Path(a.work); work.mkdir(parents=True, exist_ok=True)
    if a.stage in ("pictures", "all"):
        build_pictures(work, work / "en-pictures.sqlite")
    if a.stage in ("simple", "all"):
        build_simple(work, work / "en-simple.sqlite")
    if a.stage in ("package", "all"):
        package(work)


if __name__ == "__main__":
    main()
