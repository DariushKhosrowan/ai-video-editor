"""Continuous "reel" render: beats played back-to-back on ONE stage, so every cut is a real cinematic
cross-transition (the outgoing frame is the ghost the next beat moves through) — the rendered twin of the
live OBS stage stepping with PageDown.

    python3 -m khordegir reel videos/<name> --from 1 --to 11 --out preview.mp4
    python3 -m khordegir reel videos/<name> --from 1 --to 11 --segments out/reel-seg --beat 5   # one beat (render farm / short shells)
    python3 -m khordegir reel videos/<name> --from 1 --to 11 --segments out/reel-seg --concat --out preview.mp4

Beat length on the reel = narration time (``reel_duration``): spoken words at ~150 wpm + 1.4 s per "(pause)",
no padding hold — the picture follows the voice, not a slide timer. ``slide.reel_duration`` overrides it.
Writes ``<out>.cues.txt``: every sound cue on the absolute reel timeline (whoosh/riser/boom per transition).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from .browser import launch_chromium
from .project import PKG_DIR, load_project
from . import perf
from .ffstream import FfmpegError, FfmpegStream, quiet
from .render import _prepare_stage_slide

WPS = 2.5  # words per second of calm narration (~150 wpm)


def reel_duration(slide: Dict[str, Any]) -> float:
    if slide.get("reel_duration"):
        return float(slide["reel_duration"])
    say = str(slide.get("say") or "")
    pauses = say.count("(pause)")
    words = len(say.replace("(pause)", " ").split())
    return round(max(3.0, words / WPS + 0.45 + 1.4 * pauses), 2)


def plan_reel(proj: Dict[str, Any], start: int = 1, end: Optional[int] = None,
              durations: Optional[Dict[int, float]] = None) -> List[Dict[str, Any]]:
    """``durations`` (beat → seconds) overrides the narration estimate — used by ``khordegir finish
    --rerender`` to lay the crisp visuals on the beat timings of a studio recording."""
    slides = proj["slides"]
    end = min(len(slides), end or len(slides))
    out, t = [], 0.0
    for i in range(start, end + 1):
        d = round(float(durations[i]), 3) if durations and durations.get(i) else reel_duration(slides[i - 1])
        out.append({"index": i, "start": round(t, 3), "duration": d, "template": slides[i - 1].get("template")})
        t += d
    return out


_LOAD = "async ([s, th]) => { const i = await Stage.load(s, { theme: th, format: '16:9', fps: 30 }); return i; }"


def _open(pw):
    browser = None
    if os.environ.get("KHORDEGIR_HEADLESS_GPU") == "1":  # opt-in: draw the slides on the GPU the Performance mode picks
        hg = perf.headless_gpu()
        if hg:
            try:
                browser = launch_chromium(pw, args=hg.get("args") or [], **({"env": hg["env"]} if hg.get("env") else {}))
            except Exception:  # noqa: BLE001 — Chromium's own drawing is always there
                browser = None
    browser = browser or launch_chromium(pw)
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    page.add_init_script("window.__KHORDEGIR_CAPTURE__ = true")  # headless capture: pure function of t (no-stall watchdog off)
    page.goto((PKG_DIR / "stage" / "stage.html").as_uri() + "?format=16:9", wait_until="load")
    page.evaluate("() => Stage.cine && Stage.cine.reset()")
    return browser, page


def _payload(slide, total):
    p = _prepare_stage_slide(slide, "16:9", fps=30)
    p["_totalSlides"] = total
    return p


def render_reel(project_dir, *, start: int = 1, end: Optional[int] = None, out: Optional[str] = None,
                segments: Optional[str] = None, beat: Optional[int] = None, concat: bool = False,
                fps: int = 30, crf: int = 21, cues_only: bool = False,
                durations: Optional[Dict[int, float]] = None, skip_done: bool = False,
                progress: Optional[Any] = None, upload: bool = False) -> Dict[str, Any]:
    """``upload``: the final reel at the Upload quality level (perf.QUALITY — smaller file, same look); the per-beat
    segments stay near-lossless intermediates either way.
    ``segments`` + ``skip_done``: resumable per-beat render — a beat whose ``seg-NNN.json`` marker exists (written
    only after its ``seg-NNN.mp4`` was completed and moved into place) is replayed without frames, so a crashed render
    continues at the beat it stopped in. ``progress(done, total, unit, rate, rate_unit, note)`` gets real frame counts."""
    proj = load_project(project_dir, auto_lipsync=False)
    plan = plan_reel(proj, start, end, durations)
    total = len(proj["slides"])
    pdir = Path(proj["dir"])
    out_path = Path(out) if out else pdir / "out" / f"reel-{start:02d}-{plan[-1]['index']:02d}.mp4"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    seg_dir = Path(segments) if segments else None
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")
    res: Dict[str, Any] = {"plan": plan, "out": str(out_path)}

    def write_cues(all_cues):
        lines = ["# Reel sound cues — absolute seconds on the reel timeline (beat-local time in brackets).",
                 "# Negative beat-local times start before the cut (risers lead into chapter titles).", ""]
        for c in sorted(all_cues, key=lambda c: c["at"]):
            lines.append(f"{c['at']:7.2f}s  beat {c['beat']:02d} [{c['t']:+.2f}s]  {c['type']:<16} {c.get('label', '')}")
        p = out_path.with_suffix(".cues.txt")
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return str(p)

    if concat:
        assert seg_dir is not None
        lst = seg_dir / "concat.txt"
        lst.write_text("".join(f"file '{(seg_dir / f'seg-{b['index']:03d}.mp4').resolve()}'\n" for b in plan), encoding="utf-8")
        perf.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), *perf.cpu_args(crf, "medium", upload, 1080, fps),
                  "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_path)],
                 lambda c: subprocess.run(c, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE),
                 log=lambda m: print(m, flush=True))
        cues = []
        for b in plan:
            cf = seg_dir / f"seg-{b['index']:03d}.json"
            if cf.exists():
                info = json.loads(cf.read_text())
                for c in info.get("cues", []):
                    cues.append({"at": b["start"] + float(c["t"]), "beat": b["index"], "t": float(c["t"]), "type": c["type"], "label": c.get("label", "")})
        res["cues"] = write_cues(cues)
        return res

    from playwright.sync_api import sync_playwright  # type: ignore
    if cues_only:
        # one sequential pass, no frames: the edit decisions (transition, camera) + every cue on the reel clock
        cues, edits = [], []
        with sync_playwright() as pw:
            browser, page = _open(pw)
            try:
                for b in plan:
                    info = page.evaluate(_LOAD, [_payload(proj["slides"][b["index"] - 1], total), proj["theme"]])
                    page.evaluate("t => Stage.seek(t)", b["duration"] - 1 / fps)
                    cine = info.get("cine") or {}
                    edits.append({**b, "transition": cine.get("transition"), "camera": cine.get("camera"), "act_camera": cine.get("act")})
                    for c in info.get("cues") or []:
                        cues.append({"at": b["start"] + float(c["t"]), "beat": b["index"], "t": float(c["t"]), "type": c["type"], "label": c.get("label", "")})
            finally:
                browser.close()
        res["cues"] = write_cues(cues)
        res["edits"] = edits
        out_path.with_suffix(".edl.json").write_text(json.dumps(edits, ensure_ascii=False, indent=1), encoding="utf-8")
        return res
    targets = [b for b in plan if beat is None or b["index"] == beat]
    target_ids = {b["index"] for b in targets}

    def seg_done(b) -> bool:
        if not (skip_done and seg_dir is not None):
            return False
        sj, sm = seg_dir / f"seg-{b['index']:03d}.json", seg_dir / f"seg-{b['index']:03d}.mp4"
        return sj.is_file() and sm.is_file() and sm.stat().st_size > 0
    total_frames = sum(max(1, int(round(b["duration"] * fps))) for b in targets)
    frames_done = sum(max(1, int(round(b["duration"] * fps))) for b in targets if seg_done(b))
    import time as _time
    t0 = _time.time()
    rendered = 0
    all_cues: List[Dict[str, Any]] = []
    with sync_playwright() as pw:
        browser, page = _open(pw)
        ffs: Optional[FfmpegStream] = None
        sps: Optional[FfmpegStream] = None
        try:
            ff = None
            if seg_dir is None:
                ff_cmd = [ffmpeg, "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "pipe:0",
                          *perf.cpu_args(crf, "medium", upload, 1080, fps), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_path)]
                ff, ff_dec = perf.popen_stream(quiet(ff_cmd), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                ffs = FfmpegStream(ff, label=f"ffmpeg ({out_path.name})")  # stderr drained; killed on stall / error
            # every beat of the plan is visited in order so transition choice + ghost match a full run: beats before the
            # first target, and beats already rendered by an earlier (crashed) run, are replayed without frames
            first = targets[0]["index"]
            for bi, b in enumerate(plan):
                if b["index"] < first:
                    page.evaluate(_LOAD, [_payload(proj["slides"][b["index"] - 1], total), proj["theme"]])
                    page.evaluate("t => Stage.seek(t)", b["duration"] - 1 / fps)
                    continue
                if b["index"] not in target_ids:
                    continue
                if seg_done(b):
                    info = page.evaluate(_LOAD, [_payload(proj["slides"][b["index"] - 1], total), proj["theme"]])
                    page.evaluate("t => Stage.seek(t)", b["duration"] - 1 / fps)
                    b["cine"] = info.get("cine")
                    continue
                info = page.evaluate(_LOAD, [_payload(proj["slides"][b["index"] - 1], total), proj["theme"]])
                n = max(1, int(round(b["duration"] * fps)))
                sp = None
                seg_mp4 = None
                if seg_dir is not None:
                    seg_dir.mkdir(parents=True, exist_ok=True)
                    seg_mp4 = seg_dir / f"seg-{b['index']:03d}.mp4"
                    seg_tmp = seg_dir / f".part-seg-{b['index']:03d}.mp4"
                    # the encoder is chosen per beat segment (perf.py): a switch between CPU and GPU only ever happens
                    # between two segments, and the concat re-encodes them into one consistent file
                    sp_cmd = [ffmpeg, "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "pipe:0",
                              *perf.cpu_args(16, "fast"), "-pix_fmt", "yuv420p", str(seg_tmp)]
                    sp, sp_dec = perf.popen_stream(quiet(sp_cmd), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                    sps = FfmpegStream(sp, label=f"ffmpeg (beat {b['index']})")
                sink = sps if sp is not None else ffs
                for f in range(n):
                    page.evaluate("t => Stage.seek(t)", f / fps)
                    try:
                        sink.write(page.screenshot(type="jpeg", quality=92))
                    except FfmpegError as e:
                        perf.stream_failed(sp_dec if sp is not None else ff_dec, sp_cmd if sp is not None else ff_cmd, e.stderr)
                        raise
                    rendered += 1
                    if progress and (f % 5 == 0 or f == n - 1):
                        el = _time.time() - t0
                        progress(frames_done + rendered, total_frames, "frame", rendered / el if el > 0 else None, "fps",
                                 f"beat {b['index']} ({bi + 1}/{len(plan)})")
                cues = info.get("cues") or []
                for c in cues:
                    all_cues.append({"at": b["start"] + float(c["t"]), "beat": b["index"], "t": float(c["t"]), "type": c["type"], "label": c.get("label", "")})
                if sp is not None:
                    try:
                        sps.finish()
                    except FfmpegError as e:
                        perf.stream_failed(sp_dec, sp_cmd, e.stderr)  # GPU: remembered; the retry of this beat runs on the CPU
                        raise
                    sp = sps = None
                    os.replace(seg_tmp, seg_mp4)
                    sj = seg_dir / f"seg-{b['index']:03d}.json"
                    tmpj = sj.with_name(".part-" + sj.name)
                    tmpj.write_text(json.dumps({"beat": b, "cine": info.get("cine"), "cues": cues}, ensure_ascii=False), encoding="utf-8")
                    os.replace(tmpj, sj)  # the marker that this beat is finished
                    # a safe point: Pause of a background export stops here — this beat is checkpointed, the next run
                    # replays the finished beats without frames and continues at the next one (bit-identical result)
                    from .pausectl import check as _pause_check
                    _pause_check(f"after beat {b['index']}")
                b["cine"] = info.get("cine")
            if ff is not None:
                try:
                    ffs.finish()
                except FfmpegError as e:
                    perf.stream_failed(ff_dec, ff_cmd, e.stderr)
                    raise
                res["cues"] = write_cues(all_cues)
        finally:
            for s_ in (sps, ffs):  # an error left an encoder running: kill and reap it (no-op after finish)
                if s_ is not None and s_.code is None:
                    s_.abort()
            browser.close()
    if skip_done and seg_dir is not None and out and beat is None:  # resumable full render: join the beats
        return render_reel(project_dir, start=start, end=end, out=out, segments=segments, concat=True, fps=fps, crf=crf,
                           durations=durations, upload=upload)
    return res
