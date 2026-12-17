"""Which digits a video shows: Latin (0-9, %, ',' '.') for English videos, Persian (۰-۹, ٪, ٬ ٫) for Persian ones.

Decided per video from the video's OWN settings and words, never from a global default, the studio UI language
or the project that was open before:

1. an explicit ``digits:`` key in video.yaml ("latin" | "persian"),
2. an explicit ``lang:`` key ("en…" -> latin, "fa"/"ar"… -> persian),
3. the theme: themes/<name>.js declaring ``dir: "ltr"`` or ``digits: "latin"`` (mazda-media, english-convey) -> latin,
4. the video's own words: narration / titles with Latin letters and no Persian letters -> latin.

load_project() stamps the answer on every slide as ``digits`` (a slide may still set its own), so the stage,
the live studio, stills, render and every export read the same decision.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

PKG_DIR = Path(__file__).resolve().parent

FA_LETTER_RE = re.compile(r"[\u0620-\u064A\u0671-\u06D3\u06FA-\u06FF]")
LATIN_LETTER_RE = re.compile(r"[A-Za-z]")
NON_LATIN_DIGIT_RE = re.compile(r"[\u06F0-\u06F9\u0660-\u0669\u066A\u066B\u066C]")

_TO_LATIN = str.maketrans({
    **{chr(0x06F0 + i): str(i) for i in range(10)},  # ۰-۹ Persian
    **{chr(0x0660 + i): str(i) for i in range(10)},  # ٠-٩ Arabic-Indic
    "\u066A": "%",  # ٪
    "\u066B": ".",  # ٫ decimal separator
    "\u066C": ",",  # ٬ thousands separator
})

_TEXT_KEYS = ("say", "title", "subtitle", "text", "kicker", "eyebrow", "caption", "label", "quote", "body", "chapter_title")


def to_latin_digits(s: Any) -> str:
    """۰-۹ / ٠-٩ -> 0-9, ٪ -> %, ٫ -> '.', ٬ -> ','."""
    return str(s if s is not None else "").translate(_TO_LATIN)


def has_non_latin_digits(s: Any) -> bool:
    return bool(NON_LATIN_DIGIT_RE.search(str(s if s is not None else "")))


def theme_is_latin(theme: Any) -> bool:
    """English/LTR themes declare `dir: "ltr"` or `digits: "latin"` in themes/<name>.js."""
    name = str(theme or "").strip()
    if not name or "/" in name or "\\" in name:
        return False
    path = PKG_DIR / "themes" / f"{name}.js"
    if not path.is_file():
        return False
    src = path.read_text(encoding="utf-8")
    return bool(re.search(r"""\b(dir\s*:\s*["']ltr["']|digits\s*:\s*["']latin["'])""", src))


def _explicit(data: Dict[str, Any]) -> Optional[bool]:
    d = str(data.get("digits") or "").strip().lower()
    if d in ("latin", "en", "ascii", "western"):
        return True
    if d in ("persian", "fa", "farsi", "arabic"):
        return False
    lang = str(data.get("lang") or data.get("language") or "").strip().lower()
    if lang.startswith("en"):
        return True
    if lang.startswith(("fa", "ar", "ur", "per")):
        return False
    return None


def _walk_text(v: Any, out: list, depth: int = 0) -> None:
    if depth > 4:
        return
    if isinstance(v, str):
        out.append(v)
    elif isinstance(v, dict):
        for k, x in v.items():
            if not str(k).startswith("_"):
                _walk_text(x, out, depth + 1)
    elif isinstance(v, list):
        for x in v:
            _walk_text(x, out, depth + 1)


def text_is_english(slides: Iterable[Dict[str, Any]], title: Any = "") -> Optional[bool]:
    """True when the video's own words are English (Latin letters, no Persian letters); False when Persian; None if unknown."""
    words: list = [str(title or "")]
    for s in slides or []:
        if not isinstance(s, dict):
            continue
        for k in _TEXT_KEYS:
            if k in s:
                _walk_text(s[k], words)
    blob = "\n".join(words)
    fa_n = len(FA_LETTER_RE.findall(blob))
    lat_n = len(LATIN_LETTER_RE.findall(blob))
    if fa_n == 0 and lat_n == 0:
        return None
    # A Persian video quotes English names now and then; an English video never needs Persian letters.
    return fa_n * 8 < lat_n


def project_uses_latin_digits(data: Dict[str, Any], slides: Optional[Iterable[Dict[str, Any]]] = None) -> bool:
    """The per-video decision (see module doc). `data` is the raw video.yaml dict (or a loaded project)."""
    data = data or {}
    exp = _explicit(data)
    if exp is not None:
        return exp
    if theme_is_latin(data.get("theme")):
        return True
    raw = data.get("raw") if isinstance(data.get("raw"), dict) else {}
    if raw:
        exp = _explicit(raw)
        if exp is not None:
            return exp
    eng = text_is_english(slides if slides is not None else (data.get("slides") or []), data.get("title"))
    return bool(eng)
