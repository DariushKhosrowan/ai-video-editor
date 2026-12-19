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
              audio: Optional[Path] = None) -> Path:
    """``audio``: replace the take's sound with this track (Podcast voice)."""
    vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30"
    from .gpu import encoder_args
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
    subprocess.run([*args, *encoder_args(crf, "medium", _ffmpeg()),
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out


def _visuals_key(pdir: Path, start: int, end: int, durations: Dict[int, float], crf: int) -> str:
    import hashlib
    from . import provenance as prov
    plan = json.dumps({"start": start, "end": end, "crf": crf, "d": {str(k): round(v, 3) for k, v in sorted(durations.items())}},
                      sort_keys=True)
    return f"{prov.project_id(pdir)}-{prov.content_hash(pdir)}-{hashlib.sha1(plan.encode()).hexdigest()[:12]}"


def rerender(rec: Path, out: Path, project: Optional[str] = None, crf: int = 18,
             watermark: Optional[Dict[str, Any]] = None, audio: Optional[Path] = None) -> Dict[str, Any]:
    """Crisp slides on the take's beat timings. The slides come from the take's OWN project (its sidecar), never from
    ``project`` — that is only the expected project and must agree (see provenance.take_project)."""
    from .reel import render_reel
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
    # the crisp visuals are cached INSIDE the take's project, keyed by project id + content hash + the beat plan: two
    # projects (or two takes with the same name in a shared recordings folder) can never be served each other's slides
    video = prov.cache_dir(pdir, "visuals") / (_visuals_key(pdir, start, end, durations, crf) + ".visuals.mp4")
    if not (video.is_file() and video.stat().st_size > 0):
        tmpv = video.with_name("tmp-" + video.name)
        render_reel(str(pdir), start=start, end=end, out=str(tmpv), durations=durations, crf=crf)
        tmpv.replace(video)
        for extra in (tmpv.with_suffix(".cues.txt"),):
            if extra.is_file():
                extra.replace(video.with_suffix(".cues.txt"))
    if watermark:  # the logo needs a re-encode of the crisp visuals; without it they are copied as rendered
        vmap = ["-i", watermark["file"], "-filter_complex", _wm.overlay_filter("[0:v:0]", 2, "[v]", watermark, _wm.video_width(video)),
                "-map", "[v]", "-map", "1:a:0?", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p"]
    else:
        vmap = ["-map", "0:v:0", "-map", "1:a:0?", "-c:v", "copy"]
    src = _audio_input(audio, rec) if audio else ["-i", str(rec)]
    subprocess.run([_ffmpeg(), "-y", "-i", str(video), *src, *vmap,
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {"out": str(out), "visuals": str(video), "beats": f"{start}-{end}", "note": note, "project": str(pdir),
            "picture": {"verdict": "rendered", "by": "rerender", "detail": f"slides rendered from {pdir.name}"}}


# ---------------------------------------------------------------- flagged sessions (retake from a flag)
SESSION_SUFFIX = ".session.json"


def is_session(path: str | Path) -> bool:
    return str(path).endswith(SESSION_SUFFIX)


def session_plan(session: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The parts that survive, in order: [{name, start=0, keep (seconds or None = whole part), offset}].

    A part's ``keep`` is the flag time the next part was recorded from; a part with keep <= 0 is dropped.
    ``offset`` is where the part starts on the stitched clock."""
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


def stitch_session(session_file: str | Path, out: Optional[str | Path] = None, crf: int = 18,
                   watermark: Optional[Dict[str, Any]] = None, audio_only: bool = False) -> Dict[str, Any]:
    """Cut every part of a flagged session at its flag and join them into one normalised MP4 + merged beat sidecar."""
    sf = Path(session_file).resolve()
    session = json.loads(sf.read_text(encoding="utf-8"))
    folder = sf.parent
    from . import provenance as prov
    owner, _where = prov.recorded_project(sf)  # refuses a session whose parts were recorded for different projects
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
        if p["keep"] is not None:
            args += ["-t", f"{p['keep']:.3f}"]
        args += ["-i", str(f)]
    n = len(files)
    if video:
        vf = "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,setsar=1,format=yuv420p"
        chains = [f"[{i}:v:0]{vf},setpts=PTS-STARTPTS[v{i}];[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a{i}]" for i in range(n)]
        graph = ";".join(chains) + ";" + "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
        from .gpu import encoder_args
        vout = "[v]"
        if watermark:
            args += ["-i", watermark["file"]]
            graph += ";" + _wm.overlay_filter("[v]", n, "[vw]", watermark, 1920)
            vout = "[vw]"
        args += ["-filter_complex", graph, "-map", vout, "-map", "[a]", *encoder_args(crf, "medium", _ffmpeg()),
                 "-pix_fmt", "yuv420p", "-r", "30"]
    else:
        chains = [f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a{i}]" for i in range(n)]
        graph = ";".join(chains) + ";" + "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[a]"
        args += ["-filter_complex", graph, "-map", "[a]"]
    args += ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)]
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    sides = []
    for p, f in zip(plan, files):
        sp = sidecar_path(f)
        side = json.loads(sp.read_text(encoding="utf-8")) if sp.is_file() else {"events": [], "duration": p["keep"] or 0}
        sides.append((side, p["keep"], p["offset"]))
    merged = merge_sidecars(sides)
    merged["parts"] = [{"name": p["name"], "keep": p["keep"], "offset": p["offset"]} for p in plan]
    merged["flags"] = session.get("flags") or []
    if owner is not None:  # the stitched file carries the session's project like any take
        merged["project"] = str(owner)
        merged["projectId"] = prov.project_id(owner) if prov.is_project(owner) else merged.get("projectId", "")
    sidecar_path(dst).write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"out": str(dst), "parts": len(plan), "video": video}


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
           check_picture: bool = True) -> Dict[str, Any]:
    """``watermark``: a spec from ``watermark.make`` / ``watermark.from_prefs`` (None = no logo); applied to the final file only.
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
    picture: Dict[str, Any] = {}
    has_pic = session_has_video(rec) if is_session(rec) else has_video(rec)
    if not rerender_slides and has_pic and check_picture and pdir is not None:
        if log:
            log("checking that the recorded picture shows this project's slides…")
        picture = prov.check_picture(rec, pdir, deep=True)
        if picture.get("verdict") == "mismatch":
            msg = prov.mismatch_message(rec, pdir, picture)
            if not auto_crisp:
                raise prov.PictureMismatch(msg, picture)
            if not (is_session(rec) or sidecar_path(rec).is_file()):
                raise prov.PictureMismatch(msg + " (this take has no beat timings, so it can only be re-recorded)", picture)
            if log:
                log(msg + " → re-rendering the slides crisp from " + pdir.name)
            rerender_slides = True
        elif log:
            log(f"picture: {picture.get('verdict')} — {picture.get('detail', '')}")
    with tempfile.TemporaryDirectory(prefix="kh-finish-") as tmpd:
        res = _finish(rec, Path(tmpd), out, rerender_slides, str(pdir) if pdir else None, crf, watermark, voice, log, vf, voice_file_lufs)
    if music:  # last step: music under the finished voice (picture copied, sidecar untouched)
        from . import music as _music
        spec = dict(music)
        if not spec.get("project") and pdir is not None:
            spec["project"] = str(pdir)
        res = dict(res, music=_music.mix(res["out"], res["out"], spec, log=log))
    prov_report = dict(prov.identity(pdir) if pdir else {"project": ""}, contentHash=prov.content_hash(pdir) if pdir else "", source=rec.name,
                       slides="re-rendered" if rerender_slides else "as recorded",
                       picture=res.get("picture") or picture or {"verdict": "voice" if not has_pic else "unchecked"})
    pr = Path(res["out"]).with_name(Path(res["out"]).stem + ".provenance.json")
    pr.write_text(json.dumps(prov_report, ensure_ascii=False, indent=1), encoding="utf-8")
    return dict(res, project=str(pdir) if pdir else "", provenance=str(pr), picture=prov_report["picture"])


def _voice_from_file(take_audio: Path, vf: Path, tmp: Path, lufs: Optional[float],
                     log: Optional[Callable[[str], None]]) -> Tuple[Path, Dict[str, Any]]:
    from . import voice_file as _vf
    wav = tmp / "voice-file.wav"
    return wav, _vf.prepare(take_audio, vf, wav, lufs=lufs, log=log)


def swap_audio(video: Path, wav: Path, dst: Path) -> Path:
    """``video``'s picture (copied) + ``wav`` as its sound (AAC), offset like the original audio."""
    subprocess.run([_ffmpeg(), "-y", "-i", str(video), *_audio_input(wav, video), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return dst


def _finish(rec: Path, tmp: Path, out: Optional[str], rerender_slides: bool, project: Optional[str], crf: int,
            watermark: Optional[Dict[str, Any]], voice: Optional[Dict[str, Any]], log: Optional[Callable[[str], None]],
            vf: Optional[Path] = None, vf_lufs: Optional[float] = -16.0) -> Dict[str, Any]:
    if is_session(rec):
        base = rec.name[: -len(SESSION_SUFFIX)]
        if vf and not rerender_slides and session_has_video(rec):
            # stitch (picture final, logo included), then swap in your enhanced voice — the video stream is copied
            dst = Path(out) if out else rec.with_name(base + "-final.mp4")
            st = stitch_session(rec, tmp / "stitched.mp4", crf, watermark)
            wav, rep = _voice_from_file(Path(st["out"]), vf, tmp, vf_lufs, log)
            swap_audio(Path(st["out"]), wav, dst)
            _move(sidecar_path(Path(st["out"])), sidecar_path(dst))
            return dict(st, out=str(dst), voice_file=rep)
        if not rerender_slides and session_has_video(rec):
            if not voice:
                return stitch_session(rec, out, crf, watermark)
            # stitch (picture final, logo included), then swap in the enhanced voice — the video stream is copied
            from . import voice_enhance as ve
            dst = Path(out) if out else rec.with_name(base + "-final.mp4")
            st = stitch_session(rec, tmp / "stitched.mp4", crf, watermark)
            rep = ve.enhance(st["out"], dst, log=log, **ve.enhance_kwargs(voice))
            _move(sidecar_path(Path(st["out"])), sidecar_path(dst))
            return dict(st, out=str(dst), voice=rep)
        # crisp slides (or a voice-only session): stitch the parts, then re-render the slides under the stitched audio
        stitched = Path(stitch_session(rec, rec.with_name(base + (".stitched.mp4" if session_has_video(rec) else ".stitched.m4a")), crf)["out"])
        dst = Path(out) if out else rec.with_name(base + ("-crisp-final.mp4" if rerender_slides else "-final.mp4"))
        if vf:
            wav, rep = _voice_from_file(stitched, vf, tmp, vf_lufs, log)
            return dict(rerender(stitched, dst, project, crf, watermark, wav), voice_file=rep)
        wav, rep = _enhanced_voice(stitched, voice, tmp, log) if voice else (None, None)
        res = rerender(stitched, dst, project, crf, watermark, wav)
        return dict(res, voice=rep) if rep else res
    dst = Path(out) if out else (rec.with_name(rec.stem + "-final.mp4") if rec.suffix.lower() == ".mp4" else rec.with_suffix(".mp4"))
    if vf:
        wav, vrep = _voice_from_file(rec, vf, tmp, vf_lufs, log)
        extra = {"voice_file": vrep}
    else:
        wav, rep = _enhanced_voice(rec, voice, tmp, log) if voice else (None, None)
        extra = {"voice": rep} if rep else {}
    if rerender_slides or not has_video(rec):
        return dict(rerender(rec, dst, project, crf, watermark, wav), **extra)
    transcode(rec, dst, crf, watermark, wav)
    return {"out": str(dst), **({"logo": watermark["file"]} if watermark else {}), **extra}
