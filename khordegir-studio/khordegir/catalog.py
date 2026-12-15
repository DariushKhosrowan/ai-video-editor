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
ENGINE_FILES = ["stage/cine.js", "stage/core.js", "stage/template-lib.js", "stage/fx.js", "stage/sfx.js",
                "stage/motion-tokens.js", "stage/charts.js", "stage/stage.css", "stage/stage.html", "themes/english-convey.js"]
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
def _words(s: str) -> List[str]:
    return re.sub(r"[^a-z0-9' -]+", " ", str(s or "").lower().replace("’", "'")).replace("-", " ").split()


def _in_say(phrase: str, say: str) -> bool:
    sw = _words(say)
    return all(any(w == p or w.startswith(p) for w in sw) for p in _words(phrase)) if _words(phrase) else True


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
        for key in ("at", "bad_at", "good_at", "fly_at", "caption_at", "question_at"):
            w = s.get(key)
            if isinstance(w, str) and w and not _in_say(w, say):
                issues.append((i, "WARN", f"{key} '{w}' is not a word of the narration — timing falls back to a default"))
        ch = s.get("chapter_title")
        opener = comp in ("chapter_map", "chapter_card")
        if ch and prev_ch is not None and ch != prev_ch and not opener and not prev_open:
            issues.append((i, "INFO", f"chapter '{ch}' starts without a chapter_map (mode enter)"))
        prev_ch, prev_open = ch or prev_ch, opener
    if subs > 1:
        issues.append((0, "WARN", f"cine_subscribe used {subs} times (once per video)"))
    if freezes > 2:
        issues.append((0, "WARN", f"cine_freeze used {freezes} times (max 2)"))
    if slides and resolve_component(cat, slides[-1].get("template")) != "end_screen":
        issues.append((len(slides), "INFO", "last beat is not an end_screen"))
    issues.extend(lint_retention(slides, load_style(cat["style"]).get("storytelling") or {}))
    vp = sum(1 for s in slides if resolve_component(cat, s.get("template")) == "viral_podcast")
    if slides and vp / len(slides) < 0.2:
        issues.append((0, "INFO", f"viral_podcast is {vp}/{len(slides)} beats (aim ≥ 35%)"))
    return issues


# ------------------------------------------------------------------ retention storytelling (checkable part)
_PROMISE = re.compile(r"\b(by the end|later (in this|on|we|you)|you'?ll (see|find out|learn|know)|we'?ll (see|get to|find|look)|stay (with me|to the end)|"
                      r"coming up|in a (minute|moment)|wait (until|till)|i'?ll show you|keep that in mind|the answer comes|hold that thought)\b", re.I)
_REHOOK = re.compile(r"\b(but wait|but here'?s|here'?s the (twist|catch|thing|strange part)|plot twist|turns out|and yet|until)\b", re.I)
_LOOP = re.compile(r"\b(next|but|wait|that'?s where|that brings us|which raises|so why|what happens)\b", re.I)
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
        if s.get("template") in ("chapter_map", "chapter_card", "chapter_overview") or (s.get("chapter_title") and s.get("chapter_title") != first_ch):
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
            if not ("?" in say or _tag(a) in ("open-loop", "question") or a.get("cine_tease") or _LOOP.search(say)):
                out.append((i, "WARN", f"retention: chapter '{a.get('chapter_title')}' ends without an open loop / question beat"))
    # re-hook gaps
    t, last_t, last_i = 0.0, 0.0, 1
    for i, s in enumerate(slides, start=1):
        say = str(s.get("say") or "")
        dev = ("?" in say or s.get("cine_tease") or s.get("cine_freeze") or _tag(s) in _TAGS_REHOOK or _REHOOK.search(say)
               or (s.get("template") == "chapter_map" and str(s.get("mode") or "") == "enter"))
        if dev:
            if t - last_t > gap_max:
                out.append((i, "WARN", f"retention: ~{t - last_t:.0f} s without a re-hook device (beats {last_i}–{i}); add a question, cine_tease or \"but wait\" every 60–90 s"))
            last_t, last_i = t, i
        t += _secs(s)
    if t - last_t > gap_max:
        out.append((len(slides), "WARN", f"retention: the last ~{t - last_t:.0f} s run without a re-hook device (beats {last_i}–{len(slides)})"))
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


def master_prompt(name: str = DEFAULT_STYLE) -> str:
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
          "  reconstructed scenes: no real people's likenesses, no logos or brand marks, no copyrighted artwork."]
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
          "```yaml", "title: \"<best title>\"", f"style: {cat['style']}", "theme: english-convey",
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
    return REPAIR_HEAD.strip().replace("{style}", str(doc.get("style") or DEFAULT_STYLE)) + "\n" + body + "\n"


# ------------------------------------------------------------------ generated artifacts
def write_artifacts(name: str = DEFAULT_STYLE) -> Dict[str, str]:
    cat = build_catalog(name)
    d = style_dir(name)
    (d / "catalog.json").write_text(json.dumps(cat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (d / "video.schema.json").write_text(json.dumps(video_schema(cat), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {"catalog": str(d / "catalog.json"), "schema": str(d / "video.schema.json")}


def write_prompt(name: str = DEFAULT_STYLE, out: Optional[str | Path] = None) -> str:
    out_p = Path(out) if out else PKG.parent / "MASTER-PROMPT.md"
    out_p.write_text(master_prompt(name), encoding="utf-8")
    if out is None:
        from .images import build_quest_html
        build_quest_html(write=True)
    return str(out_p)
