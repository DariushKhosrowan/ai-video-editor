"""A laggy take still exports frame-perfect.

The recording only has to get two things right: the voice (recorded in real time by the mic) and WHEN each slide
changed. The exported picture is then rebuilt frame by frame from the project on those timings, so a stage that
stuttered, froze or ran at a sixth of its speed while recording leaves no trace in the export.

* the beat change is stamped at the key press (``pressedAt``), not when the server's answer reached the page: lag
  between the two (a busy laptop, a slow server) never moves a slide;
* ``finish --rerender`` never reads the take's picture: a smooth take and a 6x-slowed one with the same voice and the
  same slide timings export frame-identical video;
* Visuals off takes (voice + timings only) export exactly like a take whose stage was on.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
LIVE_UI = ROOT / "khordegir" / "live_ui"
needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
IGNORE = shutil.ignore_patterns("out", "exports", "golden", "recordings", ".khordegir-cache", "studio-prefs.json")

BEAT_COLOURS = ["red", "green", "blue", "yellow", "magenta", "cyan", "white", "orange"]


def _ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


class DeterministicReel:
    """render_reel stand-in that, like the real renderer, draws each beat from the project for exactly its duration
    (one solid colour per beat, 30 fps) and never looks at a recording."""

    def __init__(self):
        self.plans = []

    def __call__(self, project_dir, *, start=1, end=None, out=None, durations=None, crf=21, **kw):
        self.plans.append({int(k): round(v, 3) for k, v in sorted(durations.items())})
        parts, inputs = [], []
        for i, (b, d) in enumerate(sorted(durations.items())):
            frames = max(1, round(d * 30))
            inputs += ["-f", "lavfi", "-i", f"color=c={BEAT_COLOURS[(b - 1) % len(BEAT_COLOURS)]}:s=320x180:r=30,trim=end_frame={frames}"]
            parts.append(f"[{i}:v]")
        _ff(*inputs, "-filter_complex", "".join(parts) + f"concat=n={len(parts)}:v=1:a=0[v]", "-map", "[v]",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(out))
        return {"out": out}


@pytest.fixture
def reel(monkeypatch):
    import khordegir.reel as reel_mod
    r = DeterministicReel()
    monkeypatch.setattr(reel_mod, "render_reel", r)
    return r


def _voice(path: Path, seconds: float):
    _ff("-f", "lavfi", "-i", f"sine=f=220:d={seconds}", "-c:a", "aac", str(path))


def _take(folder: Path, name: str, pdir: Path, events, seconds: float, picture: str) -> Path:
    """picture: "smooth" (30 fps), "laggy" (the same seconds played 6x slower and cut: frozen, stuttering frames)
    or "voice" (no picture at all — Visuals off)."""
    folder.mkdir(parents=True, exist_ok=True)
    rec = folder / name
    voice = folder / (name + ".voice.m4a")
    _voice(voice, seconds)
    if picture == "voice":
        shutil.copy(voice, rec)
    else:
        vf = "setpts=6*PTS,fps=5" if picture == "laggy" else "null"
        _ff("-f", "lavfi", "-i", f"testsrc=s=320x180:r=30:d={seconds}", "-i", str(voice), "-vf", vf, "-t", str(seconds),
            "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "copy", str(rec))
    side = {"version": 2, "project": str(pdir), "duration": seconds, "events": events,
            "source": "voice" if picture == "voice" else "tab", "width": 1920, "height": 1080}
    rec.with_name(rec.stem + ".beats.json").write_text(json.dumps(side))
    return rec


def _video_md5s(path: Path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-f", "framemd5", "-"],
                       capture_output=True, text=True, check=True)
    return [ln.split(",")[-1].strip() for ln in r.stdout.splitlines() if ln and not ln.startswith("#")]


@needs_ff
@needs_deck
def test_six_times_slowed_take_exports_frame_identical(tmp_path, reel):
    from khordegir import provenance as prov
    from khordegir.finish import finish
    pdir = tmp_path / DECK.name
    shutil.copytree(DECK, pdir, ignore=IGNORE)
    events = [{"t": 0, "beat": 1}, {"t": 1.4, "beat": 2}, {"t": 2.9, "beat": 3}, {"t": 4.1, "beat": 4}]
    smooth = _take(pdir / "recordings", "take-smooth.mp4", pdir, events, 5.0, "smooth")
    laggy = _take(pdir / "recordings", "take-laggy.mp4", pdir, events, 5.0, "laggy")
    voice = _take(pdir / "recordings", "take-voice.m4a", pdir, events, 5.0, "voice")

    a = finish(str(smooth), rerender_slides=True)
    shutil.rmtree(prov.cache_dir(pdir, "visuals"))  # render the laggy take from scratch, not from the smooth one's cache
    b = finish(str(laggy), rerender_slides=True)
    shutil.rmtree(prov.cache_dir(pdir, "visuals"))
    c = finish(str(voice))  # Visuals off: no picture, so Finish rebuilds the scenes on its own

    assert reel.plans[0] == reel.plans[1] == reel.plans[2] == {1: 1.4, 2: 1.5, 3: 1.2, 4: 0.9}
    fa, fb, fc = (_video_md5s(Path(x["out"])) for x in (a, b, c))
    assert len(fa) == 150 and fa == fb == fc  # 5 s × 30 fps, every frame identical
    assert set(fa).isdisjoint(_video_md5s(laggy))  # nothing of the stuttering picture reached the export


@needs_node
def test_beat_change_is_stamped_at_the_key_press_not_the_slow_answer():
    """The server answers 700 ms late (a busy laptop): the page still gets the press time."""
    script = r"""
const fs = require("fs");
let t = 1000;
global.performance = { now: () => t };
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
global.document = { documentElement: { classList: { add() {}, remove() {} } }, querySelector: () => null, dispatchEvent() {} };
const listeners = {};
global.window = { addEventListener: (n, f) => { listeners[n] = f; } };
global.BroadcastChannel = undefined;
global.EventSource = function () { global.es = this; };
global.CustomEvent = function () {};
let resolveFetch;
global.fetch = () => new Promise((res) => { resolveFetch = res; });
eval(fs.readFileSync(process.argv[1], "utf8"));
const got = [];
const live = window.KhordegirLive.create((s, info) => got.push([s.beat, info.pressedAt]));
es.onmessage({ data: JSON.stringify({ beat: 1, total: 9, blank: false, seq: 1, startedAt: 5 }) });
listeners.keydown({ key: "ArrowRight", timeStamp: 1234.5, target: { tagName: "BODY" }, preventDefault() {}, repeat: false });
t = 1934.5; // the answer comes 700 ms later
resolveFetch({ json: async () => ({ ok: true, beat: 2, total: 9, blank: false, seq: 2, startedAt: 5 }) });
setTimeout(() => {
  // and the SSE echo arriving FIRST also carries the press time
  live.go("next", undefined, 2000);
  t = 2600;
  es.onmessage({ data: JSON.stringify({ beat: 3, total: 9, blank: false, seq: 3, startedAt: 5 }) });
  console.log(JSON.stringify(got));
}, 10);
"""
    r = subprocess.run(["node", "-e", script, str(LIVE_UI / "live-sync.js")], capture_output=True, text=True, check=True)
    got = json.loads(r.stdout.strip().splitlines()[-1])
    assert got[0][0] == 1
    assert got[1] == [2, 1234.5]
    assert got[2] == [3, 2000]


def test_studio_marks_beats_at_the_press_time():
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    assert "rec.mark(s, info && info.pressedAt)" in js
    assert "clockAt(at)" in js and "Math.min(now, Math.max(prev," in js  # in order, never in the future
    for btn in ('$("bNext").onclick = (ev) => live && live.go("next", undefined, ev.timeStamp)',
                '$("bPrev").onclick = (ev) => live && live.go("prev", undefined, ev.timeStamp)'):
        assert btn in js


def test_stage_bakes_moving_blurs_once():
    core = (ROOT / "khordegir" / "stage" / "core.js").read_text(encoding="utf-8")
    css = (ROOT / "khordegir" / "stage" / "stage.css").read_text(encoding="utf-8")
    cine = (ROOT / "khordegir" / "stage" / "cine.js").read_text(encoding="utf-8")
    assert "S.bakeBlurs" in core and 'img[data-preblur="1"]' in core
    assert "filter:blur(48px)" not in css  # light leak: feathered gradient, no per-frame blur
    assert ".depth{position:absolute;inset:-60px;overflow:hidden;opacity:.22;contain:strict}" in css
    assert '!rack.closest(".cine-plate")' in cine  # the 26 px plate is never re-blurred per frame
