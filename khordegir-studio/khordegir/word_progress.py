"""Word Play: spaced-repetition progress for the saved words (★ My words).

Stored in ``words-progress.json`` beside ``words.json`` in the Khordegir settings folder (``~/.khordegir``), per user,
for every project. The Studio's game (``live_ui/wordplay.js``) runs the Leitner scheduler and sends the new state of each
word it reviewed in batches; this module validates and merges it, keeps XP and the day streak, and answers how many
saved words are due.

Per word: ``{box: 1..5, due: "YYYY-MM-DD", reps, lapses, right, wrong, last: "YYYY-MM-DD"}``. A saved word with no
entry is new (due now). Words that are no longer saved are not reported (and not written).

Stats are kept so two computers can merge them (Preferences → Cloud sync, ``cloud_sync.py``): XP and rounds per
device (``xp_dev`` / ``rounds_dev``: each computer counts its own, the total is the sum), the days you studied
(``studied``: the streak and the day count come from it), the best streak per device (``best_dev``) and, for days
counted before this format, ``legacy_days`` per device. ``xp``, ``rounds``, ``streak``, ``best``, ``day``, ``days``
are written too (derived), for older versions of the Studio. Older files are upgraded on read.

    GET  /live/words/progress?today=YYYY-MM-DD → {ok, progress: {word: state}, stats: {xp, streak, best, day, days,
                                                   rounds}, due, new, total, today}
    POST /live/words/progress {day, reviews: [{word, box, due, reps, lapses, right, wrong, last}], xp, rounds}
"""
from __future__ import annotations

import json
import re
import threading
import time
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

BOXES = 5
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_lock = threading.RLock()


def _day(v: Any) -> Optional[str]:
    s = str(v or "")
    if not _DAY.match(s):
        return None
    try:
        date.fromisoformat(s)
    except ValueError:
        return None
    return s


def _int(v: Any, lo: int, hi: int, default: int = 0) -> int:
    try:
        n = int(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))


def today() -> str:
    return time.strftime("%Y-%m-%d")


class WordProgress:
    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)
        self.path = self.folder / "words-progress.json"

    # ------------------------------------------------------------------ storage
    def _load(self) -> Dict[str, Any]:
        try:
            doc = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(doc, dict):
                raise ValueError
        except (OSError, ValueError):
            doc = {}
        words = doc.get("words") if isinstance(doc.get("words"), dict) else {}
        stats = doc.get("stats") if isinstance(doc.get("stats"), dict) else {}
        return {"schema": 1, "words": words, "stats": upgrade_stats(stats, self.folder)}

    def _save(self, doc: Dict[str, Any], notify: bool = True) -> None:
        from .prefs_store import atomic_write_json
        atomic_write_json(self.path, doc)
        if notify:
            _changed(self.folder)

    def _saved(self) -> List[str]:
        from .dictionary import WordList
        return [w["word"] for w in WordList(self.folder).all()]

    # ------------------------------------------------------------------ read
    @staticmethod
    def _stats(stats: Dict[str, Any], day: str) -> Dict[str, Any]:
        # the streak survives until the end of the day after the last played day
        return dict(summary(stats, day), played_today=day in set(stats.get("studied") or []))

    def snapshot(self, day: Optional[str] = None) -> Dict[str, Any]:
        day = _day(day) or today()
        with _lock:
            doc = self._load()
            saved = self._saved()
        prog = {w: doc["words"][w] for w in saved if isinstance(doc["words"].get(w), dict)}
        due = sum(1 for w in saved if w not in prog or str(prog[w].get("due") or "") <= day)
        new = sum(1 for w in saved if w not in prog)
        return {"ok": True, "progress": prog, "stats": self._stats(doc["stats"], day), "due": due, "new": new,
                "total": len(saved), "today": day}

    # ------------------------------------------------------------------ write (batched by the game)
    @staticmethod
    def _clean(r: Dict[str, Any], day: str) -> Optional[Dict[str, Any]]:
        due = _day(r.get("due"))
        if not due:
            return None
        return {"box": _int(r.get("box"), 1, BOXES, 1), "due": due, "reps": _int(r.get("reps"), 0, 10 ** 6),
                "lapses": _int(r.get("lapses"), 0, 10 ** 6), "right": _int(r.get("right"), 0, 10 ** 6),
                "wrong": _int(r.get("wrong"), 0, 10 ** 6), "last": _day(r.get("last")) or day}

    def update(self, body: Dict[str, Any]) -> Dict[str, Any]:
        from .dictionary import normalize
        day = _day(body.get("day")) or today()
        reviews = body.get("reviews") or []
        if not isinstance(reviews, list):
            raise ValueError("reviews must be a list")
        if len(reviews) > 500:
            raise ValueError("too many reviews in one batch")
        xp = _int(body.get("xp"), 0, 5000)
        rounds = _int(body.get("rounds"), 0, 500)
        with _lock:
            doc = self._load()
            saved = set(self._saved())
            n = 0
            for r in reviews:
                if not isinstance(r, dict):
                    continue
                w = normalize(r.get("word", ""))
                st = self._clean(r, day)
                if not w or w not in saved or not st:  # a removed word does not come back
                    continue
                doc["words"][w] = st
                n += 1
            for w in [k for k in doc["words"] if k not in saved]:
                doc["words"].pop(w, None)
            s = doc["stats"]
            if n or rounds or xp:
                me = _device(self.folder)  # this computer's own counters (cloud sync sums the computers)
                s["xp_dev"][me] = _int(s["xp_dev"].get(me), 0, 10 ** 9) + xp
                s["rounds_dev"][me] = _int(s["rounds_dev"].get(me), 0, 10 ** 9) + rounds
                s["studied"] = sorted(set(s["studied"]) | {day})  # an older day (a skewed clock) never breaks the streak
                s["best_dev"][me] = max(_int(s["best_dev"].get(me), 0, 100000), summary(s, day)["streak"])
            s.update(summary(s, None))
            self._save(doc)
        out = self.snapshot(day)
        out["updated"] = n
        return out


# ------------------------------------------------------------------ stats that merge across computers
def _device(folder: Path) -> str:
    from .cloud_sync import device_id
    return device_id(folder)


def _changed(folder: Path) -> None:
    try:
        from .cloud_sync import local_changed
        local_changed(folder)
    except Exception:  # noqa: BLE001 — cloud sync never gets in the way of saving progress
        pass


def summary(stats: Dict[str, Any], day: Optional[str]) -> Dict[str, Any]:
    """The totals the game shows, from the mergeable stats: xp / rounds = sums over the computers, streak and best from
    the studied days (best also never below a computer's recorded best), days = studied days + days counted before."""
    from .sync_stores import streak_of
    studied = [d for d in (stats.get("studied") or []) if _day(d)]
    st = streak_of(studied, day)
    tot = lambda m: sum(_int(v, 0, 10 ** 9) for v in (m or {}).values())  # noqa: E731
    best = max([st["best"]] + [_int(v, 0, 100000) for v in (stats.get("best_dev") or {}).values()])
    return {"xp": tot(stats.get("xp_dev")), "rounds": tot(stats.get("rounds_dev")), "streak": st["streak"],
            "best": best, "day": st["day"], "days": len(set(studied)) + tot(stats.get("legacy_days"))}


def upgrade_stats(stats: Dict[str, Any], folder: Path) -> Dict[str, Any]:
    """Old stats ``{xp, rounds, streak, best, day, days}`` → the mergeable form, credited to this computer: the streak's
    days become studied days, the other counted days ``legacy_days``. Already-upgraded stats are only cleaned."""
    s = dict(stats)
    clean = lambda m: {str(k): _int(v, 0, 10 ** 9) for k, v in m.items()} if isinstance(m, dict) else {}  # noqa: E731
    if all(k in s for k in ("xp_dev", "rounds_dev", "studied")):
        s["xp_dev"], s["rounds_dev"] = clean(s.get("xp_dev")), clean(s.get("rounds_dev"))
        s["best_dev"], s["legacy_days"] = clean(s.get("best_dev")), clean(s.get("legacy_days"))
        s["studied"] = sorted({d for d in s.get("studied") or [] if _day(d)})
        return s
    from .sync_stores import days_back
    xp, rounds = _int(s.get("xp"), 0, 10 ** 9), _int(s.get("rounds"), 0, 10 ** 9)
    last, streak = _day(s.get("day")), _int(s.get("streak"), 0, 100000)
    studied = days_back(last, streak) if last else []
    legacy = max(0, _int(s.get("days"), 0, 100000) - len(studied))
    best = _int(s.get("best"), 0, 100000)
    me = _device(folder) if (xp or rounds or legacy or best) else ""
    s.update({"xp_dev": {me: xp} if xp else {}, "rounds_dev": {me: rounds} if rounds else {},
              "best_dev": {me: best} if best else {}, "legacy_days": {me: legacy} if legacy else {},
              "studied": sorted(studied)})
    return s
