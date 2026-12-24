"""Cloud sync — the merge: pure functions, no I/O (``cloud_sync.py`` does the files and the network).

The cloud copy and each computer's local copy are the same kind of document, a set of *conflict-free* (CRDT) parts
that merge in any order and any number of times to the same result::

    {"schema": 1,
     "stores": {"words": {                 # one block per synced store (sync_stores.STORES — My words, Word Play …)
         "entries":  {key: {"v": value | None, "t": ms, "d": device, "o": [..]}},   # last-writer-wins per key
         "counters": {name: {device: n}},  # grow-only counters (XP, rounds): each device counts its own; total = sum
         "maxes":    {name: {device: n}},  # per-device maxima (best streak, legacy day counts)
         "sets":     {name: [item, ...]},  # grow-only sets (the days you studied)
     }}}

* **entries** — one record per word (or per Leitner state, per level …). The winner is the larger
  ``(o, t, d, value)``: ``o`` is an optional order the store chooses (Word Play: the day of the last review, so the
  newer review wins), ``t`` the time of the change in ms, ``d`` the device that made it — a total order, so the merge
  is commutative, associative and idempotent. A deletion is a *tombstone* (``v: None``) that wins like any change:
  unsaving a word on one computer removes it everywhere, and an older copy elsewhere cannot bring it back (saving it
  again later is a newer change and does).
* **counters** — merged per device with ``max``: a device's count only grows, so nothing is counted twice however
  often two copies meet. The total is the sum over the devices.
* **sets** — union (sorted). **maxes** — per device ``max``.

Stores this version does not know (written by a newer Studio, e.g. Word Levels before it is installed here) are
merged by the same rules and kept, so an older Studio never drops their data.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Iterable, List, Optional, Tuple

SCHEMA = 1
PARTS = ("entries", "counters", "maxes", "sets")


# ------------------------------------------------------------------ canonical form
def canon(v: Any) -> str:
    """One string per value: key order and spacing never make two equal values look different."""
    return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def digest(v: Any) -> str:
    return hashlib.sha1(canon(v).encode("utf-8")).hexdigest()[:16]


def _str_list(o: Any) -> List[str]:
    return [str(x) for x in o] if isinstance(o, (list, tuple)) else []


def _int(v: Any) -> int:
    try:
        return max(0, int(v))
    except (TypeError, ValueError):
        return 0


# ------------------------------------------------------------------ entries (last-writer-wins map with tombstones)
def clean_entry(e: Any) -> Optional[Dict[str, Any]]:
    """A well-formed entry, or None for garbage (a damaged cloud file must not break the merge)."""
    if not isinstance(e, dict) or "t" not in e:
        return None
    out = {"v": e.get("v"), "t": _int(e.get("t")), "d": str(e.get("d") or "")}
    o = _str_list(e.get("o"))
    if o:
        out["o"] = o
    return out


def entry_rank(e: Dict[str, Any]) -> Tuple[Tuple[str, ...], int, str, str]:
    """The total order the winner is chosen by: (store order, time, device, value)."""
    return (tuple(_str_list(e.get("o"))), _int(e.get("t")), str(e.get("d") or ""), canon(e.get("v")))


def pick(a: Optional[Dict[str, Any]], b: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if a is None:
        return b
    if b is None:
        return a
    return a if entry_rank(a) >= entry_rank(b) else b


def merge_entries(a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for k in set(a or {}) | set(b or {}):
        w = pick(clean_entry((a or {}).get(k)), clean_entry((b or {}).get(k)))
        if w is not None:
            out[str(k)] = w
    return out


# ------------------------------------------------------------------ counters, maxes, sets
def merge_per_device(a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Dict[str, int]]:
    """``{name: {device: n}}`` merged with max per (name, device) — a grow-only counter (and per-device maxima)."""
    out: Dict[str, Dict[str, int]] = {}
    for src in (a or {}, b or {}):
        for name, per in src.items():
            if not isinstance(per, dict):
                continue
            slot = out.setdefault(str(name), {})
            for dev, n in per.items():
                n = _int(n)
                if n > slot.get(str(dev), -1):
                    slot[str(dev)] = n
    return out


def merge_sets(a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, List[str]]:
    out: Dict[str, set] = {}
    for src in (a or {}, b or {}):
        for name, items in src.items():
            if isinstance(items, (list, tuple)):
                out.setdefault(str(name), set()).update(str(x) for x in items)
    return {k: sorted(v) for k, v in out.items()}


def total(counter: Dict[str, Any]) -> int:
    return sum(_int(n) for n in (counter or {}).values())


# ------------------------------------------------------------------ stores and documents
def empty_store() -> Dict[str, Any]:
    return {"entries": {}, "counters": {}, "maxes": {}, "sets": {}}


def empty_doc() -> Dict[str, Any]:
    return {"schema": SCHEMA, "stores": {}}


def merge_store(a: Optional[Dict[str, Any]], b: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    a = a if isinstance(a, dict) else {}
    b = b if isinstance(b, dict) else {}
    return {"entries": merge_entries(a.get("entries") or {}, b.get("entries") or {}),
            "counters": merge_per_device(a.get("counters") or {}, b.get("counters") or {}),
            "maxes": merge_per_device(a.get("maxes") or {}, b.get("maxes") or {}),
            "sets": merge_sets(a.get("sets") or {}, b.get("sets") or {})}


def normalize_doc(doc: Any) -> Dict[str, Any]:
    """Any input (None, an old or damaged file) → a clean document (merging with nothing cleans it)."""
    stores = doc.get("stores") if isinstance(doc, dict) and isinstance(doc.get("stores"), dict) else {}
    return {"schema": SCHEMA, "stores": {str(k): merge_store(v, None) for k, v in stores.items()}}


def merge_docs(*docs: Any) -> Dict[str, Any]:
    """Merge any number of documents (local replica, cloud copy, a stray duplicate file …) — order does not matter."""
    stores: Dict[str, Dict[str, Any]] = {}
    for d in docs:
        for name, st in normalize_doc(d)["stores"].items():
            stores[name] = merge_store(stores.get(name), st)
    return {"schema": SCHEMA, "stores": {k: stores[k] for k in sorted(stores)}}


def same(a: Any, b: Any) -> bool:
    return canon(normalize_doc(a)) == canon(normalize_doc(b))


def live(store: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """The values that exist (tombstones left out)."""
    return {k: e["v"] for k, e in ((store or {}).get("entries") or {}).items() if isinstance(e, dict) and e.get("v") is not None}


def diff_counts(before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Dict[str, int]]:
    """Per store: how many live entries were added, changed and removed between two documents (for the status line)."""
    out: Dict[str, Dict[str, int]] = {}
    b, a = normalize_doc(before)["stores"], normalize_doc(after)["stores"]
    for name in set(a) | set(b):
        x, y = live(b.get(name)), live(a.get(name))
        added = sum(1 for k in y if k not in x)
        removed = sum(1 for k in x if k not in y)
        changed = sum(1 for k in y if k in x and canon(x[k]) != canon(y[k]))
        if added or removed or changed:
            out[name] = {"added": added, "changed": changed, "removed": removed}
    return out


# ------------------------------------------------------------------ stamping local changes (also pure)
def stamp(replica_store: Dict[str, Any], local: Dict[str, Any], seen: Dict[str, str], device: str, now_ms: int,
          order=None) -> Tuple[Dict[str, Any], Dict[str, str], List[str]]:
    """Compare a store's local values with what the last sync left there (``seen``: key → digest of the local value)
    and record every local change in the replica as a new entry stamped now by this device: a changed or new value is
    a live entry, a value that disappeared is a tombstone. A key the replica holds but this computer never had
    (``seen`` has no digest for it) is not a deletion. ``order(value_or_None, now_ms)`` gives the entry's ``o``.

    Returns (new replica store, new seen, changed keys). The stamp is always newer than the entry it replaces, even
    when this computer's clock is behind, so a local edit made after a sync wins over what that sync brought."""
    st = merge_store(replica_store, None)
    ents = st["entries"]
    seen = dict(seen or {})
    changed: List[str] = []

    def put(k: str, v: Any) -> None:
        old = ents.get(k)
        t = max(int(now_ms), (old["t"] + 1) if old else 0)
        e = {"v": v, "t": t, "d": device}
        o = _str_list(order(v, t)) if order else []
        if o:
            e["o"] = o
        ents[k] = e
        changed.append(k)

    for k, v in (local or {}).items():
        h = digest(v)
        if seen.get(k) != h:
            cur = ents.get(k)
            if not (cur and cur.get("v") is not None and canon(cur["v"]) == canon(v)):
                put(k, v)
            seen[k] = h
    for k in [k for k in seen if k not in (local or {})]:
        cur = ents.get(k)
        if cur is not None and cur.get("v") is not None:
            put(k, None)
        seen.pop(k, None)
    return st, seen, changed


def iter_store_names(*docs: Any) -> Iterable[str]:
    seen: set = set()
    for d in docs:
        for k in normalize_doc(d)["stores"]:
            if k not in seen:
                seen.add(k)
                yield k
