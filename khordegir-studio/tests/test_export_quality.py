"""Export quality levels: Smallest upload (AV1 / HEVC, the default) and the Upload level (H.264, smaller file, same look) — its x264 tuning and peak cap, the same level on
every GPU backend perf.prepare swaps in, cache keys of the other levels unchanged, the default (Studio, profiles,
CLI) and the one-time moves of the old defaults ("high", then "upload") to it, and the size report said before a YouTube upload."""
import json
import shutil
import subprocess

import pytest

from khordegir import finish as fin
from khordegir import perf
from khordegir import prefs_store as ps
from khordegir import profiles as pf

needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")


def test_levels_and_labels():
    assert perf.QUALITY == {"best": 15, "high": 18, "upload": 21, "smallest": 21, "small": 23} and perf.DEFAULT_QUALITY == "smallest"
    assert perf.quality_crf("upload") == 21 and perf.quality_crf("nope") == 18
    assert perf.quality_label(18) == "High (CRF 18)" and perf.quality_label(21, upload=True).startswith("Upload")
    assert fin._quality_label(21, True).startswith("Upload") and fin._quality_label(18, False) == "High (CRF 18)"
    assert perf.quality_label(21, upload="smallest").startswith("Smallest upload") and perf.quality_label(21, False) == "CRF 21"
    assert perf.level_of("smallest") == "smallest" and perf.level_of("upload") is True and perf.level_of("high") is False


def test_upload_cap_by_size_and_rate():
    assert perf.upload_cap(1080, 30) == ("10M", "20M")
    assert perf.upload_cap(1080, 60) == ("15M", "30M")
    assert perf.upload_cap(720, 30) == ("6M", "12M")
    assert perf.upload_cap(2160, 30) == ("45M", "90M")


def test_cpu_args_upload_vs_plain():
    plain = perf.cpu_args(18, "medium")
    assert plain == ["-c:v", "libx264", "-preset", "medium", "-crf", "18"]  # Best / High / Smaller unchanged
    up = perf.cpu_args(21, "medium", upload=True)
    assert up[:6] == ["-c:v", "libx264", "-preset", "medium", "-crf", "21"]
    assert up[up.index("-x264-params") + 1] == perf.UPLOAD_X264 and up[up.index("-maxrate") + 1] == "10M"
    assert perf.cpu_args(20, "medium", True, 1080, 60)[-1] == "30M"


CMD = ["ffmpeg", "-y", "-i", "take.mkv", "-vf", "scale=1920:1080,fps=30", *perf.cpu_args(21, "medium", True),
       "-pix_fmt", "yuv420p", "-c:a", "aac", "out.mp4"]


def test_prepare_keeps_the_upload_level_on_every_backend():
    cpu = perf.prepare(CMD, {"backend": "cpu", "threads": 2})
    assert cpu[cpu.index("-x264-params") + 1] == perf.UPLOAD_X264 and "-maxrate" in cpu
    nv = perf.prepare(CMD, {"backend": "nvenc", "threads": 2})
    assert nv[nv.index("-c:v") + 1] == "h264_nvenc" and nv[nv.index("-preset") + 1] == "p6"
    assert nv[nv.index("-cq") + 1] == "22" and nv[nv.index("-maxrate") + 1] == "10M" and nv[nv.index("-bufsize") + 1] == "20M"
    assert "-rc-lookahead" in nv and "-x264-params" not in nv and "libx264" not in nv and nv[-1] == "out.mp4"
    for b in ("vaapi", "qsv", "videotoolbox", "amf"):  # no x264-only option left behind on another encoder
        out = perf.prepare(CMD, {"backend": b, "threads": 2})
        assert "-x264-params" not in out and "libx264" not in out and out[-1] == "out.mp4", b
    # a plain High encode on NVENC is exactly what it was
    hi = perf.prepare(["ffmpeg", "-i", "a.mkv", *perf.cpu_args(18), "o.mp4"], {"backend": "nvenc", "threads": 2})
    assert hi[hi.index("-preset") + 1] == "p5" and "-maxrate" not in hi
    assert perf.upload_of(CMD, CMD.index("-c:v"), CMD.index("-pix_fmt")) == ("10M", "20M")


def test_visuals_cache_key_unchanged_for_the_other_levels(tmp_path, monkeypatch):
    import hashlib
    from khordegir import provenance as prov
    monkeypatch.setattr(prov, "visuals_hash", lambda p: "h")
    monkeypatch.setattr(prov, "project_id", lambda p: "pid")
    d = {1: 2.0, 2: 3.5}
    plan = json.dumps({"start": 1, "end": 2, "crf": 18, "d": {"1": 2.0, "2": 3.5}}, sort_keys=True)
    assert fin._visuals_key(tmp_path, 1, 2, d, 18) == f"pid-h-{hashlib.sha1(plan.encode()).hexdigest()[:12]}"
    assert fin._visuals_key(tmp_path, 1, 2, d, 20, upload=True) != fin._visuals_key(tmp_path, 1, 2, d, 20)
    assert fin._q(False) == {} and fin._q(True) == {"q": "upload"} and fin._q("smallest") == {"q": "smallest"}
    assert fin._visuals_key(tmp_path, 1, 2, d, 21, upload="smallest") != fin._visuals_key(tmp_path, 1, 2, d, 21, upload=True)


def test_old_defaults_move_to_smallest_once():
    m = ps.migrate({"schema": 2, "savedAt": 1, "prefs": {"exportQuality": "high", "fs": 60}})
    assert m["prefs"]["exportQuality"] == "smallest" and m["prefs"]["exportQualityV"] == 2
    kept = ps.migrate({"schema": 2, "savedAt": 1, "prefs": {"exportQuality": "high", "exportQualityV": 1}})
    assert kept["prefs"]["exportQuality"] == "high"  # chosen since v1: stays
    assert ps.migrate({"schema": 2, "savedAt": 1, "prefs": {"exportQuality": "best"}})["prefs"]["exportQuality"] == "best"
    assert ps.server_defaults()["exportQuality"] == "smallest"


def test_prefs_migration_v2_upload_to_smallest_once():
    m = ps.migrate({"schema": 2, "savedAt": 1, "prefs": {"exportQuality": "upload", "exportQualityV": 1}})
    assert m["prefs"]["exportQuality"] == "smallest" and m["prefs"]["exportQualityV"] == 2  # v1's default: no choice of yours
    kept = ps.migrate({"schema": 2, "savedAt": 1, "prefs": {"exportQuality": "upload", "exportQualityV": 2}})
    assert kept["prefs"]["exportQuality"] == "upload"  # Upload chosen since Smallest existed: stays
    hi = ps.migrate({"schema": 2, "savedAt": 1, "prefs": {"exportQuality": "high", "exportQualityV": 2}})
    assert hi["prefs"]["exportQuality"] == "high"
    assert ps.migrate(m)["prefs"]["exportQuality"] == "smallest"  # idempotent


def test_profiles_old_defaults_read_as_smallest(tmp_path):
    assert pf.PROFILE_DEFAULTS["exportQuality"] == "smallest"
    pf.store_path().parent.mkdir(parents=True, exist_ok=True)
    pf.store_path().write_text(json.dumps({"schema": 1, "profiles": {"mazda-media": {"exportQuality": "high"},
                                                                     "mine": {"name": "Mine", "exportQuality": "high", "x-qualityV": 1},
                                                                     "v1": {"name": "V1", "exportQuality": "upload", "x-qualityV": 1},
                                                                     "up": {"name": "Up", "exportQuality": "upload", "x-qualityV": 2}}}))
    doc = pf.load()
    assert doc["profiles"]["mazda-media"]["exportQuality"] == "smallest"  # the old stored default: no choice of yours
    assert doc["profiles"]["v1"]["exportQuality"] == "smallest"  # v1's stored default too
    assert doc["profiles"]["up"]["exportQuality"] == "upload"  # chosen since Smallest existed: kept
    assert doc["profiles"]["mine"]["exportQuality"] == "high"  # set since the Upload level existed: kept
    assert "exportQuality" not in pf.prefs_from_profile(doc["profiles"]["mazda-media"])  # at the default: your Studio setting rules


def test_cli_quality_flag():
    from khordegir.cli import build_parser
    a = build_parser().parse_args(["finish", "t.webm"])
    assert a.quality is None and a.crf is None  # → Smallest upload (perf.DEFAULT_QUALITY)
    assert build_parser().parse_args(["finish", "t.webm", "--quality", "smallest"]).quality == "smallest"
    a = build_parser().parse_args(["finish", "t.webm", "--quality", "high"])
    assert a.quality == "high"


def test_size_report():
    import os
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        f.write(b"\0" * 2_000_000)
    try:
        r = perf.size_report(f.name, probe_fn=lambda p: {"seconds": 1.0, "height": 1080, "fps": 30})
        assert r["mbps"] == 16.0 and r["big"] and "Upload" in r["note"]
        r = perf.size_report(f.name, probe_fn=lambda p: {"seconds": 10.0, "height": 1080, "fps": 30})
        assert not r["big"] and r["note"].startswith("2 MB")
    finally:
        os.unlink(f.name)


@needs_ff
def test_upload_args_encode_for_real(tmp_path):
    out = tmp_path / "u.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=1",
           *perf.cpu_args(20, "veryfast", True, 360, 30), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    assert out.stat().st_size > 1000


# ---- Smallest upload: encoder pick, its arguments, the H.264 fallback, audio
class _R:
    def __init__(self, rc=0, out=""):
        self.returncode, self.stdout = rc, out


def _fake(listed, works):
    """A runner: ``ffmpeg -encoders`` lists ``listed``; a test encode succeeds for the encoders in ``works``."""
    calls = []

    def run(cmd):
        calls.append(cmd)
        if "-encoders" in cmd:
            return _R(0, "\n".join(f" V..... {e}  x" for e in listed))
        enc = cmd[cmd.index("-c:v") + 1]
        return _R(0 if enc in works else 1)
    return run, calls


def test_smallest_encoder_order_and_fallback(monkeypatch):
    monkeypatch.delenv("KHORDEGIR_SMALLEST", raising=False)
    run, _ = _fake(["libx264", "libx265", "libsvtav1"], {"libx265", "libsvtav1"})
    assert perf.smallest_encoder("ff", run) == "libsvtav1"  # AV1 first
    run, _ = _fake(["libx264", "libx265", "libsvtav1"], {"libx265"})  # listed but broken → next one
    assert perf.smallest_encoder("ff", run) == "libx265"
    run, _ = _fake(["libx264", "hevc_nvenc"], {"hevc_nvenc"})
    assert perf.smallest_encoder("ff", run) == "hevc_nvenc"
    run, _ = _fake(["libx264"], set())  # missing → H.264 Upload
    assert perf.smallest_encoder("ff", run) == "libx264"
    run, _ = _fake(["libx264", "libsvtav1"], set())  # listed, none works → H.264 Upload
    assert perf.smallest_encoder("ff", run) == "libx264"

    def boom(cmd):
        raise OSError("no ffmpeg")
    assert perf.smallest_encoder("ff", boom) == "libx264"


def test_smallest_encoder_forced(monkeypatch):
    run, _ = _fake(["libx265", "libsvtav1"], {"libx265", "libsvtav1"})
    monkeypatch.setenv("KHORDEGIR_SMALLEST", "hevc")
    assert perf.smallest_encoder("ff", run) == "libx265"
    monkeypatch.setenv("KHORDEGIR_SMALLEST", "h264")
    assert perf.smallest_encoder("ff", run) == "libx264"
    monkeypatch.setenv("KHORDEGIR_SMALLEST", "av1")
    assert perf.smallest_encoder("ff", run) == "libsvtav1"
    run, _ = _fake(["libx265"], {"libx265"})  # forced AV1 missing → the next that works
    assert perf.smallest_encoder("ff", run) == "libx265"
    run, _ = _fake([], set())
    assert perf.smallest_encoder("ff", run) == "libx264"


def test_smallest_args():
    av1 = perf.smallest_args(1080, 30, "libsvtav1")
    assert av1[:2] == ["-c:v", "libsvtav1"] and av1[av1.index("-preset") + 1] == "5"
    assert av1[av1.index("-crf") + 1] == str(perf.SMALLEST["libsvtav1"]["crf"]) and av1[av1.index("-g") + 1] == "300"
    assert av1[-2:] == ["-tag:v", "av01"]
    assert perf.smallest_args(1080, 60, "libsvtav1")[av1.index("-g") + 1] == "600"  # 10 s GOP
    hv = perf.smallest_args(1080, 30, "libx265")
    assert hv[:2] == ["-c:v", "libx265"] and hv[hv.index("-crf") + 1] == "24" and "aq-mode=3" in hv[hv.index("-x265-params") + 1]
    assert "keyint=300" in hv[hv.index("-x265-params") + 1] and hv[-2:] == ["-tag:v", "hvc1"]
    h264 = perf.smallest_args(1080, 30, "libx264")  # no AV1 / HEVC here: the Upload level
    assert h264 == perf.cpu_args(21, "medium", True, 1080, 30)
    assert perf.smallest_span(["ffmpeg", "-i", "a", *av1, "-pix_fmt", "yuv420p", "o.mp4"]) == (3, 3 + len(av1))
    assert perf.smallest_span(["ffmpeg", "-i", "a", *h264, "o.mp4"]) is None


def test_audio_args():
    assert perf.audio_args("smallest") == ["-c:a", "aac", "-b:a", "128k"]
    assert perf.audio_args(True) == perf.audio_args(False) == ["-c:a", "aac", "-b:a", "192k"]


def test_voice_enhance_aac_rate():
    from pathlib import Path
    from khordegir import voice_enhance as ve
    assert ve.audio_codec_args(Path("o.mp4")) == ["-c:a", "aac", "-b:a", "256k"]
    assert ve.audio_codec_args(Path("o.mp4"), "128k") == ["-c:a", "aac", "-b:a", "128k"]
    assert ve.audio_codec_args(Path("o.wav"), "128k") == ["-c:a", "pcm_s24le"]


def test_run_falls_back_to_h264_when_the_smallest_encoder_fails():
    cmd = ["ffmpeg", "-y", "-i", "t.mkv", *perf.smallest_args(1080, 30, "libsvtav1"), "-pix_fmt", "yuv420p",
           *perf.audio_args("smallest"), "o.mp4"]
    seen, logs = [], []

    def runner(c):
        seen.append(list(c))
        if "libsvtav1" in c:
            raise subprocess.CalledProcessError(1, c, stderr="Svt[error]: out of memory")
        return "ok"
    assert perf.run(cmd, runner, decision={"backend": "cpu", "threads": 2}, log=logs.append) == "ok"
    assert seen[0] == cmd and "libsvtav1" not in seen[-1] and "libx264" in seen[-1]
    last = seen[-1]
    assert last[last.index("-crf") + 1] == "21" and last[last.index("-x264-params") + 1] == perf.UPLOAD_X264
    assert "-tag:v" not in last and last[-1] == "o.mp4" and last[last.index("-b:a") + 1] == "128k"
    assert logs and "H.264" in logs[0] and "out of memory" in logs[0]
    # a working Smallest encode runs once, untouched
    seen.clear()
    assert perf.run(cmd, lambda c: seen.append(list(c)) or "ok", decision={"backend": "nvenc", "threads": 2}) == "ok"
    assert seen == [cmd]


@needs_ff
def test_smallest_args_encode_for_real(tmp_path, monkeypatch):
    monkeypatch.delenv("KHORDEGIR_SMALLEST", raising=False)
    enc = perf.smallest_encoder()
    out = tmp_path / "s.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=1",
           *perf.smallest_args(360, 30, enc), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    assert out.stat().st_size > 500
