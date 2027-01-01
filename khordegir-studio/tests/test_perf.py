"""Performance: the GPU / CPU policy (AC vs battery, heat, load hysteresis, remembered failures), the ffmpeg argument
rewriting per backend, the priority wrapper, and a real GPU failure falling back to the CPU. No GPU is needed: the probe
is mocked, and the fallback test uses a backend this machine does not have."""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from khordegir import perf, bg_worker as bg, export_worker as ew

ROOT = Path(__file__).resolve().parents[1]
NV = {"id": "nvenc", "encoder": "h264_nvenc", "kind": "discrete", "gpu": "NVIDIA GeForce RTX 4060 Laptop GPU", "api": "NVENC", "ok": True}
VA = {"id": "vaapi", "encoder": "h264_vaapi", "kind": "integrated", "gpu": "Intel (onboard)", "api": "VAAPI", "ok": True,
      "device": "/dev/dri/renderD128"}
AC = {"on_ac": True, "battery": 80, "battery_temp": 30.0}
BATT = {"on_ac": False, "battery": 64, "battery_temp": 31.0}


# ------------------------------------------------------------------ policy: AC / battery / heat
def test_auto_on_ac_prefers_the_rtx_then_onboard():
    d = perf.decide("auto", [VA, NV], AC, cores=16, cpu=40)
    assert d["backend"] == "nvenc" and d["kind"] == "discrete" and not d["saving"]
    assert d["nice"] == perf.NICE_NORMAL and d["threads"] == 14 and d["limit"] == 0
    assert "on AC power" in d["reason"] and "NVENC" in d["label"] and "RTX 4060" in d["label"]
    assert perf.decide("auto", [VA], AC, cores=16)["backend"] == "vaapi"  # no NVIDIA: the onboard GPU next
    assert perf.decide("auto", [], AC, cores=16)["backend"] == "cpu"


@pytest.mark.parametrize("power,why", [
    (BATT, "on battery 64%"),
    ({"on_ac": True, "battery": 22}, "battery low (22%)"),          # plugged in but low: still kind to the battery
    ({"on_ac": True, "battery": 90, "battery_temp": 47.5}, "battery hot (48 °C)"),
])
def test_auto_saves_power_on_battery_low_or_hot(power, why):
    d = perf.decide("auto", [NV, VA], power, cores=8)
    assert d["backend"] == "vaapi" and d["kind"] == "integrated"     # never the RTX in power-saving
    assert d["saving"] and d["nice"] == perf.NICE_SAVING and d["limit"] == 1 and d["threads"] == 4
    assert why in d["reason"] and "power-saving" in d["label"] and "lower priority" in d["label"]


def test_auto_hot_gpu_and_battery_without_onboard_encoder():
    d = perf.decide("auto", [NV, VA], AC, cores=8, gpu_c=88)
    assert d["backend"] == "vaapi" and "GPU hot" in d["reason"]
    d = perf.decide("auto", [NV], BATT, cores=8)  # on battery, only the RTX exists: the CPU, at a low priority
    assert d["backend"] == "cpu" and d["saving"] and d["nice"] == perf.NICE_SAVING


def test_other_modes():
    assert perf.decide("prefer_gpu", [VA, NV], BATT, cores=8)["backend"] == "nvenc"  # your choice wins over battery
    d = perf.decide("cpu", [NV, VA], AC, cores=8)
    assert d["backend"] == "cpu" and d["encoder"] == "libx264" and "CPU only" in d["reason"]
    d = perf.decide("responsive", [NV, VA], AC, cores=8)
    assert d["backend"] == "nvenc" and d["nice"] == perf.NICE_LOWEST and d["ionice"] == 7 and d["limit"] == 1 and d["threads"] == 4
    assert perf.decide("responsive", [NV, VA], BATT, cores=8)["backend"] == "vaapi"
    assert perf.decide("bogus", [NV], AC, cores=8)["mode"] == "auto"


def test_threads_leave_two_cores_and_busy_halves_them():
    assert perf.decide("cpu", [], AC, cores=2)["threads"] == 1
    assert perf.decide("cpu", [], AC, cores=12)["threads"] == 10
    d = perf.decide("auto", [], AC, cores=12, cpu=93, busy=True)
    assert d["threads"] == 6 and d["limit"] == 1 and d["nice"] == perf.NICE_NORMAL + 4
    assert "CPU 93%" in d["label"] and "computer busy" in d["reason"]


def test_failed_backend_is_skipped():
    d = perf.decide("auto", [NV, VA], AC, cores=8, failed={"nvenc": {"at": 1}})
    assert d["backend"] == "vaapi"
    d = perf.decide("auto", [NV], AC, cores=8, failed={"nvenc": {"at": 1}})
    assert d["backend"] == "cpu" and "failed earlier" in d["reason"]


# ------------------------------------------------------------------ CPU load: smoothing + hysteresis
def test_cpu_monitor_hysteresis():
    m = perf.CpuMonitor(tau=0.0)  # no smoothing: the thresholds alone
    for t in range(0, 5):
        assert not m.feed(95, t)          # above 85 % but not yet 5 s
    assert m.feed(95, 5)                  # 5 s above: busy
    assert m.feed(70, 6) and m.feed(70, 30)  # between LOW and HIGH: stays busy (no flapping)
    for t in range(31, 41):
        assert m.feed(40, t)              # below 60 % for less than 10 s: still busy
    assert not m.feed(40, 41)             # 10 s below: free again
    assert not m.feed(99, 42) and not m.feed(50, 44) and not m.feed(99, 45)  # a spike that drops resets the timer


def test_cpu_monitor_smooths_and_reads_proc_stat(tmp_path):
    m = perf.CpuMonitor(tau=3.0)
    m.feed(0, 0)
    m.feed(100, 0.5)
    assert 5 < m.pct < 30                 # one half-second spike moves the average only a little
    f = tmp_path / "stat"
    f.write_text("cpu  100 0 100 800 0 0 0 0 0 0\n")
    vals = iter([(200, 1000), (900, 2000)])
    m2 = perf.CpuMonitor(reader=lambda: next(vals), tau=0.0)
    m2.sample(); m2.sample()
    assert m2.pct == pytest.approx(70.0)
    assert perf.read_proc_stat(str(f)) == (200, 1000)


# ------------------------------------------------------------------ power supply / render nodes (fake sysfs)
def _supply(root, name, **files):
    d = root / name
    d.mkdir(parents=True)
    for k, v in files.items():
        (d / k).write_text(str(v) + "\n")


def test_power_state_from_sysfs(tmp_path):
    _supply(tmp_path, "AC", type="Mains", online=1)
    _supply(tmp_path, "BAT0", type="Battery", capacity=76, status="Charging", temp=312)
    _supply(tmp_path, "hidpp_battery_0", type="Battery", scope="Device", capacity=5, status="Discharging")  # a mouse
    st = perf.power_state(tmp_path, platform="linux")
    assert st == {"on_ac": True, "has_battery": True, "battery": 76, "charging": True, "battery_temp": 31.2}
    (tmp_path / "AC" / "online").write_text("0\n")
    (tmp_path / "BAT0" / "status").write_text("Discharging\n")
    st = perf.power_state(tmp_path, platform="linux")
    assert st["on_ac"] is False and st["battery"] == 76
    empty = tmp_path / "desktop"
    empty.mkdir()
    assert perf.power_state(empty, platform="linux")["on_ac"] is True  # no battery: a desktop on mains


def test_render_nodes(tmp_path):
    for n, vid, boot in (("renderD128", "0x8086", "1"), ("renderD129", "0x10de", "0")):
        (tmp_path / n / "device").mkdir(parents=True)
        (tmp_path / n / "device" / "vendor").write_text(vid + "\n")
        (tmp_path / n / "device" / "boot_vga").write_text(boot + "\n")
    (tmp_path / "card0").mkdir()
    nodes = perf.render_nodes(tmp_path, Path("/dev/dri"))
    assert nodes == [{"device": "/dev/dri/renderD128", "vendor": "intel", "kind": "integrated"},
                     {"device": "/dev/dri/renderD129", "vendor": "nvidia", "kind": "discrete"}]


# ------------------------------------------------------------------ probe (mocked ffmpeg)
class FakeFF:
    def __init__(self, encoders, works):
        self.encoders, self.works, self.calls = encoders, works, []

    def __call__(self, cmd, timeout=0):
        self.calls.append(cmd)
        if "-encoders" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "\n".join(f" V....D {e} x" for e in self.encoders), "")
        if "-hwaccels" in cmd:
            return subprocess.CompletedProcess(cmd, 0, "Hardware acceleration methods:\ncuda\nvaapi\n", "")
        enc = cmd[cmd.index("-c:v") + 1]
        ok = enc in self.works
        return subprocess.CompletedProcess(cmd, 0 if ok else 1, "", "" if ok else "Cannot load libcuda.so.1")


def test_probe_detects_and_test_encodes(tmp_path):
    nodes = [{"device": "/dev/dri/renderD128", "vendor": "intel", "kind": "integrated"}]
    ff = FakeFF(["libx264", "h264_nvenc", "h264_vaapi", "h264_qsv"], {"h264_nvenc", "h264_vaapi"})
    pr = perf.probe("/usr/bin/ffmpeg", run=ff, nodes=nodes, platform="linux", nvidia_name="NVIDIA RTX 4060",
                    cache=tmp_path / "probe.json")
    got = {b["id"]: b for b in pr["backends"]}
    assert set(got) == {"nvenc", "vaapi", "qsv"}
    assert got["nvenc"]["ok"] and got["nvenc"]["gpu"] == "NVIDIA RTX 4060" and got["vaapi"]["ok"]
    assert not got["qsv"]["ok"] and "libcuda" in got["qsv"]["error"]
    assert pr["hwaccels"] == ["cuda", "vaapi"]
    vtest = next(c for c in ff.calls if "h264_vaapi" in c)
    assert "-vaapi_device" in vtest and "format=nv12,hwupload" in vtest  # a VAAPI test really uploads to the GPU
    assert json.loads((tmp_path / "probe.json").read_text())["backends"][0]["id"] == "nvenc"  # cached


def test_probe_other_platforms():
    c = perf.candidates("h264_videotoolbox", [], "darwin", None)
    assert c[0]["id"] == "videotoolbox"
    c = perf.candidates("h264_nvenc h264_amf h264_qsv", [], "win32", "RTX")
    assert [b["id"] for b in c] == ["nvenc", "qsv", "amf"]


# ------------------------------------------------------------------ ffmpeg arguments per backend
BASE = ["ffmpeg", "-y", "-i", "take.mkv", "-vf", "scale=1920:1080,fps=30", *perf.cpu_args(18, "medium"),
        "-pix_fmt", "yuv420p", "-c:a", "aac", "out.mp4"]


def test_args_cpu_caps_threads():
    out = perf.prepare(BASE, {"backend": "cpu", "threads": 6})
    assert out[out.index("-threads") + 1] == "6" and out[out.index("-c:v") + 1] == "libx264" and "-crf" in out


def test_args_nvenc_decodes_on_cuda_and_maps_quality():
    out = perf.prepare(BASE, {"backend": "nvenc", "threads": 6})
    assert out[out.index("-c:v") + 1] == "h264_nvenc" and out[out.index("-cq") + 1] == "19" and "libx264" not in out
    assert out[out.index("-hwaccel") + 1] == "cuda" and out.index("-hwaccel") < out.index("-i")
    assert out[-1] == "out.mp4" and "-pix_fmt" in out


def test_args_vaapi_uploads_frames():
    out = perf.prepare(BASE, {"backend": "vaapi", "device": "/dev/dri/renderD129", "threads": 6})
    assert out[1:3] == ["-vaapi_device", "/dev/dri/renderD129"]
    assert out[out.index("-vf") + 1] == "scale=1920:1080,fps=30,format=nv12,hwupload"
    assert "-pix_fmt" not in out and out[out.index("-qp") + 1] == "20"
    assert out[out.index("-hwaccel") + 1] == "vaapi"
    # filter_complex: the video label goes through the upload; a pipe input gets a -vf of its own
    fc = ["ffmpeg", "-y", "-i", "a.mkv", "-i", "logo.png", "-filter_complex", "[0:v]null[base];[base][1]overlay[v]",
          "-map", "[v]", "-map", "0:a:0", *perf.cpu_args(18), "out.mp4"]
    out = perf.prepare(fc, {"backend": "vaapi", "threads": 2})
    assert out[out.index("-filter_complex") + 1].endswith(";[v]format=nv12,hwupload[khhw]") and "[khhw]" in out
    pipe = ["ffmpeg", "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-i", "pipe:0", *perf.cpu_args(16, "fast"), "seg.mp4"]
    out = perf.prepare(pipe, {"backend": "vaapi", "threads": 2})
    assert out[-3:] == ["-vf", "format=nv12,hwupload", "seg.mp4"] and "-hwaccel" not in out


def test_args_qsv_videotoolbox_amf():
    out = perf.prepare(BASE, {"backend": "qsv", "threads": 4})
    assert out[1:5] == ["-init_hw_device", "qsv=hw", "-filter_hw_device", "hw"] and "h264_qsv" in out
    assert out[out.index("-global_quality") + 1] == "20"
    out = perf.prepare(BASE, {"backend": "videotoolbox", "threads": 4})
    assert out[out.index("-c:v") + 1] == "h264_videotoolbox" and out[out.index("-q:v") + 1] == "70"
    out = perf.prepare(BASE, {"backend": "amf", "threads": 4})
    assert out[out.index("-c:v") + 1] == "h264_amf" and out[out.index("-qp_p") + 1] == "20"


def test_args_left_alone_when_not_an_x264_crf_encode():
    lossless = ["ffmpeg", "-i", "a", "-c:v", "libx264", "-qp", "0", "o.mp4"]
    assert perf.prepare(lossless, {"backend": "nvenc", "threads": 2}) == lossless
    copy = ["ffmpeg", "-i", "a.mp4", "-c:v", "copy", "o.mp4"]
    assert perf.prepare(copy, {"backend": "nvenc", "threads": 2}) == copy


# ------------------------------------------------------------------ priority wrapper
def test_priority_prefix():
    which = lambda n: "/usr/bin/" + n  # noqa: E731
    assert perf.priority_prefix(10, 4, which=which, platform="linux") == ["nice", "-n", "10", "ionice", "-c2", "-n4"]
    assert perf.priority_prefix(19, 9, which=which, platform="linux")[-1] == "-n7"
    assert perf.priority_prefix(10, 4, which=which, platform="darwin") == ["nice", "-n", "10"]
    assert perf.priority_prefix(10, 4, which=which, platform="win32") == []
    assert perf.priority_prefix(0, 4, which=which, platform="linux") == []
    assert perf.priority_prefix(10, 4, which=lambda n: None, platform="linux") == []
    assert perf.popen_priority_kwargs(10, "win32") == {"creationflags": 0x4000}
    assert perf.popen_priority_kwargs(19, "win32") == {"creationflags": 0x40}
    assert perf.popen_priority_kwargs(10, "linux") == {}


@pytest.mark.skipif(sys.platform == "win32" or not shutil.which("nice"), reason="POSIX nice")
def test_priority_prefix_really_lowers_the_child():
    out = subprocess.run(perf.priority_prefix(7, 4) + [sys.executable, "-c", "import os; print(os.nice(0))"],
                         capture_output=True, text=True, check=True).stdout
    import os
    assert int(out) >= os.nice(0) + 7 or int(out) == 19


def test_a_priority_wrapper_the_system_refuses_never_fails_the_export(monkeypatch):
    """A `nice` / `ionice` that cannot run here falls back (nice alone, then nothing) instead of exit 126 / 1."""
    monkeypatch.setattr(perf, "_PREFIX_OK", {})
    full = ["nice", "-n", "10", "ionice", "-c2", "-n4"]
    seen = []
    assert perf.runnable_prefix(full, run=lambda c: seen.append(c) or 0) == full and len(seen) == 1
    assert perf.runnable_prefix(full, run=lambda c: 1 / 0) == full  # cached: no second probe
    monkeypatch.setattr(perf, "_PREFIX_OK", {})
    assert perf.runnable_prefix(full, run=lambda c: 0 if "ionice" not in c else 1) == full[:3]
    monkeypatch.setattr(perf, "_PREFIX_OK", {})
    assert perf.runnable_prefix(full, run=lambda c: 126) == []
    assert perf.runnable_prefix([]) == []
    if os.name == "posix":
        monkeypatch.setattr(perf, "_PREFIX_OK", {})
        assert perf.runnable_prefix(["no-such-priority-wrapper-kh"]) == []
        if shutil.which("nice"):
            monkeypatch.setattr(perf, "_PREFIX_OK", {})
            assert perf.runnable_prefix(["nice", "-n", "5"]) == ["nice", "-n", "5"]



@pytest.mark.skipif(os.name != "posix" or not shutil.which("nice"), reason="POSIX nice")
def test_priority_probe_never_runs_the_python_executable(tmp_path, monkeypatch):
    """The wrapper check execs `true`, not sys.executable: the export tests stand a slow script in for
    `python -m khordegir`, and probing with it blocked the first export of a process for up to 10 s (and its
    grandchild looked like the export's own) — test_export_floating's Stop test failed whenever it ran first."""
    slow = tmp_path / "slow-python.sh"
    slow.write_text(f"#!/bin/sh\necho probed > '{tmp_path}/probed'\nsleep 30\n")
    slow.chmod(0o755)
    monkeypatch.setattr(perf.sys, "executable", str(slow))
    monkeypatch.setattr(perf, "_PREFIX_OK", {})
    seen = []
    assert perf.runnable_prefix(["nice", "-n", "5"], run=lambda c: seen.append(c) or 0) == ["nice", "-n", "5"]
    assert str(slow) not in seen[0]
    monkeypatch.setattr(perf, "_PREFIX_OK", {})
    t0 = time.time()
    assert perf.runnable_prefix(["nice", "-n", "5"]) == ["nice", "-n", "5"]
    assert time.time() - t0 < 5 and not (tmp_path / "probed").exists()

def test_background_exporter_starts_steps_below_the_app(tmp_path, monkeypatch):
    seen = {}

    def fake_popen(cmd, **kw):
        seen["cmd"], seen["kw"] = cmd, kw
        raise OSError("not really")
    monkeypatch.setattr(bg.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(perf.shutil, "which", lambda n: "/usr/bin/" + n)
    q = bg.BgQueue("perf-test-queue", "pt-", "export-worker", "export")
    r = bg._Run(q, {"id": "pt-1", "args": ["finish", "x"], "env": {}}, log=lambda m: None, nice=15, ionice=7)
    r._run()
    if bg.os.name == "posix":
        assert seen["cmd"][:6] == ["nice", "-n", "15", "ionice", "-c2", "-n7"] and seen["cmd"][-2:] == ["finish", "x"]
    assert r.code == 127


def test_tune_queue_applies_the_decision(monkeypatch):
    monkeypatch.setattr(perf, "current", lambda ffmpeg=None, fresh=False: {"nice": 15, "ionice": 7, "limit": 1, "label": "x"})
    st = perf.tune_queue({"nice": 0, "limit": 3})
    assert st["nice"] == 15 and st["ionice"] == 7 and st["limit"] == 1
    assert perf.read_status()["label"] == "x"                    # what the job panel's indicator reads
    monkeypatch.setattr(perf, "current", lambda ffmpeg=None, fresh=False: {"nice": 10, "ionice": 4, "limit": 0})
    assert perf.tune_queue({"nice": 10, "limit": 3})["limit"] == 3  # a take recording keeps its nice 10; no cap


def test_export_queue_is_tuned_and_starts_low():
    assert ew.Q.default_nice == 10 and ew.Q.tune is not None


# ------------------------------------------------------------------ GPU failure → CPU, remembered
def test_run_falls_back_to_cpu_and_remembers(monkeypatch):
    calls = []

    def runner(cmd):
        calls.append(cmd)
        if "h264_nvenc" in cmd:
            raise subprocess.CalledProcessError(1, cmd, stderr="OpenEncodeSessionEx failed: out of memory (10)")
        return "ok"
    d = perf.decide("auto", [NV, VA], AC, cores=8)
    logs = []
    assert perf.run(BASE, runner, decision=d, log=logs.append) == "ok"
    assert "h264_nvenc" in calls[0] and calls[1][calls[1].index("-c:v") + 1] == "libx264"
    assert "nvenc" in perf.failed_backends() and perf.MARK in logs[0]
    # the next decision skips NVENC: the onboard GPU is used
    assert perf.decide("auto", [NV, VA], AC, cores=8, failed=perf.failed_backends())["backend"] == "vaapi"
    perf.clear_failures()
    assert perf.failed_backends() == {}


def test_stream_failure_marks_and_retries_the_step():
    d = perf.decide("auto", [VA], AC, cores=8)
    with pytest.raises(perf.GpuEncodeFailed):
        perf.stream_failed(d, ["ffmpeg"], "hwupload: no device")
    assert "vaapi" in perf.failed_backends()
    perf.stream_failed(perf.decide("cpu", [], AC), ["ffmpeg"])  # a CPU failure is a real error: nothing marked / raised
    assert ew.classify(1, "…\n⚠ " + perf.MARK + " (VAAPI)\n") == "crash"   # the worker re-queues the step (resume)
    assert ew.classify(1, "✗ a real error") == "fatal"


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg")
def test_real_gpu_failure_falls_back_to_cpu(tmp_path):
    """A real ffmpeg run with a GPU backend this machine lacks (or a bogus device): the file is still made, on the CPU."""
    out = tmp_path / "o.mp4"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=320x180:r=30:d=0.5",
           *perf.cpu_args(23, "ultrafast"), "-pix_fmt", "yuv420p", str(out)]
    d = perf.decide("prefer_gpu", [dict(VA, device="/dev/dri/renderD-nope")], AC, cores=4)
    perf.run(cmd, lambda c: subprocess.run(c, check=True, capture_output=True, text=True), decision=d)
    assert out.is_file() and out.stat().st_size > 0 and "vaapi" in perf.failed_backends()
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(out)],
                           capture_output=True, text=True).stdout.strip()
    assert probe == "h264"


# ------------------------------------------------------------------ settings
def test_mode_sources(monkeypatch):
    assert perf.mode({"KHORDEGIR_PERF_MODE": "responsive"}, {}) == "responsive"
    assert perf.mode({}, {"perfMode": "prefer_gpu"}) == "prefer_gpu"
    assert perf.mode({"KHORDEGIR_GPU": "cpu"}, {}) == "cpu"
    assert perf.mode({"KHORDEGIR_GPU": "nvidia"}, {}) == "prefer_gpu"
    assert perf.mode({}, {}) == "auto"
    from khordegir import prefs_store
    d = prefs_store.server_defaults()
    assert d["perfMode"] == "auto" and d["perfAppGpu"] == "auto"


def test_studio_wiring():
    """Preferences → Performance (autosaved, reset per section), the job panel's live line, throttled polling."""
    ui = ROOT / "khordegir" / "live_ui"
    html = (ui / "studio.html").read_text(encoding="utf-8")
    js = (ui / "studio.js").read_text(encoding="utf-8")
    jp = (ui / "job-panel.js").read_text(encoding="utf-8")
    assert 'data-pane="performance"' in html and 'id="pPerfMode"' in html and 'value="auto">Auto — GPU on AC power' in html
    assert 'performance: ["perfMode", "perfAppGpu"]' in js and 'perfMode: "auto"' in js
    assert '$("pPerfMode").onchange' in js and "save();" in js.split('$("pPerfMode").onchange')[1][:200]
    assert "?tail=8000" in jp and "el.__khHtml === html" in jp and "jp-perf" in jp
    live = (ROOT / "khordegir" / "live.py").read_text(encoding="utf-8")
    assert 'p == "/live/perf"' in live and 'url.path == "/live/perf"' in live and "priority_prefix" in live


@pytest.mark.skipif(not shutil.which("node"), reason="node")
def test_job_panel_perf_line_node(tmp_path):
    js = tmp_path / "job-panel.cjs"  # the repo's package.json says "type": "module"; this is a classic script
    shutil.copy(ROOT / "khordegir" / "live_ui" / "job-panel.js", js)
    js = js.as_posix()
    code = f"""
const jp = require({json.dumps(js)});
const a = jp.perfLine({{backend: "vaapi", saving: true, label: "Using onboard GPU (VAAPI) — CPU 92% · power-saving: on battery 64%", reason: "power-saving: on battery 64%"}});
const b = jp.perfLine({{backend: "nvenc", saving: false, label: "Using GPU (NVENC · RTX)", reason: "on AC power"}});
const c = jp.perfLine({{backend: "cpu", label: "Using CPU (6 threads)"}});
console.log(JSON.stringify([a, b, c, jp.perfLine(null)]));
"""
    out = json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout)
    assert out[0]["cls"] == "saving" and out[0]["text"].startswith("🔋") and "CPU 92%" in out[0]["text"]
    assert out[1]["cls"] == "gpu" and out[1]["text"].startswith("⚡")
    assert out[2]["cls"] == "cpu" and out[3] is None
