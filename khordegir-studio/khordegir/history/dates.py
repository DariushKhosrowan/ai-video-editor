"""Historical dates and uncertainty (HSD contract 1.1, Phase 1.2).

A historical date is *data*, not a ``datetime``: it keeps the era, the precision the sources allow and the
calendar the date is written in. Nothing here converts between calendars — a Julian date stays Julian, and a
date written without a calendar stays ``unspecified``. Pure stdlib, no I/O, no clock, deterministic.

Value types
* ``HistDate`` — one date: ``year`` (>= 1, never 0) + ``era`` (BCE/CE), optional ``month`` / ``day``,
  ``precision`` (day | month | year | decade | century | circa) and ``calendar``.
* ``DateRange`` — ``start`` / ``end``; each end is a ``HistDate`` or ``OPEN`` (unbounded / ongoing) or
  ``UNKNOWN`` (an end existed but is not known). Uncertainty of a known end is its precision (e.g. circa).

Ordering uses astronomical year numbering (1 BCE = 0, 2 BCE = -1, …; 1 CE = 1). It is internal only: authors
write "480 BCE", never "-479" (a negative year is rejected because it is ambiguous between the two numberings).

Accepted input (YAML strings, numbers, mappings, PyYAML ``datetime.date``)::

    "480 BCE"  "480 BC"  "AD 1066"  "1066 CE"  "1066"  1066        year (bare year = CE)
    "c. 480 BCE"  "ca. 480 BCE"  "circa 480 BCE"  "~480 BCE"       circa (approximate year)
    "480s BCE"  "1640s"                                            decade
    "5th century BCE"  "11th century"                              century
    "331 BCE-10"  "331 BCE-10-01"  "1066-10-14"  2026-01-31 (date)  month / day precision
    "1066-10-14 [julian]"                                          explicit calendar suffix
    "480 BCE/479 BCE"  "../479 BCE"  "c. 480 BCE/?"                ranges: '..' = open, '?' = unknown
    {year: 480, era: BCE, precision: circa, calendar: julian}      structured date
    {century: 5, era: BCE}                                         century
    {start: "c. 480 BCE", end: open}                               range (ends: date, 'open', 'unknown')

``format_temporal(parse_temporal(x))`` is canonical and ``parse_temporal(format_temporal(v)) == v``.
"""
from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple, Union

ERAS = ("BCE", "CE")
ERA_ALIASES = {"BCE": "BCE", "BC": "BCE", "CE": "CE", "AD": "CE"}  # matched without dots: B.C. = BC
# precision, coarsest last; "circa" = an approximate year with no stated width (never turned into fake bounds)
PRECISIONS = ("day", "month", "year", "circa", "decade", "century")
# The calendar the date is written in. No conversion is ever performed between them.
#   unspecified        — the source does not say (default; year numbering BCE/CE, Julian leap rule for checks)
#   julian             — Julian calendar (also proleptic before 45 BCE)
#   gregorian          — Gregorian calendar, only from its introduction (1582-10-15)
#   proleptic_gregorian — Gregorian rules extended backwards (ISO 8601 / astronomy usage)
CALENDARS = ("unspecified", "julian", "gregorian", "proleptic_gregorian")
DEFAULT_CALENDAR = "unspecified"
GREGORIAN_START = (1582, 10, 15)  # first Gregorian day (CE)
END_MARKERS = ("open", "unknown")
DATE_KEYS = ("year", "era", "month", "day", "precision", "calendar", "century")
RANGE_KEYS = ("start", "end")

_PREC_RANK = {p: i for i, p in enumerate(PRECISIONS)}
_CAL_RANK = {c: i for i, c in enumerate(CALENDARS)}


class DateError(ValueError):
    """A date that cannot be read without guessing. The message says what to write instead."""


class _End(str):
    """OPEN / UNKNOWN range-end markers (plain strings, so they serialise as 'open' / 'unknown')."""


OPEN = _End("open")
UNKNOWN = _End("unknown")


def astronomical_year(year: int, era: str) -> int:
    """480 BCE → -479, 1 BCE → 0, 1 CE → 1."""
    return year if era == "CE" else 1 - year


def from_astronomical(ay: int) -> Tuple[int, str]:
    """0 → (1, 'BCE'), -479 → (480, 'BCE'), 5 → (5, 'CE')."""
    return (ay, "CE") if ay >= 1 else (1 - ay, "BCE")


def _leap(ay: int, calendar: str) -> bool:
    if calendar in ("gregorian", "proleptic_gregorian"):
        return ay % 4 == 0 and (ay % 100 != 0 or ay % 400 == 0)
    return ay % 4 == 0  # julian and unspecified (the permissive rule: a Julian leap day is never rejected)


def days_in_month(ay: int, month: int, calendar: str) -> int:
    if month == 2:
        return 29 if _leap(ay, calendar) else 28
    return 30 if month in (4, 6, 9, 11) else 31


def _ordinal(n: int) -> str:
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


@dataclass(frozen=True)
class HistDate:
    year: int
    era: str = "CE"
    month: Optional[int] = None
    day: Optional[int] = None
    precision: str = "year"
    calendar: str = DEFAULT_CALENDAR

    def __post_init__(self) -> None:
        _check(self)

    # ---- derived values
    @property
    def astro_year(self) -> int:
        return astronomical_year(self.year, self.era)

    @property
    def century(self) -> int:
        return (self.year - 1) // 100 + 1

    @property
    def is_approximate(self) -> bool:
        """True when the date is not a single known year/month/day (circa, decade, century)."""
        return self.precision in ("circa", "decade", "century")

    def bounds(self) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
        """Inclusive (earliest, latest) as (astronomical year, month, day) in the date's own calendar.
        A circa date has no stated width: its bounds are its year (consumers treat it as approximate)."""
        ay = self.astro_year
        if self.precision == "day":
            return (ay, self.month, self.day), (ay, self.month, self.day)
        if self.precision == "month":
            return (ay, self.month, 1), (ay, self.month, days_in_month(ay, self.month, self.calendar))
        if self.precision == "decade":
            lo, hi = (self.year, self.year + 9) if self.era == "CE" else (self.year + 9, self.year)
            a, b = astronomical_year(lo, self.era), astronomical_year(hi, self.era)
            return (a, 1, 1), (b, 12, 31)
        if self.precision == "century":
            c = self.century
            if self.era == "CE":
                a, b = 100 * (c - 1) + 1, 100 * c
            else:
                a, b = astronomical_year(100 * c, "BCE"), astronomical_year(100 * (c - 1) + 1, "BCE")
            return (a, 1, 1), (b, 12, 31)
        return (ay, 1, 1), (ay, 12, 31)  # year, circa

    def sort_key(self) -> Tuple[int, int, int, int, int]:
        """Total, deterministic order: earliest bound (astronomical year, month, day), then finer precision
        first, then calendar. Never converts calendars — the key of a Julian day is its Julian numbers."""
        (ay, m, d), _ = self.bounds()
        return (ay, m, d, _PREC_RANK[self.precision], _CAL_RANK[self.calendar])

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {"year": self.year, "era": self.era}
        if self.month is not None:
            out["month"] = self.month
        if self.day is not None:
            out["day"] = self.day
        out["precision"] = self.precision
        out["calendar"] = self.calendar
        return out

    def __str__(self) -> str:
        return format_date(self)


@dataclass(frozen=True)
class DateRange:
    start: Union[HistDate, _End]
    end: Union[HistDate, _End]

    def __post_init__(self) -> None:
        for name in ("start", "end"):
            v = getattr(self, name)
            if not isinstance(v, HistDate) and v not in END_MARKERS:
                raise DateError(f"range {name} must be a date, 'open' or 'unknown', got {v!r}")
        if isinstance(self.start, HistDate) and isinstance(self.end, HistDate):
            if self.start.bounds()[0] > self.end.bounds()[1]:
                raise DateError(f"range end {format_date(self.end)} is before its start {format_date(self.start)}")

    @property
    def is_approximate(self) -> bool:
        return any(not isinstance(e, HistDate) or e.is_approximate for e in (self.start, self.end))

    def sort_key(self) -> Tuple:
        """Ranges order by their start; an open/unknown start sorts first (it may be any earlier time)."""
        s = self.start.sort_key() if isinstance(self.start, HistDate) else (float("-inf"),)
        e = self.end.sort_key() if isinstance(self.end, HistDate) else (float("inf"),)
        return (s, e)

    def to_dict(self) -> Dict[str, Any]:
        return {"start": self.start.to_dict() if isinstance(self.start, HistDate) else str(self.start),
                "end": self.end.to_dict() if isinstance(self.end, HistDate) else str(self.end)}

    def __str__(self) -> str:
        return format_range(self)


Temporal = Union[HistDate, DateRange]


# ------------------------------------------------------------------------------------------------ checks
def _int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _check(d: HistDate) -> None:
    if not _int(d.year):
        raise DateError(f"year must be an integer, got {d.year!r}")
    if d.era not in ERAS:
        raise DateError(f"era must be BCE or CE, got {d.era!r}")
    if d.year == 0:
        raise DateError("year 0 does not exist in BCE/CE numbering (1 BCE is followed by 1 CE)")
    if d.year < 0:
        raise DateError(f"negative year {d.year}: write the era instead (e.g. '{-d.year} BCE'); "
                        "astronomical numbering is internal only")
    if d.precision not in PRECISIONS:
        raise DateError(f"precision must be one of {', '.join(PRECISIONS)}, got {d.precision!r}")
    if d.calendar not in CALENDARS:
        raise DateError(f"calendar must be one of {', '.join(CALENDARS)}, got {d.calendar!r} (no implicit conversion)")
    want_month = d.precision in ("day", "month")
    if want_month != (d.month is not None):
        raise DateError(f"precision '{d.precision}' " + ("needs a month" if want_month else "cannot have a month"))
    if (d.precision == "day") != (d.day is not None):
        raise DateError(f"precision '{d.precision}' " + ("needs a day" if d.precision == "day" else "cannot have a day"))
    if d.month is not None and not (_int(d.month) and 1 <= d.month <= 12):
        raise DateError(f"month must be 1-12, got {d.month!r}")
    if d.day is not None:
        n = days_in_month(d.astro_year, d.month, d.calendar)
        if not (_int(d.day) and 1 <= d.day <= n):
            raise DateError(f"day must be 1-{n} for {format_year(d.year, d.era)}-{d.month:02d} ({d.calendar}), got {d.day!r}")
    if d.precision == "decade" and d.year % 10 != 0:
        raise DateError(f"a decade is written by its first year ending in 0 (e.g. '{d.year - d.year % 10 or 10}s'), got {d.year}")
    if d.precision == "century":
        first = 100 * (d.century - 1) + 1 if d.era == "CE" else 100 * d.century
        if d.year != first:
            raise DateError(f"a century date is stored by its first year ({format_year(first, d.era)} for the "
                            f"{_ordinal(d.century)} century {d.era}); write {{century: {d.century}, era: {d.era}}}")
    if d.calendar == "gregorian":
        start = (d.astro_year, d.month or 12, d.day or 31)
        if start < GREGORIAN_START:
            raise DateError(f"{format_year(d.year, d.era)} is before the Gregorian calendar (1582-10-15); use "
                            "calendar 'julian' or 'proleptic_gregorian' — dates are never converted")


# ------------------------------------------------------------------------------------------------ format
def format_year(year: int, era: str) -> str:
    return f"{year} BCE" if era == "BCE" else str(year)


def format_date(d: HistDate) -> str:
    """Canonical text: '480 BCE', 'c. 480 BCE', '480s BCE', '5th century BCE', '331 BCE-10-01', '1066-10-14 [julian]'.
    CE years are written without era; BCE always carries it."""
    if d.precision == "century":
        s = f"{_ordinal(d.century)} century" + (" BCE" if d.era == "BCE" else "")
    elif d.precision == "decade":
        s = f"{d.year}s" + (" BCE" if d.era == "BCE" else "")
    else:
        s = format_year(d.year, d.era)
        if d.precision == "circa":
            s = "c. " + s
        if d.month is not None:
            s += f"-{d.month:02d}"
        if d.day is not None:
            s += f"-{d.day:02d}"
    if d.calendar != DEFAULT_CALENDAR:
        s += f" [{d.calendar}]"
    return s


def _fmt_end(e: Union[HistDate, _End]) -> str:
    if isinstance(e, HistDate):
        return format_date(e)
    return ".." if e == OPEN else "?"


def format_range(r: DateRange) -> str:
    return f"{_fmt_end(r.start)}/{_fmt_end(r.end)}"


def format_temporal(v: Temporal) -> str:
    return format_range(v) if isinstance(v, DateRange) else format_date(v)


def to_data(v: Temporal) -> Dict[str, Any]:
    """The canonical structured (JSON/YAML-plain) form; ``parse_temporal(to_data(v)) == v``."""
    return v.to_dict()


# ------------------------------------------------------------------------------------------------ parse
_ERA_RE = r"(?:B\.?C\.?E\.?|B\.?C\.?|C\.?E\.?|A\.?D\.?)"
_CAL_SUFFIX = re.compile(r"^(.*?)\s*\[\s*([a-z_]+)\s*\]$")
_CENTURY = re.compile(r"^(\d+)(?:st|nd|rd|th)\s+century(?:\s+(" + _ERA_RE + r"))?$", re.I)
_DECADE = re.compile(r"^(\d+)0s(?:\s+(" + _ERA_RE + r"))?$", re.I)
_CIRCA = re.compile(r"^(?:c\.|ca\.|circa\b|ca\b|c\b|~)\s*(.+)$", re.I)
_YMD = re.compile(r"^(?:(" + _ERA_RE + r")\s+)?(-?\d+)(?:\s+(" + _ERA_RE + r"))?(?:-(\d{1,2})(?:-(\d{1,2}))?)?$", re.I)


def _era(token: Optional[str], text: str) -> str:
    if token is None:
        return "CE"
    era = ERA_ALIASES.get(token.upper().replace(".", ""))
    if era is None:  # defensive: the regex only admits known forms
        raise DateError(f"unknown era '{token}' in '{text}' (use BCE or CE)")
    return era


def _parse_date_text(text: str, calendar: str) -> HistDate:
    raw = text
    s = " ".join(text.strip().split())
    if not s:
        raise DateError("empty date")
    m = _CAL_SUFFIX.match(s)
    if m:
        s, calendar = m.group(1), m.group(2)
    m = _CENTURY.match(s)
    if m:
        c, era = int(m.group(1)), _era(m.group(2), raw)
        if c == 0:
            raise DateError("there is no 0th century")
        return HistDate(year=100 * (c - 1) + 1 if era == "CE" else 100 * c, era=era, precision="century", calendar=calendar)
    m = _DECADE.match(s)
    if m:
        return HistDate(year=int(m.group(1)) * 10, era=_era(m.group(2), raw), precision="decade", calendar=calendar)
    precision = None
    m = _CIRCA.match(s)
    if m:
        s, precision = m.group(1).strip(), "circa"
    m = _YMD.match(s)
    if not m:
        raise DateError(f"cannot read date '{raw}' (e.g. '480 BCE', 'c. 480 BCE', '480s BCE', '5th century BCE', "
                        "'331 BCE-10-01', '1066-10-14')")
    if m.group(1) and m.group(3):
        raise DateError(f"date '{raw}' names its era twice")
    era = _era(m.group(1) or m.group(3), raw)
    year = int(m.group(2))
    month = int(m.group(4)) if m.group(4) else None
    day = int(m.group(5)) if m.group(5) else None
    if precision == "circa" and month is not None:
        raise DateError(f"'{raw}': circa applies to a year; give the month/day only when known")
    if precision is None:
        precision = "day" if day is not None else "month" if month is not None else "year"
    return HistDate(year=year, era=era, month=month, day=day, precision=precision, calendar=calendar)


def _parse_date_obj(obj: Dict[str, Any]) -> HistDate:
    unknown = sorted(str(k) for k in obj if k not in DATE_KEYS)
    if unknown:
        raise DateError(f"unknown date field(s) {', '.join(unknown)} (allowed: {', '.join(DATE_KEYS)})")
    era_in = obj.get("era", "CE")
    era = ERA_ALIASES.get(era_in.upper().replace(".", "")) if isinstance(era_in, str) else None
    if era is None:
        raise DateError(f"era must be BCE or CE, got {era_in!r}")
    calendar = obj.get("calendar", DEFAULT_CALENDAR)
    if "century" in obj:
        c = obj["century"]
        if "year" in obj:
            raise DateError("give either year or century, not both")
        if not (_int(c) and c >= 1):
            raise DateError(f"century must be an integer >= 1, got {c!r}")
        if obj.get("precision", "century") != "century":
            raise DateError("a century date has precision 'century'")
        return HistDate(year=100 * (c - 1) + 1 if era == "CE" else 100 * c, era=era, precision="century", calendar=calendar)
    if "year" not in obj:
        raise DateError("a date needs a year (or a century)")
    month, day = obj.get("month"), obj.get("day")
    precision = obj.get("precision") or ("day" if day is not None else "month" if month is not None else "year")
    return HistDate(year=obj["year"], era=era, month=month, day=day, precision=precision, calendar=calendar)


def parse_date(value: Any, calendar: str = DEFAULT_CALENDAR) -> HistDate:
    """One date from YAML data. Raises DateError (never guesses)."""
    if isinstance(value, HistDate):
        return value
    if isinstance(value, bool) or value is None:
        raise DateError(f"not a date: {value!r}")
    if isinstance(value, _dt.datetime):
        raise DateError(f"'{value.isoformat()}' has a time of day; historical dates are days at most")
    if isinstance(value, _dt.date):  # PyYAML turns an unquoted 1066-10-14 into a date
        return HistDate(year=value.year, era="CE", month=value.month, day=value.day, precision="day", calendar=calendar)
    if _int(value):
        if value == 0:
            raise DateError("year 0 does not exist in BCE/CE numbering (1 BCE is followed by 1 CE)")
        if value < 0:
            raise DateError(f"negative year {value}: write the era instead (e.g. '{-value} BCE')")
        return HistDate(year=value, era="CE", precision="year", calendar=calendar)
    if isinstance(value, float):
        raise DateError(f"year must be a whole number, got {value!r}")
    if isinstance(value, str):
        return _parse_date_text(value, calendar)
    if isinstance(value, dict):
        if any(k in value for k in RANGE_KEYS):
            raise DateError("a range {start, end} was given where a single date is expected")
        return _parse_date_obj(value)
    raise DateError(f"not a date: {value!r}")


def _parse_end(value: Any) -> Union[HistDate, _End]:
    if isinstance(value, str):
        t = value.strip().lower()
        if t in ("open", ".."):
            return OPEN
        if t in ("unknown", "?"):
            return UNKNOWN
    if value is None:
        raise DateError("a range end is missing: give a date, 'open' or 'unknown'")
    return parse_date(value)


def parse_range(value: Any) -> DateRange:
    if isinstance(value, DateRange):
        return value
    if isinstance(value, dict):
        unknown = sorted(str(k) for k in value if k not in RANGE_KEYS)
        if unknown:
            raise DateError(f"unknown range field(s) {', '.join(unknown)} (a range has start and end)")
        if "start" not in value or "end" not in value:
            raise DateError("a range needs both start and end (use 'open' or 'unknown' for a missing end)")
        return DateRange(_parse_end(value["start"]), _parse_end(value["end"]))
    if isinstance(value, str) and "/" in value:
        parts = value.split("/")
        if len(parts) != 2:
            raise DateError(f"cannot read range '{value}' (one '/' between start and end)")
        return DateRange(_parse_end(parts[0]), _parse_end(parts[1]))
    raise DateError(f"not a range: {value!r} (use {{start, end}} or 'start/end')")


def parse_temporal(value: Any) -> Temporal:
    """A date or a range, whichever the data is."""
    if isinstance(value, (HistDate, DateRange)):
        return value
    if isinstance(value, dict) and any(k in value for k in RANGE_KEYS):
        return parse_range(value)
    if isinstance(value, str) and "/" in value:
        return parse_range(value)
    return parse_date(value)


# ------------------------------------------------------------------------------------------------ ordering
def span(v: Temporal) -> Tuple[Optional[Tuple[int, int, int]], Optional[Tuple[int, int, int]]]:
    """Inclusive (earliest, latest) bounds; None for an open or unknown end."""
    if isinstance(v, HistDate):
        return v.bounds()
    lo = v.start.bounds()[0] if isinstance(v.start, HistDate) else None
    hi = v.end.bounds()[1] if isinstance(v.end, HistDate) else None
    return lo, hi


def sort_key(v: Temporal) -> Tuple:
    if isinstance(v, HistDate):
        return (v.sort_key(), v.sort_key())
    return v.sort_key()


def _calendars(v: Temporal) -> set:
    ds = [v] if isinstance(v, HistDate) else [e for e in (v.start, v.end) if isinstance(e, HistDate)]
    return {d.calendar for d in ds if d.precision in ("day", "month")}


def _year_only(b: Optional[Tuple[int, int, int]], latest: bool) -> Optional[Tuple[int, int, int]]:
    if b is None:
        return None
    return (b[0], 12, 31) if latest else (b[0], 1, 1)


def order_relation(a: Temporal, b: Temporal) -> str:
    """How ``a`` stands relative to a later-listed ``b``:
    'ok' (a can come before or with b), 'reversed' (a certainly starts after b ends) or
    'uncertain' (it may be reversed: approximate or open dates, or day/month dates in different calendars
    that cannot be compared without a conversion this module never does)."""
    a_lo, _ = span(a)
    _, b_hi = span(b)
    mixed = len(_calendars(a) | _calendars(b)) > 1
    if mixed:  # compare at year level only — never convert
        a_lo, b_hi = _year_only(a_lo, False), _year_only(b_hi, True)
    if a_lo is None or b_hi is None:
        return "ok"  # an open/unknown end leaves room
    if a_lo > b_hi:
        # approximate only when an endpoint actually compared is a circa date (decade/century bounds are stated)
        a_end = a if isinstance(a, HistDate) else a.start
        b_end = b if isinstance(b, HistDate) else b.end
        approx = any(isinstance(e, HistDate) and e.precision == "circa" for e in (a_end, b_end))
        return "uncertain" if approx else "reversed"
    if mixed and a_lo[0] == b_hi[0]:
        return "uncertain"
    return "ok"
