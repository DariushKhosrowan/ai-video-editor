"""External voice round-trip (Adobe Podcast Enhance …): extract-voice, the enhanced file back through the studio
(upload, check, Export…), and `finish --voice-file` (aligned, trimmed, normalised, no built-in clean-up)."""
import json
import shutil
import subprocess
import threading
import urllib.request
from pathlib import Path

import pytest

from khordegir import voice_file as vf
from khordegir.live import LiveApp

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
OTHER = ROOT / "videos" / "who-really-invented-christmas"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")


def _ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def _take(path: Path, secs: int = 12) -> Path:
    """A take with speech-like bursts (4 s talk / 1.5 s pause), so loudness envelopes have a shape to line up."""
    _ff("-f", "lavfi", "-i", f"testsrc=s=320x180:r=30:d={secs}", "-f", "lavfi", "-i",
        f"anoisesrc=d={secs}:c=pink:a=0.4,highpass=f=150,lowpass=f=3500,volume='if(lt(mod(t,2.7),1.6),1,0.02)':eval=frame",
        "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-ar", "48000", "-shortest", str(path))
    return path


def _codec_info(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,sample_rate,bits_per_sample,channels",
                        "-of", "json", str(path)], capture_output=True, text=True)
    return json.loads(r.stdout)["streams"]


def test_find_offset_on_shifted_envelopes():
    base = [abs(((i * 37) % 101) - 50) + (60 if (i // 40) % 3 == 0 else 0) for i in range(3000)]
    later = [0.0] * 30 + base  # 0.3 s extra lead-in
    lag, score = vf.find_offset(base, later)
    assert lag == pytest.approx(0.3, abs=0.011) and score > 0.8
    lag, _ = vf.find_offset(base, base[20:])  # first 0.2 s missing
    assert lag == pytest.approx(-0.2, abs=0.011)
    assert vf.find_offset([1.0] * 10, [1.0] * 10) == (0.0, 0.0)


def test_names_and_lufs_parsing(tmp_path):
    take = tmp_path / "take-1.webm"
    assert vf.export_name(take).name == "take-1-voice-for-enhance.wav"
    assert vf.enhanced_name(take, ".MP3").name == "take-1-voice-enhanced.mp3"
    assert vf.export_name(tmp_path / "s1.session.json").name == "s1-voice-for-enhance.wav"
    assert vf.parse_lufs("off") is None and vf.parse_lufs("-14") == -14.0 and vf.parse_lufs(None) == -16.0
    with pytest.raises(ValueError):
        vf.parse_lufs("3")


@needs_ff
def test_extract_and_finish_with_voice_file(tmp_path):
    take = _take(tmp_path / "take.mp4")
    res = vf.extract(take, bits=24)
    wav = Path(res["out"])
    assert wav.name == "take-voice-for-enhance.wav" and res["url"] == "https://podcast.adobe.com/enhance"
    a = [s for s in _codec_info(wav) if s["codec_type"] == "audio"][0]
    assert a["codec_name"] == "pcm_s24le" and a["sample_rate"] == "48000" and abs(res["duration"] - 12) < 0.2
    mono = vf.extract(take, tmp_path / "m.wav", bits=16, mono=True)
    a = [s for s in _codec_info(mono["out"]) if s["codec_type"] == "audio"][0]
    assert a["codec_name"] == "pcm_s16le" and a["channels"] == 1

    # "Adobe's" result: 0.35 s of extra lead-in, quieter, as MP3
    enhanced = tmp_path / "take-voice-enhanced.mp3"
    _ff("-i", str(wav), "-af", "adelay=350:all=1,volume=-9dB", "-c:a", "libmp3lame", "-b:a", "192k", str(enhanced))
    chk = vf.check(take, enhanced)
    assert chk["aligned"] and chk["offset"] == pytest.approx(0.35, abs=0.04) and abs(chk["diff"]) < 0.2 and not chk["warning"]

    from khordegir.finish import finish
    from khordegir.voice_enhance import measure
    out = finish(str(take), out=str(tmp_path / "final.mp4"), voice_file=str(enhanced), voice_file_lufs=-16.0,
                 voice={"preset": "podcast"})  # the built-in clean-up is skipped when a voice file is given
    assert out["voice_file"]["aligned"] and "voice" not in out
    st = _codec_info(out["out"])
    assert {s["codec_type"] for s in st} == {"video", "audio"}
    assert abs(vf.duration(out["out"]) - 12) < 0.25
    assert abs(measure(out["out"])["lufs"] - -16) < 1.0
    # loudness kept as delivered
    keep = finish(str(take), out=str(tmp_path / "keep.mp4"), voice_file=str(enhanced), voice_file_lufs=None)
    assert measure(keep["out"])["lufs"] < -19

    # a file much shorter than the take: warned, end padded with silence
    short = tmp_path / "short.wav"
    _ff("-i", str(wav), "-t", "9", str(short))
    assert "shorter" in vf.check(take, short)["warning"]


@needs_deck
@needs_ff
def test_studio_round_trip_only_for_the_current_project(tmp_path):
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "studio-prefs.json"))
    app = LiveApp(proj)
    folder = app.recorder.folder
    folder.mkdir(parents=True, exist_ok=True)
    take = _take(folder / "t.mp4", 8)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    def post(path, data, ctype="application/json"):
        req = urllib.request.Request(base + path, data=data if isinstance(data, bytes) else json.dumps(data).encode(),
                                     headers={"Content-Type": ctype}, method="POST")
        try:
            return json.loads(_NOPROXY.open(req, timeout=60).read())
        except urllib.error.HTTPError as e:
            return json.loads(e.read())
    try:
        r = post("/live/voice/extract", {"recording": "t.mp4", "bits": 16})
        assert r["ok"] and r["outName"] == "t-voice-for-enhance.wav"
        import time
        for _ in range(120):
            j = json.loads(_NOPROXY.open(base + "/live/run/" + r["job"], timeout=10).read())
            if j["status"] != "running":
                break
            time.sleep(0.25)
        assert j["status"] == "done", j["output"]
        info = json.loads(_NOPROXY.open(base + "/live/voice/file?recording=t.mp4", timeout=10).read())
        assert info["exported"] == "t-voice-for-enhance.wav" and info["enhanced"] == ""
        enhanced = (folder / "t-voice-for-enhance.wav").read_bytes()
        up = post("/live/voice/upload?recording=t.mp4&name=adobe%20result.wav", enhanced, "application/octet-stream")
        assert up["ok"] and up["enhanced"] == "t-voice-enhanced.wav" and abs(up["check"]["diff"]) < 0.1
        assert not post("/live/voice/upload?recording=t.mp4&name=x.exe", b"MZ", "application/octet-stream")["ok"]
        # Export… with the enhanced file: --voice-file, no built-in --voice
        chains = []
        app.jobs.start_chain = lambda steps, cwd, extra=None: chains.append(steps) or "j"
        app.save_prefs({"voice": True})
        res = app.export({"recording": "t.mp4", "voiceFile": True, "voiceFileLufs": "off"})
        a = chains[-1][0]["args"]
        assert a[a.index("--voice-file") + 1] == str(folder / "t-voice-enhanced.wav") and a[a.index("--voice-file-lufs") + 1] == "off"
        assert "--voice" not in a and res["voiceFile"] == "t-voice-enhanced.wav"
        a = (app.export({"recording": "t.mp4", "voiceFile": True}) and chains[-1][0]["args"])
        assert a[a.index("--voice-file-lufs") + 1] == "-16"
        a = (app.export({"recording": "t.mp4"}) and chains[-1][0]["args"])
        assert "--voice-file" not in a and "--voice" in a
        (folder / "u.mp4").write_bytes(b"x")
        with pytest.raises(ValueError, match="no enhanced voice"):
            app.export({"recording": "u.mp4", "voiceFile": True})
        # another project's take in a shared folder: refused everywhere
        (folder / "b.mp4").write_bytes(b"x")
        (folder / "b.beats.json").write_text(json.dumps({"project": str(OTHER.resolve())}))
        assert not post("/live/voice/extract", {"recording": "b.mp4"})["ok"]
        assert not post("/live/voice/upload?recording=b.mp4&name=v.wav", enhanced[:1000], "application/octet-stream")["ok"]
        with pytest.raises(ValueError):
            app.voice_info("../../etc/passwd")
    finally:
        srv.shutdown()


def test_extract_flac_is_lossless_and_smaller(tmp_path):
    """FLAC (and mono) shrink the upload without changing a single sample; MP3 is the tiny lossy option."""
    import shutil, subprocess
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg missing")
    take = tmp_path / "take-x.webm"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=6",
                    "-f", "lavfi", "-i", "anoisesrc=d=6:a=0.05", "-filter_complex", "[0][1]amix=2,aformat=channel_layouts=stereo",
                    "-c:a", "libopus", str(take)], check=True)
    wav = vf.extract(take, bits=24, fmt="wav")
    flac = vf.extract(take, bits=24, fmt="flac")
    mono = vf.extract(take, bits=24, fmt="flac", mono=True, out=tmp_path / "m.flac")
    mp3 = vf.extract(take, fmt="mp3", bitrate=320, mono=True)
    assert flac["out"].endswith("take-x-voice-for-enhance.flac") and mp3["out"].endswith(".mp3")
    assert flac["bytes"] < wav["bytes"] and mono["bytes"] < flac["bytes"] and mp3["bytes"] < mono["bytes"]
    pcm = lambda f: subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-f", "s32le", "-c:a", "pcm_s32le", "pipe:1"],
                                   capture_output=True, check=True).stdout
    assert pcm(wav["out"]) == pcm(flac["out"])  # bit-identical: no quality lost
    assert vf.find_export(take).suffix in (".flac", ".mp3", ".wav")
    assert abs(flac["duration"] - wav["duration"]) < 0.05
