"""Export quality levels: the Upload level (smaller file, same look) — its x264 tuning and peak cap, the same level on
every GPU backend perf.prepare swaps in, cache keys of the other levels unchanged, the default (Studio, profiles,
CLI) and the one-time move of the old default "high" to it, and the size report said before a YouTube upload."""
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
    assert perf.QUALITY == {"best": 15, "high": 18, "upload": 21, "small": 23} and perf.DEFAULT_QUALITY == "upload"
    assert perf.quality_crf("upload") == 21 and perf.quality_crf("nope") == 18
    assert perf.quality_label(18) == "High (CRF 18)" and perf.quality_label(21, upload=True).startswith("Upload")
    assert fin._quality_label(21, True).startswith("Upload") and fin._quality_label(18, False) == "High (CRF 18)"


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
    assert fin._q(False) == {} and fin._q(True) == {"q": "upload"}


def test_old_default_high_moves_to_upload_once():
    m = ps.migrate({"schema": 2, "savedAt": 1, "prefs": {"exportQuality": "high", "fs": 60}})
    assert m["prefs"]["exportQuality"] == "upload" and m["prefs"]["exportQualityV"] == 1
    kept = ps.migrate({"schema": 2, "savedAt": 1, "prefs": {"exportQuality": "high", "exportQualityV": 1}})
    assert kept["prefs"]["exportQuality"] == "high"  # chosen since: stays
    assert ps.migrate({"schema": 2, "savedAt": 1, "prefs": {"exportQuality": "best"}})["prefs"]["exportQuality"] == "best"
    assert ps.server_defaults()["exportQuality"] == "upload"


def test_profiles_old_default_high_reads_as_upload(tmp_path):
    assert pf.PROFILE_DEFAULTS["exportQuality"] == "upload"
    pf.store_path().parent.mkdir(parents=True, exist_ok=True)
    pf.store_path().write_text(json.dumps({"schema": 1, "profiles": {"mazda-media": {"exportQuality": "high"},
                                                                     "mine": {"name": "Mine", "exportQuality": "high", "x-qualityV": 1}}}))
    doc = pf.load()
    assert doc["profiles"]["mazda-media"]["exportQuality"] == "upload"  # the old stored default: no choice of yours
    assert doc["profiles"]["mine"]["exportQuality"] == "high"  # set since the Upload level existed: kept
    assert "exportQuality" not in pf.prefs_from_profile(doc["profiles"]["mazda-media"])  # at the default: your Studio setting rules


def test_cli_quality_flag():
    from khordegir.cli import build_parser
    a = build_parser().parse_args(["finish", "t.webm"])
    assert a.quality is None and a.crf is None  # → the Upload level (perf.DEFAULT_QUALITY)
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
