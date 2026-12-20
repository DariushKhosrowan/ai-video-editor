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

_STATE: Dict[str, Any] = {"running": False, "progress": 0.0, "log": [], "result": None, "error": ""}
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


def youtube_status() -> Dict[str, Any]:
    from . import youtube as yt
    if not yt.token_file().is_file():
        return {"ok": True, "signed_in": False, "client": yt.secret_file().is_file(),
                "hint": "python3 -m khordegir youtube login --client-secret <client_secret.json>"}
    try:
        return {"ok": True, "signed_in": True, **yt.whoami()}
    except Exception as e:  # noqa: BLE001
        return {"ok": True, "signed_in": False, "error": str(e)}


def publish(app: Any, body: Dict[str, Any]) -> Dict[str, Any]:
    from . import youtube as yt
    mode = str(body.get("mode") or "dry")
    ov = body.get("overrides") if isinstance(body.get("overrides"), dict) else None
    r = root_of(app)
    if mode == "dry":
        return preview(app, ov)
    if mode == "kit":
        res = yt.write_kit(app.pdir, root=r, overrides=ov)
        return {"ok": True, "kit": res["kit"], "files": res["files"]}
    if mode != "upload":
        raise ValueError("mode must be dry, kit or upload")
    with _LOCK:
        if _STATE["running"]:
            raise ValueError("an upload is already running")
        meta = yt.gather(app.pdir, root=r, overrides=ov)
        if meta["checks"]["errors"]:
            return {"ok": False, "error": "; ".join(meta["checks"]["errors"]), "meta": meta}
        _STATE.update(running=True, progress=0.0, log=[], result=None, error="")
    pdir = Path(app.pdir)

    def log(m: str) -> None:
        _STATE["log"].append(m)

    def prog(f: float) -> None:
        _STATE["progress"] = round(float(f), 4)

    def run() -> None:
        try:
            res = yt.publish(pdir, root=r, overrides=ov, log=log, progress=prog)
            _STATE["result"] = {k: v for k, v in res.items() if k != "meta"}
        except Exception as e:  # noqa: BLE001
            _STATE["error"] = str(e)
        finally:
            _STATE["running"] = False
    threading.Thread(target=run, name="khordegir-publish", daemon=True).start()
    return {"ok": True, "started": True}


def publish_status() -> Dict[str, Any]:
    return {"ok": True, **{k: (list(v) if isinstance(v, list) else v) for k, v in _STATE.items()}}
