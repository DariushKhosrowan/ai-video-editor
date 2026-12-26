"""Export profiles (brand presets): language detection → profile, per-project override, profile = defaults layer
with project overrides on top, the watermark taken from the profile (Studio export + CLI), CRUD + import/export."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from khordegir import profiles as pf
from khordegir import watermark as wm


def _proj(tmp_path, name, yaml):
    p = tmp_path / name
    p.mkdir()
    (p / "video.yaml").write_text(yaml, encoding="utf-8")
    return p


def test_detection_from_text_and_language_field(tmp_path):
    assert pf.detect_text_language("چرا کریسمس در برخی کشورها ممنوع شد؟")[0] == "fa"
    assert pf.detect_text_language("Who really invented Christmas?")[0] == "en"
    fa = _proj(tmp_path, "fa", "title: ممنوعیت\nslides:\n  - say: این یک متن فارسی است که گوینده می‌خواند\n")
    en = _proj(tmp_path, "en", "title: Bones\nslides:\n  - say: Only one bone was left in the tomb\n")
    forced = _proj(tmp_path, "forced", "title: Bones\nlanguage: fa\nslides:\n  - say: English words but a Persian video\n")
    r = pf.resolve(fa)
    assert r["id"] == "khordegir" and r["auto"] and r["badge"] == "Auto: Khordegir (detected Persian)"
    assert pf.resolve(en)["id"] == "mazda-media"
    assert pf.resolve(forced)["id"] == "khordegir" and "project language" in pf.resolve(forced)["badge"]
    real = Path(__file__).resolve().parents[1] / "videos"
    if (real / "ensaf-mehrabani" / "video.yaml").is_file():
        assert pf.resolve(real / "ensaf-mehrabani")["id"] == "khordegir"
        assert pf.resolve(real / "who-really-invented-christmas")["id"] == "mazda-media"


def test_override_is_remembered_per_project_and_map_is_editable(tmp_path):
    en = _proj(tmp_path, "en", "title: Bones\nslides:\n  - say: Only one bone\n")
    other = _proj(tmp_path, "other", "title: Other\nslides:\n  - say: Another English video\n")
    pf.set_project_override(en, "khordegir")
    assert pf.resolve(en)["id"] == "khordegir" and not pf.resolve(en)["auto"]
    assert pf.resolve(other)["id"] == "mazda-media"
    assert json.loads(pf.store_path().read_text())["projects"][str(en.resolve())] == "khordegir"  # survives a restart
    pf.set_project_override(en, "auto")
    assert pf.resolve(en)["auto"]
    mine = pf.duplicate("mazda-media", "My English")
    pf.set_language("en", mine)
    assert pf.resolve(other)["id"] == mine


def test_layers_global_profile_project(tmp_path):
    en = _proj(tmp_path, "en", "title: Bones\nslides:\n  - say: Only one bone\n")
    glob = {"logo": True, "logoOpacity": 0.8, "logoPos": "tl", "exportQuality": "small"}
    eff, r = pf.effective_prefs(glob, en)
    assert eff["logo"] is True and eff["logoOpacity"] == 0.8 and eff["logoPos"] == "tl"  # profile defaults don't mask yours
    assert pf.effective_prefs(dict(glob, logo=False), en)[0]["logo"] is False  # logo on/off stays your choice
    fa = _proj(tmp_path, "fa", "title: ممنوعیت\nslides:\n  - say: این یک متن فارسی است\n")
    assert pf.effective_prefs(glob, fa)[0]["logo"] is False  # Khordegir has no logo yet: off, never the Mazda crest
    pf.set_override(en, "logoOpacity", 0.2)
    pf.set_override(en, "logo", False)
    eff, _ = pf.effective_prefs(glob, en)
    assert eff["logoOpacity"] == 0.2 and eff["logo"] is False
    pf.clear_overrides(en)
    assert pf.effective_prefs(glob, en)[0]["logo"] is True and pf.effective_prefs(glob, en)[0]["logoOpacity"] == 0.8


def test_watermark_from_profile_and_khordegir_placeholder(tmp_path):
    en = _proj(tmp_path, "en", "title: Bones\nslides:\n  - say: Only one bone\n")
    w = pf.watermark_for(pf.resolve(en)["profile"], en)
    assert w and Path(w["file"]) == wm.DEFAULT_LOGO.resolve()
    fa = _proj(tmp_path, "fa", "title: ممنوعیت\nslides:\n  - say: این یک متن فارسی است\n")
    assert pf.watermark_for(pf.resolve(fa)["profile"], fa) is None  # no Khordegir logo yet: never another brand's
    logo = tmp_path / "kh.png"
    shutil.copy(wm.DEFAULT_LOGO, logo)
    pf.set_logo("khordegir", logo.read_bytes(), ".png")
    w = pf.watermark_for(pf.resolve(fa)["profile"], fa)
    assert w and Path(w["file"]).parent.name == "profile-logos"


def test_crud_import_export_and_schema_defaults(tmp_path):
    pid = pf.create("Shorts brand", logoPos="tl", theme="viral-shorts")
    pf.rename(pid, "Shorts")
    data = pf.export_json(pid)
    assert data["profile"]["name"] == "Shorts" and data["profile"]["logoPos"] == "tl"
    new = pf.import_json(json.dumps(data))
    assert pf.load()["profiles"][new]["theme"] == "viral-shorts"
    pf.delete(pid)
    assert pid not in pf.load()["profiles"]
    with pytest.raises(ValueError):
        pf.delete("mazda-media")
    # an old file without the newer keys still loads, with defaults
    pf.store_path().write_text(json.dumps({"schema": 1, "profiles": {"old": {"name": "Old"}}}))
    old = pf.load()["profiles"]["old"]
    assert old["captionsDirection"] == "ltr" and old["resolution"] == "1920x1080"


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg")
def test_studio_export_and_cli_use_the_profile_logo(tmp_path, monkeypatch):
    from khordegir.live import LiveApp
    import khordegir.live as live
    en = _proj(tmp_path, "en", "title: Bones\nslides:\n  - say: Only one bone was left\n")
    app = LiveApp(en)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    rec = app.recorder.folder / "take-1.webm"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=1", "-c:a", "libopus", str(rec)], check=True)
    rec.with_name("take-1.beats.json").write_text(json.dumps({"events": [{"t": 0, "beat": 1}], "duration": 1, "project": str(en),
                                                              "source": "voice", "width": 0, "height": 0}))
    started = {}
    monkeypatch.setattr(app.jobs, "start_chain", lambda steps, cwd, extra=None, **k: started.setdefault("steps", steps) and "jid")
    info = app.export({"recording": "take-1.webm", "crisp": True, "prefs": {"logo": True}})
    args = started["steps"][0]["args"]
    assert "--logo" in args and str(wm.DEFAULT_LOGO.resolve()) in args and info["profile"].startswith("Auto: Mazda Podcast")
    assert args[args.index("--profile") + 1] == "none"
    pf.set_project_override(en, "khordegir")
    started.clear()
    app.export({"recording": "take-1.webm", "crisp": True})
    assert "--logo" not in started["steps"][0]["args"]  # Khordegir has no logo yet


try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False


@pytest.mark.skipif(not _HAVE_PW, reason="playwright not installed")
def test_export_page_profile_switcher_badge_and_override(tmp_path):
    import threading
    from khordegir.live import LiveApp
    from khordegir.project import PKG_DIR
    deck = PKG_DIR.parent / "videos" / "who-really-invented-christmas"
    if not (deck / "video.yaml").is_file():
        pytest.skip("deck not present")
    proj = tmp_path / deck.name
    shutil.copytree(deck, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", ".khordegir-cache"))
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-proxy-server"])
        pg = b.new_page(viewport={"width": 1400, "height": 900})
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(base + "/studio")
        pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
        pg.evaluate("window.studio.openExport()")
        pg.wait_for_function("document.querySelector('#exProfileBadge').textContent.length > 0")
        assert pg.inner_text("#exProfileBadge") == "Auto: Mazda Podcast (detected English)"
        pg.select_option("#exProfile", "khordegir")
        pg.wait_for_function("document.querySelector('#exProfileBadge').textContent.startsWith('Khordegir')")
        assert pf.resolve(proj)["id"] == "khordegir"
        pg.reload()
        pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
        pg.evaluate("window.studio.openExport()")
        pg.wait_for_function("document.querySelector('#exProfile').value === 'khordegir'")
        b.close()
    srv.shutdown()
    assert not errs, errs
