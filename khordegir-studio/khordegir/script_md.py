"""script.md: the video's narration as one clean Markdown file in the project folder (PRINCIPLES #24).

Built from video.yaml (the only source of truth): every beat's `say` (plus dialogue turns and mascot lines),
grouped under the deck's chapters, so the whole script is easy to copy into ChatGPT / Gemini / any AI tool.
Regenerated automatically by `new`, `lint`, `stills`, `build`/`render`, `finish` and the Studio server start, and
on demand with `python3 -m khordegir script <project>`. Never edit script.md by hand; edit video.yaml.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPT_NAME = "script.md"
WPM = 150
_MARKUP = re.compile(r"[*_]{1,2}([^*_]+)[*_]{1,2}")


def _clean(text: Any) -> str:
    s = str(text or "").strip()
    s = _MARKUP.sub(r"\1", s)
    return re.sub(r"\s+", " ", s)


def _beat_lines(s: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    dlg = s.get("dialogue")
    if isinstance(dlg, dict) and isinstance(dlg.get("turns"), list):
        for t in dlg["turns"]:
            if isinstance(t, dict) and _clean(t.get("say")):
                who = _clean(t.get("speaker"))
                out.append((f"**{who}:** " if who else "") + _clean(t.get("say")))
    say = _clean(s.get("say"))
    if not say and isinstance(s.get("mascot"), dict):
        say = _clean(s["mascot"].get("say"))
    if say:
        out.insert(0, say)
    return out


def build_script(data: Dict[str, Any]) -> str:
    slides = [s for s in (data.get("slides") or []) if isinstance(s, dict)]
    title = _clean(data.get("title")) or "Untitled video"
    sections: List[tuple[Optional[str], List[str]]] = []
    for s in slides:
        lines = _beat_lines(s)
        if not lines:
            continue
        ch = _clean(s.get("chapter_title")) or None
        if not sections or sections[-1][0] != ch:
            sections.append((ch, []))
        sections[-1][1].extend(lines)
    words = sum(len(l.split()) for _, ls in sections for l in ls)
    mins = words / WPM
    head = [f"# {title}", "",
            f"_{words} words · about {int(mins)}:{int(round((mins % 1) * 60)):02d} at {WPM} words per minute. "
            "Generated from video.yaml; edit video.yaml, not this file._", ""]
    body: List[str] = []
    for ch, ls in sections:
        if ch:
            body += [f"## {ch}", ""]
        # one paragraph per run of beats; a beat ending a sentence keeps flowing like the narration
        para: List[str] = []
        for l in ls:
            if l.startswith("**"):
                if para:
                    body += [" ".join(para), ""]
                    para = []
                body += [l, ""]
                continue
            para.append(l)
            if re.search(r"[.?!…]['\")]*$", l) and len(" ".join(para).split()) >= 60:
                body += [" ".join(para), ""]
                para = []
        if para:
            body += [" ".join(para), ""]
    return "\n".join(head + body).rstrip() + "\n"


def write_script(project_dir: str | Path, quiet: bool = True) -> Optional[Path]:
    """Write <project>/script.md from video.yaml. Never raises (a broken yaml must not block a build)."""
    try:
        from .project import load_yaml
        pdir = Path(project_dir)
        y = pdir / "video.yaml"
        if not y.is_file():
            return None
        data = load_yaml(y.read_text(encoding="utf-8")) or {}
        txt = build_script(data)
        out = pdir / SCRIPT_NAME
        if not out.is_file() or out.read_text(encoding="utf-8") != txt:
            out.write_text(txt, encoding="utf-8")
        if not quiet:
            print(f"script: {out}")
        return out
    except Exception as e:  # pragma: no cover
        if not quiet:
            print(f"script: could not write script.md ({e})")
        return None
