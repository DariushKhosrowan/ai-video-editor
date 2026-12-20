"""Studio back end for Channel → Playlists and Channel → Publish to YouTube (routes wired in live.py).

GET  /live/playlists                 every playlist with its episodes (folder / render present)
POST /live/playlists                 {action: new|add|remove|move|status, playlist, episode, to, status, url, title}
GET  /live/playlists/export?slug=    YouTube-ready playlist text
POST /live/playlists/open            {episode} → open videos/<episode>/ in the file manager
GET  /live/publish/preview           every upload field of the open project (+ checks), nothing sent
GET  /live/publish/thumb             the recommended thumbnail of the open project
POST /live/publish                   {mode: dry|kit|upload, overrides} — upload runs in the background
GET  /live/publish/status            upload progress / result
GET  /live/youtube                   signed in? which channel
"""
from __future__ import annotations

import subprocess
import sys
import threading
from pathlib import Path
from typing import Any, Dict

from . import channel as chn
from . import playlists as pls

_STATE: Dict[str, Any] = {"running": False, "progress": 0.0, "log": [], "result": None, "error": "", "stage": "", "need": "",
                          "stages": ["timing", "preflight", "checks", "upload", "captions", "thumbnail", "playlist", "schedule", "processing", "done"]}
_LOCK = threading.Lock()


def root_of(app: Any) -> Path:
    return chn.find_root(app.pdir)


def playlists_doc(app: Any) -> Dict[str, Any]:
    r = root_of(app)
    out = []
    for pl in pls.list_all(r):
        eps = []
        for e in pl.get("episodes") or []:
            f = r / "videos" / e["slug"]
            eps.append({**e, "folder": f.is_dir(), "render": bool(pls.find_render(f)) if f.is_dir() else False,
                        "current": f.resolve() == Path(app.pdir).resolve()})
        out.append({**pl, "episodes": eps})
    return {"ok": True, "playlists": out, "statuses": list(pls.STATUSES), "root": str(r), "project": Path(app.pdir).name}


def playlists_action(app: Any, body: Dict[str, Any]) -> Dict[str, Any]:
    r = root_of(app)
    a = str(body.get("action") or "")
    slug = str(body.get("playlist") or "")
    ep = str(body.get("episode") or "")
    if a == "new":
        tags = body.get("tags") or []
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]
        pls.new(str(body.get("title") or ""), str(body.get("description") or ""), tags, root=r)
    elif a == "add":
        pls.add(slug, ep, str(body.get("title") or ""), str(body.get("status") or ""), root=r)
    elif a == "remove":
        pls.remove(slug, ep, r)
    elif a == "move":
        pls.move(slug, ep, str(body.get("to") or ""), r)
    elif a == "status":
        pls.set_status(slug, ep, str(body.get("status") or ""), str(body.get("url") or ""), r)
    else:
        raise ValueError(f"unknown playlist action {a!r}")
    return playlists_doc(app)


def export_text(app: Any, slug: str) -> str:
    return pls.export_text(slug, root_of(app))


def open_episode(app: Any, episode: str) -> Dict[str, Any]:
    r = root_of(app)
    name = Path(episode).name
    folder = (r / "videos" / name).resolve()
    if folder.parent != (r / "videos").resolve():
        raise ValueError("not an episode folder")
    if not folder.is_dir():
        return {"ok": False, "folder": str(folder), "error": "no folder yet — this episode is only planned (Create → New video)"}
    cmd = ["explorer", str(folder)] if sys.platform == "win32" else ["open" if sys.platform == "darwin" else "xdg-open", str(folder)]
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    except OSError as e:
        return {"ok": False, "folder": str(folder), "error": f"could not open a file manager ({e.strerror or e})"}
    return {"ok": True, "folder": str(folder)}


def preview(app: Any, overrides: Dict[str, Any] | None = None) -> Dict[str, Any]:
    from . import youtube as yt
    meta = yt.gather(app.pdir, root=root_of(app), overrides=overrides or None)
    meta["tags_length"] = yt.tags_length(meta["tags"])
    meta["limits"] = {"title": yt.TITLE_MAX, "description": yt.DESC_MAX, "tags": yt.TAGS_MAX}
    meta["text"] = yt.format_dry_run(meta)
    return {"ok": True, "meta": meta}


def thumb_file(app: Any) -> Path:
    from . import youtube as yt
    m = yt.gather(app.pdir, root=root_of(app))
    p = Path(m["thumbnail"]) if m.get("thumbnail") else None
    if not p or Path(app.pdir).resolve() not in p.resolve().parents:
        raise ValueError("no thumbnail")
    return p


def publish(app: Any, body: Dict[str, Any]) -> Dict[str, Any]:
    from . import youtube as yt
    mode = str(body.get("mode") or "dry")
    ov = dict(body.get("overrides")) if isinstance(body.get("overrides"), dict) else {}
    ov.pop("video", None)
    if body.get("video"):
        ov["video"] = _video_choice(app, str(body["video"]))
    ov = ov or None
    r = root_of(app)
    if mode == "dry":
        return preview(app, ov)
    if mode == "kit":
        res = yt.write_kit(app.pdir, root=r, overrides=ov)
        return {"ok": True, "kit": res["kit"], "files": res["files"]}
    if mode != "upload":
        raise ValueError("mode must be dry, kit or upload")
    force = bool(body.get("force"))
    with _LOCK:
        if _STATE["running"]:
            raise ValueError("an upload is already running")
        meta = yt.gather(app.pdir, root=r, overrides=ov)
        if meta["checks"]["errors"]:
            return {"ok": False, "error": "; ".join(meta["checks"]["errors"]), "meta": meta}
        prev = yt.upload_record(Path(app.pdir))
        if prev.get("video_id") and prev.get("complete", True) and not force:
            return {"ok": False, "duplicate": True, "url": prev.get("url", ""),
                    "error": f"this episode is already on YouTube: {prev.get('url')} — press “Upload again” to send a second copy"}
        _STATE.update(running=True, progress=0.0, log=[], result=None, error="", stage="preflight", need="")
    pdir = Path(app.pdir)

    def log(m: str) -> None:
        _STATE["log"].append(m)

    def prog(f: float) -> None:
        _STATE["progress"] = round(float(f), 4)

    def run() -> None:
        try:
            res = yt.publish(pdir, root=r, overrides=ov, log=log, progress=prog, force=force,
                             stage=lambda s: _STATE.update(stage=s))
            _STATE["result"] = {k: v for k, v in res.items() if k != "meta"}
        except yt.ReconnectNeeded as e:
            _STATE.update(error=str(e), need="reconnect")
        except Exception as e:  # noqa: BLE001
            _STATE["error"] = str(e)
        finally:
            _STATE["running"] = False
    threading.Thread(target=run, name="khordegir-publish", daemon=True).start()
    return {"ok": True, "started": True}


def publish_status() -> Dict[str, Any]:
    return {"ok": True, **{k: (list(v) if isinstance(v, list) else v) for k, v in _STATE.items()}}


# ================================================================== YouTube Pro: connect, setup, exports, pre-flight, analytics
# GET  /live/youtube                     connection status (connected / needs reconnect / not set up), channel name + avatar
# GET  /live/youtube/setup               the guided Google Cloud step + client files found in ~/Downloads
# POST /live/youtube/client              {text} (dropped / chosen file) or {path} (found in Downloads) → check + save
# POST /live/youtube/login               start the browser sign-in → {url} (the page opens it); poll /live/youtube/login/status
# POST /live/youtube/logout
# GET  /live/exports?episode=            the episode's exports, newest first (default: the open project)
# GET  /live/publish/preflight?video=    pre-flight on the chosen export
# POST /live/publish/retime              {video} chapters + captions timed from that file
# GET  /live/analytics?days=&refresh=    the dashboard (cached 3 h)
# GET  /live/analytics/retention?video=  one video's retention curve
# The YouTube, analytics, publish and update routes answer only the computer the Studio runs on (not the phone on the LAN).
_LOGIN: Dict[str, Any] = {"running": False, "url": "", "error": "", "done": False, "cancel": False}
LOCAL_ONLY = ("/live/youtube", "/live/analytics", "/live/publish", "/live/update", "/live/exports")


def is_local(client: str) -> bool:
    return client in ("127.0.0.1", "::1", "localhost") or client.startswith("127.") or client == "::ffff:127.0.0.1"


def origin_ok(origin: Any) -> bool:
    """A cross-site page in the user's browser must not trigger an upload / update: no Origin (same-origin GET, CLI)
    or a loopback origin only."""
    if not origin:
        return True
    from urllib.parse import urlparse
    h = urlparse(str(origin)).hostname or ""
    return h in ("127.0.0.1", "localhost", "::1")


def login_start() -> Dict[str, Any]:
    from . import youtube as yt
    with _LOCK:
        if _LOGIN["running"]:
            return {"ok": True, "url": _LOGIN["url"], "running": True}
        if not yt.secret_file().is_file():
            raise ValueError("YouTube is not set up yet — add the client file first (Setup)")
        _LOGIN.update(running=True, url="", error="", done=False, cancel=False)
    got = threading.Event()

    def on_url(u: str) -> None:
        _LOGIN["url"] = u
        got.set()

    def run() -> None:
        try:
            yt.login(open_browser=False, log=lambda m: None, on_url=on_url, cancel=lambda: _LOGIN["cancel"])
            _LOGIN["done"] = True
        except Exception as e:  # noqa: BLE001
            _LOGIN["error"] = str(e)
        finally:
            _LOGIN["running"] = False
            got.set()
    threading.Thread(target=run, name="khordegir-yt-login", daemon=True).start()
    got.wait(10)
    return {"ok": not _LOGIN["error"], "url": _LOGIN["url"], "error": _LOGIN["error"], "running": _LOGIN["running"]}


def login_status() -> Dict[str, Any]:
    from . import youtube as yt
    st = {k: v for k, v in _LOGIN.items() if k != "cancel"}
    if st["done"]:
        st["status"] = yt.connection_status()
    return {"ok": True, **st}


def youtube_status() -> Dict[str, Any]:
    from . import youtube as yt
    st = yt.connection_status()
    return {"ok": True, "signed_in": st["state"] == "connected", "client": yt.secret_file().is_file(), **st}


def episode_folder(app: Any, episode: str = "") -> Path:
    if not episode:
        return Path(app.pdir).resolve()
    r = root_of(app)
    f = (r / "videos" / Path(episode).name).resolve()
    if f.parent != (r / "videos").resolve():
        raise ValueError("not an episode folder")
    return f


def exports_doc(app: Any, episode: str = "") -> Dict[str, Any]:
    from . import exports as ex
    f = episode_folder(app, episode)
    items = ex.list_exports(f) if f.is_dir() else []
    for e in items:
        e["settings_text"] = ex.settings_text(e.get("settings") or {})
    return {"ok": True, "episode": f.name, "exports": items}


def _video_choice(app: Any, video: str) -> str:
    if not video:
        return ""
    from . import exports as ex
    return str(ex.resolve_choice(app.pdir, video))


def preflight_doc(app: Any, video: str = "", overrides: Dict[str, Any] | None = None) -> Dict[str, Any]:
    from . import youtube as yt
    from . import youtube_preflight as pf
    ov = dict(overrides or {})
    v = _video_choice(app, video)
    if v:
        ov["video"] = v
    meta = yt.gather(app.pdir, root=root_of(app), overrides=ov or None)
    res = pf.run(meta, chn.load(root_of(app)), Path(meta["captions"]) if meta.get("captions") else None)
    return {"ok": True, "preflight": res, "video": meta["video"]}


def retime_doc(app: Any, body: Dict[str, Any]) -> Dict[str, Any]:
    from . import youtube_timing as tim
    v = _video_choice(app, str(body.get("video") or ""))
    if not v:
        from . import exports as ex
        d = ex.default_export(app.pdir) or pls.find_render(Path(app.pdir))
        v = str(d) if d else ""
    if not v:
        raise ValueError("no finished video to time the chapters from")
    rec = tim.build(app.pdir, v, use_asr=bool(body.get("asr", True)))
    return {"ok": True, **{k: rec[k] for k in ("method", "chapters", "notes", "cues", "chapters_ok")}}


def analytics_doc(app: Any, q: Dict[str, str]) -> Dict[str, Any]:
    from . import youtube as yt
    from . import youtube_analytics as ya
    try:
        if q.get("video"):
            return {"ok": True, **ya.retention(q["video"], refresh=q.get("refresh") == "1")}
        days = int(q.get("days") or 28)
        if days not in (7, 28, 90):
            days = 28
        return {"ok": True, **ya.report(days, refresh=q.get("refresh") == "1", root=root_of(app))}
    except yt.ScopeMissing as e:
        return {"ok": False, "error": str(e), "need": "upgrade"}
    except yt.ReconnectNeeded as e:
        return {"ok": False, "error": str(e), "need": "reconnect"}
    except yt.YouTubeError as e:
        st = yt.connection_status()
        return {"ok": False, "error": str(e), "need": "" if st["state"] == "connected" else "connect"}


def get_route(app: Any, p: str, q: Dict[str, str]) -> Any:
    """GET dispatcher for Channel routes. Returns a dict (JSON), ('text', str), ('file', Path) or None (404)."""
    if p == "/live/playlists":
        return playlists_doc(app)
    if p == "/live/playlists/export":
        return ("text", export_text(app, q.get("slug", "")))
    if p == "/live/publish/preview":
        ov = {"video": _video_choice(app, q["video"])} if q.get("video") else None
        return preview(app, ov)
    if p == "/live/publish/thumb":
        return ("file", thumb_file(app))
    if p == "/live/publish/status":
        return publish_status()
    if p == "/live/publish/preflight":
        return preflight_doc(app, q.get("video", ""))
    if p == "/live/youtube":
        return youtube_status()
    if p == "/live/youtube/setup":
        from . import youtube_setup as ys
        return ys.setup_doc()
    if p == "/live/youtube/login/status":
        return login_status()
    if p == "/live/exports":
        return exports_doc(app, q.get("episode", ""))
    if p in ("/live/analytics", "/live/analytics/retention"):
        return analytics_doc(app, q)
    if p == "/live/update":
        from . import selfupdate as su
        return su.status(fetch=q.get("fetch") == "1")
    if p == "/live/update/progress":
        from . import selfupdate as su
        return su.progress()
    return None


def post_route(app: Any, p: str, body: Dict[str, Any]) -> Any:
    if p == "/live/playlists":
        return playlists_action(app, body)
    if p == "/live/playlists/open":
        return open_episode(app, str(body.get("episode") or ""))
    if p == "/live/publish":
        return publish(app, body)
    if p == "/live/publish/retime":
        return retime_doc(app, body)
    if p == "/live/youtube/client":
        from . import youtube_setup as ys
        if body.get("path"):
            src = Path(str(body["path"])).expanduser()
            if src.name.startswith("client_secret") is False or src.suffix != ".json":
                raise ValueError("choose a client_secret….json file")
            text = src.read_text(encoding="utf-8")
        else:
            text = str(body.get("text") or "")
        res = ys.save_client(text, probe=bool(body.get("probe", True)))
        return {"ok": True, **res, "status": youtube_status()}
    if p == "/live/youtube/login":
        return login_start()
    if p == "/live/youtube/login/cancel":
        _LOGIN["cancel"] = True
        return {"ok": True}
    if p == "/live/youtube/logout":
        from . import youtube as yt
        yt.logout()
        return {"ok": True, "status": youtube_status()}
    if p.startswith("/live/update"):
        from . import selfupdate as su
        if p == "/live/update":
            return su.start(app=app, **{k: body[k] for k in ("stash", "branch") if k in body})
        if p == "/live/update/restart":
            return su.restart_server()
        if p == "/live/update/seen":
            return su.mark_seen()
        if p == "/live/update/rollback":
            try:
                return su.rollback(log=lambda m: None)
            except su.UpdateError as e:
                return {"ok": False, "error": str(e), "code": e.code}
    return None
