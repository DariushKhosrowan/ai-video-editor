"""Every beat shows a picture, and circles sit only on real evidence (PRINCIPLES #20 addendum and #22, 2026-12-17).

Shared by the project loader (project.py: fills the pictures the stage draws) and lint (lint.py: the WARNs), so
what lint promises is exactly what the stage renders.

* ``plan_image_fallbacks`` — a text-card beat (kinetic words, question hook, true/false, timeline, checklist,
  subscribe nudge, end screen, re-hook, chapter cards, …) with no picture of its own borrows one instead of rendering
  an empty dark card: its chapter's picture, else the nearest earlier picture that is not on a neighbouring beat
  (never the picture of beat N-1 or N+1, and a picture already used twice only as a last resort).
* ``fill_chapter_map_tiles`` — a chapter_map tile with no ``image`` takes the matching deck chapter's picture
  (same title words → "PART n" → position, skipping a leading hook chapter).
* ``image_issues`` — the lint side: "beat N renders without a visible image", a backdrop dimmed past ~0.55, an
  overview chapter_map tile without a picture, and circle / highlight beats that are not on a real, logged,
  sourced document or photo.

Themes flagged ``legacyLook`` (english-convey: the videos already published) keep their old look: no fallback, no
dim cap, no new WARNs.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

LEGACY_THEMES = {"english-convey"}

# text-card templates whose `image` is a backdrop: without one they render as a flat dark card
FALLBACK_TEMPLATES = {
    "kinetic_words", "kinetic_text", "question_hook", "true_false", "timeline_track", "checklist_reveal",
    "subscribe_nudge", "end_screen", "rehook_card", "chapter_map", "chapter_title", "chapter_card", "but_wait",
    "stat_counter", "vote_tally", "stamp_sequence", "big_text", "define_term", "number_grid",
}
# the picture every one of these templates reads (a list field counts when any item has a picture)
IMAGE_KEYS = ("image", "photo", "bg_image", "a_image", "b_image", "map")
LIST_KEYS = ("panels", "shots", "events", "items", "cards", "videos", "chapters")
# plate dim each VK template uses when the slide sets none (before the 0.55 cap of VK.backdrop)
DIM_MAX = 0.55
DARK_LIMIT = 0.6

# circle / ring / highlight on a picture: the picture must be a REAL document / article / photo (#22)
CIRCLE_DOC_TEMPLATES = {"zoom_to_detail", "callout", "photo_callout", "annotated_image", "doc_highlight",
                        "passage_highlight", "quote_highlight", "article_zoom", "evidence_doc", "docu_evidence",
                        "corkboard_evidence", "evidence_split"}
# a round ring around a person's portrait: the portrait must be the real person
PORTRAIT_RING_TEMPLATES = {"quote_cinematic", "name_tag"}


def is_legacy(doc: Dict[str, Any]) -> bool:
    return str((doc or {}).get("theme") or "") in LEGACY_THEMES


def slide_image(s: Dict[str, Any]) -> Optional[str]:
    """The picture a slide shows on its own (first one found), or None."""
    for k in IMAGE_KEYS:
        v = s.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    bg = s.get("background")
    if isinstance(bg, dict) and isinstance(bg.get("image"), str) and bg["image"].strip():
        return bg["image"].strip()
    for lk in LIST_KEYS:
        items = s.get(lk)
        if isinstance(items, list):
            for it in items:
                if isinstance(it, dict):
                    for k in ("image", "photo"):
                        if isinstance(it.get(k), str) and it[k].strip():
                            return it[k].strip()
    return None


def _all_images(s: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for k in IMAGE_KEYS:
        v = s.get(k)
        if isinstance(v, str) and v.strip():
            out.append(v.strip())
    for lk in LIST_KEYS:
        items = s.get(lk)
        if isinstance(items, list):
            for it in items:
                if isinstance(it, dict):
                    for k in ("image", "photo"):
                        if isinstance(it.get(k), str) and it[k].strip():
                            out.append(it[k].strip())
    return out


def _norm(name: Optional[str]) -> str:
    return Path(str(name or "")).name.lower()


def deck_chapters(doc: Dict[str, Any], slides: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    ch = doc.get("chapters") if isinstance(doc.get("chapters"), list) else None
    if ch:
        return [dict(c) if isinstance(c, dict) else {"title": str(c)} for c in ch]
    order: List[str] = []
    for s in slides:
        ct = str(s.get("chapter_title") or "").strip()
        if ct and ct not in order:
            order.append(ct)
    return [{"title": t} for t in order]


def _chapter_order(slides: List[Dict[str, Any]]) -> List[str]:
    order: List[str] = []
    for s in slides:
        ct = str(s.get("chapter_title") or "").strip()
        if ct and ct not in order:
            order.append(ct)
    return order


def plan_image_fallbacks(doc: Dict[str, Any], slides: List[Dict[str, Any]]) -> Dict[int, str]:
    """{0-based slide index: picture} for the text-card beats that have no picture of their own."""
    if is_legacy(doc) or doc.get("image_fallback") is False:
        return {}
    chaps = deck_chapters(doc, slides)
    order = _chapter_order(slides)
    own = [slide_image(s) if isinstance(s, dict) else None for s in slides]
    uses: Dict[str, int] = {}
    for s in slides:
        if isinstance(s, dict):
            for im in set(_norm(x) for x in _all_images(s)):
                uses[im] = uses.get(im, 0) + 1
    shown = list(own)  # what each beat shows, fallbacks included
    out: Dict[int, str] = {}
    for i, s in enumerate(slides):
        if not isinstance(s, dict) or own[i] or s.get("image_fallback") is False:
            continue
        if str(s.get("template") or "") not in FALLBACK_TEMPLATES:
            continue
        cands: List[str] = []
        ct = str(s.get("chapter_title") or "").strip()
        ci = order.index(ct) if ct in order else -1
        if 0 <= ci < len(chaps) and isinstance(chaps[ci].get("image"), str):
            cands.append(chaps[ci]["image"])
        for j in list(range(i - 2, -1, -1)) + list(range(i + 2, len(slides))):
            if own[j] and str(slides[j].get("template")) not in PORTRAIT_RING_TEMPLATES:
                cands.append(own[j])
        neighbours = {_norm(shown[j]) for j in (i - 1, i + 1) if 0 <= j < len(shown) and shown[j]}
        pick = next((c for c in cands if _norm(c) not in neighbours and uses.get(_norm(c), 0) < 2), None)
        if pick is None:
            pick = next((c for c in cands if _norm(c) not in neighbours), None)
        if pick:
            out[i] = pick
            shown[i] = pick
            uses[_norm(pick)] = uses.get(_norm(pick), 0) + 1
    return out


_PART = re.compile(r"^(part|chapter|force)\s*\d+\s*[·:—-]\s*", re.I)
_STOP = {"the", "and", "how", "what", "who", "a", "of", "to"}


def _words(x: Any) -> List[str]:
    t = _PART.sub("", str(x or "").lower())
    return [w for w in re.split(r"[^a-z0-9\u0600-\u06ff]+", t) if len(w) > 2 and w not in _STOP]


def match_chapter(tile: Dict[str, Any], i: int, n_tiles: int, deck: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    tw = _words(tile.get("title") or tile.get("short"))
    if tw:
        for d in deck:
            dw = _words(d.get("title")) + _words(d.get("short"))
            if sum(1 for w in tw if w in dw) / len(tw) >= 0.5:
                return d
    rx = re.compile(rf"^(part|chapter)\s*{i + 1}\b", re.I)
    for d in deck:
        if rx.match(str(d.get("title") or "")):
            return d
    k = i + max(0, len(deck) - n_tiles)
    return deck[k] if 0 <= k < len(deck) else None


def fill_chapter_map_tiles(doc: Dict[str, Any], slides: List[Dict[str, Any]]) -> Dict[Tuple[int, int], str]:
    """{(slide index, tile index): picture} for chapter_map tiles without an image."""
    deck = deck_chapters(doc, slides)
    out: Dict[Tuple[int, int], str] = {}
    for i, s in enumerate(slides):
        if not isinstance(s, dict) or s.get("template") != "chapter_map" or not isinstance(s.get("chapters"), list):
            continue
        tiles = s["chapters"]
        for k, t in enumerate(tiles):
            t = t if isinstance(t, dict) else {"title": str(t)}
            if t.get("image"):
                continue
            hit = match_chapter(t, k, len(tiles), deck)
            if hit and isinstance(hit.get("image"), str):
                out[(i, k)] = hit["image"]
    return out


# ------------------------------------------------------------------ LICENSES.md: real or AI?
def license_kinds(vdir: Path) -> Tuple[Dict[str, str], bool]:
    """({file name: "real" | "ai"}, all_ai_by_default) from img/LICENSES.md (tables / lists under headings)."""
    p = Path(vdir) / "img" / "LICENSES.md"
    kinds: Dict[str, str] = {}
    if not p.is_file():
        return kinds, False
    text = p.read_text(encoding="utf-8", errors="replace")
    all_ai = bool(re.search(r"all slide images[^.\n]*AI[- ]generated", text, re.I))
    default = "ai" if all_ai else "real"
    section = default
    fname = re.compile(r"[\w.\-]+\.(?:jpe?g|png|webp|gif|avif)", re.I)
    for line in text.splitlines():
        if line.startswith("#"):
            h = line.lower()
            section = "ai" if re.search(r"\bai\b|illustration|generated|symbolic", h) else ("real" if re.search(r"real|photo|archiv|public domain", h) else default)
            continue
        if not fname.search(line):  # a description line under a heading says what the list below is
            if re.search(r"ai[- ]generated|ai illustrations?", line, re.I):
                section = "ai"
            elif re.search(r"public domain|creative commons|real photo", line, re.I) and not re.search(r"ai[- ]generated", line, re.I):
                section = "real"
            continue
        for m in re.finditer(r"([\w.\-]+\.(?:jpe?g|png|webp|gif|avif))", line, re.I):
            name = m.group(1).lower()
            row_ai = bool(re.search(r"ai[- ]generated|\bai illustration|\bai\b \(|midjourney|dall|imagen|stable diffusion", line, re.I))
            row_real = bool(re.search(r"public domain|\bcc[ -]by|cc0|wikimedia|library of congress|national archives|\bnara\b|\bloc\b", line, re.I))
            kind = "ai" if (row_ai and not row_real) else ("real" if row_real else section)
            kinds.setdefault(name, kind)
    return kinds, all_ai


def _template_default_dim(pkg: Path, tpl: str) -> Optional[float]:
    p = pkg / "templates" / tpl / "template.js"
    if not p.is_file():
        return None
    m = re.search(r"VK\.backdrop\(X,\s*s\.image[^)]*?dim:\s*([0-9.]+)", p.read_text(encoding="utf-8", errors="replace"))
    return float(m.group(1)) if m else None


def image_issues(vdir: Path, doc: Dict[str, Any], slides: List[Dict[str, Any]], pkg: Path) -> List[Tuple[int, str, str]]:
    out: List[Tuple[int, str, str]] = []
    legacy = is_legacy(doc)
    fb = plan_image_fallbacks(doc, slides)
    tiles = fill_chapter_map_tiles(doc, slides)
    deck = deck_chapters(doc, slides)
    kinds, all_ai = license_kinds(vdir)

    def kind_of(img: Optional[str]) -> str:
        if not img:
            return "none"
        k = kinds.get(_norm(img))
        if k:
            return k
        return "ai" if all_ai else "unlogged"

    for i, s in enumerate(slides):
        if not isinstance(s, dict):
            continue
        n = i + 1
        tpl = str(s.get("template") or "")
        img = slide_image(s) or fb.get(i)
        if not legacy:
            if tpl in FALLBACK_TEMPLATES and not img:
                out.append((n, "WARN", "beat renders without a visible image — give it an `image:` (a real photo first), "
                                       "or a chapter picture in `chapters:` for the fallback"))
            elif i in fb:
                out.append((n, "INFO", f"no picture of its own → shows {Path(fb[i]).name} (fallback); a picture of its own is better"))
            # backdrop too dark
            dim = s.get("dim")
            if dim is not None and str(dim).strip() != "":
                try:
                    if float(dim) > DARK_LIMIT and img:
                        out.append((n, "WARN", f"backdrop too dark (dim {float(dim):.2f}) — keep it ≤ {DIM_MAX} so the picture reads"))
                except (TypeError, ValueError):
                    pass
            # overview chapter_map: every tile needs a picture
            if tpl == "chapter_map" and str(s.get("mode") or ("enter" if s.get("current") else "overview")) == "overview":
                own_tiles = s.get("chapters") if isinstance(s.get("chapters"), list) else None
                if own_tiles:
                    empty = [k + 1 for k, t in enumerate(own_tiles)
                             if not (isinstance(t, dict) and t.get("image")) and (i, k) not in tiles]
                else:
                    empty = [k + 1 for k, c in enumerate(deck) if not c.get("image")]
                if empty:
                    out.append((n, "WARN", f"chapter_map overview: tile(s) {', '.join(map(str, empty))} would render without a picture "
                                           "— give each top-level `chapters:` entry an `image:` (or the tile its own)"))
        # circles only on real evidence (#22) — published legacy videos are left as they shipped
        if not legacy and tpl in CIRCLE_DOC_TEMPLATES and s.get("ring") is not False:
            k = kind_of(slide_image(s))
            if k == "ai":
                out.append((n, "WARN", f"{tpl}: the circle sits on an AI-made picture ({slide_image(s)}) — circle only a REAL document, "
                                       "article or photo (PRINCIPLES #22), or set `ring: false` for a plain push-in"))
            elif k == "unlogged":
                out.append((n, "WARN", f"{tpl}: {slide_image(s)} is not in img/LICENSES.md — log the real source before circling it (#22)"))
            if not str(s.get("source") or "").strip():
                out.append((n, "WARN", f"{tpl}: a circled document needs a `source:` (what the paper is, who published it) (#22)"))
        if not legacy and tpl in PORTRAIT_RING_TEMPLATES and slide_image(s):
            k = kind_of(slide_image(s))
            if k == "ai":
                out.append((n, "WARN", f"{tpl}: the portrait ring sits on an AI-made picture ({slide_image(s)}) — use the person's real "
                                       "portrait (PRINCIPLES #22)"))
    return out
