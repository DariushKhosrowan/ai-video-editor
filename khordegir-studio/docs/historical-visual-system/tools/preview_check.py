"""Phase 1.3 preview check: the real Studio server (server.js) → editor → stage.html iframe → history_map.

Copies examples/history-stage-smoke into a temp VIDEOS_ROOT, starts `node server.js` (needs `npm install` at the repo
root), opens /editor/?project=history-stage-smoke in Playwright Chromium with every non-localhost request aborted,
waits for the history_map load to finish, compares the preview camera with khordegir/history/stage_math.py and lists
console/page errors.  Run from khordegir-studio/:  python3 docs/historical-visual-system/tools/preview_check.py
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
STUDIO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(STUDIO))
from khordegir.history import stage_math as M
from playwright.sync_api import sync_playwright
ROOT = str(STUDIO.parent)
VIDEOS = tempfile.mkdtemp(prefix="hist-preview-")
shutil.copytree(STUDIO / "examples" / "history-stage-smoke", Path(VIDEOS) / "history-stage-smoke")
LOG = Path(VIDEOS) / "server.log"
PORT = 3917
env = dict(os.environ, PORT=str(PORT), VIDEOS_ROOT=VIDEOS)
srv = subprocess.Popen(["node", "server.js"], cwd=ROOT, env=env, stdout=open(LOG, "w"), stderr=subprocess.STDOUT)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/editor/", timeout=1); break
        except Exception:
            time.sleep(0.5)
    errors, external = [], []
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1600, "height": 1000})
        def route(r):
            if re.match(r"^https?://(127\.0\.0\.1|localhost)", r.request.url): return r.continue_()
            external.append(r.request.url); return r.abort()
        page.route("**/*", route)
        page.on("pageerror", lambda e: errors.append(("pageerror", str(e))))
        page.on("console", lambda m: errors.append(("console." + m.type, m.text, (m.location or {}).get("url", ""))) if m.type == "error" else None)
        page.goto(f"http://127.0.0.1:{PORT}/editor/?project=history-stage-smoke", wait_until="load")
        fr = None
        for _ in range(60):
            fr = next((f for f in page.frames if "/stage/stage.html" in f.url), None)
            if fr:
                try:
                    if fr.evaluate("() => !!(window.Stage && Stage.slide && Stage.slide.template === 'history_map' && Stage._historyCam && Stage._entrances != null)"): break
                except Exception: pass
            time.sleep(0.5)
        assert fr, "no stage iframe"
        state = fr.evaluate("() => ({tpl: Stage.slide.template, seed: Stage.slide._seed, hist: !!Stage.history, eng: Stage.history && Stage.history.engineVersion, dur: Stage._dur, sdur: Stage.slide.duration, ent: Stage._entrances, theme: Stage.theme.name, clip: Stage.theme.clip, motion: Stage.slide.motionPersonality, pacing: Stage.slide.pacing, sfps: Stage.fps, img: (document.querySelector('#stage img')||{}).src, label: [...document.querySelectorAll('#stage div')].map(d=>d.textContent).filter(t=>t==='Ford settlement').length})")
        print("stage state:", json.dumps(state))
        times = [0, 0.3, 1.0, 1.4, 2.0, 2.5, 4.0]
        cams = fr.evaluate("ts => { Stage.stop && Stage.stop(); return ts.map(t => { Stage.seek(t); return Stage._historyCam; }); }", times)
        vp = M.viewport(1920, 1080, 1600, 900)
        move = {"from": {"x": 0.5, "y": 0.5, "zoom": 1}, "to": {"x": 0.42, "y": 0.6, "zoom": 1.6}, "at_s": 0.3, "duration_s": 2.2, "ease": "slow_in_out"}
        dev = max(abs(c[k] - M.camera_at(t, move, vp)[k]) for t, c in zip(times, cams) for k in ("x", "y", "zoom"))
        print("camera max |preview - python| =", dev)
        fr.evaluate("() => Stage.seek(4.0)")
        page.screenshot(path=str(Path(VIDEOS) / "preview-editor.png")); print("screenshot:", Path(VIDEOS) / "preview-editor.png")
        b.close()
    print("external requests blocked:", len(external), sorted(set(re.sub(r'\?.*', '', u) for u in external))[:6])
    hist_err = [e for e in errors if "history" in json.dumps(e).lower()]
    print("console/page errors total:", len(errors)); [print("  ", e) for e in errors[:20]]
    print("history-related errors:", len(hist_err))
finally:
    srv.terminate(); srv.wait(timeout=10)
