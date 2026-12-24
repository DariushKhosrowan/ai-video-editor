"""Export → 🎧 Listen to the mix: an excerpt of the take as the finished MP4 will SOUND — the voice through the chosen
Podcast voice preset + loudness (or your own enhanced voice file), with the background music under it (level, ducking,
fades, crossfades) — before anything is exported. Raw takes are never touched.

    render(take, out_dir, start=None, seconds=30, voice=spec|None, voice_file=None, voice_file_lufs=-16,
           music=spec|None, scan=None, stem="…")
      → <stem>.orig.wav   the excerpt as recorded
        <stem>.voice.wav  the voice alone, as the export processes it
        <stem>.mix.wav    the final sound (voice + music + the export's true-peak limiter)

How close it is to the export, part by part:
  * Normalize only / your own voice file / voice as recorded: exact — the WHOLE take's (or file's) loudness gives the
    gain, the excerpt only gets that gain (and the true-peak limiter when the export would use one).
  * Podcast / Light / Studio max: the same chain and settings, run on the excerpt — the analysis (noise, room,
    loudness lock) sees only that excerpt, so the sound is the export's but the level can differ by a fraction of a dB.
  * Music, Auto (smart): the export's analysis, gain curves, carve and limiter (``music.smart_mix``) on this window;
    the excerpt's voice is analysed on its own, so a pause right at the excerpt's edge can read a little differently.
  * Music, Manual: the same graph as Finish (``music.filter_graph``): the playlist placed where the excerpt sits in the whole
    take (fade-in at the start of the video, fade-out at its end, crossfades between tracks), its level following the
    voice loudness, ducked by the excerpt's own voice.
"""
from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from . import music as music_lib
from . import voice_enhance as ve

Log = Callable[[str], None]
SECONDS = 30.0
SECONDS_RANGE = (5.0, 120.0)


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def window(scan: Dict[str, Any], start: Optional[float], seconds: float) -> Dict[str, float]:
    """Where the excerpt sits: ``start`` None = the stretch with the most speech; a start near the end gives a shorter
    excerpt (at least 3 s). Pure (unit-tested)."""
    dur = ve._f(scan.get("duration"), 0.0)
    seconds = round(_clamp(ve._f(seconds, SECONDS), *SECONDS_RANGE), 2)
    if start is None:
        t = _clamp(ve._f(scan.get("speech_start"), 0.0), 0.0, max(0.0, dur - seconds)) if dur else 0.0
    else:
        t = _clamp(ve._f(start, 0.0), 0.0, max(0.0, dur - 3.0)) if dur else max(0.0, ve._f(start, 0.0))
    t = round(t, 2)
    if dur and dur - t > 0.5:
        seconds = round(min(seconds, dur - t), 2)
    return {"start": t, "seconds": seconds, "duration": round(dur, 2)}


def _cut(src: Path, dst: Path, t: float, seconds: float, af: str = "") -> None:
    ve._run([ve._ffmpeg(), "-y", "-ss", f"{t:.3f}", "-t", f"{seconds:.3f}", "-i", str(src), "-map", "0:a:0", "-vn",
             *(["-af", af] if af else []), "-c:a", "pcm_s24le", str(dst)])


def _voice(take: Path, d: Path, w: Dict[str, float], scan: Dict[str, Any], voice: Optional[Dict[str, Any]],
           voice_file: Optional[Path], voice_file_lufs: Optional[float], tmp: Path, say: Log) -> Dict[str, Any]:
    """The processed voice excerpt → d/voice.wav. Returns what was done (``mode``, ``exact``, ``notes``, ``lufs``)."""
    t, s = w["start"], w["seconds"]
    out = d / "voice.wav"
    if voice_file is not None:  # your own enhanced voice (Adobe Podcast …): aligned like the export, one gain
        from . import voice_file as vf_lib
        rep = vf_lib.check(take, voice_file)
        off = rep["offset"]  # > 0: the file starts later than the take
        ft = t + off
        af = ["aresample=48000"]
        notes = [f"your enhanced voice file {voice_file.name}" + (f", aligned by {off * 1000:+.0f} ms" if rep["aligned"] else "")]
        if ft < 0:  # the file starts after the take: the first -ft seconds are silent
            af.insert(0, f"adelay={int(round(-ft * 1000))}:all=1")
            ft = 0.0
        if voice_file_lufs is not None:
            m = ve.measure_loudness(voice_file)
            np_ = ve.normalize_plan(m, voice_file_lufs, ve.DEFAULT_TP)
            af.append(ve.normalize_filter(np_, 48000))
            notes.append(f"normalised: {m['lufs']:g} → {np_['target_lufs']:g} LUFS ({np_['gain_db']:+.1f} dB)")
        else:
            notes.append("loudness as delivered")
        _cut(voice_file, out, ft, s, ",".join(af) + ",apad")
        if rep.get("warning"):
            notes.append("⚠ " + rep["warning"])
        return {"mode": "file", "exact": True, "notes": notes, "lufs": voice_file_lufs}
    if not voice:  # the voice as recorded
        _cut(take, out, t, s)
        return {"mode": "raw", "exact": True, "notes": ["voice as recorded (Podcast voice off)"], "lufs": None}
    if voice["preset"] == ve.NORMALIZE:  # exact: the whole take's gain on this stretch
        np_ = ve.normalize_plan(scan, voice["lufs"], voice.get("true_peak", ve.NORM_TP))
        _cut(take, out, t, s, ve.normalize_filter(np_, ve.audio_rate(take)))
        return {"mode": "normalize", "exact": True, "notes": ve.describe_normalize(np_), "lufs": voice["lufs"]}
    # Podcast / Light / Studio max: the export's chain on the excerpt
    say(f"mix preview: podcast voice ({voice['preset']}) on {s:g} s …")
    rep = ve.enhance(take, tmp / "enh.wav", start=t, duration=s, log=None, **ve.enhance_kwargs(voice))
    ve._run([ve._ffmpeg(), "-y", "-i", str(tmp / "enh.wav"), "-map", "0:a:0", "-c:a", "pcm_s24le", str(out)])
    notes = [f"podcast voice: {voice['preset']} preset, {voice['lufs']:g} LUFS, true peak {voice.get('true_peak', ve.DEFAULT_TP):g} dBTP"]
    if rep.get("backend"):
        notes.append(f"clean-up: {rep['backend']}")
    notes.append("this excerpt is analysed on its own — the export analyses the whole take, so its level can differ by a fraction of a dB")
    return {"mode": "enhance", "exact": False, "notes": notes, "lufs": voice["lufs"]}


def _music(voice_wav: Path, out: Path, w: Dict[str, float], spec: Dict[str, Any], tmp: Path,
           info: Optional[Dict[str, Any]] = None) -> List[str]:
    """The export's music for this window of the video → out (WAV). ``info["smart"]``: the Smart mix report."""
    entries = []
    for t in spec["tracks"]:
        e = dict(music_lib.resolve(t, spec.get("project")))
        e["dur"] = music_lib.duration(e["path"])
        entries.append(e)
    total = w["duration"] or (w["start"] + w["seconds"])
    # only the part of the playlist up to the end of the excerpt is decoded (the bed is trimmed to the window)
    plan = music_lib._playlist(entries, min(total, w["start"] + w["seconds"]) + 0.5, float(spec.get("xfade") or music_lib.XFADE))
    if music_lib.smart_ready(spec):  # Auto (smart): the export's analysis + gain curves, on this window of the video
        post = ["-map", "0:a:0", "-af", "ebur128=peak=true:framelog=quiet", "-c:a", "pcm_s24le", "-ar", "48000",
                "-t", f"{w['seconds']:.3f}", str(out)]
        rep = music_lib.smart_mix(voice_wav, spec, entries, total, [], post, window=(w["start"], w["seconds"]), voice_cut=False)
        notes = [f"music: {' → '.join(e.get('title') or e['id'] for e in entries)} · Auto (smart, "
                 f"{music_lib.STRENGTH_LABELS.get(rep.get('strength'), 'Balanced')})",
                 f"under your words the music sits {rep['music_lu_under_voice']:g} LU below the voice; in pauses it rises "
                 f"(by {rep['duck_db']:g} dB), and it plays full in the intro, outro and long gaps",
                 f"a {rep['carve_db']:g} dB dip around {rep['carve_hz']} Hz in the music while you speak keeps the words clear"]
        if w["start"] < spec["fade_in"]:
            notes.append(f"the music fades in over the first {max(0.5, spec['fade_in']):g} s of the video")
        if info is not None:
            info["smart"] = rep
        return notes
    durs = [e["dur"] for e in plan]
    args = [music_lib._ffmpeg(), "-y", "-i", str(voice_wav)]
    for e in plan:
        args += ["-i", e["path"]]
    args += ["-filter_complex", music_lib.filter_graph(len(plan), total, spec, durs, window=(w["start"], w["seconds"])),
             "-map", "[aout]", "-c:a", "pcm_s24le", "-ar", "48000", "-t", f"{w['seconds']:.3f}", str(out)]
    ve._run(args)
    sh = round(float(spec.get("voice_lufs", music_lib.SPEECH_REF)) - music_lib.SPEECH_REF, 2)
    notes = [f"music: {' → '.join(e.get('title') or e['id'] for e in entries)} at {spec['level']:g} dB"
             + (f" (+{sh:g} dB with the voice at {spec['voice_lufs']:g} LUFS)" if sh > 0 else f" ({sh:g} dB with the voice at {spec['voice_lufs']:g} LUFS)" if sh < 0 else "")
             + (f", ducked {spec['duck']:g} dB while you speak" if spec["duck"] > 0 else ", no ducking")]
    if w["start"] < spec["fade_in"]:
        notes.append(f"the music fades in over the first {spec['fade_in']:g} s of the video")
    if total and w["start"] + w["seconds"] > total - min(spec["fade_out"], total / 3):
        notes.append(f"the music fades out over the last {min(spec['fade_out'], total / 3):g} s")
    return notes


def render(take: str | Path, out_dir: str | Path, *, start: Optional[float] = None, seconds: float = SECONDS,
           voice: Optional[Dict[str, Any]] = None, voice_file: Optional[str | Path] = None, voice_file_lufs: Optional[float] = -16.0,
           music: Optional[Dict[str, Any]] = None, scan: Optional[Dict[str, Any]] = None, stem: str = "",
           log: Optional[Log] = None) -> Dict[str, Any]:
    """The three excerpts (see the module doc) + what each part does and the final loudness. ``take``: the take's
    audio (a session: its parts already stitched); ``scan``: ``voice_enhance.scan_take(take)`` when known."""
    say = log or (lambda m: None)
    src = Path(take).resolve()
    d = Path(out_dir).resolve()
    d.mkdir(parents=True, exist_ok=True)
    sc = scan or ve.scan_take(src, ve._f(seconds, SECONDS))
    w = window(sc, start, seconds)
    stem = stem or src.stem
    vfile = Path(voice_file).resolve() if voice_file else None
    with tempfile.TemporaryDirectory(prefix="kh-mixprev-") as td:
        tmp = Path(td)
        _cut(src, tmp / "orig.wav", w["start"], w["seconds"])
        v = _voice(src, tmp, w, sc, voice, vfile, voice_file_lufs, tmp, say)
        notes = list(v["notes"])
        if music:
            spec = dict(music)
            ref = v["lufs"]  # the bed follows the voice loudness, exactly like finish does
            if ref is not None and abs(float(ref) - music_lib.SPEECH_REF) > 0.05:
                spec["voice_lufs"] = round(float(ref), 1)
            info: Dict[str, Any] = {}
            notes += _music(tmp / "voice.wav", tmp / "mix.wav", w, spec, tmp, info)
            smart = info.get("smart")
        else:
            smart = None
            shutil.copyfile(tmp / "voice.wav", tmp / "mix.wav")
            notes.append("no background music")
        files = {}
        for k in ("orig", "voice", "mix"):
            dst = d / f"{stem}.{k}.wav"
            shutil.move(str(tmp / f"{k}.wav"), dst)
            files[k] = str(dst)
    loud = {"orig": ve.measure_loudness(files["orig"]), "voice": ve.measure_loudness(files["voice"]),
            "mix": ve.measure_loudness(files["mix"])}
    if smart:  # the report line with the excerpt's own final loudness / true peak
        from . import smart_mix as sm
        smart = dict(smart, final_lufs=loud["mix"]["lufs"], final_true_peak=loud["mix"]["true_peak"])
        smart["line"] = sm.summary_line(smart)
    return {**w, "files": files, "voice_mode": v["mode"], "exact": v["exact"], "music": bool(music), "notes": notes,
            "smart": smart, "loudness": loud,
            "take": {k: sc.get(k) for k in ("lufs", "true_peak", "lra", "duration")}}


def settings_key(voice: Optional[Dict[str, Any]], voice_file: Optional[Path], voice_file_lufs: Optional[float],
                 music: Optional[Dict[str, Any]]) -> str:
    """Everything that changes the sound, as one string (the cache key's settings part)."""
    def stamp(p: Optional[Path]) -> Any:
        try:
            st = p.stat()
            return [str(p), st.st_size, st.st_mtime_ns]
        except (OSError, AttributeError):
            return None
    tracks = []
    for t in (music or {}).get("tracks") or []:
        try:
            tracks.append(stamp(Path(music_lib.resolve(t, (music or {}).get("project"))["path"])))
        except Exception:  # noqa: BLE001 — an unknown track fails in render with its own message
            tracks.append(t)
    return json.dumps({"v": voice, "vf": stamp(voice_file) if voice_file else None, "vfl": voice_file_lufs,
                       "m": {k: v for k, v in (music or {}).items() if k != "project"} if music else None, "mt": tracks},
                      sort_keys=True, default=str)
