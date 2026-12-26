"""Determinism primitives for historical scenes.

* ``canonical_json`` — one byte-exact serialisation (sorted keys, no whitespace, UTF-8, floats via repr,
  NaN/Infinity rejected) so equal data always hashes equally on every machine.
* ``fingerprint`` — sha256 over the canonical form; used for scene / project reproducibility checks.
* ``hash32`` / ``mulberry32`` / ``rng_for`` — exact Python twins of ``hash`` / ``mulberry32`` /
  ``FX.rngFor`` in ``khordegir/stage/fx.js``. Python-side procedural data (Phase 2+: terrain hatching,
  label jitter, formation spacing) and the browser Stage draw the same sequence from the same key.
  tests/test_history_foundation.py runs fx.js's own functions in node and compares.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Callable, Iterator

_M32 = 0xFFFFFFFF


def _check_finite(obj: Any, path: str = "$") -> None:
    if isinstance(obj, float) and not math.isfinite(obj):
        raise ValueError(f"non-finite number at {path} cannot be serialised deterministically")
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str):
                raise TypeError(f"non-string key {k!r} at {path}")
            _check_finite(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            _check_finite(v, f"{path}[{i}]")


def canonical_json(obj: Any) -> str:
    _check_finite(obj)
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def fingerprint(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def file_sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _imul(a: int, b: int) -> int:
    """Math.imul: 32-bit signed product."""
    r = ((a & _M32) * (b & _M32)) & _M32
    return r - (1 << 32) if r & 0x80000000 else r


def _i32(x: int) -> int:
    x &= _M32
    return x - (1 << 32) if x & 0x80000000 else x


def hash32(text: str) -> int:
    """fx.js ``hash(str)`` (UTF-16 code units, as JS charCodeAt)."""
    units = text.encode("utf-16-le")
    codes = [units[i] | (units[i + 1] << 8) for i in range(0, len(units), 2)]
    h = _i32(1779033703 ^ len(codes))
    for c in codes:
        h = _imul(h ^ c, 3432918353)
        h = _i32((h << 13) | ((h & _M32) >> 19))
    return h & _M32


def mulberry32(seed: int) -> Callable[[], float]:
    """fx.js ``mulberry32(a)``: returns a function yielding floats in [0, 1)."""
    state = [_i32(seed)]

    def nxt() -> float:
        a = _i32(state[0] + 0x6D2B79F5)
        state[0] = a
        t = _imul(a ^ ((a & _M32) >> 15), 1 | a)
        t = _i32(_i32(t + _imul(t ^ ((t & _M32) >> 7), 61 | t)) ^ t)
        return ((t ^ ((t & _M32) >> 14)) & _M32) / 4294967296

    return nxt


def rng_for(key: Any) -> Callable[[], float]:
    """fx.js ``FX.rngFor(key)``."""
    return mulberry32(hash32(str(key)))


def seed_key(project: str, slide_no: int, seed: int, scope: str = "") -> str:
    """The one way a historical element derives its random key: project folder name, 1-based slide number,
    the slide's explicit seed and an element scope (its stable id). Never a clock, never Math.random."""
    return f"{project}:{int(slide_no)}:{int(seed)}" + (f":{scope}" if scope else "")


def take(rng: Callable[[], float], n: int) -> Iterator[float]:
    for _ in range(n):
        yield rng()
