"""Background music: a small bundled library + a mixer that lays music under the voice of a finished video.

    python3 -m khordegir music --list
    python3 -m khordegir music videos/<name>/recordings/take-….mp4 --track dark-secret
    python3 -m khordegir music final.mp4 --track strain,dark-secret,moon --level -16
    python3 -m khordegir finish take.webm --music dark-secret           # finish + music in one go
    python3 -m khordegir finish take.webm --music sleep                 # sleep-story preset: constant low piano bed

Where music comes from (a "track" is any of these):
  * a bundled id from ``assets/music/library.json`` (CC BY 4.0, or CC0 for ``sleep-rain-pads-cc0`` — see CREDITS.md /
    MUSIC-LICENSES.md);
  * ``project:<file>`` — an audio file you dropped into ``<project>/music/`` (mp3, wav, m4a, ogg, flac);
  * a path to any audio file.

Presets (``PRESETS``) name a ready-made bed: ``sleep`` = the long calm piano track ``sleep-relaxing-piano`` at a
constant level ~30 LUFS (14 dB under the -16 LUFS speech reference), no ducking, 5 s fade-in, 10 s fade-out and 8 s
crossfades when it loops — for slow, hours-long "history for sleep" narration. Any explicit level/duck/fade still wins.

Several tracks (``strain,dark-secret,moon``) play one after another with crossfades — e.g. a tense one under the hook,
the main bed, then an emotional one for the ending — and the playlist loops until the video ends.

The mix: every track is loudness-normalised (so ``level`` means the same for each), set ``level`` dB under the
-16 LUFS speech reference (default -16 dB ⇒ the bed sits ~18-24 dB under the voice once ducking kicks in), faded in
and out, and *ducked* by a side-chain compressor keyed on the voice: the music dips while you speak and comes back up in
pauses. The voice itself is never changed and the picture is copied (no re-encode). Raw takes stay untouched.
A 4× oversampled limiter keeps the mix's true peak at or below -1 dBTP, delay-compensated (A/V sync kept).
A ``<video>.music-credits.txt`` with the CC BY attribution lines is written next to the output — paste it in the
YouTube description.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MUSIC_DIR = Path(__file__).resolve().parent / "assets" / "music"
LIBRARY_FILE = MUSIC_DIR / "library.json"
AUDIO_EXTS = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".flac")
DEFAULT_TRACK = "dark-secret"
SPEECH_REF = -16.0          # LUFS the level / ducking are tuned for (spec "voice_lufs" moves both with the voice)
DEFAULT_LEVEL = -14.0       # dB relative to -16 LUFS (speech reference)
LEVEL_RANGE = (-36.0, -4.0)
TP_LIMIT = 10 ** (-1.5 / 20)  # limiter ceiling of the final mix (linear): true peak ≤ -1 dBTP after AAC
DEFAULT_DUCK = 9.0          # how far the bed dips under speech, dB (0 = no ducking)
DUCK_RANGE = (0.0, 18.0)
DEFAULT_FADE_IN = 1.5
DEFAULT_FADE_OUT = 4.0
XFADE = 3.0                 # crossfade between playlist tracks / loop repeats, seconds (a spec may set its own "xfade")
XFADE_RANGE = (0.5, 20.0)
# Named beds: ``--music sleep`` (or musicTracks "sleep" in the Studio) expands to these settings. Values given explicitly
# (CLI flags, Studio prefs) override the preset's; the preset always brings its tracks and loop crossfade.
PRESETS: Dict[str, Dict[str, Any]] = {
    "sleep": {"tracks": ["sleep-relaxing-piano"], "level": -14.0, "duck": 0.0, "fade_in": 5.0, "fade_out": 10.0, "xfade": 8.0,
              "label": "Sleep stories: calm piano bed, constant ~-30 LUFS, no ducking, long fades, seamless loop"},
}
PREFS_DEFAULTS = {"music": False, "musicTracks": DEFAULT_TRACK, "musicLevel": DEFAULT_LEVEL, "musicDuck": DEFAULT_DUCK,
                  "musicFadeIn": DEFAULT_FADE_IN, "musicFadeOut": DEFAULT_FADE_OUT}


def _ffmpeg() -> str:
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found — install it (Windows: winget install Gyan.FFmpeg) and try again")
    return ff


def duration(path: str | Path) -> float:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe not found (comes with ffmpeg)")
    r = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise ValueError(f"cannot read the length of {path}") from None


def _has_stream(path: Path, kind: str) -> bool:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return kind == "a"
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", kind, "-show_entries", "stream=index", "-of", "default=nw=1:nk=1", str(path)],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


# ---------------------------------------------------------------- library
def bundled() -> List[Dict[str, Any]]:
    try:
        data = json.loads(LIBRARY_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    for t in data.get("tracks") or []:
        if isinstance(t, dict) and t.get("id") and (MUSIC_DIR / str(t.get("file") or "")).is_file():
            out.append(dict(t, source="bundled", path=str(MUSIC_DIR / t["file"])))
    return out


def project_tracks(project: Optional[str | Path]) -> List[Dict[str, Any]]:
    if not project:
        return []
    d = Path(project) / "music"
    if not d.is_dir():
        return []
    return [{"id": "project:" + f.name, "title": f.stem.replace("-", " ").replace("_", " "), "artist": "", "file": f.name,
             "mood": "Your own track", "use": "", "license": "", "page": "", "source": "project", "path": str(f)}
            for f in sorted(d.iterdir()) if f.is_file() and f.suffix.lower() in AUDIO_EXTS]


def library(project: Optional[str | Path] = None) -> List[Dict[str, Any]]:
    """Every track the picker offers: the bundled ones, then the project's own ``music/`` folder."""
    return bundled() + project_tracks(project)


def resolve(track: str, project: Optional[str | Path] = None) -> Dict[str, Any]:
    """A track id / ``project:<file>`` / path -> its library entry (``path`` always set)."""
    track = str(track or "").strip()
    for t in library(project):
        if t["id"] == track:
            return t
    p = Path(track)
    if track.startswith("project:") and project:
        p = Path(project) / "music" / track.split(":", 1)[1]
    if p.is_file():
        return {"id": str(p), "title": p.stem, "artist": "", "license": "", "page": "", "source": "file", "path": str(p.resolve())}
    ids = ", ".join(t["id"] for t in library(project)) or "(none)"
    raise ValueError(f"unknown music track {track!r} — choose one of: {ids}, or give an audio file")


def parse_tracks(tracks: Any) -> List[str]:
    if isinstance(tracks, (list, tuple)):
        items = [str(x) for x in tracks]
    else:
        items = str(tracks or "").split(",")
    return [x.strip() for x in items if x and x.strip()]


# ---------------------------------------------------------------- spec (like watermark / voice_enhance)
def _num(v: Any, d: float, lo: float, hi: float) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return d
    if not math.isfinite(f):
        return d
    return max(lo, min(hi, f))


def make(tracks: Any = DEFAULT_TRACK, level: Any = None, duck: Any = None,
         fade_in: Any = None, fade_out: Any = None, project: Optional[str | Path] = None,
         xfade: Any = None) -> Optional[Dict[str, Any]]:
    """A normalised music spec for ``finish`` / ``mix`` (None when no track is given or the tracks are 'off').

    ``tracks`` may be a preset name (``sleep``): it brings its tracks, loop crossfade and — for every value left None —
    its level / duck / fades."""
    ts = parse_tracks(tracks)
    if not ts or ts == ["off"]:
        return None
    pre = PRESETS.get(ts[0].lower()) if len(ts) == 1 else None
    if pre:
        ts = list(pre["tracks"])
        level = pre["level"] if level is None else level
        duck = pre["duck"] if duck is None else duck
        fade_in = pre["fade_in"] if fade_in is None else fade_in
        fade_out = pre["fade_out"] if fade_out is None else fade_out
        xfade = pre["xfade"] if xfade is None else xfade
    spec = {"tracks": ts, "level": round(_num(level, DEFAULT_LEVEL, *LEVEL_RANGE), 1),
            "duck": round(_num(duck, DEFAULT_DUCK, *DUCK_RANGE), 1),
            "fade_in": round(_num(fade_in, DEFAULT_FADE_IN, 0, 20), 2), "fade_out": round(_num(fade_out, DEFAULT_FADE_OUT, 0, 30), 2),
            **({"project": str(project)} if project else {})}
    if pre:
        spec["preset"] = parse_tracks(tracks)[0].lower()
    if xfade is not None:
        spec["xfade"] = round(_num(xfade, XFADE, *XFADE_RANGE), 2)
    return spec


def settings_from_prefs(prefs: Dict[str, Any], project: Optional[str | Path] = None) -> Optional[Dict[str, Any]]:
    p = dict(PREFS_DEFAULTS, **(prefs or {}))
    return make(p.get("musicTracks"), p.get("musicLevel"), p.get("musicDuck"), p.get("musicFadeIn"), p.get("musicFadeOut"), project)


def from_prefs(prefs: Dict[str, Any], project: Optional[str | Path] = None) -> Optional[Dict[str, Any]]:
    """Music spec for Finish → MP4, or None when Background music is switched off (the default)."""
    p = dict(PREFS_DEFAULTS, **(prefs or {}))
    return settings_from_prefs(p, project) if p.get("music") else None


def cli_args(m: Optional[Dict[str, Any]], flag: str = "--music") -> List[str]:
    """Options for ``khordegir finish`` (flag ``--music``) or ``khordegir music`` (flag ``--track``) reproducing ``m``."""
    if not m:
        return []
    # a preset spec is reproduced by its name (it carries the loop crossfade, which has no flag of its own)
    a = [flag, m.get("preset") or ",".join(m["tracks"]), "--music-level" if flag == "--music" else "--level", f"{m['level']:g}",
         "--music-duck" if flag == "--music" else "--duck", f"{m['duck']:g}",
         "--music-fade-in" if flag == "--music" else "--fade-in", f"{m['fade_in']:g}",
         "--music-fade-out" if flag == "--music" else "--fade-out", f"{m['fade_out']:g}"]
    if m.get("project"):
        a += ["--music-project" if flag == "--music" else "--project", m["project"]]
    return a


def add_cli_args(parser: Any, prefix: str = "") -> None:
    """``prefix`` "music-" for ``finish`` (``--music-level`` …), "" for ``khordegir music``."""
    # defaults are None so a preset (--music sleep) can bring its own; make() falls back to the DEFAULT_* values
    parser.add_argument(f"--{prefix}level", type=float, default=None,
                        help=f"Music level in dB under the speech reference (default {DEFAULT_LEVEL:g}, preset 'sleep' -14; -22 quieter, -10 louder)")
    parser.add_argument(f"--{prefix}duck", type=float, default=None,
                        help=f"How many dB the music dips while you speak (default {DEFAULT_DUCK:g}, preset 'sleep' 0; 0 = no ducking)")
    parser.add_argument(f"--{prefix}fade-in", type=float, default=None, help=f"Fade-in seconds (default {DEFAULT_FADE_IN:g}, preset 'sleep' 5)")
    parser.add_argument(f"--{prefix}fade-out", type=float, default=None, help=f"Fade-out seconds at the end (default {DEFAULT_FADE_OUT:g}, preset 'sleep' 10)")
    parser.add_argument(f"--{prefix}project", default=None, help="Project folder (for project:<file> tracks in <project>/music/)")


# ---------------------------------------------------------------- mixing
def _playlist(entries: List[Dict[str, Any]], need: float, xfade: float = XFADE) -> List[Dict[str, Any]]:
    """Tracks in order, cycled until (with crossfades) they cover ``need`` seconds."""
    out: List[Dict[str, Any]] = []
    total = 0.0
    i = 0
    while total < need and i < 400:
        e = entries[i % len(entries)]
        out.append(e)
        total += e["dur"] - (xfade if out[:-1] else 0.0)
        i += 1
    return out


def filter_graph(n_music: int, dur: float, spec: Dict[str, Any], durations: List[float],
                 window: Optional[Tuple[float, float]] = None) -> str:
    """The ffmpeg graph: input 0 = the video (its audio = the voice), inputs 1..n = the music playlist.

    ``window`` (start, seconds): Export → Listen to the mix — input 0 is only that excerpt of the voice; the bed is built
    for the whole ``dur`` (fades at the video's start and end) and cut to the window, so the excerpt hears the music
    exactly where it lies in the finished video. Without it the graph is unchanged (bit-identical exports)."""
    parts = []
    for i in range(1, n_music + 1):
        parts.append(f"[{i}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                     f"loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,asetpts=PTS-STARTPTS[m{i}]")
    prev = "[m1]"
    for i in range(2, n_music + 1):
        xf = max(0.1, min(float(spec.get("xfade") or XFADE), durations[i - 2] / 3, durations[i - 1] / 3))
        parts.append(f"{prev}[m{i}]acrossfade=d={xf:.2f}:c1=tri:c2=tri[x{i}]")
        prev = f"[x{i}]"
    fi, fo = spec["fade_in"], min(spec["fade_out"], max(0.0, dur / 3))
    bed = f"{prev}atrim=0:{dur:.3f},asetpts=PTS-STARTPTS"
    if fi > 0:
        bed += f",afade=t=in:st=0:d={fi:.2f}"
    if fo > 0:
        bed += f",afade=t=out:st={max(0.0, dur - fo):.3f}:d={fo:.2f}"
    if window is not None:
        ws, wl = max(0.0, float(window[0])), max(0.1, float(window[1]))
        bed += f",atrim={ws:.3f}:{ws + wl:.3f},asetpts=PTS-STARTPTS"
    # fixed 1024-sample frames into the sidechain: the ducking no longer depends on how ffmpeg happened to chunk the
    # two inputs, so the same take always mixes to bit-identical audio (a resumed Finish == an uninterrupted one)
    # a voice normalised to another loudness than -16 LUFS (spec "voice_lufs"): the bed and the ducking threshold move
    # with it, so the music sits the same number of dB under the voice and still dips while you speak
    shift = round(float(spec.get("voice_lufs", SPEECH_REF)) - SPEECH_REF, 2)
    bed += f",volume={spec['level'] + shift:.1f}dB,asetnsamples=n=1024:p=0[bed]"
    parts.append(bed)
    parts.append("[0:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,asetnsamples=n=1024:p=0,asplit=2[voice][key]")
    if spec["duck"] > 0:
        # ratio sized so ~speech level (-16 LUFS, threshold ~-34 dBFS) pulls the bed down by about `duck` dB
        ratio = max(1.5, min(20.0, 18.0 / max(1.0, 18.0 - spec["duck"])))
        thr = min(1.0, max(0.001, 0.02 * 10 ** (shift / 20))) if shift else 0.02
        parts.append(f"[bed][key]sidechaincompress=threshold={thr:.6g}:ratio={ratio:.2f}:attack=25:release=450:knee=4:makeup=1[duckd]")
        music = "[duckd]"
    else:
        parts.append("[key]anullsink")
        music = "[bed]"
    # true-peak safety for the podcast ceiling (-1 dBTP): limit 4× oversampled at -1.5 dBFS (room for the AAC encode's
    # overshoot); latency=1 compensates the limiter's look-ahead — without it the whole mix landed 5 ms late (A/V sync)
    parts.append(f"[voice]{music}amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                 f"aresample=192000,alimiter=limit={TP_LIMIT:.4f}:attack=3:release=60:level=disabled:latency=1,aresample=48000[aout]")
    return ";".join(parts)


def credits_text(entries: List[Dict[str, Any]]) -> str:
    seen, lines = set(), []
    for e in entries:
        if e["id"] in seen:
            continue
        seen.add(e["id"])
        if e.get("license", "").startswith("CC BY"):
            lines += [f"\"{e['title']}\" by {e['artist']} — licensed under {e['license']}", e.get("page") or "",
                      "https://creativecommons.org/licenses/by/4.0/"]
            if e.get("changes"):
                lines.append(f"Changes: {e['changes']}")
            lines.append("")
        elif e.get("license", "").startswith("CC0"):
            # public domain: no credit required — a courtesy line keeps the description honest about the source
            lines += [f"\"{e['title']}\" by {e['artist']} — public domain (CC0 1.0), credit not required", e.get("page") or "", ""]
        elif e.get("license", "").lower().startswith("public domain"):
            # public-domain composition and recording (e.g. Musopen): no credit required, courtesy line only
            lines += [f"\"{e['title']}\" performed by {e['artist']} — public domain recording, credit not required", e.get("page") or "", ""]
        elif e.get("source") != "bundled":
            lines += [f"Music: {e['title']} (your own file — add its credit/licence here if it needs one)", ""]
    return ("Music\n" + "\n".join(l for l in lines if l is not None)).rstrip() + "\n" if lines else ""


MP4_VIDEO_CODECS = {"h264", "hevc", "av1", "vp9", "mpeg4", "mjpeg", "prores"}  # codecs the picture can be copied into .mp4/.mov with


def _video_codec(path: Path) -> str:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return ""
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name", "-of", "default=nw=1:nk=1", str(path)],
                       capture_output=True, text=True)
    return _first_value(r.stdout)


def _first_value(out: str) -> str:
    """First value of an ffprobe answer, without the stray separators some ffprobe builds add (``h264,``)."""
    for line in (out or "").splitlines():
        v = line.strip().strip(",|;").split(",")[0].strip()
        if v:
            return v.lower()
    return ""


def default_out(video: Path, vcodec: str = "") -> Path:
    if vcodec and vcodec not in MP4_VIDEO_CODECS:  # e.g. a raw VP8 browser take: keep WebM so the picture can still be copied
        return video.with_name(video.stem + "-music.webm")
    return video.with_name(video.stem + "-music" + (video.suffix if video.suffix.lower() in (".mp4", ".mov", ".mkv", ".m4a") else ".mp4"))


def mix(video: str | Path, out: Optional[str | Path], spec: Dict[str, Any], log=None, progress=None) -> Dict[str, Any]:
    """Lay the music of ``spec`` under ``video``'s voice -> ``out`` (picture copied). Returns a report."""
    src = Path(video).resolve()
    if not src.is_file():
        raise FileNotFoundError(src)
    if not _has_stream(src, "a"):
        raise ValueError(f"{src.name} has no audio track to put music under")
    has_v = _has_stream(src, "v")
    vcodec = _video_codec(src) if has_v else ""
    dst = Path(out) if out else default_out(src, vcodec)
    if has_v and vcodec and vcodec not in MP4_VIDEO_CODECS and dst.suffix.lower() in (".mp4", ".mov", ".m4a"):
        raise ValueError(f"{src.name}: its {vcodec} picture cannot be copied into {dst.suffix} — finish it to MP4 first, or write .webm/.mkv")
    project = spec.get("project")
    entries = []
    for t in spec["tracks"]:
        e = dict(resolve(t, project))
        e["dur"] = duration(e["path"])
        entries.append(e)
    dur = duration(src)
    plan = _playlist(entries, dur + 0.5, float(spec.get("xfade") or XFADE))
    durs = [e["dur"] for e in plan]
    tmp = dst if dst != src else dst.with_name(dst.stem + ".music-tmp" + dst.suffix)
    args = [_ffmpeg(), "-y", "-i", str(src)]
    for e in plan:
        args += ["-i", e["path"]]
    args += ["-filter_complex", filter_graph(len(plan), dur, spec, durs)]
    if has_v:
        args += ["-map", "0:v:0", "-c:v", "copy"]
    acodec = "libopus" if tmp.suffix.lower() in (".webm", ".ogg", ".opus") else "aac"  # WebM takes no AAC
    args += ["-map", "[aout]", "-c:a", acodec, "-b:a", "192k", "-ar", "48000"]
    if tmp.suffix.lower() in (".mp4", ".mov", ".m4a"):
        args += ["-movflags", "+faststart"]
    args += ["-t", f"{dur:.3f}", str(tmp)]
    if log:
        log(f"music: {' → '.join(e['title'] for e in entries)} · {spec['level']:g} dB · ducking {spec['duck']:g} dB · {dur:.0f}s")
    if progress is not None:
        from .steps import run_ffmpeg
        try:
            run_ffmpeg(args, duration=dur, progress=progress)
        except subprocess.CalledProcessError as e:
            raise RuntimeError("ffmpeg music mix failed:\n" + (e.stderr or "")[-1500:]) from None
    else:
        r = subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if r.returncode != 0:
            raise RuntimeError("ffmpeg music mix failed:\n" + (r.stderr or "")[-1500:])
    if tmp != dst:
        tmp.replace(dst)
    credits = credits_text(entries)
    cfile = None
    if credits:
        cfile = dst.with_name(dst.stem + ".music-credits.txt")
        cfile.write_text(credits, encoding="utf-8")
    return {"out": str(dst), "tracks": [e["id"] for e in entries], "level": spec["level"], "duck": spec["duck"],
            "credits": str(cfile) if cfile else None, "credits_text": credits}
