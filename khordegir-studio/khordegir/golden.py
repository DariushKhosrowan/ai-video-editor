"""Golden reproducibility check: rebuild a deck from its video.yaml alone and compare with a stored snapshot.

  snapshot = steps.json (teleprompter/OBS export, byte-exact) + the cinematic edit list (transition + camera
             per beat, from a cues-only reel pass) + the reel cue sheet + small greyscale thumbnails of a few
             settled frames (pixel tolerance, so font hinting / GPU noise does not fail the check)

  python3 -m khordegir golden <project>             # compare with <project>/golden/
  python3 -m khordegir golden <project> --update    # (re)write the snapshot after an intended change
Everything the renderer does is a pure function of the yaml + seek time (seeded per beat), so two builds of the
same yaml under the same frozen style must agree.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_BEATS = (1, 10, 11, 43, 62, 71, 95, 98)
EDL_RANGE = (1, 12)
THUMB = (64, 36)
TOL = 8.0  # mean absolute difference on 0–255 greyscale


def _steps(project_dir: Path) -> str:
    from .outputs import export_obs_bundle
    from .project import load_project
    proj = load_project(project_dir, auto_lipsync=False)
    with tempfile.TemporaryDirectory() as td:
        export_obs_bundle(proj, td)
        return (Path(td) / "steps.json").read_text(encoding="utf-8")


def _browser_part(project_dir: Path, beats) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright  # type: ignore
    from PIL import Image  # type: ignore
    import io
    from .project import load_project
    from .reel import _LOAD, _open, _payload, plan_reel
    from .stills import _settle_time
    proj = load_project(project_dir, auto_lipsync=False)
    total = len(proj["slides"])
    plan = plan_reel(proj, EDL_RANGE[0], min(EDL_RANGE[1], total))
    edl, cues, thumbs = [], [], {}
    with sync_playwright() as pw:
        browser, page = _open(pw)
        try:
            for b in plan:
                info = page.evaluate(_LOAD, [_payload(proj["slides"][b["index"] - 1], total), proj["theme"]])
                page.evaluate("t => Stage.seek(t)", b["duration"] - 1 / 30)
                cine = info.get("cine") or {}
                edl.append({"index": b["index"], "start": b["start"], "duration": b["duration"], "template": b["template"],
                            "transition": cine.get("transition"), "camera": cine.get("camera")})
                cues += [{"beat": b["index"], "t": round(float(c["t"]), 3), "type": c["type"]} for c in info.get("cues") or []]
            page.evaluate("() => Stage.cine && Stage.cine.reset()")
            for n in beats:
                if n > total:
                    continue
                s = proj["slides"][n - 1]
                page.evaluate("() => Stage.cine && Stage.cine.reset()")
                info = page.evaluate(_LOAD, [_payload(s, total), proj["theme"]])
                page.evaluate("t => Stage.seek(t)", _settle_time(info or {}))
                page.wait_for_timeout(150)
                im = Image.open(io.BytesIO(page.screenshot(type="png"))).convert("L").resize(THUMB, Image.BILINEAR)
                thumbs[str(n)] = list(im.getdata())
        finally:
            browser.close()
    return {"edl": edl, "cues": cues, "thumbs": thumbs}


def snapshot(project_dir: str | Path, beats=DEFAULT_BEATS, browser: bool = True) -> Dict[str, Any]:
    p = Path(project_dir)
    snap: Dict[str, Any] = {"steps": _steps(p)}
    if browser:
        snap.update(_browser_part(p, beats))
    return snap


def write(project_dir: str | Path, golden_dir: Optional[str | Path] = None, beats=DEFAULT_BEATS) -> str:
    g = Path(golden_dir) if golden_dir else Path(project_dir) / "golden"
    g.mkdir(parents=True, exist_ok=True)
    snap = snapshot(project_dir, beats)
    (g / "steps.json").write_text(snap["steps"], encoding="utf-8")
    (g / "edit-list.json").write_text(json.dumps(snap["edl"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (g / "cues.json").write_text(json.dumps(snap["cues"], ensure_ascii=False) + "\n", encoding="utf-8")
    (g / "thumbs.json").write_text(json.dumps({"size": THUMB, "tolerance": TOL, "beats": snap["thumbs"]}) + "\n", encoding="utf-8")
    return str(g)


def compare(project_dir: str | Path, golden_dir: Optional[str | Path] = None, browser: bool = True) -> List[str]:
    """Empty list = reproduced. Otherwise one line per difference."""
    g = Path(golden_dir) if golden_dir else Path(project_dir) / "golden"
    errs: List[str] = []
    want_steps = (g / "steps.json").read_text(encoding="utf-8")
    thumbs = json.loads((g / "thumbs.json").read_text(encoding="utf-8")) if (g / "thumbs.json").is_file() else {"beats": {}}
    beats = tuple(int(k) for k in thumbs.get("beats", {}))
    snap = snapshot(project_dir, beats or DEFAULT_BEATS, browser=browser)
    if snap["steps"] != want_steps:
        errs.append("steps.json differs (narration / beat order / layouts changed)")
    if not browser:
        return errs
    want_edl = json.loads((g / "edit-list.json").read_text(encoding="utf-8"))
    for a, b in zip(want_edl, snap["edl"]):
        if a != b:
            errs.append(f"edit list beat {a.get('index')}: {a} != {b}")
    if len(want_edl) != len(snap["edl"]):
        errs.append("edit list length differs")
    want_cues = json.loads((g / "cues.json").read_text(encoding="utf-8"))
    if want_cues != snap["cues"]:
        errs.append(f"cue sheet differs ({len(want_cues)} vs {len(snap['cues'])} cues)")
    tol = float(thumbs.get("tolerance", TOL))
    for k, ref in thumbs.get("beats", {}).items():
        got = snap["thumbs"].get(k)
        if not got:
            errs.append(f"beat {k}: no frame")
            continue
        mad = sum(abs(x - y) for x, y in zip(ref, got)) / len(ref)
        if mad > tol:
            errs.append(f"beat {k}: frame differs (mean abs diff {mad:.1f} > {tol})")
    return errs
