"""Cloud sync — what syncs: a registry of local stores, each with an adapter that reads it as plain values and writes
merged values back (``cloud_sync.py`` stamps the changes and merges them with ``sync_merge.py``).

    STORES = [WordsStore(), WordProgressStore(), ...]

Adding a store is one line. A JSON file in the settings folder whose records live under one key works with the
generic adapter, e.g. Word Levels (``levels-progress.json``, ``{"levels": {"food:1": {..., "last": day}}}``)::

    JsonSectionStore("word-levels", "levels-progress.json", "levels", order_field="last", lock="word_levels:_lock"),

Never synced: caches (dictionary pictures, pronunciations, dictionary packs), recordings, projects, tokens.

An adapter:
    name                     the store's id in the cloud document
    lock()                   the lock its own code writes under (held while the sync reads and writes it)
    read(folder)             {"entries": {key: value}, "counters": {..}, "maxes": {..}, "sets": {..}}
    write(folder, merged)    merged = the store's block of the merged document; returns True when it changed the file
    order(value, t_ms)       optional ``o`` of an entry (see sync_merge) — None/[] = newest change wins
"""
from __future__ import annotations

import importlib
import json
import threading
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from . import sync_merge as sm


def _read_json(path: Path) -> Dict[str, Any]:
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else {}
    except (OSError, ValueError):
        return {}


def _damaged(path: Path, key: str) -> bool:
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        return not isinstance(doc, dict) or key not in doc
    except (OSError, ValueError):
        return True


def _day_of(t_ms: int) -> str:
    return time.strftime("%Y-%m-%d", time.localtime(t_ms / 1000.0))


class Store:
    name = ""

    def lock(self):
        return _NOLOCK

    def read(self, folder: Path) -> Dict[str, Any]:
        raise NotImplementedError

    def write(self, folder: Path, merged: Dict[str, Any]) -> bool:
        raise NotImplementedError

    def order(self, value: Any, t_ms: int) -> List[str]:
        return []

    def damaged(self, folder: Path) -> bool:
        """The store's file is gone or unreadable (not: emptied by the user) — the sync then restores it instead of
        reading it as "everything was deleted"."""
        return False

    def describe(self, block: Dict[str, Any]) -> Dict[str, Any]:
        """A few numbers for the status line."""
        return {"items": len(sm.live(block))}


_NOLOCK = threading.RLock()


# ------------------------------------------------------------------ ★ My words (dictionary.WordList, words.json)
class WordsStore(Store):
    """One entry per saved word: the whole record (meaning, Persian, context, 📌 pinned definition, date added)."""
    name = "words"

    def lock(self):
        from . import dictionary
        return dictionary._lock

    def read(self, folder: Path) -> Dict[str, Any]:
        from .dictionary import WordList
        out: Dict[str, Any] = {}
        for w in WordList(folder).all():
            rec = {k: v for k, v in w.items() if k != "word"}
            out[w["word"]] = rec
        return {"entries": out}

    def damaged(self, folder: Path) -> bool:
        return _damaged(Path(folder) / "words.json", "words")

    def write(self, folder: Path, merged: Dict[str, Any]) -> bool:
        from .dictionary import WordList
        wl = WordList(folder)
        cur = wl.all()
        want = sm.live(merged)
        ents = merged.get("entries") or {}
        keep: List[Dict[str, Any]] = []
        for w in cur:  # the local order stays; changed words are updated in place
            k = w["word"]
            if k in want:
                keep.append(dict(want[k], word=k))
        have = {w["word"] for w in keep}
        new = sorted((k for k in want if k not in have), key=lambda k: -int((ents.get(k) or {}).get("t") or 0))
        out = [dict(want[k], word=k) for k in new] + keep  # words from the other computer: newest first, on top
        out = [_word_order(w) for w in out]
        if sm.canon(out) == sm.canon(cur):
            return False
        from .prefs_store import atomic_write_json
        atomic_write_json(wl.path, {"schema": 1, "words": out})
        return True

    def describe(self, block: Dict[str, Any]) -> Dict[str, Any]:
        return {"words": len(sm.live(block))}


def _word_order(w: Dict[str, Any]) -> Dict[str, Any]:
    """The field order words.json has always had (word first)."""
    first = ("word", "lemma", "fa", "definition", "context", "added", "pinned")
    return {**{k: w[k] for k in first if k in w}, **{k: v for k, v in w.items() if k not in first}}


# ------------------------------------------------------------------ Word Play (word_progress.WordProgress)
class WordProgressStore(Store):
    """Leitner state per saved word (the newer review wins), XP and rounds as per-device counters, the studied days
    as a set (the streak is computed from it), best streak and pre-sync day counts per device."""
    name = "word-progress"

    def lock(self):
        from . import word_progress
        return word_progress._lock

    def read(self, folder: Path) -> Dict[str, Any]:
        from .word_progress import WordProgress
        wp = WordProgress(folder)
        doc = wp._load()
        saved = set(wp._saved())
        entries = {w: st for w, st in doc["words"].items() if w in saved and isinstance(st, dict)}
        s = doc["stats"]
        return {"entries": entries,
                "counters": {"xp": dict(s.get("xp_dev") or {}), "rounds": dict(s.get("rounds_dev") or {})},
                "maxes": {"best": dict(s.get("best_dev") or {}), "legacy_days": dict(s.get("legacy_days") or {})},
                "sets": {"studied": list(s.get("studied") or [])}}

    def damaged(self, folder: Path) -> bool:
        return _damaged(Path(folder) / "words-progress.json", "words")

    def write(self, folder: Path, merged: Dict[str, Any]) -> bool:
        from .word_progress import WordProgress, summary
        wp = WordProgress(folder)
        doc = wp._load()
        words = sm.live(merged)
        c, m, s = merged.get("counters") or {}, merged.get("maxes") or {}, merged.get("sets") or {}
        stats = dict(doc["stats"])
        stats.update({"xp_dev": dict(c.get("xp") or {}), "rounds_dev": dict(c.get("rounds") or {}),
                      "best_dev": dict(m.get("best") or {}), "legacy_days": dict(m.get("legacy_days") or {}),
                      "studied": list(s.get("studied") or [])})
        stats.update(summary(stats, None))
        new = {"schema": 1, "words": words, "stats": stats}
        if sm.canon(new) == sm.canon(doc):
            return False
        wp._save(new, notify=False)
        return True

    def order(self, value: Any, t_ms: int) -> List[str]:
        # the record with the newer last review wins; a removal counts as "today"
        if isinstance(value, dict) and value.get("last"):
            return [str(value["last"])]
        return [_day_of(t_ms)]

    def describe(self, block: Dict[str, Any]) -> Dict[str, Any]:
        c = block.get("counters") or {}
        return {"reviewed": len(sm.live(block)), "xp": sm.total(c.get("xp") or {}),
                "days": len((block.get("sets") or {}).get("studied") or [])}


# ------------------------------------------------------------------ generic: records under one key of a JSON file
class JsonSectionStore(Store):
    """``<folder>/<filename>`` = ``{..., section: {key: record}}``: each record syncs as one entry (newest change wins,
    or the larger ``order_field`` — e.g. the day it was last played); everything else in the file stays local."""

    def __init__(self, name: str, filename: str, section: str, order_field: str = "", lock: str = "") -> None:
        self.name, self.filename, self.section, self.order_field, self._lock_ref = name, filename, section, order_field, lock

    def lock(self):
        if self._lock_ref:
            mod, _, attr = self._lock_ref.partition(":")
            try:
                return getattr(importlib.import_module(f"{__package__}.{mod}"), attr)
            except (ImportError, AttributeError):
                pass
        return _NOLOCK

    def read(self, folder: Path) -> Dict[str, Any]:
        sec = _read_json(Path(folder) / self.filename).get(self.section)
        return {"entries": {str(k): v for k, v in sec.items() if isinstance(v, dict)} if isinstance(sec, dict) else {}}

    def damaged(self, folder: Path) -> bool:
        return _damaged(Path(folder) / self.filename, self.section)

    def write(self, folder: Path, merged: Dict[str, Any]) -> bool:
        path = Path(folder) / self.filename
        doc = _read_json(path)
        want = sm.live(merged)
        if sm.canon(doc.get(self.section) or {}) == sm.canon(want) or (not want and not path.exists()):
            return False
        doc[self.section] = want
        from .prefs_store import atomic_write_json
        atomic_write_json(path, doc)
        return True

    def order(self, value: Any, t_ms: int) -> List[str]:
        if not self.order_field:
            return []
        if isinstance(value, dict) and value.get(self.order_field):
            return [str(value[self.order_field])]
        return [_day_of(t_ms)]


# ------------------------------------------------------------------ the registry (order = the order they are written)
STORES: List[Store] = [
    WordsStore(),            # ★ My words (pins, context, definitions)
    WordProgressStore(),     # ▶ Word Play: Leitner boxes, due dates, XP, rounds, streak days
    # Word Levels joins with one line:
    # JsonSectionStore("word-levels", "levels-progress.json", "levels", order_field="last", lock="word_levels:_lock"),
]


def register(store: Store) -> Store:
    """Add a store (replacing one of the same name)."""
    for i, s in enumerate(STORES):
        if s.name == store.name:
            STORES[i] = store
            return store
    STORES.append(store)
    return store


def by_name(name: str) -> Optional[Store]:
    return next((s for s in STORES if s.name == name), None)


def streak_of(days: List[str], today: Optional[str] = None) -> Dict[str, Any]:
    """Day streak from a set of studied days: consecutive days ending at the last one, alive until the end of the day
    after it; ``best`` = the longest run."""
    ds = sorted({d for d in days if _valid(d)})
    if not ds:
        return {"streak": 0, "best": 0, "day": ""}
    best = run = 1
    for a, b in zip(ds, ds[1:]):
        run = run + 1 if (date.fromisoformat(b) - date.fromisoformat(a)).days == 1 else 1
        best = max(best, run)
    last = ds[-1]
    cur = 1
    i = len(ds) - 1
    while i > 0 and (date.fromisoformat(ds[i]) - date.fromisoformat(ds[i - 1])).days == 1:
        cur += 1
        i -= 1
    if today and _valid(today) and (date.fromisoformat(today) - date.fromisoformat(last)).days > 1:
        cur = 0
    return {"streak": cur, "best": best, "day": last}


def _valid(d: Any) -> bool:
    try:
        date.fromisoformat(str(d))
        return len(str(d)) == 10
    except ValueError:
        return False


def days_back(day: str, n: int) -> List[str]:
    d = date.fromisoformat(day)
    return [(d - timedelta(days=i)).isoformat() for i in range(max(1, n))]
