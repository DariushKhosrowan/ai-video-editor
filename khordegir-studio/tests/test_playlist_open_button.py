"""Playlists dialog: each episode with a folder has a ▶ Open button that switches the Studio to it."""
from pathlib import Path

JS = (Path(__file__).resolve().parents[1] / "khordegir" / "live_ui" / "studio.js").read_text(encoding="utf-8")


def test_playlist_rows_have_open_button():
    assert 'class="pl-go" data-go' in JS
    assert 'class="pl-here"' in JS  # the open episode is marked instead


def test_open_button_switches_project():
    i = JS.index('li.querySelector("[data-go]")')
    assert '"/live/open"' in JS[i:i + 800] and "location.reload()" in JS[i:i + 800]
