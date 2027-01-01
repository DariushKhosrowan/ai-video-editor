"""`khordegir finish <recording.webm>` — turn a studio recording (``khordegir live`` → /studio → Record) into an MP4.

    python3 -m khordegir finish videos/<name>/recordings/take-20261208-181500.webm
    python3 -m khordegir finish videos/<name>/recordings/take-20261208-181500.webm --rerender

Default: transcode the recording as it is (1920×1080, 30 fps CFR, H.264 CRF 18 + AAC 192k, faststart).
``--rerender``: re-render the slides crisp with the reel renderer, each beat exactly as long as it was on screen in
the take (read from the beat sidecar ``<take>.beats.json`` written next to the recording), then lay the recorded
audio (your voice) under it. That gives pixel-perfect 1920×1080 visuals whatever the capture resolution was, and it
is the way to finish a voice-only take (Record mode "voice + beat timings").
Narration text is never touched; the sidecar only stores beat numbers and times.

Flagged sessions (retake from a flag): ``khordegir finish recordings/<session>.session.json`` stitches the parts of a
session — each part cut at the flag the next part was recorded from — into one ``<session>-final.mp4`` plus one merged
beat sidecar, so ``--rerender`` works on a session exactly as on a single take.

Logo watermark (``--logo default|<file>``, ``--logo-opacity``, ``--logo-size``, ``--logo-margin``; Studio → Preferences →
Logo): burned into the bottom-right corner of the finished MP4 only — see ``watermark.py``.

Podcast voice (``--voice podcast|light|max``, ``--voice-strength``, ``--voice-lufs``; Studio → Preferences → Voice):
the recorded voice is analysed and enhanced first (AI clean-up + podcast EQ/dynamics + -16 LUFS), then the video is
finished with that audio track, logo and all — see ``voice_enhance.py``. Raw takes stay untouched.
``--voice normalize`` (Normalize only) changes the level and nothing else: one gain to ``--voice-lufs`` + a true-peak
safety limiter (≤ -1.5 dBTP) only when a peak would pass it.

Your own enhanced voice (``--voice-file take-voice-enhanced.wav``, ``--voice-file-lufs -16|off``; Studio → Export… →
External voice enhance): a voice track enhanced elsewhere (Adobe Podcast Enhance …) replaces the take's sound — lined up
by cross-correlation, trimmed/padded to the take, optionally normalised — instead of the built-in AI clean-up; see
``voice_file.py``. ``khordegir extract-voice <take>`` writes the WAV to send.

Background music (``--music dark-secret`` or a playlist ``strain,dark-secret,moon``, ``--music-level``, ``--music-duck``;
Studio → Preferences → Music): laid under the (enhanced) voice as the very last step, ducked while you speak, picture
copied — see ``music.py``. ``khordegir music <video>`` adds it to any video afterwards.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import watermark as _wm


def _move(src: Path, dst: Path) -> None:
    """Move ``src`` onto ``dst``, also across filesystems. The finish steps work in the system temp folder, which is
    often a different disk (tmpfs) from the project, where ``Path.replace`` fails with EXDEV "Invalid cross-device
    link". Copy next to ``dst`` first and swap it in atomically, so a half-written file never sits at ``dst``."""
    src, dst = Path(src), Path(dst)
    if not src.exists():
        return
    try:
        src.replace(dst)
        return
    except OSError as e:
        import errno
        if e.errno != errno.EXDEV:
            raise
    part = dst.with_name(".moving-" + dst.name)
    shutil.copy2(src, part)
    part.replace(dst)
    src.unlink(missing_ok=True)


def _ffmpeg() -> str:
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found — install it (Windows: winget install Gyan.FFmpeg) and try again")
    return ff


def sidecar_path(rec: Path) -> Path:
    return rec.with_name(rec.stem + ".beats.json")


def load_sidecar(rec: Path) -> Dict[str, Any]:
    p = sidecar_path(rec)
    if not p.is_file():
        raise FileNotFoundError(f"beat sidecar not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def chapter_times(rec: Path, pdir: Optional[Path]) -> List[float]:
    """Seconds into the take where a new chapter starts (its beat sidecar + the project's ``chapter_title``s) — for
    the Smart mix's swell at chapter changes. [] when either is missing; never raises."""
    try:
        if pdir is None or not sidecar_path(rec).is_file():
            return []
        from .project import load_project
        slides = load_project(Path(pdir), auto_lipsync=False).get("slides") or []
        chap, names = "", {}
        for i, sl in enumerate(slides, start=1):
            chap = str(sl.get("chapter_title") or chap or "")
            names[i] = chap
        out, prev = [], None
        for b, t, _d in beat_segments(load_sidecar(rec)):
            c = names.get(b, "")
            if prev is not None and c and c != prev and t > 1.0:
                out.append(round(t, 2))
            prev = c if c else prev
        return out
    except Exception:  # noqa: BLE001 — chapters only shape a swell; a broken project must not stop a Finish
        return []


def beat_segments(side: Dict[str, Any]) -> List[Tuple[int, float, float]]:
    """[(beat, start, duration)] on the recording clock (pauses already removed by the recorder)."""
    ev = [e for e in side.get("events") or [] if isinstance(e, dict) and e.get("beat")]
    ev.sort(key=lambda e: float(e.get("t") or 0))
    total = float(side.get("duration") or (ev[-1]["t"] + 3 if ev else 0))
    out: List[Tuple[int, float, float]] = []
    for i, e in enumerate(ev):
        t = max(0.0, float(e.get("t") or 0))
        end = float(ev[i + 1]["t"]) if i + 1 < len(ev) else total
        if end - t <= 0.02:
            continue
        if out and out[-1][0] == int(e["beat"]):
            b, s0, d = out[-1]; out[-1] = (b, s0, round(end - s0, 3)); continue
        out.append((int(e["beat"]), round(t, 3), round(end - t, 3)))
    return out


def has_video(rec: Path) -> bool:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return True
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v", "-show_entries", "stream=index", "-of", "default=nw=1:nk=1", str(rec)],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def _audio_input(audio: Optional[Path], rec: Path) -> List[str]:
    """``-i`` args for an enhanced voice track (a WAV that starts where ``rec``'s audio starts), offset like the
    original audio so picture and voice stay in sync."""
    if not audio:
        return []
    from .voice_enhance import audio_offset
    off = audio_offset(rec)
    return (["-itsoffset", f"{off:.6f}"] if abs(off) > 0.0005 else []) + ["-i", str(audio)]


def transcode(rec: Path, out: Path, crf: int = 18, watermark: Optional[Dict[str, Any]] = None,
              audio: Optional[Path] = None, progress: Optional[Callable[..., None]] = None, upload: Any = False) -> Path:
    """``audio``: replace the take's sound with this track (Podcast voice). ``upload``: the Upload quality level."""
    vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30"
    from .perf import audio_args, cpu_args
    args = [_ffmpeg(), "-y", "-i", str(rec)]
    if watermark:
        args += ["-i", watermark["file"]]
    args += _audio_input(audio, rec)
    amap = ["-map", f"{2 if watermark else 1}:a:0"] if audio else ["-map", "0:a:0?"]
    if watermark:
        args += ["-filter_complex", f"[0:v:0]{vf}[base];" + _wm.overlay_filter("[base]", 1, "[v]", watermark, 1920), "-map", "[v]", *amap]
    elif audio:
        args += ["-vf", vf, "-map", "0:v:0", *amap]
    else:
        args += ["-vf", vf]
    _run_ff([*args, *cpu_args(crf, "medium", upload),
             "-pix_fmt", "yuv420p", *audio_args(upload), "-movflags", "+faststart", str(out)], rec, progress)
    return out


def _visuals_key(pdir: Path, start: int, end: int, durations: Dict[int, float], crf: int, legacy: bool = False,
                 upload: Any = False) -> str:
    """Cache key of a crisp render: project id + what the slides are made of (provenance.visuals_hash — NOT the
    music / voice / YouTube settings) + the beat plan. ``legacy``: the key used before, from the full content hash."""
    import hashlib
    from . import provenance as prov
    plan_d: Dict[str, Any] = {"start": start, "end": end, "crf": crf, "d": {str(k): round(v, 3) for k, v in sorted(durations.items())}}
    if upload:  # only then: every cache key of the other levels stays what it was
        plan_d["q"] = upload if upload == "smallest" else "upload"
    plan = json.dumps(plan_d, sort_keys=True)
    h = prov.content_hash(pdir) if legacy else prov.visuals_hash(pdir)
    return f"{prov.project_id(pdir)}-{h}-{hashlib.sha1(plan.encode()).hexdigest()[:12]}"


def rerender_plan(rec: Path, project: Optional[str] = None) -> Dict[str, Any]:
    """The crisp render plan of a take: its project (from its sidecar), beat range, per-beat durations and a note."""
    from . import provenance as prov
    side = load_sidecar(rec)
    pdir = prov.take_project(rec, project)
    segs = beat_segments(side)
    if not segs:
        raise ValueError("the sidecar has no beat changes")
    beats = [b for b, _, _ in segs]
    contiguous = all(b2 == b1 + 1 for b1, b2 in zip(beats, beats[1:]))
    note = ""
    if not contiguous:
        note = ("take went back/jumped: each beat is rendered once for its total screen time, so the picture can drift "
                "from the voice around the jumps — re-record that stretch or use the plain transcode")
    durations: Dict[int, float] = {}
    for b, _, d in segs:
        durations[b] = durations.get(b, 0.0) + d
    lead = segs[0][1]  # time before the first beat change (usually 0)
    start, end = min(beats), max(beats)
    for b in range(start, end + 1):
        durations.setdefault(b, 0.04)  # skipped beats: one frame
    durations[start] += lead
    return {"pdir": pdir, "start": start, "end": end, "durations": durations, "note": note}


def render_visuals(rec: Path, project: Optional[str], crf: int, dst: Optional[Path] = None,
                   checkpoint: Optional[Path] = None, progress: Optional[Callable[..., None]] = None,
                   upload: Any = False) -> Dict[str, Any]:
    """The crisp slides of a take (no sound). Cached INSIDE the take's project, keyed by project id + content hash +
    the beat plan: two projects (or two takes with the same name in a shared recordings folder) can never be served
    each other's slides. ``checkpoint``: a folder for per-beat segments, so a crashed render resumes at its beat.
    ``dst``: also place the visuals there (hard link when possible)."""
    from .reel import render_reel
    from . import provenance as prov
    from .steps import link_or_copy
    pl = rerender_plan(rec, project)
    pdir, start, end, durations = pl["pdir"], pl["start"], pl["end"], pl["durations"]
    key = _visuals_key(pdir, start, end, durations, crf, upload=upload)
    video = prov.cache_dir(pdir, "visuals") / (key + ".visuals.mp4")
    if not upload and not (video.is_file() and video.stat().st_size > 0):  # a render cached under the old key is the same picture
        old = video.with_name(_visuals_key(pdir, start, end, durations, crf, legacy=True) + ".visuals.mp4")
        if old.is_file() and old.stat().st_size > 0:
            link_or_copy(old, video)
            if old.with_suffix(".cues.txt").is_file() and not video.with_suffix(".cues.txt").is_file():
                link_or_copy(old.with_suffix(".cues.txt"), video.with_suffix(".cues.txt"))
    if not (video.is_file() and video.stat().st_size > 0):
        tmpv = video.with_name("tmp-" + video.name)
        extra: Dict[str, Any] = {}
        if checkpoint is not None and _accepts(render_reel, "skip_done"):  # per-beat checkpoints (resumable render)
            extra = {"segments": str(Path(checkpoint) / key), "skip_done": True, "progress": progress}
        if upload:
            extra["upload"] = upload
        render_reel(str(pdir), start=start, end=end, out=str(tmpv), durations=durations, crf=crf, **extra)
        tmpv.replace(video)
        for extra in (tmpv.with_suffix(".cues.txt"),):
            if extra.is_file():
                extra.replace(video.with_suffix(".cues.txt"))
        if checkpoint is not None:
            shutil.rmtree(Path(checkpoint) / key, ignore_errors=True)
    if dst is not None:
        link_or_copy(video, Path(dst))
    return {"visuals": str(video), "beats": f"{start}-{end}", "note": pl["note"], "project": str(pdir)}


def _accepts(fn: Callable[..., Any], name: str) -> bool:
    import inspect
    try:
        ps = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    return name in ps and not any(p.kind == p.VAR_KEYWORD for p in ps.values() if p.name == name)


def presenter_inputs(rec: Path) -> Optional[Tuple[Path, Path]]:
    """(<take>.presenter.json, <take>.camera.*) when the take was recorded with the cutout on, else None."""
    from . import presenter_composite as pc
    side = pc.sidecar_path(rec)
    if not side.is_file():
        return None
    data = pc.load_sidecar(rec)
    if data.get("enabled") is False:
        return None
    cam = pc.camera_path(rec, data)
    return (side, cam) if cam else None


def render_presenter(rec: Path, pdir: Optional[Path], visuals: Path, out: Path, *, checkpoint: Optional[Path] = None,
                     progress: Optional[Callable[..., None]] = None, log: Callable[[str], None] = lambda m: None) -> Dict[str, Any]:
    """The export's high-quality cutout over the crisp slides (resumable 10 s chunks in ``checkpoint``). Falls back to the
    live-quality matte (wall key + guided filter) when the matting model cannot be loaded or fails; the reason is
    logged and returned, never silent."""
    from . import presenter_composite as pc
    data: Dict[str, Any] = {}
    if pdir:
        try:
            from .project import load_project
            data = load_project(pdir, auto_lipsync=False).get("raw") or {}
        except Exception as e:  # the slides were just rendered from it; a yaml hiccup only loses per-beat looks
            log(f"presenter: project settings not read ({e}); using the recorded layout")
    kw = dict(data=data, visuals=visuals, project=pdir, log=log,
              progress=(lambda d, t, u: progress(d, t, u)) if progress else None)
    try:
        r = pc.render_take(rec, out, use_model=True, checkpoint=checkpoint, **kw)
    except Exception as e:
        log(f"presenter: high-quality matte failed ({e}) — falling back to the live-quality matte")
        ck = (Path(checkpoint) / "live") if checkpoint else None
        r = pc.render_take(rec, out, use_model=False, checkpoint=ck, **kw)
        r["fallback"] = str(e)
    log(f"presenter: matte = {r.get('matte')}")
    return r


def mux_visuals(video: Path, rec: Path, out: Path, crf: int = 18, watermark: Optional[Dict[str, Any]] = None,
                audio: Optional[Path] = None, progress: Optional[Callable[..., None]] = None, upload: Any = False,
                crop: Optional[Dict[str, Any]] = None) -> Path:
    """Crisp visuals + the take's sound (or ``audio``), logo burned in when given. ``upload``: the Upload quality level
    (True) or Smallest upload ("smallest"). ``crop``: the Timeline's crop (timeline_edits) on the 1920×1080 visuals."""
    from .perf import audio_args, cpu_args
    from . import timeline_edits
    if crop:  # cropped (and then the logo on the cropped picture): a re-encode
        graph = f"[0:v:0]{timeline_edits.crop_filter(crop)},setsar=1[c]"
        lin = []
        if watermark:
            lin = ["-i", watermark["file"]]
            graph += ";" + _wm.overlay_filter("[c]", 2, "[v]", watermark, crop["w"])
        else:
            graph += ";[c]format=yuv420p[v]"
        vmap = [*lin, "-filter_complex", graph, "-map", "[v]", "-map", "1:a:0?", *cpu_args(crf, "medium", upload), "-pix_fmt", "yuv420p"]
    elif watermark:  # the logo needs a re-encode of the crisp visuals; without it they are copied as rendered
        vmap = ["-i", watermark["file"], "-filter_complex", _wm.overlay_filter("[0:v:0]", 2, "[v]", watermark, _wm.video_width(video)),
                "-map", "[v]", "-map", "1:a:0?", *cpu_args(crf, "medium", upload), "-pix_fmt", "yuv420p"]
    else:
        vmap = ["-map", "0:v:0", "-map", "1:a:0?", "-c:v", "copy"]
    src = _audio_input(audio, rec) if audio else ["-i", str(rec)]
    _run_ff([_ffmpeg(), "-y", "-i", str(video), *src, *vmap,
             *audio_args(upload), "-shortest", "-movflags", "+faststart", str(out)], video, progress)
    return out


def _run_ff(args: List[str], timing_src: Optional[Path], progress: Optional[Callable[..., None]]) -> None:
    """Run an encode written with ``perf.cpu_args``: on the GPU the Performance mode picks (perf.py), and again on
    the CPU when the GPU run fails — the step never fails because of the GPU."""
    from . import perf
    if progress is None:
        perf.run(args, lambda c: subprocess.run(c, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True),
                 log=lambda m: print(m, flush=True))
        return
    from .steps import run_ffmpeg
    dur = _duration(timing_src) if timing_src else None
    perf.run(args, lambda c: run_ffmpeg(c, duration=dur, progress=progress), log=lambda m: print(m, flush=True))


def _duration(p: Path) -> Optional[float]:
    try:
        from .music import duration
        return duration(p)
    except Exception:
        return None


def rerender(rec: Path, out: Path, project: Optional[str] = None, crf: int = 18,
             watermark: Optional[Dict[str, Any]] = None, audio: Optional[Path] = None, upload: Any = False) -> Dict[str, Any]:
    """Crisp slides on the take's beat timings. The slides come from the take's OWN project (its sidecar), never from
    ``project`` — that is only the expected project and must agree (see provenance.take_project)."""
    v = render_visuals(rec, project, crf, upload=upload)
    mux_visuals(Path(v["visuals"]), rec, Path(out), crf, watermark, audio, upload=upload)
    return {"out": str(out), "visuals": v["visuals"], "beats": v["beats"], "note": v["note"], "project": v["project"],
            "picture": {"verdict": "rendered", "by": "rerender", "detail": f"slides rendered from {Path(v['project']).name}"}}


# ---------------------------------------------------------------- flagged sessions (retake from a flag)
SESSION_SUFFIX = ".session.json"


def is_session(path: str | Path) -> bool:
    return str(path).endswith(SESSION_SUFFIX)


def session_plan(session: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The parts that survive, in order: [{name, start=0, keep (seconds or None = whole part), offset}].

    A part's ``keep`` is the flag time the next part was recorded from; a part with keep <= 0 is dropped.
    ``offset`` is where the part starts on the stitched clock.

    Timeline edits (``session["edits"]``, timeline_edits.py): the edited program instead — [{name, start, keep,
    offset}], one entry per clip (a part may appear more than once, or not at all)."""
    from . import timeline_edits
    edited = timeline_edits.stitch_plan(session)
    if edited is not None:
        return edited
    out: List[Dict[str, Any]] = []
    offset = 0.0
    for seg in session.get("segments") or []:
        if not isinstance(seg, dict) or not seg.get("name"):
            continue
        keep = seg.get("keep")
        dur = seg.get("duration")
        length = float(keep) if keep is not None else (float(dur) if dur is not None else None)
        if length is not None and length <= 0.02:
            continue
        out.append({"name": str(seg["name"]), "keep": None if keep is None else round(float(keep), 3), "offset": round(offset, 3)})
        offset += length or 0.0
    return out


def merge_sidecars(parts: List[Tuple[Dict[str, Any], Optional[float], float]]) -> Dict[str, Any]:
    """[(sidecar, keep, offset)] -> one sidecar on the stitched clock (events after a part's cut are dropped)."""
    events: List[Dict[str, Any]] = []
    pauses: List[Dict[str, Any]] = []
    total = 0.0
    base: Dict[str, Any] = {}
    for side, keep, offset in parts:
        base = base or side
        dur = float(side.get("duration") or 0)
        length = min(dur, keep) if (keep is not None and dur) else (keep if keep is not None else dur)
        evs = sorted((e for e in side.get("events") or [] if isinstance(e, dict)), key=lambda e: float(e.get("t") or 0))
        for e in evs:
            t = float(e.get("t") or 0)
            if keep is not None and t >= keep - 1e-3 and t > 0:
                continue
            events.append(dict(e, t=round(offset + t, 3)))
        for pz in side.get("pauses") or []:
            if isinstance(pz, dict) and (keep is None or float(pz.get("at") or 0) < keep):
                pauses.append(dict(pz, at=round(offset + float(pz.get("at") or 0), 3)))
        total = offset + float(length or 0)
    merged = {k: v for k, v in base.items() if k not in ("events", "pauses", "duration")}
    merged.update({"duration": round(total, 3), "events": events, "pauses": pauses,
                   "note": "stitched from a flagged session: t = seconds on the stitched clock."})
    return merged


def session_has_video(session_file: str | Path) -> bool:
    sf = Path(session_file)
    plan = session_plan(json.loads(sf.read_text(encoding="utf-8")))
    return bool(plan) and has_video(sf.parent / Path(plan[0]["name"]).name)


def picks_plan(session_file: str | Path, picks: Any = "auto", log: Optional[Callable[[str], None]] = None) -> Optional[List[Dict[str, Any]]]:
    """The best-take plan the stitch uses (best_take.py): ``picks`` "auto" = the session's saved picks when switched on
    and up to date, a list = that plan, None / False = none (stitched at the flags)."""
    if isinstance(picks, list):
        return picks or None
    if picks != "auto":
        return None
    from . import timeline_edits
    try:
        edited = timeline_edits.stitch_plan(json.loads(Path(session_file).read_text(encoding="utf-8")))
    except (OSError, ValueError):
        edited = None
    if edited is not None:  # the Timeline's trim / split / cut is the newer, explicit choice: it wins over best takes
        if log:
            log("timeline edits found: the session is joined as edited on the Timeline (best takes not used)")
        return None
    from . import best_take
    return best_take.plan(session_file, log=log)


def stitch_session(session_file: str | Path, out: Optional[str | Path] = None, crf: int = 18,
                   watermark: Optional[Dict[str, Any]] = None, audio_only: bool = False, upload: Any = False,
                   picks: Any = "auto", log: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
    """Cut every part of a flagged session at its flag and join them into one normalised MP4 + merged beat sidecar.
    With best takes (``picks``, see ``picks_plan``) the picked take of every beat is joined instead, in beat order."""
    sf = Path(session_file).resolve()
    session = json.loads(sf.read_text(encoding="utf-8"))
    folder = sf.parent
    from . import provenance as prov
    owner, _where = prov.recorded_project(sf)  # refuses a session whose parts were recorded for different projects
    best = picks_plan(sf, picks, log)
    if best:  # [{name, start, dur, beat}] → the same shape as the flag plan, with a start
        plan, off = [], 0.0
        for b in best:
            plan.append({"name": b["name"], "start": round(float(b["start"]), 3), "keep": round(float(b["dur"]), 3),
                         "offset": round(off, 3), "beat": b.get("beat")})
            off += float(b["dur"])
    else:
        plan = session_plan(session)
    if not plan:
        raise ValueError("the session has no recorded parts")
    files = []
    for p in plan:
        f = folder / Path(p["name"]).name
        if not f.is_file():
            raise FileNotFoundError(f"session part missing: {f}")
        files.append(f)
    base = sf.name[: -len(SESSION_SUFFIX)]
    dst = Path(out) if out else folder / f"{base}-final.mp4"
    video = has_video(files[0]) and not audio_only
    args: List[str] = [_ffmpeg(), "-y"]
    for p, f in zip(plan, files):
        if p.get("start"):
            args += ["-ss", f"{p['start']:.3f}"]
        if p["keep"] is not None:
            args += ["-t", f"{p['keep']:.3f}"]
        args += ["-i", str(f)]
    n = len(files)
    from . import timeline_edits
    crop = timeline_edits.session_crop(session) if video else None  # the Timeline's crop, on the 1920×1080 frame
    if log and session.get("edits") is not None:
        log(timeline_edits.summary(session))
    if video:
        vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,setsar=1"
        vf += ("," + timeline_edits.crop_filter(crop) if crop else "") + ",format=yuv420p"
        chains = [f"[{i}:v:0]{vf},setpts=PTS-STARTPTS[v{i}];[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a{i}]" for i in range(n)]
        graph = ";".join(chains) + ";" + "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
        from .perf import cpu_args
        vout = "[v]"
        if watermark:
            args += ["-i", watermark["file"]]
            graph += ";" + _wm.overlay_filter("[v]", n, "[vw]", watermark, crop["w"] if crop else 1920)
            vout = "[vw]"
        args += ["-filter_complex", graph, "-map", vout, "-map", "[a]", *cpu_args(crf, "medium", upload),
                 "-pix_fmt", "yuv420p", "-r", "30"]
    else:
        chains = [f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a{i}]" for i in range(n)]
        graph = ";".join(chains) + ";" + "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[a]"
        args += ["-filter_complex", graph, "-map", "[a]"]
    from . import perf
    args += [*perf.audio_args(upload), "-movflags", "+faststart", str(dst)]
    perf.run(args, lambda c: subprocess.run(c, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE),
             log=lambda m: print(m, flush=True))
    sides = []
    for p, f in zip(plan, files):
        sp = sidecar_path(f)
        side = json.loads(sp.read_text(encoding="utf-8")) if sp.is_file() else {"events": [], "duration": p["keep"] or 0}
        if p.get("start"):  # a best take / a Timeline clip from inside the part: its own clock starts there
            st = float(p["start"])
            on = [e for e in side.get("events") or [] if isinstance(e, dict) and e.get("beat") and float(e.get("t") or 0) <= st + 1e-3]
            lead = dict(max(on, key=lambda e: float(e.get("t") or 0)), t=st) if on and not best else None
            side = dict(side, duration=max(0.0, float(side.get("duration") or 0) - st),
                        events=[dict(e, t=round(float(e.get("t") or 0) - st, 3)) for e in side.get("events") or []
                                if isinstance(e, dict) and float(e.get("t") or 0) >= st - 1e-3],
                        pauses=[dict(z, at=round(float(z.get("at") or 0) - st, 3)) for z in side.get("pauses") or []
                                if isinstance(z, dict) and float(z.get("at") or 0) >= st])
            if lead and not any(float(e.get("t") or 0) <= 1e-3 and e.get("beat") for e in side["events"]):
                side["events"] = [dict(lead, t=0.0)] + side["events"]  # the beat on screen where the clip starts
        if best and p.get("beat") and not any(float(e.get("t") or 0) <= 1e-3 and e.get("beat") for e in side.get("events") or []):
            side = dict(side, events=[{"t": 0.0, "beat": p["beat"]}] + list(side.get("events") or []))
        sides.append((side, p["keep"], p["offset"]))
    merged = merge_sidecars(sides)
    edited = not best and any("start" in p for p in plan)  # the Timeline's edited program (timeline_edits.stitch_plan)
    merged["parts"] = [{"name": p["name"], "keep": p["keep"], "offset": p["offset"],
                        **({"start": p["start"], "beat": p.get("beat")} if best else {"start": p["start"]} if edited else {})}
                       for p in plan]
    if best:
        merged["bestTakes"] = True
    if edited:
        merged["timelineEdits"] = True
    if crop:
        merged["crop"] = crop
    merged["flags"] = session.get("flags") or []
    if owner is not None:  # the stitched file carries the session's project like any take
        merged["project"] = str(owner)
        merged["projectId"] = prov.project_id(owner) if prov.is_project(owner) else merged.get("projectId", "")
    sidecar_path(dst).write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"out": str(dst), "parts": len(plan), "video": video, **({"best_takes": len(plan)} if best else {}),
            **({"timeline_clips": len(plan)} if edited else {}), **({"crop": crop} if crop else {})}


def _enhanced_voice(src: Path, voice: Dict[str, Any], tmp: Path, log: Optional[Callable[[str], None]]) -> Tuple[Path, Dict[str, Any]]:
    """Podcast voice: the take's audio, enhanced, as a 48 kHz WAV in ``tmp`` (+ the report)."""
    from . import voice_enhance as ve
    wav = tmp / "voice.wav"
    rep = ve.enhance(src, wav, log=log, **ve.enhance_kwargs(voice))
    return wav, rep


def finish(recording: str, *, out: Optional[str] = None, rerender_slides: bool = False, project: Optional[str] = None,
           crf: int = 18, watermark: Optional[Dict[str, Any]] = None, voice: Optional[Dict[str, Any]] = None,
           log: Optional[Callable[[str], None]] = None, music: Optional[Dict[str, Any]] = None,
           voice_file: Optional[str] = None, voice_file_lufs: Optional[float] = -16.0, auto_crisp: bool = False,
           check_picture: bool = True, resume: bool = True, only: Optional[str] = None,
           progress: Optional[Callable[[Dict[str, Any]], None]] = None, argv: Optional[List[str]] = None,
           upload: Any = False, branding: Optional[Dict[str, Any]] = None, picks: Any = "auto",
           room: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """``room``: gentle room & echo reduction on the finished audio (natural_look.make; None = off).
    ``picks`` (sessions): "auto" = the session's best takes when switched on (best_take.py), None = stitched at the
    flags. ``branding``: a spec from ``branding.make`` / ``branding.from_prefs`` (None = no crest intro, lower-third or end
    screen); added to the finished file as the last step.
    ``upload``: the Upload quality level (perf.QUALITY: CRF 21 + tuning + a peak cap — a much smaller file that looks
    the same; ``crf`` is then its CRF). ``watermark``: a spec from ``watermark.make`` / ``watermark.from_prefs`` (None = no logo); applied to the final file only.
    ``voice``: a spec from ``voice_enhance.make`` / ``voice_enhance.from_prefs`` (None = the voice as recorded); the
    audio is enhanced before the video is finished.
    ``voice_file``: a voice track enhanced elsewhere that replaces the take's sound (aligned, trimmed to the take,
    normalised to ``voice_file_lufs`` unless None); the built-in ``voice`` clean-up is then skipped.

    Project: ONLY the take's own (its sidecar / session file — see provenance.py). ``project`` is the project the caller
    expects (the Studio's open project, ``--project``); a take of another project is refused before anything is written.
    As recorded: the raw picture is checked first (the stage the take was recorded from, or — for older takes — its
    frames against the slides of this and the other projects). A picture recorded from another project's stage is
    refused (:class:`provenance.PictureMismatch`), or re-rendered crisp from the take's project with ``auto_crisp``."""
    from . import provenance as prov
    rec = Path(recording).resolve()
    if not rec.is_file():
        raise FileNotFoundError(rec)
    try:
        pdir: Optional[Path] = prov.take_project(rec, project)
    except prov.NoProject:
        if rerender_slides or not (session_has_video(rec) if is_session(rec) else has_video(rec)):
            raise  # slides can only be rendered from the take's own project
        pdir = None  # a plain video file with no project: transcoded as it is, nothing to check it against
    if log:
        log(f"project: {pdir.name} (from the take's {'session' if is_session(rec) else 'sidecar'})" if pdir else
            "project: none recorded with this file — transcoded as it is")
    vf = None
    if voice_file:
        vf = Path(voice_file).resolve()
        if not vf.is_file():
            raise FileNotFoundError(f"voice file not found: {vf}")
        if voice and log:
            log("voice file given: the built-in Podcast voice clean-up is skipped")
        voice = None
    has_pic = session_has_video(rec) if is_session(rec) else has_video(rec)
    voice = with_room_tone(rec, voice)
    job = finish_job(rec, out=out, rerender_slides=rerender_slides, pdir=pdir, crf=crf, watermark=watermark, voice=voice,
                     log=log, music=music, vf=vf, vf_lufs=voice_file_lufs, auto_crisp=auto_crisp,
                     check_picture=check_picture, has_pic=has_pic, progress=progress, argv=argv, upload=upload,
                     branding=branding, picks=picks, room=room)
    res = run_finish_job(job, resume=resume, only=only)
    try:  # remember the export with how it was made (Studio → the episode's Exports / Publish file picker)
        from . import exports as _ex
        _ex.record(res["out"], {"source": rec.name, "slides": "re-rendered" if (rerender_slides or getattr(job, "crisp", False)) else "as recorded",
                                "crf": crf, "quality": _quality_label(crf, upload),
                                "voice": ("voice file " + vf.name) if vf else ((voice or {}).get("preset") or ("Podcast voice" if voice else "")),
                                "music": ", ".join(map(str, (music or {}).get("tracks") or [])) or bool(music),
                                "logo": bool(watermark), "branding": (branding or {}).get("parts") or []}, folder=pdir)
    except Exception:  # noqa: BLE001 — the registry never blocks a finished export
        pass
    return res


def with_room_tone(rec: Path, voice: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The voice spec with the sound check's room tone next to the take (its noise profile), when there is one."""
    if voice and voice.get("room_tone") is None:
        from .voice_enhance import find_room_tone
        rt = find_room_tone(rec)
        if rt:
            return dict(voice, room_tone=str(rt))
    return voice


def finish_job_id(rec: Path, out: Optional[str], rerender_slides: bool) -> str:
    import hashlib
    import re
    base = rec.name[: -len(SESSION_SUFFIX)] if is_session(rec) else rec.stem
    key = f"{rec.resolve()}|{Path(out).resolve() if out else ''}|{int(bool(rerender_slides))}"
    return "finish-" + re.sub(r"[^A-Za-z0-9._-]+", "_", base)[:60] + "-" + hashlib.sha1(key.encode()).hexdigest()[:8]


def default_out(rec: Path, rerender_slides: bool) -> Path:
    if is_session(rec):
        base = rec.name[: -len(SESSION_SUFFIX)]
        return rec.with_name(base + ("-crisp-final.mp4" if rerender_slides else "-final.mp4"))
    return rec.with_name(rec.stem + "-final.mp4") if rec.suffix.lower() == ".mp4" else rec.with_suffix(".mp4")


def _q(upload: Any) -> Dict[str, Any]:
    """Step option of the Upload / Smallest upload levels — absent for the others, so their step caches stay valid."""
    return {"q": "smallest" if upload == "smallest" else "upload"} if upload else {}


def _quality_label(crf: int, upload: bool) -> str:
    from .perf import quality_label
    return quality_label(crf, upload) if upload or crf in (15, 18, 23) else ""


def _wm_opts(watermark: Optional[Dict[str, Any]]) -> Any:
    if not watermark:
        return None
    from .steps import file_sig
    f = Path(watermark.get("file") or "")
    return dict({k: v for k, v in watermark.items() if k != "file"}, file=file_sig(f)["hash"] if f.is_file() else str(f))


class _FinishJob:
    """The Finish → MP4 job: its steps (a DAG) and how to turn the step results into ``finish()``'s result."""

    def __init__(self, job, rec: Path, pdir: Optional[Path], log, has_pic: bool, picture_step: bool, auto_crisp: bool,
                 build: Callable[[bool, Dict[str, Any]], None]) -> None:
        self.job, self.rec, self.pdir, self.log, self.has_pic = job, rec, pdir, log, has_pic
        self.picture_step, self.auto_crisp, self.build = picture_step, auto_crisp, build


def finish_job(rec: Path, *, out: Optional[str], rerender_slides: bool, pdir: Optional[Path], crf: int,
               watermark: Optional[Dict[str, Any]], voice: Optional[Dict[str, Any]], log: Optional[Callable[[str], None]],
               music: Optional[Dict[str, Any]], vf: Optional[Path], vf_lufs: Optional[float], auto_crisp: bool,
               check_picture: bool, has_pic: bool, progress: Optional[Callable[[Dict[str, Any]], None]] = None,
               argv: Optional[List[str]] = None, upload: Any = False,
               branding: Optional[Dict[str, Any]] = None, picks: Any = "auto",
               room: Optional[Dict[str, Any]] = None) -> "_FinishJob":
    """Build the resumable Finish job (see steps.py). Steps, in order (only those the options need):

    picture  check the recorded picture shows this project's slides (as-recorded exports)
    stitch   join the parts of a flagged session
    voice    Podcast voice clean-up / your own enhanced voice file
    visuals  re-render the slides crisp (per-beat checkpoints inside)
    encode   / mux / swap: the finished MP4 (logo burned in)
    room     gentle room & echo reduction on the audio (natural_look.py), when switched on
    music    background music under the voice
    branding crest intro / lower-third / end screen (branding.py), when switched on
    provenance  the .provenance.json report next to the MP4
    """
    from . import provenance as prov
    from .steps import Job, Step
    say = log or (lambda m: None)
    job = Job(finish_job_id(rec, out, rerender_slides), rec.parent, kind="finish", log=say, progress=progress, argv=argv,
              title=f"Finish → MP4 · {rec.name}", meta={"recording": str(rec), "out": out or ""})

    def build(crisp: bool, picture: Dict[str, Any]) -> None:
        dst = Path(out).resolve() if out else default_out(rec, crisp)
        job.title = f"Finish → MP4{' (slides re-rendered crisp)' if crisp else ''} · {rec.name}"
        job.manifest["title"] = job.title
        job.manifest.setdefault("meta", {})["out"] = str(dst)
        session = is_session(rec)
        from . import timeline_edits
        try:  # the Timeline's crop: applied where the finished picture is made (stitch as recorded, mux crisp)
            crop = timeline_edits.session_crop(json.loads(rec.read_text(encoding="utf-8"))) if session else None
        except (OSError, ValueError):
            crop = None
        post = bool(music or branding or room)  # a later step (room & echo, music, channel branding) writes the finished file
        body_out = (lambda j: j.work / f"body{dst.suffix}") if post else dst
        last = ""
        session_pic = session and session_has_video(rec)

        def prog(ctx):
            return lambda done, total=None, unit="", rate=None, rate_unit="", note="": ctx.progress(done, total, unit, rate, rate_unit, note)
        # ---- stitch (sessions)
        src_step: Optional[str] = None
        if session:
            as_rec = not crisp and session_pic
            plain = as_rec and not voice and not vf  # the stitched file IS the finished picture + voice
            sbase = rec.name[: -len(SESSION_SUFFIX)]
            # crisp: the stitched take sits next to the session as before (<session>.stitched.mp4 + its beat sidecar)
            st_out = body_out if plain else (rec.with_name(sbase + (".stitched.mp4" if session_pic else ".stitched.m4a")) if not as_rec
                                             else (lambda j: j.work / "stitched.mp4"))

            best = picks_plan(rec, picks, say)  # best takes (best_take.py): the picked take of every beat, in beat order

            def do_stitch(ctx, as_rec=as_rec, best=best):
                tmp = ctx.out("out")
                r = stitch_session(rec, tmp, crf, watermark if as_rec else None, audio_only=not session_pic, upload=upload if as_rec else False,
                                   picks=best or None, log=say)
                fin = ctx.final_path("out")
                _move(sidecar_path(tmp), sidecar_path(fin))
                if as_rec and fin != dst:
                    shutil.copy2(sidecar_path(fin), sidecar_path(dst))
                return {k: v for k, v in r.items() if k != "out"}
            job.add(Step("stitch", do_stitch, label="Join the best takes" if best else "Join the session's parts", outputs={"out": st_out},
                         final=("out",) if plain and not post else (), inputs=[rec],
                         options={"crf": crf, "wm": _wm_opts(watermark) if as_rec else None, "parts": session_plan(json.loads(rec.read_text(encoding="utf-8"))),
                                  **({"picks": best} if best else {}), **({"crop": crop} if crop and session_pic else {}),
                                  "audio_only": not session_pic, **_q(upload if as_rec else False)}, weight=2))
            src_step = last = "stitch"
            if plain:
                pass
            elif as_rec:
                if vf:
                    job.add(Step("voice", lambda ctx: _vf_prepare(Path(ctx.output("stitch", "out")), vf, ctx.out("wav"), vf_lufs, say),
                                 label="Line up your enhanced voice file", deps=["stitch"], outputs={"wav": "voice-file.wav"},
                                 inputs=[vf], options={"lufs": vf_lufs}, cache=True, weight=2))
                    job.add(Step("swap", lambda ctx: (swap_audio(ctx.output("stitch", "out"), ctx.output("voice", "wav"), ctx.out("out"), prog(ctx), upload), {})[1],
                                 label="Put the voice under the picture", deps=["stitch", "voice"], outputs={"out": body_out},
                                 final=() if post else ("out",), weight=1))
                    last = "swap"
                else:
                    def do_voice_video(ctx):
                        from . import voice_enhance as ve
                        # the picture is copied, the sound re-encoded here: Smallest upload keeps its AAC 128k
                        from .perf import SMALLEST_AUDIO
                        return ve.enhance(ctx.output("stitch", "out"), ctx.out("out"), log=say, **ve.enhance_kwargs(voice),
                                          **({"audio_bitrate": SMALLEST_AUDIO} if upload == "smallest" else {}))
                    job.add(Step("voice", do_voice_video, label="Podcast voice clean-up", deps=["stitch"], outputs={"out": body_out},
                                 final=() if post else ("out",), options={"voice": voice, **({"q": "smallest"} if upload == "smallest" else {})}, cache=True, weight=4))
                    last = "voice"
        # ---- voice (single takes, and crisp sessions)
        take_src = (lambda: Path(job.output_path(job.steps["stitch"], "out"))) if session else (lambda: rec)
        if not (session and not crisp and session_pic):
            if vf:
                job.add(Step("voice", lambda ctx: _vf_prepare(take_src(), vf, ctx.out("wav"), vf_lufs, say),
                             label="Line up your enhanced voice file", deps=[src_step] if src_step else [],
                             outputs={"wav": "voice-file.wav"}, inputs=[vf] + ([] if session else [rec]),
                             options={"lufs": vf_lufs}, cache=True, weight=2))
            elif voice:
                def do_voice(ctx):
                    from . import voice_enhance as ve
                    return ve.enhance(take_src(), ctx.out("wav"), log=say, **ve.enhance_kwargs(voice))
                job.add(Step("voice", do_voice, label="Podcast voice clean-up", deps=[src_step] if src_step else [],
                             outputs={"wav": "voice.wav"}, inputs=[] if session else [rec], options={"voice": voice}, cache=True, weight=4))
            has_voice = "voice" in job.steps
            if crisp or not (session_pic if session else has_pic):
                side_in = [] if session else [sidecar_path(rec)]
                # the logo burn-in re-encodes the slides: render them at High then, so the Upload / Smallest level is
                # the only lossy pass at its setting (without a logo the slides are copied into the MP4 as rendered)
                vis_crf, vis_up = (18, False) if (watermark and upload) else (crf, upload)

                def do_visuals(ctx):
                    r = render_visuals(take_src(), str(pdir) if pdir else None, vis_crf, dst=ctx.out("video"),
                                       checkpoint=ctx.checkpoint_dir(), progress=prog(ctx), upload=vis_up)
                    return r
                job.add(Step("visuals", do_visuals, label="Re-render the slides crisp", deps=[src_step] if src_step else [],
                             outputs={"video": "visuals.mp4"}, inputs=side_in,
                             options={"content": prov.visuals_hash(pdir) if pdir else "", "crf": vis_crf, **_q(vis_up)}, version=2, weight=20))

                # ---- Presenter Studio: the raw camera beside the take → the cutout redone at full quality on the
                # crisp slides (MODNet + wall key; key-only "live-quality" matte when the model is unavailable)
                pres = presenter_inputs(rec) if not session else None
                if pres:
                    def do_presenter(ctx, pres=pres):
                        return render_presenter(rec, pdir, ctx.output("visuals", "video"), ctx.out("video"),
                                                checkpoint=ctx.checkpoint_dir(), progress=prog(ctx), log=say)
                    job.add(Step("presenter", do_presenter, label="Cut out the presenter (high quality)", deps=["visuals"],
                                 outputs={"video": "presenter.mp4"}, inputs=list(pres),
                                 options={"content": prov.visuals_hash(pdir) if pdir else ""}, version=1, weight=30))
                pic_step = "presenter" if pres else "visuals"

                def do_mux(ctx):
                    mux_visuals(ctx.output(pic_step, "video"), take_src(), ctx.out("out"), crf, watermark,
                                ctx.output("voice", "wav") if has_voice else None, prog(ctx), upload=upload, crop=crop)
                    v = ctx.result("visuals") or {}
                    return {"visuals": v.get("visuals"), "beats": v.get("beats"), "note": v.get("note"), "project": v.get("project"),
                            "picture": {"verdict": "rendered", "by": "rerender",
                                        "detail": f"slides rendered from {Path(v.get('project') or (pdir or '')).name}"}}
                job.add(Step("mux", do_mux, label="Combine slides + voice" + (" + logo" if watermark else ""),
                             deps=(["voice"] if has_voice else []) + ["visuals"] + (["presenter"] if pres else []) + ([src_step] if src_step else []),
                             outputs={"out": body_out}, final=() if post else ("out",), inputs=[] if session else [rec],
                             options={"crf": crf, "wm": _wm_opts(watermark), **_q(upload), **({"crop": crop} if crop else {})}, weight=3))
                last = "mux"
            else:
                def do_encode(ctx):
                    transcode(rec, ctx.out("out"), crf, watermark, ctx.output("voice", "wav") if has_voice else None, prog(ctx),
                              upload=upload)
                    return {"logo": watermark["file"]} if watermark else {}
                job.add(Step("encode", do_encode, label="Encode the MP4" + (" + logo" if watermark else ""),
                             deps=["voice"] if has_voice else [], outputs={"out": body_out}, final=() if post else ("out",),
                             inputs=[rec], options={"crf": crf, "wm": _wm_opts(watermark), **_q(upload)}, weight=6))
                last = "encode"
        # ---- room & echo reduction on the finished audio (natural_look.py): before music, so the bed is untouched
        if room:
            from . import natural_look as _nl
            rbase = last
            later = bool(music or branding)

            def do_room(ctx):
                return _nl.apply(ctx.output(rbase, "out"), ctx.out("out"), room, upload=upload, log=say, progress=prog(ctx))
            job.add(Step("room", do_room, label="Room & echo reduction (" + room["amount"] + ")", deps=[rbase],
                         outputs={"out": (lambda j: j.work / f"room{dst.suffix}") if later else dst}, final=() if later else ("out",),
                         options={"room": room, **_q(upload)}, version=1, weight=1))
            last = "room"
        # ---- music
        if music:
            from . import music as _music
            spec = dict(music)
            if upload == "smallest":
                from .perf import SMALLEST_AUDIO
                spec["audio_bitrate"] = SMALLEST_AUDIO
            if not spec.get("project") and pdir is not None:
                spec["project"] = str(pdir)
            # the bed's level and ducking follow the loudness the voice was normalised to (Podcast voice / Normalize
            # only / a normalised voice file); -16 LUFS, the music's own reference, adds nothing (same graph as before)
            ref = (voice or {}).get("lufs") if voice else (vf_lufs if vf else None)
            if ref is not None and abs(float(ref) - _music.SPEECH_REF) > 0.05:
                spec["voice_lufs"] = round(float(ref), 1)
            if spec.get("auto") and not session:
                ch = chapter_times(rec, pdir)
                if ch:  # Smart mix: a gentle swell in the pause at each chapter change
                    spec["chapters"] = ch
            base = last

            def do_music(ctx):
                r = _music.mix(ctx.output(base, "out"), ctx.out("out"), spec, log=say, progress=prog(ctx))
                tmp, fin = ctx.out("out"), dst  # credits / report sit beside the finished MP4 (also when branding follows)
                if r.get("credits"):
                    c = Path(r["credits"])
                    cf = fin.with_name(fin.stem + ".music-credits.txt")
                    if c.is_file():
                        os.replace(c, cf)
                    r["credits"] = str(cf)
                if r.get("smart_report"):
                    c = Path(r["smart_report"])
                    sf = fin.with_name(fin.stem + ".smart-mix.json")
                    if c.is_file() and c != sf:
                        os.replace(c, sf)
                    r["smart_report"] = str(sf)
                r["out"] = str(dst)
                return r
            tracks = []
            for t in spec.get("tracks") or []:
                try:
                    tracks.append(_music.resolve(t, spec.get("project"))["path"])
                except Exception:
                    pass
            job.add(Step("music", do_music, label="Background music", deps=[base], outputs={"out": (lambda j: j.work / f"music{dst.suffix}") if branding else dst},
                         final=() if branding else ("out",),
                         inputs=tracks, options={k: v for k, v in spec.items()}, version=1, weight=2))
            last = "music"
        # ---- channel branding: crest intro, lower-third, end screen (branding.py) — the very last picture step
        if branding:
            from . import branding as _brand
            bbase = last

            def do_brand(ctx):
                return _brand.apply(ctx.output(bbase, "out"), ctx.out("out"), branding, crf=crf, upload=upload, log=say, progress=prog(ctx))
            job.add(Step("branding", do_brand, label="Channel branding (" + " + ".join(branding["parts"]) + ")", deps=[bbase],
                         outputs={"out": dst}, final=("out",), options={"brand": _brand.options(branding), "crf": crf, **_q(upload)},
                         version=1, weight=3))
            last = "branding"
        # ---- provenance
        slides = "re-rendered" if crisp else "as recorded"

        def do_prov(ctx):
            pic = (ctx.result("mux") or {}).get("picture") or picture or {"verdict": "voice" if not has_pic else "unchecked"}
            rep = dict(prov.identity(pdir) if pdir else {"project": ""}, contentHash=prov.content_hash(pdir) if pdir else "",
                       source=rec.name, slides=slides, picture=pic)
            ctx.out("json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
            return rep
        job.add(Step("provenance", do_prov, label="Provenance report", deps=[last],
                     outputs={"json": dst.with_name(dst.stem + ".provenance.json")}, final=("json",),
                     options={"slides": slides, "picture": picture}, weight=0.2))
        fj.dst, fj.crisp, fj.last = dst, crisp, last

    picture_step = bool(not rerender_slides and has_pic and check_picture and pdir is not None)
    if picture_step:
        def do_check(ctx):
            say("checking that the recorded picture shows this project's slides…")
            return prov.check_picture(rec, pdir, deep=True)
        job.add(Step("picture", do_check, label="Check the recorded picture", inputs=[rec],
                     options={"project": prov.project_id(pdir), "content": prov.content_hash(pdir)}, weight=1))
    fj = _FinishJob(job, rec, pdir, say, has_pic, picture_step, auto_crisp, build)
    fj.rerender = rerender_slides
    return fj


def _vf_prepare(take_audio: Path, vf: Path, out: Path, lufs: Optional[float], log) -> Dict[str, Any]:
    from . import voice_file as _vf
    return _vf.prepare(take_audio, vf, out, lufs=lufs, log=log)


def _adopt_legacy(fj: "_FinishJob") -> None:
    """A take finished by Studio before resumable jobs (no manifest): when its MP4 was written but a later step (the
    music mix) crashed, keep that MP4 as the finished picture + voice and only run what is left."""
    job, dst = fj.job, fj.dst
    if job.exists() or "music" not in job.steps or "branding" in job.steps or not dst.is_file():
        return
    from .steps import output_ok, move_into_place
    if dst.stat().st_mtime < fj.rec.stat().st_mtime or not output_ok(dst):
        return
    prov_file = dst.with_name(dst.stem + ".provenance.json")
    if prov_file.is_file() and prov_file.stat().st_mtime >= dst.stat().st_mtime:
        return  # that run finished completely: nothing to adopt, the job just runs (and finds the identical work)
    credits = dst.with_name(dst.stem + ".music-credits.txt")
    music_done = credits.is_file() and credits.stat().st_mtime >= dst.stat().st_mtime - 1
    base = fj.last_before_music
    dst.with_name(dst.stem + ".music-tmp" + dst.suffix).unlink(missing_ok=True)  # the old in-place mix's leftover
    if not music_done:
        move_into_place(dst, job.output_path(job.steps[base], "out"))
    for n in job._topo():
        if n in ("provenance",) or (n == "music" and not music_done):
            break
        job.mark_adopted(n, {"picture": {"verdict": "rendered", "by": "rerender", "detail": "adopted from an earlier run"}}
                         if n == base and fj.crisp else None, note="kept from the earlier run")
    job.save()
    fj.log(f"resume: found {dst.name} from the earlier run — keeping it; " + ("only the report is left" if music_done else
                                                                             "running the music step and what follows"))


def run_finish_job(fj: "_FinishJob", *, resume: bool = True, only: Optional[str] = None) -> Dict[str, Any]:
    from . import provenance as prov
    job = fj.job
    if not resume:
        job.reset()
    picture: Dict[str, Any] = {}
    crisp = fj.rerender
    if fj.picture_step:
        job.run(names=["picture"], only="picture" if only == "picture" else None)
        picture = job.result("picture") or {}
        if picture.get("verdict") == "mismatch":
            msg = prov.mismatch_message(fj.rec, fj.pdir, picture)
            if not fj.auto_crisp:
                raise prov.PictureMismatch(msg, picture)
            if not (is_session(fj.rec) or sidecar_path(fj.rec).is_file()):
                raise prov.PictureMismatch(msg + " (this take has no beat timings, so it can only be re-recorded)", picture)
            fj.log(msg + " → re-rendering the slides crisp from " + fj.pdir.name)
            crisp = True
        else:
            fj.log(f"picture: {picture.get('verdict')} — {picture.get('detail', '')}")
    fj.build(crisp, picture)
    fj.last_before_music = job.steps["music"].deps[0] if "music" in job.steps else fj.last
    if resume and not only:
        _adopt_legacy(fj)
    job.run(only=only if only != "picture" else None)
    r = {n: job.result(n) or {} for n in job.steps}
    res: Dict[str, Any] = {"out": str(fj.dst)}
    for n in ("stitch", "visuals", "mux", "encode"):
        res.update({k: v for k, v in (r.get(n) or {}).items() if k not in ("out",)})
    if r.get("voice") and "voice" in job.steps:
        res["voice_file" if job.steps["voice"].outputs.get("wav") == "voice-file.wav" else "voice"] = r["voice"]
    if "music" in job.steps:
        res["music"] = r["music"]
    if "branding" in job.steps:
        res["branding"] = {k: v for k, v in (r.get("branding") or {}).items() if k != "out"}
    if "room" in job.steps:
        res["room"] = (r.get("room") or {}).get("amount")
    if "presenter" in job.steps:
        pr = r.get("presenter") or {}
        res["presenter"] = {k: pr.get(k) for k in ("matte", "engine", "camera", "timeline", "fallback") if pr.get(k) is not None}
    res.update(project=str(fj.pdir) if fj.pdir else "", provenance=str(job.output_path(job.steps["provenance"], "json")),
               picture=(r.get("provenance") or {}).get("picture"), job=job.id, manifest=str(job.path))
    if fj.crisp and "picture" not in res:
        pass
    return res


def _voice_from_file(take_audio: Path, vf: Path, tmp: Path, lufs: Optional[float],
                     log: Optional[Callable[[str], None]]) -> Tuple[Path, Dict[str, Any]]:
    from . import voice_file as _vf
    wav = tmp / "voice-file.wav"
    return wav, _vf.prepare(take_audio, vf, wav, lufs=lufs, log=log)


def swap_audio(video: Path, wav: Path, dst: Path, progress: Optional[Callable[..., None]] = None, upload: Any = False) -> Path:
    """``video``'s picture (copied) + ``wav`` as its sound (AAC), offset like the original audio."""
    from .perf import audio_args
    _run_ff([_ffmpeg(), "-y", "-i", str(video), *_audio_input(wav, video), "-map", "0:v:0", "-map", "1:a:0",
             "-c:v", "copy", *audio_args(upload), "-movflags", "+faststart", str(dst)], video, progress)
    return dst
