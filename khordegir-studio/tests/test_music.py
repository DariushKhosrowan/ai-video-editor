"""Background music: library, prefs → CLI args, and the ducked mix under the voice (picture copied)."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from khordegir import music as mu  # noqa: E402

needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")


def test_bundled_library_has_files_and_credits():
    lib = mu.bundled()
    ids = [t["id"] for t in lib]
    assert {"strain", "dark-secret", "reaching-far", "forged-in-sorrow", "nexus", "moon"} <= set(ids)
    for t in lib:
        assert Path(t["path"]).is_file() and t["license"] in ("CC BY 4.0", "CC0 1.0", "Public domain") and t["page"].startswith("https://")
    txt = mu.credits_text([dict(t) for t in lib[:2]])
    assert "licensed under CC BY 4.0" in txt and "creativecommons.org/licenses/by/4.0" in txt


def test_project_tracks_and_resolve(tmp_path):
    (tmp_path / "music").mkdir()
    (tmp_path / "music" / "my bed.mp3").write_bytes(b"x")
    (tmp_path / "music" / "notes.txt").write_text("no")
    ids = [t["id"] for t in mu.library(tmp_path)]
    assert "project:my bed.mp3" in ids and "project:notes.txt" not in ids
    assert mu.resolve("project:my bed.mp3", tmp_path)["source"] == "project"
    with pytest.raises(ValueError):
        mu.resolve("nope-not-a-track", tmp_path)


def test_spec_prefs_and_cli_args():
    assert mu.from_prefs({}) is None  # off by default
    assert mu.make("off") is None and mu.make("") is None
    m = mu.from_prefs({"music": True, "musicTracks": "strain, dark-secret", "musicLevel": -99, "musicDuck": 6})
    assert m["tracks"] == ["strain", "dark-secret"] and m["level"] == mu.LEVEL_RANGE[0] and m["duck"] == 6
    a = mu.cli_args(m, "--music")
    assert a[:2] == ["--music", "strain,dark-secret"] and "--music-duck" in a
    assert mu.cli_args(m, "--track")[:2] == ["--track", "strain,dark-secret"] and "--duck" in mu.cli_args(m, "--track")


def test_playlist_loops_until_long_enough():
    es = [{"id": "a", "dur": 60.0}, {"id": "b", "dur": 30.0}]
    pl = mu._playlist(es, 200)
    assert [e["id"] for e in pl[:4]] == ["a", "b", "a", "b"]
    assert sum(e["dur"] for e in pl) - mu.XFADE * (len(pl) - 1) >= 200


def test_finish_and_live_wire_music():
    fin = (ROOT / "khordegir" / "finish.py").read_text(encoding="utf-8")
    assert "music: Optional[Dict[str, Any]] = None" in fin and "_music.mix(ctx.output(base, \"out\"), ctx.out(\"out\")" in fin  # its own resumable step
    live = (ROOT / "khordegir" / "live.py").read_text(encoding="utf-8")
    assert '"music": ["music", "{r}"]' in live and "music_lib.from_prefs" in live and "/live/music/upload" in live
    feats = json.loads((ROOT / "khordegir" / "live_ui" / "studio-features.json").read_text(encoding="utf-8"))["features"]
    assert any(f["id"] == "background_music" for f in feats)


def _rms_db(x):
    import numpy as np
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


@needs_ff
def test_mix_ducks_under_voice_and_copies_picture(tmp_path):
    np = pytest.importorskip("numpy")
    voice = tmp_path / "voice.wav"
    vid = tmp_path / "take.mp4"
    # speech-like bursts: 4 s talking, 1.5 s pause
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    "anoisesrc=d=40:c=pink:a=0.5,highpass=f=150,lowpass=f=3500,volume='if(lt(mod(t,5.5),4),1,0)':eval=frame",
                    "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "48000", str(voice)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=40", "-i", str(voice),
                    "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", str(vid)], check=True)
    spec = mu.make("strain")
    res = mu.mix(vid, None, spec)
    out = Path(res["out"])
    assert out.name == "take-music.mp4" and out.is_file()
    assert abs(mu.duration(out) - mu.duration(vid)) < 0.2
    assert Path(res["credits"]).read_text(encoding="utf-8").count("Strain") == 1
    codecs = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(out)],
                            capture_output=True, text=True).stdout.split()
    assert codecs[:2] == ["h264", "aac"]
    # the bed alone (same graph, voice muted at the output): quieter while the voice speaks than in the pauses
    e = dict(mu.resolve("strain")); e["dur"] = mu.duration(e["path"])
    plan = mu._playlist([e], 40.5)
    g = mu.filter_graph(len(plan), 40.0, spec, [p["dur"] for p in plan]).rsplit(";", 1)[0] + ";[voice]anullsink"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), *sum([["-i", p["path"]] for p in plan], []),
                          "-filter_complex", g, "-map", "[duckd]", "-ac", "1", "-ar", "8000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    t = np.arange(len(x)) / 8000
    ph = np.mod(t, 5.5)
    m = (t > 6) & (t < 34)
    speech, pause = _rms_db(x[m & (ph > 0.8) & (ph < 3.8)]), _rms_db(x[m & (ph > 4.6) & (ph < 5.4)])
    assert pause - speech > 5, (speech, pause)


@needs_ff
def test_mix_keeps_webm_for_a_raw_vp8_take(tmp_path):
    take = tmp_path / "take.webm"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=160x90:r=15:d=3", "-f", "lavfi", "-i", "sine=f=300:d=3",
                        "-c:v", "libvpx", "-b:v", "300k", "-c:a", "libopus", "-shortest", str(take)])
    if r.returncode:
        pytest.skip("ffmpeg without libvpx/libopus")
    res = mu.mix(take, None, mu.make("strain"))
    out = Path(res["out"])
    assert out.name == "take-music.webm" and out.is_file()  # VP8 cannot be copied into .mp4
    codecs = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(out)],
                            capture_output=True, text=True).stdout.split()
    assert codecs[:2] == ["vp8", "opus"]
    with pytest.raises(ValueError):
        mu.mix(take, tmp_path / "x.mp4", mu.make("strain"))


def test_sleep_preset_and_tracks():
    lib = {t["id"]: t for t in mu.bundled()}
    for tid in ("sleep-relaxing-piano", "sleep-peace-of-mind", "sleep-rain-pads-cc0"):
        assert lib[tid]["sleep"] is True and lib[tid]["duration"] >= 600  # long beds: few loop seams in a 2 h episode
    sleep = [t for t in lib.values() if t.get("sleep")]
    assert {"sleep-mh-free-skies", "sleep-mh-evas-theme-piano", "sleep-mh-angelic", "sleep-mh-frozen-space"} <= {t["id"] for t in sleep}
    assert len(sleep) >= 13 and {t.get("tag") for t in sleep} >= {"ambient", "piano", "eastern"}
    for t in sleep:  # every sleep bed: a mood tag, a licence that allows monetised use, and a file under 25 MB
        assert t.get("tag") and t.get("mood") and t.get("page")
        assert t["license"].startswith(("CC0", "CC BY", "Public domain"))
        assert (mu.MUSIC_DIR / t["file"]).stat().st_size < 25 * 1024 * 1024
    pd = mu.credits_text([dict(lib["sleep-piano-gymnopedie"])])
    assert "public domain recording" in pd
    assert (mu.MUSIC_DIR / "MUSIC-LICENSES.md").is_file()
    m = mu.make("sleep")
    assert m["tracks"] == ["sleep-relaxing-piano"] and m["preset"] == "sleep"
    assert (m["level"], m["duck"], m["fade_in"], m["fade_out"], m["xfade"]) == (-14.0, 0.0, 5.0, 10.0, 8.0)  # ~-30 LUFS bed
    assert mu.make("sleep", level=-18)["level"] == -18.0  # an explicit value still wins
    assert mu.cli_args(m, "--music")[:2] == ["--music", "sleep"]
    assert mu.make("dark-secret")["level"] == mu.DEFAULT_LEVEL and "xfade" not in mu.make("dark-secret")
    txt = mu.credits_text([dict(lib["sleep-peace-of-mind"]), dict(lib["sleep-rain-pads-cc0"])])
    assert "Changes: trimmed" in txt and "CC0 1.0" in txt
    g = mu.filter_graph(3, 7200.0, m, [1494.1] * 3)
    assert "acrossfade=d=8.00" in g and "afade=t=in:st=0:d=5.00" in g and "sidechaincompress" not in g


def test_sleep_profile_switches_music_on():
    from khordegir import profiles as pf
    prefs = pf.prefs_from_profile(pf.load()["profiles"]["sleep-stories"])
    assert prefs["music"] is True and prefs["musicTracks"] == "sleep" and prefs["musicDuck"] == 0.0
    assert mu.from_prefs(prefs)["xfade"] == 8.0 and mu.from_prefs(prefs)["fade_out"] == 10.0
