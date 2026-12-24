"""Cloud sync: ★ My words and the game progress in the user's own Google Drive (Preferences → Cloud sync).

Where: one file, ``khordegir-sync.json``, in the Drive **appDataFolder** — a hidden folder only this app can see
(scope ``drive.appdata``: the Studio cannot see any other file in the Drive, and the user's Drive does not show it).
It rides on the Studio's Google sign-in (the YouTube connection, ``youtube.py``) with one extra permission, asked for
incrementally (``include_granted_scopes``) so every YouTube permission stays.

What: the stores in ``sync_stores.STORES`` — My words (with pins, context, definitions) and Word Play (Leitner state,
XP, rounds, studied days); Word Levels joins with one line there. Never caches, recordings or projects.

How (``sync_merge.py`` has the rules): every computer keeps a *replica* of the whole document
(``~/.khordegir/cloud-sync/replica.json``) and what its own files looked like after the last sync (``state.json`` →
``seen``). A sync

1. compares each store with ``seen`` and records every local change in the replica, stamped with the time and this
   computer's id (a removed word becomes a tombstone) — offline too, so changes queue up locally;
2. downloads the cloud copy (its ``version`` + ETag), merges, writes the merged values into the local files;
3. uploads the merged document only if it differs, with ``If-Match`` and a version check — when another computer
   wrote in between, it downloads again and re-merges (the merge is commutative and idempotent, so nothing is lost
   or counted twice). A copy that still lost a race is repaired by the next sync of the computer that wrote it,
   because every replica keeps everything it has seen.

When: at Studio start, ~10 s after a change (debounced), every 10 minutes while open, on "Sync now". Offline or a
Google hiccup never shows an error dialog: the status dot turns grey and it retries with back-off.

    GET  /live/sync/status                    → state, account, last sync, pending, counts, connect progress
    POST /live/sync/now      {mode: "both"|"pull"}  ("pull" = Download from Drive / restore: nothing is uploaded)
    POST /live/sync/connect  {}               → turn on (asks Google for the Drive permission when needed)
    POST /live/sync/disconnect {}             → turn off (the cloud copy and the YouTube connection stay)
    POST /live/sync/delete-remote {}          → delete the cloud copy and turn off

    python3 -m khordegir sync [--status | --now | --restore] [--json]
"""
from __future__ import annotations

import json
import os
import platform
import threading
import time
import urllib.parse
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import sync_merge as sm
from . import sync_stores as ss

FILE_NAME = "khordegir-sync.json"
DEBOUNCE = 10.0          # seconds of quiet after a change before it is synced
DEBOUNCE_MAX = 60.0      # … but never later than this after the first change of a burst
PERIOD = 600.0           # a sync every 10 minutes while the Studio is open
BACKOFF = (30.0, 60.0, 120.0, 300.0, 600.0)
MAX_TRIES = 5            # download → merge → upload rounds when other computers keep writing at the same moment
LOCK_WAIT = 15.0

# tests replace these (the Google API base and the HTTP function youtube.py uses)
http: Optional[Callable[..., Tuple[int, Dict[str, str], bytes]]] = None
backend_factory: Optional[Callable[[], Any]] = None


def _yt():
    from . import youtube
    return youtube


def _gapi() -> str:
    return (os.environ.get("KHORDEGIR_GOOGLEAPIS_BASE") or "https://www.googleapis.com").rstrip("/")


def _http(method: str, url: str, headers: Dict[str, str], data: Optional[bytes] = None, timeout: float = 60):
    return (http or _yt().http)(method, url, headers, data, timeout=timeout)


# ------------------------------------------------------------------ errors (each one is a status, never a dialog)
class SyncError(RuntimeError):
    code = "error"

    def __init__(self, msg: str = "", code: str = "", **info: Any) -> None:
        super().__init__(msg)
        if code:
            self.code = code
        self.info = info


class Offline(SyncError):
    code = "offline"


class NeedsConnect(SyncError):
    code = "needs_connect"


class ApiDisabled(SyncError):
    code = "api_disabled"


class Busy(SyncError):
    code = "busy"


class Conflict(SyncError):
    code = "conflict"


# ------------------------------------------------------------------ this computer
def sync_dir(folder: Path) -> Path:
    return Path(folder) / "cloud-sync"


def _machine() -> str:
    for f in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        try:
            v = Path(f).read_text(encoding="utf-8").strip()
            if v:
                return sm.digest(v)
        except OSError:
            continue
    return sm.digest(f"{platform.node()}|{uuid.getnode()}")


_dev_lock = threading.Lock()


def device_id(folder: Path) -> str:
    """This computer's id for the per-device counters. A settings folder copied to another computer gets a new id there
    (its counts are kept under the old one), so two computers never add to the same counter."""
    f = sync_dir(folder) / "device.json"
    with _dev_lock:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(d, dict) and d.get("id") and d.get("machine") == _machine():
                return str(d["id"])
        except (OSError, ValueError):
            pass
        name = "".join(c for c in platform.node().split(".")[0] if c.isalnum() or c in "-_")[:16] or "pc"
        dev = f"{name}-{uuid.uuid4().hex[:8]}"
        from .prefs_store import atomic_write_json
        atomic_write_json(f, {"id": dev, "machine": _machine(), "created": int(time.time())})
        return dev


# ------------------------------------------------------------------ Google Drive (REST v3, appDataFolder)
class Remote:
    def __init__(self, doc: Dict[str, Any], file_id: str, version: str, etag: str, extra: List[str]) -> None:
        self.doc, self.file_id, self.version, self.etag, self.extra = doc, file_id, version, etag, extra


class DriveBackend:
    """The cloud copy in the appDataFolder. Errors are SyncError subclasses (offline, needs_connect, api_disabled …)."""

    def __init__(self, token: Optional[Callable[[bool], str]] = None) -> None:
        self._token = token

    # -- plumbing
    def _access(self, force: bool) -> str:
        if self._token:
            return self._token(force)
        yt = _yt()
        if DRIVE_SCOPE not in granted():
            raise NeedsConnect("Google Drive is not connected yet — press Connect Google Drive")
        try:
            return yt.access_token(force=force)
        except yt.ReconnectNeeded as e:
            raise NeedsConnect(str(e), code="reconnect")
        except yt.YouTubeError as e:
            if getattr(e, "code", "") == "offline":
                raise Offline(str(e))
            raise NeedsConnect(str(e))

    def _req(self, method: str, url: str, headers: Optional[Dict[str, str]] = None, data: Optional[bytes] = None,
             ok: Tuple[int, ...] = (200,)) -> Tuple[int, Dict[str, str], bytes]:
        st, rh, b = 0, {}, b""
        for attempt in range(2):
            h = {"Authorization": f"Bearer {self._access(attempt > 0)}"}
            h.update(headers or {})
            try:
                st, rh, b = _http(method, url, h, data, timeout=60)
            except (OSError, ValueError) as e:  # URLError, timeouts, DNS … : offline, try later
                raise Offline(f"no connection to Google ({e.__class__.__name__})")
            if st == 401 and attempt == 0:      # an expired access token: refresh once
                continue
            break
        if st in ok:
            return st, rh, b
        raise self._error(st, b)

    @staticmethod
    def _error(st: int, b: bytes) -> SyncError:
        yt = _yt()
        dis = yt.api_disabled_info(b)
        if dis:
            from . import youtube_fix as yf
            fix = yf.enable_apis_url(dis.get("project", ""), "drive.googleapis.com")
            return ApiDisabled("The Google Drive API is switched off in your Google Cloud project — turn it on once, "
                               "then press Sync now", fix_url=fix, project=dis.get("project", ""))
        try:
            err = json.loads(b or b"{}").get("error") or {}
        except (ValueError, AttributeError):
            err = {}
        reasons = {str(x.get("reason", "")) for x in (err.get("errors") or []) if isinstance(x, dict)} if isinstance(err, dict) else set()
        text = json.dumps(err)[:400] if err else (b or b"")[:200].decode("utf-8", "replace")
        if st == 401:
            return NeedsConnect("Google asked to sign in again — press Connect Google Drive", code="reconnect")
        if st == 403 and (reasons & {"insufficientPermissions", "insufficientScopes"} or "ACCESS_TOKEN_SCOPE_INSUFFICIENT" in text
                          or "insufficient authentication scopes" in text.lower()):
            return NeedsConnect("The Drive permission is missing — press Connect Google Drive")
        if st == 412:
            return Conflict("another computer synced at the same moment")
        if st == 429 or st >= 500 or reasons & {"rateLimitExceeded", "userRateLimitExceeded", "backendError"}:
            return Busy(f"Google Drive is busy (HTTP {st}) — trying again shortly")
        if st == 404:
            return Conflict("the cloud copy disappeared while syncing")
        return SyncError(f"Google Drive answered HTTP {st}: {yt._err(b) if b else ''}".strip())

    # -- operations
    def account(self) -> Dict[str, str]:
        _, _, b = self._req("GET", f"{_gapi()}/drive/v3/about?fields=user(displayName,emailAddress,permissionId,photoLink)")
        u = (json.loads(b or b"{}").get("user") or {})
        return {"email": str(u.get("emailAddress") or ""), "name": str(u.get("displayName") or ""),
                "id": str(u.get("permissionId") or ""), "photo": str(u.get("photoLink") or "")}

    def _list(self) -> List[Dict[str, Any]]:
        q = urllib.parse.quote(f"name='{FILE_NAME}' and trashed=false")
        url = (f"{_gapi()}/drive/v3/files?spaces=appDataFolder&q={q}&orderBy=createdTime"
               "&fields=files(id,name,version,createdTime,modifiedTime,size)&pageSize=20")
        _, _, b = self._req("GET", url)
        return [f for f in (json.loads(b or b"{}").get("files") or []) if isinstance(f, dict) and f.get("id")]

    def _meta(self, fid: str) -> Tuple[str, str]:
        _, rh, b = self._req("GET", f"{_gapi()}/drive/v3/files/{fid}?fields=id,version,modifiedTime")
        return str(json.loads(b or b"{}").get("version") or ""), str(rh.get("etag") or "")

    def _download(self, fid: str) -> Dict[str, Any]:
        _, _, b = self._req("GET", f"{_gapi()}/drive/v3/files/{fid}?alt=media")
        try:
            return json.loads(b.decode("utf-8")) if b else {}
        except (ValueError, UnicodeDecodeError):
            return {}  # a damaged copy merges as empty and is replaced by the next upload

    def get(self) -> Optional[Remote]:
        files = self._list()
        if not files:
            return None
        main = files[0]                                    # the oldest one; stray duplicates (two first syncs at
        version, etag = self._meta(main["id"])             # once) are merged in and deleted on upload
        docs = [self._download(main["id"])] + [self._download(f["id"]) for f in files[1:]]
        return Remote(sm.merge_docs(*docs) if len(docs) > 1 else docs[0], main["id"], version, etag, [f["id"] for f in files[1:]])

    def put(self, doc: Dict[str, Any], remote: Optional[Remote], use_etag: bool = True) -> Dict[str, str]:
        body = json.dumps(dict(doc, app="Khordegir Studio", updated=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
                          ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if remote and remote.file_id:
            version, etag = self._meta(remote.file_id)
            if remote.version and version != remote.version:
                raise Conflict("another computer synced at the same moment")
            h = {"Content-Type": "application/json; charset=utf-8"}
            if use_etag and (remote.etag or etag):
                h["If-Match"] = remote.etag or etag
            _, _, b = self._req("PATCH", f"{_gapi()}/upload/drive/v3/files/{remote.file_id}?uploadType=media&fields=id,version",
                                h, body)
            for fid in remote.extra:
                try:
                    self._req("DELETE", f"{_gapi()}/drive/v3/files/{fid}", ok=(200, 204, 404))
                except SyncError:
                    pass
        else:
            boundary = "khordegir-" + uuid.uuid4().hex
            meta = json.dumps({"name": FILE_NAME, "parents": ["appDataFolder"], "mimeType": "application/json"}).encode()
            data = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode() + meta +
                    f"\r\n--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode() + body +
                    f"\r\n--{boundary}--\r\n".encode())
            _, _, b = self._req("POST", f"{_gapi()}/upload/drive/v3/files?uploadType=multipart&fields=id,version",
                                {"Content-Type": f"multipart/related; boundary={boundary}"}, data)
        j = json.loads(b or b"{}")
        return {"id": str(j.get("id") or ""), "version": str(j.get("version") or ""), "bytes": str(len(body))}

    def delete(self) -> int:
        n = 0
        for f in self._list():
            self._req("DELETE", f"{_gapi()}/drive/v3/files/{f['id']}", ok=(200, 204, 404))
            n += 1
        return n


DRIVE_SCOPE = "https://www.googleapis.com/auth/drive.appdata"


def granted() -> List[str]:
    yt = _yt()
    tok = yt._read_token()
    return yt.granted_scopes(tok) if tok else []


# ------------------------------------------------------------------ file lock (Studio + CLI on one settings folder)
class _FileLock:
    def __init__(self, path: Path) -> None:
        self.path, self.fh = path, None

    def __enter__(self):
        try:
            import fcntl
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.fh = open(self.path, "a+")
            t0 = time.time()
            while True:
                try:
                    fcntl.flock(self.fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError:
                    if time.time() - t0 > LOCK_WAIT:
                        self.fh.close()
                        self.fh = None
                        raise Busy("another sync is running")
                    time.sleep(0.1)
        except ImportError:
            self.fh = None
        return self

    def __exit__(self, *exc):
        if self.fh is not None:
            try:
                import fcntl
                fcntl.flock(self.fh.fileno(), fcntl.LOCK_UN)
            finally:
                self.fh.close()
        return False


class _StoreLocks:
    """Hold every store's own lock (in registry order) while reading and writing them, so a word saved at that moment
    is never lost; a lock held too long (a long dictionary lookup) makes this sync step wait for the next round."""

    def __init__(self, stores: List[ss.Store]) -> None:
        self.locks = []
        for s in stores:
            lk = s.lock()
            if all(lk is not x for x in self.locks):
                self.locks.append(lk)
        self.held: List[Any] = []

    def __enter__(self):
        for lk in self.locks:
            if not lk.acquire(timeout=LOCK_WAIT):
                self.__exit__()
                raise Busy("the word list is busy — trying again shortly")
            self.held.append(lk)
        return self

    def __exit__(self, *exc):
        while self.held:
            self.held.pop().release()
        return False


_applying = threading.local()


# ------------------------------------------------------------------ the engine (one per settings folder)
class SyncEngine:
    def __init__(self, folder: Path, backend: Optional[Any] = None, clock: Callable[[], float] = time.time) -> None:
        self.folder = Path(folder)
        self.dir = sync_dir(self.folder)
        self._backend = backend
        self.clock = clock
        self._run = threading.RLock()
        self._state_lock = threading.RLock()
        self._wake = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._stop = False
        self._burst_at = 0.0
        self._debounce_due = 0.0
        self._next_periodic = 0.0
        self._retry_at = 0.0
        self._fails = 0
        self._busy = ""
        self._account_checked = False
        self._etag_412 = 0

    # -- persisted state
    @property
    def state_file(self) -> Path:
        return self.dir / "state.json"

    @property
    def replica_file(self) -> Path:
        return self.dir / "replica.json"

    def state(self) -> Dict[str, Any]:
        with self._state_lock:
            try:
                st = json.loads(self.state_file.read_text(encoding="utf-8"))
                if not isinstance(st, dict):
                    raise ValueError
            except (OSError, ValueError):
                st = {}
            st.setdefault("schema", 1)
            st.setdefault("enabled", False)
            st.setdefault("seen", {})
            st.setdefault("file", {})
            return st

    def _save_state(self, st: Dict[str, Any]) -> None:
        from .prefs_store import atomic_write_json
        with self._state_lock:
            atomic_write_json(self.state_file, st)

    def _update(self, **kv: Any) -> Dict[str, Any]:
        with self._state_lock:
            st = self.state()
            st.update(kv)
            self._save_state(st)
            return st

    def replica(self) -> Dict[str, Any]:
        try:
            return sm.normalize_doc(json.loads(self.replica_file.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return sm.empty_doc()

    def _save_replica(self, doc: Dict[str, Any]) -> None:
        from .prefs_store import atomic_write_json
        atomic_write_json(self.replica_file, doc)

    @property
    def device(self) -> str:
        return device_id(self.folder)

    def backend(self):
        if self._backend is not None:
            return self._backend
        if backend_factory is not None:
            return backend_factory()
        return DriveBackend()

    # -- local: record this computer's changes (works offline)
    def scan(self) -> List[str]:
        """Stamp every local change into the replica. Returns the changed store names."""
        with _StoreLocks(ss.STORES):
            return self._scan_locked()

    def _scan_locked(self) -> List[str]:
        with self._state_lock:
            return self._scan_state_locked()

    def _scan_state_locked(self) -> List[str]:
        st = self.state()
        rep = self.replica()
        now_ms = int(self.clock() * 1000)
        dev = self.device
        changed: List[str] = []
        for store in ss.STORES:
            seen = (st["seen"].get(store.name) or {})
            block = rep["stores"].get(store.name) or sm.empty_store()
            if seen and store.damaged(self.folder):
                # the file vanished or cannot be read: never turn that into "delete everything everywhere" —
                # forget what was seen, and the sync writes the store back from the replica
                st["seen"][store.name] = {}
                changed.append(store.name)
                continue
            local = store.read(self.folder)
            new_block, new_seen, keys = sm.stamp(block, local.get("entries") or {}, seen, dev, now_ms, store.order)
            other = {p: local.get(p) or {} for p in ("counters", "maxes", "sets")}
            merged = sm.merge_store(new_block, other)
            if keys or sm.canon(merged) != sm.canon(block):
                rep["stores"][store.name] = merged
                changed.append(store.name)
            st["seen"][store.name] = new_seen
        if changed:
            self._save_replica(sm.normalize_doc(rep))
            st["pending"] = True
            st["changed_at"] = self.clock()
        self._save_state(st)
        return changed

    def _apply_locked(self, merged: Dict[str, Any]) -> Dict[str, Any]:
        with self._state_lock:
            return self._apply_state_locked(merged)

    def _apply_state_locked(self, merged: Dict[str, Any]) -> Dict[str, Any]:
        """Write the merged document into the local stores, remember what they look like now."""
        st = self.state()
        wrote: List[str] = []
        _applying.on = True
        try:
            for store in ss.STORES:
                block = merged["stores"].get(store.name)
                if block is None:
                    continue
                if store.write(self.folder, block):
                    wrote.append(store.name)
                local = store.read(self.folder).get("entries") or {}
                st["seen"][store.name] = {k: sm.digest(v) for k, v in local.items()}
        finally:
            _applying.on = False
        self._save_replica(merged)
        self._save_state(st)
        return {"wrote": wrote}

    # -- one sync
    def sync(self, mode: str = "both", reason: str = "") -> Dict[str, Any]:
        """Scan, download, merge, write locally, upload. Never raises: the result (and the status) say what happened."""
        t0 = self.clock()
        if not self.state().get("enabled"):
            return {"ok": False, "code": "off", "message": "Cloud sync is off"}
        try:
            with self._run, _FileLock(self.dir / ".lock"):
                self._busy = "syncing"
                res = self._sync_locked(mode)
        except SyncError as e:
            self._fails += 1
            delay = BACKOFF[min(self._fails - 1, len(BACKOFF) - 1)]
            self._retry_at = self.clock() + delay
            self._update(last_attempt=t0, last_error=str(e), last_code=e.code, fix_url=e.info.get("fix_url", ""))
            return {"ok": False, "code": e.code, "message": str(e), "fix_url": e.info.get("fix_url", ""), "retry_in": delay}
        except Exception as e:  # noqa: BLE001 — a bug must not take the Studio down; it is shown and retried
            self._fails += 1
            self._retry_at = self.clock() + BACKOFF[-1]
            self._update(last_attempt=t0, last_error=f"{type(e).__name__}: {e}", last_code="error", fix_url="")
            return {"ok": False, "code": "error", "message": f"{type(e).__name__}: {e}"}
        finally:
            self._busy = ""
        self._fails = 0
        self._retry_at = 0.0
        self._next_periodic = self.clock() + PERIOD
        return res

    def _sync_locked(self, mode: str) -> Dict[str, Any]:
        be = self.backend()
        self.scan()
        st = self.state()
        if not self._account_checked or not st.get("account"):
            acct = be.account()
            old = st.get("account") or {}
            if old.get("id") and acct.get("id") and old["id"] != acct["id"]:
                self._update(file={})  # another Google account: its own cloud copy
            self._update(account=acct)
            self._account_checked = True
        pulled: Dict[str, Any] = {}
        uploaded = False
        exists = False
        remote_doc: Dict[str, Any] = sm.empty_doc()
        for attempt in range(MAX_TRIES):
            remote = be.get()
            exists = remote is not None
            remote_doc = sm.normalize_doc(remote.doc if remote else None)
            with _StoreLocks(ss.STORES):
                self._scan_locked()                       # a word saved while downloading is included
                before = self.replica()
                merged = sm.merge_docs(before, remote_doc)
                for k, v in sm.diff_counts(before, merged).items():
                    p = pulled.setdefault(k, {"added": 0, "changed": 0, "removed": 0})
                    for kk in p:
                        p[kk] += v[kk]
                self._apply_locked(merged)
            if remote is not None:
                nothing_to_send = sm.same(merged, remote_doc) and not remote.extra
            else:  # no cloud copy yet: create it once there is something to keep
                nothing_to_send = not any(b.get("entries") or any((b.get("counters") or {}).values())
                                          or any((b.get("sets") or {}).values()) for b in merged["stores"].values())
            if mode == "pull" or nothing_to_send:
                break
            try:
                info = be.put(merged, remote, use_etag=self._etag_412 < 3)
                self._etag_412 = 0
                uploaded = exists = True
                remote_doc = merged
                self._update(file={"id": info.get("id") or (remote.file_id if remote else ""), "version": info.get("version", ""),
                                   "bytes": info.get("bytes", "")})
                break
            except Conflict:
                if remote is not None:
                    try:  # If-Match refused while the version did not move: this server's ETags are not usable
                        if be._meta(remote.file_id)[0] == remote.version:
                            self._etag_412 += 1
                    except Exception:  # noqa: BLE001
                        pass
                time.sleep(min(0.2 * (attempt + 1), 1.0))
                continue
        else:
            raise Busy("other computers kept syncing at the same moment — trying again shortly")
        now = self.clock()
        rep = self.replica()
        pending = not sm.same(rep, remote_doc) if (exists or uploaded) else False
        counts = {s.name: s.describe(rep["stores"].get(s.name) or sm.empty_store()) for s in ss.STORES}
        cloud = {s.name: s.describe(remote_doc["stores"].get(s.name) or sm.empty_store()) for s in ss.STORES}
        self._update(last_sync=now, last_ok=now, last_attempt=now, last_error="", last_code="", fix_url="",
                     pending=bool(pending), counts=counts, cloud=cloud if exists else {}, cloud_exists=exists,
                     last_result={"pulled": pulled, "uploaded": uploaded, "mode": mode})
        return {"ok": True, "pulled": pulled, "uploaded": uploaded, "mode": mode, "counts": counts}

    # -- switches
    def enable(self) -> None:
        self._update(enabled=True, enabled_at=self.clock(), last_error="", last_code="", fix_url="")
        self._account_checked = False
        self.poke(now=True)

    def disable(self) -> None:
        self._update(enabled=False, last_error="", last_code="", fix_url="")

    def delete_remote(self) -> Dict[str, Any]:
        with self._run, _FileLock(self.dir / ".lock"):
            n = self.backend().delete()
        self._update(enabled=False, file={}, cloud_exists=False, cloud={}, last_error="", last_code="", fix_url="")
        return {"ok": True, "deleted": n}

    # -- status for the Studio
    def status(self) -> Dict[str, Any]:
        st = self.state()
        on = bool(st.get("enabled"))
        has_scope = DRIVE_SCOPE in granted()
        code = st.get("last_code") or ""
        if not on:
            state = "off"
        elif self._busy:
            state = "syncing"
        elif code in ("needs_connect", "reconnect") or not has_scope and self._backend is None and backend_factory is None:
            state = "needs_connect"
        elif code == "api_disabled":
            state = "api_disabled"
        elif code in ("offline", "busy", "conflict"):
            state = "offline" if code == "offline" else "retrying"
        elif code:
            state = "error"
        elif st.get("pending"):
            state = "pending"
        elif st.get("last_ok"):
            state = "ok"
        else:
            state = "pending"
        local_items = sum(int(v.get("words", 0) or 0) for v in (st.get("counts") or {}).values())
        return {"ok": True, "enabled": on, "state": state, "account": st.get("account") or {}, "last_sync": st.get("last_ok"),
                "last_attempt": st.get("last_attempt"), "pending": bool(st.get("pending")), "message": st.get("last_error") or "",
                "code": code, "fix_url": st.get("fix_url") or "", "counts": st.get("counts") or {}, "cloud": st.get("cloud") or {},
                "cloud_exists": bool(st.get("cloud_exists")), "last_result": st.get("last_result") or {}, "device": self.device,
                "has_scope": has_scope, "has_client": _has_client(), "local_items": local_items,
                "local_empty": _local_empty(self.folder), "retry_in": max(0, int(self._retry_at - self.clock())) if self._retry_at else 0,
                "file": FILE_NAME, "period": PERIOD, "debounce": DEBOUNCE}

    # -- background loop
    def poke(self, now: bool = False) -> None:
        t = self.clock()
        if now:
            self._debounce_due = t
        else:
            if not self._burst_at or t - self._burst_at > DEBOUNCE_MAX:
                self._burst_at = t
            self._debounce_due = min(t + DEBOUNCE, self._burst_at + DEBOUNCE_MAX)
        self._wake.set()

    def start(self) -> "SyncEngine":
        if self._thread and self._thread.is_alive():
            return self
        self._stop = False
        self._next_periodic = self.clock()      # sync once at start
        self._thread = threading.Thread(target=self._loop, name="khordegir-cloud-sync", daemon=True)
        self._thread.start()
        return self

    def stop(self, flush: bool = False, timeout: float = 8.0) -> None:
        self._stop = True
        self._wake.set()
        if self._thread:
            self._thread.join(timeout=2)
        if flush and self.state().get("enabled"):
            t = threading.Thread(target=self._flush, daemon=True)
            t.start()
            t.join(timeout)

    def _flush(self) -> None:
        try:
            if self.scan() or self.state().get("pending"):
                self.sync(reason="quit")
        except Exception:  # noqa: BLE001
            pass

    def _loop(self) -> None:
        while not self._stop:
            now = self.clock()
            due = [self._next_periodic]
            if self._debounce_due:
                due.append(self._debounce_due)
            when = min(due)
            if self._retry_at and when < self._retry_at and when != self._debounce_due:
                when = self._retry_at
            if when > now:
                self._wake.wait(min(when - now, 30.0))
                self._wake.clear()
                continue
            from_change = bool(self._debounce_due and self._debounce_due <= now)
            self._debounce_due = 0.0
            self._burst_at = 0.0
            self._next_periodic = now + PERIOD
            try:
                if not self.state().get("enabled"):
                    continue
                changed = self.scan()
                if from_change and not changed and not self.state().get("pending") and self.state().get("last_ok"):
                    continue  # nothing new here: the periodic sync brings the other computers' changes
                if self._retry_at and self.clock() < self._retry_at and not from_change:
                    continue
                self.sync(reason="change" if from_change else "periodic")
            except Exception:  # noqa: BLE001 — the loop never dies
                time.sleep(1)


def _has_client() -> bool:
    try:
        return bool(_yt().has_client())
    except Exception:  # noqa: BLE001
        return False


def _local_empty(folder: Path) -> bool:
    try:
        return all(not (s.read(folder).get("entries") or {}) for s in ss.STORES)
    except Exception:  # noqa: BLE001
        return False


# ------------------------------------------------------------------ engines per settings folder
_ENGINES: Dict[str, SyncEngine] = {}
_eng_lock = threading.Lock()


def _key(folder: Path) -> str:
    try:
        return str(Path(folder).expanduser().resolve())
    except OSError:
        return str(folder)


def engine(folder: Path) -> SyncEngine:
    with _eng_lock:
        k = _key(folder)
        if k not in _ENGINES:
            _ENGINES[k] = SyncEngine(Path(folder))
        return _ENGINES[k]


def start(folder: Path) -> SyncEngine:
    """The Studio: sync at start, after changes, every 10 minutes (only when the user turned sync on)."""
    if os.environ.get("KHORDEGIR_NO_CLOUD_SYNC") == "1":
        return engine(folder)
    return engine(folder).start()


def stop_all(flush: bool = True) -> None:
    for e in list(_ENGINES.values()):
        e.stop(flush=flush)


def local_changed(folder: Path) -> None:
    """Called by the stores after they save: the change is synced ~10 s later (a burst of changes once)."""
    if getattr(_applying, "on", False):
        return
    e = _ENGINES.get(_key(folder))
    if e is not None and e._thread is not None and e.state().get("enabled"):
        e.poke()


# ------------------------------------------------------------------ connect: one more permission on the Google sign-in
_CONNECT: Dict[str, Any] = {"running": False, "url": "", "error": "", "code": "", "done": False, "cancel": False, "opened": False}
_YT_SCOPES = ("https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube",
              "https://www.googleapis.com/auth/yt-analytics.readonly", "https://www.googleapis.com/auth/youtube.force-ssl")


def connect_start(folder: Path, body: Optional[Dict[str, Any]] = None,
                  open_url: Optional[Callable[[str], bool]] = None) -> Dict[str, Any]:
    """Turn sync on. When the sign-in already has the Drive permission it is just switched on and synced; otherwise
    Google's consent page opens (the same sign-in as YouTube, one extra permission)."""
    yt = _yt()
    body = body or {}
    eng = engine(folder)
    fake = eng._backend is not None or backend_factory is not None
    if fake or (DRIVE_SCOPE in granted() and not yt._read_token().get("revoked")):
        eng.enable()
        res = eng.sync(reason="connect")
        return {"ok": True, "connected": True, "result": res, "status": status(folder)}
    if not yt.has_client():
        return {"ok": False, "code": "not_set_up",
                "error": "Google sign-in is not set up in this Studio yet — set it up once in Channel → Connect YouTube… "
                         "(the same setup), then press Connect Google Drive"}
    if _CONNECT["running"]:
        if not body.get("restart"):
            return {"ok": True, "running": True, "url": _CONNECT["url"], "opened": _CONNECT["opened"]}
        _CONNECT["cancel"] = True
        for _ in range(40):
            if not _CONNECT["running"]:
                break
            time.sleep(0.05)
    _CONNECT.update(running=True, url="", error="", code="", done=False, cancel=False, opened=False)
    got = threading.Event()
    hint = (eng.state().get("account") or {}).get("email", "")

    def on_url(u: str) -> None:
        _CONNECT["url"] = u
        if body.get("open_browser", True) is not False:
            if open_url is None:
                from .live_publish import open_system_browser
                _CONNECT["opened"] = open_system_browser(u)
            else:
                _CONNECT["opened"] = bool(open_url(u))
        got.set()

    def run() -> None:
        tf = yt.token_file()
        backup = tf.read_bytes() if tf.is_file() else None
        before = set(yt.granted_scopes(yt._read_token())) if backup else set()
        try:
            yt.login(open_browser=False, log=lambda m: None, on_url=on_url, cancel=lambda: _CONNECT["cancel"],
                     scopes=[DRIVE_SCOPE], login_hint=hint)
            after = set(yt.granted_scopes(yt._read_token()))
            if before & set(_YT_SCOPES) and not after & set(_YT_SCOPES):
                # include_granted_scopes keeps YouTube's permissions only for the same account: another account was
                # picked — put the YouTube sign-in back as it was
                if backup is not None:
                    yt._write_private(tf, json.loads(backup.decode("utf-8")))
                raise SyncError("You picked a different Google account than the one your YouTube channel uses. Press "
                                "Connect Google Drive again and choose the same account — cloud sync shares that sign-in.",
                                code="other_account")
            eng.enable()
            eng.sync(reason="connect")
            _CONNECT["done"] = True
        except Exception as e:  # noqa: BLE001
            _CONNECT["error"] = str(e)
            _CONNECT["code"] = getattr(e, "code", "") or ""
        finally:
            _CONNECT["running"] = False
            got.set()

    threading.Thread(target=run, name="khordegir-drive-connect", daemon=True).start()
    got.wait(10)
    return {"ok": not _CONNECT["error"], "running": _CONNECT["running"], "url": _CONNECT["url"],
            "opened": _CONNECT["opened"], "error": _CONNECT["error"], "code": _CONNECT["code"]}


def status(folder: Path) -> Dict[str, Any]:
    out = engine(folder).status()
    out["connect"] = {k: v for k, v in _CONNECT.items() if k != "cancel"}
    return out


# ------------------------------------------------------------------ HTTP (live.py routes /live/sync/*)
def handle_http(folder: Path, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
    body = body if isinstance(body, dict) else {}
    eng = engine(folder)
    if method == "GET" and path == "/live/sync/status":
        return 200, status(folder)
    if method != "POST":
        return 404, {"ok": False, "error": "no such sync endpoint"}
    if path == "/live/sync/now":
        mode = "pull" if body.get("mode") == "pull" else "both"
        if not eng.state().get("enabled"):
            return 200, {"ok": False, "code": "off", "error": "Cloud sync is off — press Connect Google Drive first",
                         "status": status(folder)}
        res = eng.sync(mode=mode, reason="button")
        return 200, dict(res, status=status(folder))
    if path == "/live/sync/connect":
        return 200, connect_start(folder, body)
    if path == "/live/sync/disconnect":
        _CONNECT["cancel"] = True
        eng.disable()
        return 200, {"ok": True, "status": status(folder)}
    if path == "/live/sync/delete-remote":
        try:
            res = eng.delete_remote()
        except SyncError as e:
            return 200, {"ok": False, "code": e.code, "error": str(e), "fix_url": e.info.get("fix_url", ""), "status": status(folder)}
        return 200, dict(res, status=status(folder))
    return 404, {"ok": False, "error": "no such sync endpoint"}


# ------------------------------------------------------------------ CLI: khordegir sync
def add_parser(sub: Any) -> None:
    p = sub.add_parser("sync", help="Cloud sync of My words + Word Play progress to your Google Drive (hidden app folder): "
                                    "--status (default), --now, --restore (download only)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--status", action="store_true", help="Show whether sync is on, the account, the last sync")
    g.add_argument("--now", action="store_true", help="Sync now (through the running Studio when one is open)")
    g.add_argument("--restore", action="store_true", help="Download from Drive and merge into this computer (uploads nothing)")
    p.add_argument("--json", action="store_true", help="Machine-readable output")


def _running_studio() -> Optional[int]:
    from .live import khordegir_answers
    for port in range(8765, 8771):
        if khordegir_answers(port, timeout=0.8):
            return port
    return None


def _post_local(port: int, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
    import urllib.request
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    with direct.open(req, timeout=120) as r:
        return json.loads(r.read() or b"{}")


def _ago(t: Any) -> str:
    if not t:
        return "never"
    s = max(0, int(time.time() - float(t)))
    return "just now" if s < 60 else f"{s // 60} min ago" if s < 3600 else f"{s // 3600} h ago" if s < 86400 else f"{s // 86400} days ago"


def cli(args: Any) -> int:
    from .prefs_store import config_dir
    folder = config_dir()
    if args.now or args.restore:
        mode = "pull" if args.restore else "both"
        port = _running_studio()
        if port:  # the Studio owns the files while it runs: ask it
            res = _post_local(port, "/live/sync/now", {"mode": mode})
        else:
            eng = engine(folder)
            res = eng.sync(mode=mode, reason="cli") if eng.state().get("enabled") else \
                {"ok": False, "code": "off", "error": "Cloud sync is off — open the Studio → File → Preferences → Cloud sync → Connect Google Drive"}
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
        elif res.get("ok"):
            got = res.get("pulled") or {}
            words = got.get("words") or {}
            print("✓ Synced" + (" (downloaded only)" if mode == "pull" else "") +
                  (f" — {words.get('added', 0)} new, {words.get('changed', 0)} changed, {words.get('removed', 0)} removed word(s) from the cloud"
                   if words else " — nothing new from the cloud") + (" · uploaded" if res.get("uploaded") else ""))
        else:
            print("✗ " + str(res.get("error") or res.get("message") or res.get("code")))
            if res.get("fix_url"):
                print("  Fix: " + res["fix_url"])
        return 0 if res.get("ok") else 1
    st = status(folder)
    if args.json:
        print(json.dumps(st, ensure_ascii=False, indent=1, default=str))
        return 0
    acct = st.get("account") or {}
    print(f"Cloud sync: {'on' if st['enabled'] else 'off'} · {st['state']}")
    if acct.get("email"):
        print(f"  Google account: {acct.get('name') or ''} <{acct['email']}>".replace("  <", " <"))
    print(f"  Last sync: {_ago(st.get('last_sync'))}" + (" · changes waiting to upload" if st.get("pending") else ""))
    for name, c in (st.get("counts") or {}).items():
        print(f"  {name}: " + ", ".join(f"{k} {v}" for k, v in c.items()))
    if st.get("message"):
        print("  " + st["message"])
    if st.get("fix_url"):
        print("  Fix: " + st["fix_url"])
    print(f"  Where: Google Drive → hidden app folder (appDataFolder) → {FILE_NAME}; this computer: {sync_dir(folder)}")
    return 0
