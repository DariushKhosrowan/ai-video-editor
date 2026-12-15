"""Sound check before recording: ~5 s of silence (room tone) + ~10 s of normal speech → plain advice.

    python3 -m khordegir sound-check recordings/soundcheck.wav            # analyse a recording (first 5 s = silence)
    python3 -m khordegir sound-check --record                             # Linux: record 5 s silence + 10 s speech now
    Studio → Record → Sound check…                                        # the same in the browser (POST /live/soundcheck)

What it measures (the speech part and the silent part separately, on the channel the recording will use):

    noise floor   RMS of the silence (dBFS)                 → "noisy room" (SNR < 35 dB warns, < 25 dB is bad)
    peak/headroom loudest sample of the speech (dBFS)        → "raise gain" / "lower gain" (podcast target: peaks -12…-6 dBFS)
    clipping      runs of ≥ 4 samples flat at the top        → "you're clipping, lower gain"
    SNR           speech level (95th pct of 20 ms frames) over the noise floor → "move the mic closer"
    hum           50/60 Hz over 40/70 Hz in the pauses       → ground loop / charger advice   (voice_enhance.analyze)
    room echo     RT60 estimate from the word endings       → "echoey room"                   (voice_enhance.analyze)
    loudness      integrated LUFS of the speech             → shown (the voice chain normalises it to -16 LUFS)
    channels      a stereo input with the mic on one side   → "Mic channel: Left/Right"

The silent part is saved as the room tone (``room-tone.wav`` + ``room-tone-<stamp>.wav`` next to the takes); without
AI installed, Podcast voice uses it as the noise profile of the FFT denoiser (``voice_enhance.noise_profile``).
Only the standard library and ffmpeg are needed.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import time
from array import array
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SR = 48000
FRAME = 960  # 20 ms
SILENCE_S = 5.0
SPEECH_S = 10.0
TARGET_PEAK = (-12.0, -6.0)  # podcast recording level: loudest words here, room left for a laugh
LAV_TIP = "a lav sits about 15 cm (one hand) below the chin, centred, capsule pointing up at your mouth"
CHANNELS = ("auto", "left", "right")
ROOM_TONE = "room-tone.wav"


# ================================================================================================ helpers
def _ffmpeg() -> str:
    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("ffmpeg not found — install it (Linux: sudo apt install ffmpeg) and try again")
    return ff


def _db(x: float) -> float:
    return 20 * math.log10(x) if x > 1e-10 else -200.0


def _pdb(p: float) -> float:
    return 10 * math.log10(p) if p > 1e-20 else -200.0


def _pct(xs: Sequence[float], q: float) -> float:
    if not xs:
        return -120.0
    s = sorted(xs)
    return s[min(len(s) - 1, max(0, int(round(q / 100 * (len(s) - 1)))))]


def channels_of(path: str | Path) -> int:
    ffprobe = shutil.which("ffprobe") or "ffprobe"
    r = subprocess.run([ffprobe, "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return max(1, int((r.stdout or "1").strip().split()[0]))
    except (ValueError, IndexError):
        return 1


def decode(path: str | Path, channels: int) -> List[array]:
    """The first audio stream as 48 kHz float, one array per channel (≤ 2)."""
    ch = 2 if channels >= 2 else 1
    r = subprocess.run([_ffmpeg(), "-v", "error", "-i", str(path), "-map", "0:a:0", "-f", "f32le", "-acodec", "pcm_f32le",
                        "-ac", str(ch), "-ar", str(SR), "-"], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg could not read {Path(path).name}: {r.stderr.decode(errors='replace')[-400:]}")
    data = array("f")
    data.frombytes(r.stdout[: len(r.stdout) // 4 * 4])
    if sys.byteorder != "little":
        data.byteswap()
    if ch == 1:
        return [data]
    return [data[0::2], data[1::2]]


def frames(x: Sequence[float]) -> Tuple[List[float], List[float]]:
    """RMS and peak (dBFS) of every 20 ms frame."""
    rms, pk = [], []
    for i in range(0, len(x) - FRAME + 1, FRAME):
        seg = x[i:i + FRAME]
        s = 0.0
        m = 0.0
        for v in seg:
            s += v * v
            a = -v if v < 0 else v
            if a > m:
                m = a
        rms.append(_pdb(s / FRAME))
        pk.append(_db(m))
    return rms, pk


def clip_runs(x: Sequence[float], min_run: int = 4) -> Tuple[int, float]:
    """(clipped runs, ceiling dBFS): runs of ≥ ``min_run`` samples flat at the signal's top (|x| within half a 16-bit
    step of the maximum) — a clip flattens the wave at whatever level the converter or receiver ran out, not only at
    exactly 0 dBFS. A voice (≥ 80 Hz) never has 4 samples that flat at 48 kHz on its own. Below -6 dBFS: no clipping."""
    top = 0.0
    for v in x:
        a = -v if v < 0 else v
        if a > top:
            top = a
    if top < 0.5:
        return 0, _db(top)
    tol = 1.6e-5 + top * 1e-5
    runs, cur = 0, 0
    for v in x:
        a = -v if v < 0 else v
        if a >= top - tol:
            cur += 1
            if cur == min_run:
                runs += 1
        else:
            cur = 0
    return runs, round(_db(top), 2)


def mono_of(chans: List[array], channel: str) -> array:
    if len(chans) == 1 or channel == "left":
        return chans[0]
    if channel == "right":
        return chans[1]
    a, b = chans
    return array("f", ((u + v) * 0.5 for u, v in zip(a, b)))  # what a browser / Pulse mono downmix gives


def write_wav(path: Path, x: Sequence[float]) -> None:
    """48 kHz mono 24-bit WAV via ffmpeg (float in, so nothing is lost before the conversion)."""
    raw = array("f", x)
    if sys.byteorder != "little":
        raw.byteswap()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(".tmp-" + path.name)
    r = subprocess.run([_ffmpeg(), "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s24le", str(tmp)],
                       input=raw.tobytes(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace")[-300:])
    tmp.replace(path)


# ================================================================================================ analysis
def measure(chans: List[array], silence_s: float = SILENCE_S, channel: str = "auto") -> Dict[str, Any]:
    """Numbers of a sound check (pure: unit-tested on synthetic signals). ``chans``: 48 kHz float per channel."""
    channel = channel if channel in CHANNELS else "auto"
    n = len(chans[0])
    cut = int(min(max(1.0, silence_s), n / SR) * SR)
    # channel balance in the speech part: a stereo interface with the mic on one side shows ≥ 15 dB between sides
    side_db: List[float] = []
    for c in chans:
        sp = c[cut:] if n - cut >= SR else c
        side_db.append(round(_pdb(sum(v * v for v in sp) / max(1, len(sp))), 1))
    one_side = ""
    if len(chans) == 2 and abs(side_db[0] - side_db[1]) >= 15:
        one_side = "left" if side_db[0] > side_db[1] else "right"
    x = mono_of(chans, channel)
    rms, pk = frames(x)
    f_cut = cut // FRAME
    lead = 20  # skip 0.4 s: the click of starting, the chair, the breath before
    room = rms[lead:max(lead + 1, f_cut - 5)] if f_cut - 5 > lead else rms[:f_cut]
    room = [v for v in room if v > -190] or [-120.0]
    speech = rms[f_cut:]
    noise = _pdb(sum(10 ** (v / 10) for v in room) / len(room))
    live = [v for v in speech if v > -190]
    speech_level = _pct(live, 95) if live else -120.0
    active = [v for v in speech if v >= max(noise + 10, speech_level - 20)]
    spoken_s = len(active) * FRAME / SR
    sp_x = x[cut:]
    peak = max((-v if v < 0 else v) for v in sp_x) if len(sp_x) else 0.0
    runs, ceiling = clip_runs(sp_x)
    room_peak = max(pk[lead:f_cut - 5]) if f_cut - 5 > lead else -120.0
    # did the silent part hold speech or a bump? (loudest silent frame within 12 dB of the speech)
    noisy_silence = bool(room and max(room) >= speech_level - 12 and spoken_s >= 1)
    return {"channel": channel, "channels": len(chans), "side_db": side_db, "one_side": one_side,
            "duration": round(n / SR, 2), "silence_s": round(cut / SR, 2),
            "noise_floor": round(noise, 1), "room_peak": round(room_peak, 1), "speech_level": round(speech_level, 1),
            "snr": round(max(0.0, speech_level - noise), 1), "peak": round(_db(peak), 1), "headroom": round(-_db(peak), 1),
            "clip_runs": runs, "ceiling": ceiling, "spoken_s": round(spoken_s, 1), "noisy_silence": noisy_silence}


def nf_ok(m: Dict[str, Any]) -> bool:
    return m.get("noise_floor", -120.0) > -70


def advise(m: Dict[str, Any], extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Checks with a status (ok / warn / bad) and plain advice, worst first, plus a one-line verdict (pure)."""
    e = extra or {}
    checks: List[Dict[str, Any]] = []

    def add(cid: str, status: str, label: str, value: str, advice: str) -> None:
        checks.append({"id": cid, "status": status, "label": label, "value": value, "advice": advice})

    pk, snr, nf = m["peak"], m["snr"], m["noise_floor"]
    heard = m["spoken_s"] >= 1.5 and m["speech_level"] > -60 and snr >= 6
    if not heard:
        add("signal", "bad", "Voice", f"peak {pk:.0f} dBFS",
            "We could not hear you speak. Check the mic is switched on and not muted, the receiver is paired, and the right "
            "microphone is picked (Preferences → Recording → Microphone) — then run the sound check again and talk normally for 10 s.")
    else:
        if m["clip_runs"] > 0 or pk >= -0.5:
            add("level", "bad", "Level", f"peak {pk:.1f} dBFS · clipped {m['clip_runs']}×",
                "You're clipping — lower the gain (input volume) until your loudest words peak around -6 dBFS. "
                f"Too close? {LAV_TIP[0].upper() + LAV_TIP[1:]}.")
        elif pk > -3:
            add("level", "warn", "Level", f"peak {pk:.1f} dBFS",
                "Very hot — lower the gain a little. Aim for peaks between -12 and -6 dBFS so a laugh or a loud word never clips.")
        elif pk > TARGET_PEAK[1]:
            add("level", "ok", "Level", f"peak {pk:.1f} dBFS", "A little hot but safe; -12 to -6 dBFS is the sweet spot.")
        elif pk >= TARGET_PEAK[0]:
            add("level", "ok", "Level", f"peak {pk:.1f} dBFS", "Recording level is right (peaks -12 to -6 dBFS).")
        elif pk >= -20:
            add("level", "ok", "Level", f"peak {pk:.1f} dBFS", "Slightly low but fine — raise the gain a little if you can (target peaks -12 to -6 dBFS).")
        else:
            closer = snr < 30
            what = ("Move the mic closer — " + LAV_TIP + " — then raise the gain" if closer else "Raise the gain (input volume)")
            add("level", "bad" if pk < -30 else "warn", "Level", f"peak {pk:.1f} dBFS",
                f"Too quiet. {what} until your loudest words peak around -12 to -6 dBFS.")
        if snr >= 45:
            add("noise", "ok", "Background noise", f"SNR {snr:.0f} dB · floor {nf:.0f} dBFS", "Quiet room.")
        elif snr >= 35:
            add("noise", "ok", "Background noise", f"SNR {snr:.0f} dB · floor {nf:.0f} dBFS",
                "Some room noise — fine: Podcast voice removes it (its room tone is saved for the denoiser).")
        else:
            add("noise", "bad" if snr < 25 else "warn", "Background noise", f"SNR {snr:.0f} dB · floor {nf:.0f} dBFS",
                "Noisy room: switch off fans / air conditioning, close the window, move away from the computer"
                + (" and move the mic closer (" + LAV_TIP + ")" if pk < TARGET_PEAK[0] else "") + ". Podcast voice cleans the rest.")
        if m.get("noisy_silence"):
            add("silence", "warn", "Silence part", "not silent",
                "The first 5 s were not quiet (talking, a bump or a click) — the room tone was still saved, but run the check again and keep still while it records the silence.")
    # hum: a clear 50/60 Hz peak (≥ 10 dB over its neighbours) in a floor you could hear (> -70 dBFS); a peak in a
    # -80 dBFS floor is inaudible and a pink room floor alone can show ~9 dB there
    if e.get("hum_hz") and (e.get("hum_db") or 0) >= 10 and nf_ok(m):
        add("hum", "warn", "Hum", f"{e['hum_hz']} Hz · {e.get('hum_db', 0):.0f} dB",
            f"Mains hum at {e['hum_hz']} Hz — usually a ground loop or a power brick: unplug the laptop charger while recording, try another USB port "
            "(not a hub), keep the receiver away from power supplies. Podcast voice notches what is left.")
    rt = e.get("rt60") or 0.0
    if heard and rt:
        if rt >= 0.55:
            add("echo", "warn", "Room echo", f"RT60 ≈ {rt:.2f} s",
                "Echoey room — record in a smaller room with soft furnishings (curtains, sofa, rug, a bookshelf), not facing a bare wall. "
                "The lav close to your mouth already helps; Podcast voice reduces the rest.")
        else:
            add("echo", "ok", "Room echo", f"RT60 ≈ {rt:.2f} s", "Dry enough." if rt < 0.3 else "A little room sound — Podcast voice reduces it.")
    if m.get("one_side"):
        side = m["one_side"]
        if m["channel"] == "auto":
            add("channel", "warn", "Mic channel", f"only on the {side} ({m['side_db'][0]:.0f} / {m['side_db'][1]:.0f} dB)",
                f"Your mic arrives on the {side} channel only. Set Preferences → Recording → Mic channel → {side.title()}: "
                "6 dB more level and no noise from the empty side.")
        elif m["channel"] != side:
            add("channel", "bad", "Mic channel", f"set to {m['channel']}, mic on the {side}",
                f"Mic channel is set to {m['channel'].title()} but your mic is on the {side} — set it to {side.title()} (or Auto).")
    if heard and e.get("lufs") is not None and e["lufs"] > -70:
        add("loudness", "ok", "Loudness", f"{e['lufs']:.0f} LUFS (raw)", "Podcast voice brings the finished video to -16 LUFS, true peak ≤ -1 dBTP.")
    order = {"bad": 0, "warn": 1, "ok": 2}
    cause = {"signal": 0, "channel": 1, "level": 2, "hum": 3, "noise": 4, "silence": 5, "echo": 6, "loudness": 7}  # root causes first
    checks.sort(key=lambda c: (order[c["status"]], cause.get(c["id"], 9)))
    worst = checks[0]["status"] if checks else "ok"
    fix = [c for c in checks if c["status"] != "ok"]
    verdict = ("Sounds good — you're ready to record." if worst == "ok"
               else ("Fix this first: " if worst == "bad" else "Almost there: ") + fix[0]["advice"].split(" — ")[0].split(". ")[0] + ".")
    return {"status": worst, "verdict": verdict, "checks": checks}


def analyze(path: str | Path, silence_s: float = SILENCE_S, channel: str = "auto", room_tone: Optional[str | Path] = None) -> Dict[str, Any]:
    """Sound check of a recording whose first ``silence_s`` seconds are silence: numbers + advice. Writes the silent
    part to ``room_tone`` (48 kHz mono 24-bit WAV) when given."""
    from . import voice_enhance as ve
    src = Path(path).resolve()
    chans = decode(src, channels_of(src))
    if len(chans[0]) < SR * (silence_s + 1):
        raise ValueError(f"the sound check is too short ({len(chans[0]) / SR:.1f} s): {silence_s:g} s of silence + ~10 s of speech")
    m = measure(chans, silence_s, channel)
    x = mono_of(chans, m["channel"])
    extra: Dict[str, Any] = {}
    tmpwav = src.with_name(".sc-mono-" + src.stem + ".wav")
    try:
        write_wav(tmpwav, x)
        a = ve.analyze(tmpwav)  # hum (in the pauses), RT60, loudness, tone — the same analysis Podcast voice plans from
        extra = {k: a.get(k) for k in ("hum_hz", "hum_db", "rt60", "lufs", "lra", "true_peak", "clip_pct", "tone", "tilt")}
    except (RuntimeError, ValueError) as e:
        extra = {"error": str(e)[:200]}
    finally:
        tmpwav.unlink(missing_ok=True)
    rep = {"file": str(src), **m, **{k: v for k, v in extra.items() if k not in m}}
    rep.update(advise(m, extra))
    if room_tone:
        lead, end = int(0.4 * SR), int(max(0.5, m["silence_s"] - 0.1) * SR)
        if end - lead >= int(0.5 * SR):
            out = Path(room_tone)
            write_wav(out, x[lead:end])
            rep["room_tone"] = str(out)
    return rep


def save_room_tone(folder: Path, rep: Dict[str, Any]) -> Dict[str, Any]:
    """Copy the analysed room tone to ``room-tone-<stamp>.wav`` + ``room-tone.wav`` in the takes folder."""
    src = Path(rep.get("room_tone") or "")
    if not src.is_file():
        return rep
    folder.mkdir(parents=True, exist_ok=True)
    stamped = folder / f"room-tone-{time.strftime('%Y%m%d-%H%M%S')}.wav"
    shutil.copyfile(src, stamped)
    shutil.copyfile(src, folder / ROOM_TONE)
    return dict(rep, room_tone=str(stamped), room_tone_name=stamped.name)


def record(out: Path, seconds: float = SILENCE_S + SPEECH_S, device: str = "default", say=print) -> Path:
    """Record a sound check from the microphone with ffmpeg (Linux: PipeWire / PulseAudio), 48 kHz, raw."""
    if not sys.platform.startswith("linux"):
        raise RuntimeError("--record works on Linux (PipeWire / PulseAudio); on Windows / macOS use Studio → Record → Sound check")
    say(f"Sound check: stay silent for {SILENCE_S:g} s (room tone), then talk normally until it stops ({seconds:g} s in all)…")
    r = subprocess.run([_ffmpeg(), "-v", "error", "-y", "-c:a", "pcm_s24le", "-f", "pulse", "-sample_rate", str(SR), "-channels", "2",
                        "-i", device, "-t", f"{seconds:g}", "-c:a", "pcm_s24le", str(out)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("could not record from the microphone: " + r.stderr.strip()[-300:])
    return out


def format_report(rep: Dict[str, Any]) -> List[str]:
    icon = {"ok": "✓", "warn": "!", "bad": "✗"}
    lines = [rep["verdict"]]
    for c in rep["checks"]:
        lines.append(f"  {icon[c['status']]} {c['label']}: {c['value']} — {c['advice']}")
    if rep.get("room_tone"):
        lines.append(f"  room tone saved: {rep['room_tone']} (noise profile for Podcast voice)")
    return lines


def main_cli(args: Any) -> int:
    say = lambda m: print(m, flush=True)  # noqa: E731
    src = Path(args.input) if args.input else None
    if args.record:
        src = Path(args.input or "soundcheck.wav")
        record(src, device=args.device, say=say)
    if not src:
        print("sound-check: give a recording (first 5 s silent) or --record")
        return 2
    rt = None if str(args.room_tone or "").lower() in ("off", "none", "no") else (args.room_tone or str(src.with_name(ROOM_TONE)))
    rep = analyze(src, args.silence, args.channel, rt)
    for line in format_report(rep):
        say(line)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False))
    return 0 if rep["status"] != "bad" else 1
