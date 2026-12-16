"""OBS & teleprompter output generators for Khordegir Studio
(`steps.json`, `prompter.txt`, `prompter.html`, `steps_data.lua`)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

from .presenter import effective_layout, normalize_presenter

PKG_DIR = Path(__file__).resolve().parent
LAY_LABEL_FA = {"SLIDE": "اسلاید تمام‌صفحه", "SCAM": "اسلاید + من", "CAM": "فقط من"}
LAY_LABEL_EN = {"SLIDE": "full-frame slide", "SCAM": "slide + me", "CAM": "camera only"}


def _theme_is_ltr(theme: Any) -> bool:
    """English/LTR themes declare `dir: "ltr"` in themes/<name>.js."""
    name = str(theme or "").strip()
    if not name:
        return False
    path = PKG_DIR / "themes" / f"{name}.js"
    if not path.is_file():
        return False
    return bool(re.search(r"""dir\s*:\s*["']ltr["']""", path.read_text(encoding="utf-8")))


def _project_is_ltr(project: Dict[str, Any]) -> bool:
    """English video => English/LTR prompter with Latin digits; decided per video (langdigits.py)."""
    if project.get("digits") in ("latin", "persian"):
        return project.get("digits") == "latin"
    from .langdigits import project_uses_latin_digits
    return _theme_is_ltr(project.get("theme")) or project_uses_latin_digits(project, project.get("slides") or [])


_PROMPTER_EN = [
    ('<html lang="fa" dir="rtl">', '<html lang="en" dir="ltr">'),
    ("z-index:3;direction:rtl}", "z-index:3;direction:ltr}"),
    ("const fa=n=>String(n).replace(/\\d/g,d=>'۰۱۲۳۴۵۶۷۸۹'[d]);", "const fa=n=>String(n);"),
    ('title="حالت تمرکز / حداکثر متن (F)">تمرکز (F)<', 'title="Focus mode / max text (F)">Focus (F)<'),
    ("←/→ یا کلیک مرحله · Space اسکرول خودکار · ↑/↓ سرعت · +/- اندازه · M آینه · F تمرکز",
     "←/→ or click: step · Space: auto-scroll · ↑/↓ speed · +/- size · M mirror · F focus"),
    ("'خروج از تمرکز (F)':'تمرکز (F)'", "'Exit focus (F)':'Focus (F)'"),
    ("'مرحله‌ای وجود ندارد'", "'No steps'"),
    ("'پرده '+fa(s.act)+' · مرحله '+fa(s.n)+' از '+fa(S.length)+' · '+s.lay+(s.slide?' · اسلاید '+fa(s.slide):'')",
     "'Act '+fa(s.act)+' · step '+fa(s.n)+' of '+fa(S.length)+' · '+s.lay+(s.slide?' · slide '+fa(s.slide):'')"),
    ("('بعدی: '+nx.lay+(nx.slide?' '+fa(nx.slide):'')+(nx.act!=s.act?' — پایان پرده، ضبط رو قطع کن':'')):'پایان'",
     "('Next: '+nx.lay+(nx.slide?' '+fa(nx.slide):'')+(nx.act!=s.act?' — end of act, stop recording':'')):'End'"),
    ("let info='ضبط نشده';", "let info='not recorded';"),
    ("info='برداشت '+fa(tk.length)+' · '+mmss(dur)", "info='take '+fa(tk.length)+' · '+mmss(dur)"),
    ("info='در حال ضبط · '+mmss(", "info='recording · '+mmss("),
    ("'<b>پرده '+fa(a)+'</b>'+info", "'<b>Act '+fa(a)+'</b>'+info"),
    ("'مجموع ضبط‌شده: '+mmss(tot)+' از حدود '+", "'Recorded: '+mmss(tot)+' of about '+"),
]


def _prompter_html(steps: List[Dict[str, Any]], *, ltr: bool, total_hint: str = "") -> str:
    tpl_path = PKG_DIR / "obs" / "prompter_template.html"
    html = tpl_path.read_text(encoding="utf-8")
    labels = LAY_LABEL_EN if ltr else LAY_LABEL_FA
    data = [
        {"n": st["num"], "act": st.get("act") or 1, "lay": labels.get(st["layout"], st["layout"]),
         "slide": st["num"] if st["file"] else 0, "time": "", "text": st["say"]}
        for st in steps
    ]
    html = html.replace("__STEPS__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    if ltr:
        # English script: read left-to-right (the UI chrome stays as in the template).
        html = html.replace("text-align:right", "text-align:left")
        html = html.replace("</style>", "#txt{direction:ltr;font-family:Inter,'Segoe UI',Arial,sans-serif}</style>", 1)
        # …and the whole page is LTR/English too (lang, timeline order, UI strings, Latin digits)
        for a, b in _PROMPTER_EN:
            html = html.replace(a, b)
    if total_hint:
        html = html.replace("<script>", f"<script>window.TOTAL_HINT={json.dumps(total_hint)};", 1)
    return html


def export_obs_bundle(project: Dict[str, Any], out_dir: str | Path) -> List[str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    steps: List[Dict[str, Any]] = []
    prompter_lines: List[str] = []
    presenter = normalize_presenter(project.get("presenter"))

    for idx, s in enumerate(project.get("slides", []), start=1):
        layout = effective_layout(s.get("layout") or "SLIDE", s.get("presenter") or presenter)
        say = str(s.get("say") or "").strip()
        slide_file = f"slide-{idx:02d}.mp4" if layout != "CAM" else None
        steps.append({
            "num": idx,
            "act": s.get("act"),
            "layout": layout,
            "template": s.get("template", "quote"),
            "file": slide_file,
            "say": say,
            "expression": s.get("expression"),
            "format": s.get("format", project.get("format", "16:9")),
            "presenter": presenter,
        })
        if say:
            prompter_lines.append(f"[{idx:02d} · {layout}] {say}")

    steps_json = out / "steps.json"
    steps_json.write_text(json.dumps(steps, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    prompter_txt = out / "prompter.txt"
    prompter_txt.write_text("\n\n".join(prompter_lines) + "\n", encoding="utf-8")

    lua_lines = [f"-- presenter = {presenter}  (hidden: no webcam layer; every step is a full-frame SLIDE)", "return {"]
    for st in steps:
        file_lua = f'"{st["file"]}"' if st["file"] else "nil"
        say_esc = st["say"].replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
        lua_lines.append(
            f'  {{ num = {st["num"]}, layout = "{st["layout"]}", file = {file_lua}, say = "{say_esc}" }},'
        )
    lua_lines.append("}")
    steps_lua = out / "steps_data.lua"
    steps_lua.write_text("\n".join(lua_lines) + "\n", encoding="utf-8")

    files = [str(steps_json), str(prompter_txt), str(steps_lua)]
    tpl_path = PKG_DIR / "obs" / "prompter_template.html"
    if tpl_path.is_file():
        words = sum(len(st["say"].split()) for st in steps)
        mins = words / 135.0 if words else 0
        hint = f"{int(mins)}:{int(round((mins % 1) * 60)):02d}" if words else ""
        prompter_html = out / "prompter.html"
        prompter_html.write_text(
            _prompter_html(steps, ltr=_project_is_ltr(project), total_hint=hint), encoding="utf-8"
        )
        files.append(str(prompter_html))
    return files
