#!/usr/bin/env python3
"""Import an English Convey "deck package" into a record-ready Khordegir Studio project.

A deck package is a folder with:
  deck.json          slides (layout, title, body, items, image paths, speaker notes)
  *Script*.md        the narration script + publishing package (titles, thumbnail, hook, description, tags, sources)
  thumbnail.*        1280x720 thumbnail (any picture format)
  s*.png|jpg|…       the resized slide images (raw/ is ignored); any format, saved into the project as JPEG
  *.pptx             the deck (copied for reference)
  narration.json     OPTIONAL per-slide narration override: {"slides": ["...", ...]} (one string per deck slide)

The output is a normal Studio project, created through the Studio's own Master-Prompt path
(`khordegir.images.new_project`, the code behind `python3 -m khordegir new`):

  videos/<slug>/video.yaml          style viral-v1 · one beat per 8-30 spoken words · `say` = teleprompter text
  videos/<slug>/package.md          the Master-Prompt package (sections 1-11: angle, titles, hook, VIDEO.YAML,
                                    retention map, image prompts, thumbnail, description, tags, pinned comment,
                                    end screen, Shorts)
  videos/<slug>/metadata.json       the same publishing parameters as JSON
  videos/<slug>/img/                slide images + thumbnail.jpg (always JPEG, quality 88)
  videos/<slug>/source/             the original .pptx, script .md (and narration.json when used)
  + quest.json, image-prompts.txt, retention-map.txt, thumbnail-prompt.txt written by new_project

Usage (from the repo root or khordegir-studio/):
  python3 khordegir-studio/tools/import_deck_package.py /path/to/package --slug my-video [--look archive-noir]
          [--related "Other video title" ...] [--force]

Narration source, in order: --narration file > <package>/narration.json > script sections when the script has exactly
one "### Beat N" / "### [N]" heading per slide > the deck's speaker notes (cue labels like "HOOK (0:00-0:15)." and
"Source: ..." tails removed). No TTS: the teleprompter text is for the creator's own voice.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))

import yaml  # noqa: E402  (PyYAML is in requirements.txt)

WPM = 150.0
PAUSE_S = 1.2

# ---------------------------------------------------------------- looks (vary the style per video)
LOOKS: Dict[str, Dict[str, Any]] = {
    "archive-noir": {   # hard-edged documentary: noir grade, impact type, burn/glitch cuts
        "visual_look": ["noir-doc", "noir-doc", "warm-essay"], "font_style": "cinema-impact", "text_position": "lower",
        "transitions": ["burn", "cut", "mask", "glitch", "whip"], "statement": "hook_title", "items": "checklist",
        "align": "start", "number_sfx": "stamp-thud", "number_color": "danger", "big_preset": "slam-count",
        "title_align": "bottom", "camera": "push-in", "letterbox_every": 4,
    },
    "candlelit-essay": {  # warm editorial essay: serif type, light leaks and match cuts
        "visual_look": ["warm-essay", "warm-essay", "pure-cinema"], "font_style": "editorial-essay", "text_position": "upper-side",
        "transitions": ["leak", "match", "carry", "dim", "whip"], "statement": "kinetic_text", "items": "cards",
        "align": "center", "number_sfx": "sparkle-magic", "number_color": "accent", "big_preset": "halo-pulse",
        "title_align": "center", "camera": "crane", "letterbox_every": 6,
    },
    "tomb-cinema": {   # slow cinematic exploration: pure-cinema grade, clean doc type, dims and zooms
        "visual_look": ["pure-cinema", "pure-cinema", "noir-doc"], "font_style": "documentary-clean", "text_position": "lower",
        "transitions": ["dim", "zoom", "carry", "mask", "leak"], "statement": "kinetic_text", "items": "checklist",
        "align": "start", "number_sfx": "boom", "number_color": "accent", "big_preset": "kinetic-stat",
        "title_align": "bottom", "camera": "track", "letterbox_every": 3,
    },
    "gross-history": {  # punchy viral: bold sans, whips and glitches, vine-boom stingers
        "visual_look": ["vibrant-hook", "noir-doc", "warm-essay"], "font_style": "viral-sans", "text_position": "upper-side",
        "transitions": ["whip", "glitch", "cut", "burn", "zoom"], "statement": "hook_title", "items": "cards",
        "align": "center", "number_sfx": "vine-boom", "number_color": "danger", "big_preset": "slam-count",
        "title_align": "center", "camera": "dutch", "letterbox_every": 5,
    },
}

STOP = set("""a an the and or but so of to in on at by for from with as is was were be been are it its it's this that these those
there their they them he she his her him we you your our i me my not no nor do did does done just only also than then when
what which who whom how why where about into over under after before more most very can could would should will one two
three four five six seven eight nine ten said says say because while still even some any all each other such own same
let's lets here now out up down off again once like get got""".split())

ABBREV = ["St.", "Jr.", "Dr.", "Mr.", "Mrs.", "Ms.", "vs.", "c.", "B.C.", "A.D.", "U.S.", "e.g.", "i.e.", "No."]


# ---------------------------------------------------------------- text helpers
def clean_ws(s: str) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()


def strip_md(s: str) -> str:
    s = re.sub(r"\*\*?|__", "", s)
    s = re.sub(r"\[(S?\d+)\]", "", s)           # [1] / [S12] source keys
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1", s)
    return clean_ws(s)


def words(s: str) -> List[str]:
    return [w for w in re.sub(r"\(pause\)", " ", s).split() if re.search(r"[A-Za-z0-9]", w)]


def n_words(s: str) -> int:
    return len(words(s))


def norm(s: str) -> List[str]:
    return re.sub(r"[^a-z0-9' -]+", " ", str(s or "").lower().replace("’", "'")).replace("-", " ").split()


def in_say(word: str, say: str) -> bool:
    sw = norm(say)
    return bool(norm(word)) and all(any(w == p or w.startswith(p) for w in sw) for p in norm(word))


def split_sentences(text: str) -> List[str]:
    t = clean_ws(text)
    protected = t
    for i, a in enumerate(ABBREV):
        protected = protected.replace(a, a.replace(".", f"§{i}§"))
    parts = re.split(r"(?<=[.!?…])[\"'”’)]?\s+(?=[\"'“‘(]?[A-Z0-9])", protected)
    out = []
    for p in parts:
        for i, a in enumerate(ABBREV):
            p = p.replace(a.replace(".", f"§{i}§"), a)
        if p.strip():
            out.append(p.strip())
    return out


def group_beats(text: str, lo: int = 12, hi: int = 30) -> List[str]:
    """Sentences -> beats of ~12-30 spoken words (one idea each, the master prompt's 8-30 word rule)."""
    sents = split_sentences(text)
    beats: List[str] = []
    cur: List[str] = []
    for s in sents:
        cw = sum(n_words(x) for x in cur)
        sw = n_words(s)
        if cur and (cw >= lo or cw + sw > hi) and cw + sw > hi * 0.7:
            beats.append(" ".join(cur))
            cur = []
        cur.append(s)
    if cur:
        beats.append(" ".join(cur))
    # merge a tiny tail into the previous beat
    if len(beats) >= 2 and n_words(beats[-1]) < 7 and n_words(beats[-2]) + n_words(beats[-1]) <= hi + 6:
        beats[-2:] = [beats[-2] + " " + beats[-1]]
    return beats


def beat_seconds(say: str) -> float:
    return round(max(2.5, n_words(say) / WPM * 60.0 + 0.5 + PAUSE_S * say.count("(pause)")), 1)


def mmss(t: float) -> str:
    t = int(round(t))
    return f"{t // 60}:{t % 60:02d}"


def star(text: str, prefer: Optional[str] = None) -> str:
    """Wrap ONE key word in *stars* (the style's gold emphasis)."""
    t = clean_ws(text).rstrip(".").rstrip("…").rstrip()
    if "*" in t or not t:
        return t
    toks = t.split()
    cand = None
    if prefer:
        for i, w in enumerate(toks):
            if norm(w) and norm(w)[0] == norm(prefer)[0]:
                cand = i
                break
    if cand is None:
        nums = [i for i, w in enumerate(toks) if re.search(r"\d", w)]
        if nums:
            cand = nums[0]
    if cand is None:
        scored = [(len(re.sub(r"\W", "", w)), i) for i, w in enumerate(toks) if norm(w) and norm(w)[0] not in STOP]
        cand = max(scored)[1] if scored else len(toks) - 1
    w = toks[cand]
    m = re.match(r"^([\"'“‘(]*)(.*?)([\"'”’),.:;!?]*)$", w)
    toks[cand] = f"{m.group(1)}*{m.group(2)}*{m.group(3)}" if m and m.group(2) else f"*{w}*"
    return " ".join(toks)


def short_text(s: str, max_words: int = 9) -> str:
    toks = clean_ws(s).rstrip(".").split()
    return " ".join(toks[:max_words])


# On-screen text budgets per template field (characters, markup excluded). Calibrated on the hand-made
# english-convey-video1 and the viral-v1 limits in MASTER-PROMPT.md: a line past its budget is shortened at a
# sentence/clause/word boundary here (the full thought stays in `say`); the stage's auto-fit is only the safety net.
LIMITS: Dict[str, Tuple[int, int]] = {      # field -> (max chars, max words)
    "viral.text": (42, 8), "kinetic.text": (56, 10), "kinetic.subtext": (64, 14), "kinetic.eyebrow": (36, 6),
    "hook.title": (40, 8), "hook.accent": (40, 8), "hook.kicker": (28, 5),
    "title.title": (40, 8), "title.subtitle": (60, 14), "title.eyebrow": (36, 6),
    "chapter.title": (34, 6), "chapter.subtitle": (50, 12), "chapter.caption": (50, 12),
    "zoom.label": (30, 6), "zoom.caption": (56, 14),
    "big.caption": (56, 12), "big.detail": (56, 14), "big.eyebrow": (32, 6),
    "check.title": (40, 8), "check.item": (40, 8), "check.question": (60, 14), "check.eyebrow": (32, 6),
    "quote.quote": (140, 28), "quote.role": (48, 9), "quote.speaker": (32, 6), "pull.quote": (160, 32),
    "end.question": (90, 18), "end.video": (40, 8),
    "cards.title": (44, 8), "cards.label": (24, 4), "cards.text": (72, 16),
    "lower.name": (30, 5), "lower.role": (40, 8), "lower.tag": (24, 4),
    "montage.eyebrow": (36, 6), "montage.kicker": (30, 5), "montage.text": (44, 8),
    "tease": (38, 7), "slam": (12, 1), "punch": (24, 4),
}
DANGLING = set("""a an the and or but so of to in on at by for from with as is was were be been are that which who
whom whose when while than then into onto over under after before about its it's his her their our your my this these
those there no not nor very just also because if until since without within during against among between via per
said says say could would should will can may might must has have had do did does why how what where every
each some any all more most less own same such being""".split())


def onscreen(s: str) -> str:
    """Clean a line for the screen: no markdown, no stray markup characters (~ is strike-through on the stage)."""
    t = strip_md(str(s or ""))
    t = re.sub(r"~\s?(?=\d)", "≈", t).replace("~", "")
    t = re.sub(r"[_=]{2,}|\[\[|\]\]|\{\{|\}\}", "", t)
    return clean_ws(t)


def _drop_dangling(words_: List[str]) -> List[str]:
    out = list(words_)
    # an opened quotation that the cut closed off: end before it
    for i in range(len(out) - 1, -1, -1):
        w = out[i]
        if re.match(r"^[\"“‘']", w) and not re.search(r"[\"”’']$", " ".join(out[i:])[1:]) and i >= 2:
            out = out[:i]
            break
    while len(out) > 2 and (norm(out[-1]) or [""])[0] in DANGLING:
        out.pop()
    while out and re.fullmatch(r"[—–\-:;,·]+", out[-1]):
        out.pop()
    if out:
        out[-1] = out[-1].rstrip(",;:—–-")
    return out


PREPS = set("from in for with to by of on at into onto over under after before about as than via during against".split())


def fit_text(s: str, field: str, *, keep_period: bool = False, strict: bool = False) -> str:
    """Shorten an on-screen line to its field budget at a sentence, clause or word boundary (never mid-word, no
    dangling 'and/the/was', no ellipsis). The narration keeps the full sentence.
    strict=True (optional fields: subtitles, captions, accent lines): only whole sentences or clauses, else ""."""
    max_c, max_w = LIMITS[field]
    t = onscreen(s)
    if not keep_period:
        t = t.rstrip(".")
    def ok(x: str) -> bool:
        return 0 < len(re.sub(r"[*]", "", x)) <= max_c and len(x.split()) <= max_w
    def done(x: str) -> str:
        return x if keep_period else x.rstrip(".")
    if ok(t):
        return t
    sents = split_sentences(t)
    if sents:
        if ok(sents[0].rstrip(".")) and len(sents[0].split()) >= 3:
            return done(sents[0])
        if len(sents) > 1 and len(sents[0].split()) < 3 and ok((sents[0] + " " + sents[1]).rstrip(".")):
            return done(sents[0] + " " + sents[1])      # "1837. A young engineer crawls in."
    first = sents[0] if sents else t
    if len(first.split()) < 3 and len(sents) > 1:
        first = first + " " + sents[1]
    first = first.rstrip(".")
    # clauses: prefer a strong break (: ; —), then a comma; the longest leading run that fits, 3+ words
    for rx in (r"(?<=[;:])\s+|\s+(?=[—–]\s)|\s+(?=\()", r"(?<=[,;:])\s+|\s+(?=[—–]\s)|\s+(?=\()"):
        parts = re.split(rx, first)
        best, acc = "", ""
        for prt in parts:
            cand = (acc + " " + prt).strip() if acc else prt
            if ok(cand.rstrip(",;:")):
                acc = cand
                best = cand.rstrip(",;:—– ")
            else:
                break
        if best and len(best.split()) >= 3 and best != first:
            return " ".join(_drop_dangling(best.split()))
    if strict:
        return ""
    toks = first.split()
    cut: List[str] = []
    for w in toks:
        if not ok(" ".join(cut + [w])):
            break
        cut.append(w)
    # never split a proper name ("New | Year", "Charles | II"): drop its first half too
    while len(cut) > 2 and len(cut) < len(toks) and cut[-1][:1].isupper() and toks[len(cut)][:1].isupper():
        cut.pop()
    # end before a trailing prepositional phrase rather than inside it ("the bans came | from atheist")
    for k in range(len(cut) - 1, 3, -1):
        if (norm(cut[k]) or [""])[0] in PREPS:
            cut = cut[:k]
            break
    cut = _drop_dangling(cut) if len(cut) > 2 else cut
    # a participle left hanging by the cut ("an old English chronicle | written about") goes too
    if 3 < len(cut) < len(toks) and re.search(r"(ed|en|ing)$", cut[-1]) and not cut[-1][:1].isupper():
        cut = _drop_dangling(cut[:-1])
    return " ".join(cut) if cut else toks[0][:max_c]


def key_line(say: str, field: str = "kinetic.text", whole_only: bool = False) -> str:
    """The on-screen line for a beat that has none in the deck: a whole sentence of its narration that fits
    (3+ words, closest to ~40 characters), else its first sentence shortened."""
    sents = [x.rstrip(".") for x in split_sentences(say.replace("(pause)", " ")) if n_words(x) >= 3]
    whole = [x for x in sents if fit_text(x, field) == onscreen(x).rstrip(".")]
    if whole:
        return min(whole, key=lambda x: abs(len(x) - 40))
    for x in sents:
        f = fit_text(x, field, strict=True)
        if f:
            return f
    if whole_only:
        return ""
    return fit_text(sents[0] if sents else say, field)


def star_after(text: str, sep: str = " · ") -> str:
    """Star a key word in the body of a 'Heading · body' line (the heading stays plain)."""
    if sep in text:
        head, body = text.split(sep, 1)
        return f"{head}{sep}{star(body)}"
    return star(text)


IMG_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".bmp", ".tif", ".tiff", ".heic", ".heif")


def jpg_name(ref: str) -> str:
    """Project images are always JPEG (PNG is gitignored repo-wide and bloats the repo): s02-crime.png -> s02-crime.jpg."""
    return Path(str(ref)).stem + ".jpg"


def save_jpg(src: Path, dst: Path, quality: int = 88) -> None:
    from PIL import Image
    with Image.open(src) as im:
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (0, 0, 0))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        elif im.mode != "RGB":
            im = im.convert("RGB")
        im.save(dst, "JPEG", quality=quality, optimize=True)


def fit_first(field: str, *cands: Any) -> str:
    """The first candidate that fits its budget whole; otherwise the first non-empty one, shortened."""
    for c in cands:
        if c and fit_text(c, field) == onscreen(c).rstrip("."):
            return onscreen(c).rstrip(".")
    for c in cands:
        if c:
            f = fit_text(c, field, strict=True)
            if f:
                return f
    return ""


def fit_pair(head: str, body: str, field: str, sep: str = " · ") -> str:
    """'Heading · body' within one budget: the body is shortened first, dropped when nothing useful is left."""
    max_c, _ = LIMITS[field]
    h = onscreen(head).rstrip(".")
    if not body:
        return fit_text(h, field)
    room = max_c - len(h) - len(sep)
    if room >= 12:
        saved = LIMITS[field]
        LIMITS["_pair"] = (room, max(2, saved[1] - len(h.split())))
        b = fit_text(body, "_pair")
        if len(b.split()) >= 2:
            return f"{h}{sep}{b}"
    return fit_text(h if len(h) >= 4 else f"{h}{sep}{onscreen(body)}", field)


def trim_chars(s: str, n: int) -> str:
    s = clean_ws(s)
    if len(s) <= n:
        return s
    cut = s[: n - 1].rsplit(" ", 1)[0].rstrip(",;:")
    return cut + "…"


YEAR_RX = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})\b")
NUM_RX = re.compile(r"(?<![\w.])(~?)(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(\s?(?:%|percent|tonnes?|tons?|metres?|m²|m|years?|shillings?|days?|BC|AD))?")


MONTH_DAY_RX = re.compile(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+$")


def find_number(say: str) -> Optional[Dict[str, Any]]:
    """The most 'callout-worthy' number in a beat: a year first, else a quantity with a unit. A day of the month
    ("December 25", "the 28th") is never the callout: a big "25" on screen says nothing."""
    ys = re.search(r"\b(1[0-9]{3}|20[0-9]{2})(s?)\b", say)
    if ys:   # "1647" -> 1647 · "the 1920s" -> 1920 + suffix "s"
        return {"raw": ys.group(1), "value": ys.group(1), "unit": ys.group(2), "year": True, "prefix": ""}
    for m in NUM_RX.finditer(say):
        if MONTH_DAY_RX.search(say[:m.start()]) and not YEAR_RX.fullmatch(m.group(2)):
            continue
        raw = m.group(2)
        unit = (m.group(3) or "").strip()
        val = raw.replace(",", "")
        is_year = bool(YEAR_RX.fullmatch(raw))
        if not unit and not is_year and float(val) < 3:
            continue
        return {"raw": raw, "value": val, "unit": unit, "year": is_year, "prefix": m.group(1) or ""}
    return None


def keyword(say: str, avoid: Tuple[str, ...] = ()) -> Optional[str]:
    """A strong spoken word for a cine_slam / timing anchor: a number, else a proper noun, else the longest content word."""
    num = find_number(say)
    if num and num["raw"] not in avoid:
        return num["raw"].replace(",", "") if "," not in num["raw"] else num["raw"].split(",")[0]
    toks = [re.sub(r"[^\w'’-]", "", w) for w in say.replace("(pause)", " ").split()]
    caps = [w for i, w in enumerate(toks) if i > 0 and w[:1].isupper() and len(w) >= 4 and norm(w) and norm(w)[0] not in STOP and w not in avoid]
    if caps:
        return caps[0]
    cont = sorted((w for w in toks if len(w) >= 5 and norm(w) and norm(w)[0] not in STOP and w not in avoid), key=len, reverse=True)
    return cont[0] if cont else None


def spread_words(say: str, k: int) -> List[str]:
    """k anchor words spread over a beat's narration (for cards that pop as the line is read)."""
    toks = [re.sub(r"[^\w'’-]", "", w) for w in say.replace("(pause)", " ").split()]
    toks = [w for w in toks if len(w) >= 3 and norm(w)]
    if not toks:
        return []
    out = []
    for i in range(k):
        idx = min(len(toks) - 1, int((i + 0.5) * len(toks) / k))
        out.append(toks[idx])
    return out


def anchor_for(item_heading: str, say: str, fallback: str) -> str:
    for w in re.findall(r"[\w'’-]+", item_heading):
        if len(w) >= 3 and in_say(w, say) and norm(w)[0] not in STOP:
            return w
    return fallback


# ---------------------------------------------------------------- script parsing
def read_script(pkg: Path) -> Tuple[Optional[Path], str]:
    cands = sorted(p for p in pkg.glob("*.md") if "script" in p.name.lower())
    if not cands:
        cands = sorted(p for p in pkg.glob("*.md") if p.name.lower() not in ("readme.md",))
    if not cands:
        return None, ""
    return cands[0], cands[0].read_text(encoding="utf-8")


def md_sections(text: str) -> List[Tuple[int, str, str]]:
    """[(level, heading, body)] for every #/##/### heading."""
    out = []
    hs = list(re.finditer(r"^(#{1,4})\s+(.+?)\s*$", text, re.M))
    for i, m in enumerate(hs):
        end = hs[i + 1].start() if i + 1 < len(hs) else len(text)
        out.append((len(m.group(1)), m.group(2).strip(), text[m.end():end]))
    return out


def section_body(text: str, *keys: str, level: Optional[int] = None) -> str:
    for lvl, h, body in md_sections(text):
        hl = h.lower()
        if any(k in hl for k in keys) and (level is None or lvl == level):
            # include sub-sections until the next heading of the same or higher level
            start = text.find(body)
            nxt = re.search(r"^#{1,%d}\s" % lvl, text[start:], re.M)
            return text[start: start + nxt.start()] if nxt else text[start:]
    return ""


def per_slide_script(text: str, n_slides: int) -> Optional[List[str]]:
    secs = [(h, b) for lvl, h, b in md_sections(text) if lvl == 3 and re.match(r"^(beat\s*\d+|\[\d+\]|\d+\.)", h, re.I)]
    if len(secs) != n_slides:
        return None
    out = []
    for _, body in secs:
        keep = []
        for para in re.split(r"\n\s*\n", body):
            p = para.strip()
            if not p or p == "---" or p.startswith("*") or p.lower().startswith(("sources", "source:")) or p.startswith("<"):
                continue
            keep.append(strip_md(re.sub(r"^>\s?", "", p, flags=re.M)))
        out.append(" ".join(keep))
    return out if all(out) else None


CUE_RX = re.compile(r"(^|(?<=[.!?]\s))(?:[A-Z][A-Z0-9 '’&/-]{2,}(?:\s*\([0-9:–\-\s]+\))?\s*[.:]\s+)")


def clean_note(note: str) -> Tuple[str, str]:
    """Deck speaker note -> (spoken text, source text)."""
    t = clean_ws(note)
    src = ""
    m = re.search(r"\s(Sources?(?: for quote)?:\s.*)$", t)
    if m:
        src = m.group(1)
        t = t[: m.start()]
    # a trailing bare-URL list ("... | https://...")
    m = re.search(r"\s(https?://\S+(?:\s*\|\s*https?://\S+)*)\s*$", t)
    if m:
        src = (src + " " + m.group(1)).strip()
        t = t[: m.start()]
    t = CUE_RX.sub(lambda mm: mm.group(1) or "", t)
    return clean_ws(t), src


def slide_sources_from_script(text: str, n_slides: int) -> Optional[List[str]]:
    secs = [(h, b) for lvl, h, b in md_sections(text) if lvl == 3 and re.match(r"^(beat\s*\d+|\[\d+\]|\d+\.)", h, re.I)]
    if len(secs) != n_slides:
        return None
    out = []
    for _, body in secs:
        m = re.search(r"\*?Sources?:?\*?:?\s*(.+)", body)
        out.append(clean_ws(m.group(1).strip("*")) if m else "")
    return out


def source_label(src: str) -> str:
    """'Sources: Mass.gov Trial Court Law Libraries, https://...; HistoryExtra, https://...' -> short on-screen label."""
    s = re.sub(r"^Sources?(?: for quote)?:\s*", "", clean_ws(src))
    s = re.sub(r"<?https?://\S+>?", "", s)
    s = re.sub(r"\s*[·|]\s*", "; ", s)
    s = re.sub(r"\s*,\s*(;|$)", r"\1", s)
    s = re.sub(r"(;\s*)+", "; ", s).strip(" ;,·|")
    s = re.sub(r"\(\s*\)", "", s)
    if not s and src:
        doms = re.findall(r"https?://(?:www\.)?([^/\s>]+)", src)
        s = "; ".join(dict.fromkeys(doms))
    return trim_chars(s, 110)


def urls_in(s: str) -> List[str]:
    return [u.rstrip(").,;>*") for u in re.findall(r"https?://[^\s<>]+", s or "")]


def parse_meta(script: str, deck: Dict[str, Any]) -> Dict[str, Any]:
    meta: Dict[str, Any] = {}
    fm = re.match(r"^---\n(.*?)\n---", script, re.S)
    front = yaml.safe_load(fm.group(1)) if fm else {}
    # title
    m = re.search(r"Chosen(?: title)?:?\**:?\s*\**\s*(.+?)\**\s*(?:\(\d+(?: characters)?\)|—\s*\d+ characters|$)", script, re.M)
    title = clean_ws(m.group(1)).strip("* ") if m else ""
    if not title:
        title = (front or {}).get("title") or ""
    if not title:
        h1 = re.search(r"^#\s+(.+)$", script, re.M)
        title = h1.group(1).strip() if h1 else deck.get("title", "")
    meta["title"] = title.rstrip(".") if title.endswith("..") else title
    # alternates
    alts: List[str] = []
    for line in script.splitlines():
        l = line.strip()
        mm = re.match(r"^(?:[-*]|\d+\.)\s+\**(?:Alternate\s*\d*:?)\**:?\s*\**(.+)$", l)
        if not mm:
            continue
        inside_titles = re.search(r"alternate", l, re.I) or re.search(r"\(\d{2}\)", l) or re.search(r"—\s*\d+ characters", l)
        if not inside_titles:
            continue
        cand = re.sub(r"\s*(\(\d+\)|—\s*\d+ characters).*$", "", mm.group(1)).strip("* ")
        cand = re.sub(r"^Chosen:\s*", "", cand).strip("* ")
        if cand and cand != meta["title"] and len(cand) <= 80 and cand not in alts:
            alts.append(cand)
    meta["alternate_titles"] = alts[:4]
    # thumbnail
    m = re.search(r"Thumbnail text[^:\n]*:\**\s*(.+)", script) or re.search(r"\*\*Text[^*\n]*\*\*:?\s*(.+)", script)
    ttxt = clean_ws(m.group(1)) if m else ""
    meta["thumbnail_text"] = re.split(r"\s+\(|\.\s", ttxt)[0].strip("* .")
    meta["thumbnail_note"] = ttxt
    m = re.search(r"Thumbnail concept:?\**:?\s*(.+)", script) or re.search(r"\*\*Image:\*\*\s*(.+)", script)
    meta["thumbnail_concept"] = strip_md(m.group(1)) if m else ""
    # hook
    hook_body = section_body(script, "hook")
    q = re.findall(r"^>\s?(.*)$", hook_body, re.M)
    meta["hook"] = clean_ws(" ".join(q)) if q else ""
    vis = re.search(r"^\*\((?:Visual:\s*)?(.+?)\)\*$|^\*Visual:\s*(.+?)\*$|^\*\(On-screen:\s*(.+?)\)\*$", hook_body, re.M)
    meta["hook_visual"] = clean_ws(next(g for g in vis.groups() if g)) if vis else ""
    # angle
    ang = section_body(script, "angle", "why this topic")
    meta["angle"] = strip_md(" ".join(l.strip("- ") for l in ang.strip().splitlines() if l.strip() and not l.strip().startswith(("- https", "Sources"))))[:1200]
    if not meta["angle"]:
        m = re.search(r"\*\*Angle in one line:\*\*\s*(.+)", script)
        meta["angle"] = strip_md(m.group(1)) if m else ""
    # description
    desc = section_body(script, "suggested youtube description", "description")
    desc = re.split(r"^\s*Tags:", desc, flags=re.M)[0].strip()
    meta["description_raw"] = desc
    # tags
    m = re.search(r"^Tags:\s*(.+)$", script, re.M)
    tags = m.group(1) if m else ""
    if not tags:
        tb = section_body(script, "tags")
        tags = next((l for l in tb.strip().splitlines() if l.strip() and not l.startswith("#")), "")
    meta["tags"] = [t.strip() for t in tags.split(",") if t.strip()]
    # sources section
    srcs = section_body(script, "sources")
    meta["script_sources"] = [strip_md(re.sub(r"^\s*(?:[-*•]|\d+\.)\s*", "", l)) for l in srcs.splitlines() if "http" in l]
    return meta


# ---------------------------------------------------------------- beat builder
class Builder:
    def __init__(self, slug: str, deck: Dict[str, Any], narr: List[str], srcs: List[str], look: Dict[str, Any],
                 img_sizes: Dict[str, Tuple[int, int]], related: List[str]):
        self.slug, self.deck, self.narr, self.srcs, self.look = slug, deck, narr, srcs, look
        self.sizes = img_sizes
        self.related = related
        self.rng = random.Random(int(hashlib.md5(slug.encode()).hexdigest()[:8], 16))
        self.beats: List[Dict[str, Any]] = []
        self.chapters: List[Dict[str, Any]] = []
        self.tx_i = 0
        self.vl_i = 0
        self.freezes = 0
        self.letterbox_n = 0
        self.slide_beats: List[Tuple[int, int]] = []   # slide index -> (first beat, last beat) 0-based

    # -- helpers
    def next_tx(self) -> str:
        t = self.look["transitions"][self.tx_i % len(self.look["transitions"])]
        self.tx_i += 1
        return t

    def next_vl(self) -> str:
        v = self.look["visual_look"][self.vl_i % len(self.look["visual_look"])]
        self.vl_i += 1
        return v

    def portrait(self, img: str) -> bool:
        w, h = self.sizes.get(img, (1920, 1080))
        return h > w

    def shot_chain(self, img: str, n: int) -> List[Dict[str, Any]]:
        """Ken Burns camera path through one image, split into n consecutive moves (continues: true between them)."""
        r = self.rng
        pts = []
        if self.portrait(img):   # tall slide art: travel vertically through the picture
            ys = [r.choice([22, 28, 72, 78])]
            for _ in range(n):
                ys.append(max(18, min(82, ys[-1] + (35 if ys[0] < 50 else -35) / max(1, n) + r.uniform(-4, 4))))
            for y in ys:
                pts.append({"x": round(50 + r.uniform(-6, 6)), "y": round(y), "z": round(r.uniform(1.15, 1.35), 2)})
        else:
            z0 = r.choice([1.0, 1.0, 1.6, 1.9])
            pts.append({"x": round(r.uniform(35, 65)), "y": round(r.uniform(35, 62)), "z": z0})
            for i in range(n):
                z = round(max(1.0, min(2.2, pts[-1]["z"] + r.choice([-0.35, 0.25, 0.3]))), 2)
                pts.append({"x": round(max(20, min(80, pts[-1]["x"] + r.uniform(-14, 14)))),
                            "y": round(max(25, min(75, pts[-1]["y"] + r.uniform(-8, 8)))), "z": z})
        return [{"from": pts[i], "to": pts[i + 1]} for i in range(n)]

    def add(self, b: Dict[str, Any], say: str, act: int, chapter: str, src: str) -> Dict[str, Any]:
        b["say"] = say
        b["duration"] = beat_seconds(say)
        b["act"] = act
        b["chapter_title"] = chapter
        if src and "source" not in b:
            b["source"] = src
        self.beats.append(b)
        return b

    # -- chapters from section slides
    def plan_chapters(self) -> List[int]:
        slides = self.deck["slides"]
        act_of = []
        act = 1
        first = slides[0]
        self.chapters = [{"title": clean_ws(first.get("title") or "The hook").upper(), "short": "The hook"}]
        n_sec = 0
        for i, s in enumerate(slides):
            if s.get("layout") == "section" and i > 0:
                act += 1
                n_sec += 1
                t = clean_ws(s.get("title") or f"Part {n_sec}")
                self.chapters.append({"title": f"PART {n_sec} · {t.upper()}", "short": short_text(t, 4)})
            act_of.append(act)
        # chapter images: first slide image inside each chapter
        for ci in range(len(self.chapters)):
            for i, s in enumerate(slides):
                if act_of[i] == ci + 1:
                    im = self.slide_image(s)
                    if im:
                        self.chapters[ci]["image"] = im
                        break
        return act_of

    @staticmethod
    def slide_image(s: Dict[str, Any]) -> Optional[str]:
        if s.get("image"):
            return jpg_name(s["image"])
        for it in s.get("items") or []:
            if isinstance(it, dict) and it.get("image"):
                return jpg_name(it["image"])
        return None

    # -- main
    def build(self) -> List[Dict[str, Any]]:
        slides = self.deck["slides"]
        act_of = self.plan_chapters()
        images_all = [im for s in slides for im in ([self.slide_image(s)] if self.slide_image(s) else [])]
        hook_img = images_all[0] if images_all else None
        last_img = hook_img
        n_slides = len(slides)
        for si, s in enumerate(slides):
            lay = s.get("layout", "image")
            act = act_of[si]
            ch = self.chapters[act - 1]["title"]
            src = source_label(self.srcs[si]) if si < len(self.srcs) else ""
            parts = group_beats(self.narr[si])
            img = self.slide_image(s) or last_img
            first_beat = len(self.beats)
            title = clean_ws(s.get("title") or s.get("quote") or "")
            body = clean_ws(s.get("body") or "")
            items = [it for it in (s.get("items") or []) if isinstance(it, dict)]
            if si == 0:
                self.hook(s, parts, act, ch, src, hook_img)
            elif si == n_slides - 1 and lay == "closing":
                self.closing(s, parts, act, ch, src, last_img or hook_img)
            elif lay == "section":
                self.section(s, parts, act, ch, src, self.chapters[act - 1].get("image") or last_img)
            elif lay == "statement":
                self.statement(s, parts, act, ch, src, last_img)
            elif lay == "quote":
                self.quote(s, parts, act, ch, src, last_img)
            elif lay == "gallery":
                self.gallery(s, parts, act, ch, src)
            elif lay == "timeline":
                self.timeline(s, parts, act, ch, src, last_img, images_all)
            elif lay in ("metrics", "columns"):
                self.cards_slide(s, parts, act, ch, src, last_img)
            else:   # image, hero-proof, triptych, panorama-sidebar, anything with a picture
                self.image_slide(s, parts, act, ch, src, img, items)
            if si == 1:
                self.overview_on(first_beat)
            self.slide_beats.append((first_beat, len(self.beats) - 1))
            last_img = self.slide_image(s) or last_img
        self.devices()
        return self.beats

    # -- slide kinds
    def viral(self, img: str, text: Optional[str], shot: Optional[Dict[str, Any]], continues: bool = False,
              tx: bool = True) -> Dict[str, Any]:
        b: Dict[str, Any] = {"template": "viral_podcast", "photo": img, "visual_look": self.next_vl() if not continues else None,
                             "font_style": self.look["font_style"], "motion": "static" if shot else self.rng.choice(["zoom-in", "pan-right", "pan-left", "drift-up", "push-drift"])}
        if text:
            b["text"] = text
            b["text_position"] = self.look["text_position"]
        if shot:
            b["shot"] = shot
        if continues:
            b["continues"] = True
            b.pop("visual_look")
        elif tx:
            b["cine_transition"] = self.next_tx()
        if b.get("visual_look") is None:
            b.pop("visual_look", None)
        return b

    def hook(self, s, parts, act, ch, src, img):
        if len(parts) == 1:
            sents = split_sentences(parts[0])
            mid = max(1, len(sents) // 2)
            parts = [" ".join(sents[:mid]), " ".join(sents[mid:])] if len(sents) > 1 else parts
        shots = self.shot_chain(img, max(1, len(parts) - 1)) if img else []
        for j, say in enumerate(parts):
            last = j == len(parts) - 1 and j > 0
            if last:
                b = {"template": "title_card", "eyebrow": fit_first("title.eyebrow", s.get("eyebrow"), "English Convey"),
                     "title": star(fit_text(s.get("title") or self.deck.get("title", ""), "title.title")),
                     "subtitle": fit_text(s.get("subtitle"), "title.subtitle") if s.get("subtitle") else "",
                     "image": img, "align": self.look["title_align"], "retention": "payoff-promise",
                     "sfx": [{"type": "riser-cinematic", "t": 0, "label": "title riser"}], "cine_transition": "zoom"}
                if not b["subtitle"]:
                    b.pop("subtitle")
            else:
                hook_text = star(fit_text(split_sentences(say)[0], "viral.text", strict=True) or key_line(say, "viral.text")) if j == 0 else None
                b = self.viral(img, hook_text, shots[j] if j < len(shots) else None, continues=j > 0, tx=False)
                if j == 0:
                    b["cine_letterbox"] = True
                    b["retention"] = "hook-consequence"
                    b["sfx"] = [{"type": "low-tone", "t": 0, "label": "cold-open drone"}]
                kw = keyword(say)
                if kw and j > 0:
                    b["cine_slam"] = [{"word": kw, "text": kw.upper() if len(kw) < 12 else kw, "hold": 0.6}]
            self.add(b, say, act, ch, "Illustration (AI-generated)" if j < len(parts) - 1 else src)

    def overview_on(self, idx: int):
        """Turn the first beat after the hook into the roadmap board (chapter_map overview)."""
        if idx >= len(self.beats) or len(self.chapters) < 3:
            return
        b = self.beats[idx]
        say = b["say"]
        keep = {k: b[k] for k in ("say", "duration", "act", "chapter_title")}
        reveal = spread_words(say, len(self.chapters))
        cap = fit_text(self.deck["slides"][0].get("subtitle") or self.deck.get("title", ""), "chapter.caption")
        nb = {"template": "chapter_map", "mode": "overview", "eyebrow": "The roadmap", "caption": star(cap),
              "reveal_words": reveal, **keep}
        if reveal:
            nb["caption_at"] = reveal[-1]
        self.beats[idx] = nb

    def section(self, s, parts, act, ch, src, img):
        num = clean_ws(s.get("eyebrow") or str(act - 1)).lstrip("0") or str(act - 1)
        for j, say in enumerate(parts):
            if j == 0:
                b = {"template": "chapter_map", "mode": "enter", "current": act, "prefix": "PART", "number": num,
                     "title": star(fit_text(s.get("title") or "", "chapter.title")), "subtitle": fit_first("chapter.subtitle", s.get("body")),
                     "sfx": [{"type": "whoosh-silk", "t": 0, "label": "fly into the chapter"}]}
                if img:
                    b["image"] = img
                if not b["subtitle"]:
                    b.pop("subtitle")
            else:
                line = fit_text(s.get("body") or s.get("title") or say, "kinetic.text") if j == 1 else key_line(say)
                b = {"template": "kinetic_text", "eyebrow": f"PART {num}", "text": star(line),
                     "align": self.look["align"]}
                if img:
                    b["bg_image"] = img
            self.add(b, say, act, ch, src)

    def statement(self, s, parts, act, ch, src, img):
        title = clean_ws(s.get("title") or "")
        body = clean_ws(s.get("body") or "")
        for j, say in enumerate(parts):
            if j == 0:
                if self.look["statement"] == "hook_title":
                    b = {"template": "hook_title", "kicker": fit_text(self.chapters[act - 1]["short"], "hook.kicker").upper(), "title": fit_text(title, "hook.title"),
                         "accent_line": (fit_first("hook.accent", body) or key_line(parts[0], "hook.accent", whole_only=True) or fit_text(body, "hook.accent")) if body else None, "cine_camera": self.look["camera"]}
                    if img:
                        b["background"] = {"image": img, "dim": 0.6}
                    if not b["accent_line"]:
                        b.pop("accent_line")
                else:
                    b = {"template": "kinetic_text", "eyebrow": fit_text(self.chapters[act - 1]["short"], "kinetic.eyebrow").upper(), "text": star(fit_text(title, "kinetic.text")),
                         "align": self.look["align"]}
                    if body:
                        b["subtext"] = fit_first("kinetic.subtext", body)
                    if img:
                        b["bg_image"] = img
                b["cine_transition"] = self.next_tx()
                b["cine_letterbox"] = True
            else:
                b = self.viral(img, None, self.shot_chain(img, 1)[0], tx=True) if img else {"template": "punch_in", "text": star(fit_text(title, "punch"))}
            self.add(b, say, act, ch, src)

    def quote(self, s, parts, act, ch, src, img):
        q = clean_ws(s.get("quote") or s.get("title") or "")
        attr = clean_ws(s.get("attribution") or "")
        speaker, _, role = attr.partition(",")
        for j, say in enumerate(parts):
            if j == 0 and len(onscreen(q)) <= LIMITS["quote.quote"][0] - 3:
                b = {"template": "quote_highlight", "eyebrow": "In his own words" if "monk" in attr.lower() else "The source",
                     "quote": f"“{star(onscreen(q).rstrip('.'))}.”", "speaker": fit_text(speaker, "quote.speaker"), "paper": True,
                     "sfx": [{"type": "paper-slide", "t": 0, "label": "page slides in"}]}
                if role.strip():
                    b["role"] = fit_first("quote.role", role.strip()) or fit_text(role.strip(), "quote.role")
                if img:
                    b["image"] = img
            elif j == 0:
                b = {"template": "pull_quote", "quote": fit_text(q, "pull.quote", keep_period=True), "speaker": fit_text(speaker, "quote.speaker")}
            else:
                b = self.viral(img, None, self.shot_chain(img, 1)[0]) if img else {"template": "punch_in", "text": star(fit_text(q, "punch"))}
            self.add(b, say, act, ch, src)

    def gallery(self, s, parts, act, ch, src):
        items = [it for it in s.get("items") or [] if isinstance(it, dict) and it.get("image")]
        for j, say in enumerate(parts):
            if j == 0:
                anchors = spread_words(say, len(items[:3]))
                panels = []
                for k, it in enumerate(items[:3]):
                    at = anchor_for(it.get("heading", ""), say, anchors[k] if k < len(anchors) else "")
                    p = {"photo": jpg_name(it["image"]), "kicker": fit_text(it.get("heading") or "", "montage.kicker"), "text": star(fit_text(it.get("body") or "", "montage.text"))}
                    if at:
                        p["at"] = at
                    panels.append(p)
                b = {"template": "montage", "eyebrow": fit_text(s.get("title") or "", "montage.eyebrow"), "panels": panels, "cine_transition": "whip",
                     "sfx": [{"type": "shutter", "t": 0, "label": "photo cuts"}]}
            else:
                it = items[j % len(items)] if items else None
                if it:
                    first_visit = j <= len(items)
                    b = self.viral(jpg_name(it["image"]), star(fit_text(it.get("heading") or "", "viral.text")) if first_visit else None,
                                   self.shot_chain(jpg_name(it["image"]), 1)[0])
                else:
                    b = {"template": "punch_in", "text": star(fit_text(s.get("title") or "", "punch"))}
            self.add(b, say, act, ch, src)

    def timeline(self, s, parts, act, ch, src, img, images_all):
        items = [it for it in s.get("items") or [] if isinstance(it, dict)]
        for j, say in enumerate(parts):
            if j == 0:
                anchors = spread_words(" ".join(parts), len(items[:5]))
                its = []
                for k, it in enumerate(items[:5]):
                    at = anchor_for(it.get("heading", ""), say, anchors[k] if k < len(anchors) else "")
                    e = {"text": star_after(fit_pair(it.get("heading") or "", it.get("body") or "", "check.item")), "tone": "todo"}
                    if at and in_say(at, say):
                        e["at"] = at
                    its.append(e)
                b = {"template": "checklist_reveal", "eyebrow": "Recap", "title": star(fit_text(s.get("title") or "", "check.title")), "items": its,
                     "sfx": [{"type": "pop", "t": 0.4, "label": "items tick in"}]}
                if img:
                    b["image"] = img
                qs = [x for x in split_sentences(" ".join(parts)) if x.endswith("?") and len(x) <= LIMITS["check.question"][0]]
                if qs and in_say(qs[0], say):
                    b["question"] = qs[0]
                    b["question_at"] = keyword(qs[0]) or norm(qs[0])[0]
            else:
                pick = images_all[(j * 3 + act) % len(images_all)] if images_all else img
                b = self.viral(pick, None, self.shot_chain(pick, 1)[0])
            self.add(b, say, act, ch, src)

    def cards_slide(self, s, parts, act, ch, src, img):
        items = [it for it in s.get("items") or [] if isinstance(it, dict)]
        used_num = False
        for j, say in enumerate(parts):
            if j == 0:
                cards = []
                for it in items[:3]:
                    lab = fit_text(it.get("value") or it.get("heading") or "", "cards.label")
                    if it.get("value"):
                        txt = fit_pair(it.get("heading") or "", it.get("body") or "", "cards.text", " — ")
                    else:
                        txt = fit_text(it.get("body") or "", "cards.text")
                    c = {"label": lab, "text": txt}
                    cards.append(c)
                b = {"template": "three_cards", "title": star(fit_text(s.get("title") or "", "cards.title")), "cards": cards, "preset": "spotlight-cards"}
                if img:
                    b["image"] = img
            else:
                num = None
                for it in items:
                    v = str(it.get("value") or "")
                    mm = re.match(r"^([^\d]*)(\d[\d.,]*)(.*)$", v)
                    if mm and in_say(mm.group(2).replace(",", ""), say) and not used_num:
                        num = (mm.group(1), mm.group(2), mm.group(3), it)
                        break
                if num:
                    used_num = True
                    pre, val, suf, it = num
                    b = {"template": "big_number", "prefix": pre, "number": val.replace(",", ""), "suffix": suf, "color": self.look["number_color"],
                         "eyebrow": (fit_first("big.eyebrow", s.get("title"), self.chapters[act - 1]["short"]) or fit_text(s.get("title") or "", "big.eyebrow")).upper(),
                         "caption": star(fit_text(it.get("heading") or "", "big.caption")),
                         "preset": self.look["big_preset"], "sfx": [{"type": self.look["number_sfx"], "word": val.split('.')[0]}]}
                    if it.get("body"):
                        b["detail"] = fit_first("big.detail", it["body"])
                    if not pre:
                        b.pop("prefix")
                    if not suf:
                        b.pop("suffix")
                    if img:
                        b["image"] = img
                else:
                    b = self.viral(img, None, self.shot_chain(img, 1)[0]) if img else {"template": "punch_in", "text": star(fit_text(s.get("title") or "", "punch"))}
            self.add(b, say, act, ch, src)

    def image_slide(self, s, parts, act, ch, src, img, items):
        title = clean_ws(s.get("title") or "")
        body = clean_ws(s.get("body") or "")
        n = len(parts)
        shots = self.shot_chain(img, n) if img else [None] * n
        callout_done = False
        items_done = not items
        person_done = False
        for j, say in enumerate(parts):
            b: Optional[Dict[str, Any]] = None
            if j == 0:
                b = self.viral(img, star(fit_text(title, "viral.text")), shots[0])
                if self.letterbox_n % self.look["letterbox_every"] == 0:
                    b["cine_letterbox"] = True
                self.letterbox_n += 1
            else:
                if not items_done:
                    items_done = True
                    anchors = spread_words(say, len(items[:3]))
                    if self.look["items"] == "checklist" or len(items) > 3:
                        its = []
                        for k, it in enumerate(items[:5]):
                            at = anchor_for(it.get("heading", ""), say, anchors[k] if k < len(anchors) else "")
                            e = {"text": star_after(fit_pair(it.get("heading") or "", it.get("body") or "", "check.item")), "tone": "todo"}
                            if at and in_say(at, say):
                                e["at"] = at
                            its.append(e)
                        b = {"template": "checklist_reveal", "eyebrow": fit_text(self.chapters[act - 1]["short"], "check.eyebrow"), "title": star(fit_text(title, "check.title")),
                             "items": its, "image": img}
                    else:
                        b = {"template": "three_cards", "title": star(fit_text(title, "cards.title")), "image": img, "preset": "trio-cascade",
                             "cards": [{"label": fit_text(it.get("heading") or "", "cards.label"), "text": fit_text(it.get("body") or "", "cards.text"), "image": img} for it in items[:3]]}
                    b["cine_transition"] = self.next_tx()
                if b is None and not person_done:
                    mm = re.search(r"\b(?:called|named)\s+((?:[A-Z][\w'’.-]+\s?){1,4})", say)
                    if mm:
                        person_done = True
                        name = re.split(r"[.!?;:]\s", mm.group(1).strip())[0].strip().rstrip(".,")
                        b = {"template": "lower_third", "tag": fit_text(self.chapters[act - 1]["short"], "lower.tag").upper(), "name": fit_text(name, "lower.name"),
                             "role": fit_text(title, "lower.role"), "background": {"image": img, "dim": 0.3}}
                if b is None and not callout_done:
                    num = find_number(say)
                    if num:
                        callout_done = True
                        cap = fit_first("big.caption", body, title) or fit_text(title, "big.caption")
                        b = {"template": "big_number", "number": num["value"], "color": self.look["number_color"],
                             "eyebrow": (fit_first("big.eyebrow", title, self.chapters[act - 1]["short"]) or fit_text(title, "big.eyebrow")).upper(),
                             "caption": star(cap), "image": img, "motion": "zoom-out",
                             "preset": self.look["big_preset"], "sfx": [{"type": self.look["number_sfx"], "word": num["raw"].split(",")[0]}]}
                        if num["year"]:
                            b["from"] = int(num["value"]) - 40
                        if num["unit"]:
                            b["suffix"] = (" " if num["unit"][0].isalpha() and num["unit"] not in ("m", "m²", "s") else "") + num["unit"]
                        if num["prefix"]:
                            b["prefix"] = num["prefix"]
                    elif n >= 3 and j == 1:
                        callout_done = True
                        at = keyword(say) or ""
                        b = {"template": "zoom_to_detail", "image": img, "focus": {"x": self.rng.choice([38, 50, 62]), "y": self.rng.choice([40, 50, 58])},
                             "zoom": 1.7, "radius": 160, "shape": "circle", "eyebrow": self.chapters[act - 1]["short"],
                             "label": star(fit_text(title, "zoom.label")), "label_side": self.rng.choice(["left", "right"]),
                             "caption": star(fit_first("zoom.caption", body)) if body else None}
                        if at:
                            b["at"] = at
                            b["caption_at"] = at
                        if not b["caption"]:
                            b.pop("caption")
                if b is None:
                    b = self.viral(img, None, shots[j], continues=True)
            self.add(b, say, act, ch, src)

    def closing(self, s, parts, act, ch, src, img):
        if len(parts) == 1:
            sents = split_sentences(parts[0])
            if len(sents) >= 2:
                parts = [" ".join(sents[:-1]), sents[-1]]
        n = len(parts)
        qs = [x for x in split_sentences(" ".join(parts)) if x.rstrip().endswith("?")]
        for j, say in enumerate(parts):
            if j == n - 1:
                q = next((x for x in reversed(qs) if in_say(x, say)), None) or next(iter(reversed(qs)), None) or clean_ws(s.get("title"))
                vids = [{"title": star(fit_text(t, "end.video")), "label": "Watch next"} for t in self.related[:2]]
                q = re.sub(r"^(?:and\s+)?(?:tell me|let me know|drop it|write it)[^:?]*:\s*", "", clean_ws(q), flags=re.I)
                q = q[:1].upper() + q[1:]
                b = {"template": "end_screen", "eyebrow": fit_text(s.get("eyebrow") or "Comment below", "check.eyebrow"),
                     "question": star(fit_text(q, "end.question")),
                     "subscribe": "Subscribe", "retention": "comment-question", "sfx": [{"type": "success-chord", "t": 0.3, "label": "end card"}]}
                if vids:
                    b["videos"] = vids
                if img:
                    b["image"] = img
            elif j == n - 2 and len(self.chapters) >= 3:
                b = {"template": "chapter_map", "mode": "complete", "caption": star(fit_text(s.get("title") or "", "chapter.caption")), "cine_transition": "dim",
                     "retention": "payoff"}
                kw = keyword(say)
                if kw:
                    b["caption_at"] = kw
            elif j == 0:
                b = {"template": "kinetic_text", "eyebrow": fit_text(s.get("eyebrow") or "The big idea", "kinetic.eyebrow").upper(), "text": star(fit_text(s.get("title") or "", "kinetic.text")),
                     "align": self.look["align"], "cine_transition": self.next_tx(), "cine_letterbox": True}
                if img:
                    b["bg_image"] = img
            else:
                b = self.viral(img, None, self.shot_chain(img, 1)[0]) if img else {"template": "punch_in", "text": star(fit_text(s.get('title') or '', "punch"))}
            self.add(b, say, act, ch, src)

    # -- storytelling devices across the whole deck
    def devices(self):
        B = self.beats
        times = []
        t = 0.0
        for b in B:
            times.append(t)
            t += b["duration"]
        total = t
        # (pause) after short dramatic lines ending a beat (not the very last beat)
        last_pause = -999.0
        for i, b in enumerate(B[:-1]):
            sents = split_sentences(b["say"])
            if sents and n_words(sents[-1]) <= 5 and len(sents) > 1 and times[i] - last_pause > 45 and "(pause)" not in b["say"]:
                b["say"] = b["say"] + " (pause)"
                b["duration"] = beat_seconds(b["say"])
                last_pause = times[i]
        # questions -> red tease tag (re-hook)
        for b in B:
            if b.get("cine_tease") or b["template"] in ("end_screen", "chapter_map", "checklist_reveal"):
                continue
            q = next((x for x in split_sentences(b["say"].replace("(pause)", "")) if x.endswith("?") and 2 <= n_words(x) <= 9), None)
            if q:
                b["cine_tease"] = fit_text(q.strip(), "tease", keep_period=True)
                b["cine_tease_pos"] = "top-right-low" if b["template"] in ("viral_podcast", "hook_title") else "bottom-right"
                b.setdefault("retention", "re-hook")
        # "but wait" freezes (max 2) on twists
        for i, b in enumerate(B):
            if self.freezes >= 2:
                break
            if b["template"] != "viral_podcast" or i < 4:
                continue
            m = re.search(r"\b(here's the twist|but|wait)\b", b["say"], re.I)
            if m and re.search(r"(^|[.!?]\s)(But|And here's the twist|Wait)\b", b["say"]):
                word = "twist" if "twist" in m.group(1).lower() else m.group(1).split()[0].lower()
                b["cine_freeze"] = {"word": word, "text": "WAIT.", "hold": 1.2}
                b.setdefault("retention", "re-hook")
                self.freezes += 1
        # subscribe chip once, ~40% in
        target = total * 0.4
        for i, b in enumerate(B):
            if times[i] >= target and b["template"] in ("viral_podcast", "kinetic_text", "big_number") and not b.get("cine_freeze"):
                w = next((x for x in re.findall(r"[A-Za-z']{5,}", b["say"]) if norm(x) and norm(x)[0] not in STOP), None)
                if w:
                    b["cine_subscribe"] = {"word": w, "text": "SUBSCRIBE"}
                    break
        # chapter endings: an open loop into the next chapter
        for i in range(1, len(B)):
            a, c = B[i - 1], B[i]
            if a["chapter_title"] != c["chapter_title"] and a["act"] > 1:
                if not ("?" in a["say"] or a.get("cine_tease") or re.search(r"\b(next|but|wait|that'?s where|that brings us|which raises|so why|what happens)\b", a["say"], re.I)):
                    last = split_sentences(a["say"].replace("(pause)", ""))[-1]
                    a["cine_tease"] = fit_text(last, "tease")
                    a["cine_tease_pos"] = "top-right-low"
                a.setdefault("retention", "open-loop")
        # pattern interrupt every 20-40 s: a word slam on long runs of plain photo beats
        times = []
        t = 0.0
        for b in B:
            times.append(t)
            t += b["duration"]
        last_int = 0.0
        last_slam = -99.0
        for i, b in enumerate(B):
            plain = b["template"] == "viral_podcast" and not (b.get("cine_slam") or b.get("cine_freeze") or b.get("cine_tease"))
            new_scene = b["template"] != "viral_podcast" or not b.get("continues")
            if not plain or (new_scene and b["template"] != "viral_podcast"):
                last_int = times[i]
                continue
            yr = YEAR_RX.search(b["say"])
            due = times[i] + b["duration"] * 0.5 - last_int > 28
            if (due or (yr and times[i] - last_slam > 18)) and i > 0:
                kw = yr.group(1) if yr else keyword(b["say"])
                if kw:
                    b["cine_slam"] = [{"word": kw, "text": kw.upper() if not kw.isdigit() else kw, "hold": 0.6}]
                    last_int = last_slam = times[i]
                    continue
            if new_scene:
                last_int = times[i]
        # re-hook gaps (lint: <= 90 s at 150 wpm)
        self._fill_rehook_gaps()
        self._vary_runs()

    def _vary_runs(self):
        """Never 3 different photo beats in a row on the same template (lint: reads as a slideshow). The same
        photo carried on is one scene (`continues: true`); a third new photo becomes a kinetic_text beat whose
        line is the key sentence of its own narration."""
        B = self.beats
        run, prev = 1, None
        for i, b in enumerate(B):
            comp = b["template"]
            if prev is not None and comp == "viral_podcast" and prev["template"] == "viral_podcast":
                if b.get("photo") and b.get("photo") == prev.get("photo") and b.get("shot") and not b.get("continues"):
                    b["continues"] = True
                    b.pop("cine_transition", None)
                    b.pop("visual_look", None)
                same = b.get("continues") or (b.get("photo") and b.get("photo") == prev.get("photo"))
                run = run if same else run + 1
                if run >= 3:
                    line = key_line(b["say"])
                    keep = {k: v for k, v in b.items() if k in ("say", "duration", "act", "chapter_title", "source", "retention", "sfx", "cine_tease",
                                                                 "cine_tease_pos", "cine_slam", "cine_freeze", "cine_subscribe", "cine_letterbox")}
                    nb = {"template": "kinetic_text", "eyebrow": fit_text(self.chapters[b["act"] - 1]["short"], "kinetic.eyebrow").upper(),
                          "text": star(line), "align": self.look["align"], "bg_image": b.get("photo"),
                          "cine_transition": self.next_tx(), **keep}
                    B[i] = nb
                    b = nb
                    run = 1
            else:
                run = 1
            prev = b

    def _fill_rehook_gaps(self, gap_max: float = 80.0):
        rx = re.compile(r"\b(but wait|but here'?s|here'?s the (twist|catch|thing|strange part)|plot twist|turns out|and yet|until)\b", re.I)

        def secs(s):
            say = s["say"]
            return max(3.0, len(say.replace("(pause)", " ").split()) / 2.5 + 0.45 + 1.4 * say.count("(pause)"))

        for _ in range(20):
            t, last_t, last_i, changed = 0.0, 0.0, 0, False
            for i, s in enumerate(self.beats):
                dev = ("?" in s["say"] or s.get("cine_tease") or s.get("cine_freeze") or s.get("retention") in ("re-hook", "open-loop", "question", "twist", "callback", "payoff-promise")
                       or rx.search(s["say"]) or (s["template"] == "chapter_map" and s.get("mode") == "enter"))
                if dev:
                    last_t, last_i = t, i
                if t - last_t > gap_max:
                    # put a tease on the beat in the middle of the gap
                    mid = (last_i + i) // 2 + 1
                    for k in list(range(mid, i + 1)) + list(range(last_i + 1, mid)):
                        c = self.beats[k]
                        if c["template"] in ("viral_podcast", "kinetic_text", "big_number", "image_text") and not c.get("cine_tease"):
                            first = split_sentences(c["say"].replace("(pause)", ""))[0]
                            c["cine_tease"] = fit_text(first, "tease")
                            c["cine_tease_pos"] = "top-right-low"
                            c.setdefault("retention", "re-hook")
                            changed = True
                            break
                    break
                t += secs(s)
            if not changed:
                return


# ---------------------------------------------------------------- package.md + metadata
def chapters_with_times(beats: List[Dict[str, Any]], chapters: List[Dict[str, Any]]) -> List[Tuple[str, str]]:
    out, t, seen = [], 0.0, set()
    for b in beats:
        a = b["act"]
        if a not in seen:
            seen.add(a)
            label = "The hook" if a == 1 else chapters[a - 1]["title"].split("·", 1)[-1].strip().title()
            out.append((mmss(t), label))
        t += b["duration"]
    return out


def slide_times(beats, slide_beats):
    starts, t = [], 0.0
    bt = []
    for b in beats:
        bt.append(t)
        t += b["duration"]
    for a, z in slide_beats:
        starts.append((bt[a], bt[z] + beats[z]["duration"], a + 1, z + 1))
    return starts, t


def build_description(meta, chap_times, all_sources) -> str:
    raw = meta.get("description_raw", "").strip()
    lines = raw.splitlines()
    chap_block = ["Chapters"] + [f"{t} {lab}" for t, lab in chap_times]
    out, replaced, skip_header = [], False, False
    i = 0
    while i < len(lines):
        l = lines[i]
        if re.match(r"^\s*\d{1,2}:\d{2}\s", l):
            if not replaced:
                if out and re.match(r"^(chapters|in this video)", out[-1].strip(), re.I):
                    out.pop()
                out.extend(chap_block)
                replaced = True
            i += 1
            continue
        out.append(l)
        i += 1
    desc = "\n".join(out).strip()
    if not replaced:
        desc += "\n\n" + "\n".join(chap_block)
    if not re.search(r"^Sources", desc, re.M) and all_sources:
        desc += "\n\nSources\n" + "\n".join(all_sources[:12])
    if "AI" not in desc:
        desc += "\n\nAll images are AI illustrations, not photographs or historical artwork."
    desc += "\n\n(Chapter times are estimated at 150 words per minute; adjust after the voice-over is cut.)"
    return desc


def pick_shorts(deck, beats, slide_beats) -> List[Dict[str, Any]]:
    starts, _ = slide_times(beats, slide_beats)
    shorts = []
    a, z, b1, b2 = starts[0]
    # the hook (+ the next slide if the hook alone is under 15 s)
    end_b, end_t = b2, z
    k = 1
    while end_t - a < 15 and k < len(starts):
        end_b, end_t = starts[k][3], starts[k][1]
        k += 1
    shorts.append({"beats": [b1, end_b], "seconds": round(end_t - a), "hook_caption": (deck["slides"][0].get("title") or "").upper(),
                   "title": deck["slides"][0].get("title")})
    rank = {"quote": 0, "statement": 1, "hero-proof": 2, "gallery": 3, "triptych": 4, "metrics": 5, "image": 6}
    cands = []
    for si, s in enumerate(deck["slides"][1:-1], start=1):
        st, en, f, l = starts[si]
        if 15 <= en - st <= 60 and s.get("layout") in rank:
            cands.append((rank[s["layout"]], si, st, en, f, l))
    cands.sort()
    used = {0}
    for r, si, st, en, f, l in cands:
        if any(abs(si - u) <= 1 for u in used):
            continue
        used.add(si)
        t = clean_ws(deck["slides"][si].get("title") or deck["slides"][si].get("quote") or "")
        shorts.append({"beats": [f, l], "seconds": round(en - st), "hook_caption": short_text(t, 7).upper(), "title": trim_chars(t, 60)})
        if len(shorts) >= 3:
            break
    return shorts


def retention_map(beats) -> str:
    lines, t = [], 0.0
    for i, b in enumerate(beats, 1):
        if b.get("retention"):
            what = b.get("cine_tease") or b.get("text") or b.get("title") or b.get("question") or b.get("caption") or b["say"][:50]
            lines.append(f"{mmss(t)} · beat {i} · {b['retention']} · {re.sub(r'[*]', '', str(what))[:70]}")
        t += b["duration"]
    return "\n".join(lines)


def yaml_dump(obj) -> str:
    return yaml.safe_dump(obj, sort_keys=False, allow_unicode=True, width=1000, default_flow_style=False)


# ---------------------------------------------------------------- main
def import_package(pkg: Path, slug: str, videos: Path, look_name: Optional[str], related: List[str], force: bool,
                   narration_file: Optional[Path] = None, density: bool = True) -> Dict[str, Any]:
    from PIL import Image
    from khordegir.images import new_project

    deck = json.loads((pkg / "deck.json").read_text(encoding="utf-8"))
    slides = deck["slides"]
    script_path, script = read_script(pkg)
    if not script:
        raise SystemExit(f"{pkg}: no script .md found")
    # narration
    narr_src = None
    nf = narration_file or (pkg / "narration.json")
    narr: Optional[List[str]] = None
    if nf and nf.is_file():
        data = json.loads(nf.read_text(encoding="utf-8"))
        narr = data["slides"] if isinstance(data, dict) else data
        narr_src = f"override {nf.name}"
    if narr is None:
        narr = per_slide_script(script, len(slides))
        narr_src = "script (one section per slide)" if narr else None
    note_parts = [clean_note(s.get("notes") or "") for s in slides]
    if narr is None:
        narr = [p[0] for p in note_parts]
        narr_src = "deck speaker notes"
    if len(narr) != len(slides):
        raise SystemExit(f"narration has {len(narr)} entries for {len(slides)} slides")
    narr = [strip_md(clean_note(x)[0]) if "Source" in x else strip_md(x) for x in narr]
    srcs = slide_sources_from_script(script, len(slides)) or [p[1] for p in note_parts]
    # images
    # slide images in any format; one per stem (a .jpg already beside the .png wins)
    by_stem: Dict[str, Path] = {}
    for p in sorted(list(pkg.glob("s*")) + list(pkg.glob("b[0-9][0-9][0-9]-*"))):   # deck pictures + optional per-beat pictures
        if p.is_file() and p.suffix.lower() in IMG_EXTS:
            cur = by_stem.get(p.stem)
            if cur is None or (p.suffix.lower() in (".jpg", ".jpeg") and cur.suffix.lower() not in (".jpg", ".jpeg")):
                by_stem[p.stem] = p
    imgs = [by_stem[k] for k in sorted(by_stem)]
    sizes = {}
    for p in imgs:
        with Image.open(p) as im:
            sizes[jpg_name(p.name)] = im.size
    meta = parse_meta(script, deck)
    look_name = look_name or list(LOOKS)[int(hashlib.md5(slug.encode()).hexdigest(), 16) % len(LOOKS)]
    look = LOOKS[look_name]
    bld = Builder(slug, deck, narr, srcs, look, sizes, related)
    beats = bld.build()
    # visual density (PRINCIPLES #20), on by default: fast-cut opening, an own picture per beat, varied compositions
    needs: List[Dict[str, Any]] = []
    if density:
        from visual_density import densify_beats
        beats, bmap, needs = densify_beats(beats, img_dir=pkg, look=look, chapters=bld.chapters, seed=slug,
                                           paths={jpg_name(p.name): p for p in imgs})
        bld.beats = beats
        bld.slide_beats = [(bmap[a][0], bmap[z][1]) for a, z in bld.slide_beats]
    # missing images referenced by the deck?
    have = {jpg_name(p.name) for p in imgs}
    refs = set()
    for b in beats:
        for k in ("photo", "image", "bg_image"):
            if isinstance(b.get(k), str):
                refs.add(b[k])
        if isinstance(b.get("background"), dict) and b["background"].get("image"):
            refs.add(b["background"]["image"])
        for lst in ("panels", "cards", "videos"):
            for it in b.get(lst) or []:
                if isinstance(it, dict):
                    refs.update(v for k, v in it.items() if k in ("photo", "image") and isinstance(v, str))
    missing = sorted(r for r in refs if r not in have)
    if missing:
        raise SystemExit(f"deck references missing images: {missing}")
    # sources
    all_urls: List[str] = []
    for s in srcs + [meta.get("description_raw", "")] + meta.get("script_sources", []):
        for u in urls_in(s):
            if u not in all_urls:
                all_urls.append(u)
    chap_times = chapters_with_times(beats, bld.chapters)
    total_s = sum(b["duration"] for b in beats)
    description = build_description(meta, chap_times, all_urls)
    shorts = pick_shorts(deck, beats, bld.slide_beats)
    pinned = next((b["say"] for b in reversed(beats) if "?" in b["say"]), "")
    pinned_q = next((x for x in reversed(split_sentences(pinned)) if x.endswith("?")), pinned)
    youtube = {
        "title": meta["title"],
        "alternate_titles": meta["alternate_titles"],
        "ab_test": {"A": meta["title"], "B": meta["alternate_titles"][0] if meta["alternate_titles"] else None},
        "thumbnail": {"file": "img/thumbnail.jpg", "text": meta["thumbnail_text"], "concept": meta["thumbnail_concept"]},
        "hook_15s": meta["hook"] or narr[0],
        "description": description,
        "chapters": [f"{t} {lab}" for t, lab in chap_times],
        "tags": meta["tags"],
        "pinned_comment": pinned_q,
        "shorts": shorts,
        "estimated_runtime": mmss(total_s),
        "narration_words": sum(n_words(b["say"]) for b in beats),
    }
    doc = {
        "title": meta["title"],
        "style": "viral-v1",
        "theme": "english-convey",
        "presenter": "hidden",
        "chapters": bld.chapters,
        "podcast": {"show": "English Convey", "host": "Dariush Khosrowan"},
        "copy": ["mp4", "png", "prompter"],
        "youtube": youtube,
        "sources": all_urls,
        "slides": beats,
    }
    header = (f"# English Convey · {meta['title']} — SOURCE OF TRUTH (edit this file). Style kit: viral-v1 · look: {look_name}.\n"
              f"# {len(beats)} beats from {len(slides)} deck slides · ~{mmss(total_s)} at 150 wpm · narration from {narr_src}.\n"
              f"# Generated by khordegir-studio/tools/import_deck_package.py from {pkg.name}/ (deck.json + {script_path.name if script_path else 'script'}).\n"
              f"# say = teleprompter text, (pause) = deliberate silence. Images are AI illustrations in img/.\n"
              f"# Check: python3 -m khordegir lint .   Review: python3 -m khordegir stills .   Record: python3 -m khordegir live .\n")
    yml = header + yaml_dump(doc)
    # package.md (Master-Prompt answer format, parsed by khordegir.images.parse_package)
    prompts = []
    for s in slides:
        if s.get("image") and s.get("image_prompt"):
            prompts.append((jpg_name(s["image"]), s["image_prompt"]))
        for it in s.get("items") or []:
            if isinstance(it, dict) and it.get("image") and it.get("image_prompt"):
                prompts.append((jpg_name(it["image"]), it["image_prompt"]))
    titles = [meta["title"]] + meta["alternate_titles"]
    pkg_md = "\n".join([
        f"# {meta['title']} — English Convey package (imported from {pkg.name}/)", "",
        "## 1. ANGLE", meta.get("angle") or meta["title"], "",
        "## 2. TITLES", *[f"{i}. {t}" for i, t in enumerate(titles, 1)], "BEST: 1 — the chosen title from the script package; test #2 as the B title.", "",
        "## 3. HOOK", youtube["hook_15s"], "", f"Viewer sees: {meta.get('hook_visual') or 'the cold-open illustration with a slow push-in, then the title card.'}", "",
        "## 4. VIDEO.YAML", "```yaml", yml.rstrip(), "```", "",
        "## 4b. RETENTION MAP", "```retention", retention_map(beats), "```", "",
        "## 5. IMAGES", "```images", *[f"img/{f} | {p}" for f, p in prompts], "```", "",
        "## 6. THUMBNAIL", f"- CONCEPT: {meta['thumbnail_concept']}", f"- TEXT: {meta['thumbnail_text']}", f"- FILE: img/thumbnail.jpg (1280×720, final)",
        "```thumbnail", meta["thumbnail_concept"] or meta["thumbnail_note"], "```", "",
        "## 7. DESCRIPTION", description, "",
        "## 8. TAGS", ", ".join(meta["tags"]), "",
        "## 9. PINNED COMMENT", pinned_q, "",
        "## 10. END SCREEN", f"Last beat = end_screen: \"{re.sub(r'[*]', '', beats[-1].get('question', ''))}\". Point to: "
        + (", ".join(related[:2]) if related else "the latest English Convey video") + " (same channel, same plain-English history format).", "",
        "## 11. SHORTS", *[f"- beats {s['beats'][0]}–{s['beats'][1]} (~{s['seconds']} s) · 9:16 caption: \"{s['hook_caption']}\" · title: {s['title']}" for s in shorts], "",
    ])
    pdir = videos / slug
    if pdir.exists() and force:
        for sub in ("img", "source"):
            shutil.rmtree(pdir / sub, ignore_errors=True)
    res = new_project(slug, pkg_md, videos, overwrite=force)
    pdir = Path(res["dir"])
    # assets
    (pdir / "img").mkdir(exist_ok=True)
    for p in imgs:
        save_jpg(p, pdir / "img" / jpg_name(p.name))
    thumb = next((p for p in sorted(pkg.glob("thumbnail.*")) if p.suffix.lower() in IMG_EXTS), None)
    if thumb:
        save_jpg(thumb, pdir / "img" / "thumbnail.jpg")
        shutil.copy2(pdir / "img" / "thumbnail.jpg", pdir / "thumbnail.jpg")
    for stale in list((pdir / "img").glob("*.png")) + ([pdir / "thumbnail.png"] if (pdir / "thumbnail.png").exists() else []):
        stale.unlink()   # PNG copies from older imports (gitignored, never referenced)
    src_dir = pdir / "source"
    src_dir.mkdir(exist_ok=True)
    for p in list(pkg.glob("*.pptx")) + ([script_path] if script_path else []) + ([nf] if narr_src and narr_src.startswith("override") else []):
        shutil.copy2(p, src_dir / p.name)
    shutil.copy2(pkg / "deck.json", src_dir / "deck.json")
    drop = pdir / "drop"
    if drop.is_dir() and not any(drop.iterdir()):
        drop.rmdir()
    (pdir / "img" / "LICENSES.md").write_text(
        "# Image licences\n\nAll slide images and the thumbnail are AI-generated illustrations made for this English Convey video "
        "(prompts in ../image-prompts.txt). No photographs of real events and no likenesses of real people.\n", encoding="utf-8")
    if density:
        from visual_density import write_needs
        write_needs(pdir, needs, look_name)   # image-needs.txt: beats that still need their own picture
    meta_out = {"slug": slug, "look": look_name, "narration_source": narr_src, "beats": len(beats), "deck_slides": len(slides),
                **youtube, "sources": all_urls}
    (pdir / "metadata.json").write_text(json.dumps(meta_out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"dir": str(pdir), "beats": len(beats), "runtime": mmss(total_s), "look": look_name, "narration": narr_src,
            "image_needs": len(needs)}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("package", help="Deck package folder (deck.json + script .md + thumbnail + s* slide images, any format)")
    ap.add_argument("--slug", required=True, help="Project folder name under videos/")
    ap.add_argument("--videos", default=str(STUDIO / "videos"), help="Projects folder (default khordegir-studio/videos)")
    ap.add_argument("--look", choices=sorted(LOOKS), default=None, help="Visual look (default: picked from the slug)")
    ap.add_argument("--related", action="append", default=[], help="Title of a video to point to on the end screen (max 2)")
    ap.add_argument("--narration", default=None, help="Per-slide narration JSON override")
    ap.add_argument("--force", action="store_true", help="Overwrite an existing project")
    ap.add_argument("--no-density", action="store_true", help="Skip the visual-density pass (PRINCIPLES #20; on by default)")
    a = ap.parse_args(argv)
    res = import_package(Path(a.package).resolve(), a.slug, Path(a.videos).resolve(), a.look, a.related, a.force,
                         Path(a.narration).resolve() if a.narration else None, density=not a.no_density)
    print(f"imported: {res['dir']} · {res['beats']} beats · ~{res['runtime']} · look {res['look']} · narration: {res['narration']}")
    if res.get("image_needs"):
        print(f"visual density: {res['image_needs']} beat(s) still need their own picture — see {res['dir']}/image-needs.txt, "
              f"save them as img/bNNN-*.jpg and run tools/visual_density.py {res['dir']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
