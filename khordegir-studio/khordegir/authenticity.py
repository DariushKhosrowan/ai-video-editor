"""Authentic host + variety checks in `khordegir lint` (PRINCIPLES.md #26–#30; channel.yaml `authenticity:`).

YouTube demonetizes "reused" / "inauthentic" content: AI-recited encyclopedia scripts, the same template every episode,
stock voices and the same pictures as everyone else. Mazda Podcast answers that with a real host (the owner's own voice
and his reasoned reflections), original angles and variety in FORM (never in calm, never in hook strength). This module
WARNs (never ERRORs, so older episodes still lint with 0 errors) on the parts a machine can check:

* sign-on (#26): no short host sign-on with his first name ("I'm Dariush, and this is Mazda Podcast.") right after the
  hook in the first ~30 s, a sign-on before the hook, or a private detail (surname) in the narration;
* hook (#27): the first sentence of beat 1 is a greeting, a channel intro, a host reflection or a bland setup instead of
  a strong hook (startling fact, primary-source quote, mystery question, vivid moment);
* host voice (#26): no first-person host reflection in the narration ("I find it moving that…", "If I'm honest…"),
  or fewer / more than the channel's range for the episode's length; quoted primary-source text never counts;
* angle (#26): no ``authenticity.angle`` (why this story matters tonight) in video.yaml;
* hook type (#27): ``authenticity.opening`` missing, outside the channel's list, or the same as the previous episode;
* title pattern (#27): the same title pattern as the previous episode (``authenticity.title_pattern`` or detected);
* thumbnail (#27): ``youtube.thumbnail.composition`` the same as the previous episode's;
* voice (#28): a TTS / stock voice on an episode not marked ``draft: true``;
* image reuse (#28): a source picture (Commons URL in img/LICENSES.md) already used in the channel's limit of other
  episodes.

"Previous episode" = the channel episode with the latest ``youtube.publish_at`` before this one's; when either has no
publish time, the episode before this one in its playlist. Applies to calm-engine episodes (``edit_style: calm``,
which includes the documentary series) — fast/legacy formats are untouched.
Docs: docs/authenticity.md. Tests: tests/test_authenticity.py.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULTS: Dict[str, Any] = {
    "opening_types": ["startling-fact", "source-quote", "mystery-question", "vivid-moment"],
    "reflections_per_minutes": 5,      # at least one host reflection every ~5 minutes of narration
    "reflections_max_per_minute": 1,   # and never more than ~one a minute (the calm comes first)
    "max_image_episodes": 2,           # one source picture appears in at most this many episodes
    "max_clip_episodes": 3,            # one B-roll clip (a candle, a yule log) in at most this many episodes
    "sign_on_within_s": 45,            # the host's sign-on lands right after the hook (~30 s; 45 s for a long cold open)
    "host_name": "Dariush",
    "host_private": ["Khosrowan"],     # never said on air: surname, city, other personal details
    "thumbnail_compositions": ["portrait", "object", "document", "landscape", "architecture", "scene", "detail"],
}
PAUSE = re.compile(r"\[pause[^\]]*\]|\(pause\)", re.I)
QUOTED = re.compile(r"“[^”]*”|\"[^\"]*\"|‘[^’]*’|«[^»]*»|(?<![A-Za-z])'[^']{12,}'(?![A-Za-z])")
FIRST_PERSON = re.compile(r"\b(?:I|I'm|I’m|I've|I’ve|I'd|I’d|I'll|I’ll)\b|\b(?:strikes me|moves me|stays with me|to me,|for me,|my favou?rite)\b")
GREETING = re.compile(r"^\s*(?:welcome|hello|hi\b|good evening|tonight\b|settle in|in this (?:episode|video)|today we|"
                      r"this is mazda (?:media|podcast)|mazda (?:media|podcast))", re.I)
BLAND = re.compile(r"^\s*(?:long ago|once upon a time|throughout history|for centuries|since the dawn|history is full|"
                   r"have you ever wondered|let's talk about|let us talk about|in the (?:year|past)\b(?![^.?!]*\d))", re.I)
def sign_on_re(name: str) -> "re.Pattern[str]":
    n = re.escape(name or "Dariush")
    return re.compile(rf"\b(?:I'm|I’m|I am|my name is|this is|it's|it’s)\s+{n}\b|\b{n}\s+here\b|\b{n},\s+(?:your|and this)", re.I)


SENT = re.compile(r"(?<=[.?!])\s+")
TTS_HINT = re.compile(r"\b(?:tts|text[- ]to[- ]speech|piper|coqui|espeak|elevenlabs|polly|google tts|stock voice|default voice)\b", re.I)
COMMONS = re.compile(r"https?://(?:commons\.wikimedia\.org/wiki/File:|upload\.wikimedia\.org/\S+/)([^\s)>\]]+)", re.I)

Issue = Tuple[int, str, str]


# ---------------------------------------------------------------- helpers
def settings(ch: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    out = dict(DEFAULTS)
    out.update(((ch or {}).get("authenticity") or {}).get("checks") or {})
    ot = ((ch or {}).get("authenticity") or {}).get("opening_types")
    if ot:
        out["opening_types"] = list(ot)
    tc = ((ch or {}).get("authenticity") or {}).get("thumbnail_compositions")
    if tc:
        out["thumbnail_compositions"] = list(tc)
    return out


def unquoted(text: Any) -> str:
    """Narration with pauses and quoted (primary-source) text removed — quotes are the source speaking, not the host."""
    return QUOTED.sub(" ", PAUSE.sub(" ", str(text or "")))


def host_lines(slides: List[Dict[str, Any]], name: str = "Dariush") -> List[int]:
    """1-based beat numbers whose narration (outside quotes, the sign-on and "join me" left out) carries a first-person
    host line."""
    sign = sign_on_re(name)
    def text(s):
        t = sign.sub(" ", unquoted((s or {}).get("say")))
        return re.sub(r"\b(?:join|with) me\b", " ", t, flags=re.I)
    return [i for i, s in enumerate(slides, 1) if FIRST_PERSON.search(text(s))]


def first_sentence(slides: List[Dict[str, Any]]) -> str:
    say = PAUSE.sub(" ", str(((slides or [{}])[0] or {}).get("say") or "")).strip()
    return SENT.split(say, maxsplit=1)[0] if say else ""


def guess_opening(slides: List[Dict[str, Any]]) -> str:
    """Best guess of the hook type of an episode that did not record `authenticity.opening`."""
    s = first_sentence(slides)
    if not s:
        return ""
    if re.search(r"[“\"«]", s) or re.match(r"\s*['‘]", s) or re.search(r"\b(?:wrote|writes|scratched|carved|inscribed)\b", s, re.I):
        return "source-quote"
    if s.rstrip().endswith("?"):
        return "mystery-question"
    if re.search(r"\b\d{2,}\b|\b(?:only|never|first|last|largest|oldest|hundred|thousand|million)\b", s, re.I):
        return "startling-fact"
    return "vivid-moment"


def story_part(title: str) -> str:
    return str(title or "").split(" | ")[0].strip()


def title_pattern(title: str) -> str:
    """A coarse shape of a title so consecutive episodes can be told apart: question-<first word>, how/why-statement,
    name-colon-subtitle, a-day-in, the-phrase, statement."""
    t = story_part(title)
    if not t:
        return ""
    first = re.sub(r"[^a-z]", "", t.split()[0].lower())
    if t.endswith("?"):
        return f"question-{first}"
    if re.match(r"(?:a|one) day in\b", t, re.I):
        return "a-day-in"
    if ":" in t or " — " in t:
        return "name-colon-subtitle"
    if first in ("how", "why", "what", "when", "who", "where"):
        return f"{first}-statement"
    if first == "the":
        return "the-phrase"
    return "statement"


def meta(doc: Dict[str, Any]) -> Dict[str, Any]:
    a = (doc or {}).get("authenticity")
    return a if isinstance(a, dict) else {}


def episode_record(doc: Dict[str, Any]) -> Dict[str, str]:
    """What variety is compared on: hook type, title pattern, thumbnail composition (declared, else guessed)."""
    slides = [s for s in (doc.get("slides") or []) if isinstance(s, dict)]
    a = meta(doc)
    yt = doc.get("youtube") if isinstance(doc.get("youtube"), dict) else {}
    th = (yt or {}).get("thumbnail") if isinstance((yt or {}).get("thumbnail"), dict) else {}
    title = (yt or {}).get("title") or doc.get("title") or ""
    return {"opening": str(a.get("opening") or guess_opening(slides) or ""),
            "opening_declared": "yes" if a.get("opening") else "",
            "title_pattern": str(a.get("title_pattern") or title_pattern(str(title))),
            "composition": str((th or {}).get("composition") or ""),
            "publish_at": str((yt or {}).get("publish_at") or "")}


def _load(path: Path) -> Dict[str, Any]:
    try:
        from .project import load_yaml
        d = load_yaml(path.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _when(s: str):
    try:
        from .channel import parse_when
        return parse_when(s) if s else None
    except Exception:
        return None


def previous_episode(vdir: Path, doc: Dict[str, Any], root: Optional[Path] = None) -> Optional[Tuple[str, Dict[str, Any]]]:
    """(slug, video.yaml) of the episode published just before this one in the channel, else the one before it in its
    playlist; None when there is none."""
    vdir = Path(vdir)
    videos = vdir.parent
    me = _when(episode_record(doc)["publish_at"])
    if me is not None and videos.is_dir():
        best = None
        for vy in videos.glob("*/video.yaml"):
            if vy.parent.resolve() == vdir.resolve():
                continue
            d = _load(vy)
            t = _when(episode_record(d)["publish_at"]) if d else None
            if t is not None and t < me and (best is None or t > best[0]):
                best = (t, vy.parent.name, d)
        if best:
            return best[1], best[2]
    try:
        from . import channel as chn
        from . import playlists as pls
        r = root or chn.find_root(vdir)
        pl = pls.playlist_of(vdir.resolve().name, r)
        eps = [e.get("slug") for e in (pl or {}).get("episodes") or []]
        if vdir.name in eps:
            k = eps.index(vdir.name)
            for slug in reversed(eps[:k]):
                vy = videos / str(slug) / "video.yaml"
                if vy.is_file():
                    return str(slug), _load(vy)
    except Exception:
        pass
    return None


def source_pictures(vdir: Path) -> set:
    """Commons file names of the source pictures an episode uses (from its img/LICENSES.md)."""
    f = Path(vdir) / "img" / "LICENSES.md"
    if not f.is_file():
        return set()
    try:
        text = f.read_text(encoding="utf-8")
    except OSError:
        return set()
    from urllib.parse import unquote
    return {unquote(m.group(1)).rstrip(".,;").replace(" ", "_").lower() for m in COMMONS.finditer(text)}


CLIP_EXT = (".webm", ".ogv", ".mp4", ".mov")


def image_reuse(vdir: Path, limit: int, clip_limit: Optional[int] = None) -> List[Tuple[str, List[str]]]:
    """Source pictures of this episode already used in ``limit`` or more other episodes (clips: ``clip_limit``):
    [(picture, [episodes])]."""
    clip_limit = limit if clip_limit is None else clip_limit
    mine = source_pictures(vdir)
    if not mine:
        return []
    seen: Dict[str, List[str]] = {}
    for other in sorted(Path(vdir).parent.iterdir()):
        if not other.is_dir() or other.resolve() == Path(vdir).resolve():
            continue
        for p in source_pictures(other) & mine:
            seen.setdefault(p, []).append(other.name)
    return sorted((p, eps) for p, eps in seen.items() if len(eps) >= (clip_limit if p.endswith(CLIP_EXT) else limit))


# ---------------------------------------------------------------- the lint
def authenticity_issues(vdir: Optional[Path], doc: Dict[str, Any], slides: List[Dict[str, Any]],
                        ch: Optional[Dict[str, Any]] = None) -> List[Issue]:
    if ch is None and vdir is not None:
        try:
            from . import channel as chn
            ch = chn.for_episode(chn.load(chn.find_root(vdir)), vdir)
        except Exception:
            ch = {}
    cfg = settings(ch)
    out: List[Issue] = []
    tag = "authenticity"
    a = meta(doc)

    # hook (#27): strong in the first 3 s, never a greeting, a reflection or a bland setup
    s1 = first_sentence(slides)
    if s1:
        if GREETING.search(s1):
            out.append((1, "WARN", f"{tag}: the first sentence greets or sets up ('{s1[:40]}…') — open on the hook (a startling fact, "
                                   "a source quote, a mystery or a vivid moment) in the first 3 s, calm delivery; the welcome comes after"))
        elif FIRST_PERSON.search(sign_on_re(str(cfg.get("host_name") or "Dariush")).sub(" ", unquoted(s1))):
            out.append((1, "WARN", f"{tag}: the first sentence is a host reflection — the hook comes first; reflections never replace or delay it"))
        elif BLAND.search(s1):
            out.append((1, "WARN", f"{tag}: bland opening ('{s1[:40]}…') — the first 3 s need a striking true fact, a quote, a mystery or a vivid moment"))

    # sign-on (#26): first name only, right after the hook, within ~30 s
    name = str(cfg.get("host_name") or "Dariush")
    sign = sign_on_re(name)
    if slides:
        wpm0 = float(((ch or {}).get("format") or {}).get("wpm") or 110)
        lim_w = float(cfg["sign_on_within_s"]) * wpm0 / 60.0
        head, seen_w = [], 0
        for s0 in slides:
            say0 = PAUSE.sub(" ", str((s0 or {}).get("say") or ""))
            head.append(say0)
            seen_w += len(say0.split())
            if seen_w >= lim_w:
                break
        opening = " ".join(head)
        rest = opening[len(s1):] if s1 and opening.strip().startswith(s1) else opening
        if s1 and sign.search(s1):
            out.append((1, "WARN", f"{tag}: the host signs on before the hook — hook first, then \"I'm {name}, and this is Mazda Podcast.\""))
        elif not sign.search(rest):
            out.append((1, "WARN", f"{tag}: no host sign-on in the opening — right after the hook, within ~30 s, a short calm line "
                                   f"such as \"I'm {name}, and this is Mazda Podcast.\" (first name only)"))
        for priv in cfg.get("host_private") or []:
            if any(re.search(rf"\b{re.escape(str(priv))}\b", str((x or {}).get("say") or ""), re.I) for x in slides):
                out.append((0, "WARN", f"{tag}: the narration says '{priv}' — the host gives his first name only (no surname, city or personal details)"))

    # host voice (#26)
    hosts = host_lines(slides, name)
    words = sum(len(unquoted((s or {}).get("say")).split()) for s in slides)
    wpm = float(((ch or {}).get("format") or {}).get("wpm") or 110)
    minutes = words / wpm if wpm else 0
    if slides and not hosts:
        out.append((0, "WARN", f"{tag}: no first-person host line — add a gentle reflection or reasoned judgement in the host's "
                               "voice ('I find it moving that…', 'If I'm honest, the sources make me doubt…'), kept apart from sourced fact"))
    elif slides and minutes >= 3:
        need = max(1, int(minutes // float(cfg["reflections_per_minutes"])))
        most = max(3, int(minutes * float(cfg["reflections_max_per_minute"])))
        if len(hosts) < need:
            out.append((0, "WARN", f"{tag}: {len(hosts)} host reflection(s) in ~{minutes:.0f} min — aim for about one every "
                                   f"{cfg['reflections_per_minutes']} minutes"))
        elif len(hosts) > most:
            out.append((0, "WARN", f"{tag}: {len(hosts)} host lines in ~{minutes:.0f} min — reflections are sparing; let the story lead"))

    # angle (#26)
    if not str(a.get("angle") or "").strip():
        out.append((0, "WARN", f"{tag}: no `authenticity.angle` — say in one line why this story matters tonight (the episode's own angle, not an encyclopedia summary)"))

    # hook type + variety vs the previous episode (#27)
    rec = episode_record(doc)
    types = [str(t) for t in cfg["opening_types"]]
    if not a.get("opening"):
        out.append((0, "WARN", f"{tag}: no `authenticity.opening` — record the hook type ({', '.join(types)})"))
    elif str(a.get("opening")) not in types:
        out.append((0, "WARN", f"{tag}: `authenticity.opening: {a.get('opening')}` is not one of {', '.join(types)}"))
    comps = [str(c) for c in cfg["thumbnail_compositions"]]
    if rec["composition"] and rec["composition"] not in comps:
        out.append((0, "WARN", f"{tag}: thumbnail composition '{rec['composition']}' is not one of {', '.join(comps)}"))
    prev = previous_episode(vdir, doc) if vdir is not None else None
    if prev:
        pslug, pdoc = prev
        prec = episode_record(pdoc)
        if rec["opening"] and rec["opening"] == prec["opening"] and a.get("opening"):
            out.append((0, "WARN", f"{tag}: same hook type '{rec['opening']}' as the previous episode ({pslug}) — rotate the type, never the strength"))
        if rec["title_pattern"] and rec["title_pattern"] == prec["title_pattern"]:
            out.append((0, "WARN", f"{tag}: same title pattern '{rec['title_pattern']}' as the previous episode ({pslug}) — vary the title's shape"))
        if rec["composition"] and rec["composition"] == prec["composition"]:
            out.append((0, "WARN", f"{tag}: same thumbnail composition '{rec['composition']}' as the previous episode ({pslug})"))

    # own voice (#28)
    voice_bits = " ".join(str(doc.get(k) or "") for k in ("voice", "narrator", "tts"))
    pod = doc.get("podcast") if isinstance(doc.get("podcast"), dict) else {}
    voice_bits += " " + str((pod or {}).get("voice") or "")
    if TTS_HINT.search(voice_bits) and not doc.get("draft"):
        out.append((0, "WARN", f"{tag}: a TTS / stock voice is set — published episodes use the host's own recorded voice "
                               "(TTS only for drafts: set `draft: true`)"))

    # image reuse across episodes (#28)
    if vdir is not None:
        lim, clim = int(cfg["max_image_episodes"]), int(cfg["max_clip_episodes"])
        reused = image_reuse(Path(vdir), lim, clim)
        if reused:
            listed = "; ".join(f"{p[:48]} ({len(e)} other episodes)" for p, e in reused[:5]) + (" …" if len(reused) > 5 else "")
            out.append((0, "WARN", f"{tag}: {len(reused)} source picture(s)/clip(s) already used across the channel — {listed}. "
                                   f"At most {lim} episodes per picture and {clim} per B-roll clip; find another view, detail or clip "
                                   "(reuse index: python3 -m khordegir lint shows it per episode)"))
    return out
