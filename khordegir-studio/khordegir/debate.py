"""Debate format, on-camera host, Iran-only editorial stance and the viral packaging gate — soft checks in `khordegir lint`.

Owner decisions 2027-01-01 (PRINCIPLES.md → "Asho History channel theme", #26, #35, #36; channel.yaml `debate:`,
`editorial_stance:`, `authenticity.checklist`; docs/debate-format.md, docs/host-cam.md):

* debate format (``episode_format: debate`` or a ``debate:`` block in video.yaml): the contested claim is the hook, the
  host signs on right after it, both sides early, a re-hook at every chapter, the verdict held to the end, a closing
  either/or question (the pinned comment) and at least 3 Shorts;
* face on camera: a debate episode needs an on-camera segment (a ``host_cam`` beat, a CAM / SCAM beat, or
  ``on_camera: true`` on a beat), at least at the hook and at the closing question; never an AI likeness of the host;
* editorial stance (Iran-related episodes ONLY): the strongest opposing view and its answer recorded (``stance:``) and
  a FACT-AUDIT.md with source URLs. Episodes that are not about Iran / Persia are never asked for a stance. Episodes
  already recorded / exported / published are not checked (their scripts are never rewritten);
* viral packaging gate: package.md carries the trend proof, ≥ 10 scored title candidates + the top 3, 3 thumbnail
  concepts + a pick and 3 hook variants + a pick;
* perfect hook checklist (#37): package.md → PERFECT HOOK CHECKLIST with 12 ✔ items and a named target emotion; the
  first spoken line ≤ ~20 words and no greeting.

Everything here is a WARN (never an ERROR), so older episodes keep linting with 0 errors. Tests: tests/test_debate.py.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

Issue = Tuple[int, str, str]

DEFAULT_KEYWORDS = [
    "iran", "iranian", "persia", "persian", "cyrus", "achaemenid", "parthian", "sasanian", "sassanid", "safavid",
    "zoroaster", "zoroastrian", "persepolis", "darius", "xerxes", "ferdowsi", "shahnameh", "hafez", "saadi", "khayyam",
    "avicenna", "ibn sina", "razi", "khwarizmi", "nowruz", "yalda",
]
ON_CAMERA_LAYOUTS = {"CAM", "SCAM"}
ON_CAMERA_TEMPLATES = {"host_cam", "cam"}
REHOOK_TEMPLATES = {"question_hook", "but_wait", "rehook_card", "true_false", "myth_vs_fact", "fact_check", "versus_split"}
DONE_STATUSES = {"recorded", "exported", "published"}
SENT = re.compile(r"(?<=[.?!])\s+")
PAUSE = re.compile(r"\[pause[^\]]*\]|\(pause\)", re.I)


# ---------------------------------------------------------------- helpers
def _channel(vdir: Optional[Path]) -> Dict[str, Any]:
    if vdir is None:
        return {}
    try:
        from . import channel as chn
        return chn.for_episode(chn.load(chn.find_root(vdir)), vdir)
    except Exception:
        return {}


def is_debate(doc: Dict[str, Any]) -> bool:
    """A debate-format episode: ``episode_format: debate`` or a ``debate:`` block (never the aspect key ``format``)."""
    doc = doc or {}
    return str(doc.get("episode_format") or "").strip().lower() == "debate" or isinstance(doc.get("debate"), dict)


def on_camera(slide: Dict[str, Any]) -> bool:
    s = slide or {}
    return (str(s.get("template") or "") in ON_CAMERA_TEMPLATES or str(s.get("layout") or "").upper() in ON_CAMERA_LAYOUTS
            or s.get("on_camera") is True)


def _say(s: Dict[str, Any]) -> str:
    return PAUSE.sub(" ", str((s or {}).get("say") or "")).strip()


def episode_status(vdir: Optional[Path]) -> str:
    """The episode's playlist status ('' when unknown); an upload receipt means published."""
    if vdir is None:
        return ""
    if (Path(vdir) / "youtube-upload.json").is_file():
        return "published"
    try:
        from . import channel as chn
        from . import playlists as pls
        pl = pls.playlist_of(Path(vdir).resolve().name, chn.find_root(vdir))
        for e in (pl or {}).get("episodes") or []:
            if e.get("slug") == Path(vdir).resolve().name:
                return str(e.get("status") or "")
    except Exception:
        pass
    return ""


def iran_related(doc: Dict[str, Any], slides: List[Dict[str, Any]], keywords: Optional[List[str]] = None) -> bool:
    """``stance.iran_related`` when set; else Iranian / Persian subjects in the title (one hit) or the narration (3+ hits)."""
    st = (doc or {}).get("stance")
    if isinstance(st, dict) and isinstance(st.get("iran_related"), bool):
        return st["iran_related"]
    kws = [k.lower() for k in (keywords or DEFAULT_KEYWORDS)]
    pat = re.compile(r"\b(?:" + "|".join(re.escape(k) for k in kws) + r")\w*\b", re.I)
    yt = (doc or {}).get("youtube") if isinstance((doc or {}).get("youtube"), dict) else {}
    title = " ".join(str(x or "") for x in ((doc or {}).get("title"), (yt or {}).get("title")))
    if pat.search(title):
        return True
    return len(pat.findall(" ".join(_say(s) for s in slides))) >= 3


# ---------------------------------------------------------------- package.md sections (viral packaging gate)
def _section(text: str, name: str) -> Optional[str]:
    m = re.search(rf"^#{{2,4}}\s*(?:\d+[a-z]?\.\s*)?{re.escape(name)}\b[^\n]*\n", text, re.I | re.M)
    if not m:
        return None
    level = len(re.match(r"#+", m.group(0)).group(0))
    nxt = re.search(rf"^#{{2,{level}}}\s", text[m.end():], re.M)
    return text[m.end(): m.end() + nxt.start()] if nxt else text[m.end():]


def _numbered(block: str) -> List[str]:
    return [ln for ln in block.splitlines() if re.match(r"^\s*(?:\d+[.)]|[-*]\s*\d+[.)]?)\s+\S", ln)]


SCORE = re.compile(r"(\d+(?:\.\d+)?)\s*/\s*(?:25|10|100|5)\b|\bscore\s*[:=]?\s*\d", re.I)


def packaging_issues(vdir: Optional[Path]) -> List[Issue]:
    tag = "packaging"
    if vdir is None:
        return []
    pkg = Path(vdir) / "package.md"
    if not pkg.is_file():
        return [(0, "WARN", f"{tag}: no package.md — the viral packaging gate (PRINCIPLES.md #36) is recorded there: TREND PROOF, "
                            "TITLE CANDIDATES (≥ 10 scored + TOP 3), THUMBNAIL CONCEPTS (3 + PICK), HOOK VARIANTS (3 + PICK)")]
    text = pkg.read_text(encoding="utf-8", errors="replace")
    out: List[Issue] = []
    trend = _section(text, "TREND PROOF")
    if trend is None or len(trend.strip()) < 20:
        out.append((0, "WARN", f"{tag}: package.md has no TREND PROOF — a verified trend within ~10 days (date + link) or cited "
                               "evergreen breakout evidence (#36.1)"))
    titles = _section(text, "TITLE CANDIDATES")
    if titles is None:
        out.append((0, "WARN", f"{tag}: package.md has no TITLE CANDIDATES — write ≥ 10 titles, score each (dispute clarity, curiosity "
                               "gap, trend keyword first, ≤ 60 chars, no clickbait lie) and keep the TOP 3 with scores (#36.2)"))
    else:
        scored = [ln for ln in _numbered(titles) if SCORE.search(ln)]
        if len(scored) < 10:
            out.append((0, "WARN", f"{tag}: {len(scored)} scored title candidate(s) in package.md — at least 10, each with a score (#36.2)"))
        if not re.search(r"\bTOP\s*3\b", titles, re.I):
            out.append((0, "WARN", f"{tag}: TITLE CANDIDATES has no 'TOP 3:' line with the three best titles and their scores (#36.2)"))
    for name, n, rule in (("THUMBNAIL CONCEPTS", 3, "#36.3"), ("HOOK VARIANTS", 3, "#36.4")):
        blk = _section(text, name)
        if blk is None:
            out.append((0, "WARN", f"{tag}: package.md has no {name} — {n} numbered options, then 'PICK: <n>' and why ({rule})"))
            continue
        if len(_numbered(blk)) < n:
            out.append((0, "WARN", f"{tag}: {len(_numbered(blk))} option(s) under {name} — write {n} ({rule})"))
        if not re.search(r"\bPICK\b", blk, re.I):
            out.append((0, "WARN", f"{tag}: {name} has no 'PICK: <n>' with a reason ({rule})"))
    return out


EMOTIONS = re.compile(r"\b(outrage|injustice|disbelief|awe|fear|pride|curiosity|anger|shock|wonder|dread|indignation)\b", re.I)
CHECK = re.compile(r"✔|✓|\[x\]", re.I)
HOOK_MAX_WORDS = 20


def hook_issues(vdir: Optional[Path], slides: List[Dict[str, Any]]) -> List[Issue]:
    """PRINCIPLES.md #37 perfect hook checklist: package.md → PERFECT HOOK CHECKLIST (12 ✔ items, the target emotion named)
    and a tight, greeting-free first spoken line (≤ ~20 words)."""
    tag = "hook"
    out: List[Issue] = []
    if vdir is not None and (Path(vdir) / "package.md").is_file():
        text = (Path(vdir) / "package.md").read_text(encoding="utf-8", errors="replace")
        blk = _section(text, "PERFECT HOOK CHECKLIST")
        if blk is None:
            out.append((0, "WARN", f"{tag}: package.md has no PERFECT HOOK CHECKLIST — the picked hook against all 12 items, each ✔ "
                                   "with a one-line justification, the target emotion named (PRINCIPLES.md #37)"))
        else:
            ticked = [ln for ln in _numbered(blk) if CHECK.search(ln)]
            if len(ticked) < 12:
                out.append((0, "WARN", f"{tag}: {len(ticked)} of 12 perfect-hook items marked ✔ in package.md — every item is "
                                       "required, each with a one-line justification (#37)"))
            if not EMOTIONS.search(blk):
                out.append((0, "WARN", f"{tag}: the PERFECT HOOK CHECKLIST names no target emotion (outrage/injustice, disbelief, awe, "
                                       "fear, pride, curiosity) — a perfect hook triggers one (#37.1)"))
    if slides:
        from .authenticity import GREETING
        say = _say(slides[0])
        first = SENT.split(say)[0] if say else ""
        if first:
            n = len(first.split())
            if n > HOOK_MAX_WORDS + 2:
                out.append((1, "WARN", f"{tag}: the first spoken line has {n} words — keep it ≤ ~{HOOK_MAX_WORDS} words / ~5 s (#37.8)"))
            if GREETING.search(first):
                out.append((1, "WARN", f"{tag}: the first spoken line starts with a greeting — open on a concrete image, number, name "
                                       "or source quote (#37.2)"))
    return out


# ---------------------------------------------------------------- the lint
def debate_issues(vdir: Optional[Path], doc: Dict[str, Any], slides: List[Dict[str, Any]],
                  ch: Optional[Dict[str, Any]] = None) -> List[Issue]:
    tag = "debate"
    ch = ch if ch is not None else _channel(vdir)
    cfg = dict((ch or {}).get("debate") or {})
    out: List[Issue] = []
    d = doc.get("debate") if isinstance(doc.get("debate"), dict) else {}
    if not str(d.get("claim") or "").strip():
        out.append((0, "WARN", f"{tag}: no `debate.claim` — the contested claim the episode puts on trial (it is the hook)"))
    sides = d.get("sides") if isinstance(d.get("sides"), list) else []
    if len([x for x in sides if str(x or "").strip()]) < 2:
        out.append((0, "WARN", f"{tag}: `debate.sides` needs both sides (who holds each view) — stated fairly by ~30–45 s"))
    if not str(d.get("verdict") or "").strip():
        out.append((0, "WARN", f"{tag}: no `debate.verdict` — the host's verdict, held to the last chapter"))
    cq = str(d.get("closing_question") or "").strip()
    if not cq:
        out.append((0, "WARN", f"{tag}: no `debate.closing_question` — an either/or question as the last line; it becomes the pinned comment"))
    elif not re.search(r"\bor\b|\byā\b|\bیا\b", cq, re.I) or "?" not in cq and "؟" not in cq:
        out.append((0, "WARN", f"{tag}: `debate.closing_question` is not an either/or question ('A or B?'): {cq[:60]}"))
    shorts = d.get("shorts") if isinstance(d.get("shorts"), list) else []
    need = int(cfg.get("shorts_min") or 3)
    if len(shorts) < need:
        out.append((0, "WARN", f"{tag}: {len(shorts)} Short(s) planned in `debate.shorts` — at least {need} from the most contested claim"))
    if str(doc.get("edit_style") or "") == "calm":
        out.append((0, "WARN", f"{tag}: a debate episode on the calm engine — the channel's debate edit is `style: "
                               f"{cfg.get('style', 'viral-v2')}` (calm is an option, not the default)"))
    if not slides:
        return out
    # hook + sign-on
    from .authenticity import GREETING, sign_on_re
    first = SENT.split(_say(slides[0]))[0] if _say(slides[0]) else ""
    if first and GREETING.search(first):
        out.append((1, "WARN", f"{tag}: the first sentence greets ('{first[:40]}…') — open on the contested claim in the first 3 s"))
    name = str(((ch or {}).get("authenticity") or {}).get("host", {}).get("name") or "Dariush")
    wpm = float(((ch or {}).get("format") or {}).get("wpm") or 150)
    lim = float(cfg.get("sign_on_within_s") or 20) * 1.5 * wpm / 60.0   # ~20 s target, 30 s tolerance
    seen, head = 0, []
    for s in slides:
        head.append(_say(s))
        seen += len(_say(s).split())
        if seen >= lim:
            break
    if not sign_on_re(name).search(" ".join(head)):
        out.append((1, "WARN", f"{tag}: no sign-on right after the hook — \"I'm {name}, and this is "
                               f"{((ch or {}).get('authenticity') or {}).get('host', {}).get('show') or 'Asho History'}.\" within ~20–30 s"))
    # re-hook at every chapter
    missing = []
    prev = None
    for i, s in enumerate(slides, 1):
        act = s.get("act")
        if act is not None and prev is not None and act != prev:
            if not ("?" in _say(s) or "؟" in _say(s) or str(s.get("template") or "") in REHOOK_TEMPLATES or s.get("retention")
                    or s.get("cine_tease")):
                missing.append(str(act))
        prev = act if act is not None else prev
    if missing:
        out.append((0, "WARN", f"{tag}: chapter(s) {', '.join(missing)} open without a re-hook (a question, a twist or new evidence; "
                               "or tag the beat `retention:`)"))
    # closing either/or line
    last = next((_say(s) for s in reversed(slides) if _say(s)), "")
    if last and not ("?" in last or "؟" in last):
        out.append((len(slides), "WARN", f"{tag}: the last line is not a question — end on the either/or closing question (the pinned comment)"))
    # length
    words = sum(len(_say(s).split()) for s in slides)
    fm = (ch or {}).get("format") or {}
    lo, hi = float(fm.get("min_minutes") or 12), float(fm.get("max_minutes") or 20)
    if words >= 300 and not (lo <= words / wpm <= hi + 0.5):
        out.append((0, "WARN", f"{tag}: ~{words / wpm:.0f} min of narration at {wpm:.0f} wpm — the debate format runs {lo:.0f}–{hi:.0f} min"))
    # face on camera
    cams = [i for i, s in enumerate(slides, 1) if on_camera(s)]
    if not cams:
        out.append((0, "WARN", f"{tag}: no on-camera segment — put a `host_cam` beat (the host's own camera clip) at least at the "
                               "hook / sign-on, the verdict and the closing question (PRINCIPLES.md #26, docs/host-cam.md)"))
    else:
        if not any(i <= 2 for i in cams):
            out.append((1, "WARN", f"{tag}: the host is not on camera at the hook / sign-on (beats 1–2) — use `host_cam` there"))
        if not any(i >= len(slides) - 2 for i in cams):
            out.append((len(slides), "WARN", f"{tag}: the host is not on camera for the closing question (the last beats)"))
    # never an AI likeness of the host
    yt = doc.get("youtube") if isinstance(doc.get("youtube"), dict) else {}
    th = (yt or {}).get("thumbnail") if isinstance((yt or {}).get("thumbnail"), dict) else {}
    face = str((th or {}).get("face") or "").lower()
    if face and face not in ("host-photo", "none", "no"):
        out.append((0, "WARN", f"{tag}: `youtube.thumbnail.face: {face}` — a face in the thumbnail is the host's own real photo "
                               "(`host-photo`), never an AI-generated likeness of him"))
    return out


def stance_issues(vdir: Optional[Path], doc: Dict[str, Any], slides: List[Dict[str, Any]],
                  ch: Optional[Dict[str, Any]] = None) -> List[Issue]:
    """Iran-related episodes only (PRINCIPLES.md #35): the opposing view answered and the sources logged."""
    ch = ch if ch is not None else _channel(vdir)
    st_cfg = (ch or {}).get("editorial_stance") or {}
    if not iran_related(doc, slides, st_cfg.get("keywords") or None):
        return []
    if episode_status(vdir) in DONE_STATUSES:
        return []   # recorded / exported / published scripts are never rewritten
    tag = "stance"
    out: List[Issue] = []
    st = doc.get("stance") if isinstance(doc.get("stance"), dict) else {}
    if not str(st.get("opposing_view") or "").strip():
        out.append((0, "WARN", f"{tag}: Iran-related episode without `stance.opposing_view` — state the strongest opposing argument "
                               "fairly (PRINCIPLES.md #35; set `stance: {iran_related: false}` if the episode is not about Iran)"))
    if not str(st.get("answer") or "").strip():
        out.append((0, "WARN", f"{tag}: Iran-related episode without `stance.answer` — answer the opposing argument with evidence"))
    if vdir is not None:
        fa = Path(vdir) / "FACT-AUDIT.md"
        if not fa.is_file():
            out.append((0, "WARN", f"{tag}: Iran-related episode without FACT-AUDIT.md — every claim of the defence is sourced there"))
        elif len(re.findall(r"https?://", fa.read_text(encoding="utf-8", errors="replace"))) < 3:
            out.append((0, "WARN", f"{tag}: FACT-AUDIT.md has fewer than 3 source URLs — the pro-Iran defence needs its sources"))
    return out


def lint_issues(vdir: Optional[Path], doc: Dict[str, Any], slides: List[Dict[str, Any]]) -> List[Issue]:
    """Everything this module checks for one episode (called from khordegir/lint.py)."""
    ch = _channel(vdir)
    sl = [s if isinstance(s, dict) else {} for s in slides]
    out: List[Issue] = []
    if is_debate(doc):
        out += debate_issues(vdir, doc, sl, ch)
    if is_debate(doc) or doc.get("viral_gate") is True:
        out += packaging_issues(vdir)
        out += hook_issues(vdir, sl)
    out += stance_issues(vdir, doc, sl, ch)
    return out
