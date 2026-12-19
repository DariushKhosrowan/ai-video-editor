"""Fast review stills: one settled frame per slide -> PNG/JPEG + contact sheet + PDF + layout QA.

Much faster than a full MP4 render (one screenshot per slide instead of 30 per second), so it is the
pre-recording check: `python3 -m khordegir stills videos/<name> --presenter hidden`.
QA per slide (stills_report.json): text that overflows its box, elements that leave the 1920x1080 frame,
images that failed to load, and (when the presenter is visible) anything inside the camera box.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from .browser import launch_chromium
from .project import PKG_DIR, load_project, resolve_format_size
from .render import _prepare_stage_slide

QA_JS = r"""
() => {
  const st = document.getElementById('stage');
  // measure the layout itself, not the cinematic camera (push-in / parallax) that moves it on screen
  const cams = [...document.querySelectorAll('#stage .cine-world, #stage .cine-tx')];
  const saved = cams.map((c) => c.style.transform);
  cams.forEach((c) => { c.style.transform = 'none'; });
  const sr = st.getBoundingClientRect();
  const sx = 1920 / (sr.width || 1920), sy = 1080 / (sr.height || 1080);
  const out = { overflow: [], offstage: [], brokenImages: [], cam: [] };
  const lb = document.querySelector('#stage .cine-letterbox.bot');
  const lbH = lb ? lb.getBoundingClientRect().height * sy : 0;
  const sel = '.t-hero,.t-h1,.t-body,.t-quote,.t-number,.t-value,.t-label,.t-caption,.t-eyebrow,.vp-viral-text,.vp-stat-num,.vp-stat-lbl';
  document.querySelectorAll('#stage ' + sel).forEach((e) => {
    const cs = getComputedStyle(e);
    if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) return;
    const r0 = e.getBoundingClientRect(); if (!r0.width || !r0.height) return;
    // the glyphs themselves (a box reserved wider than its text, like a count-up number, is not text off-frame)
    let gx0 = 1e9, gy0 = 1e9, gx1 = -1e9, gy1 = -1e9;
    const tw = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); const rg = document.createRange();
    while (tw.nextNode()) { if (!tw.currentNode.nodeValue.trim()) continue; rg.selectNodeContents(tw.currentNode);
      for (const q of rg.getClientRects()) { if (q.width < 0.5) continue; gx0 = Math.min(gx0, q.left); gy0 = Math.min(gy0, q.top); gx1 = Math.max(gx1, q.right); gy1 = Math.max(gy1, q.bottom); } }
    const r = gx1 > gx0 ? { left: gx0, top: gy0, right: gx1, bottom: gy1 } : r0;
    const txt = (e.textContent || '').trim().slice(0, 40);
    if (!txt) return;
    if (e.scrollWidth > e.clientWidth + 2 || e.scrollHeight > e.clientHeight + 4 && cs.overflow !== 'visible') out.overflow.push(txt);
    const x0 = (r.left - sr.left) * sx, y0 = (r.top - sr.top) * sy, x1 = (r.right - sr.left) * sx, y1 = (r.bottom - sr.top) * sy;
    if (x0 < -2 || y0 < -2 || x1 > 1922 || y1 > 1082) out.offstage.push(txt + ' [' + Math.round(x0) + ',' + Math.round(y0) + ',' + Math.round(x1) + ',' + Math.round(y1) + ']');
    else if (lbH > 2 && e.closest('.cine-world') && (y0 < lbH - 2 || y1 > 1080 - lbH + 2)) out.offstage.push(txt + ' [under letterbox ' + Math.round(y0) + '-' + Math.round(y1) + ']');
  });
  document.querySelectorAll('#stage img').forEach((im) => { if (im.complete && im.naturalWidth === 0) out.brokenImages.push(im.getAttribute('src') || ''); });
  if (window.Stage && Stage.camOverlap) out.cam = Stage.camOverlap();
  cams.forEach((c, i) => { c.style.transform = saved[i]; });
  return out;
}
"""


def _settle_time(info: Dict[str, Any]) -> float:
    dur = float(info.get("duration") or 6.0)
    ent = float(info.get("entrances") or 1.6)
    return max(0.1, min(dur - 0.1, ent + 0.9))


def render_stills(
    project_dir: str | Path,
    *,
    out_dir: Optional[str | Path] = None,
    presenter: Optional[str] = None,
    slide_filter: Optional[Sequence[int]] = None,
    image_format: str = "jpg",
    contact_sheet: bool = True,
    pdf: bool = True,
    pdf_width: int = 1280,
    columns: int = 6,
    thumb_width: int = 320,
) -> Dict[str, Any]:
    proj = load_project(project_dir, auto_lipsync=False, presenter=presenter)
    pdir = Path(proj["dir"])
    out = Path(out_dir) if out_dir else pdir / "out" / "stills"
    out.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright  # type: ignore

    stage_uri = (PKG_DIR / "stage" / "stage.html").as_uri()
    allowed = set(int(x) for x in slide_filter) if slide_filter else None
    report: List[Dict[str, Any]] = []
    files: List[Path] = []
    with sync_playwright() as pw:
        browser = launch_chromium(pw)
        try:
            for idx, slide in enumerate(proj["slides"], start=1):
                if allowed is not None and idx not in allowed:
                    continue
                fmt = slide.get("format") or proj.get("format") or "16:9"
                w, h = resolve_format_size(fmt)
                page = browser.new_page(viewport={"width": w, "height": h})
                page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")  # headless capture: pure function of t (no-stall watchdog off)
                page.goto(f"{stage_uri}?format={fmt}", wait_until="load")
                payload = _prepare_stage_slide(slide, fmt, fps=30)
                info = page.evaluate(
                    "async ([slide, theme, fmt]) => await Stage.load(slide, { theme, format: fmt, fps: 30 })",
                    [payload, proj["theme"], fmt],
                ) or {}
                t = _settle_time(info)
                if info.get("cine"):
                    # cinematic beats reveal words on the narration clock: show the frame after the last word
                    from .reel import reel_duration
                    t = max(t, min(float(info.get("duration") or 6) - 0.1, reel_duration(slide) - 0.15))
                page.evaluate("t => Stage.seek(t)", t)
                page.wait_for_timeout(60)
                qa = page.evaluate(QA_JS)
                if proj.get("presenter") == "hidden":
                    qa["cam"] = []
                path = out / f"slide-{idx:02d}.{ 'png' if image_format == 'png' else 'jpg'}"
                if image_format == "png":
                    page.screenshot(path=str(path), type="png")
                else:
                    page.screenshot(path=str(path), type="jpeg", quality=88)
                files.append(path)
                report.append({
                    "slide": idx, "template": slide.get("template"), "layout": slide.get("layout"),
                    "duration": round(float(info.get("duration") or 0), 2), "still_at": round(t, 2),
                    "cues": [{"t": c.get("t"), "type": c.get("type"), "label": c.get("label", "")} for c in (info.get("cues") or [])],
                    "say_words": len(str(slide.get("say") or "").split()), **qa,
                    "fit": info.get("fit") or [],
                })
                page.close()
        finally:
            browser.close()

    res: Dict[str, Any] = {"project": proj["name"], "presenter": proj.get("presenter"), "out_dir": str(out),
                           "stills": [str(p) for p in files], "report": report}
    (out / "stills_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if allowed is None:
        write_fit_report(pdir, report)
    # Sound-cue sheet for the edit / OBS soundboard (seconds from the start of each slide clip).
    cue_lines = ["# Sound cues per slide clip (seconds from clip start) — whoosh/pop/tick etc. for the edit or the OBS soundboard.", ""]
    for r in report:
        cue_lines.append(f"## slide-{r['slide']:02d}  ({r['duration']:.1f}s)  {r['template']}")
        for c in r["cues"]:
            cue_lines.append(f"   {float(c['t'] or 0):5.2f}s  {c['type']}  {str(c.get('label') or '')[:40]}")
        cue_lines.append("")
    (out / "sound_cues.txt").write_text("\n".join(cue_lines), encoding="utf-8")
    res["sound_cues"] = str(out / "sound_cues.txt")
    if files and (contact_sheet or pdf):
        from PIL import Image, ImageDraw, ImageFont  # type: ignore

        nums = [r["slide"] for r in report]
        if contact_sheet:
            tw, th = thumb_width, int(thumb_width * 9 / 16)
            pad, lab = 8, 22
            rows = (len(files) + columns - 1) // columns
            sheet = Image.new("RGB", (columns * (tw + pad) + pad, rows * (th + lab + pad) + pad), (18, 20, 26))
            draw = ImageDraw.Draw(sheet)
            font = None
            for cand in ("DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"):
                try:
                    font = ImageFont.truetype(cand, 15)
                    break
                except Exception:
                    continue
            if font is None:
                try:
                    font = ImageFont.load_default(size=15)
                except TypeError:
                    font = ImageFont.load_default()
            for k, (p, n) in enumerate(zip(files, nums)):
                im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
                x = pad + (k % columns) * (tw + pad)
                y = pad + (k // columns) * (th + lab + pad)
                sheet.paste(im, (x, y + lab))
                tpl = next((r["template"] for r in report if r["slide"] == n), "")
                draw.text((x + 2, y + 3), f"{n:02d} · {tpl}", fill=(220, 224, 232), font=font)
            cs = out / "contact-sheet.png"
            # 256-colour palette keeps a 100-slide sheet ~2-3 MB instead of ~7 MB (fine for a review sheet).
            sheet.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(cs, optimize=True)
            res["contact_sheet"] = str(cs)
        if pdf:
            pages = []
            for p in files:
                im = Image.open(p).convert("RGB")
                if pdf_width and im.width > pdf_width:
                    im = im.resize((pdf_width, int(im.height * pdf_width / im.width)), Image.LANCZOS)
                pages.append(im)
            pdf_path = out / "slides.pdf"
            pages[0].save(pdf_path, "PDF", resolution=96.0, save_all=True, append_images=pages[1:], quality=80)
            res["pdf"] = str(pdf_path)
    return res


# ---------------------------------------------------------------- auto-fit report (read by `khordegir lint`)
FIT_REPORT = "fit_report.json"


def write_fit_report(pdir: Path, report: List[Dict[str, Any]]) -> Path:
    """<project>/out/fit_report.json: what the stage's auto-fit had to do per slide (shrink, wrap, ellipsis, move),
    stamped with the video.yaml it was measured on so lint can tell when it is stale."""
    yml = next((pdir / n for n in ("video.yaml", "video.yml") if (pdir / n).is_file()), None)
    data = {"yaml_mtime": yml.stat().st_mtime if yml else 0,
            "slides": [{"slide": r["slide"], "template": r.get("template"), "fit": r.get("fit") or []} for r in report]}
    dst = pdir / "out" / FIT_REPORT
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return dst


def measure_fit(project_dir: str | Path, presenter: Optional[str] = None) -> Path:
    """Load every slide on the stage (no screenshots) and record the auto-fit report. ~0.3 s per slide."""
    proj = load_project(project_dir, auto_lipsync=False, presenter=presenter)
    pdir = Path(proj["dir"])
    from playwright.sync_api import sync_playwright  # type: ignore

    stage_uri = (PKG_DIR / "stage" / "stage.html").as_uri()
    report: List[Dict[str, Any]] = []
    with sync_playwright() as pw:
        browser = launch_chromium(pw)
        try:
            for idx, slide in enumerate(proj["slides"], start=1):
                fmt = slide.get("format") or proj.get("format") or "16:9"
                w, h = resolve_format_size(fmt)
                # a fresh page per slide, exactly like stills/render (no cine carry-over from the previous beat)
                page = browser.new_page(viewport={"width": w, "height": h})
                page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")  # headless capture: pure function of t (no-stall watchdog off)
                page.goto(f"{stage_uri}?format={fmt}", wait_until="load")
                payload = _prepare_stage_slide(slide, fmt, fps=30)
                info = page.evaluate("async ([slide, theme, fmt]) => await Stage.load(slide, { theme, format: fmt, fps: 30 })",
                                     [payload, proj["theme"], fmt]) or {}
                report.append({"slide": idx, "template": slide.get("template"), "fit": info.get("fit") or []})
                page.close()
        finally:
            browser.close()
    return write_fit_report(pdir, report)
