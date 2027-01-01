"""Validator for Khordegir Studio video.yaml projects."""
from __future__ import annotations

import difflib
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

PKG_ROOT = Path(__file__).resolve().parent

COMMON_KEYS = frozenset({
    "template", "layout", "say", "source", "note", "duration",
    "transition", "preset", "seed", "variant", "motion",
    "background", "bg_style", "drift", "pop", "flash", "act",
    "steps", "overrides", "fx", "logo", "annotations", "livingStage",
    "presenter", "hidden_text", "hidden_eyebrow", "hidden_image",
    # stage-level extras read by stage/core.js for every template
    "chapter_title", "chapter_bar", "reading_bar", "film_grain", "luxury_sheen", "hide_captions",
    "lower_third", "podcast", "cutaway_image", "bg_dim", "bg_blur", "format", "dir", "digits", "lang",
    # cinematic edit (stage/cine.js): camera / transition / framing directives, valid on every template
    "bg_image", "edit_style", "shot", "continues", "cine_transition", "cine_camera", "cine_letterbox", "cine_impact",
    "cine_no_plate", "cine_no_split", "cine_no_compose", "focus_x", "focus_y", "reel_duration", "sfx",
    # retention layer: word slams / tease tags (must quote the narration), chapter scrubber
    "cine_slam", "cine_tease", "chapter_total",
    # viral-v1 devices (stage/cine.js) + style kit
    "cine_tease_pos", "cine_freeze", "cine_subscribe", "progress_chip",
    # retention storytelling tag (catalog.lint_retention; never rendered)
    "retention",
    # viral-v2: opt-in to the v2 transition pool (style default), per-beat easing/pace hints for editors
    "cine_kit",
    # private production note (hook, cold open, 00:00...): teleprompter only, never rendered
    "writer_note",
    # prompter only: the "Look at the lens" cue on this beat forced on (true) / off (false) — live_ui/lens-cue.js
    "lens",
    # clean screen opt-out (default: eyebrows, kickers, chapter chips and counters are not drawn)
    "presentation_labels",
    # calm cinema (edit_style: calm, stage/calm.js): shots, camera move + focal point, ambient life, chapter card
    "shots", "photos", "video", "move", "focus", "zoom", "ambient", "chapter_card",
})
CINE_TRANSITIONS_V1 = frozenset({"none", "cut", "match", "whip", "zoom", "mask", "leak", "burn", "glitch", "carry", "dim"})
# viral-v2 adds: flash (white flash cut), blur (cross-blur), ink (organic mask), push (slide push), wipe (edge-bar wipe),
# punch (zoom punch). The style lint (catalog.lint_style) still limits a viral-v1 deck to the v1 list.
CINE_TRANSITIONS = CINE_TRANSITIONS_V1 | frozenset({"flash", "blur", "ink", "push", "wipe", "punch"})
_FA = "\u0600-\u06FF\u200c"


def _nw(text: Any) -> str:
    """Narration words for quote checks: lowercase Latin + Persian letters/digits (ی/ي, ک/ك folded)."""
    t = str(text or "").lower().replace("’", "'").replace("ي", "ی").replace("ك", "ک")
    return re.sub(r"[^a-z0-9'" + _FA + r" ]+", " ", t)

VALID_LAYOUTS = frozenset({"SLIDE", "SCAM", "CAM"})
IMAGE_KEYS = frozenset({"image", "src", "bg_image", "icon_image", "logo", "photo"})
from .imageref import IMAGE_EXTS  # noqa: E402  (any picture format)

TITLE_KEYS = frozenset({"title", "a_title", "b_title", "article_title", "eyebrow", "heading"})
BODY_KEYS = frozenset({
    "body", "text", "quote", "finding", "excerpt", "subtitle",
    "caption", "a_body", "b_body", "article_body", "verdict",
})
SKIP_MARKUP_KEYS = frozenset({
    "template", "layout", "transition", "preset", "variant", "motion", "bg_style",
    "image", "src", "bg_image", "icon_image", "logo", "source", "link", "time",
    "date", "color", "tone", "a_tone", "b_tone", "verdict_tone", "align",
    "size", "fit", "shape", "paper_theme",
})


def strip_markup(text: Any) -> str:
    """Remove inline stage markup tokens so visible character length can be measured."""
    return re.sub(r"\*|~|==|__|\[\[|\]\]|\{\{|\}\}", "", str(text or ""))


def _load_yaml(path: Path) -> Any:
    raw = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(raw) if raw.strip() else {}
    try:
        import yaml  # type: ignore
        return yaml.safe_load(raw)
    except ImportError:
        js_yaml = PKG_ROOT / "vendor" / "js-yaml.min.js"
        script = (
            "const fs=require('fs'),vm=require('vm');"
            "const ctx={globalThis:{},self:{},window:{}};"
            "ctx.globalThis=ctx;ctx.self=ctx;ctx.window=ctx;"
            "vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'),ctx);"
            "const doc=ctx.jsyaml.load(fs.readFileSync(0,'utf8'));"
            "process.stdout.write(JSON.stringify(doc===undefined?null:doc));"
        )
        res = subprocess.run(
            ["node", "-e", script, str(js_yaml)],
            input=raw,
            text=True,
            capture_output=True,
        )
        if res.returncode != 0:
            raise ValueError(res.stderr.strip() or "YAML parse error")
        return json.loads(res.stdout)


def load_transitions(fx_path: Path | None = None) -> set[str]:
    """Transition names: legacy TRANSITIONS array in stage/fx.js, or the keys of TRANSITION_LIBRARY
    (stage/motion-tokens.js, which fx.js now reads), plus auto/random."""
    path = fx_path or (PKG_ROOT / "stage" / "fx.js")
    transitions = {"auto", "random", "خودکار", "تصادفی"}
    srcs = []
    if path.is_file():
        srcs.append(path.read_text(encoding="utf-8"))
    mt = path.parent / "motion-tokens.js"
    if mt.is_file():
        srcs.append(mt.read_text(encoding="utf-8"))
    for src in srcs:
        m = re.search(r"const\s+TRANSITIONS\s*=\s*\[([^\]]+)\]", src, re.S)
        if m:
            transitions.update(re.findall(r"""["']([^"']+)["']""", m.group(1)))
        for lib in re.finditer(r"const\s+TRANSITION_(?:LIB|LIBRARY)\s*=\s*(?:[\w.]+\s*\|\|\s*)?\{", src):
            depth, i = 1, lib.end()
            while i < len(src) and depth:
                depth += {"{": 1, "}": -1}.get(src[i], 0)
                i += 1
            body = src[lib.end():i]
            transitions.update(re.findall(r"""^\s*["']?([a-z0-9][a-z0-9-]*)["']?\s*:\s*\{""", body, re.M))
    return transitions


def load_schemas(pkg_root: Path | None = None) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    """Load templates/*/schema.json and build canonical + alias lookup maps."""
    root = pkg_root or PKG_ROOT
    dirs: list[Path] = [root / "templates"]
    extra = os.environ.get("KHORDEGIR_TEMPLATES", "")
    for part in extra.split(os.pathsep):
        if part.strip():
            dirs.append(Path(part.strip()))

    schemas: dict[str, dict[str, Any]] = {}
    aliases: dict[str, str] = {}
    for tpl_root in dirs:
        if not tpl_root.is_dir():
            continue
        for entry in sorted(tpl_root.iterdir()):
            if not entry.is_dir() or entry.name.startswith(("_", ".")):
                continue
            sp = entry / "schema.json"
            if not sp.is_file():
                continue
            try:
                schema = json.loads(sp.read_text(encoding="utf-8"))
            except Exception:
                continue
            name = schema.get("name") or entry.name
            schemas[name] = schema
            aliases[name] = name
            aliases[name.replace("_", "-")] = name
            for al in schema.get("aliases") or []:
                aliases[str(al)] = name
                aliases[str(al).replace("-", "_")] = name
    return schemas, aliases


def _unbalanced_tokens(text: str) -> list[str]:
    bad: list[str] = []
    for tok in ("*", "~"):
        if text.count(tok) % 2 != 0:
            bad.append(tok)
    for tok in ("==", "__"):
        if len(re.findall(re.escape(tok), text)) % 2 != 0:
            bad.append(tok)
    for op, cl in (("[[", "]]"), ("{{", "}}")):
        depth = 0
        ok = True
        i = 0
        while i < len(text):
            if text.startswith(op, i):
                depth += 1
                i += len(op)
            elif text.startswith(cl, i):
                depth -= 1
                if depth < 0:
                    ok = False
                    break
                i += len(cl)
            else:
                i += 1
        if not ok or depth != 0:
            bad.append(f"{op} {cl}")
    return bad


def _find_image(val: str, search_dirs: list[Path], pkg_root: Path) -> bool:
    s = str(val).strip()
    if not s:
        return True
    if re.match(r"^(https?:|file:|data:|blob:)", s, re.I):
        return True
    if re.match(r"^/?assets/", s):
        clean = re.sub(r"^/?assets/", "", s)
        if (pkg_root / "assets" / clean).is_file():
            return True
    p = Path(s)
    if p.is_absolute() and p.is_file():
        return True
    for base in search_dirs:
        if (base / s).is_file() or (base / p.name).is_file():
            return True
    # tolerant: other letter case / other extension (photo.png on disk as photo.jpg), as the stage resolves it
    from .imageref import find_image
    return find_image(re.sub(r"^/?assets/", "", s), list(search_dirs) + [pkg_root / "assets"]) is not None


def _collect_image_refs(
    obj: Any, schema_img_keys: set[str], out: list[str], parent_key: str = ""
) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str):
                s = v.strip()
                if not s:
                    continue
                is_img_key = k in IMAGE_KEYS or k in schema_img_keys or (k == "image" and parent_key == "background")
                has_ext = s.lower().endswith(IMAGE_EXTS)
                if is_img_key or (has_ext and k not in {"text", "title", "say", "subtitle", "quote", "finding"}):
                    out.append(s)
            else:
                _collect_image_refs(v, schema_img_keys, out, k)
    elif isinstance(obj, list):
        for item in obj:
            _collect_image_refs(item, schema_img_keys, out, parent_key)


def _iter_markup_strings(obj: Any, parent_key: str = "") -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in SKIP_MARKUP_KEYS:
                continue
            if isinstance(v, str):
                out.append((k, v))
            else:
                out.extend(_iter_markup_strings(v, k))
    elif isinstance(obj, list):
        for item in obj:
            if isinstance(item, str):
                if parent_key not in SKIP_MARKUP_KEYS:
                    out.append((parent_key or "item", item))
            else:
                out.extend(_iter_markup_strings(item, parent_key))
    return out


def format_issue(slide_no: int, level: str, message: str) -> str:
    """Format a lint finding like 'slide 07  WARN  title is 84 chars (max 70)'."""
    return f"slide {slide_no:02d}  {level}  {message}"


_INTERNAL_LABEL_RE = re.compile(
    r"^(?:(?:the\s+)?(?:re[-\s]?)?hooks?(?:\s+(?:title|question|line|moment|beat|consequence|scene|section))?"
    r"|(?:\d{1,2}:\d{2}\s*)+(?:(?:the\s+)?hook\w*)?"
    r"|cold\s+open|open[-\s]?loop|payoff(?:[-\s]promise)?|cliff[-\s]?hanger|tease|teaser|retention(?:\s+\w+)?"
    r"|cta|call\s+to\s+action|b[-\s]?roll|callback|setup|beat\s*\d+|\d+\s+camera\s+shots?|viral(?:\s+\w+){0,3}"
    r"|podcast\s+visual\s+reel|قلاب.*|[۰-۹0-9]+\s*شات.*|سکانس ویدیویی.*|ریل تصویری.*)$", re.I)


def internal_label_parts(text) -> list[str]:
    """Segments of an on-screen label that are production words ("hook", "cold open", "00:00") — the stage hides them."""
    parts = [p.strip() for p in re.split(r"\s*(?:·|\||—|•|//)\s*", re.sub(r"[*~=_]", "", str(text or ""))) if p.strip()]
    return [p for p in parts if _INTERNAL_LABEL_RE.match(re.sub(r"\s+", " ", p))]



def lint_video(video_dir: str | Path, pkg_root: Path | None = None) -> list[tuple[int, str, str]]:
    """Validate a video project directory (video.yaml) and return (slide_no, level, message) items."""
    root = pkg_root or PKG_ROOT
    target = Path(video_dir)
    issues: list[tuple[int, str, str]] = []

    if target.is_file():
        yaml_path = target
        vdir = target.parent
    else:
        vdir = target
        yaml_path = next((vdir / name for name in ("video.yaml", "video.yml", "project.yaml", "project.json") if (vdir / name).is_file()), None)  # type: ignore[assignment]

    if not vdir.exists():
        return [(0, "ERROR", f"video directory not found: {vdir}")]
    if not yaml_path or not yaml_path.is_file():
        return [(0, "ERROR", f"video.yaml not found in {vdir}")]

    try:
        doc = _load_yaml(yaml_path)
    except Exception as exc:
        return [(0, "ERROR", f"invalid YAML in {yaml_path.name}: {exc}")]

    if not isinstance(doc, dict):
        return [(0, "ERROR", f"{yaml_path.name} must contain a YAML mapping")]

    transitions = load_transitions(root / "stage" / "fx.js")
    from .calm import TRANSITIONS as _CALM_TR, calm_issues, is_calm, lint_hint
    transitions |= set(_CALM_TR)  # calm cinema: dissolve, warm-dissolve, push-dissolve, blur-dissolve, dip-warm
    top_tr = doc.get("transition")
    if top_tr is not None and str(top_tr).strip() != "" and str(top_tr).strip() not in transitions:
        issues.append((0, "ERROR", f"unknown transition '{top_tr}'"))

    pres = doc.get("presenter")
    if pres is not None and str(pres).strip() != "":
        from .presenter import normalize_presenter
        if normalize_presenter(pres, default="?") == "?":
            issues.append((0, "ERROR", f"invalid presenter '{pres}' (expected visible or hidden)"))

    slides = doc.get("slides")
    if not isinstance(slides, list) or not slides:
        issues.append((0, "ERROR", "missing or empty 'slides' list"))
        return issues

    schemas, aliases = load_schemas(root)
    all_tpl_keys = sorted(set(schemas.keys()) | set(aliases.keys()))

    search_dirs: list[Path] = [vdir]
    if isinstance(doc.get("images"), list):
        for p in doc["images"]:
            search_dirs.append((vdir / str(p)).resolve())
    search_dirs.extend([vdir / "img", root / "assets"])

    prev_tpl: str | None = None
    raw_slides_prev: Any = None
    prev_comp: str | None = None
    run_len = 1
    for idx, raw_slide in enumerate(slides, start=1):
        if isinstance(raw_slide, str):
            slide: dict[str, Any] = {"template": "quote", "text": raw_slide}
        elif isinstance(raw_slide, dict):
            slide = raw_slide
        else:
            issues.append((idx, "ERROR", "slide entry must be a mapping"))
            prev_tpl = None
            continue

        raw_tpl = slide.get("template")
        tpl_name: str | None = None
        schema: dict[str, Any] | None = None

        if raw_tpl is None or str(raw_tpl).strip() == "":
            issues.append((idx, "ERROR", "missing required field 'template'"))
        else:
            rt = str(raw_tpl).strip()
            resolved = aliases.get(rt) or aliases.get(rt.replace("-", "_"))
            if resolved and resolved in schemas:
                tpl_name = resolved
                schema = schemas[resolved]
            else:
                close = difflib.get_close_matches(rt, all_tpl_keys, n=1, cutoff=0.45)
                hint = f" (did you mean '{aliases.get(close[0], close[0])}'?)" if close else ""
                issues.append((idx, "ERROR", f"unknown template '{rt}'{hint}"))

        # Same template more than twice in a row reads as a slideshow. A beat that `continues` the previous
        # one (one shot carried across beats) or reframes the same photo is one continuous scene, not a repeat.
        same_scene = bool(slide.get("continues")) or (
            isinstance(raw_slides_prev, dict) and slide.get("photo") and slide.get("photo") == raw_slides_prev.get("photo"))
        comp = f"{tpl_name}:{slide.get('mode') or slide.get('phase') or ''}" if tpl_name else None
        if tpl_name and prev_tpl and comp == prev_comp:
            run_len = run_len + 1 if not same_scene else run_len
            issues.append((idx, "INFO", f"duplicate consecutive template '{tpl_name}'"))
            if run_len >= 3:
                issues.append((idx, "WARN", f"template '{tpl_name}' used {run_len} times in a row — vary the composition (or mark the beat `continues: true`)"))
        else:
            run_len = 1
        prev_tpl = tpl_name
        prev_comp = comp
        raw_slides_prev = slide
        ctr = slide.get("cine_transition")
        if ctr is not None and str(ctr) not in CINE_TRANSITIONS:
            issues.append((idx, "ERROR", f"unknown cine_transition '{ctr}' (expected {', '.join(sorted(CINE_TRANSITIONS))})"))
        # production words in on-screen labels are hidden by the stage; tell the writer so the title can be rewritten
        if not slide.get("show_internal_labels"):
            for _k in ("chapter_title", "eyebrow", "kicker", "badge", "tag"):
                _bad = internal_label_parts(slide.get(_k)) if isinstance(slide.get(_k), str) else []
                if _bad:
                    issues.append((idx, "WARN", f"{_k} '{slide.get(_k)}' has production words ({', '.join(_bad)}) — hidden on screen; write a viewer-facing label and put production words in writer_note"))
        # on-screen retention text must quote the narration (never invent spoken words)
        _say_n = _nw(slide.get("say"))
        _say_w = set(_say_n.split())
        _sl = slide.get("cine_slam")
        for _x in (_sl if isinstance(_sl, list) else ([_sl] if _sl else [])):
            _w = (_x.get("word") if isinstance(_x, dict) else _x) or ""
            _wn = _nw(_w).strip()
            if _wn and not all(any(sw == p or sw.startswith(p) for sw in _say_w) for p in _wn.split()):
                issues.append((idx, "ERROR", f"cine_slam word '{_w}' is not in the narration (say)"))
        _te = slide.get("cine_tease")
        if _te:
            _tn = " ".join(_nw(_te).split())
            if _tn not in " ".join(_say_n.split()):
                issues.append((idx, "ERROR", f"cine_tease '{_te}' must be a phrase of the narration (say)"))
        shot = slide.get("shot")
        if shot is not None:
            ok = isinstance(shot, dict) and all(isinstance(shot.get(k, {}), dict) for k in ("from", "to"))
            if ok:
                for k in ("from", "to"):
                    z = (shot.get(k) or {}).get("z", 1)
                    if not isinstance(z, (int, float)) or z < 1 or z > 2.5:
                        ok = False
            if not ok:
                issues.append((idx, "ERROR", "invalid 'shot' (expected {from:{x,y,z}, to:{x,y,z}} with 1 <= z <= 2.5)"))

        # Layout validation
        lay = slide.get("layout")
        if lay is not None and str(lay).strip() != "":
            if str(lay).strip().upper() not in VALID_LAYOUTS:
                issues.append((idx, "ERROR", f"invalid layout '{lay}' (expected SLIDE, SCAM, or CAM)"))
        if isinstance(slide.get("steps"), list):
            for st in slide["steps"]:
                if isinstance(st, dict) and st.get("layout") is not None and str(st["layout"]).strip() != "":
                    if str(st["layout"]).strip().upper() not in VALID_LAYOUTS:
                        issues.append((idx, "ERROR", f"invalid step layout '{st['layout']}' (expected SLIDE, SCAM, or CAM)"))

        # Transition validation
        tr = slide.get("transition")
        if tr is not None and str(tr).strip() != "" and str(tr).strip() not in transitions:
            issues.append((idx, "ERROR", f"unknown transition '{tr}'"))

        # Schema checks
        schema_img_keys: set[str] = set()
        if schema is not None:
            fields = schema.get("fields") or []
            allowed = set(COMMON_KEYS)
            for f in fields:
                k = f.get("key")
                if not k:
                    continue
                allowed.add(k)
                if f.get("type") == "image":
                    schema_img_keys.add(k)

                val = slide.get(k)
                is_empty = (
                    val is None
                    or (isinstance(val, str) and val.strip() == "")
                    or (isinstance(val, (list, dict)) and len(val) == 0)
                )
                if f.get("required") and is_empty:
                    issues.append((idx, "ERROR", f"missing required field '{k}' for template '{tpl_name}'"))

                if f.get("type") == "select" and not is_empty and k != "transition":
                    opts = [o[0] if isinstance(o, (list, tuple)) else o for o in (f.get("options") or [])]
                    if opts and val not in opts:
                        issues.append((idx, "ERROR", f"invalid value '{val}' for '{k}' (expected {', '.join(map(str, opts))})"))

            for k in slide:
                if k not in allowed and not k.endswith(("_word", "_at")):
                    close_k = difflib.get_close_matches(k, sorted(allowed), n=1, cutoff=0.6)
                    hint = f" (did you mean '{close_k[0]}'?)" if close_k else ""
                    issues.append((idx, "WARN", f"unknown field '{k}' for template '{tpl_name}'{hint}"))

        # Missing teleprompter say
        say = slide.get("say")
        if say is None or (isinstance(say, str) and say.strip() == ""):
            issues.append((idx, "WARN", "missing 'say' teleprompter text"))

        # Readability checks (after stripping markup)
        for k, v in slide.items():
            if not isinstance(v, str):
                continue
            plain_len = len(strip_markup(v).strip())
            if k in TITLE_KEYS or (k.endswith("_title") and k != "x_title"):
                if plain_len > 70:
                    issues.append((idx, "WARN", f"{k} is {plain_len} chars (max 70)"))
            elif k in BODY_KEYS or k.endswith("_body"):
                if plain_len > 220:
                    issues.append((idx, "WARN", f"{k} is {plain_len} chars (max 220)"))

        # Unbalanced markup
        for k, txt in _iter_markup_strings(slide):
            bad = _unbalanced_tokens(txt)
            if bad:
                issues.append((idx, "WARN", f"unbalanced markup ({', '.join(bad)}) in '{k}'"))

        # Missing image files
        img_refs: list[str] = []
        _collect_image_refs(slide, schema_img_keys, img_refs)
        seen_imgs: set[str] = set()
        for ref in img_refs:
            if ref in seen_imgs:
                continue
            seen_imgs.add(ref)
            if not _find_image(ref, search_dirs, root):
                issues.append((idx, "ERROR", f"missing image file '{ref}'"))
        # host_cam (docs/host-cam.md): the host's own camera clip must exist next to the video
        if isinstance(slide, dict) and isinstance(slide.get("clip"), str) and slide["clip"].strip():
            from .project import resolve_asset_path
            if resolve_asset_path(vdir, slide["clip"], kind="file") is None:
                issues.append((idx, "ERROR", f"missing camera clip '{slide['clip']}' — put the host's recorded clip in the video "
                                             "folder (e.g. cam/hook.mp4; docs/host-cam.md)"))

    issues.extend(focus_issues(vdir, slides))
    if doc.get("style"):
        from .catalog import lint_style
        issues.extend(lint_style(doc))
        issues.extend(license_issues(vdir, doc, slides))
    from .series import series_issues
    issues.extend(series_issues(vdir, doc, [s if isinstance(s, dict) else {} for s in slides]))  # series bible (documentary)
    # debate format, host on camera, Iran-only editorial stance, viral packaging gate (2027-01-01; PRINCIPLES #26, #35, #36)
    from .debate import lint_issues as debate_lint
    issues.extend(debate_lint(vdir, doc, slides))
    if is_calm(doc):
        # calm cinema (PRINCIPLES.md → Calm cinema) replaces the fast-format density rules (#20)
        issues.extend(calm_issues(vdir, doc, [s if isinstance(s, dict) else {} for s in slides]))
        # authentic host + variety (PRINCIPLES #26–#30, docs/authenticity.md): soft WARNs only
        from .authenticity import authenticity_issues
        issues.extend(authenticity_issues(vdir, doc, [s if isinstance(s, dict) else {} for s in slides]))
    else:
        issues.extend(lint_hint(doc, vdir))
        # visual density (PRINCIPLES #20): no photo on 2 beats in a row, <= 2 uses, a fast-cut opening
        from .density import density_issues
        issues.extend(density_issues([s for s in slides if isinstance(s, dict)]))
    # every beat shows a picture (#20 addendum) · circles only on real evidence (#22) — visuals.py
    from .visuals import image_issues
    issues.extend(image_issues(vdir, doc, slides, root))
    # historical documentary system (khordegir/history, docs/historical-visual-system/HANDOFF.md): theme registration for every
    # project; the history: block (contract version, sources, asset registry) and historical scene payloads
    from .history.validate import project_issues, slide_scene_issues, theme_issues
    issues.extend(theme_issues(doc, slides, root))
    issues.extend(project_issues(vdir, doc, root))
    issues.extend(slide_scene_issues(vdir, doc, slides, schemas, aliases))
    issues.extend(fit_issues(vdir, yaml_path))
    return issues


# ---------------------------------------------------------------- licence log (publish rules: real photos first)
def license_issues(vdir: Path, doc: dict, slides: list) -> list[tuple[int, str, str]]:
    """Styles whose `publish.lint.license_log` is on: every project picture the deck shows must have a line in
    img/LICENSES.md (source, author, licence for real photos; 'AI-generated' + prompt for illustrations)."""
    try:
        from .catalog import load_style
        cfg = ((load_style(str(doc.get("style"))).get("publish") or {}).get("lint") or {})
    except Exception:
        return []
    if not cfg.get("license_log"):
        return []
    from .density import beat_images
    used: list[str] = []
    for s in slides:
        if isinstance(s, dict):
            for n in sorted(beat_images(s)):
                if n not in used:
                    used.append(n)
    local = [n for n in used if (vdir / "img" / n).is_file()]
    if not local:
        return []
    log = vdir / "img" / "LICENSES.md"
    if not log.is_file():
        return [(0, "WARN", f"publish: {len(local)} project picture(s) but no img/LICENSES.md — log source, author and licence for every file (AI: say so + prompt)")]
    txt = log.read_text(encoding="utf-8", errors="replace")
    miss = [n for n in local if n not in txt]
    if miss:
        return [(0, "WARN", f"publish: {len(miss)} picture(s) missing from img/LICENSES.md: {', '.join(miss[:4])}{' …' if len(miss) > 4 else ''}")]
    return []


# ---------------------------------------------------------------- auto-fit (measured on the stage)
FIT_WARN_SCALE = 0.75   # text the stage had to shrink below 75 % of its template size reads as a too-long field


def fit_issues(vdir: Path, yaml_path: Path) -> list[tuple[int, str, str]]:
    """Issues from <project>/out/fit_report.json (written by `khordegir stills` and `khordegir lint --fit`):
    WARN when the stage's auto-fit shrank a text a lot or had to cut it with an ellipsis, INFO for wraps/moves.
    A report older than video.yaml is ignored (re-run `khordegir lint --fit` or `khordegir stills`)."""
    import json as _json
    rp = vdir / "out" / "fit_report.json"
    if not rp.is_file():
        return []
    try:
        data = _json.loads(rp.read_text(encoding="utf-8"))
    except Exception:
        return []
    if float(data.get("yaml_mtime") or 0) + 0.5 < yaml_path.stat().st_mtime:
        return [(0, "INFO", "auto-fit report is older than video.yaml — run `python3 -m khordegir lint --fit .` to re-measure")]
    out: list[tuple[int, str, str]] = []
    for row in data.get("slides") or []:
        n = int(row.get("slide") or 0)
        for f in row.get("fit") or []:
            txt = str(f.get("text") or "")[:48]
            sc = float(f.get("scale") or 1)
            if f.get("ellipsized"):
                out.append((n, "WARN", f"text too long for its box, cut with '…' on screen: \"{txt}\" — shorten the field"))
            elif sc < FIT_WARN_SCALE:
                out.append((n, "WARN", f"auto-fit shrank text to {round(sc * 100)}% to keep it on screen: \"{txt}\" — shorten the field"))
            elif f.get("wrapped") or sc < 0.98:
                out.append((n, "INFO", f"auto-fit {'wrapped' if f.get('wrapped') else 'shrank'} text ({round(sc * 100)}%): \"{txt}\""))
            elif f.get("moved"):
                out.append((n, "INFO", f"auto-fit moved text inside the safe area: \"{txt}\""))
    return out


def focus_issues(vdir: Path, slides: list) -> list[tuple[int, str, str]]:
    """Callout rings that circle nothing (zoom_to_detail) and camera moves that end on an empty area (viral_podcast
    `shot`). zoom_to_detail is corrected by the loader (focus.py) and reported here; camera paths are only warned
    about — they are never rewritten."""
    out: list[tuple[int, str, str]] = []
    try:
        from .focus import EMPTY, FocusCache, image_to_frame, region_stats, resolve_callout
        from .project import CALLOUT_TEMPLATES, resolve_asset_path
    except Exception:  # noqa: BLE001 - Pillow missing: skip the picture checks
        return out
    cache = FocusCache(vdir)
    for idx, s in enumerate(slides, start=1):
        if not isinstance(s, dict):
            continue
        tpl = str(s.get("template") or "")
        try:
            if tpl in CALLOUT_TEMPLATES:
                p = resolve_asset_path(vdir, s.get("image") or s.get("photo"), kind="image")
                res = resolve_callout(s, p, cache) if p else {}
                why = str(res.get("reason") or "")
                if "empty area" in why:
                    lvl = "WARN" if res.get("ring") is False else "INFO"
                    out.append((idx, lvl, f"zoom_to_detail: the focus circles an empty part of the picture — {why.split('→')[-1].strip()}"
                                          " (use focus: auto, or fix the {x, y}; focus_lock: true keeps it)"))
                elif why.startswith("auto: no clear subject"):
                    out.append((idx, "INFO", "zoom_to_detail: no clear subject found in the picture → push-in without a ring"))
            shot = s.get("shot")
            if isinstance(shot, dict) and isinstance(shot.get("to"), dict) and tpl in ("viral_podcast", "photo_beat"):
                to = shot["to"]
                z = float(to.get("z", 1) or 1)
                if z >= 1.6:  # only a close push-in can end on 'nothing'
                    p = resolve_asset_path(vdir, s.get("photo") or s.get("image"), kind="image")
                    if p is not None:
                        st = cache.get(p, "region", f"shot:{to.get('x')},{to.get('y')},{z}", lambda: region_stats(
                            p, *_shot_frame(p, to), 540 / z))
                        if st["fill"] < EMPTY:
                            out.append((idx, "WARN", f"shot ends zoomed {z:g}× on an empty part of the picture ({to.get('x')}, {to.get('y')}) "
                                                     "— the camera path is kept as written; move `shot.to` onto the subject"))
        except Exception:  # noqa: BLE001 - one unreadable picture must not stop the lint
            continue
    cache.save()
    return out


def _shot_frame(p: Path, to: dict) -> tuple[float, float]:
    from PIL import Image

    from .focus import image_to_frame
    with Image.open(p) as im:
        w, h = im.size
    return image_to_frame(w, h, float(to.get("x", 50)), float(to.get("y", 50)))
