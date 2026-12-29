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

import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List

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
        pls.remove(slug, ep, r, force=bool(body.get("force")))
    elif a == "move":
        pls.move(slug, ep, str(body.get("to") or ""), r)
    elif a == "status":
        from .publish_cli import yt_id
        url = str(body.get("url") or "")
        pls.set_status(slug, ep, str(body.get("status") or ""), url, r, force=bool(body.get("force")),
                       video_id=str(body.get("video_id") or yt_id(url)))  # forward only unless force (episode_status.py)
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
        _STATE.update(running=True, progress=0.0, log=[], result=None, error="", stage="preflight", need="", upload=None)
    pdir = Path(app.pdir)

    def log(m: str) -> None:
        _STATE["log"].append(m)

    def prog(f: float) -> None:
        _STATE["progress"] = round(float(f), 6)

    def det(d: Dict[str, Any]) -> None:
        _STATE["upload"] = d

    def run() -> None:
        try:
            res = yt.publish(pdir, root=r, overrides=ov, log=log, progress=prog, force=force,
                             stage=lambda s: _STATE.update(stage=s), detail=det)
            _STATE["result"] = {k: v for k, v in res.items() if k != "meta"}
        except yt.ReconnectNeeded as e:
            _STATE.update(error=str(e), need="reconnect")
        except Exception as e:  # noqa: BLE001
            _STATE["error"] = str(e)
        finally:
            _STATE["running"] = False
    threading.Thread(target=run, name="khordegir-publish", daemon=True).start()
    return {"ok": True, "started": True}


def publish_brief() -> List[Dict[str, Any]]:
    """Channel → Publish runs its upload inside the Studio (not as a job of the job panel): while it runs, the quit /
    restart / update guards see it as one running upload (step, %, ETA) — quitting would cut it off (the resumable
    session is kept: Publish again continues from the last byte YouTube has)."""
    if not _STATE.get("running"):
        return []
    up = _STATE.get("upload") or {}
    st = str(_STATE.get("stage") or "")
    pct = up.get("pct") if st == "upload" and up.get("pct") is not None else 100.0 * float(_STATE.get("progress") or 0)
    return [{"id": "publish-dialog", "title": "YouTube upload (Channel → Publish)", "status": "running", "kind": "upload",
             "stoppable": True, "blocksQuit": True, "step": "Upload" if st == "upload" else (st.capitalize() or "Starting"),
             "stepNo": 1, "stepsTotal": 1, "pct": round(float(pct or 0), 1), "eta": up.get("eta") if st == "upload" else None,
             "queued": False}]


def publish_status() -> Dict[str, Any]:
    return {"ok": True, **{k: (list(v) if isinstance(v, list) else v) for k, v in _STATE.items()}}


# ================================================================== YouTube Pro: connect, setup, exports, pre-flight, analytics
# GET  /live/youtube?verify=1            connection status (connected / needs reconnect / not connected / not set up), channel
#                                        name + avatar, several channels to pick from, a diagnosed problem + its fix, the
#                                        welcome card's state, whether to remind
# GET  /live/youtube/setup               the fallback Google Cloud wizard (links set to the project) + files in ~/Downloads
# GET  /live/youtube/privacy-policy     ready-to-paste privacy policy (Branding needs its link before "Publish app")
# GET  /live/youtube/watch?since=        the wizard's Downloads watcher: a client file that landed since → imported at once
# POST /live/youtube/client              {text} (dropped / chosen file) or {path} (found in Downloads) → check + save
# POST /live/youtube/import              {client_id, client_secret} pasted, or {text} → check + save ("Import setup")
# POST /live/youtube/login               {other_account?} start the sign-in: the system browser opens (server side; the page
#                                        opens {url} itself only when that failed); poll /live/youtube/login/status
# POST /live/youtube/channel             {channel_id} the channel picked among several
# POST /live/youtube/onboarding          {action: later|done} the first-run welcome card
# POST /live/youtube/logout
# GET  /live/exports?episode=            the episode's exports, newest first (default: the open project)
# GET  /live/publish/preflight?video=    pre-flight on the chosen export
# POST /live/publish/retime              {video} chapters + captions timed from that file
# GET  /live/analytics?days=&refresh=    the dashboard (cached 3 h)
# GET  /live/analytics/retention?video=  one video's retention curve
# The YouTube, analytics, publish and update routes answer only the computer the Studio runs on (not the phone on the LAN).
_LOGIN: Dict[str, Any] = {"running": False, "url": "", "error": "", "code": "", "done": False, "cancel": False, "opened": False}
ONBOARDING_SNOOZE = 3 * 86400       # "Later" on the welcome card hides it for 3 days (while still not connected)
def auto_update_busy(app: Any) -> str:
    """Why an automatic update must wait now ("" = it may run): a take is being recorded, or an export / upload runs
    (its process would load half-updated code). The page tries again at its next check."""
    try:
        if getattr(app.recorder, "open", None):
            return "a take is being recorded"
    except Exception:  # noqa: BLE001
        pass
    try:
        # uploads in the background uploader do not count: they run from their own copy of the code
        jobs = app.jobs.blocking() if hasattr(app.jobs, "blocking") else app.jobs.running()
        if jobs or publish_brief():
            return "an export or upload is running"
    except Exception:  # noqa: BLE001
        pass
    return ""


def _guarded(app: Any, body: Dict[str, Any], what: str, fn: Any, verb: str) -> Dict[str, Any]:
    """A restart / update while an export runs (or a take records) would cut it off: refuse with what runs (step, %,
    ETA) — or, with ``when_idle``, queue it to run by itself once it is finished. ``cancel``: drop a queued one."""
    if body.get("cancel"):
        return {"ok": True, "cancelled": bool(getattr(app, "cancel_when_idle", lambda w: False)(what))}
    info = app.busy_info() if hasattr(app, "busy_info") else {"busy": False}
    if not info.get("busy"):
        return fn()
    if body.get("when_idle") and hasattr(app, "defer_until_idle"):
        return app.defer_until_idle(what, fn)
    return {"ok": False, "busy": True, "error": f"{verb} now would stop it: {info['reason']}",
            "reason": info["reason"], "lines": info.get("lines") or [], "jobs": info.get("jobs") or [],
            "recording": info.get("recording", False), "canDefer": True}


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


def open_system_browser(url: str) -> bool:
    """Google refuses sign-in inside embedded web views, so the page opens in the user's own browser — from here, the
    Studio's own computer (no pop-up blocker, works in the desktop app and a browser tab alike)."""
    import webbrowser
    try:
        return bool(webbrowser.open(url, new=2))
    except Exception:  # noqa: BLE001
        return False


def login_start(body: Dict[str, Any] | None = None) -> Dict[str, Any]:
    from . import youtube as yt
    body = body or {}
    with _LOCK:
        if _LOGIN["running"]:
            if body.get("other_account") or body.get("restart"):
                _LOGIN["cancel"] = True          # a fresh start replaces the pending one
            else:
                return {"ok": True, "url": _LOGIN["url"], "running": True, "opened": _LOGIN["opened"]}
    if _LOGIN["running"]:
        for _ in range(40):
            if not _LOGIN["running"]:
                break
            threading.Event().wait(0.05)
    with _LOCK:
        if not yt.has_client():
            raise ValueError("YouTube is not set up yet — add the app's setup first (Set up)")
        _LOGIN.update(running=True, url="", error="", code="", done=False, cancel=False, opened=False)
    got = threading.Event()
    want_open = body.get("open_browser", True) is not False

    def on_url(u: str) -> None:
        _LOGIN["url"] = u
        if want_open:
            _LOGIN["opened"] = open_system_browser(u)
        got.set()

    def run() -> None:
        try:
            yt.login(open_browser=False, log=lambda m: None, on_url=on_url, cancel=lambda: _LOGIN["cancel"],
                     select_account=bool(body.get("other_account")))
            try:
                yt.check_services()
            except Exception:  # noqa: BLE001 — a probe, never a reason to fail the connect
                pass
            _LOGIN["done"] = True
        except Exception as e:  # noqa: BLE001
            _LOGIN["error"] = str(e)
            _LOGIN["code"] = getattr(e, "code", "") or ""
            _LOGIN["exc"] = e
        finally:
            _LOGIN["running"] = False
            got.set()
    threading.Thread(target=run, name="khordegir-yt-login", daemon=True).start()
    got.wait(10)
    return {"ok": not _LOGIN["error"], "url": _LOGIN["url"], "error": _LOGIN["error"], "running": _LOGIN["running"],
            "opened": _LOGIN["opened"]}


def login_status() -> Dict[str, Any]:
    from . import youtube as yt
    from . import youtube_fix as yf
    st = {k: v for k, v in _LOGIN.items() if k not in ("cancel", "exc")}
    if st["done"]:
        st["status"] = youtube_status()
    if st["error"]:
        st["problem"] = yf.from_error(_LOGIN.get("exc") or st["error"], project=yt.client_info()["project_id"])
    return {"ok": True, **st}


GOOGLE_PAGE_ERRORS = ("client_user_mismatch", "access_denied", "redirect_uri_mismatch", "admin_policy_enforced", "org_internal")


def login_report(code: str) -> Dict[str, Any]:
    """Some refusals are shown on Google's own page and never come back to the Studio (e.g. "This client is restricted
    to personal use only … Error 403: client_user_mismatch"). The user names it in one click; the pending sign-in is
    cancelled and the one-click fix for that error is returned."""
    from . import youtube as yt
    from . import youtube_fix as yf
    if code not in GOOGLE_PAGE_ERRORS:
        raise ValueError("unknown error")
    _LOGIN["cancel"] = True
    return {"ok": True, "problem": yf.diagnose(code, project=yt.client_info()["project_id"])}


def _onboarding_file() -> Path:
    from . import youtube as yt
    return yt.config_dir() / "youtube-onboarding.json"


def onboarding_state(st: Dict[str, Any]) -> Dict[str, Any]:
    """The first-run welcome card: shown at start while the channel is not connected, unless "Later" was pressed in the
    last 3 days. Once connected it is not shown at start any more (the open card moves to step 2 — the channel — by
    itself). ``KHORDEGIR_NO_WELCOME=1`` turns it off (kiosk / automated runs)."""
    import json
    import time
    f = _onboarding_file()
    try:
        d = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except (OSError, ValueError):
        d = {}
    connected = st.get("state") == "connected"
    if os.environ.get("KHORDEGIR_NO_WELCOME"):    # kiosk / automated runs of the Studio page
        show = False
    elif connected:
        show = False
    else:
        show = time.time() - float(d.get("later_at") or 0) > ONBOARDING_SNOOZE
    return {"show": bool(show), "step": 2 if connected else 1, "first_run": not d}


def onboarding_action(body: Dict[str, Any]) -> Dict[str, Any]:
    import json
    import time
    from . import youtube as yt
    f = _onboarding_file()
    try:
        d = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except (OSError, ValueError):
        d = {}
    act = str(body.get("action") or "")
    if act == "later":
        d["later_at"] = time.time()
    elif act == "done":
        d["done"] = time.time()
    else:
        raise ValueError("action: later | done")
    yt._write_private(f, d)
    return {"ok": True, "status": youtube_status()}


def youtube_status(verify: bool = False) -> Dict[str, Any]:
    from . import youtube as yt
    st = yt.connection_status(verify=verify)
    st["onboarding"] = onboarding_state(st)
    return {"ok": True, "signed_in": st["state"] == "connected", "client": bool(st.get("client_source")), **st}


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
        return youtube_status(verify=q.get("verify") == "1")
    if p == "/live/youtube/setup":
        from . import youtube_setup as ys
        return ys.setup_doc()
    if p == "/live/youtube/privacy-policy":
        from . import youtube as yt
        from . import youtube_setup as ys
        ch = q.get("channel", "")
        if not ch:
            try:
                ch = (chn.load(root_of(app)) or {}).get("name", "")
            except Exception:  # noqa: BLE001
                ch = ""
        return {"ok": True, "text": ys.privacy_policy(app=q.get("app", ""), channel=ch, email=q.get("email", "")),
                "steps": ys.GOOGLE_DOC_STEPS}
    if p == "/live/youtube/watch":
        from . import youtube_setup as ys
        try:
            since = float(q.get("since") or 0)
        except ValueError:
            since = 0.0
        res = ys.watch_downloads(since, auto_import=q.get("import", "1") != "0")
        if res.get("imported"):
            res["status"] = youtube_status()
        return {"ok": True, **res}
    if p == "/live/youtube/login/status":
        return login_status()
    if p == "/live/exports":
        return exports_doc(app, q.get("episode", ""))
    if p in ("/live/analytics", "/live/analytics/retention"):
        return analytics_doc(app, q)
    if p == "/live/update":
        from . import selfupdate as su
        return su.status(fetch=q.get("fetch") == "1")
    if p == "/live/publish/edits":
        from . import youtube as yt
        return {"ok": True, "edits": yt.load_edits(app.pdir), "file": yt.EDITS_FILE}
    if p == "/live/update/progress":
        from . import selfupdate as su
        try:
            return su.progress(since=int(q.get("since") or 0))
        except ValueError:
            return su.progress()
    return None


def post_route(app: Any, p: str, body: Dict[str, Any]) -> Any:
    if p == "/live/playlists":
        return playlists_action(app, body)
    if p == "/live/playlists/open":
        return open_episode(app, str(body.get("episode") or ""))
    if p == "/live/publish":
        return publish(app, body)
    if p == "/live/publish/edits":  # {fields: {title: …, tags: […], key: null = back to generated}, reset: bool}
        from . import youtube as yt
        try:
            saved = yt.save_edits(app.pdir, body.get("fields") or {}, reset=bool(body.get("reset")))
        except ValueError as e:
            return {"ok": False, "error": str(e)}
        res = preview(app, {"video": _video_choice(app, str(body["video"]))} if body.get("video") else None)
        res["edits"] = saved
        return res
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
    if p == "/live/youtube/import":
        from . import youtube as yt
        from . import youtube_fix as yf
        from . import youtube_setup as ys
        try:
            if body.get("text"):
                res = ys.save_client(str(body["text"]), probe=bool(body.get("probe", True)))
            else:
                res = ys.import_values(str(body.get("client_id") or ""), str(body.get("client_secret") or ""),
                                       probe=bool(body.get("probe", True)))
        except yt.YouTubeError as e:
            return {"ok": False, "error": str(e), "problem": yf.from_error(e)}
        return {"ok": True, **res, "status": youtube_status()}
    if p == "/live/youtube/channel":
        from . import youtube as yt
        yt.select_channel(str(body.get("channel_id") or ""))
        return {"ok": True, "status": youtube_status()}
    if p == "/live/youtube/onboarding":
        return onboarding_action(body)
    if p == "/live/youtube/login":
        return login_start(body)
    if p == "/live/youtube/login/report":
        return login_report(str(body.get("code") or ""))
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
            if body.get("auto"):  # Help → Install updates automatically: never while a take records or a job runs
                busy = auto_update_busy(app)
                if busy:
                    return {"ok": False, "deferred": True, "error": busy}
            kw = {k: body[k] for k in ("stash", "branch", "resume", "download_only", "gentle") if k in body}
            if body.get("auto") or body.get("download_only"):  # a download alone never touches the checkout
                return su.start(app=app, **kw)
            # Update now: the checkout changes under a running export's process (it would load half-updated code)
            return _guarded(app, body, "update", lambda: su.start(app=app, **kw), "Updating")
        if p == "/live/update/restart":  # Restart now (browser): the server re-executes itself — never mid-export
            return _guarded(app, body, "restart", su.restart_server, "Restarting the Studio")
        if p == "/live/update/pause":   # the download only (gentle / background mode): Resume continues
            return su.pause()
        if p == "/live/update/resume":
            return su.resume_download()
        if p == "/live/update/cancel":
            return su.cancel()
        if p == "/live/update/net":     # weak-internet settings (net.json): gentle, mirror, stall_secs, attempts …
            from . import net as _net
            return {"ok": True, "settings": _net.save_settings(**{k: v for k, v in body.items() if k in _net.DEFAULTS})}
        if p == "/live/update/seen":
            return su.mark_seen()
        if p == "/live/update/rollback":
            try:
                return su.rollback(log=lambda m: None)
            except su.UpdateError as e:
                return {"ok": False, "error": str(e), "code": e.code}
    return None
