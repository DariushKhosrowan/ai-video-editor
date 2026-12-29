"""Presenter Studio: the raw camera beside the take (/live/rec/camera/start|stop).

<take>.camera.webm|mp4 is streamed through /live/rec/append with the camera's own id; stop writes
<take>.presenter.json (settings, camera offset on the take clock, layout timeline). The recordings list ignores the
camera file, and the export compositor finds both next to the take.
"""
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from khordegir import presenter_composite as pc
from khordegir.live import LiveApp

_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _proj(tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    (proj / "video.yaml").write_text("title: t\nslides:\n  - say: hello\n    title: One\n  - say: two\n    title: Two\n", encoding="utf-8")
    return proj


def _post(url, body, ctype="application/json"):
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": ctype}, method="POST")
    return json.loads(_NOPROXY.open(req, timeout=30).read())


@pytest.fixture()
def served(tmp_path):
    proj = _proj(tmp_path)
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        yield app, f"http://127.0.0.1:{srv.server_address[1]}"
    finally:
        srv.shutdown()


def test_camera_file_and_presenter_sidecar_beside_the_take(served):
    app, base = served
    t = _post(base + "/live/rec/start", {"ext": "webm", "name": "cam-take"})
    c = _post(base + "/live/rec/camera/start", {"take": t["id"], "ext": "webm"})
    assert c["ok"] and c["name"] == "cam-take.camera.webm" and c["id"] != t["id"]
    # chunks with offsets (idempotent retries) through the same append endpoint
    assert _post(base + f"/live/rec/append?id={c['id']}&offset=0", b"\x1a\x45\xdf\xa3cam", "application/octet-stream")["bytes"] == 7
    assert _post(base + f"/live/rec/append?id={c['id']}&offset=0", b"\x1a\x45\xdf\xa3cam", "application/octet-stream")["bytes"] == 7
    assert _post(base + f"/live/rec/append?id={c['id']}&offset=7", b"more", "application/octet-stream")["bytes"] == 11
    assert _post(base + f"/live/rec/append?id={t['id']}", b"\x1a\x45\xdf\xa3take", "application/octet-stream")["bytes"] == 8
    doc = {"version": 1, "offset": 0.42, "settings": {"width": 1280, "height": 720, "fps": 30},
           "events": [{"t": 9.5, "layout": "full", "look": "neutral"}, {"t": 0.4, "layout": "corner", "enabled": True},
                      "junk", {"t": 4.0, "layout": "side", "pos": "left"}]}
    r = _post(base + f"/live/rec/camera/stop?id={c['id']}", {"presenter": doc})
    assert r["ok"] and r["bytes"] == 11 and r["events"] == 3
    _post(base + f"/live/rec/stop?id={t['id']}", {"sidecar": {"events": [{"t": 0, "beat": 1}], "duration": 10}})

    take = Path(app.recorder.folder) / "cam-take.webm"
    side = json.loads((take.with_name("cam-take.presenter.json")).read_text(encoding="utf-8"))
    assert side["camera"] == "cam-take.camera.webm" and side["take"] == "cam-take.webm" and side["offset"] == 0.42
    assert [e["t"] for e in side["events"]] == [0.4, 4.0, 9.5]  # the layout timeline, in take-clock order
    assert take.with_name("cam-take.camera.webm").stat().st_size == 11
    # the export compositor finds the pair next to the take
    assert pc.camera_path(take) == take.with_name("cam-take.camera.webm")
    assert pc.load_sidecar(take)["events"][1]["layout"] == "side"
    # the camera file is not a take of its own
    names = [x["name"] for x in json.loads(_NOPROXY.open(base + "/live/recordings").read())["recordings"]]
    assert "cam-take.webm" in names and "cam-take.camera.webm" not in names
    assert not app.recorder.recording


def test_camera_errors_and_empty_camera(served):
    app, base = served
    with pytest.raises(urllib.error.HTTPError) as e:
        _post(base + "/live/rec/camera/start", {"take": "nope"})
    assert e.value.code == 404 and "unknown take" in json.loads(e.value.read())["error"]
    with pytest.raises(urllib.error.HTTPError) as e:
        _post(base + "/live/rec/camera/stop?id=nope", {"presenter": {}})
    assert e.value.code == 404
    t = _post(base + "/live/rec/start", {"ext": "mp4", "name": "empty"})
    c = _post(base + "/live/rec/camera/start", {"take": t["id"], "ext": "mp4"})
    assert c["name"] == "empty.camera.mp4"
    r = _post(base + f"/live/rec/camera/stop?id={c['id']}", {"presenter": {"events": []}})
    assert r["file"] is None and r["bytes"] == 0  # nothing arrived: no empty file to trip the export
    take = Path(app.recorder.folder) / "empty.mp4"
    assert not take.with_name("empty.camera.mp4").exists()
    assert json.loads(take.with_name("empty.presenter.json").read_text())["camera"] is None
    assert pc.camera_path(take) is None
    _post(base + f"/live/rec/stop?id={t['id']}", {"sidecar": {}})
