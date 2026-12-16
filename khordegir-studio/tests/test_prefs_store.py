"""Settings + last state: the versioned prefs store (merge, migration, atomic writes, import/export), session restore,
recent lists, and the timeline/recordings binding to the CURRENT project (a shared recordings folder must never show
another project's session or scenes).

The browser test needs Playwright + Chromium; it is skipped otherwise.
"""
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from khordegir import prefs_store as ps
from khordegir.live import LiveApp

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
OTHER = ROOT / "videos" / "who-really-invented-christmas"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file() or not (OTHER / "video.yaml").is_file(), reason="decks not present")
needs_ff = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")


def _copy(src, tmp_path, name=None):
    dst = tmp_path / (name or src.name)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "studio-prefs.json"))
    return dst


def _get(url):
    return json.loads(_NOPROXY.open(url, timeout=20).read())


def _until(fn, timeout=10.0):
    """Poll: the page saves a moment after a change, and the browser can queue the request behind the stage's assets."""
    end = time.time() + timeout
    while True:
        try:
            if fn():
                return True
        except (KeyError, TypeError):
            pass
        if time.time() > end:
            return False
        time.sleep(0.1)


def _post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        return json.loads(_NOPROXY.open(req, timeout=20).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


# ------------------------------------------------------------------ merge + migration
def test_merge_defaults_never_overwrites_user_values():
    user = {"musicTracks": "km-angevin-b", "music": False, "logoOpacity": 0, "keys": {"next": "n"}, "future": {"x": 1}}
    d = {"musicTracks": "dark-secret", "music": True, "logoOpacity": 0.35, "logoPos": "br", "keys": {"next": "", "prev": "p"}}
    m = ps.merge_defaults(user, d)
    assert m["musicTracks"] == "km-angevin-b" and m["music"] is False and m["logoOpacity"] == 0  # falsy user values kept
    assert m["logoPos"] == "br" and m["keys"] == {"next": "n", "prev": "p"} and m["future"] == {"x": 1}
    assert user == {"musicTracks": "km-angevin-b", "music": False, "logoOpacity": 0, "keys": {"next": "n"}, "future": {"x": 1}}  # pure
    # the server's defaults: every tool's keys present
    sd = ps.server_defaults()
    for k in ("logo", "logoPos", "voice", "voicePreset", "music", "musicTracks", "exportQuality"):
        assert k in sd


def test_migrate_v0_flat_and_v1_wrapped():
    v0 = {"fs": 60, "mbps": 12, "musicTracks": ["strain", " moon "], "voiceStrength": 0.4, "custom": "kept"}
    m = ps.migrate(v0)
    assert m["schema"] == ps.SCHEMA and m["prefs"]["fs"] == 60 and m["prefs"]["custom"] == "kept"
    assert m["prefs"]["mbps"] == 0 and m["prefs"]["musicTracks"] == "strain,moon" and m["prefs"]["voiceAiMix"] == 40
    assert ps.migrate({"mbps": 12, "perfV": 1})["prefs"]["mbps"] == 12  # the page already migrated it: a real 12 stays
    v1 = {"schema": 1, "savedAt": 5, "prefs": {"musicTracks": ["a"], "voiceStrength": 0.5, "voiceAiMix": 70}}
    m = ps.migrate(v1)
    assert m["savedAt"] == 5 and m["prefs"]["musicTracks"] == "a" and m["prefs"]["voiceAiMix"] == 70  # set value wins
    assert ps.migrate(None) == {"schema": ps.SCHEMA, "savedAt": 0.0, "prefs": {}}
    assert ps.migrate(ps.migrate(v0)) == ps.migrate(v0)  # idempotent


# ------------------------------------------------------------------ atomic files
def test_atomic_write_keeps_backup_and_survives_a_failed_write(tmp_path, monkeypatch):
    f = tmp_path / "cfg" / "prefs.json"
    ps.atomic_write_json(f, {"a": 1})
    ps.atomic_write_json(f, {"a": 2})
    assert json.loads(f.read_text()) == {"a": 2} and json.loads((tmp_path / "cfg" / "prefs.json.bak").read_text()) == {"a": 1}
    real = os.replace

    def boom(a, b):
        if str(b) == str(f):
            raise OSError("disk full")
        return real(a, b)
    monkeypatch.setattr(ps.os, "replace", boom)
    with pytest.raises(OSError):
        ps.atomic_write_json(f, {"a": 3})
    monkeypatch.setattr(ps.os, "replace", real)
    assert json.loads(f.read_text()) == {"a": 2}  # the old file is untouched
    assert not [p for p in f.parent.iterdir() if p.suffix == ".tmp"]  # no temp file left behind
    f.write_text("{ half a fi")  # a torn file (old file system, power cut): the backup is read instead
    assert ps.read_json(f) in ({"a": 1}, {"a": 2})


def test_store_roundtrip_import_export_reset_and_legacy_import(tmp_path):
    st = ps.PrefsStore(tmp_path / "cfg")
    legacy = tmp_path / "studio-prefs.json"
    legacy.write_text(json.dumps({"musicTracks": "km-healing", "music": True, "mbps": 12}))
    p = st.get(legacy)  # first start after the update: the project's old file is imported once
    assert p["musicTracks"] == "km-healing" and p["music"] is True and p["mbps"] == 0 and p["logoPos"] == "br"
    assert json.loads(st.prefs_file.read_text())["schema"] == ps.SCHEMA
    legacy.write_text(json.dumps({"musicTracks": "strain"}))
    assert st.get(legacy)["musicTracks"] == "km-healing"  # not imported again
    st.save({"fs": 70, "musicTracks": "moon"}, saved_at=123.0)
    assert st.load()["savedAt"] == 123.0 and st.get()["fs"] == 70
    doc = st.export_doc()
    assert doc["app"] == "khordegir-studio" and doc["prefs"]["musicTracks"] == "moon"
    st.reset()
    assert st.get()["musicTracks"] == "dark-secret"
    st.import_doc(doc)
    assert st.get()["musicTracks"] == "moon"
    st.import_doc({"fs": 40})  # an old flat file imports too (migrated)
    assert st.get()["fs"] == 40
    with pytest.raises(ValueError):
        st.import_doc({"app": "something-else", "prefs": {}})
    with pytest.raises(ValueError):
        st.import_doc(["nope"])


def test_recent_dedupes_caps_prunes_and_clears(tmp_path):
    st = ps.PrefsStore(tmp_path / "cfg")
    projs = []
    for i in range(12):
        d = tmp_path / f"p{i}"; d.mkdir(); (d / "video.yaml").write_text("slides: []")
        projs.append(d); st.touch_recent("project", d)
    st.touch_recent("project", projs[3])  # moves to the top, no duplicate
    r = st.recent()
    assert len(r) == ps.RECENT_MAX and r[0]["path"] == str(projs[3].resolve()) and len({x["path"] for x in r}) == len(r)
    take = projs[3] / "t.mp4"; take.write_bytes(b"x")
    st.touch_recent("recording", take, project=projs[3])
    shutil.rmtree(projs[11])
    r = st.recent()
    assert str(projs[11].resolve()) not in {x["path"] for x in r} and any(x["kind"] == "recording" for x in r)
    assert st.last_project() == projs[3].resolve()
    st.save_snapshot(projs[3], {"beat": 7, "recording": "t.mp4", "dialog": "export", "isRecording": True})
    snap = st.snapshot(projs[3])
    assert snap["beat"] == 7 and snap["dialog"] == "export" and "isRecording" not in snap  # never mid-recording state
    st.clear_recent()
    assert st.recent() == []


# ------------------------------------------------------------------ server: restore + current-project binding
@needs_deck
def test_server_restores_beat_shares_prefs_and_mirrors_for_the_editor(tmp_path):
    a = _copy(DECK, tmp_path)
    app = LiveApp(a)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert _post(base + "/live/prefs", {"musicTracks": "km-healing", "logo": False, "savedAt": 1000.0})["ok"]
        got = _get(base + "/live/prefs")
        assert got["musicTracks"] == "km-healing" and got["savedAt"] == 1000.0 and got["voicePreset"] == "podcast"
        assert json.loads((a / "studio-prefs.json").read_text())["logo"] is False  # mirror for the slide editor
        for _ in range(4):
            _post(base + "/live/go", {"action": "next"})
        time.sleep(1.4)  # the beat is saved a second after the last press
        st = _get(base + "/live/state")
        assert st["snapshot"]["beat"] == 5 and st["recent"][0]["path"] == str(a.resolve())
        assert _post(base + "/live/state", {"dialog": "export", "prefsTab": "music"})["ok"]
    finally:
        srv.shutdown()
    app2 = LiveApp(a)  # "next launch"
    assert app2.state.beat == 5 and app2.store.snapshot(a)["dialog"] == "export"
    assert app2.prefs()["musicTracks"] == "km-healing"
    b = _copy(OTHER, tmp_path)
    assert LiveApp(b).prefs()["musicTracks"] == "km-healing"  # one store for every project


@needs_deck
@needs_ff
def test_shared_recordings_folder_shows_only_the_current_project(tmp_path):
    shared = tmp_path / "shared-recordings"
    shared.mkdir()
    a, b = _copy(DECK, tmp_path), _copy(OTHER, tmp_path)

    def part(name, project, beats=True):
        f = shared / name
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=200:d=2", "-c:a", "aac", str(f)], check=True)
        if beats:
            f.with_name(f.stem + ".beats.json").write_text(json.dumps({"project": str(project.resolve()), "duration": 2,
                                                                         "events": [{"t": 0, "beat": 3}, {"t": 1, "beat": 4}]}))
        return f
    part("a-1.mp4", a)
    (shared / "sa.session.json").write_text(json.dumps({"name": "sa", "segments": [{"name": "a-1.mp4", "duration": 2}], "flags": []}))
    time.sleep(0.05)
    part("b-1.mp4", b)  # the NEWEST session in the folder belongs to the other project
    (shared / "sb.session.json").write_text(json.dumps({"name": "sb", "project": str(b.resolve()), "segments": [{"name": "b-1.mp4", "duration": 2}], "flags": []}))
    app = LiveApp(a)
    app.recorder.folder = shared
    assert app.recorder.last_session()["name"] == "sa"  # used to return sb: another video's session in a's timeline
    names = {r["name"] for r in app.recordings()}
    assert {"a-1.mp4", "sa.session.json"} <= names and not {"b-1.mp4", "sb.session.json"} & names
    tl = app.recorder.timeline_part("a-1.mp4")
    from khordegir.provenance import project_id  # the cache is namespaced by project in a shared folder
    assert tl["project"] == str(a.resolve()) and [e["beat"] for e in tl["events"]] == [3, 4]
    assert str(shared / "a-1.mp4") in json.loads((shared / ".timeline" / project_id(a) / "a-1.mp4.json").read_text())["stamp"]  # path-keyed cache
    with pytest.raises(FileNotFoundError, match="another project"):
        app.recorder.timeline_part("b-1.mp4")
    with pytest.raises(ValueError, match="another project"):
        app.export({"recording": "b-1.mp4"})
    # a session saved from a's studio records its project
    app.recorder.save_session({"name": "new", "segments": []})
    assert json.loads((shared / "new.session.json").read_text())["project"] == str(a.resolve())
    # replacing a part with another file of the same name rebuilds its cached waveform
    time.sleep(0.02)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=200:d=3", "-c:a", "aac", str(shared / "a-1.mp4")], check=True)
    assert abs(app.recorder.timeline_part("a-1.mp4")["duration"] - 3) < 0.2


@needs_deck
def test_open_recent_switches_project_only_from_the_list(tmp_path):
    a, b = _copy(DECK, tmp_path), _copy(OTHER, tmp_path / "elsewhere")
    LiveApp(b)  # b was opened once (it is in the recent list) — it is not next to a
    app = LiveApp(a)
    with pytest.raises(ValueError):
        app.open_recent(str(tmp_path))  # not in the list
    app.open_recent(str(b))
    assert app.pdir == b.resolve() and app.store.state()["lastProject"] == str(b.resolve())
    assert ps.PrefsStore().last_project() == b.resolve()  # `khordegir studio` with no project reopens it


# ------------------------------------------------------------------ browser: restore after reload
@needs_deck
@needs_browser
def test_studio_restores_dialog_and_lists_recent(tmp_path):
    a = _copy(DECK, tmp_path)
    app = LiveApp(a)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    (app.recorder.folder / "t1.webm").write_bytes(b"x")
    (app.recorder.folder / "t2.webm").write_bytes(b"x")
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--no-proxy-server"])
            pg = br.new_page(viewport={"width": 1400, "height": 900})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.keyboard.press("ArrowRight"); pg.keyboard.press("ArrowRight")
            pg.keyboard.press("Control+Shift+E")
            pg.wait_for_selector("#dlgExport[open]")
            pg.select_option("#exRec", "t1.webm")  # not the newest take
            assert _until(lambda: app.store.snapshot(a).get("recording") == "t1.webm" and app.store.snapshot(a).get("beat") == 3)
            pg.close()  # (two studio tabs would share the browser's 6 connections with their live event streams)
            # a fresh page (= the app started again): the Export page is back, with the same recording, on beat 3
            pg2 = br.new_page(viewport={"width": 1400, "height": 900})
            pg2.on("pageerror", lambda e: errs.append(str(e)))
            pg2.goto(base + "/studio")
            pg2.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg2.wait_for_selector("#dlgExport[open]")
            assert pg2.input_value("#exRec") == "t1.webm" and pg2.is_checked("#exSrcPick")
            assert pg2.evaluate("window.studio.beat") == 3
            pg2.keyboard.press("Escape")
            assert _until(lambda: app.store.snapshot(a).get("dialog") == "")
            pg2.evaluate("window.studio.act('openRecent')")
            pg2.wait_for_selector("#dlgList[open]")
            body = pg2.inner_text("#listBody")
            assert "PROJECTS" in body.upper() and a.name in body and "Clear recent" in body
            # Preferences: export / import / reset controls exist
            assert pg2.locator("#prefsExport").count() == 1 and pg2.locator("#prefsImport").count() == 1
            br.close()
    finally:
        srv.shutdown()
    assert not errs, errs
