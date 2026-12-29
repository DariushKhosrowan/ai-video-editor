"""Self-setup (autosetup.py, browser.py, live.serve's port handling): the venv re-exec decision, the setup checklist,
"Installing…" answers while the background setup runs, port reuse / next free port, the Playwright auto-install +
fallback path, and the dictionary / TTS cache reset after an install. All mocked: no network, no pip, no browser."""
import errno
import json
import shutil
import socket
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from khordegir import autosetup, browser, dictionary as dic, live, offline_tts
from khordegir.live import LiveApp

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _get(url):
    try:
        r = _NOPROXY.open(url, timeout=20)
        return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


# ------------------------------------------------------------------ A. venv re-exec decision
@pytest.mark.parametrize("argv,env,inside,exists,missing,want", [
    (["live"], {}, False, True, [], "exec"),                         # system python + .venv → switch
    (["live"], {}, True, True, [], None),                            # already in a venv
    (["live"], {"KHORDEGIR_NO_VENV": "1"}, False, True, [], None),   # opt-out
    (["live"], {autosetup.GUARD: "1"}, False, True, [], None),       # loop guard
    (["live"], {}, False, False, ["wn"], "create"),                  # missing package → make the venv
    (["live"], {}, False, False, [], None),                          # nothing missing, no venv → stay
    (["setup"], {}, False, False, [], "create"),                     # setup always wants the venv
    (["setup", "--check"], {}, False, False, ["wn"], None),          # --check only reports
    (["lint", "x"], {}, False, False, ["wn"], None),                 # other commands never create it
    (["lint", "x"], {}, False, True, [], "exec"),                    # … but use one that exists
])
def test_reexec_target(argv, env, inside, exists, missing, want):
    assert autosetup.reexec_target(argv, env, inside_venv=inside, venv_exists=exists, missing=missing) == want


def test_maybe_reexec_execs_venv_python_with_guard(monkeypatch, tmp_path):
    v = tmp_path / "venv"; (v / "bin").mkdir(parents=True); (v / "bin" / "python").write_text("")
    monkeypatch.setenv("KHORDEGIR_VENV", str(v))
    monkeypatch.delenv("KHORDEGIR_NO_VENV", raising=False); monkeypatch.delenv(autosetup.GUARD, raising=False)
    monkeypatch.setattr(autosetup, "in_venv", lambda: False)
    calls = []
    monkeypatch.setattr(autosetup.os, "execve", lambda exe, args, env: calls.append((exe, args, env)))
    autosetup.maybe_reexec(["live", "proj"])
    exe, args, env = calls[0]
    assert exe == str(v / "bin" / "python") and args[1:] == ["-m", "khordegir", "live", "proj"] and env[autosetup.GUARD] == "1"


def test_maybe_reexec_stays_when_venv_cannot_be_created(monkeypatch, tmp_path):
    monkeypatch.setenv("KHORDEGIR_VENV", str(tmp_path / "nope"))
    monkeypatch.delenv(autosetup.GUARD, raising=False); monkeypatch.delenv("KHORDEGIR_NO_VENV", raising=False)
    monkeypatch.setattr(autosetup, "in_venv", lambda: False)
    monkeypatch.setattr(autosetup, "missing_packages", lambda: ["wn"])
    monkeypatch.setattr(autosetup, "create_venv", lambda log=print, python=None: False)
    monkeypatch.setattr(autosetup.os, "execve", lambda *a: pytest.fail("must not exec"))
    autosetup.maybe_reexec(["live"])  # returns: runs on the system Python


# ------------------------------------------------------------------ B. setup checklist
def _fake_setup(monkeypatch, state):
    """state: key → ok; installs flip them to True unless listed in state['_fail']."""
    s = autosetup.Setup(log=lambda m: None)
    fail = state.get("_fail", ())
    monkeypatch.setattr(s, "check_venv", lambda: state["venv"])
    monkeypatch.setattr(s, "check_packages", lambda: [] if state["packages"] else ["wn"])
    for k in ("dictionary", "voice", "browser"):
        monkeypatch.setattr(s, "check_" + k, (lambda k=k: state[k]))

    def inst(key):
        def f():
            if state[key]:  # like the real installs: nothing to do
                s._set(key, ok=True, state="ok", progress=1.0); return
            s._set(key, state="installing", progress=0.5)
            ok = key not in fail
            state[key] = ok
            s._set(key, ok=ok, state="ok" if ok else "failed", progress=1.0 if ok else 0.0)
        return f
    for k in ("packages", "dictionary", "voice", "browser"):
        monkeypatch.setattr(s, "install_" + k, inst(k))
    return s


def test_setup_check_only_reports(monkeypatch):
    s = _fake_setup(monkeypatch, {"venv": True, "packages": True, "dictionary": False, "voice": True, "browser": False})
    snap = s.check()
    got = {i["key"]: i["ok"] for i in snap["items"]}
    assert got == {"venv": True, "packages": True, "dictionary": False, "voice": True, "browser": False}
    text = autosetup.format_checklist(snap)
    assert "✓ Python packages" in text and "✗ Offline English dictionary" in text
    assert "dictionary --install" in text and "playwright install chromium chromium-headless-shell" in text


def test_setup_run_installs_missing_and_is_idempotent(monkeypatch):
    st = {"venv": True, "packages": False, "dictionary": False, "voice": False, "browser": False}
    s = _fake_setup(monkeypatch, st)
    snap = s.run()
    assert snap["ready"] and snap["message"] == "Ready" and all(i["ok"] for i in snap["items"])
    s2 = _fake_setup(monkeypatch, st)  # second run: nothing to install, no banner
    snap2 = s2.run()
    assert snap2["ready"] and snap2["message"] == "" and snap2["installed"] is False


def test_setup_failure_has_fix_hint(monkeypatch):
    s = _fake_setup(monkeypatch, {"venv": True, "packages": True, "dictionary": True, "voice": False, "browser": True,
                                  "_fail": ("voice",)})
    snap = s.run()
    v = next(i for i in snap["items"] if i["key"] == "voice")
    assert not snap["ready"] and v["state"] == "failed" and "voices --from" in v["hint"]
    assert snap["message"].startswith("Setup incomplete")


def test_setup_cmd_exit_codes(monkeypatch, capsys):
    monkeypatch.setattr(autosetup.Setup, "check", lambda self: (self._set("venv", ok=True), self.snapshot())[1])
    assert autosetup.setup_cmd(check_only=True) == 1
    assert "✗" in capsys.readouterr().out


def test_busy_and_progress_message(monkeypatch):
    s = autosetup.Setup(log=lambda m: None)
    s.running = True
    s._set("dictionary", state="installing", progress=0.4)
    assert s.busy("dictionary")
    assert s.snapshot()["message"] == "Setting up offline English dictionary… 40%"
    s._set("dictionary", state="failed")
    assert not s.busy("dictionary")


# ------------------------------------------------------------------ C. cache reset after install
def test_dictionary_install_resets_cache(monkeypatch):
    s = autosetup.Setup(log=lambda m: None)
    dic._wn["en"] = object()
    ready = {"v": False}
    monkeypatch.setattr(s, "check_dictionary", lambda: ready["v"])
    monkeypatch.setattr(autosetup, "_has_module", lambda n: True)

    def fake_install(log=print, parts=dic.ENGLISH_PARTS, progress=None):
        progress(0.5, "download"); ready["v"] = True
        return {}
    monkeypatch.setattr(dic, "install", fake_install)
    s.install_dictionary()
    assert s.items["dictionary"].ok and "en" not in dic._wn


def test_voice_install_resets_tts(monkeypatch):
    s = autosetup.Setup(log=lambda m: None)
    offline_tts._voice.update(path="/old.onnx", voice=object())
    ready = {"v": False}
    monkeypatch.setattr(s, "check_voice", lambda: ready["v"])
    monkeypatch.setattr(offline_tts, "piper_installed", lambda: True)
    monkeypatch.setattr(offline_tts, "install", lambda source=None, base_url=None, log=print, progress=None: ready.update(v=True))
    s.install_voice()
    assert s.items["voice"].ok and offline_tts._voice == {}


def test_retry_then_success(monkeypatch):
    monkeypatch.setattr(autosetup.time, "sleep", lambda s: None)
    n = {"i": 0}

    def flaky():
        n["i"] += 1
        if n["i"] < 3:
            raise OSError("connection reset")
        return "ok"
    assert autosetup._retry(flaky, tries=3, log=lambda m: None) == "ok" and n["i"] == 3


# ------------------------------------------------------------------ C. Installing… instead of an error
@pytest.fixture
def server(tmp_path, monkeypatch):
    if not (DECK / "video.yaml").is_file():
        pytest.skip("deck not present")
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(tmp_path / "dict"))
    monkeypatch.setenv("KHORDEGIR_PIPER_DIR", str(tmp_path / "piper"))
    monkeypatch.setenv("KHORDEGIR_KOKORO_DIR", str(tmp_path / "kokoro"))
    monkeypatch.setenv("KHORDEGIR_NO_KOKORO", "1")
    dic.reset()
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "img"))
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield app, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown(); srv.server_close()
    dic.reset()


def test_dict_and_tts_say_installing_while_setup_runs(server):
    app, url = server
    s = autosetup.Setup(log=lambda m: None)
    s.running = True
    s._set("dictionary", state="installing", progress=0.4)
    s._set("voice", state="installing", progress=0.1)
    app.setup = s
    code, j = _get(url + "/live/dict?word=remarkable")
    assert code == 503 and j["installing"] is True and "40%" in j["hint"]
    code, j = _get(url + "/live/tts?text=hello")
    assert code == 503 and j["installing"] is True
    code, j = _get(url + "/live/setup/status")
    assert code == 200 and j["running"] and j["message"].startswith("Setting up")
    code, j = _get(url + "/live/ping")
    assert j["app"] == "khordegir"
    s.running, s.finished = False, True
    s._set("dictionary", state="failed")
    code, j = _get(url + "/live/dict?word=remarkable")
    assert code == 503 and "installing" not in j and j["error"] == "not installed"


# ------------------------------------------------------------------ C. port in use
def _busy_socket():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(1)
    return s, s.getsockname()[1]


def _make_on(taken):
    def make(host, port):
        if port in taken:
            raise OSError(errno.EADDRINUSE, "Address already in use")
        return ("server", port)
    return make


def test_port_taken_by_other_program_picks_next(monkeypatch):
    monkeypatch.setattr(live, "khordegir_answers", lambda p, timeout=1.5: False)
    srv, running = live.bind_server(_make_on({8765, 8766}), "127.0.0.1", 8765)
    assert srv == ("server", 8767) and running is None


def test_port_taken_by_khordegir_is_reused(monkeypatch):
    monkeypatch.setattr(live, "khordegir_answers", lambda p, timeout=1.5: p == 8765)
    srv, running = live.bind_server(_make_on({8765}), "127.0.0.1", 8765)
    assert srv is None and running == 8765


def test_strict_port_raises(monkeypatch):
    monkeypatch.setattr(live, "khordegir_answers", lambda p, timeout=1.5: False)
    with pytest.raises(OSError):
        live.bind_server(_make_on({8765}), "127.0.0.1", 8765, strict=True)


def test_khordegir_answers_real_sockets(server):
    _, url = server
    assert live.khordegir_answers(int(url.rsplit(":", 1)[1]))
    s, port = _busy_socket()  # listens but never answers HTTP
    try:
        assert not live.khordegir_answers(port, timeout=0.3)
    finally:
        s.close()


def test_serve_reuses_running_server(server, monkeypatch, capsys):
    app, url = server
    port = int(url.rsplit(":", 1)[1])
    opened = []
    monkeypatch.setattr(live, "open_studio_window", lambda u: opened.append(u))
    assert live.serve(app.pdir, host="127.0.0.1", port=port, open_app=True, auto_setup=False) == 0
    assert "already running" in capsys.readouterr().out and opened == [f"http://127.0.0.1:{port}/studio"]


# ------------------------------------------------------------------ C. Playwright auto-install + fallback
class _Chromium:
    def __init__(self, fail_times, msg="BrowserType.launch: Executable doesn't exist at /x/headless_shell"):
        self.calls, self.fail_times, self.msg = [], fail_times, msg

    def launch(self, **kw):
        self.calls.append(kw)
        if len(self.calls) <= self.fail_times or kw.get("executable_path") == "/bad":
            raise Exception(self.msg)
        return "BROWSER"


class _PW:
    def __init__(self, ch):
        self.chromium = ch


@pytest.fixture
def fresh_install_state(monkeypatch):
    monkeypatch.setattr(browser, "_install_tried", {"done": False, "ok": False})


def test_launch_installs_once_then_retries(monkeypatch, fresh_install_state):
    ran = []
    monkeypatch.setattr(autosetup, "install_playwright_browsers", lambda log=print, **k: (ran.append(1), True)[1])
    ch = _Chromium(fail_times=1)
    logs = []
    assert browser.launch_chromium(_PW(ch), log=logs.append) == "BROWSER"
    assert ran == [1] and len(ch.calls) == 2 and any("installing it once" in m for m in logs)
    # a second missing browser in the same process does not download again
    ch2 = _Chromium(fail_times=99)
    monkeypatch.setattr(browser, "fallback_executables", lambda: [])
    with pytest.raises(RuntimeError, match="playwright install chromium"):
        browser.launch_chromium(_PW(ch2), log=logs.append)
    assert ran == [1]


def test_launch_falls_back_to_installed_chromium(monkeypatch, fresh_install_state):
    monkeypatch.setattr(autosetup, "install_playwright_browsers", lambda log=print, **k: False)
    monkeypatch.setattr(browser, "fallback_executables", lambda: ["/bad", "/usr/bin/chromium"])
    ch = _Chromium(fail_times=1)
    assert browser.launch_chromium(_PW(ch), log=lambda m: None) == "BROWSER"
    assert ch.calls[-1]["executable_path"] == "/usr/bin/chromium" and ch.calls[-1]["headless"] is True


def test_launch_other_errors_are_not_swallowed(monkeypatch, fresh_install_state):
    monkeypatch.setattr(autosetup, "install_playwright_browsers", lambda *a, **k: pytest.fail("must not install"))
    with pytest.raises(Exception, match="Target crashed"):
        browser.launch_chromium(_PW(_Chromium(fail_times=1, msg="Target crashed")))


def test_fallback_executables_newest_build_first(monkeypatch, tmp_path):
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(tmp_path))
    monkeypatch.setattr(browser.shutil, "which", lambda n: None)
    for b in ("1200", "1248", "1187"):
        p = tmp_path / f"chromium_headless_shell-{b}" / "chrome-linux" / "headless_shell"
        p.parent.mkdir(parents=True); p.write_text(""); p.chmod(0o755)
    got = [f for f in browser.fallback_executables() if str(tmp_path) in f]
    assert [Path(f).parts[-3] for f in got] == ["chromium_headless_shell-1248", "chromium_headless_shell-1200",
                                                 "chromium_headless_shell-1187"]


def test_reel_uses_the_healing_launcher():
    for mod in ("reel.py", "render.py", "stills.py"):
        src = (Path(autosetup.PKG_DIR) / mod).read_text()
        assert "launch_chromium(pw)" in src and "pw.chromium.launch(" not in src
