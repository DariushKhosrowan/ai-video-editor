"""Export → 🎧 Listen to the mix: an excerpt of the take with exactly the export's sound chain (voice preset + loudness,
music, limiter). The preview must SOUND like the export: the music graph is the export's own, only cut to the window."""
from __future__ import annotations

import json
import re
import os
import shutil
import subprocess
import threading
import urllib.request
from pathlib import Path

import pytest

from khordegir import mix_preview as mp
from khordegir import music
from khordegir import voice_enhance as ve
from khordegir.live import LiveApp

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")


def _tone(path: Path, seconds: float = 40.0, video: bool = False) -> Path:
    """A speech-like signal (a pulsing tone) — with a small picture when ``video``."""
    a = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f=220:d={seconds}"]
    if video:
        a += ["-f", "lavfi", "-i", f"color=c=black:s=320x180:d={seconds}:r=10"]
    a += ["-af", "volume=0.2,apulsator=hz=1.5"]
    if video:
        a += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest"]
    else:
        a += ["-c:a", "pcm_s16le"]
    subprocess.run(a + [str(path)], check=True)
    return path


def _pcm(p: Path, ss: float | None = None, t: float | None = None) -> bytes:
    a = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + ["-i", str(p)] + (["-t", str(t)] if t else [])
    return subprocess.run(a + ["-f", "s16le", "-ac", "2", "-ar", "48000", "-"], capture_output=True, check=True).stdout


def test_window_rules():
    scan = {"duration": 100.0, "speech_start": 42.0}
    assert mp.window(scan, None, 30) == {"start": 42.0, "seconds": 30.0, "duration": 100.0}  # most speech
    assert mp.window(scan, 0, 30)["start"] == 0.0
    assert mp.window(scan, 90, 30) == {"start": 90.0, "seconds": 10.0, "duration": 100.0}  # near the end: shorter
    assert mp.window(scan, 99.5, 30)["start"] == 97.0  # at least 3 s
    assert mp.window(scan, None, 500)["seconds"] == 100.0  # clamped to 120, then to the take
    assert mp.window({"duration": 20.0, "speech_start": 15.0}, None, 30)["start"] == 0.0


def test_filter_graph_without_window_is_unchanged():
    spec = music.make("dark-secret")
    g = music.filter_graph(2, 300.0, spec, [200.0, 200.0])
    assert "atrim=0:300.000,asetpts=PTS-STARTPTS," in g and g.count("atrim=") == 1  # the export's graph: one trim
    w = music.filter_graph(2, 300.0, spec, [200.0, 200.0], window=(120.0, 30.0))
    assert ",atrim=120.000:150.000,asetpts=PTS-STARTPTS," in w
    assert w.replace(",atrim=120.000:150.000,asetpts=PTS-STARTPTS", "") == g  # the only difference


@needs_ffmpeg
def test_preview_sounds_like_the_export(tmp_path):
    take = _tone(tmp_path / "take.wav")
    spec = music.make("dark-secret", auto=False)  # Manual: the classic graph, sample-exact (Auto: its own test)
    voice = ve.make("normalize", None, -16)
    r = mp.render(take, tmp_path / "out", start=25, seconds=10, voice=voice, music=spec, stem="w")
    assert r["start"] == 25.0 and r["seconds"] == 10.0 and r["exact"] and r["voice_mode"] == "normalize"
    assert abs(r["loudness"]["voice"]["lufs"] + 16) < 1.0  # the whole take's gain → -16 LUFS
    # the export: the whole take normalised, the whole music bed, then cut at the same window
    sc = ve.scan_take(take)
    norm = tmp_path / "norm.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(take), "-af", ve.normalize_filter(ve.normalize_plan(sc, -16, ve.NORM_TP), 48000),
                    "-c:a", "pcm_s24le", str(norm)], check=True)
    sp = dict(spec)
    e = dict(music.resolve("dark-secret")); e["dur"] = music.duration(e["path"])
    plan = music._playlist([e], 40.5)
    full = tmp_path / "full.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(norm)] + sum([["-i", x["path"]] for x in plan], [])
                   + ["-filter_complex", music.filter_graph(len(plan), 40.0, sp, [x["dur"] for x in plan]), "-map", "[aout]",
                      "-c:a", "pcm_s24le", "-ar", "48000", str(full)], check=True)
    import array
    a = array.array("h", _pcm(full, 25, 10)); b = array.array("h", _pcm(tmp_path / "out" / "w.mix.wav"))
    n = min(len(a), len(b))
    skip = 48000 * 2  # the first second: the ducking's sidechain settles (it starts fresh at the excerpt)
    num = sum((a[i] - b[i]) ** 2 for i in range(skip, n, 7))
    den = sum(a[i] ** 2 for i in range(skip, n, 7)) or 1
    assert num / den < 1e-4, f"preview differs from the export by {10 * __import__('math').log10(num / den + 1e-30):.1f} dB"
    assert any("Dark Secret" in x or "dark" in x.lower() for x in r["notes"])


def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        return json.loads(_NOPROXY.open(req, timeout=120).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


def _record(base: str, src: Path) -> str:
    t = _post(base + "/live/rec/start", {"ext": "mp4", "name": "take-mix"})
    req = urllib.request.Request(base + f"/live/rec/append?id={t['id']}", data=src.read_bytes(),
                                 headers={"Content-Type": "application/octet-stream"}, method="POST")
    _NOPROXY.open(req, timeout=30).read()
    _post(base + f"/live/rec/stop?id={t['id']}", {"sidecar": {"events": [{"t": 0, "beat": 1}], "duration": 30}})
    return t["name"]


@needs_ffmpeg
@needs_deck
def test_server_endpoint_uses_the_export_settings(tmp_path):
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    srv, base = _serve(LiveApp(proj))
    try:
        name = _record(base, _tone(tmp_path / "src.mp4", 30, video=True))
        prefs = {"voice": True, "voicePreset": "normalize", "voiceLufs": -14, "music": True, "musicTracks": "dark-secret", "musicLevel": -18}
        r = _post(base + "/live/export/mix-preview", {"recording": name, "seconds": 10, "start": 5, "prefs": prefs, "profile": "none"})
        assert r["ok"], r
        assert r["start"] == 5.0 and r["seconds"] == 10.0 and r["exact"] and not r["cached"]
        assert abs(r["loudness"]["voice"]["lufs"] + 14) < 1.0  # the loudness chosen on the page, not the saved one
        assert r["settings"]["music"]["level"] == -18.0
        for k in ("orig", "voice", "mix"):
            data = _NOPROXY.open(base + r["urls"][k], timeout=10).read()
            assert data[:4] == b"RIFF" and len(data) > 48000
        again = _post(base + "/live/export/mix-preview", {"recording": name, "seconds": 10, "start": 5, "prefs": prefs, "profile": "none"})
        assert again["cached"] and again["key"] == r["key"]
        prefs["musicLevel"] = -10  # any sound setting → a new render
        assert _post(base + "/live/export/mix-preview", {"recording": name, "seconds": 10, "start": 5, "prefs": prefs, "profile": "none"})["key"] != r["key"]
        # the page's settings were never saved
        saved = json.loads(_NOPROXY.open(base + "/live/prefs").read())
        assert saved.get("musicLevel") != -10
        bad = _post(base + "/live/export/mix-preview", {"recording": "nope.mp4"})
        assert not bad["ok"] and "not found" in bad["error"]
    finally:
        srv.shutdown()


@needs_browser
@needs_ffmpeg
@needs_deck
def test_export_page_listen_to_the_mix(tmp_path):
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    srv, base = _serve(LiveApp(proj))
    try:
        _record(base, _tone(tmp_path / "src.mp4", 30, video=True))
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-proxy-server", "--autoplay-policy=no-user-gesture-required"])
            pg = b.new_page(viewport={"width": 1500, "height": 950})
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.evaluate("() => window.studio.act('exportDlg')")
            pg.wait_for_selector("#exSecListen .mx-run", state="visible")
            pg.evaluate("() => { const p = window.studio.prefs(); p.voice = true; p.voicePreset = 'normalize'; p.music = true; p.musicTracks = 'dark-secret'; }")
            pg.select_option("#exMix .mx-len", "15")
            pg.click("#exMix .mx-run")
            pg.wait_for_selector("#exMix .mx-res", state="visible", timeout=90000)
            st = pg.evaluate("() => window.studio.exMix.state()")
            assert st["res"]["seconds"] == 15 and st["which"] == "mix"
            assert "LUFS" in pg.inner_text("#exMix .mx-meter") and "same as the export" in pg.inner_text("#exMix .mx-meter")
            # music is Auto (smart) by default: the readout and the section's header carry the Smart mix report
            assert re.search(r"Smart mix: music \d+ LU under voice, ducks \d+ dB, final -?[\d.]+ LUFS", pg.inner_text("#exMix .mx-smart"))
            assert "Smart mix" in pg.inner_text("#exSecListenSum")
            assert st["res"]["smart"]["music_lu_under_voice"] > 10
            srcs = pg.eval_on_selector_all("#exMix audio", "els => els.map(a => a.getAttribute('src'))")
            assert all(s and s.endswith(".wav") for s in srcs) and len(set(srcs)) == 3
            pg.click("#exMix .mx-ab button[data-k=voice]")
            assert pg.evaluate("() => window.studio.exMix.state().which") == "voice"
            # the Mix row (shared with Export → Background music): switch the music level to Manual → renders again
            pg.evaluate("() => window.studio.exMix.syncMix()")
            assert pg.is_visible("#exMix .mx-mix") and pg.input_value("#exMix .mx-mode") == "auto"
            key = st["res"]["key"]
            pg.select_option("#exMix .mx-mode", "manual")
            assert pg.evaluate("() => window.studio.prefs().musicAuto") is False and pg.input_value("#exMusicAuto") == "manual"
            pg.wait_for_function(f"() => window.studio.exMix.state().res.key !== '{key}'", timeout=90000)
            assert pg.evaluate("() => window.studio.exMix.state().res.smart") is None
            # a sound setting changes → it renders again by itself (Auto-update) with the new music level
            key = pg.evaluate("() => window.studio.exMix.state().res.key")
            pg.evaluate("() => { const r = document.getElementById('exMusicLevel'); r.value = '-24'; r.dispatchEvent(new Event('input')); }")
            pg.wait_for_function(f"() => window.studio.exMix.state().res.key !== '{key}'", timeout=90000)
            assert pg.evaluate("() => window.studio.exMix.state().res.settings.music.level") == -24
            b.close()
    finally:
        srv.shutdown()
