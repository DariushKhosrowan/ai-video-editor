"""Style kits (frozen, versioned looks) and the component catalog — the single source of truth for
`video.yaml`, `khordegir lint`, the JSON Schema and the Gemini master prompt.

A style kit lives in ``styles/<name>/``:
  style.json     the preset: project defaults, the allowed components (+ per-component defaults), any-beat
                 directives, sound cues, authoring rules, and the version LOCK (sha256 of every engine file
                 that draws the look)
  examples.yaml  few-shot beats (from a real deck) quoted in the master prompt
Generated from it (``khordegir catalog``):
  catalog.json   components with their params (type, required, default, options, limits) merged from
                 templates/<name>/schema.json
  video.schema.json  JSON Schema for a video.yaml in this style
  ../../MASTER-PROMPT.md + live_ui/quest.html (``khordegir prompt``)

Version lock: ``style: viral-v1`` promises the same pictures forever. ``check_lock`` fails when an engine file
changed after the freeze — then either revert, or freeze a NEW style version (viral-v2) and keep v1's files.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PKG = Path(__file__).resolve().parent
STYLES = PKG / "styles"
DEFAULT_STYLE = "viral-v1"
PROMPT_STYLE = "viral-v2"  # the style MASTER-PROMPT.md / Creator Quest are generated for (viral-v1's prompt: MASTER-PROMPT-viral-v1.md)
ENGINE_FILES = ["stage/cine.js", "stage/calm.js", "stage/core.js", "stage/template-lib.js", "stage/fx.js", "stage/sfx.js",
                "stage/motion-tokens.js", "stage/charts.js", "stage/stage.css", "stage/stage.html", "themes/english-convey.js",
                "stage/viral-kit.js", "themes/khordegir-dark.js", "themes/mazda-media.js", "themes/mazda-media-fa.js"]
PROMPT_HIDE = {"source", "preset", "transition", "seed", "prompt", "search", "image_caption", "dim", "editable"}
TYPE_MAP = {"text": "string", "textarea": "string", "image": "string", "number": "number", "counter": "number",
            "boolean": "boolean", "list": "array", "series": "array", "table": "array", "select": "string"}


# ------------------------------------------------------------------ loading
def style_dir(name: str) -> Path:
    d = STYLES / str(name)
    if not (d / "style.json").is_file():
        known = ", ".join(sorted(p.name for p in STYLES.iterdir() if (p / "style.json").is_file())) if STYLES.is_dir() else ""
        raise ValueError(f"unknown style '{name}' (known: {known})")
    return d


def load_style(name: str = DEFAULT_STYLE) -> Dict[str, Any]:
    return json.loads((style_dir(name) / "style.json").read_text(encoding="utf-8"))


def _schemas() -> Tuple[Dict[str, Dict[str, Any]], Dict[str, str]]:
    schemas, aliases = {}, {}
    for f in sorted((PKG / "templates").glob("*/schema.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        n = d.get("name") or f.parent.name
        schemas[n] = d
        aliases[n] = n
        for a in d.get("aliases") or []:
            aliases[str(a)] = n
            aliases[str(a).replace("-", "_")] = n
    return schemas, aliases


def sfx_engine_ids() -> List[str]:
    src = (PKG / "stage" / "sfx.js").read_text(encoding="utf-8")
    return sorted(set(re.findall(r'\{\s*id:\s*"([a-z0-9-]+)"', src)))


def build_catalog(name: str = DEFAULT_STYLE) -> Dict[str, Any]:
    st = load_style(name)
    schemas, aliases = _schemas()
    comps: Dict[str, Any] = {}
    for cname, meta in st["components"].items():
        sch = schemas.get(cname)
        if sch is None:
            raise ValueError(f"style {name}: component '{cname}' has no templates/{cname}/schema.json")
        params = {}
        for f in sch.get("fields") or []:
            k = f.get("key")
            if not k:
                continue
            p = {"type": TYPE_MAP.get(f.get("type", "text"), "string"), "required": bool(f.get("required"))}
            for x in ("default", "options", "min", "max", "max_len", "max_items"):
                if x in f:
                    p[x] = f[x] if x != "options" else [o[0] if isinstance(o, (list, tuple)) else o for o in f[x]]
            lab = f.get("label") or ""
            if lab and lab != k and not re.search(r"[\u0600-\u06FF]", lab):
                p["help"] = lab
            params[k] = p
        comps[cname] = {**meta, "aliases": [a for a in sch.get("aliases") or [] if re.match(r"^[a-z0-9_-]+$", a)],
                        "description": sch.get("description", ""), "params": params, "example": sch.get("example")}
    return {"style": st["name"], "version": st["version"], "frozen": st.get("frozen"), "description": st.get("description", ""),
            "project_defaults": st["project_defaults"], "components": comps, "directives": st["directives"],
            "sfx": {"engine": sfx_engine_ids(), "foley_cue_sheet": st.get("sfx_foley", [])},
            "transitions": st["directives"]["cine_transition"]["options"], "rules": st["rules"]}


def resolve_component(cat: Dict[str, Any], tpl: str) -> Optional[str]:
    t = str(tpl or "").strip()
    if t in cat["components"]:
        return t
    for n, c in cat["components"].items():
        if t in c.get("aliases", []) or t.replace("-", "_") in [a.replace("-", "_") for a in c.get("aliases", [])]:
            return n
    return None


# ------------------------------------------------------------------ applying a style to a project
def apply_style(data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Fill the project + every slide with the style's defaults (only where the yaml says nothing)."""
    name = data.get("style")
    if not name:
        return None
    st = load_style(str(name))
    for k, v in st["project_defaults"].items():
        data.setdefault(k, json.loads(json.dumps(v)))
    _, aliases = _schemas()
    for s in data.get("slides") or []:
        if not isinstance(s, dict):
            continue
        t = aliases.get(str(s.get("template") or "")) or str(s.get("template") or "")
        for k, v in (st["components"].get(t, {}).get("defaults") or {}).items():
            s.setdefault(k, json.loads(json.dumps(v)))
    return st


# ------------------------------------------------------------------ JSON Schema
def video_schema(cat: Dict[str, Any]) -> Dict[str, Any]:
    def prop(p):
        d: Dict[str, Any] = {"type": p["type"]} if p["type"] != "string" or "options" not in p else {"enum": p["options"]}
        if p["type"] == "string" and "options" not in p:
            d = {}  # free text or a small object (e.g. focus {x, y}); content is checked by lint_style
        if p["type"] == "number":
            d = {"type": ["number", "string"]}
        for a, b in (("min", "minimum"), ("max", "maximum")):
            if a in p and p["type"] == "number":
                d[b] = p[a]
        if "max_items" in p:
            d["maxItems"] = p["max_items"]
        if p.get("help"):
            d["description"] = p["help"]
        return d
    names = sorted(cat["components"]) + sorted(a for c in cat["components"].values() for a in c["aliases"])
    branches = []
    for n, c in sorted(cat["components"].items()):
        req = [k for k, p in c["params"].items() if p["required"]]
        branches.append({"if": {"properties": {"template": {"enum": [n] + c["aliases"]}}},
                         "then": {"required": req, "properties": {k: prop(p) for k, p in c["params"].items()}}})
    common = {"template": {"enum": names}, "say": {"type": "string", "minLength": 1}, "act": {"type": "integer", "minimum": 1},
              "chapter_title": {"type": "string"}}
    for k, d in cat["directives"].items():
        common[k] = ({"enum": d["options"]} if d["type"] == "select" else {"type": {"text": "string", "list": ["array", "object", "string"], "object": ["object", "string", "boolean"], "boolean": "boolean", "number": "number"}[d["type"]]})
        common[k]["description"] = d["help"]
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": f"khordegir/{cat['style']}/video.schema.json",
        "title": f"Khordegir video.yaml — style {cat['style']} {cat['version']}",
        "type": "object", "required": ["title", "style", "slides"],
        "properties": {
            "title": {"type": "string"}, "style": {"const": cat["style"]}, "theme": {"type": "string"},
            "chapters": {"type": "array", "items": {"type": "object", "properties": {"title": {"type": "string"}, "short": {"type": "string"}, "image": {"type": "string"}}}},
            "slides": {"type": "array", "minItems": 1, "items": {"type": "object", "required": ["template", "say"], "properties": common, "allOf": branches}},
            **{k: {} for k in cat["project_defaults"]},
        },
    }


# ------------------------------------------------------------------ lint
_FA = "\u0600-\u06FF\u200c"
_FA_DIG = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _words(s: str) -> List[str]:
    t = str(s or "").lower().replace("’", "'").replace("ي", "ی").replace("ك", "ک").translate(_FA_DIG)
    t = re.sub(r"[\u064B-\u065F\u0670]", "", t).replace("\u200c", "")
    t = re.sub(r"[\u060C\u061B\u061F\u066A-\u066C\u06D4]", " ", t)
    return re.sub(r"[^a-z0-9' " + _FA + r"-]+", " ", t).replace("-", " ").split()


def _in_say(phrase: str, say: str) -> bool:
    sw = _words(say)
    return all(any(w == p or w.startswith(p) or (len(p) > 2 and p in w) for w in sw) for p in _words(phrase)) if _words(phrase) else True


def lint_style(doc: Dict[str, Any], cat: Optional[Dict[str, Any]] = None) -> List[Tuple[int, str, str]]:
    """Style-level checks on top of lint.lint_video: allowed components, param limits, sfx, devices, structure."""
    issues: List[Tuple[int, str, str]] = []
    try:
        cat = cat or build_catalog(str(doc.get("style")))
    except ValueError as e:
        return [(0, "ERROR", str(e))]
    sfx_ok = set(cat["sfx"]["engine"]) | set(cat["sfx"]["foley_cue_sheet"])
    slides = [s for s in doc.get("slides") or [] if isinstance(s, dict)]
    subs, freezes, prev_ch, prev_open = 0, 0, None, False
    for i, s in enumerate(slides, start=1):
        comp = resolve_component(cat, s.get("template"))
        say = str(s.get("say") or "")
        if comp is None:
            issues.append((i, "ERROR", f"template '{s.get('template')}' is not part of style {cat['style']} (allowed: {', '.join(sorted(cat['components']))})"))
            continue
        for k, p in cat["components"][comp]["params"].items():
            v = s.get(k)
            if v is None:
                continue
            if "options" in p and p["type"] == "string" and str(v) not in [str(o) for o in p["options"]]:
                issues.append((i, "ERROR", f"{comp}.{k} = '{v}' (expected {' | '.join(map(str, p['options']))})"))
            if p["type"] == "number":
                try:
                    fv = float(str(v).replace(",", ""))
                    if "min" in p and fv < p["min"] or "max" in p and fv > p["max"]:
                        issues.append((i, "WARN", f"{comp}.{k} = {v} outside {p.get('min')}–{p.get('max')}"))
                except ValueError:
                    pass
            if "max_len" in p and isinstance(v, str) and len(re.sub(r"[*_~]", "", v)) > p["max_len"]:
                issues.append((i, "WARN", f"{comp}.{k} is {len(v)} chars (max {p['max_len']})"))
            if "max_items" in p and isinstance(v, list) and len(v) > p["max_items"]:
                issues.append((i, "WARN", f"{comp}.{k} has {len(v)} items (max {p['max_items']})"))
        for dk, dd in cat["directives"].items():
            if dd.get("type") == "select" and dd.get("options") and s.get(dk) not in (None, "") and str(s.get(dk)) not in [str(o) for o in dd["options"]]:
                issues.append((i, "ERROR", f"{dk} = '{s.get(dk)}' is not part of style {cat['style']} (expected {' | '.join(dd['options'])})"))
        for x in s.get("sfx") or []:
            if isinstance(x, dict) and x.get("type") and x["type"] not in sfx_ok:
                issues.append((i, "WARN", f"sound cue '{x['type']}' is not in the {cat['style']} sound list"))
        fz = s.get("cine_freeze")
        if fz:
            freezes += 1
            w = fz.get("word") if isinstance(fz, dict) else fz
            if w and not _in_say(str(w), say):
                issues.append((i, "ERROR", f"cine_freeze word '{w}' is not in the narration (say)"))
        sb = s.get("cine_subscribe")
        if sb:
            subs += 1
            w = sb.get("word") if isinstance(sb, dict) else None
            if w and not _in_say(str(w), say):
                issues.append((i, "ERROR", f"cine_subscribe word '{w}' is not in the narration (say)"))
        for key in [k for k in s if k == "at" or k.endswith("_at")]:
            w = s.get(key)
            if isinstance(w, str) and w and not re.fullmatch(r"\s*\d+(\.\d+)?\s*s?\s*", w) and not _in_say(w, say):
                issues.append((i, "WARN", f"{key} '{w}' is not a word of the narration — timing falls back to a default"))
        for lk in ("items", "events", "panels", "marks"):
            for it in (s.get(lk) if isinstance(s.get(lk), list) else []):
                w = it.get("at") if isinstance(it, dict) else None
                if isinstance(w, str) and w and not _in_say(w, say):
                    issues.append((i, "WARN", f"{lk}[].at '{w}' is not a word of the narration — timing falls back to a default"))
        for w in (s.get("reveal_words") if isinstance(s.get("reveal_words"), list) else []):
            if isinstance(w, str) and w and not _in_say(w, say):
                issues.append((i, "WARN", f"reveal_words '{w}' is not a word of the narration"))
        ch = s.get("chapter_title")
        opener = comp in ("chapter_map", "chapter_card", "chapter_title")
        if ch and prev_ch is not None and ch != prev_ch and not opener and not prev_open:
            issues.append((i, "INFO", f"chapter '{ch}' starts without a chapter_map (mode enter)"))
        prev_ch, prev_open = ch or prev_ch, opener
    if subs > 1:
        issues.append((0, "WARN", f"cine_subscribe used {subs} times (once per video)"))
    if freezes > 2:
        issues.append((0, "WARN", f"cine_freeze used {freezes} times (max 2)"))
    if slides and resolve_component(cat, slides[-1].get("template")) != "end_screen":
        issues.append((len(slides), "INFO", "last beat is not an end_screen"))
    st_full = load_style(cat["style"])
    issues.extend(lint_retention(slides, st_full.get("storytelling") or {}))
    if st_full.get("publish"):
        issues.extend(lint_publish(doc, slides, (st_full["publish"].get("lint") or {})))
    pacing = st_full.get("pacing")
    if pacing:
        issues.extend(lint_pacing(slides, pacing, cat))
        photo = set(pacing.get("photo_templates") or ["viral_podcast"])
        vp = sum(1 for s in slides if resolve_component(cat, s.get("template")) in photo)
        if slides and vp / len(slides) < 0.2:
            issues.append((0, "INFO", f"photo beats ({', '.join(sorted(photo))}) are {vp}/{len(slides)} (aim ≥ 35%)"))
        return issues
    vp = sum(1 for s in slides if resolve_component(cat, s.get("template")) == "viral_podcast")
    if slides and vp / len(slides) < 0.2:
        issues.append((0, "INFO", f"viral_podcast is {vp}/{len(slides)} beats (aim ≥ 35%)"))
    return issues


# ------------------------------------------------------------------ viral-editor pacing (styles with a `pacing` block)
def _has_event(s: Dict[str, Any]) -> bool:
    """Does the beat change on screen after it opens (a word-timed event, a slam, a list that builds…)?"""
    if s.get("cine_slam") or s.get("cine_freeze") or s.get("cine_tease") or s.get("reveal_words") or s.get("shot"):
        return True
    if any(k == "at" or k.endswith("_at") for k in s):
        return True
    for lk in ("items", "events", "panels", "marks", "options", "rows", "messages", "labels", "chapters"):
        v = s.get(lk)
        if isinstance(v, list) and len(v) >= 2:
            return True
    return str(s.get("template") or "") in ("kinetic_words", "kinetic_text", "stat_counter", "number_morph", "true_false", "but_wait",
                                            "question_hook", "chapter_title", "chapter_progress", "versus_split", "quote_cinematic", "map_pin")


def lint_pacing(slides: List[Dict[str, Any]], pc: Dict[str, Any], cat: Dict[str, Any]) -> List[Tuple[int, str, str]]:
    """Viral-editor pacing: hook change within ~3 s, no static beat longer than ~6.5 s, a pattern interrupt every
    20–40 s, but_wait budget. Timing = narration at 150 wpm (same clock as the reel)."""
    out: List[Tuple[int, str, str]] = []
    if not slides:
        return out
    hook = float(pc.get("hook_change_s", 3))
    first = _secs(slides[0])
    if first > hook + 3.5 and not _has_event(slides[0]):
        out.append((1, "WARN", f"pacing: beat 1 holds one picture for ~{first:.0f} s — the hook needs a visual change within {hook:.0f} s (split the beat, add a cine_slam or use kinetic_words)"))
    mx = float(pc.get("beat_max_s_without_event", 6.5))
    inter = set(pc.get("interrupt_templates") or [])
    gap_hi = float((pc.get("interrupt_every_s") or [20, 40])[1])
    t, last = 0.0, 0.0
    waits = 0
    for i, s in enumerate(slides, start=1):
        d = _secs(s)
        comp = resolve_component(cat, s.get("template")) or str(s.get("template") or "")
        if d > mx and not _has_event(s):
            out.append((i, "INFO", f"pacing: ~{d:.0f} s on one static picture — viral pacing changes the picture every 2–4 s (split the beat or add an `*_at` event / cine_slam)"))
        if comp == "but_wait":
            waits += 1
        if comp in inter or s.get("cine_slam") or s.get("cine_freeze"):
            if t - last > gap_hi:
                out.append((i, "WARN", f"pacing: ~{t - last:.0f} s without a pattern interrupt before beat {i} (aim every 20–40 s)"))
            last = t + d
        t += d
    if t - last > gap_hi and t > gap_hi:
        out.append((len(slides), "WARN", f"pacing: the last ~{t - last:.0f} s run without a pattern interrupt"))
    if waits > int(pc.get("but_wait_max", 3)):
        out.append((0, "WARN", f"but_wait used {waits} times (max {pc.get('but_wait_max', 3)} — it stops working when it is expected)"))
    return out


# ------------------------------------------------------------------ retention storytelling (checkable part)
_PROMISE = re.compile(r"\b(by the end|later (in this|on|we|you)|you'?ll (see|find out|learn|know)|we'?ll (see|get to|find|look)|stay (with me|to the end)|"
                      r"coming up|in a (minute|moment)|wait (until|till)|i'?ll show you|keep that in mind|the answer comes|hold that thought)\b"
                      r"|تا آخر|تا پایان|در ادامه|جلوتر|بعداً|بعدا|می‌بینی|میبینی|خواهی دید|نشانت می‌دهم|نشونت میدم|صبر کن تا", re.I)
_REHOOK = re.compile(r"\b(but wait|but here'?s|here'?s the (twist|catch|thing|strange part)|plot twist|turns out|and yet|until)\b"
                     r"|صبر کن|اما نکته|ولی نکته|اما ماجرا|پیچش|معلوم شد|اما…|ولی…", re.I)
_LOOP = re.compile(r"\b(next|but|wait|that'?s where|that brings us|which raises|so why|what happens)\b"
                   r"|بعدی|اما|ولی|صبر|پس چرا|چه می‌شود|چی میشه|می‌رسیم به", re.I)
_TAGS_REHOOK = {"re-hook", "rehook", "open-loop", "question", "twist", "callback", "payoff-promise", "last-tip-tease"}


def _secs(s: Dict[str, Any]) -> float:
    if s.get("reel_duration"):
        return float(s["reel_duration"])
    say = str(s.get("say") or "")
    return max(3.0, len(say.replace("(pause)", " ").split()) / 2.5 + 0.45 + 1.4 * say.count("(pause)"))


def _tag(s: Dict[str, Any]) -> str:
    return str(s.get("retention") or "").strip().lower()


def lint_retention(slides: List[Dict[str, Any]], st: Dict[str, Any]) -> List[Tuple[int, str, str]]:
    """WARNs for the checkable retention rules: hook length, payoff promise in the first beats, an open loop at the end
    of every chapter, and a re-hook device at least every ~90 s (narration timing at 150 wpm, like the reel)."""
    if not slides:
        return []
    cfg = st.get("lint") or {}
    hook_max, promise_n, gap_max = float(cfg.get("hook_max_s", 40)), int(cfg.get("promise_within_beats", 10)), float(cfg.get("rehook_max_gap_s", 90))
    out: List[Tuple[int, str, str]] = []
    # hook = beats before the first chapter change or the first chapter_map / chapter_card
    first_ch = slides[0].get("chapter_title")
    hook_end = len(slides)
    for i, s in enumerate(slides[1:], start=2):
        if s.get("template") in ("chapter_map", "chapter_card", "chapter_overview", "chapter_title") or (s.get("chapter_title") and s.get("chapter_title") != first_ch):
            hook_end = i - 1
            break
    hook_s = sum(_secs(s) for s in slides[:hook_end])
    if hook_s > hook_max:
        out.append((hook_end, "WARN", f"retention: the hook (beats 1–{hook_end}) runs ~{hook_s:.0f} s — keep it under {hook_max:.0f} s"))
    if not any(_tag(s) == "payoff-promise" or _PROMISE.search(str(s.get("say") or "")) for s in slides[:promise_n]):
        out.append((1, "WARN", f"retention: no payoff promise in the first {promise_n} beats (name the best later moment, truthfully)"))
    # chapter endings
    for i in range(1, len(slides)):
        a, b = slides[i - 1], slides[i]
        if a.get("chapter_title") and b.get("chapter_title") and a.get("chapter_title") != b.get("chapter_title") and a.get("chapter_title") != first_ch:
            say = str(a.get("say") or "")
            if not ("?" in say or "؟" in say or str(a.get("template") or "") in ("but_wait", "question_hook") or _tag(a) in ("open-loop", "question") or a.get("cine_tease") or _LOOP.search(say)):
                out.append((i, "WARN", f"retention: chapter '{a.get('chapter_title')}' ends without an open loop / question beat"))
    # re-hook gaps
    t, last_t, last_i = 0.0, 0.0, 1
    for i, s in enumerate(slides, start=1):
        say = str(s.get("say") or "")
        dev = ("?" in say or "؟" in say or s.get("template") in ("but_wait", "question_hook", "true_false", "chapter_title") or s.get("cine_tease") or s.get("cine_freeze") or _tag(s) in _TAGS_REHOOK or _REHOOK.search(say)
               or (s.get("template") == "chapter_map" and str(s.get("mode") or "") == "enter"))
        if dev:
            if t - last_t > gap_max:
                out.append((i, "WARN", f"retention: ~{t - last_t:.0f} s without a re-hook device (beats {last_i}–{i}); add a question, cine_tease or \"but wait\" every 60–90 s"))
            last_t, last_i = t, i
        t += _secs(s)
    if t - last_t > gap_max:
        out.append((len(slides), "WARN", f"retention: the last ~{t - last_t:.0f} s run without a re-hook device (beats {last_i}–{len(slides)})"))
    return out


# ------------------------------------------------------------------ publish-ready rules (styles with a `publish` block)
_NUM_WORDS = re.compile(r"\b(\d[\d,.]*|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|fifty|hundred|thousand|million|billion|trillion)\b"
                        r"|[۰-۹]|یک|دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده|صد|هزار|میلیون|میلیارد", re.I)


def lint_publish(doc: Dict[str, Any], slides: List[Dict[str, Any]], cfg: Dict[str, Any]) -> List[Tuple[int, str, str]]:
    """WARNs for the checkable publish rules (style.json `publish.lint`): a number or shock in the first 3 s, an open
    question in the hook, one mid-video subscribe nudge at 30–60 %, an end_screen with 2 videos, 3 title options
    (<= 60 chars), thumbnail text <= 4 words, sources in the metadata, 3 Shorts, plain sentences, and no loaded words
    on a `youtube.political` video. Runtime-dependent checks only run on videos of `min_runtime_s` or longer."""
    out: List[Tuple[int, str, str]] = []
    if not slides:
        return out
    secs = [_secs(s) for s in slides]
    total = sum(secs)
    full = total >= float(cfg.get("min_runtime_s", 180))
    # hook formula: number / shock in the first 3 s, then an open question before the first chapter
    first = slides[0]
    numt = set(cfg.get("number_templates") or [])
    if not (_NUM_WORDS.search(str(first.get("say") or "")) or str(first.get("template")) in numt or first.get("cine_slam")):
        out.append((1, "WARN", "publish: the hook needs a number or a shock in the first 3 s (say a number in beat 1, or open on vote_tally / big_number / stat_counter / a cine_slam)"))
    hook = []
    for s in slides:
        if hook and (s.get("chapter_title") != slides[0].get("chapter_title") or s.get("template") in ("chapter_title", "chapter_map", "chapter_overview")):
            break
        hook.append(s)
    if not any("?" in str(s.get("say") or "") or "؟" in str(s.get("say") or "") or _tag(s) == "open-loop" for s in hook):
        out.append((len(hook), "WARN", "publish: the hook asks no open question (add the question the video answers, with a `?`, before the first chapter)"))
    # subscribe nudge
    subs = [i for i, s in enumerate(slides) if s.get("template") == "subscribe_nudge" or s.get("cine_subscribe")]
    lo, hi = (cfg.get("subscribe_window") or [0.3, 0.6])[:2]
    if full and not subs:
        out.append((0, "WARN", f"publish: no mid-video subscribe nudge (add one subscribe_nudge beat, or cine_subscribe, at {int(lo * 100)}–{int(hi * 100)}% of the runtime)"))
    for i in subs[:1]:
        pos = sum(secs[:i]) / total if total else 0
        if full and not (lo <= pos <= hi):
            out.append((i + 1, "WARN", f"publish: the subscribe nudge sits at {round(pos * 100)}% of the runtime (aim {int(lo * 100)}–{int(hi * 100)}%; 40–50% is best)"))
    if len(subs) > 1:
        out.append((subs[1] + 1, "WARN", f"publish: {len(subs)} subscribe nudges (use exactly one)"))
    # end screen with 2 related videos
    last = slides[-1]
    need = int(cfg.get("end_screen_videos", 2))
    if full and last.get("template") != "end_screen":
        out.append((len(slides), "WARN", "publish: the last beat should be an end_screen (comment question + 2 related videos + subscribe)"))
    elif last.get("template") == "end_screen" and full and len([v for v in (last.get("videos") or []) if v]) < need:
        out.append((len(slides), "WARN", f"publish: the end_screen shows {len(last.get('videos') or [])} video(s) — give it {need} related videos"))
    # plain words
    mx = int(cfg.get("sentence_max_words", 34))
    for i, s in enumerate(slides, start=1):
        for sent in re.split(r"(?<=[.!?؟])\s+", str(s.get("say") or "")):
            if len(sent.split()) > mx:
                out.append((i, "WARN", f"publish: a {len(sent.split())}-word sentence — a general audience needs short sentences (max ~{mx} words)"))
                break
    yt = doc.get("youtube") if isinstance(doc.get("youtube"), dict) else None
    if yt is None:
        return out
    # loaded words on political topics
    if yt.get("political") in (True, "true", "yes"):
        lw = [w.lower() for w in cfg.get("loaded_words") or []]
        rx = re.compile(r"\b(" + "|".join(map(re.escape, lw)) + r")\b", re.I) if lw else None
        if rx:
            for i, s in enumerate(slides, start=1):
                for key in ("say", "text", "title", "caption", "sub", "question"):
                    m = rx.search(str(s.get(key) or ""))
                    if m:
                        out.append((i, "WARN", f"publish: loaded word '{m.group(0)}' in {key} on a political video — keep the framing neutral (attribute claims, give each side)"))
                        break
            for t in [yt.get("title")] + list(yt.get("alternate_titles") or []):
                m = rx.search(str(t or ""))
                if m:
                    out.append((0, "WARN", f"publish: loaded word '{m.group(0)}' in the title '{t}'"))
    # titles + thumbnail
    titles = [t for t in [yt.get("title")] + list(yt.get("alternate_titles") or []) if t]
    if len(titles) < int(cfg.get("titles_min", 3)):
        out.append((0, "WARN", f"publish: {len(titles)} title option(s) — write {cfg.get('titles_min', 3)} (youtube.title + alternate_titles) with a curiosity gap"))
    for t in titles:
        if len(str(t)) > int(cfg.get("title_max", 60)):
            out.append((0, "WARN", f"publish: title '{t}' is {len(str(t))} characters (max {cfg.get('title_max', 60)})"))
    th = yt.get("thumbnail") if isinstance(yt.get("thumbnail"), dict) else {}
    tw = len(str(th.get("text") or "").split())
    if tw > int(cfg.get("thumbnail_words_max", 4)):
        out.append((0, "WARN", f"publish: thumbnail text has {tw} words (max {cfg.get('thumbnail_words_max', 4)})"))
    # sources + shorts
    if not (doc.get("sources") or "sources" in str(yt.get("description") or "").lower()):
        out.append((0, "WARN", "publish: no sources — list every URL in `sources:` and in the description's Sources section"))
    if full and len(yt.get("shorts") or []) < int(cfg.get("shorts_min", 3)):
        out.append((0, "WARN", f"publish: {len(yt.get('shorts') or [])} Short(s) in youtube.shorts — plan {cfg.get('shorts_min', 3)} (15–45 s each)"))
    return out


# ------------------------------------------------------------------ version lock
def lock_hashes(cat: Dict[str, Any]) -> Dict[str, str]:
    files = list(ENGINE_FILES) + [f"templates/{n}/template.js" for n in sorted(cat["components"])]
    out = {}
    for rel in files:
        p = PKG / rel
        if p.is_file():
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
    return out


def check_lock(name: str = DEFAULT_STYLE) -> List[str]:
    st = load_style(name)
    cur = lock_hashes(build_catalog(name))
    lock = st.get("lock") or {}
    if not lock:
        return [f"style {name} has no lock yet — run: python3 -m khordegir catalog --freeze"]
    bad = [f"{k}: frozen {v}, now {cur.get(k, 'missing')}" for k, v in lock.items() if cur.get(k) != v]
    return bad


def freeze(name: str = DEFAULT_STYLE) -> Dict[str, str]:
    p = style_dir(name) / "style.json"
    st = json.loads(p.read_text(encoding="utf-8"))
    st["lock"] = lock_hashes(build_catalog(name))
    p.write_text(json.dumps(st, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return st["lock"]


# ------------------------------------------------------------------ master prompt (generated, never hand-edited)
def _param_line(k: str, p: Dict[str, Any]) -> str:
    s = k + ("*" if p["required"] else "")
    if "options" in p:
        s += " (" + "|".join(map(str, p["options"])) + ")"
    elif "min" in p or "max" in p:
        s += f" ({p.get('min', '')}–{p.get('max', '')})"
    if "max_len" in p:
        s += f" ≤{p['max_len']} chars"
    return s


# Calm cinema (PRINCIPLES.md → "Calm cinema", khordegir/calm.py, stage/calm.js): the VIDEO.YAML shape for calm episodes
CALM_CINEMA_PROMPT = [
    "CALM CINEMA (engine option — NOT the Asho History default since 2027-01-01) — use this shape only when the playlist is a calm "
    "series (series type 'calm') or the owner asks for a calm episode: "
    "drop `style:` and every viral device (sfx, cine_*, kinetic text, subscribe nudge, re-hooks, end screen) and write:", "",
    "```yaml",
    "edit_style: calm                   # slow eased camera, cross-dissolving shots, gentle transitions, ambient life",
    "transition: auto                   # rotates dissolve / warm-dissolve / blur-dissolve / push-dissolve; dip-warm at chapters",
    "film_grain: true",
    "slides:",
    "  - template: viral_podcast        # or photo_beat; one beat = 15–30 s of calm narration (~110 wpm)",
    "    act: 2",
    "    chapter_title: \"GETTING THE HOUSE READY\"",
    "    chapter_card: {number: \"II\", title: \"Getting the house ready\"}   # first beat of each chapter only; no other on-screen text",
    "    say: \"In the last days before Christmas, the village begins to prepare.\"",
    "    photo: img/b009-holly-snow.jpg   # = the first photo shot (thumbnails, stills)",
    "    shots:                         # the picture changes every 8–14 s: 2 shots for 15–28 s, 3 above",
    "      - {photo: img/b009-holly-snow.jpg, move: pull-out, focus: [28, 58]}   # focus = the detail, % of the picture",
    "      - {video: img/clips/snowfall.webm, move: push-in}                     # muted PD/CC clip, never film/TV",
    "    ambient: [snow]                # snow · dust · embers · mist · frost · hearth · candle (what fits the scene)",
    "```", "",
    "Moves: push-in, pull-out, pan-left/right, tilt-up/down, drift-left/right, traverse-left/right (a full journey across a wide painting — "
    "use its whole high-resolution image), traverse-up/down (a tall page); never the same move twice in a row. Pictures: public-domain / CC "
    "paintings and photos first, large originals for push-ins and traverses. Clips: only public-domain or free-licence footage (Wikimedia "
    "Commons, Internet Archive / Prelinger, Pexels / Pixabay), logged in img/LICENSES.md — never clips from films or TV, not even short "
    "\"fair use\" ones (YouTube's Content ID claims or blocks them).", "",
]


# Authentic host + variety (PRINCIPLES.md #26–#30, #33–#35, channel.yaml `authenticity:`, khordegir/authenticity.py): an on-camera
# host with his own voice and angle keeps the channel out of YouTube's "reused / inauthentic content" bucket.
AUTHENTIC_HOST_PROMPT = [
    "AUTHENTIC HOST — every Asho History episode (debate, documentary and calm; the lint WARNs on the checkable parts, docs/authenticity.md):",
    "1. Hook first, and strong: the FIRST sentence (the first 3 s) is the contested claim (debate format) — or a startling true fact, a "
    "primary-source quote, a mystery question or a vivid high-stakes moment. Never a greeting, a reflection or a bland setup in its place. "
    "Variety applies to the hook's TYPE, never its strength.",
    "2. Sign-on right after the hook, within ~20–30 s: one short line with the host's FIRST NAME only — \"I'm Dariush, and this is "
    "Asho History.\" (variations allowed: \"This is Asho History, and I'm Dariush.\"). Never a surname, city or other personal details; "
    "never before the hook.",
    "3. Face on camera: Dariush shows his face. Put a `host_cam` beat (his recorded camera clip: fullframe, pip or split \"host vs "
    "evidence\") at least on the hook / sign-on, the key verdicts and the closing question. Thumbnails may use his own real photo "
    "(`thumbnail.face: host-photo`); NEVER an AI-generated likeness of him.",
    "4. An active host, not an encyclopedia narrator: Dariush talks to the viewer (\"you\", \"I\", \"we\") and argues. Reasoned "
    "judgements and the verdict are always clearly apart from sourced fact: \"Herodotus says more than five million. I don't buy it — "
    "and here's the evidence.\" Never an opinion on current politics or living leaders, never an invented personal experience.",
    "5. Original synthesis: give the episode its own angle and at least one primary-source or lesser-known detail (log it in "
    "FACT-AUDIT.md). Never re-narrate an encyclopedia article.",
    "6. Variety in form: rotate the hook type, the title pattern, the thumbnail composition and the chapter structure; never the same "
    "as the previous episode (see PREVIOUS EPISODE in the channel context).",
    "7. Voice and pictures: the host records every published episode in his own voice (no stock / default TTS voices). Real PD/CC "
    "archive first; a famous picture already used in 2 episodes needs another view or detail; AI only for symbolic scenes; no generic "
    "stock footage.",
    "8. Iran-related episodes ONLY (the content is about Iran / Persia — never bring Iran into other topics): the host openly defends "
    "Iran's history from his declared proud, pro-Iran perspective; every claim sourced in FACT-AUDIT.md; the strongest opposing "
    "argument stated fairly and answered with evidence; nothing invented or exaggerated; never an insult to another nation, ethnicity "
    "or faith; history only, not current politics.",
    "9. Record it in VIDEO.YAML (top level) and the thumbnail:", "",
    "```yaml",
    "episode_format: debate            # the channel default (NOT `format:` — that key is the aspect ratio)",
    "authenticity:",
    "  opening: contested-claim        # contested-claim · startling-fact · source-quote · mystery-question · vivid-moment (+ contradiction in One Past, Two Memories)",
    "  angle: \"Why three nations still claim the same poet\"   # one line: this episode's own angle",
    "debate:",
    "  claim: \"Rumi was Turkish.\"",
    "  sides: [\"Turkey: he lived, taught and is buried in Konya\", \"Iran / Afghanistan: he was born in Balkh and wrote in Persian\"]",
    "  verdict: \"A Persian poet of the Persianate world who made Anatolia his home\"",
    "  closing_question: \"Rumi — Persian poet or Turkish saint? Pick a side in the comments.\"   # last line = pinned comment",
    "  shorts: [\"beats 1–4: the claim\", \"beats 20–24: the manuscript\", \"beats 60–63: the verdict\"]",
    "stance: {iran_related: true, opposing_view: \"He spent his adult life in Konya\", answer: \"His works are in Persian; Balkh sources\"}",
    "youtube:",
    "  thumbnail: {file: thumbnail.jpg, text: \"WHOSE POET?\", concept: \"…\", composition: host-vs-evidence, face: host-photo}",
    "slides:",
    "  - template: host_cam             # the host on camera (his own recorded clip; audio stays the mic narration)",
    "    say: \"Rumi was Turkish. That's what millions believe. [pause] I'm Dariush, and this is Asho History.\"",
    "    clip: cam/hook.mp4",
    "    mode: fullframe                # fullframe · pip · split",
    "```", "",
    "Strong hook + sign-on (GOOD):",
    "  \"Three countries claim the same poet. Only one of them is right. [pause] I'm Dariush, and this is Asho History.\"",
    "Weak or bland (BAD): \"Welcome back to Asho History. Today we talk about Rumi.\" · \"Long ago, there lived a great poet.\" · "
    "\"I've always loved poetry.\" (a reflection instead of the hook) · \"You WON'T BELIEVE who Rumi really was!\" (a clickbait lie).",
    "Before you answer, check the AUTHENTICITY CHECKLIST (channel context) item by item.", "",
]


# Viral packaging gate (PRINCIPLES.md #36, channel.yaml authenticity.checklist, khordegir/debate.py packaging_issues): the output
# section every package carries so the lint can check it before the episode is merged.
VIRAL_GATE_PROMPT = [
    "VIRAL PACKAGING GATE — every episode passes it before merge; write it as section 12 of your answer (it is saved in package.md "
    "and the lint checks the headings and counts):",
    "1. TREND PROOF: the trend the topic ties to (verified, within ~10 days: a film, a show, an anniversary, a news story, a search "
    "spike — with its date and link) OR the evergreen evidence (breakout videos on small channels with views / subscriber ratio). "
    "Either way, cite at least 2 cases from the repo's small-channel research as `research:<key>` (keys in "
    "`khordegir-studio/research/breakouts.yaml`; read `research/patterns.md` and the topic's row in "
    "`research/history-on-trial-scoring.md` first), each with one line on what you borrow — the title shape, hook move, thumbnail "
    "idea or topic demand — never the words or the image (PRINCIPLES.md #38).",
    "2. TITLE CANDIDATES: at least 10 titles, each scored 1–5 on dispute clarity, curiosity gap, trend keyword first, ≤ 60 characters "
    "and no clickbait lie (total /25); then `TOP 3:` with their scores.",
    "3. THUMBNAIL CONCEPTS: 3 concepts (2–4 words, one strong focal image, high contrast, the host's real face where suitable, readable "
    "at phone size), then `PICK: <n>` and one line why. Title and thumbnail complement each other — never repeat the same words.",
    "4. HOOK VARIANTS: 3 versions of the first 3–5 seconds, then `PICK: <n>` and why; the first 30 s pay off the title's promise.",
    "5. RETENTION PASS: the re-hook line of each chapter, the open loop to the verdict, and any stretch over ~20 s without a new "
    "question, twist or image (fix it).",
    "6. VISUAL PASS: a fresh image every few seconds, the first 60 s densest; say when the contact sheet (`khordegir stills`) was reviewed.",
    "7. PERFECT HOOK CHECKLIST (PRINCIPLES.md #37 — a perfect hook triggers an emotion): score each of the 3 hook variants against "
    "the 12 items (`NN/12`) and pick the best; then list all 12 items for the picked hook, each marked ✔ with a one-line "
    "justification: (1) Emotion — name the target emotion(s): outrage/injustice, disbelief, awe, fear, pride, curiosity — and the "
    "line must actually trigger it; (2) First 1–3 s — a concrete image, number, name or primary-source quote, no greeting, no "
    "setup, no \"today we…\"; (3) challenges a belief the viewer holds (\"You were taught X. The evidence says otherwise.\"); "
    "(4) Stakes — why it matters to the viewer (identity, fairness, the truth about their own history); (5) Open loop — a question "
    "left unanswered until the verdict; (6) pays off the title and thumbnail promise within ~30 s, complementing not repeating "
    "them; (7) specific and vivid — dates, names, numbers, sensory detail; (8) tight — the first spoken line ≤ ~20 words / ~5 s, "
    "the whole hook ≤ ~30 s before the sign-on; (9) tension / contrast — two sides or two sharply opposed facts; (10) visual "
    "sync — the first frame shows the hook's subject with motion, the host on camera with eye contact for the claim; (11) true "
    "and sourced (FACT-AUDIT.md), no exaggeration; (12) delivery note — pace, a pause before the reveal, emphasis words marked.", "",
]


def master_prompt(name: str = DEFAULT_STYLE) -> str:
    if load_style(name).get("prompt"):
        return _master_prompt_v2(name)
    cat = build_catalog(name)
    ex_path = style_dir(name) / "examples.yaml"
    examples = ex_path.read_text(encoding="utf-8").strip() if ex_path.is_file() else ""
    core = {n: c for n, c in cat["components"].items() if c["tier"] == "core"}
    extra = {n: c for n, c in cat["components"].items() if c["tier"] != "core"}
    L: List[str] = []
    L += [f"# Khordegir Studio — Master Prompt · style `{cat['style']}` v{cat['version']} (paste into Google AI Studio / Gemini)", "",
          "<!-- GENERATED by `python3 -m khordegir prompt` from khordegir/styles/" + cat["style"] + "/ + templates/*/schema.json. Do not edit by hand. -->", "",
          "Copy everything below the line into https://aistudio.google.com (a Gemini model, free tier is fine). Replace the",
          "three `<<…>>` fields first. Save Gemini's whole answer as `package.md`, then run",
          "`python3 -m khordegir new <name> --from package.md` (or paste it into Creator Quest → \"Generate your package\").",
          "If `khordegir lint` reports errors, use the REPAIR PROMPT at the end of this file.", "", "---", "",
          "You are the head writer, creative director and YouTube strategist for a faceless, voice-only English video-essay",
          "channel (style: Johnny Harris / Vox / Diary of a CEO clips — cinematic photos, kinetic typography, no presenter on",
          "camera). Produce the COMPLETE publishing package for ONE video. The video is assembled AUTOMATICALLY from your",
          f"VIDEO.YAML by a fixed animation kit (`style: {cat['style']}`): you only choose components and fill their fields —",
          "never describe animations, never invent components or fields.", "",
          "TOPIC: <<your topic or rough idea>>", "AUDIENCE & LENGTH: <<e.g. English learners 18–35, 8–12 minutes>>",
          "CHANNEL VOICE: <<e.g. calm, curious, evidence-based, warm>>", "", "Rules",
          "- Every fact, number or study must be real and attributable; put the source in the beat's `source` field.",
          "  If unsure, say so in the narration (\"one small study suggests…\"). Never invent quotes.",
          "- Narration is spoken English, short sentences, 8–30 words per beat (~3–10 s at 150 wpm). 70–110 beats for",
          "  10–12 minutes. Use \"(pause)\" for a deliberate silence. The first 5 beats are the hook (concrete scene, tension,",
          "  question). No \"in this video\".",
          "- Images: every photo field uses `img/bNNN-short-slug.jpg` where NNN is the beat number (3 digits). Visual density",
          "  (PRINCIPLES #20): a fresh, relevant picture on nearly every beat — never the same photo on 2 beats in a row and no",
          "  photo on more than 2 beats (a reused photo keeps its first name). Pictures are AI illustrations of symbolic or",
          "  reconstructed scenes: no real people's likenesses, no logos or brand marks, no copyrighted artwork.",
          "- Every slide shows a visible image (no empty text cards; a backdrop behind text is dimmed at most 0.55; chapter_map",
          "  tiles always have photos). Circles only on real evidence (PRINCIPLES #22): a zoom ring / spotlight only on a real,",
          "  sourced document or photo of the thing discussed, logged as real in img/LICENSES.md with a `source:`; otherwise",
          "  `ring: false`. Counters never wait on the timeline: final numbers visible within ~0.6 s."]
    L += ["- " + r for r in cat["rules"]]
    story = load_style(cat["style"]).get("storytelling") or {}
    if story.get("rules"):
        L += ["", f"{story.get('title', 'Retention storytelling')} (the script's job — the animation kit can't fix a flat script)"]
        L += [f"{n}. {r}" for n, r in enumerate(story["rules"], start=1)]
        if story.get("retention_map"):
            L += ["- " + story["retention_map"]]
        lc = story.get("lint") or {}
        L += [f"- Tag a beat with `retention: <device>` when it carries one. The studio's lint warns when the hook runs over {lc.get('hook_max_s', 40)} s, "
              f"there is no payoff promise in the first {lc.get('promise_within_beats', 10)} beats, a chapter ends without an open loop / question, "
              f"or more than {lc.get('rehook_max_gap_s', 90)} s pass without a re-hook device."]
    L += ["", "Output EXACTLY these sections, in this order, with these headings (the studio parses them):", "",
          "## 1. ANGLE", "One paragraph: the angle, why it is clickable, the promise to the viewer.", "",
          "## 2. TITLES", "Five numbered title options (≤ 60 characters), then `BEST: <n>` and one line why.", "",
          "## 3. HOOK", "The first 15 seconds as narration, plus one line on what the viewer sees.", "",
          "## 4. VIDEO.YAML", "One fenced block that starts with ```yaml and is valid YAML in this exact shape:", "",
          "```yaml", "title: \"<best title>\"", f"style: {cat['style']}", "theme: mazda-media",
          "chapters:                          # one per chapter, in order (drives the roadmap board + progress chip)",
          "  - {title: \"FOUR FRIENDS, ONE TABLE\", short: \"One table\", image: img/b001-cafe-table.jpg}", "slides:",
          "  - template: viral_podcast", "    act: 1                           # chapter number", "    chapter_title: \"FOUR FRIENDS, ONE TABLE\"   # = chapters[act-1].title (viewers see it)",
          "    say: \"Picture four friends at a café table.\"", "    photo: img/b001-cafe-table.jpg", "    text: \"Four friends. *One* table.\"",
          "    sfx: [{type: glass-clink, word: table}]", "```", "",
          "The video must never look like a presentation: by default eyebrows, kickers, badges, chapter chips and slide counters are NOT drawn "
          "(clean screen; `presentation_labels: true` turns them back on). Chapter titles and titles ARE shown: write them for the viewer. Never use production words there "
          "(hook, re-hook, cold open, open loop, payoff, CTA, teaser, beat N, 00:00 timestamps, \"viral\", camera-shot counts); "
          "those belong only in `retention:` tags, `writer_note:` (a private note shown on your teleprompter, never on video) and the RETENTION MAP.", "",
          "## 4b. RETENTION MAP", "One fenced block that starts with ```retention — one line per storytelling device, in order:",
          "`00:04 · beat 2 · hook-consequence · the stare after \"I'm good\"` (estimate at 150 words per minute).", "",
          f"Components of `{cat['style']}` (use ONLY these; field names exactly; * = required):"]
    for n, c in core.items():
        ps = ", ".join(_param_line(k, p) for k, p in c["params"].items() if k not in PROMPT_HIDE)
        al = f" (alias: {', '.join(c['aliases'][:2])})" if c["aliases"] and n in ("checklist_reveal", "chapter_map") else ""
        L.append(f"- `{n}`{al} — {c['use']} Fields: {ps}.")
    L.append("Also available (use sparingly): " + "; ".join(f"`{n}` ({c['use'].rstrip('.')})" for n, c in extra.items()) + ".")
    L += ["", "Optional on ANY beat:"]
    for k, d in cat["directives"].items():
        L.append(f"- `{k}`: {d['help']}" + (f" Options: {', '.join(d['options'])}." if d.get("options") else ""))
    L += [f"- `sfx` types: {', '.join(cat['sfx']['engine'])}; cue-sheet foley: {', '.join(cat['sfx']['foley_cue_sheet'])}.", ""]
    if examples:
        L += ["Few-shot (real beats from a finished deck — copy the SHAPE, not the content):", "", "```yaml", examples, "```", ""]
    L += ["## 5. IMAGES", "One fenced block that starts with ```images — one line per UNIQUE image file used in VIDEO.YAML, exactly:",
          "`img/b001-cafe-table.jpg | <ready-to-paste Imagen/Gemini prompt>`",
          "Each prompt: photorealistic cinematic still, 16:9 landscape, 35mm documentary look, natural light, shallow depth",
          "of field, no text, no logos, no watermarks, leave negative space on the LEFT third for captions, consistent",
          "characters across beats (describe them the same way every time), diverse real people, no famous faces.", "",
          "## 6. THUMBNAIL", "- CONCEPT: one sentence (one expressive face, visible tension, 1 idea).", "- TEXT: 2–4 words, max contrast.",
          "- PROMPT: one fenced block ```thumbnail with one Imagen prompt (16:9, 1280×720, bold, readable on a phone, no text in",
          "  the image — the studio adds the text).", "",
          "## 7. DESCRIPTION", "The YouTube description: 2-line hook, 3-line summary, then CHAPTERS with timestamps (00:00 first, estimated from",
          "150 words per minute of narration), then sources, then 3 hashtags.", "",
          "## 8. TAGS", "One line, comma-separated, ≤ 450 characters.", "",
          "## 9. PINNED COMMENT", "A question that invites a one-line answer (reuse the video's last line).", "",
          "## 10. END SCREEN", "The last 20 s: CTA narration (already in VIDEO.YAML, last beat = end_screen) + which video to point to and why.", "",
          "## 11. SHORTS", "Two or three Shorts cut from the video: `beats <from>–<to>` (15–45 s), a 9:16 hook caption and a title each.", "",
          "---", "", "## REPAIR PROMPT (paste into the same Gemini chat when `khordegir lint` fails)", "",
          "Run `python3 -m khordegir prompt --repair <video folder>` — it prints this text with the real errors filled in:", "",
          "```text", REPAIR_HEAD.strip(), "<lint errors>", "```", ""]
    return "\n".join(L)


def _param_typed(k: str, p: Dict[str, Any]) -> str:
    t = {"array": "list", "number": "number", "boolean": "bool"}.get(p["type"], "text")
    s = k + ("*" if p["required"] else "") + ":" + t
    if "options" in p:
        s += "(" + "|".join(str(o) for o in p["options"] if str(o) != "") + ")"
    elif "min" in p or "max" in p:
        s += f"({p.get('min', '')}–{p.get('max', '')})"
    if "max_len" in p:
        s += f"≤{p['max_len']}"
    if "max_items" in p:
        s += f"≤{p['max_items']} items"
    return s


def _master_prompt_v2(name: str) -> str:
    """Prompt for styles with a `prompt` block (viral-v2+): language-aware (Persian-first), with the full schema,
    the allowed-values list, viral-editor pacing rules and a worked example. Same output sections as v1, so
    `khordegir new --from package.md` parses it unchanged."""
    cat = build_catalog(name)
    st = load_style(name)
    pr, pc, mo = st.get("prompt") or {}, st.get("pacing") or {}, st.get("motion") or {}
    ex_path = style_dir(name) / "examples.yaml"
    examples = ex_path.read_text(encoding="utf-8").strip() if ex_path.is_file() else ""
    core = {n: c for n, c in cat["components"].items() if c["tier"] == "core"}
    extra = {n: c for n, c in cat["components"].items() if c["tier"] != "core"}
    themes = pr.get("theme_by_language") or {"fa": "mazda-media-fa", "en": "mazda-media"}
    L: List[str] = []
    L += [f"# Khordegir Studio — Master Prompt · style `{cat['style']}` v{cat['version']} (paste into Google AI Studio / Gemini / any LLM)", "",
          "<!-- GENERATED by `python3 -m khordegir prompt` from khordegir/styles/" + cat["style"] + "/ + templates/*/schema.json. Do not edit by hand. -->", "",
          "Copy everything below the line into https://aistudio.google.com (a Gemini model, free tier is fine) or any capable LLM, then paste",
          "your script (or a topic) where it says SCRIPT. Replace the `<<…>>` fields first. Save the whole answer as `package.md`, then run",
          "`python3 -m khordegir new <name> --from package.md` (or Creator Quest → \"Generate your package\"), then `python3 -m khordegir lint videos/<name>`.",
          "If lint reports errors, use the REPAIR PROMPT at the end of this file. (The previous kit's prompt: MASTER-PROMPT-viral-v1.md.)", "", "---", "",
          pr.get("persona", ""), "",
          "Produce the COMPLETE publishing package for ONE video. The video is assembled AUTOMATICALLY from your VIDEO.YAML by a fixed,",
          f"deterministic animation kit (`style: {cat['style']}`): every animation, transition, easing, camera move and sound is already designed —",
          "you only choose components and fill their fields. Never describe animations in prose, never invent components, fields or values.", "",
          "TOPIC / SCRIPT: <<paste your full script, or a topic and rough idea>>",
          "AUDIENCE & LENGTH: <<e.g. Persian-speaking 18–35, 8–12 minutes>>",
          f"LANGUAGE: <<{pr.get('language_default', 'Persian (fa)')} — narration and on-screen text in this language>>",
          "CHANNEL VOICE: <<e.g. calm, curious, evidence-based, warm>>", "",
          CONTEXT_PLACEHOLDER, "",
          "When a CHANNEL PROFILE is given above it wins over every default in this prompt: its language, length, format rules,",
          "title pattern, tags, description template and schedule. Fill the whole `youtube:` block of VIDEO.YAML from it, so the video",
          "can be uploaded with no field left to type (`python3 -m khordegir publish videos/<name>`).", "",
          "If a SCRIPT is given: keep its words (fix only grammar), split it into beats of one idea each, and design the visuals for it.", "",
          "PLAYLIST STATUS (read-only for you): the statuses and YouTube links in the context are the owner's record of what is",
          "scripted, recorded and published. Never regenerate or rewrite `playlists/*.yaml` or the status tables in `playlists/*.md`,",
          "and never change another episode's status or link. To add or advance ONLY this episode run",
          "`python3 -m khordegir playlist add <playlist> <slug>` / `python3 -m khordegir playlist status <playlist> <slug> scripted`",
          "(forward only: planned → scripted → recorded → exported → published; it refuses to move back and keeps every published",
          "link), then `python3 -m khordegir playlist check` before committing. Details: docs/episode-status.md.", "",
          "Rules",
          "- Every fact, number, quote or study must be real and attributable; put the source in the beat's `source` field. If unsure, say so",
          "  in the narration. Never invent quotes, studies or numbers.",
          "- Narration (`say`) is spoken language in LANGUAGE: short sentences, 8–30 words per beat (≈3–10 s at 150 words per minute). 70–110",
          "  beats for 10–12 minutes. Use \"(pause)\" for a deliberate silence. No \"in this video\" / «در این ویدیو قراره».",
          "- Images: every photo field uses `img/bNNN-short-slug.jpg` where NNN is the beat number (3 digits, ASCII slug). A photo can be reused by",
          "  later beats (keep its first name). Bundled stock you may also use: `assets/<name>.jpg` (only if the studio ships it).",
          f"- `theme`: `{themes.get('fa', 'mazda-media-fa')}` for Persian (RTL, Persian digits), `{themes.get('en', 'mazda-media')}` for English.",
          "  The engine handles direction (RTL), Persian digits and fonts (Vazirmatn) — write numbers as plain digits."]
    L += ["- " + r for r in cat["rules"]]
    L += ["", "Viral-editor pacing (what expert editors do so people watch to the end — the lint checks the measurable parts)",
          f"1. Hook ≤ {pc.get('hook_change_s', 3)} s: the first frame already shows the consequence; the picture changes before second {pc.get('hook_change_s', 3)}.",
          f"2. A visual change every {pc.get('change_every_s', [2, 4])[0]}–{pc.get('change_every_s', [2, 4])[1]} s. A beat longer than ~{pc.get('beat_max_s_without_event', 6.5)} s needs an internal event: an `*_at` word, `cine_slam`, list items with `at`, or split it.",
          f"3. A pattern interrupt every {pc.get('interrupt_every_s', [20, 40])[0]}–{pc.get('interrupt_every_s', [20, 40])[1]} s (a different kind of screen: {', '.join(pc.get('interrupt_templates', [])[:10])} …).",
          f"4. A re-hook every {pc.get('rehook_every_s', [60, 90])[0]}–{pc.get('rehook_every_s', [60, 90])[1]} s: a question, `but_wait`, `true_false`, `question_hook`, a `cine_tease` tag or a new chapter_title.",
          "5. Open loops: never answer a question in the same beat you ask it; the answer is 1–3 beats later (number reveals, verdicts, #1 of a countdown).",
          "6. Structure the viewer can see: chapter_overview after the hook, chapter_title at every chapter, chapter_progress once in the middle, end_screen last.",
          "7. Vary the screen: never the same template 3× in a row; alternate photo beats with graphic beats; give numbers their own screen.",
          "8. Silence lands lines: \"(pause)\" right after a twist or a refusal; a `cut` transition follows it automatically.",
          f"9. `but_wait` at most {pc.get('but_wait_max', 3)}×, cine_freeze ≤ 2×, cine_subscribe exactly once at 30–50%."]
    story = st.get("storytelling") or {}
    if story.get("rules"):
        L += ["", f"{story.get('title', 'Retention storytelling')} (the script's job — the animation kit can't fix a flat script)"]
        L += [f"{n}. {r}" for n, r in enumerate(story["rules"], start=1)]
        if story.get("retention_map"):
            L += ["- " + story["retention_map"]]
        lc = story.get("lint") or {}
        L += [f"- Tag a beat with `retention: <device>` when it carries one. The studio's lint warns when the hook runs over {lc.get('hook_max_s', 40)} s, "
              f"there is no payoff promise in the first {lc.get('promise_within_beats', 10)} beats, a chapter ends without an open loop / question, "
              f"or more than {lc.get('rehook_max_gap_s', 90)} s pass without a re-hook device."]
    pub = st.get("publish") or {}
    if pub.get("rules"):
        L += ["", pub.get("title", "Publish-ready rules")]
        L += [f"{n}. {r}" for n, r in enumerate(pub["rules"], start=1)]
    if mo:
        L += ["", "Motion language (already built into every component — for your choices of component / transition, not to describe):"]
        L += [f"- easing `{k}`: {v}" for k, v in (mo.get("easing_presets") or {}).items()]
        L += ["- " + r for r in mo.get("timing_rules") or []]
    L += ["", "Output EXACTLY these sections, in this order, with these headings (the studio parses them):", "",
          "## 1. ANGLE", "One paragraph: the angle, why it is clickable, the promise to the viewer.", "",
          "## 2. TITLES", "Five numbered title options (≤ 60 characters), then `BEST: <n>` and one line why.", "",
          "## 3. HOOK", "The first 15 seconds as narration, plus one line on what the viewer sees.", "",
          "## 4. VIDEO.YAML", "One fenced block that starts with ```yaml and is valid YAML in this exact shape:", "",
          "```yaml", "title: \"<best title>\"", f"style: {cat['style']}", f"theme: {themes.get('fa', 'mazda-media-fa')}            # {themes.get('en', 'mazda-media')} for English",
          "chapters:                          # one per chapter, in order (drives chapter_overview / chapter_title / chapter_progress)",
          "  - {title: \"قلاب\", short: \"قلاب\", image: img/b001-cafe-table.jpg}", "slides:",
          "  - template: viral_podcast", "    act: 1                           # chapter number", "    chapter_title: \"قلاب\"             # = chapters[act-1].title",
          "    say: \"چهار دوست دور یک میز. یکی آرام می‌گوید «نه».\"", "    photo: img/b001-cafe-table.jpg", "    text: \"یک «نه». و *سکوت*.\"",
          "    sfx: [{type: glass-clink, word: میز}]",
          "youtube:                           # every upload field — `khordegir publish` uploads from this block",
          "  title: \"<best title, in the channel's title pattern>\"   # ≤ 100 characters",
          "  alternate_titles: [\"<alt 1>\", \"<alt 2>\", \"<alt 3>\", \"<alt 4>\"]   # 4 A/B alternatives, same pattern",
          "  description: |                   # the channel's description template: welcome, summary, Chapters, Sources, subscribe line, hashtags",
          "    <…>                            # (the studio appends the music + image credit lines itself)",
          "  tags: [\"<tag>\", \"<tag>\"]           # ≤ 500 characters in total; include the channel's default tags",
          "  thumbnail: {file: thumbnail.jpg, text: \"<2–4 WORDS>\", concept: \"<one sentence>\"}",
          "  playlist: <playlist slug>        # from PLAYLISTS in the channel context",
          "  playlist_position: <n>",
          "  publish_at: \"<NEXT FREE SLOT from the channel context, YYYY-MM-DDTHH:MM:SSZ>\"",
          "  synthetic_media: false           # true only when realistic AI scenes could pass for real footage",
          "  chapters: [\"0:00 <welcome>\", \"<m:ss> <chapter>\"]   # one per chapter, timed at the channel's words per minute",
          "```", "", *AUTHENTIC_HOST_PROMPT, *VIRAL_GATE_PROMPT, *CALM_CINEMA_PROMPT,
          "## 4b. RETENTION MAP", "One fenced block that starts with ```retention — one line per storytelling device, in order:",
          "`00:04 · beat 2 · hook-consequence · the silence after «نه»` (estimate at 150 words per minute).", "",
          "SCHEMA — beat = `template` + `say` + `act` + `chapter_title` + the component's fields (+ optional directives).",
          "Field notation: name*:type(allowed values|min–max)≤max chars; * = required; list = YAML list; `*_at`/`at` = a word of that beat's say.",
          "The machine-checked JSON Schema is khordegir/styles/" + cat["style"] + "/video.schema.json; `khordegir lint` enforces it.", "",
          f"Components of `{cat['style']}` (use ONLY these; field names exactly):"]
    for n, c in core.items():
        ps = ", ".join(_param_typed(k, p) for k, p in c["params"].items() if k not in PROMPT_HIDE)
        al = f" (alias: {', '.join(c['aliases'][:2])})" if c["aliases"] and n in ("checklist_reveal", "chapter_map") else ""
        L.append(f"- `{n}`{al} — {c['use']} Fields: {ps}.")
    shown = {n: c for n, c in cat["components"].items() if c.get("show_example") and isinstance(c.get("example"), dict)}
    if shown:
        import yaml as _yaml
        L += ["", "Copy-paste examples for the newer components (fill in your own words; every `*_at` / `at` must be a word of that beat's `say`):", "", "```yaml"]
        for n, c in shown.items():
            ex = {"template": n, **{k: v for k, v in c["example"].items() if k != "template"}}
            L.append(_yaml.safe_dump([ex], allow_unicode=True, sort_keys=False, width=200).rstrip())
        L += ["```"]
    L.append("Also available (use sparingly): " + "; ".join(f"`{n}` ({c['use'].rstrip('.')})" for n, c in extra.items()) + ".")
    L += ["", "Optional on ANY beat:"]
    for k, d in cat["directives"].items():
        L.append(f"- `{k}`: {d['help']}" + (f" Options: {', '.join(d['options'])}." if d.get("options") else ""))
    L += ["", "ALLOWED VALUES (anything else fails lint):",
          f"- template: {', '.join(sorted(cat['components']))}",
          f"- cine_transition: {', '.join(cat['transitions'])}",
          f"- cine_camera: {', '.join(cat['directives'].get('cine_camera', {}).get('options', []))}",
          f"- sfx type: {', '.join(cat['sfx']['engine'])}; cue-sheet foley: {', '.join(cat['sfx']['foley_cue_sheet'])}",
          "- markup inside text: *accent word*, ~danger word~, ==highlight==, __underline__ (one *accent* per line)",
          f"- theme: {themes.get('fa', 'mazda-media-fa')} (Persian) · {themes.get('en', 'mazda-media')} (English)", ""]
    if examples:
        L += ["Worked example — the opening hook + first chapter of a finished Persian deck (copy the SHAPE, not the content):", "", "```yaml", examples, "```", ""]
    L += ["## 5. IMAGES", "One fenced block that starts with ```images — one line per UNIQUE image file used in VIDEO.YAML, exactly:",
          "`img/b001-cafe-table.jpg | <ready-to-paste Imagen/Gemini prompt in English>`",
          "Real photos first: when a public-domain / CC photo of the real subject exists, write `REAL | <what to find> | <where: Wikimedia",
          "Commons, Library of Congress, National Archives, DVIDS, an official portrait>` instead of a prompt (the studio downloads it and logs",
          "author + licence in img/LICENSES.md). Only symbolic beats get an AI prompt: photorealistic cinematic still, 16:9 landscape,",
          "natural light, shallow depth of field, no text, no logos, no watermarks, negative space on the reading-start side for captions",
          "(RIGHT third for Persian, LEFT third for English), no famous faces and never a real person's likeness.", "",
          "## 6. THUMBNAIL", "- CONCEPT: one sentence (one idea, visible tension; real photos of the subject when they exist; a famous name or trend tie-in when true).", "- TEXT: 2–4 words, max contrast (the lint warns above 4).",
          "- PROMPT: one fenced block ```thumbnail with one Imagen prompt (16:9, 1280×720, bold, readable on a phone, no text in",
          "  the image — the studio adds the text).", "",
          "## 7. DESCRIPTION", "The YouTube description: 2-line hook, 3-line summary, then CHAPTERS with timestamps (00:00 first, estimated from",
          "150 words per minute of narration), then sources, then 3 hashtags.", "",
          "## 8. TAGS", "One line, comma-separated, ≤ 450 characters.", "",
          "## 9. PINNED COMMENT", "A question that invites a one-line answer (reuse the video's last line; in the debate format the closing either/or question).", "",
          "## 10. END SCREEN", "The last 20 s: CTA narration (already in VIDEO.YAML, last beat = end_screen) + which video to point to and why.", "",
          "## 11. SHORTS", "At least three Shorts cut from the video (debate format: from the most contested claim): `beats <from>–<to>` (15–45 s), a 9:16 hook caption and a title each.", "",
          "## 12. VIRAL PACKAGING GATE", "Exactly these sub-headings (the lint checks them — see VIRAL PACKAGING GATE above):",
          "### TREND PROOF", "### TITLE CANDIDATES", "(≥ 10 numbered lines, each ending `— score NN/25`, then `TOP 3:` with scores)",
          "### THUMBNAIL CONCEPTS", "(3 numbered concepts, then `PICK: <n>` — why)", "### HOOK VARIANTS", "(3 numbered variants, then `PICK: <n>` — why)",
          "### RETENTION PASS", "### VISUAL PASS", "### PERFECT HOOK CHECKLIST",
          "(target emotion named; 12 numbered items for the picked hook, each `✔` + a one-line justification)", "",
          "---", "", "## REPAIR PROMPT (paste into the same chat when `khordegir lint` fails)", "",
          "Run `python3 -m khordegir prompt --repair <video folder>` — it prints this text with the real errors filled in:", "",
          "```text", REPAIR_HEAD.strip(), "<lint errors>", "```", ""]
    return "\n".join(L)


CONTEXT_PLACEHOLDER = ("CHANNEL & PLAYLIST CONTEXT: <<filled in automatically by `python3 -m khordegir prompt --context`, `khordegir new` "
                       "and Studio → Create → Copy master prompt, from channel.yaml + playlists/*.yaml>>")


def channel_context(root: Optional[str | Path] = None, episode: Optional[Dict[str, Any]] = None) -> str:
    """The CHANNEL PROFILE + PLAYLISTS + THIS EPISODE + NEXT FREE SLOT block the master prompt carries."""
    from . import channel as chn
    from . import playlists as pls
    r = Path(root) if root else chn.find_root()
    ch = chn.load(r)
    target = episode if episode and episode.get("slug") else pls.next_planned(r)
    if target and target.get("slug"):
        ch = chn.for_episode(ch, r / "videos" / str(target["slug"]), r)   # the playlist's series type, if any
    fm = ch.get("format") or {}
    days = ", ".join(f"{s['day'].title()} {s['time']}" for s in (ch.get("schedule") or {}).get("slots") or [])
    d = ch.get("description") or {}
    L = ["CHANNEL PROFILE (channel.yaml — it overrides LANGUAGE, AUDIENCE & LENGTH and the default rules of this prompt):",
         f"- Channel: {ch.get('name')} · language: {ch.get('language')} · theme: mazda-media" + ("-fa" if ch.get("language") == "fa" else ""),
         f"- Goal: {str(ch.get('goal') or '').strip()}",
         f"- Length: " + (f"{fm['min_minutes']}–" if fm.get('min_minutes') else "") + f"{fm.get('max_minutes', 15)} minutes" + (" maximum" if not fm.get('min_minutes') else "") + f", {fm.get('words', ['?', '?'])[0]}–{fm.get('words', ['?', '?'])[-1]} words at ~{fm.get('wpm', 110)} wpm, "
         f"{fm.get('chapters', [3, 5])[0]}–{fm.get('chapters', [3, 5])[-1]} chapters. Time chapters at {fm.get('wpm', 110)} wpm"
         + (" (not 150)." if int(fm.get('wpm', 110) or 110) != 150 else "."),
         f"- Title pattern: \"{ch.get('title_pattern')}\" (whole title ≤ 100 characters); the 4 alternates use the same pattern.",
         f"- Default tags (always include): {', '.join(ch.get('default_tags') or [])}",
         f"- Category {ch.get('category_id')} (Education) · made for kids: {'yes' if ch.get('made_for_kids') else 'no'} · "
         f"music profile: {ch.get('music_profile')} (added by the studio — do not describe music)",
         f"- Description template, in this order: {', '.join(d.get('sections') or [])}. Welcome line: \"{d.get('welcome', '')}\" · "
         f"subscribe line: \"{d.get('subscribe', '')}\" · hashtags: {' '.join(d.get('hashtags') or [])}",
         f"- Posting slots (UTC): {days}"]
    if ch.get("rules") and ch.get("_series_type"):
        L.append(f"- Series format rules (series type '{ch['_series_type']}' — these replace the channel's default debate-format rules; "
                 "follow the playlist's series bible):")
        L += [f"  · {x}" for x in ch["rules"]]
    elif ch.get("rules"):
        db = ch.get("debate") or {}
        L.append(f"- Episode format: DEBATE (set `episode_format: debate` and `style: {db.get('style', 'viral-v2')}` in VIDEO.YAML; calm night-time "
                 "history is retired — use `edit_style: calm` only when the playlist is a calm series). The viral-editor pacing, "
                 "retention-storytelling and publish-ready rules above apply; these format rules come on top:")
        L += [f"  · {x}" for x in ch["rules"]]
        L.append("- DEBATE BLOCK (VIDEO.YAML, top level — the lint checks it): `debate: {claim: \"<the contested claim>\", sides: "
                 "[\"<side A, who holds it>\", \"<side B, who holds it>\"], verdict: \"<the host's verdict, said in the last chapter>\", "
                 "closing_question: \"<A or B?> — the last line and the pinned comment\", shorts: [\"beats 3–6 …\", \"…\", \"…\"]}` "
                 "and at least one `host_cam` beat (the host on camera) at the hook / sign-on, the verdict and the closing question.")
    st = ch.get("editorial_stance") or {}
    if st.get("perspective"):
        L.append("- EDITORIAL STANCE — applies ONLY when the episode's content is related to Iran / Persia (never bring Iran into other topics): "
                 + " ".join(str(st["perspective"]).split()))
        L += [f"  · {x}" for x in st.get("guardrails") or []]
        L.append("  · Record it in VIDEO.YAML: `stance: {iran_related: true, opposing_view: \"<the strongest opposing argument>\", "
                 "answer: \"<the evidence that answers it>\"}` (or `iran_related: false`).")
    au = ch.get("authenticity") or {}
    host = au.get("host") or {}
    if au.get("rules"):
        L.append(f"- Host: {host.get('name', 'Dariush')} (first name only on air) · sign-on after the hook: \"{host.get('sign_on', '')}\" · "
                 f"hook types: {', '.join(au.get('opening_types') or [])} · thumbnail compositions: {', '.join(au.get('thumbnail_compositions') or [])}")
        L.append("- Authentic host rules (every format; PRINCIPLES.md #26–#30, #33–#34):")
        L += [f"  · {x}" for x in au["rules"]]
    if au.get("checklist"):
        L.append("- AUTHENTICITY CHECKLIST (answer each before you output the package):")
        L += [f"  · {x}" for x in au["checklist"]]
    if episode and episode.get("slug"):
        try:
            from .authenticity import episode_record, previous_episode
            from .project import load_yaml
            ep_dir = r / "videos" / str(episode["slug"])
            vy = ep_dir / "video.yaml"
            me = load_yaml(vy.read_text(encoding="utf-8")) if vy.is_file() else {}
            prev = previous_episode(ep_dir, me if isinstance(me, dict) else {}, r)
            if prev:
                pr = episode_record(prev[1])
                L.append(f"- PREVIOUS EPISODE ({prev[0]}): hook type {pr['opening'] or '?'} · title pattern {pr['title_pattern'] or '?'} · "
                         f"thumbnail composition {pr['composition'] or '?'} — use a different one of each.")
        except Exception:
            pass
    L += ["", "PLAYLISTS (playlists/*.yaml — what exists, in order, and how far each episode is):"]
    all_pl = pls.list_all(r)
    for pl in all_pl:
        L.append(f"- {pl['title']}  [slug: {pl['slug']}]")
        for n, e in enumerate(pl.get("episodes") or [], 1):
            L.append(f"  {n}. [{e['status']}] {e['title']}" + (f" — {e['url']}" if e.get("url") else "")
                     + (f" (publishes {e['publish_at']})" if e.get("publish_at") else ""))
    if not all_pl:
        L.append("- (none yet)")
    L.append("- STATUS RULE: the statuses and YouTube links above are the owner's record — read-only for you. Never rewrite "
             "playlists/*.yaml or the status tables in playlists/*.md, never change another episode's status or link. Move ONLY "
             "this episode forward with `python3 -m khordegir playlist status <playlist> <slug> <status>` (planned → scripted → "
             "recorded → exported → published; it refuses to go back) and run `python3 -m khordegir playlist check` before "
             "committing (docs/episode-status.md).")
    ep = episode or pls.next_planned(r)
    if ep:
        L += ["", f"THIS EPISODE: \"{ep.get('title')}\" — folder videos/{ep.get('slug')}/"
              + (f", playlist {ep.get('playlist')} position {ep.get('position')}" if ep.get("playlist") else "")
              + ". Tell a different story from the other episodes of the playlist; set youtube.playlist / playlist_position to these."]
    slot = chn.next_free_slot(ch, pls.taken_slots(r, exclude=(ep or {}).get("slug", "")))
    L += ["", f"NEXT FREE PUBLISH SLOT: {chn.iso(slot) if slot else '(none in the next months — leave publish_at empty)'} → youtube.publish_at"]
    return "\n".join(L)


def prompt_with_context(root: Optional[str | Path] = None, episode: Optional[Dict[str, Any]] = None, base: Optional[str] = None) -> str:
    """MASTER-PROMPT.md with the channel / playlist context filled in (and the topic, language and length when known)."""
    from . import channel as chn
    text = base if base is not None else (PKG.parent / "MASTER-PROMPT.md").read_text(encoding="utf-8")
    r = Path(root) if root else chn.find_root()
    ch = chn.load(r)
    ctx = channel_context(r, episode)
    text = text.replace(CONTEXT_PLACEHOLDER, ctx)
    from . import playlists as pls
    ep = episode or pls.next_planned(r)
    if ep:
        story = chn.story_of(ch, ep.get("title", ""))
        text = text.replace("TOPIC / SCRIPT: <<paste your full script, or a topic and rough idea>>",
                            f"TOPIC / SCRIPT: {story} (working title from the playlist — or paste your full script here instead)")
    fm = ch.get("format") or {}
    length = (f"{fm['min_minutes']}–{fm.get('max_minutes', 20)} minutes" if fm.get("min_minutes") else f"{fm.get('max_minutes', 15)} minutes maximum")
    text = re.sub(r"AUDIENCE & LENGTH: <<[^>]*>>", f"AUDIENCE & LENGTH: a broad, general audience; {length}", text, count=1)
    if ch.get("language") == "en":
        text = re.sub(r"LANGUAGE: <<[^>]*>>", "LANGUAGE: English (en) — narration and on-screen text in English", text, count=1)
    return text


REPAIR_HEAD = """
Your VIDEO.YAML failed the studio's validator (style {style}). Fix ONLY the lines listed below and return the
COMPLETE corrected VIDEO.YAML as one ```yaml block — nothing else. Do not change any `say` text, do not add or
remove beats, use only the components and fields of the style. Errors (slide number · level · message):
"""


def repair_prompt(folder: str | Path) -> str:
    from .lint import _load_yaml, format_issue, lint_video
    p = Path(folder)
    y = p if p.is_file() else p / "video.yaml"
    doc = _load_yaml(y)
    issues = [i for i in lint_video(y.parent) if i[1] in ("ERROR", "WARN")]
    body = "\n".join(format_issue(*i) for i in issues) or "(no errors — nothing to repair)"
    return REPAIR_HEAD.strip().replace("{style}", str(doc.get("style") or PROMPT_STYLE)) + "\n" + body + "\n"


# ------------------------------------------------------------------ generated artifacts
def write_artifacts(name: str = DEFAULT_STYLE) -> Dict[str, str]:
    cat = build_catalog(name)
    d = style_dir(name)
    (d / "catalog.json").write_text(json.dumps(cat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (d / "video.schema.json").write_text(json.dumps(video_schema(cat), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {"catalog": str(d / "catalog.json"), "schema": str(d / "video.schema.json")}


def write_prompt(name: str = PROMPT_STYLE, out: Optional[str | Path] = None) -> str:
    """MASTER-PROMPT.md is the prompt of PROMPT_STYLE (+ Creator Quest's copy); any other style without -o is written
    to MASTER-PROMPT-<style>.md so the older kit's prompt stays available."""
    default_out = PKG.parent / ("MASTER-PROMPT.md" if name == PROMPT_STYLE else f"MASTER-PROMPT-{name}.md")
    out_p = Path(out) if out else default_out
    out_p.write_text(master_prompt(name), encoding="utf-8")
    if out is None and name == PROMPT_STYLE:
        from .images import build_quest_html
        build_quest_html(write=True)
    return str(out_p)
