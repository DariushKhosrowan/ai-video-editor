"""Export… sections fold (studio.js FOLD): each optional section is one header row — its switch + a one-line summary —
and shows its details only while switched on; the header (▸ button: click / Enter / Space) folds it by hand, remembered
per section in prefs.exSecOpen. Also the Smart mix controls inside Background music.

Needs Playwright + Chromium (`python3 -m playwright install chromium`); skipped otherwise."""
import os
import shutil
import threading
from pathlib import Path

import pytest

from khordegir.live import LiveApp

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
needs_deck = pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False
needs_browser = pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")


def _expanded(pg, sec):
    return pg.get_attribute(f"#{sec}Fold", "aria-expanded") == "true"


@needs_deck
@needs_browser
def test_sections_fold_with_their_switch_and_summaries_follow(tmp_path):
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings"))
    app = LiveApp(proj)
    app.recorder.folder.mkdir(parents=True, exist_ok=True)
    (app.recorder.folder / "t.webm").write_bytes(b"x")
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    errs = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-proxy-server"])
            pg = b.new_page(viewport={"width": 1400, "height": 950})
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/studio")
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.keyboard.press("Control+Shift+E")
            pg.wait_for_selector("#dlgExport[open]")
            # music is off by default: folded, details hidden, the header says Off
            assert not pg.is_checked("#exMusic") and not _expanded(pg, "exSecMusic")
            pg.wait_for_selector("#exMusicPick", state="hidden")
            assert pg.inner_text("#exSecMusicSum") == "Off"
            assert pg.get_attribute("#exSecMusicFold", "aria-controls") == "exSecMusicBody"
            # a section that is off stays folded even when its header is clicked
            assert pg.get_attribute("#exSecMusicFold", "aria-disabled") == "true"
            pg.click("#exSecMusicFold", force=True)
            assert not _expanded(pg, "exSecMusic") and pg.is_hidden("#exMusicPick")
            # switched on → unfolds, the summary shows its settings (Auto (smart) · Balanced · the track)
            pg.check("#exMusic")
            assert _expanded(pg, "exSecMusic")
            pg.wait_for_selector("#exMusicPick", state="visible")
            assert pg.inner_text("#exSecMusicSum").startswith("Auto (smart) · Balanced · ")
            # the Smart mix controls live in the Music section: Auto shows Strength, hides the manual level / duck
            assert pg.input_value("#exMusicAuto") == "auto" and pg.is_visible("#exMusicStrength") and pg.is_hidden("#exMusicLevel")
            pg.evaluate("() => { const r = document.getElementById('exMusicStrength'); r.value = '0'; r.dispatchEvent(new Event('input')); }")
            pg.wait_for_function("document.getElementById('exSecMusicSum').textContent.startsWith('Auto (smart) · Subtle')")
            assert pg.evaluate("window.studio.prefs().musicStrength") == "subtle"
            assert "Smart mix (Subtle)" in pg.inner_text("#exSummary")
            pg.select_option("#exMusicAuto", "manual")
            assert pg.inner_text("#exSecMusicSum").startswith("Manual · -14 dB · ducks 9 dB")
            assert pg.is_visible("#exMusicLevel") and pg.is_hidden("#exMusicStrength")
            assert pg.evaluate("window.studio.prefs().musicAuto") is False
            pg.select_option("#exMusicAuto", "auto")
            # folded by hand while on (click the header's button) → remembered, also after a reload
            pg.click("#exSecMusicFold")
            assert not _expanded(pg, "exSecMusic")
            pg.wait_for_selector("#exMusicPick", state="hidden")
            assert pg.evaluate("window.studio.prefs().exSecOpen.exSecMusic") is False
            assert pg.inner_text("#exSecMusicSum").startswith("Auto (smart) · Subtle")  # the summary stays
            pg.wait_for_timeout(1200)  # the prefs save a moment after a change
            pg.reload()
            pg.wait_for_function("window.studio && window.studio.ready", timeout=30000)
            pg.keyboard.press("Control+Shift+E")
            pg.wait_for_selector("#dlgExport[open]")
            assert pg.is_checked("#exMusic") and not _expanded(pg, "exSecMusic") and pg.is_hidden("#exMusicPick")
            # keyboard: Tab to the ▸ button (a keyboard-focused control keeps its keys in the floating panel), Enter / Space
            pg.focus("#exSecMusicFold")
            pg.keyboard.press("Shift+Tab")
            pg.keyboard.press("Tab")
            assert pg.evaluate("document.activeElement.id") == "exSecMusicFold"
            pg.keyboard.press("Enter")
            assert _expanded(pg, "exSecMusic")
            pg.wait_for_selector("#exMusicPick", state="visible")
            pg.keyboard.press("Space")
            assert not _expanded(pg, "exSecMusic")
            # the summary text in the header unfolds it too
            pg.click("#exSecMusicSum")
            assert _expanded(pg, "exSecMusic")
            # unchecked → folds; checked again → unfolds (a fold by hand is forgotten when it is switched)
            pg.click("#exSecMusicFold")
            pg.uncheck("#exMusic")
            assert not _expanded(pg, "exSecMusic") and pg.inner_text("#exSecMusicSum") == "Off"
            pg.wait_for_selector("#exMusicPick", state="hidden")
            pg.check("#exMusic")
            assert _expanded(pg, "exSecMusic")
            pg.wait_for_selector("#exMusicPick", state="visible")
            # the logo (on by default): open, summary follows its corner
            assert pg.is_checked("#exLogo") and _expanded(pg, "exSecLogo")
            pg.select_option("#exLogoPos", "tl")
            assert pg.inner_text("#exSecLogoSum").startswith("top left")
            pg.uncheck("#exLogo")
            pg.wait_for_selector("#exLogoPos", state="hidden")
            # a section without a switch (Extras) folds by hand only; its summary lists what is ticked
            assert not _expanded(pg, "exSecExtras") and pg.inner_text("#exSecExtrasSum") == "None"
            pg.click("#exSecExtrasFold")
            pg.check("#exStills")
            assert pg.inner_text("#exSecExtrasSum") == "contact sheet + PDF"
            # Upload + schedule: folded with its upload fields until it is ticked
            assert not _expanded(pg, "exSecPublish") and pg.is_hidden("#exPubWhen")
            assert pg.locator("#dlgExport .ex-fold-sec").count() >= 7
            b.close()
    finally:
        srv.shutdown()
    assert not errs, errs
