"""Series formats in `khordegir lint` (channel.yaml `series_types:`; PRINCIPLES.md → "Series: One Past, Two Memories").

A playlist with ``series_type: documentary`` opts its episodes out of the calm bedtime rules (title suffix, ~110 wpm, no
hooks or open loops, sleep bed, bedtime tags) and into the documentary series bible. This module WARNs on the measurable
parts of that bible:

* a hype phrase from ``checks.banned_phrases`` (shocking, unbelievable, the truth they hid, everything you know is wrong);
* a country treated as one person ("the Iranians believe…", "the British remember…") — name the source group instead;
* a greeting or channel intro before the opening contradiction (beat 1);
* a script outside ``format.words``;
* a title still carrying the calm "Calm History" suffix.

Episodes outside a series type, and the `calm` series type (calm.py checks it), get nothing from here.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PEOPLES = ("Iranians|Persians|Greeks|Arabs|Turks|British|Britons|English|Indians|Pakistanis|Americans|Vietnamese|Chinese|"
           "Mongols|Mongolians|Italians|Ethiopians|Germans|Russians|Soviets|Japanese|French|Scandinavians|Byzantines|Ottomans")
VERBS = "believe|believed|believes|think|thought|feel|felt|remember|remembered|see|saw|view|viewed|hate|hated|love|loved|insist|insisted"
COUNTRY_AS_PERSON = re.compile(rf"\b(?:the\s+)?(?:{PEOPLES})\s+(?:all\s+|still\s+|always\s+)?(?:{VERBS})\b", re.I)
GREETING = re.compile(r"\b(welcome (?:back )?to|hello(?:,)? (?:everyone|friends)|hi everyone|subscribe|mazda (?:media|podcast)|asho history)\b", re.I)
PAUSE = re.compile(r"\[pause[^\]]*\]", re.I)


def profile(vdir: Optional[Path]) -> Dict[str, Any]:
    """The episode's merged channel profile, or {} when it belongs to no series type."""
    if vdir is None:
        return {}
    try:
        from . import channel as chn
        ch = chn.for_episode(chn.load(chn.find_root(vdir)), vdir)
    except Exception:
        return {}
    # `calm` (the retired calm night-time format, series_types.calm since 2027-01-01) is checked by calm.py, not by a series bible
    return ch if ch.get("_series_type") and ch.get("_series_type") != "calm" else {}


def series_issues(vdir: Optional[Path], doc: Dict[str, Any], slides: List[Dict[str, Any]],
                  ch: Optional[Dict[str, Any]] = None) -> List[Tuple[int, str, str]]:
    ch = ch if ch is not None else profile(vdir)
    if not ch:
        return []
    name = ch.get("_series_type", "series")
    checks = ch.get("checks") or {}
    banned = [str(b).lower() for b in checks.get("banned_phrases") or []]
    out: List[Tuple[int, str, str]] = []
    words = 0
    for i, s in enumerate(slides, start=1):
        say = PAUSE.sub(" ", str((s or {}).get("say") or ""))
        words += len(say.split())
        low = say.lower()
        for b in banned:
            if re.search(rf"\b{re.escape(b)}\b", low):
                out.append((i, "WARN", f"{name}: hype phrase '{b}' — the series bible bans it; let the evidence carry the drama"))
        for m in COUNTRY_AS_PERSON.finditer(say):
            out.append((i, "WARN", f"{name}: '{m.group(0)}' treats a country as one person — name the source group "
                                   "(ancient Greek writers, Persian literary traditions, a state narrative, textbooks of a period)"))
        if i == 1 and GREETING.search(say):
            out.append((i, "WARN", f"{name}: beat 1 greets or names the channel — open on the contradiction, no intro"))
    lo, hi = ((ch.get("format") or {}).get("words") or [0, 10 ** 9])[:2]
    if slides and not (lo <= words <= hi):
        out.append((0, "WARN", f"{name}: script is {words} words (aim {lo}–{hi} at ~{(ch.get('format') or {}).get('wpm', 145)} wpm)"))
    yt = doc.get("youtube") if isinstance(doc.get("youtube"), dict) else {}
    for t in [doc.get("title"), (yt or {}).get("title"), *((yt or {}).get("alternate_titles") or [])]:
        if t and "Calm History" in str(t):
            out.append((0, "WARN", f"{name}: title '{str(t)[:50]}' carries the calm suffix — documentary titles have none"))
    return out
