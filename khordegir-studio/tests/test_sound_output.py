"""Studio-wide Sound output device (Preferences → Recording) + per-feature overrides (Pronunciation output, the vibe's
"Same as Studio sound"), the server path for clips the page can't route, and the dictionary.js side of the 🌐 v2
(accent, variants, "busy" — never "offline" — on a rate limit, pronunciations through the Studio output)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from khordegir import audio_out, vibe_server
from khordegir.project import PKG_DIR

HERE = Path(__file__).resolve().parent
LIVE_UI = PKG_DIR / "live_ui"
DECK = HERE.parent / "videos" / "english-convey-video1"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _node(script, arg):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    r = subprocess.run([node, str(HERE / script), str(arg)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(scope="module")
def so():
    return _node("sound_output.cjs", LIVE_UI)


@pytest.fixture(scope="module")
def pv():
    return _node("pron_v2.cjs", LIVE_UI / "dictionary.js")


# ---------------------------------------------------------------- sound-output.js
def test_default_is_system_default_and_pronunciation_follows_the_studio(so):
    d = so["defaults"]
    assert d["studio"] == {"mode": "browser", "browserId": ""}
    assert d["pron"]["own"] is False and d["pronUndef"]["own"] is False  # "Same as Studio sound" by default
    assert any("Laptop speakers" in x for x in d["list"]) and "USB Speaker" in d["list"]


def test_pronunciation_override_and_studio_output(so):
    o = so["override"]
    assert o["pronPlayed"] == [{"src": "blob:1", "sink": "dev-usb"}]  # Same as Studio sound → the USB speaker
    assert o["ownDefault"] == {"src": "blob:2", "sink": ""}  # its own pick (System default) wins


def test_vibe_keeps_its_own_choice_or_follows_the_studio(so):
    assert so["vibe"]["own"] == {"value": "", "label": "", "own": True}
    assert so["vibe"]["same"]["value"] == "browser:dev-usb" and so["vibe"]["same"]["own"] is False


def test_hidden_laptop_speakers_are_listed_and_forced_on_pick(so):
    h = so["hidden_speakers"]
    assert h["listed"] and h["plan"]["mode"] == "enable" and h["enabled"] == ["studio"]
    assert h["played"] == [{"src": "blob:3", "sink": ""}]  # meanwhile on System default, never silent
    assert so["real_speakers"]["played"] == [{"src": "blob:4", "sink": "dev-spk"}]


def test_server_path_where_the_page_cannot_route(so):
    s = so["server_path"]
    assert s["plan"] == {"mode": "server", "sink": "khordegir_speakers"} and s["played"] == 0
    assert s["posts"] == ["/live/audio/play?sink=khordegir_speakers&feature=pron"]
    assert so["unreachable"]["unreachable"] is True


def test_every_media_element_follows_but_vibe_and_muted_are_left_alone(so):
    p = so["install"]["played"]
    assert p[0] == {"src": "/preview.wav", "sink": "dev-usb"}
    assert p[1]["sink"] == "" and p[2]["sink"] == ""  # vibe's own element, the muted camera preview
    assert p[3] == {"src": "/word.ogg", "sink": ""}  # data-sound-feature="pron" with its own System default
    assert so["ctx"]["sink"] == "dev-usb"  # AudioContexts (chime, stage sound effects)


def test_stage_frame_sound_effects_follow_without_touching_the_stage_engine(so):
    f = so["frame"]
    assert f["hooked"] is True and f["again"] is True and f["isAC"] is True and f["cross"] is False
    assert f["sink"] == "dev-usb"  # an AudioContext the stage makes after the Studio hooked its frame
    assert "KhordegirSound" not in (LIVE_UI.parent / "stage" / "sfx.js").read_text(encoding="utf-8")  # viral-v1 / v2 locks hold


def test_refused_or_missing_device_falls_back_quietly(so):
    assert so["refused"]["played"][0]["sink"] == "" and "System default" in so["refused"]["notes"][0]
    assert so["missing"]["t"]["missing"] is True and so["missing"]["t"]["plan"]["browserId"] == ""


def test_sound_output_never_touches_the_recording():
    code = re.sub(r"/\*[\s\S]*?\*/|//[^\n]*", "", (LIVE_UI / "sound-output.js").read_text())
    for bad in ("getUserMedia", "createMediaStreamDestination", "captureStream", "MediaRecorder", "getDisplayMedia"):
        assert bad not in code


def test_prefs_ui_defaults_and_reset_sections():
    html = (LIVE_UI / "studio.html").read_text()
    js = (LIVE_UI / "studio.js").read_text()
    rec = html[html.index('<section data-pane="recording"'):]
    rec = rec[: rec.index("</section>")]
    assert 'id="pSoundOut"' in rec and 'id="pSoundSpkNext"' in rec and "Still silent? Try the next way" in rec
    dic = html[html.index('class="dict-prefs"'):]
    dic = dic[: dic.index("</fieldset>")]
    assert 'id="pDictPronOut"' in dic and '<option value="@studio">Same as Studio sound</option>' in dic and 'id="pDictAccent"' in dic
    assert html.index("vibe-music.js") < html.index("sound-output.js") < html.index("studio.js?")
    assert 'soundOut: "", soundOutLabel: ""' in js and 'dictPronOut: "@studio"' in js and 'dictPronAccent: "us"' in js
    keys = js[js.index("const SECTION_KEYS"):]
    assert '"dictPronAccent", "dictPronOut", "dictPronOutLabel"' in keys[:2000] and '"soundOut", "soundOutLabel"' in keys[:2000]
    assert '<option value="@studio">Same as Studio sound</option>' in js  # the vibe picker's option
    assert "el.__ksSkip = true" in (LIVE_UI / "vibe-music.js").read_text()


# ---------------------------------------------------------------- server path: /live/audio/play
class _Proc:
    def __init__(self, data=b""):
        import io
        self.stdout = io.BytesIO(data)
        self.stdin = io.BytesIO()
        self.written = b""
        self._done = False

        class _In:
            def __init__(s):
                s.buf = b""

            def write(s, b):
                s.buf += b

            def close(s):
                pass
        self.stdin = _In()

    def wait(self, timeout=0):
        return 0

    def poll(self):
        return 0

    def kill(self):
        pass


def test_play_clip_decodes_into_the_sink_only():
    pl = {}

    def dec(path):
        assert Path(path).read_bytes() == b"OggS-clip"
        return _Proc(b"\x01\x02" * 1000)

    def player(sink):
        pl["sink"] = sink
        pl["p"] = _Proc()
        return pl["p"]
    r = vibe_server.play_clip(b"OggS-clip", "khordegir_speakers", spawn_decoder=dec, spawn_player=player, wait=True)
    assert r == {"ok": True, "sink": "khordegir_speakers"} and pl["sink"] == "khordegir_speakers" and len(pl["p"].stdin.buf) == 2000
    assert vibe_server.play_clip(b"x", "alsa_input.pci.analog-stereo.monitor", spawn_decoder=dec, spawn_player=player)["ok"] is False
    assert vibe_server.play_clip(b"", "", spawn_decoder=dec, spawn_player=player)["ok"] is False
    assert audio_out.valid_sink("") and not audio_out.valid_sink("a;rm -rf") and not audio_out.valid_sink("x", ["y"])


@pytest.fixture
def server(tmp_path, monkeypatch):
    if not (DECK / "video.yaml").is_file():
        pytest.skip("deck not present")
    from khordegir.live import LiveApp
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(tmp_path / "dict"))
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "img"))
    srv = LiveApp(proj).make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _post(url, data):
    req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/octet-stream"})
    try:
        r = _NOPROXY.open(req, timeout=30)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_audio_play_endpoint_only_plays_into_listed_sinks(server, monkeypatch):
    monkeypatch.setattr(audio_out, "outputs", lambda: {"outputs": [{"id": "pulse:spk", "sink": "khordegir_speakers"}]})
    got = []
    monkeypatch.setattr(vibe_server, "play_clip", lambda data, sink: got.append((data, sink)) or {"ok": True, "sink": sink})
    code, j = _post(server + "/live/audio/play?sink=khordegir_speakers&feature=pron", b"OggS")
    assert code == 200 and j["ok"] and got == [(b"OggS", "khordegir_speakers")]
    code, j = _post(server + "/live/audio/play?sink=alsa_input.mic.monitor", b"OggS")
    assert code == 400 and not j["ok"] and len(got) == 1


# ---------------------------------------------------------------- dictionary.js: accent, variants, busy, routing
def test_accent_is_sent_and_defaults_to_us(pv):
    assert "accent=us" in pv["accent_default"]["url"] and pv["accent_default"]["accent"] == "us"
    assert "accent=uk" in pv["accent_uk"]


def test_rate_limit_says_busy_not_offline(pv):
    msgs = " ".join(pv["ratelimited"]["status"])
    assert "busy" in msgs and "try again" in msgs and "offline or slow" not in msgs and not pv["ratelimited"]["bad"]
    assert pv["ratelimited_pref"]["tts"] == 1 and "busy" in pv["ratelimited_pref"]["status"][0]  # the setting still falls back


def test_variants_are_offered_and_playable(pv):
    v = pv["variants"]
    assert v["calls"][1].endswith("variant=v1&timeout=10")
    assert "(noun · US)" in v["status"][1] and "2 recordings" in v["status"][1] and "(verb · US)" in v["status"][3]
    assert [e["variant"] for e in v["events"]] == ["n1", "v1"]


def test_pronunciations_go_through_the_studio_output(pv):
    assert pv["routed"] == ["pron", "pron"]  # 🌐 and the offline voice
