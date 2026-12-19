"""Editor crash recovery in a real browser: an unsaved edit is autosaved (browser + server), the tab dies, the editor
opens again and offers "Restore unsaved changes from <time>?"; Restore brings the edit back, Save clears the draft."""
import json
import os
import shutil
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
pytestmark = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1" or not shutil.which("node")
                                or not (REPO / "node_modules" / "express").exists(), reason="needs playwright, node and node_modules")


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


@pytest.fixture
def server(tmp_path):
    videos = tmp_path / "videos"
    proj = videos / "demo"
    proj.mkdir(parents=True)
    (proj / "video.yaml").write_text("title: Demo\ntheme: khordegir-dark\nslides:\n  - template: title\n    say: hello world\n    title: First\n",
                                     encoding="utf-8")
    port = _free_port()
    env = dict(os.environ, PORT=str(port), HOST="127.0.0.1", VIDEOS_ROOT=str(videos), NO_PROXY="127.0.0.1,localhost")
    p = subprocess.Popen(["node", str(REPO / "server.js")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    end = time.time() + 60  # node + express cold start can be slow on a busy machine
    while True:
        try:
            if opener.open(base + "/api/health", timeout=2).status == 200:
                break
        except OSError:
            assert p.poll() is None, "server.js exited"
            assert time.time() < end, "server.js did not start"
            time.sleep(0.2)
    yield {"base": base, "proj": proj, "open": opener}
    p.kill()
    p.wait(timeout=10)


def test_unsaved_edit_survives_a_tab_crash_and_is_offered_back(server):
    base, proj, op = server["base"], server["proj"], server["open"]
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-proxy-server"])
        try:
            ctx = b.new_context()
            page = ctx.new_page()
            page.goto(base + "/editor/?project=demo")
            page.wait_for_function("() => window.khordegirEditorAutosave && window.khordegirEditorAutosave.project === 'demo'", timeout=30000)
            # an edit through the editor's own path (state + setDirty) — like typing in the inspector
            page.evaluate("""() => {
                const sel = document.getElementById('themeSelect');
                const opt = [...sel.options].find((o) => o.value !== sel.value);
                sel.value = opt.value; sel.dispatchEvent(new Event('change'));
                return opt.value; }""")
            theme = page.evaluate("() => document.getElementById('themeSelect').value")
            page.wait_for_timeout(1800)  # the debounced server write
            d = json.loads(op.open(base + "/api/projects/demo/draft").read())
            assert d["draft"] and d["draft"]["data"]["theme"] == theme
            assert (proj / ".khordegir-drafts" / "editor.json").is_file()
            ctx.close()  # the tab / browser dies without saving

            ctx2 = b.new_context()  # a fresh profile: only the server copy exists
            page = ctx2.new_page()
            page.goto(base + "/editor/?project=demo")
            page.wait_for_selector("#draftRecovery:not([hidden])", timeout=30000)
            txt = page.inner_text("#draftRecoveryText")
            assert "Restore unsaved changes from" in txt or "بازیابی تغییرات ذخیره‌نشده" in txt
            page.click("#draftRestore")
            assert page.evaluate("() => document.getElementById('themeSelect').value") == theme
            assert page.evaluate("() => !document.getElementById('dirtyBadge').classList.contains('hidden')")
            # Save: video.yaml has the edit, the draft is gone, no offer on the next open
            page.click("#btnSave")
            page.wait_for_function("() => document.getElementById('dirtyBadge').classList.contains('hidden')", timeout=15000)
            page.wait_for_timeout(500)
            assert f"theme: {theme}" in (proj / "video.yaml").read_text(encoding="utf-8")
            assert json.loads(op.open(base + "/api/projects/demo/draft").read())["draft"] is None
            page.reload()
            page.wait_for_function("() => window.khordegirEditorAutosave && window.khordegirEditorAutosave.project === 'demo'", timeout=30000)
            page.wait_for_timeout(800)
            assert page.evaluate("() => { const e = document.getElementById('draftRecovery'); return !e || e.hidden; }")
        finally:
            b.close()
