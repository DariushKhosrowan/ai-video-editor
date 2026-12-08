"""`khordegir live`: shared beat state + stdlib sync server (stage + presenter prompter, one keypress)."""
import json
import threading
import urllib.request
from pathlib import Path

import pytest

from khordegir.live import LiveApp, LiveState, build_beats
from khordegir.project import PKG_DIR, load_project

_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never route localhost via a proxy
ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"


def test_state_next_prev_clamps_and_blank():
    s = LiveState(3)
    assert s.snapshot()["beat"] == 1
    assert s.apply("prev")["beat"] == 1          # clamp at start, no change
    seq0 = s.seq
    assert s.apply("next")["beat"] == 2
    assert s.seq == seq0 + 1
    s.apply("next"); s.apply("next")
    assert s.beat == 3                            # clamp at end
    assert s.apply("blank")["blank"] is True
    s.apply("prev")
    assert s.beat == 2 and s.blank is False       # moving un-blanks the stage
    assert s.apply("goto", 99)["beat"] == 3
    assert s.apply("first")["beat"] == 1
    with pytest.raises(ValueError):
        s.apply("explode")


def test_subscribers_all_receive_same_beat():
    s = LiveState(5)
    a, b = s.subscribe(), s.subscribe()
    s.apply("next")
    assert a.get_nowait()["beat"] == b.get_nowait()["beat"] == 2
    s.apply("prev"); s.apply("prev")  # second prev is a no-op -> no broadcast
    assert a.get_nowait()["beat"] == 1 and a.empty()


@pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
def test_beats_keep_narration_and_stage_payload_has_no_script():
    proj = load_project(DECK, auto_lipsync=False)
    beats = build_beats(proj)
    assert len(beats) == len(proj["slides"]) == 98
    for b, s in zip(beats, proj["slides"]):
        assert b["say"] == str(s.get("say") or "").strip()      # narration untouched
        dump = json.dumps(b["slide"])
        assert "say" not in b["slide"] and "file://" not in dump
        if len(b["say"]) > 25:
            assert b["say"] not in dump                          # audience never sees the script
    assert beats[0]["chapter"] == "THE PAUSE"
    assert beats[0]["slide"]["photo"].startswith("/project/")


@pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
def test_server_end_to_end_two_clients_same_beat():
    app = LiveApp(DECK)
    srv = app.make_server("127.0.0.1", 0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"
    try:
        def get(p):
            with _NOPROXY.open(base + p, timeout=5) as r:
                return r.status, r.read()
        # two SSE clients ("stage" and "prompter")
        streams = [_NOPROXY.open(base + "/live/events", timeout=5) for _ in range(2)]

        def read_event(r):
            while True:
                line = r.readline().decode()
                if line.startswith("data: "):
                    return json.loads(line[6:])
        assert [read_event(r)["beat"] for r in streams] == [1, 1]
        req = urllib.request.Request(base + "/live/go", data=json.dumps({"action": "next"}).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with _NOPROXY.open(req, timeout=5) as r:
            assert json.loads(r.read())["beat"] == 2
        assert [read_event(r)["beat"] for r in streams] == [2, 2]
        for r in streams:
            r.close()
        assert get("/stage")[0] == 200 and b"live-sync.js" in get("/stage")[1]
        assert get("/prompter")[0] == 200
        assert get("/live_ui/live-sync.js")[0] == 200
        assert get("/stage/core.js")[0] == 200                   # stage runtime served from the package
        assert get("/project/img/cafe-friends.jpg")[0] == 200   # deck images served
        data = json.loads(get("/live/beats")[1])
        assert data["meta"]["dir"] == "ltr" and data["meta"]["total"] == 98
        with pytest.raises(urllib.error.HTTPError) as e:
            get("/project/../../../../etc/passwd".replace("..", "%2e%2e"))
        assert e.value.code in (403, 404)
    finally:
        srv.shutdown()
        srv.server_close()


def test_live_pages_exist_and_static_prompter_untouched():
    for f in ("stage.html", "prompter.html", "live-sync.js"):
        assert (PKG_DIR / "live_ui" / f).is_file()
    js = (PKG_DIR / "live_ui" / "live-sync.js").read_text(encoding="utf-8")
    for key in ("ArrowRight", "PageDown", "PageUp", "ArrowLeft", '" "', "BroadcastChannel", "EventSource"):
        assert key in js
    assert (PKG_DIR / "obs" / "prompter_template.html").is_file()
