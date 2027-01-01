"""Project loader and normalizer for Khordegir Studio (`video.yaml` single source of truth).

Preserves every existing schema key, resolves relative images, audio files, viseme tracks,
template aliases (including `mascot_talk`), and multi-format dimensions (`16:9`, `9:16`, `1:1`).
Works both with PyYAML installed AND cleanly offline with zero external deps via a fallback parser.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .index import load_template_entries
from .mascot_lipsync import analyze_audio, analyze_prosody, derive_prosody_path
from .presenter import apply_presenter_to_slide, resolve_project_presenter
from .puppet_schema import normalize_dialogue_config, normalize_puppet_config
from .srt import load_srt_file, parse_srt

try:
    import yaml as _pyyaml  # type: ignore
except ImportError:
    _pyyaml = None

PKG_DIR = Path(__file__).resolve().parent

FORMATS: Dict[str, Tuple[int, int]] = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
}


def resolve_format_size(fmt: Optional[str]) -> Tuple[int, int]:
    key = str(fmt or "16:9").strip()
    return FORMATS.get(key, FORMATS["16:9"])


def _strip_yaml_comment(line: str) -> str:
    in_sq = False
    in_dq = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq and (idx == 0 or line[idx - 1] != "\\"):
            in_dq = not in_dq
        elif ch == "#" and not in_sq and not in_dq:
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx].rstrip()
    return line.rstrip()


def _parse_scalar(val: str) -> Any:
    s = val.strip()
    if s == "" or s in ("~", "null", "Null", "NULL"):
        return None
    if s in ("true", "True", "TRUE"):
        return True
    if s in ("false", "False", "FALSE"):
        return False
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        if s.startswith('"'):
            try:
                return json.loads(s)
            except Exception:
                return s[1:-1]
        return s[1:-1].replace("''", "'")
    if (s.startswith("[") and s.endswith("]")) or (s.startswith("{") and s.endswith("}")):
        try:
            return json.loads(s)
        except Exception:
            if s.startswith("[") and s.endswith("]"):
                inner = s[1:-1].strip()
                if not inner:
                    return []
                return [_parse_scalar(x) for x in inner.split(",")]
    if re.fullmatch(r"[-+]?\d+", s):
        return int(s)
    if re.fullmatch(r"[-+]?(?:\d+\.\d*|\.\d+)", s):
        return float(s)
    return s


def _split_kv(text: str) -> Optional[Tuple[str, str]]:
    in_sq = False
    in_dq = False
    for idx, ch in enumerate(text):
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_dq and (idx == 0 or text[idx - 1] != "\\"):
            in_dq = not in_dq
        elif ch == ":" and not in_sq and not in_dq:
            if idx + 1 == len(text) or text[idx + 1].isspace():
                key = text[:idx].strip().strip("\"'")
                rest = text[idx + 1 :].strip()
                return key, rest
    return None


def _stdlib_yaml_load(text: str) -> Any:
    """Minimal deterministic YAML subset loader covering all video.yaml constructs."""
    raw_lines = text.splitlines()
    tokens: List[Tuple[int, str]] = []
    i = 0
    while i < len(raw_lines):
        cleaned = _strip_yaml_comment(raw_lines[i])
        if not cleaned.strip():
            i += 1
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        stripped = cleaned.strip()
        # Handle block scalars | and >
        kv = _split_kv(stripped)
        if kv and kv[1] in ("|", "|-", ">", ">-"):
            mode = kv[1][0]
            block: List[str] = []
            j = i + 1
            base_ind: Optional[int] = None
            while j < len(raw_lines):
                ln = raw_lines[j]
                if not ln.strip():
                    block.append("")
                    j += 1
                    continue
                ind_j = len(ln) - len(ln.lstrip(" "))
                if ind_j <= indent:
                    break
                if base_ind is None:
                    base_ind = ind_j
                block.append(ln[base_ind:])
                j += 1
            while block and block[-1] == "":
                block.pop()
            joined = ("\n" if mode == "|" else " ").join(block)
            tokens.append((indent, f"{kv[0]}: {json.dumps(joined, ensure_ascii=False)}"))
            i = j
            continue
        tokens.append((indent, stripped))
        i += 1

    if not tokens:
        return {}

    def parse_block(idx: int, min_indent: int) -> Tuple[Any, int]:
        if idx >= len(tokens):
            return {}, idx
        cur_ind, first = tokens[idx]
        if first.startswith("- ") or first == "-":
            arr: List[Any] = []
            while idx < len(tokens):
                ind, txt = tokens[idx]
                if ind < cur_ind or (not txt.startswith("- ") and txt != "-"):
                    break
                item_str = txt[1:].strip()
                idx += 1
                if not item_str:
                    val, idx = parse_block(idx, ind + 1)
                    arr.append(val)
                else:
                    kv = _split_kv(item_str)
                    if kv:
                        obj: Dict[str, Any] = {}
                        k, rest = kv
                        if rest:
                            obj[k] = _parse_scalar(rest)
                        else:
                            sub, idx = parse_block(idx, ind + 2)
                            obj[k] = sub
                        while idx < len(tokens) and tokens[idx][0] > ind and not tokens[idx][1].startswith("-"):
                            s_ind, s_txt = tokens[idx]
                            skv = _split_kv(s_txt)
                            if not skv:
                                break
                            sk, srest = skv
                            idx += 1
                            if srest:
                                obj[sk] = _parse_scalar(srest)
                            else:
                                sub, idx = parse_block(idx, s_ind + 1)
                                obj[sk] = sub
                        arr.append(obj)
                    else:
                        arr.append(_parse_scalar(item_str))
            return arr, idx

        mapping: Dict[str, Any] = {}
        while idx < len(tokens):
            ind, txt = tokens[idx]
            if ind < min_indent or txt.startswith("- ") or txt == "-":
                break
            kv = _split_kv(txt)
            if not kv:
                idx += 1
                continue
            k, rest = kv
            idx += 1
            if rest:
                mapping[k] = _parse_scalar(rest)
            else:
                if idx < len(tokens) and tokens[idx][0] > ind:
                    sub, idx = parse_block(idx, ind + 1)
                    mapping[k] = sub
                else:
                    mapping[k] = None
        return mapping, idx

    parsed, _ = parse_block(0, tokens[0][0])
    return parsed if isinstance(parsed, dict) else {}


def load_yaml(text: str) -> Dict[str, Any]:
    if _pyyaml is not None:
        data = _pyyaml.safe_load(text)
        return data if isinstance(data, dict) else {}
    # Prefer js-yaml via Node if available for 100% YAML fidelity, else stdlib subset parser
    node_bin = shutil.which("node")
    js_yaml = PKG_DIR / "vendor" / "js-yaml.min.js"
    if node_bin and js_yaml.is_file():
        script = (
            "const fs=require('fs'), y=require(process.argv[1]);"
            "const doc=y.load(fs.readFileSync(0,'utf8'));"
            "process.stdout.write(JSON.stringify(doc || {}));"
        )
        proc = subprocess.run(
            [node_bin, "-e", script, str(js_yaml)],
            input=text.encode("utf-8"),
            capture_output=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout:
            data = json.loads(proc.stdout.decode("utf-8"))
            if isinstance(data, dict):
                return data
    return _stdlib_yaml_load(text)


def build_alias_map() -> Dict[str, str]:
    aliases: Dict[str, str] = {}
    for entry in load_template_entries(PKG_DIR):
        name = entry["name"]
        aliases[name] = name
        aliases[name.replace("_", "-")] = name
        for al in entry.get("schema", {}).get("aliases", []) or []:
            aliases[str(al)] = name
            aliases[str(al).replace("-", "_")] = name
    return aliases


def resolve_asset_path(project_dir: Path, raw: Any, *, kind: str = "file") -> Optional[Path]:
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    if not s or re.match(r"^(https?:|data:|blob:)", s):
        return None
    if s.startswith("/assets/") or s.startswith("assets/"):
        rel = s.lstrip("/")[len("assets/"):]
        cand = PKG_DIR / "assets" / rel
        if cand.exists():
            return cand
        if kind == "image":
            from .imageref import resolve_image
            return resolve_image(rel, (PKG_DIR / "assets",))
        return None
    clean = s.lstrip("/")
    for base in (project_dir, project_dir / "img", project_dir / "audio", PKG_DIR / "assets"):
        cand = base / clean
        if cand.exists():
            if kind == "image":
                from .imageref import browser_ready
                return browser_ready(cand)
            return cand
    if kind == "image":
        # tolerant lookup: other letter case, other extension (photo.png -> photo.jpg), tiff/heic converted to jpg
        from .imageref import resolve_image
        return resolve_image(clean, (project_dir / "img", project_dir, PKG_DIR / "assets"))
    return None


def load_project(
    project_dir: str | Path,
    *,
    auto_lipsync: bool = True,
    fps: int = 30,
    presenter: Optional[str] = None,
) -> Dict[str, Any]:
    """Load and normalize a Khordegir project directory containing `video.yaml`.

    ``presenter`` overrides the yaml ``presenter`` key ("visible" | "hidden"); hidden turns every
    SCAM/CAM slide into a full-frame SLIDE (see presenter.py)."""
    pdir = Path(project_dir).resolve()
    yaml_path = pdir / "video.yaml"
    if not yaml_path.is_file():
        raise FileNotFoundError(f"video.yaml not found in {pdir}")

    data = load_yaml(yaml_path.read_text(encoding="utf-8"))
    if isinstance(data.get("theme"), str):  # theme alias (asho-history → mazda-media, history/themes.py THEME_ALIASES)
        from .history.themes import resolve_theme
        data["theme"] = resolve_theme(data["theme"])
    alias_map = build_alias_map()
    style = None
    if data.get("style"):
        from .catalog import apply_style
        style = apply_style(data)  # frozen preset: project defaults + per-component defaults (never overrides the yaml)

    proj_seed = int(data.get("seed", 0) or 0)
    proj_format = str(data.get("format", "16:9") or "16:9")
    proj_presenter = resolve_project_presenter(data, presenter)
    proj_puppet_raw = data.get("puppet") if isinstance(data.get("puppet"), dict) else None
    proj_puppet_norm = normalize_puppet_config(proj_puppet_raw) if proj_puppet_raw is not None else None
    slides_in = data.get("slides") or []
    normalized_slides: List[Dict[str, Any]] = []

    inherited_keys = (
        "preset",
        "transition",
        "transitionTiming",
        "transition_timing",
        "motionPersonality",
        "motion_personality",
        "motionPace",
        "motion_pace",
        "motionSpeed",
        "motion_speed",
        "stepDelay",
        "step_delay",
        "revealMode",
        "reveal_mode",
        "textMotion",
        "text_motion",
        "captionStyle",
        "caption_style",
        "brandKit",
        "camera",
        "cameraConfig",
        "ambience",
        "particles",
        "weather",
        "logo",
        "logo_motion",
        "logo_position",
        "logo_text",
        "livingStage",
        "motionCurve",
        "srt",
        "fps",
        "transparent",
        "shot",
        "lighting",
        "scene",
        "reading_bar",
        "bg_dim",
        "bg_blur",
        "film_grain",
        "luxury_sheen",
        "chapter_bar",
        "edit_style",
        "cine_kit",
        "progress_chip",
        "hide_captions",
    )

    for idx, raw_slide in enumerate(slides_in):
        if not isinstance(raw_slide, dict):
            continue
        s = json.loads(json.dumps(raw_slide))
        apply_presenter_to_slide(s, proj_presenter)
        raw_tpl = str(s.get("template") or "quote").strip()
        tpl_norm = alias_map.get(raw_tpl) or alias_map.get(raw_tpl.replace("-", "_")) or raw_tpl.replace("-", "_")
        s["template"] = tpl_norm
        s["_num"] = idx + 1
        s["_seed"] = f"{pdir.name}:{proj_seed}:{idx + 1}"
        if "format" not in s or s["format"] == "auto":
            s["format"] = proj_format

        for ik in inherited_keys:
            if ik in data and ik not in s:
                s[ik] = json.loads(json.dumps(data[ik]))

        # Resolve image URIs for local rendering when file exists
        for img_key in (
            "image", "src", "bg_image", "before_image", "after_image", "avatar", "photo",
            "cutaway_image", "evidence_photo", "secondary_photo",
            "a_image", "b_image", "fg_image", "map",
            "photo1", "photo2", "photo3", "photo4", "photo5", "photo6",
        ):
            if isinstance(s.get(img_key), str):
                resolved = resolve_asset_path(pdir, s[img_key], kind="image")
                if resolved is not None:
                    s[f"_{img_key}_path"] = str(resolved)
        bg_field = s.get("background")
        if isinstance(bg_field, dict) and isinstance(bg_field.get("image"), str):
            resolved = resolve_asset_path(pdir, bg_field["image"], kind="image")
            if resolved is not None:
                bg_field["_image_path"] = str(resolved)
        # calm cinema (stage/calm.js): extra shots of a beat (photos, details, muted PD/CC clips) and a beat `video:`
        for list_key in ("shots", "photos"):
            if isinstance(s.get(list_key), list):
                s[list_key] = [({"video": x} if re.search(r"\.(webm|mp4|ogv|mov)$", x, re.I) else {"photo": x}) if isinstance(x, str) else x
                               for x in s[list_key]]
        if isinstance(s.get("video"), str):
            s["video"] = {"video": s["video"]}
        for item in [s.get("video")] + list(s.get("shots") or []) + list(s.get("photos") or []):
            if not isinstance(item, dict):
                continue
            for ik in ("photo", "image"):
                if isinstance(item.get(ik), str):
                    resolved = resolve_asset_path(pdir, item[ik], kind="image")
                    if resolved is not None:
                        item[f"_{ik}_path"] = str(resolved)
            if isinstance(item.get("video"), str):
                resolved = resolve_asset_path(pdir, item["video"], kind="file")
                if resolved is not None:
                    item["_video_path"] = str(resolved)
        # host_cam (templates/host_cam): the host's own recorded camera clip → `_clip_path` (render.py turns it into a file URI)
        if isinstance(s.get("clip"), str) and s["clip"].strip():
            resolved = resolve_asset_path(pdir, s["clip"], kind="file")
            if resolved is not None:
                s["_clip_path"] = str(resolved)
        for list_key in ("events", "cards", "panels", "chapters", "videos", "items"):
            items = s.get(list_key)
            if isinstance(items, list):
                for item in items:
                    for ik in ("image", "photo"):
                        if isinstance(item, dict) and isinstance(item.get(ik), str):
                            resolved = resolve_asset_path(pdir, item[ik], kind="image")
                            if resolved is not None:
                                item[f"_{ik}_path"] = str(resolved)

        # Puppet Schema v2 normalization & project -> slide inheritance (computed before auto-analysis so calibration applies)
        slide_puppet_raw = s.get("puppet") if isinstance(s.get("puppet"), dict) else None
        if slide_puppet_raw is None and isinstance(s.get("mascot"), dict) and isinstance(s["mascot"].get("puppet"), dict):
            slide_puppet_raw = s["mascot"]["puppet"]
        legacy_tone = (s["mascot"].get("tone") if isinstance(s.get("mascot"), dict) else None) or s.get("tone")
        has_puppet_context = (
            slide_puppet_raw is not None
            or proj_puppet_raw is not None
            or tpl_norm in ("mascot_talk", "mascot_pip")
            or isinstance(s.get("mascot"), dict)
        )
        active_cal: Optional[Dict[str, Any]] = None
        if has_puppet_context:
            s["puppet"] = normalize_puppet_config(
                slide_puppet_raw,
                legacy_tone=legacy_tone,
                project_puppet=proj_puppet_raw,
            )
            if isinstance(s["puppet"].get("calibration"), dict) and s["puppet"]["calibration"].get("calibrated"):
                active_cal = s["puppet"]["calibration"]

        # Resolve audio, SRT captions, and viseme_track
        audio_path = resolve_asset_path(pdir, s.get("audio"), kind="audio")
        if audio_path is not None:
            s["_audio_path"] = str(audio_path)

        srt_field = s.get("srt")
        if isinstance(srt_field, str) and srt_field.strip():
            srt_path = resolve_asset_path(pdir, srt_field, kind="srt")
            if srt_path is not None:
                s["_srt_path"] = str(srt_path)
                if "captions" not in s:
                    s["captions"] = load_srt_file(srt_path)
        elif isinstance(s.get("captions"), str) and s["captions"].strip():
            s["captions"] = parse_srt(s["captions"])

        vt_field = s.get("viseme_track")
        vt_path: Optional[Path] = None
        if isinstance(vt_field, dict):
            s["visemeTrack"] = vt_field
        elif isinstance(vt_field, str):
            vt_path = resolve_asset_path(pdir, vt_field, kind="json")
            if vt_path is not None:
                s["visemeTrack"] = json.loads(vt_path.read_text(encoding="utf-8"))

        if "visemeTrack" not in s and audio_path is not None and auto_lipsync:
            tr_path = resolve_asset_path(pdir, s.get("transcript"), kind="json")
            narration_text = str(s.get("say") or (s.get("mascot") or {}).get("say") or "").strip() or None
            s["visemeTrack"] = analyze_audio(
                audio_path,
                transcript_path=tr_path,
                text=narration_text,
                fps=fps,
                calibration=active_cal,
            )

        # Resolve prosody_track (explicit path/object -> sibling *.prosody.json -> auto analyze_prosody)
        pt_field = s.get("prosody_track")
        if isinstance(pt_field, dict):
            s["prosodyTrack"] = pt_field
        elif isinstance(pt_field, str):
            pt_path = resolve_asset_path(pdir, pt_field, kind="json")
            if pt_path is not None:
                s["prosodyTrack"] = json.loads(pt_path.read_text(encoding="utf-8"))
        if "prosodyTrack" not in s and vt_path is not None:
            sib = derive_prosody_path(vt_path)
            if sib.is_file():
                s["prosodyTrack"] = json.loads(sib.read_text(encoding="utf-8"))
        if "prosodyTrack" not in s and audio_path is not None and auto_lipsync:
            s["prosodyTrack"] = analyze_prosody(audio_path, fps=fps, calibration=active_cal)

        # Phase 4 Item 12: Multi-character dialogue normalization & per-character audio/track resolution
        if isinstance(s.get("dialogue"), dict):
            norm_dlg = normalize_dialogue_config(s["dialogue"], project_puppet=proj_puppet_raw)
            if norm_dlg is not None:
                for ch in norm_dlg["characters"]:
                    ch_audio = resolve_asset_path(pdir, ch.get("audio") or (ch.get("puppet") or {}).get("voice", {}).get("audio"), kind="audio")
                    ch_cal = (ch.get("puppet") or {}).get("calibration")
                    if ch_audio is not None:
                        ch["_audio_path"] = str(ch_audio)
                    if isinstance(ch.get("viseme_track"), dict):
                        ch["visemeTrack"] = ch["viseme_track"]
                    elif isinstance(ch.get("viseme_track"), str):
                        ch_vt_p = resolve_asset_path(pdir, ch["viseme_track"], kind="json")
                        if ch_vt_p is not None:
                            ch["visemeTrack"] = json.loads(ch_vt_p.read_text(encoding="utf-8"))
                    if "visemeTrack" not in ch and ch_audio is not None and auto_lipsync:
                        ch_text = " ".join(t["say"] for t in norm_dlg["turns"] if t["speaker"] == ch["id"]).strip() or None
                        ch["visemeTrack"] = analyze_audio(ch_audio, text=ch_text, fps=fps, calibration=ch_cal)
                    if isinstance(ch.get("prosody_track"), dict):
                        ch["prosodyTrack"] = ch["prosody_track"]
                    elif isinstance(ch.get("prosody_track"), str):
                        ch_pt_p = resolve_asset_path(pdir, ch["prosody_track"], kind="json")
                        if ch_pt_p is not None:
                            ch["prosodyTrack"] = json.loads(ch_pt_p.read_text(encoding="utf-8"))
                    if "prosodyTrack" not in ch and ch_audio is not None and auto_lipsync:
                        ch["prosodyTrack"] = analyze_prosody(ch_audio, fps=fps, calibration=ch_cal)
                s["dialogue"] = norm_dlg
                if "duration" not in s and norm_dlg.get("duration"):
                    s["duration"] = norm_dlg["duration"]

        if isinstance(s.get("mascot"), dict):
            if "visemeTrack" in s and "visemeTrack" not in s["mascot"]:
                s["mascot"]["visemeTrack"] = s["visemeTrack"]
            if "prosodyTrack" in s and "prosodyTrack" not in s["mascot"]:
                s["mascot"]["prosodyTrack"] = s["prosodyTrack"]
            if "puppet" in s and "puppet" not in s["mascot"]:
                s["mascot"]["puppet"] = s["puppet"]

        normalized_slides.append(s)

    # Digits follow THIS video's language (English -> 0-9 % , .; Persian -> ۰-۹ ٪ ٬ ٫), stamped on every slide so the
    # stage never falls back to a global default or to the previously open project (see langdigits.py).
    from .langdigits import project_uses_latin_digits
    proj_digits = "latin" if project_uses_latin_digits(data, normalized_slides) else "persian"
    for s in normalized_slides:
        s.setdefault("_totalSlides", len(normalized_slides))
        s["_digits"] = proj_digits  # a slide's own `digits:` / `dir: ltr` still wins on the stage
        if data.get("presentation_labels") is True:  # project opt-out of the clean screen (default: no presentation chrome)
            s.setdefault("presentation_labels", True)
    _inject_chapters(pdir, data, normalized_slides)
    _inject_image_fallbacks(pdir, data, normalized_slides)
    _resolve_callouts(pdir, normalized_slides)
    if any(isinstance(s, dict) and s.get("doc_transition") is not None for s in normalized_slides):
        # Phase 5.3: a match cut opens where the previous map slide's place is at its last frame (per export size)
        from .history.doc_transitions import annotate_project as _doc_annotate
        _doc_annotate(normalized_slides, fps=float(fps or 30))

    return {
        "dir": str(pdir),
        "name": pdir.name,
        "title": data.get("title", pdir.name),
        "theme": data.get("theme", "khordegir-dark"),
        "format": proj_format,
        "presenter": proj_presenter,
        "seed": proj_seed,
        "puppet": proj_puppet_norm,
        "raw": data,
        "slides": normalized_slides,
        "style": data.get("style"),
        "digits": proj_digits,
        "lang": data.get("lang") or ("en" if proj_digits == "latin" else "fa"),
    }


CALLOUT_TEMPLATES = ("zoom_to_detail", "callout", "photo_callout", "zoom-to-detail")


def _resolve_callouts(pdir: Path, slides: List[Dict[str, Any]]) -> None:
    """zoom_to_detail: look at the picture and decide where the ring really goes (focus.resolve_callout) — the
    result rides on the slide as `_callout` {x, y (% of the frame), r, ring, reason}. Camera paths of other templates
    (viral_podcast `shot`) are never rewritten here; lint only warns about them."""
    todo = [s for s in slides if str(s.get("template") or "") in CALLOUT_TEMPLATES]
    if not todo:
        return
    try:
        from .focus import FocusCache, resolve_callout
    except Exception:  # noqa: BLE001 - Pillow missing etc.: templates keep their old behaviour
        return
    cache = FocusCache(pdir)
    for s in todo:
        p = s.get("_image_path") or s.get("_photo_path")
        try:
            res = resolve_callout(s, Path(p) if p else None, cache)
        except Exception:  # noqa: BLE001 - never break loading over a callout
            res = {}
        if res:
            s["_callout"] = res
    cache.save()


def _inject_image_fallbacks(pdir: Path, data: Dict[str, Any], slides: List[Dict[str, Any]]) -> None:
    """No empty dark cards (visuals.py): a text-card beat without a picture borrows its chapter's picture (or the
    nearest non-adjacent one), and a chapter_map tile without one takes its deck chapter's picture."""
    try:
        from .visuals import fill_chapter_map_tiles, plan_image_fallbacks
    except Exception:  # noqa: BLE001
        return
    for i, img in plan_image_fallbacks(data, slides).items():
        s = slides[i]
        s["image"] = img
        s["_image_fallback"] = True
        r = resolve_asset_path(pdir, img, kind="image")
        if r is not None:
            s["_image_path"] = str(r)
    for (i, k), img in fill_chapter_map_tiles(data, slides).items():
        tiles = slides[i].get("chapters")
        if isinstance(tiles, list) and k < len(tiles):
            if not isinstance(tiles[k], dict):
                tiles[k] = {"title": str(tiles[k])}
            tiles[k]["image"] = img
            r = resolve_asset_path(pdir, img, kind="image")
            if r is not None:
                tiles[k]["_image_path"] = str(r)


def _inject_chapters(pdir: Path, data: Dict[str, Any], slides: List[Dict[str, Any]]) -> None:
    """Deck chapter list for chapter_map / progress_chip: the project's `chapters:` list, else every distinct
    `chapter_title` in order (image = the first chapter_map/chapter_card picture of that chapter)."""
    chaps: List[Dict[str, Any]] = []
    explicit = data.get("chapters") if isinstance(data.get("chapters"), list) else None
    order: List[str] = []
    for s in slides:
        ct = str(s.get("chapter_title") or "").strip()
        if ct and ct not in order:
            order.append(ct)
    if explicit:
        chaps = [dict(c) if isinstance(c, dict) else {"title": str(c)} for c in explicit]
    else:
        for ct in order:
            img = None
            for s in slides:
                if str(s.get("chapter_title") or "").strip() != ct:
                    continue
                if s.get("template") in ("chapter_map", "chapter_card"):
                    bg = s.get("background") if isinstance(s.get("background"), dict) else {}
                    img = s.get("image") or s.get("bg_image") or bg.get("image")
                    if img:
                        break
            chaps.append({"title": ct, "short": ct.split("·")[-1].strip().title() if "·" in ct else ct.title(), **({"image": img} if img else {})})
    for c in chaps:
        if isinstance(c.get("image"), str):
            r = resolve_asset_path(pdir, c["image"], kind="image")
            if r is not None:
                c["_image_path"] = str(r)
    if not chaps:
        return
    for s in slides:
        ct = str(s.get("chapter_title") or "").strip()
        s["_chapters"] = json.loads(json.dumps(chaps))
        if ct in order:
            s["_chapter_index"] = order.index(ct) + 1
