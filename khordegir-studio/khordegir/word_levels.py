"""Word Levels: learn the dictionary's words world by world, the most useful words first.

The word lists are built **offline** from the installed dictionary packs and cached in
``<dictionary dir>/word-levels.json`` (rebuilt only when a pack or this builder changes):

* candidates: the headwords of the simple-definition pack (``en-simple.sqlite``) with a wordfreq Zipf frequency of at
  least ``MIN_ZIPF`` that have their own learner entry (inflections such as *ran* are skipped — they point at *run*);
* category: the WordNet lexicographer file (``noun.food``, ``verb.motion`` …) of the word's first sense in its main part
  of speech (the first part of speech of its learner entry), merged into ``WORLDS`` (~15 friendly groups);
* excluded: offensive words (a short block list + entries whose senses are labelled vulgar / offensive / derogatory /
  slur …), proper nouns (WordNet only knows them capitalised, or the learner entry is a name), function words (no
  WordNet sense), very obscure words (below ``MIN_ZIPF``), non-letters and one-letter words;
* value: Zipf frequency (+0.25 when a Simple English Wiktionary definition exists — easier to learn); each world is
  sorted by value and cut into levels of ``LEVEL_SIZE`` words, at most ``MAX_LEVELS`` per world.

Progress is kept in ``levels-progress.json`` beside ``words.json`` / ``words-progress.json`` (``~/.khordegir``):
``{"levels": {"food:1": {stars, best, right, total, plays, last}}, "settings": {"feed": true}}``. A level is passed with
``PASS`` (80 %) or more right (1 star; 90 % → 2 stars; 100 % → 3 stars); level 1 of every world is open, level n opens
when level n-1 is passed. With ``feed`` on, the words of a passed level go to ★ My words with their Leitner state, so the
existing spaced review (Word Play, ``word_progress.py``) brings them back. XP and the day streak are the Word Play ones.

    GET  /live/levels?today=YYYY-MM-DD   → {ok, ready, building, error?, hint?, worlds, progress, next, summary, stats}
    GET  /live/levels/level?world=food&n=3 → {ok, world, n, words, pool}
    POST /live/levels/progress {day, world, level, results: [{word, correct}], reviews: [...], meanings: {word: text},
                                xp, rounds, settings?: {feed}}
"""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

VERSION = 1
LEVEL_SIZE = 10
MIN_LEVEL = 5          # a last, shorter chunk with fewer words joins the level before it
MAX_LEVELS = 60        # per world (600 words): the rarest words beyond that are left out
MIN_ZIPF = 2.5         # wordfreq Zipf: below this a word is too obscure for a learner
PASS = 0.8

# id, name, icon, blurb, WordNet lexicographer files
WORLDS: List[Tuple[str, str, str, str, Tuple[str, ...]]] = [
    ("food", "Food & Drink", "🍎", "things we eat and drink, cooking and eating", ("noun.food", "verb.consumption")),
    ("people", "People", "🧑", "family, jobs and kinds of people", ("noun.person",)),
    ("body", "Body & Health", "💪", "the body, health and how we are", ("noun.body", "verb.body", "noun.state")),
    ("feelings", "Feelings", "💛", "emotions and what moves us", ("noun.feeling", "verb.emotion", "noun.motive")),
    ("animals", "Animals", "🐾", "animals and creatures", ("noun.animal",)),
    ("nature", "Nature & Weather", "🌿", "plants, materials, weather and the natural world",
     ("noun.plant", "noun.object", "noun.phenomenon", "noun.substance", "verb.weather")),
    ("places", "Places", "🗺️", "places, buildings' surroundings and where things are", ("noun.location",)),
    ("things", "Things & Tools", "🔧", "objects people make and use", ("noun.artifact",)),
    ("motion", "Moving & Travel", "🏃", "going, coming and moving things", ("verb.motion",)),
    ("communication", "Talking & Writing", "💬", "speaking, writing, language and media",
     ("noun.communication", "verb.communication")),
    ("mind", "Mind & Senses", "🧠", "thinking, knowing, seeing and hearing",
     ("noun.cognition", "verb.cognition", "verb.perception")),
    ("time", "Time & Events", "⏰", "time, events and things that happen", ("noun.time", "noun.event", "noun.process")),
    ("society", "Work, Money & Society", "🏛️", "work, money, groups, sport and how people act together",
     ("noun.act", "noun.group", "noun.possession", "verb.possession", "verb.social", "verb.competition")),
    ("actions", "Everyday Actions", "✋", "touching, making, changing and being",
     ("verb.contact", "verb.change", "verb.creation", "verb.stative")),
    ("describing", "Describing Words", "🎨", "adjectives and adverbs, size, shape, amount and qualities",
     ("adj.all", "adj.ppl", "adj.pert", "adv.all", "noun.attribute", "noun.shape", "noun.quantity", "noun.relation")),
]
LEX2WORLD: Dict[str, str] = {lex: w[0] for w in WORLDS for lex in w[4]}

# Labels in the learner packs that rule a whole word out (any of its senses), and a short block list for words whose
# entries are not labelled. Conservative: a learner game is no place for them.
OFFENSIVE_LABELS = {"vulgar", "offensive", "derogatory", "slur", "ethnic slur", "obscene", "pejorative", "disparaging",
                    "taboo", "sexual", "profanity", "crude", "racial slur", "slang, vulgar"}
BLOCK = {"fuck", "fucking", "shit", "bitch", "bastard", "cunt", "dick", "cock", "pussy", "whore", "slut", "nigger", "nigga",
         "fag", "faggot", "retard", "retarded", "twat", "wank", "wanker", "piss", "arse", "asshole", "bollocks", "dildo",
         "porn", "porno", "rape", "rapist", "tit", "tits", "boob", "boobs", "penis", "vagina", "anus", "spic", "chink",
         "kike", "gook", "dyke", "tranny", "hooker", "pimp", "crap", "damn", "horny", "sexy", "boner", "jizz",
         "cum", "semen", "orgasm", "masturbate", "nazi", "coon", "wetback", "honky", "skank", "douche"}
PROPER_POS = {"name", "proper noun", "proper name"}
_POS_WN = {"noun": "n", "verb": "v", "adj": "a", "adjective": "a", "adv": "r", "adverb": "r"}
_WORD_RE = re.compile(r"^[a-z]{2,24}$")
BANDS = ((5.0, "very common"), (4.0, "common"), (3.0, "less common"), (0.0, "rare"))

_lock = threading.RLock()
_state: Dict[str, Any] = {"index": None, "fp": None, "thread": None, "error": None}


def band_of(zipf: float) -> str:
    for lo, name in BANDS:
        if zipf >= lo:
            return name
    return "rare"


# ---------------------------------------------------------------- candidates from the installed packs
def _bad(label: str) -> bool:
    t = label.lower()
    return t in OFFENSIVE_LABELS or any(x in t for x in ("vulgar", "offensive", "slur", "derogatory", "obscene"))


def _entry_info(groups: Any) -> Tuple[List[str], bool]:
    """(parts of speech in entry order, offensive?) of a learner entry's JSON groups. Offensive: the main meaning
    (first sense of the first group) or every sense is labelled vulgar / offensive / slur … — a word like *head* with
    one vulgar slang sense among many stays."""
    pos, flags = [], []
    for g in groups or []:
        if not isinstance(g, dict):
            continue
        pos.append(str(g.get("pos") or "").lower())
        for s in g.get("senses") or []:
            flags.append(any(_bad(str(t)) for t in (s or {}).get("t") or []))
    return pos, bool(flags) and (flags[0] or all(flags))


def _wn_category(word: str, prefer: List[str]) -> Optional[Tuple[str, str]]:
    """(part of speech, lexicographer file) of the word's first WordNet sense in its main part of speech, or None
    (not in WordNet — a function word — or only as a proper noun)."""
    from . import dictionary as dic
    en = dic._wordnet()
    with dic._lock:
        ws = [w for w in en.words(word) if w.lemma() == word]  # exact, lower-case lemma: Paris / IT are not asked
        if not ws:
            return None
        by: Dict[str, Any] = {}
        for w in ws:
            p = "a" if w.pos == "s" else w.pos
            by.setdefault(p, w)
        order = [p for p in prefer if p in by] + [p for p in ("n", "v", "a", "r") if p in by and p not in prefer]
        for p in order:
            senses = by[p].senses()
            if senses:
                return p, senses[0].synset().lexfile() or ""
    return None


def candidates(category: Optional[Callable[[str, List[str]], Optional[Tuple[str, str]]]] = None,
               log: Callable[[str], None] = lambda m: None) -> Iterable[Dict[str, Any]]:
    """Every learnable word of the installed packs: {word, zipf, pos, lexfile, world, simple}. ``category`` is
    ``_wn_category`` (tests pass a fake)."""
    from . import dictionary as dic
    c = dic._pack_db("simple")
    if c is None:
        raise dic.NotInstalled(f"The simple-definition pack is not installed — run once: {dic.INSTALL_CMD}")
    if category is None:
        dic._wordnet()  # raises NotInstalled when WordNet is missing
        category = _wn_category
    with dic._lock:
        rows = c.execute("SELECT h.word, h.zipf, e.simple, e.wikt FROM headword h JOIN entry e ON e.word = h.word "
                         "WHERE h.zipf >= ? ORDER BY h.zipf DESC", (MIN_ZIPF,)).fetchall()
        forms = {r[0] for r in c.execute("SELECT form FROM form").fetchall()}
    for i, (word, zipf, simple, wikt) in enumerate(rows):
        if i and i % 5000 == 0:
            log(f"  {i} / {len(rows)} words")
        if not _WORD_RE.match(word or "") or word in BLOCK:
            continue
        try:
            sg, wg = json.loads(simple) if simple else [], json.loads(wikt) if wikt else []
        except ValueError:
            continue
        if word in forms and not sg:  # an inflection (ran → run) without a learner entry of its own
            continue
        heads = [str(g.get("word") or "") for g in sg + wg if isinstance(g, dict)]
        if heads and all(h[:1].isupper() for h in heads):  # English, Monday… only capitalised: a name
            continue
        pos, offensive = _entry_info(sg or wg)
        if offensive or (sg and _entry_info(wg)[1]):
            continue
        if pos and pos[0] in PROPER_POS:
            continue
        prefer = list(dict.fromkeys(_POS_WN[p] for p in pos if p in _POS_WN))
        cat = category(word, prefer)
        if not cat:
            continue
        world = LEX2WORLD.get(cat[1])
        if not world:
            continue
        yield {"word": word, "zipf": round(float(zipf), 2), "pos": cat[0], "lexfile": cat[1], "world": world,
               "simple": bool(sg)}


def build(entries: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Words → worlds → levels (the most valuable words first, LEVEL_SIZE per level)."""
    per: Dict[str, List[Dict[str, Any]]] = {w[0]: [] for w in WORLDS}
    seen = set()
    for e in entries:
        if e["word"] in seen or e.get("world") not in per:
            continue
        seen.add(e["word"])
        per[e["world"]].append(e)
    worlds = []
    for wid, name, icon, blurb, lexfiles in WORLDS:
        ws = sorted(per[wid], key=lambda e: (-(e["zipf"] + (0.25 if e.get("simple") else 0)), e["word"]))
        ws = ws[: LEVEL_SIZE * MAX_LEVELS]
        chunks = [ws[i:i + LEVEL_SIZE] for i in range(0, len(ws), LEVEL_SIZE)]
        if len(chunks) > 1 and len(chunks[-1]) < MIN_LEVEL:
            chunks[-2].extend(chunks.pop())
        levels = []
        for i, ch in enumerate(chunks):
            z = sum(e["zipf"] for e in ch) / len(ch)
            levels.append({"n": i + 1, "words": [e["word"] for e in ch], "zipf": round(z, 2), "band": band_of(z)})
        if levels:
            worlds.append({"id": wid, "name": name, "icon": icon, "blurb": blurb, "lexfiles": list(lexfiles),
                           "levels": levels, "words": sum(len(l["words"]) for l in levels)})
    return {"version": VERSION, "level_size": LEVEL_SIZE, "pass": PASS, "worlds": worlds,
            "words": sum(w["words"] for w in worlds)}


# ---------------------------------------------------------------- the cached index
def index_path() -> Path:
    from . import dictionary as dic
    return dic.data_dir() / "word-levels.json"


def fingerprint() -> str:
    from . import dictionary as dic
    parts = [f"v{VERSION}", str(MIN_ZIPF), str(LEVEL_SIZE), str(MAX_LEVELS)]
    for p in (dic._pack_path("simple"), dic.data_dir() / "wn" / "wn.db", dic.data_dir() / "wn" / "ok"):
        try:
            st = p.stat()
            parts.append(f"{p.name}:{st.st_size}:{int(st.st_mtime)}")
        except OSError:
            parts.append(f"{p.name}:-")
    return "|".join(parts)


def ready() -> bool:
    from . import dictionary as dic
    return dic.simple_ready() and dic.wordnet_ready()


def load_cached() -> Optional[Dict[str, Any]]:
    fp = fingerprint()
    with _lock:
        if _state["index"] is not None and _state["fp"] == fp:
            return _state["index"]
    try:
        doc = json.loads(index_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(doc, dict) or doc.get("fingerprint") != fp or not isinstance(doc.get("worlds"), list):
        return None
    with _lock:
        _state.update(index=doc, fp=fp)
    return doc


def rebuild(category=None, log: Callable[[str], None] = lambda m: None) -> Dict[str, Any]:
    """Build the index from the installed packs now and cache it (the CLI, the background build, tests)."""
    t0 = time.time()
    fp = fingerprint()
    doc = build(candidates(category, log))
    doc.update(fingerprint=fp, built=time.strftime("%Y-%m-%d %H:%M:%S"), seconds=round(time.time() - t0, 1))
    from .prefs_store import atomic_write_json
    try:
        index_path().parent.mkdir(parents=True, exist_ok=True)
        atomic_write_json(index_path(), doc)
    except OSError:
        pass  # a read-only dictionary folder: keep it in memory
    with _lock:
        _state.update(index=doc, fp=fp, error=None)
    log(f"  ✓ {doc['words']} words in {len(doc['worlds'])} worlds ({doc['seconds']} s)")
    return doc


def get_index(background: bool = True) -> Dict[str, Any]:
    """{ready, building, index?, error?}. Without a cached index, the build starts in a background thread (the first
    time takes a little while); the Studio polls until it is ready."""
    doc = load_cached()
    if doc is not None:
        return {"ready": True, "building": False, "index": doc}
    from . import dictionary as dic
    if not ready():
        return {"ready": False, "building": False,
                "error": "Word Levels needs the offline English dictionary (WordNet + simple definitions).",
                "hint": dic.INSTALL_CMD}
    if not background:
        return {"ready": True, "building": False, "index": rebuild()}
    with _lock:
        th = _state["thread"]
        if th is None or not th.is_alive():
            if _state["error"]:
                err, _state["error"] = _state["error"], None
                return {"ready": False, "building": False, "error": err, "hint": dic.INSTALL_CMD}

            def run():
                try:
                    rebuild()
                except Exception as e:  # reported on the next poll
                    with _lock:
                        _state["error"] = f"Could not build the word levels: {e}"

            th = threading.Thread(target=run, name="word-levels-build", daemon=True)
            _state["thread"] = th
            th.start()
    return {"ready": False, "building": True}


def reset() -> None:
    with _lock:
        _state.update(index=None, fp=None, error=None)


# ---------------------------------------------------------------- progress, stars, unlocking
def stars_for(right: int, total: int) -> int:
    if total <= 0:
        return 0
    f = right / total
    return 3 if f >= 1 else 2 if f >= 0.9 else 1 if f >= PASS else 0


def key(world: str, n: int) -> str:
    return f"{world}:{int(n)}"


def unlocked(levels: Dict[str, Any], world: str, n: int) -> bool:
    """Level 1 of every world is open; level n opens when level n-1 has at least one star."""
    return int(n) == 1 or int((levels.get(key(world, int(n) - 1)) or {}).get("stars") or 0) >= 1


def next_level(index: Dict[str, Any], levels: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The most valuable level to play next across the worlds: in each world the first level not passed yet (it is
    always open); of those, the one whose words are the most frequent (highest mean Zipf). Ties: the world with fewer
    passed levels, then the world order."""
    best = None
    for wi, w in enumerate(index.get("worlds") or []):
        passed = 0
        for lv in w["levels"]:
            if int((levels.get(key(w["id"], lv["n"])) or {}).get("stars") or 0) >= 1:
                passed += 1
                continue
            score = (lv["zipf"], -passed, -wi)
            if best is None or score > best[0]:
                best = (score, {"world": w["id"], "level": lv["n"], "name": w["name"], "icon": w["icon"],
                                "band": lv["band"], "zipf": lv["zipf"]})
            break
    return best[1] if best else None


def summary(index: Dict[str, Any], levels: Dict[str, Any]) -> Dict[str, Any]:
    stars = passed = words_done = n_levels = 0
    for w in index.get("worlds") or []:
        for lv in w["levels"]:
            n_levels += 1
            s = int((levels.get(key(w["id"], lv["n"])) or {}).get("stars") or 0)
            stars += s
            if s:
                passed += 1
                words_done += len(lv["words"])
    return {"stars": stars, "max_stars": n_levels * 3, "levels_passed": passed, "levels": n_levels,
            "words_done": words_done, "words_total": index.get("words") or 0}


def find_level(index: Dict[str, Any], world: str, n: int) -> Optional[Tuple[Dict[str, Any], Dict[str, Any]]]:
    for w in index.get("worlds") or []:
        if w["id"] == world:
            for lv in w["levels"]:
                if lv["n"] == int(n):
                    return w, lv
    return None


class LevelProgress:
    """levels-progress.json beside words.json / words-progress.json (the Khordegir settings folder)."""

    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)
        self.path = self.folder / "levels-progress.json"

    def load(self) -> Dict[str, Any]:
        try:
            doc = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(doc, dict):
                raise ValueError
        except (OSError, ValueError):
            doc = {}
        levels = doc.get("levels") if isinstance(doc.get("levels"), dict) else {}
        settings = doc.get("settings") if isinstance(doc.get("settings"), dict) else {}
        return {"schema": 1, "levels": {k: v for k, v in levels.items() if isinstance(v, dict)},
                "settings": {"feed": settings.get("feed", True) is not False}}

    def _save(self, doc: Dict[str, Any]) -> None:
        from .prefs_store import atomic_write_json
        atomic_write_json(self.path, doc)

    def snapshot(self, index: Optional[Dict[str, Any]], day: Optional[str] = None) -> Dict[str, Any]:
        from .word_progress import WordProgress
        with _lock:
            doc = self.load()
        wp = WordProgress(self.folder).snapshot(day)
        out = {"ok": True, "progress": doc, "stats": wp["stats"], "review_due": wp["due"], "today": wp["today"],
               "word_progress": wp["progress"]}
        if index is not None:
            out["next"] = next_level(index, doc["levels"])
            out["summary"] = summary(index, doc["levels"])
        return out

    def update(self, index: Dict[str, Any], body: Dict[str, Any]) -> Dict[str, Any]:
        """One finished level (or, on close, just the XP of the rounds played): stars, best score, the Leitner state of
        its words (passed + feed on: the words are saved to ★ My words; already-saved words are always updated)."""
        from .dictionary import WordList, normalize
        from .word_progress import WordProgress, _day, _int, today
        day = _day(body.get("day")) or today()
        results = body.get("results") or []
        reviews = body.get("reviews") or []
        meanings = body.get("meanings") if isinstance(body.get("meanings"), dict) else {}
        if not isinstance(results, list) or not isinstance(reviews, list):
            raise ValueError("results and reviews must be lists")
        if len(results) > 50 or len(reviews) > 50:
            raise ValueError("too many words in one level")
        settings = body.get("settings") if isinstance(body.get("settings"), dict) else None
        out_level: Dict[str, Any] = {}
        with _lock:
            doc = self.load()
            if settings is not None and "feed" in settings:
                doc["settings"]["feed"] = bool(settings["feed"])
            passed = False
            world, n = str(body.get("world") or ""), _int(body.get("level"), 0, 10 ** 6)
            words: List[str] = []
            if world and n:
                found = find_level(index, world, n)
                if not found:
                    raise ValueError(f"no level {world} {n}")
                if not unlocked(doc["levels"], world, n):
                    raise ValueError("that level is still locked")
                words = found[1]["words"]
            if words and results:
                graded: Dict[str, bool] = {}
                for r in results:
                    if isinstance(r, dict):
                        w = normalize(r.get("word", ""))
                        if w in words and w not in graded:
                            graded[w] = bool(r.get("correct"))
                total = len(words)
                right = sum(1 for v in graded.values() if v)
                s = stars_for(right, total)
                old = doc["levels"].get(key(world, n)) or {}
                lv = {"stars": max(s, _int(old.get("stars"), 0, 3)),
                      "best": max(round(right / total, 3), float(old.get("best") or 0)),
                      "right": right, "total": total, "plays": _int(old.get("plays"), 0, 10 ** 6) + 1, "last": day}
                doc["levels"][key(world, n)] = lv
                passed = s >= 1
                out_level = dict(lv, world=world, level=n, score=right, earned=s, passed=passed,
                                 unlocked_next=passed and bool(find_level(index, world, n + 1)))
            self._save(doc)
            feed = doc["settings"]["feed"]
        # the spaced review: words of a passed level join ★ My words (feed on); saved words are always updated
        wl = WordList(self.folder)
        saved = {w["word"] for w in wl.all()}
        keep = []
        for r in reviews:
            if not isinstance(r, dict):
                continue
            w = normalize(r.get("word", ""))
            if not w or (words and w not in words):
                continue
            if w not in saved:
                if not (passed and feed):
                    continue
                wl.add({"word": w, "definition": str(meanings.get(w) or "")[:400], "context": ""})
                saved.add(w)
            keep.append(dict(r, word=w))
        wp = WordProgress(self.folder).update({"day": day, "reviews": keep, "xp": body.get("xp"),
                                               "rounds": body.get("rounds")})
        snap = self.snapshot(index, day)
        snap.update(level=out_level, updated=wp.get("updated", 0), stats=wp["stats"], review_due=wp["due"])
        return snap


def level_words(index: Dict[str, Any], world: str, n: int) -> Dict[str, Any]:
    """A level's words plus a pool of neighbouring words of the same world (distractors, never graded)."""
    found = find_level(index, world, n)
    if not found:
        raise ValueError(f"no level {world} {n}")
    w, lv = found
    pool: List[str] = []
    for d in (1, -1, 2, -2):
        other = find_level(index, world, n + d)
        if other:
            pool += other[1]["words"]
        if len(pool) >= 12:
            break
    return {"ok": True, "world": w["id"], "name": w["name"], "icon": w["icon"], "n": lv["n"], "band": lv["band"],
            "words": lv["words"], "pool": [x for x in pool if x not in lv["words"]][:12], "levels": len(w["levels"])}


def public_worlds(index: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The map without the word lists (small): per level its number, band and word count."""
    return [{"id": w["id"], "name": w["name"], "icon": w["icon"], "blurb": w.get("blurb", ""),
             "words": w.get("words") or sum(len(lv["words"]) for lv in w["levels"]),
             "levels": [{"n": lv["n"], "band": lv["band"], "zipf": lv["zipf"], "count": len(lv["words"])} for lv in w["levels"]]}
            for w in index.get("worlds") or []]


def main_build(log=print) -> int:
    """``python3 -m khordegir dictionary --levels``: build (or rebuild) the Word Levels index now."""
    from . import dictionary as dic
    if not ready():
        log(f"Word Levels needs the offline English dictionary first: {dic.INSTALL_CMD}")
        return 1
    log("Word Levels: building the worlds and levels from the installed dictionary…")
    reset()
    rebuild(log=log)
    return 0

