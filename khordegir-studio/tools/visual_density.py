#!/usr/bin/env python3
"""Make a video visually dense (PRINCIPLES #20) — used by import_deck_package.py by default, and runnable on any
existing project:

  python3 khordegir-studio/tools/visual_density.py khordegir-studio/videos/<slug> [--plan]

What it does to video.yaml (deterministic, idempotent):
 1. Opening (first ~60 s, hook through the title / chapter map): beats longer than ~5 s are split at sentence /
    clause boundaries into short beats (<= 11 spoken words), so the picture changes every 2–4 s.
 2. Pictures: every picture-bearing beat gets its own picture. A deck image stays on the beats it was made for as
    long as it is used at most twice and never on two beats in a row (and only once in the opening); every other
    beat uses a fresh per-beat image `img/bNNN-<slug>.jpg` when it exists. Missing fresh images are listed in
    `image-needs.txt` (`img/bNNN-… | prompt seed`) and, until they exist, the least-used deck image that is not on a
    neighbouring beat stands in (lint WARNs until the list is done).
 3. Composition: no `continues` chains (each beat is its own shot with its own camera move); a run of photo beats is
    broken every third beat by a zoom_to_detail (focus on the busiest part of the picture), big_number (when the beat
    says a number), kinetic_text over the picture or image_text, so the screen changes every few seconds.

--plan only prints / writes image-needs.txt after step 1 and does not touch the image assignment.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO))
sys.path.insert(0, str(HERE))

import yaml  # noqa: E402

from khordegir.density import (MAX_USES, OPENING_S, OPENING_SHOT_MAX_S, SHOT_TOLERANCE, beat_images, beat_secs,  # noqa: E402
                               get_primary, primary_key, shot_count)

KEEP_KEYS = ("say", "duration", "act", "chapter_title", "source", "retention", "sfx", "cine_tease", "cine_tease_pos",
             "cine_slam", "cine_freeze", "cine_subscribe", "cine_letterbox")
FAST_TX = ["cut", "whip", "zoom", "glitch", "cut", "mask"]
CONJ = set("and but because so which when where then or while until after before as though".split())
DEFAULT_LOOK = {"visual_look": ["noir-doc"], "font_style": "cinema-impact", "text_position": "lower", "transitions": ["cut", "whip", "mask"],
                "align": "start", "number_color": "accent", "big_preset": "slam-count"}
IMAGE_STYLE = {
    "archive-noir": "cinematic oil painting, dark archive-noir documentary mood, deep shadows with one warm light, muted gold, brown and cold blue",
    "candlelit-essay": "cinematic oil painting, warm candlelit editorial mood, soft golden light, rich reds and deep browns",
    "tomb-cinema": "cinematic digital matte painting, slow exploratory tomb-cinema mood, torch-lit stone, dust in the air, amber and deep teal",
    "gross-history": "bold cinematic illustration, punchy high-contrast colour, dramatic lighting",
}


def _imp():
    import import_deck_package as imp  # the importer's text helpers (fit_text, key_line, find_number, …)
    return imp


# ---------------------------------------------------------------- 1. split the opening into short beats
def _secs_text(text: str) -> float:
    return beat_secs({"say": text})


def _nw(text: str) -> int:
    return len([w for w in text.replace("(pause)", " ").split() if re.search(r"[A-Za-z0-9]", w)])


def split_text(say: str, max_s: float = OPENING_SHOT_MAX_S + SHOT_TOLERANCE, min_words: int = 3) -> List[str]:
    """Split narration at sentence > clause > word boundaries until every piece reads in <= max_s seconds."""
    say = " ".join(say.split())
    if _secs_text(say) <= max_s or _nw(say) < 2 * min_words:
        return [say]
    toks = say.split()
    best: Optional[Tuple[float, int]] = None
    for i in range(1, len(toks)):
        left, right = " ".join(toks[:i]), " ".join(toks[i:])
        if _nw(left) < min_words or _nw(right) < min_words or toks[i] == "(pause)":
            continue
        prev, nxt = toks[i - 1], re.sub(r"\W", "", toks[i].lower())
        if re.search(r"[.!?…][\"'”’)]?$", prev) or prev == "(pause)":
            pen = 0.0
        elif re.search(r"[;:—–]$", prev) or toks[i] in ("—", "–"):
            pen = 0.6
        elif prev.endswith(","):
            pen = 1.0
        elif nxt in CONJ:
            pen = 1.6
        else:
            pen = 3.2 + (1.0 if re.sub(r"\W", "", prev.lower()) in ("a", "an", "the", "of", "to", "in", "on", "at", "for", "with", "and", "or") else 0.0)
        if pen >= 1.6:   # a break without punctuation: never right after a function word or inside "a big | pile"
            lw = [re.sub(r"\W", "", x.lower()) for x in toks[max(0, i - 2):i]]
            if lw[-1] in _imp().DANGLING or (pen >= 3.2 and any(x in ("a", "an", "the") for x in lw)):
                pen += 2.5
        if pen > 0 and prev[:1].isupper() and toks[i][:1].isupper():
            pen += 3.0      # never split a proper name ("Massachusetts Bay | Colony")
        score = 0.25 * max(_secs_text(left), _secs_text(right)) + pen   # clean breaks first; long halves split again
        if best is None or score < best[0]:
            best = (score, i)
    if best is None:
        return [say]
    i = best[1]
    return split_text(" ".join(toks[:i]), max_s, min_words) + split_text(" ".join(toks[i:]), max_s, min_words)


def _anchor_words(b: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for k, v in b.items():
        if (k.endswith("_at") or k == "at") and isinstance(v, str):
            out.append(v)
    for w in b.get("reveal_words") or []:
        out.append(str(w))
    for lk in ("items", "panels", "cards"):
        for it in b.get(lk) or []:
            if isinstance(it, dict) and isinstance(it.get("at"), str):
                out.append(it["at"])
    return [w for w in out if w]


def _device_words(b: Dict[str, Any]) -> Dict[str, str]:
    out = {}
    sl = b.get("cine_slam")
    if sl:
        x = sl[0] if isinstance(sl, list) else sl
        out["cine_slam"] = x.get("word") if isinstance(x, dict) else str(x)
    for k in ("cine_freeze", "cine_subscribe"):
        v = b.get(k)
        if v:
            out[k] = v.get("word") if isinstance(v, dict) else str(v)
    if b.get("cine_tease"):
        out["cine_tease"] = str(b["cine_tease"])
    return out


def _phrase_in(phrase: str, text: str) -> bool:
    imp = _imp()
    a = " ".join(imp.norm(phrase))
    return bool(a) and a in " ".join(imp.norm(text))


def split_opening(slides: List[Dict[str, Any]], window: float = OPENING_S) -> Tuple[List[Dict[str, Any]], List[Tuple[int, int]]]:
    """Split every beat that starts inside the opening and lasts > ~5 s. Returns the new list and old index -> (first, last) new index."""
    imp = _imp()
    out: List[Dict[str, Any]] = []
    mapping: List[Tuple[int, int]] = []
    t = 0.0
    for b in slides:
        first = len(out)
        if t < window and beat_secs(b) / shot_count(b) > OPENING_SHOT_MAX_S + SHOT_TOLERANCE and b.get("template") != "end_screen":
            chunks = split_text(str(b.get("say") or ""))
        else:
            chunks = [str(b.get("say") or "")]
        if len(chunks) == 1:
            out.append(b)
        else:
            tpl = b.get("template")
            anchors = _anchor_words(b)
            if tpl in ("viral_podcast", "chapter_map", "chapter_card") or not anchors:   # a map stays where the hook ends
                home = 0
            else:
                scores = [sum(1 for w in anchors if imp.in_say(w, c)) for c in chunks]
                home = max(range(len(chunks)), key=lambda j: (scores[j], -j))
            devices = _device_words(b)
            for j, c in enumerate(chunks):
                if j == home:
                    nb = dict(b)
                    for k in list(nb):
                        if (k.endswith("_at") or k == "at") and isinstance(nb[k], str) and not imp.in_say(nb[k], c):
                            nb.pop(k)
                    if nb.get("reveal_words"):
                        nb["reveal_words"] = [w for w in nb["reveal_words"] if imp.in_say(str(w), c)] or nb.pop("reveal_words")
                        if not nb.get("reveal_words"):
                            nb.pop("reveal_words", None)
                    for lk in ("items", "panels", "cards"):
                        for it in nb.get(lk) or []:
                            if isinstance(it, dict) and isinstance(it.get("at"), str) and not imp.in_say(it["at"], c):
                                it.pop("at")
                else:
                    nb = {"template": "viral_podcast", "photo": None, "font_style": b.get("font_style") or "cinema-impact", "motion": "static",
                          "act": b.get("act"), "chapter_title": b.get("chapter_title")}
                    if b.get("source"):
                        nb["source"] = b["source"]
                    nb.pop("photo")
                nb.pop("continues", None)
                for k, w in devices.items():
                    here = _phrase_in(w, c) if k == "cine_tease" else imp.in_say(w, c)
                    if here and k not in nb:
                        nb[k] = b[k]
                        if k == "cine_tease" and b.get("cine_tease_pos"):
                            nb["cine_tease_pos"] = b["cine_tease_pos"]
                    elif not here and k in nb:
                        nb.pop(k)
                        if k == "cine_tease":
                            nb.pop("cine_tease_pos", None)
                if j != home:
                    for k in ("retention", "sfx", "cine_letterbox"):
                        nb.pop(k, None)
                nb["say"] = c
                nb["duration"] = imp.beat_seconds(c)
                out.append(nb)
        mapping.append((first, len(out) - 1))
        t += sum(beat_secs(x) for x in out[first:])
    return out, mapping


# ---------------------------------------------------------------- 2. pictures
def _slug_words(say: str, n: int = 3) -> str:
    imp = _imp()
    toks = [w for w in imp.norm(say) if len(w) >= 4 and w not in imp.STOP and w.isalpha()]
    seen: List[str] = []
    for w in toks:
        if w not in seen:
            seen.append(w)
        if len(seen) >= n:
            break
    return "-".join(seen) or "scene"


def fresh_name(i: int, say: str) -> str:
    return f"b{i + 1:03d}-{_slug_words(say)}.jpg"


def _wants_picture(b: Dict[str, Any]) -> Optional[str]:
    """The key that should hold this beat's picture (None for pure typography / maps / montages)."""
    k = primary_key(b)
    if k:
        return k
    tpl = b.get("template")
    if tpl == "viral_podcast":
        return "photo"
    if tpl == "kinetic_text":
        return "bg_image"
    return None


def _set_primary(b: Dict[str, Any], key: str, name: str) -> None:
    if key == "background.image":
        b["background"]["image"] = name
    else:
        b[key] = name
    for c in b.get("cards") or []:   # three_cards: the cards show the beat's own picture
        if isinstance(c, dict) and c.get("image"):
            c["image"] = name


def assign_images(slides: List[Dict[str, Any]], img_dir: Path, opening_n: int, count_standins: bool = True,
                  names: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """Give every picture-bearing beat its own picture. Returns the needs list [{beat, file, say}] of fresh pictures
    that do not exist yet (a deck picture stands in for them meanwhile)."""
    existing = set(names) if names is not None else ({p.name for p in img_dir.glob("*.jpg")} if img_dir.is_dir() else set())
    by_beat: Dict[int, str] = {}
    for n in existing:
        m = re.match(r"^b(\d{3})-", n)
        if m:
            by_beat.setdefault(int(m.group(1)) - 1, n)
    fresh_set = set(by_beat.values())
    originals = sorted(n for n in existing if n not in fresh_set and n != "thumbnail.jpg")
    keys = [_wants_picture(b) for b in slides]
    cur = [get_primary(b) for b in slides]
    # pictures fixed by panels / split layouts (not the beat's own picture) count as uses first
    fixed = []
    for b, c in zip(slides, cur):
        s = beat_images(b)
        if c:
            s.discard(c)
        fixed.append(s)
    uses: Dict[str, int] = {}
    for s in fixed:
        for n in s:
            uses[n] = uses.get(n, 0) + 1
    budget: Dict[str, int] = dict(uses)
    chosen: List[Optional[str]] = [None] * len(slides)
    needs: List[Dict[str, Any]] = []

    def neighbours(i: int) -> set:
        s = set(fixed[i - 1]) if i > 0 else set()
        if i > 0 and chosen[i - 1]:
            s.add(chosen[i - 1])
        if i + 1 < len(slides):
            s |= fixed[i + 1]
        return s

    opening_used: set = set()
    for i, b in enumerate(slides):
        key = keys[i]
        if not key:
            continue
        near = neighbours(i)
        c = cur[i]
        in_open = i < opening_n
        # a deck picture keeps its own beats while its budget lasts (stand-ins for missing pictures don't spend it)
        ok_orig = (c and c in existing and c not in fresh_set and budget.get(c, 0) < MAX_USES and c not in near
                   and not (in_open and (budget.get(c, 0) > 0 or c in opening_used)))
        if i in by_beat:                       # a fresh picture made for this very beat always wins
            pick = by_beat[i]
        elif ok_orig:
            pick = c
        else:
            pick = None
            needs.append({"beat": i + 1, "file": fresh_name(i, str(b.get("say") or "")), "say": str(b.get("say") or ""),
                          "chapter": b.get("chapter_title") or "", "stand_in": c})
            # stand-in until the fresh picture exists: least-used deck picture that is not next door
            upcoming = {x for x in cur[i + 1:i + 4] if x}   # never block a picture's own beats coming up next
            pool = [n for n in originals if n not in near and n not in upcoming and not (in_open and (uses.get(n, 0) > 0 or n in opening_used))]
            pool = pool or [n for n in originals if n not in near] or originals or ([c] if c else [])
            if pool:
                home = c if c in pool else None
                pick = home if home and uses.get(home, 0) < MAX_USES else min(pool, key=lambda n: (uses.get(n, 0), n != c, n))
        if pick and not count_standins and pick != by_beat.get(i) and not ok_orig:
            _set_primary(b, key if key != "background.image" or b.get("background") else "photo", pick)
            continue
        if pick:
            chosen[i] = pick
            uses[pick] = uses.get(pick, 0) + 1
            if pick == by_beat.get(i) or ok_orig:
                budget[pick] = budget.get(pick, 0) + 1
            if in_open:
                opening_used.add(pick)
            _set_primary(b, key if key != "background.image" or b.get("background") else "photo", pick)
    return needs


# ---------------------------------------------------------------- 3. composition: camera moves + template mix
def _focus(img_path: Path, rng: random.Random) -> Dict[str, int]:
    """Focus point on the busiest (most detailed) part of the picture, kept inside the safe area."""
    try:
        from PIL import Image, ImageFilter
        with Image.open(img_path) as im:
            g = im.convert("L").resize((64, 36))
        e = g.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.BoxBlur(3))
        px = e.load()
        best, bx, by = -1, 32, 18
        for y in range(9, 27):
            for x in range(13, 51):
                v = px[x, y]
                if v > best:
                    best, bx, by = v, x, y
        return {"x": round(bx / 64 * 100), "y": round(by / 36 * 100)}
    except Exception:
        return {"x": rng.choice([38, 50, 62]), "y": rng.choice([40, 50, 58])}


def _shot(rng: random.Random, fast: bool) -> Dict[str, Any]:
    x0, y0 = rng.randint(38, 62), rng.randint(38, 60)
    if fast:
        z0, z1 = rng.choice([(1.0, 1.4), (1.45, 1.05), (1.1, 1.5), (1.5, 1.15)])
        dx, dy = rng.choice([-10, -7, 7, 10]), rng.choice([-5, 0, 5])
    else:
        z0, z1 = rng.choice([(1.0, 1.2), (1.25, 1.0), (1.05, 1.3), (1.3, 1.1), (1.0, 1.15)])
        dx, dy = rng.choice([-8, -5, 5, 8]), rng.choice([-4, 0, 4])
    return {"from": {"x": x0, "y": y0, "z": z0}, "to": {"x": max(20, min(80, x0 + dx)), "y": max(25, min(75, y0 + dy)), "z": z1}}


def vary(slides: List[Dict[str, Any]], look: Dict[str, Any], chapters: List[Dict[str, Any]], img_dir: Path, seed: str,
         opening_n: int, paths: Optional[Dict[str, Path]] = None) -> None:
    imp = _imp()
    rng = random.Random(int(hashlib.md5(seed.encode()).hexdigest()[:8], 16))
    vls = look.get("visual_look") or ["noir-doc"]
    txs = look.get("transitions") or ["cut"]
    vi = ti = rot = 0
    last_big = -99
    prev_comp, run = None, 0
    short = {i + 1: (c.get("short") or c.get("title") or "") for i, c in enumerate(chapters)}
    for i, b in enumerate(slides):
        tpl = b.get("template")
        fast = i < opening_n
        if tpl == "viral_podcast":
            b.pop("continues", None)
            b["motion"] = "static"
            b["shot"] = _shot(rng, fast)
            b["visual_look"] = vls[vi % len(vls)]
            vi += 1
            if fast:
                b["cine_transition"] = FAST_TX[i % len(FAST_TX)]
            elif i > 0:
                b["cine_transition"] = txs[ti % len(txs)]
                ti += 1
        elif fast and i > 0 and not b.get("cine_transition") and tpl not in ("chapter_map",):
            b["cine_transition"] = FAST_TX[i % len(FAST_TX)]
        if tpl == "kinetic_text" and b.get("bg_image") and not b.get("image"):
            b["image"] = b["bg_image"]   # the picture also as a clear framed photo beside the line, not only a dimmed backdrop
        if tpl == "big_number":
            b = slides[i] = _repair_number(b, look, short.get(int(b.get("act") or 1), ""), imp)
        comp = f"{b.get('template')}:{b.get('mode') or b.get('phase') or ''}"
        run = run + 1 if comp == prev_comp else 1
        if b.get("template") == "viral_podcast" and run >= 3 and b.get("photo"):
            nb = _convert(b, rot, i - last_big >= 5, look, short.get(int(b.get("act") or 1), ""), img_dir, rng, imp, paths)
            if nb.get("template") == "big_number":
                last_big = i
            else:
                rot += 1
            slides[i] = nb
            b = nb
            comp = f"{b.get('template')}:"
            run = 1
        prev_comp = comp


def _repair_number(b: Dict[str, Any], look: Dict[str, Any], chapter_short: str, imp) -> Dict[str, Any]:
    """A big_number whose number is a day of the month ("December 25" -> a big "25") or not the beat's best number:
    use the year the beat says, else make the beat a kinetic_text line."""
    say = str(b.get("say") or "")
    raw = str(b.get("number") or "").replace(",", "")
    best = imp.find_number(say)
    day = bool(re.search(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+" + re.escape(raw) + r"\b", say))
    decade = bool(best and best["value"] == raw and best["unit"] == "s" and not b.get("suffix"))
    if not day and not decade:
        return b
    if best and best["year"]:
        nb = dict(b)
        nb["number"] = best["value"]
        nb["from"] = int(best["value"]) - 40
        if best["unit"] == "s":
            nb["suffix"] = "s"
        return nb
    keep = {k: b[k] for k in KEEP_KEYS + ("cine_transition",) if k in b}
    line = _clause(imp.key_line(say, whole_only=True), say)
    if line:
        nb = {"template": "kinetic_text", "text": imp.star(line), "align": look.get("align", "start"), "bg_image": b.get("image"), "image": b.get("image")}
        if chapter_short:
            nb["eyebrow"] = imp.fit_text(chapter_short, "kinetic.eyebrow").upper()
    else:   # no clean line: let the picture speak (a slow zoom into it)
        nb = {"template": "zoom_to_detail", "image": b.get("image"), "focus": {"x": 50, "y": 45}, "zoom": 1.6, "radius": 170, "shape": "circle"}
        if chapter_short:
            nb["eyebrow"] = chapter_short
    nb.update(keep)
    nb.get("sfx") and [x.pop("word", None) for x in nb["sfx"] if isinstance(x, dict) and x.get("word") and not imp.in_say(str(x["word"]), say)]
    return nb


def _clause(line: str, say: str) -> str:
    """The line only if it ends where the narration has a break (. , ; : ? ! — or the end): never "and grew" cut mid-clause."""
    t = (line or "").replace("*", "").rstrip(",;:— ").strip()
    if not t:
        return ""
    flat = " ".join(say.replace("(pause)", " ").split())
    k = flat.find(t)
    if k < 0:
        return ""
    nxt = flat[k + len(t):k + len(t) + 1]
    if nxt == "," and "," in t:
        return ""   # "That list is, quite literally" | , a list of …: an aside, not a clause
    return t if (nxt == "" or nxt in ".,;:?!—–)'\"”’") else ""


def _convert(b: Dict[str, Any], rot: int, big_ok: bool, look: Dict[str, Any], chapter_short: str, img_dir: Path,
             rng: random.Random, imp, paths: Optional[Dict[str, Path]] = None) -> Dict[str, Any]:
    say = str(b.get("say") or "")
    img = b.get("photo")
    keep = {k: b[k] for k in KEEP_KEYS if k in b}
    eyebrow = imp.fit_text(chapter_short or "", "kinetic.eyebrow").upper() if chapter_short else ""
    num = imp.find_number(say)   # a year first; never a day of the month
    tx = b.get("cine_transition")
    if num and big_ok:
        cap = _clause(imp.key_line(say, "big.caption", whole_only=True), say)
        nb = {"template": "big_number", "number": num["value"], "color": look.get("number_color", "accent"),
              "eyebrow": imp.fit_text(chapter_short or "", "big.eyebrow").upper() if chapter_short else None,
              "caption": imp.star(cap), "image": img, "motion": "zoom-out", "preset": look.get("big_preset", "slam-count")}
        if nb["eyebrow"] is None:
            nb.pop("eyebrow")
        if not cap:
            nb.pop("caption")
        if num["year"]:
            nb["from"] = int(num["value"]) - 40
        if num["unit"]:
            nb["suffix"] = (" " if num["unit"][0].isalpha() and num["unit"] not in ("m", "m²", "s") else "") + num["unit"]
        if num["prefix"]:
            nb["prefix"] = num["prefix"]
        nb.pop("cine_slam", None) if keep.get("cine_slam") else None
        keep.pop("cine_slam", None)
    else:
        # on-screen lines are whole sentences / clean clauses of the narration, never a cut-off fragment
        clean = lambda x: _clause(x, say)
        z_label = clean(imp.key_line(say, "zoom.label", whole_only=True))
        z_cap = "" if z_label else clean(imp.key_line(say, "zoom.caption", whole_only=True))
        k_line = b.get("text") or clean(imp.key_line(say, whole_only=True))
        t_line = clean(imp.key_line(say, "title.title", whole_only=True))
        ok = {"zoom_to_detail": True, "kinetic_text": bool(k_line), "image_text": bool(t_line)}
        order = ("zoom_to_detail", "kinetic_text", "image_text")
        kind = next(k for k in order[rot % 3:] + order[:rot % 3] if ok[k])
        if kind == "zoom_to_detail":
            nb = {"template": "zoom_to_detail", "image": img, "focus": _focus((paths or {}).get(str(img), img_dir / str(img)), rng),
                  "zoom": rng.choice([1.6, 1.7, 1.8, 1.9]), "radius": rng.choice([150, 160, 180]), "shape": rng.choice(["circle", "box"]),
                  "label_side": rng.choice(["left", "right"])}
            if z_label:
                nb["label"] = imp.star(z_label)
            elif z_cap:
                nb["caption"] = imp.star(z_cap)
            if eyebrow:
                nb["eyebrow"] = chapter_short
            at = imp.keyword(say)
            if at and imp.in_say(at, say) and (z_label or z_cap):
                nb["at"] = at
        elif kind == "kinetic_text":
            nb = {"template": "kinetic_text", "text": k_line if "*" in k_line else imp.star(k_line), "align": look.get("align", "start"), "bg_image": img, "image": img}
            if eyebrow:
                nb["eyebrow"] = eyebrow
        else:
            nb = {"template": "image_text", "image": img, "title": imp.star(t_line),
                  "preset": rng.choice(["editorial-split", "card-float", "frame-mask", "cinema-wide"]), "motion": rng.choice(["zoom-out", "pan-left", "pan-right"])}
            if eyebrow:
                nb["eyebrow"] = eyebrow
    if tx:
        nb["cine_transition"] = tx
    nb.update(keep)
    return nb


# ---------------------------------------------------------------- whole-project pass
def prompt_seed(look_name: str, say: str) -> str:
    style = IMAGE_STYLE.get(look_name, IMAGE_STYLE["archive-noir"])
    return (f"{style}, 16:9 landscape; a symbolic or reconstructed scene for this narration: \"{say.replace('(pause)', '').strip()}\"; "
            f"subject off-centre with quiet space for captions; no text, no logos, no real people's likenesses, no recognizable faces")


def densify_beats(beats: List[Dict[str, Any]], *, img_dir: Path, look: Dict[str, Any], chapters: List[Dict[str, Any]], seed: str,
                  plan_only: bool = False, paths: Optional[Dict[str, Path]] = None
                  ) -> Tuple[List[Dict[str, Any]], List[Tuple[int, int]], List[Dict[str, Any]]]:
    """The whole pass on a beat list. paths: picture name -> file, when the pictures are not in img_dir yet (importer)."""
    from khordegir.density import opening_end
    names = sorted(paths) if paths is not None else None
    beats, mapping = split_opening(beats)
    k = opening_end(beats)
    if plan_only:
        work = json.loads(json.dumps(beats))
        needs = assign_images(work, img_dir, k, count_standins=False, names=names)
        return beats, mapping, needs
    needs = assign_images(beats, img_dir, k, names=names)
    vary(beats, look, chapters, img_dir, seed, k, paths=paths)
    return beats, mapping, needs


def write_needs(pdir: Path, needs: List[Dict[str, Any]], look_name: str) -> Path:
    p = pdir / "image-needs.txt"
    if not needs:
        if p.exists():
            p.unlink()
        return p
    lines = ["# Beats that still need their own picture (PRINCIPLES #20: a fresh picture on nearly every beat).",
             "# Make each image (16:9, JPG) and save it as the file named; then re-run tools/visual_density.py on this project.",
             "# One line per beat: img/<file> | prompt seed (rewrite it into a proper prompt in the look of image-prompts.txt)"]
    lines += [f"img/{n['file']} | {prompt_seed(look_name, n['say'])}" for n in needs]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def _look_of(pdir: Path, text: str) -> str:
    m = re.search(r"look:\s*([a-z-]+)", text.split("\n", 1)[0])
    if m:
        return m.group(1)
    try:
        return json.loads((pdir / "metadata.json").read_text(encoding="utf-8")).get("look") or "archive-noir"
    except Exception:
        return "archive-noir"


def densify_project(pdir: Path, plan_only: bool = False) -> Dict[str, Any]:
    imp = _imp()
    yp = pdir / "video.yaml"
    text = yp.read_text(encoding="utf-8")
    header = "".join(l + "\n" for l in text.splitlines() if l.startswith("#")) if text.startswith("#") else ""
    header_lines = []
    for l in text.splitlines():
        if not l.startswith("#"):
            break
        header_lines.append(l)
    doc = yaml.safe_load(text)
    look_name = _look_of(pdir, text)
    look = imp.LOOKS.get(look_name, DEFAULT_LOOK)
    beats = doc["slides"]
    beats, mapping, needs = densify_beats(beats, img_dir=pdir / "img", look=look, chapters=doc.get("chapters") or [], seed=pdir.name,
                                          plan_only=plan_only)
    write_needs(pdir, needs, look_name)
    if plan_only:
        return {"beats": len(beats), "needs": needs}
    doc["slides"] = beats
    yt = doc.get("youtube") or {}
    for s in yt.get("shorts") or []:
        a, z = s["beats"]
        if 1 <= a <= len(mapping) and 1 <= z <= len(mapping):
            s["beats"] = [mapping[a - 1][0] + 1, mapping[z - 1][1] + 1]
    total = sum(float(b.get("duration") or 0) for b in beats)
    if yt:
        yt["estimated_runtime"] = imp.mmss(total)
        # chapter times
        t, starts, seen = 0.0, [], set()
        for b in beats:
            if b.get("act") not in seen:
                seen.add(b.get("act"))
                starts.append(imp.mmss(t))
            t += float(b.get("duration") or 0)
        if isinstance(yt.get("chapters"), list) and len(yt["chapters"]) == len(starts):
            new = [f"{st} {c.split(' ', 1)[1]}" for st, c in zip(starts, yt["chapters"])]
            desc = yt.get("description") or ""
            for old, nw in zip(yt["chapters"], new):
                desc = desc.replace(old, nw)
            yt["chapters"], yt["description"] = new, desc
    if header_lines:
        header_lines = [re.sub(r"^# \d+ beats", f"# {len(beats)} beats", l) for l in header_lines]
        header_lines = [re.sub(r"~\d+:\d\d at 150 wpm", f"~{imp.mmss(total)} at 150 wpm", l) for l in header_lines]
        if not any("visual_density" in l for l in header_lines):
            header_lines.insert(2, "# Visual density (PRINCIPLES #20): own picture per beat, fast-cut opening — khordegir-studio/tools/visual_density.py.")
    out = ("\n".join(header_lines) + "\n" if header_lines else "") + imp.yaml_dump(doc)
    yp.write_text(out, encoding="utf-8")
    # side files that carry beat numbers
    (pdir / "retention-map.txt").write_text(imp.retention_map(beats) + "\n", encoding="utf-8")
    pk = pdir / "package.md"
    if pk.is_file():
        s = pk.read_text(encoding="utf-8")
        s = re.sub(r"(## 4\. VIDEO\.YAML\n```yaml\n).*?(\n```)", lambda m: m.group(1) + out.rstrip() + m.group(2), s, count=1, flags=re.S)
        s = re.sub(r"(```retention\n).*?(\n```)", lambda m: m.group(1) + imp.retention_map(beats) + m.group(2), s, count=1, flags=re.S)
        pk.write_text(s, encoding="utf-8")
    mp = pdir / "metadata.json"
    if mp.is_file():
        try:
            meta = json.loads(mp.read_text(encoding="utf-8"))
            meta["beats"] = len(beats)
            for k in ("shorts", "estimated_runtime", "chapters", "description"):
                if k in yt:
                    meta[k] = yt[k]
            mp.write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        except Exception:
            pass
    return {"beats": len(beats), "needs": needs, "images": len({n for b in beats for n in beat_images(b)})}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", nargs="+", help="Project folder(s) with video.yaml")
    ap.add_argument("--plan", action="store_true", help="Only list the beats that need a fresh picture (image-needs.txt)")
    a = ap.parse_args(argv)
    for p in a.project:
        r = densify_project(Path(p).resolve(), plan_only=a.plan)
        print(f"{Path(p).name}: {r['beats']} beats · {len(r['needs'])} beat(s) still need their own picture"
              + (f" · {r['images']} distinct pictures" if 'images' in r else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
