"""Publish an episode to YouTube with every upload field filled from the project (YouTube Data API v3).

    python3 -m khordegir youtube login --client-secret ~/Downloads/client_secret_….json   # once (browser opens)
    python3 -m khordegir youtube whoami
    python3 -m khordegir publish videos/<slug> --dry-run           # every field + limit checks, no API call
    python3 -m khordegir publish videos/<slug>                     # upload, thumbnail, playlist, next free slot
    python3 -m khordegir publish videos/<slug> --when 2026-12-23T20:00Z --video recordings/take-final.mp4
    python3 -m khordegir publish videos/<slug> --kit               # upload kit folder for a manual upload

Where the fields come from (first hit wins): the ``youtube:`` block of video.yaml → metadata.json → PLAN.md (headings or
``Key: value`` lines) → channel.yaml defaults. Music credits come from ``<video>.music-credits.txt``, image credits from
``img/LICENSES.md``. Setup, Google's policy and quota: docs/youtube-publish.md.

Secrets never touch the repo: the token lives in ``~/.khordegir/`` (``KHORDEGIR_CONFIG_DIR``). The app's Google sign-in
setup (its OAuth client) comes from, first hit wins: ``KHORDEGIR_GOOGLE_CLIENT`` / ``KHORDEGIR_GOOGLE_CLIENT_ID`` +
``_SECRET`` → one imported in the Studio (``~/.khordegir/youtube-client-secret.json``) → the app-level file
``khordegir-studio/config/google_oauth_client.json`` (git-ignored, shipped inside the desktop app). With any of them,
Connect is one button: the system browser opens, the owner presses Allow, done (see :func:`client_info`).
No Google client library is needed — plain HTTPS (urllib); tests replace :func:`http`.
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import io
import json
import os
import re
import secrets
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import channel as chn
from . import playlists as pls

# KHORDEGIR_GOOGLEAPIS_BASE: a stand-in for https://www.googleapis.com (the background uploader's integration test runs
# a real `khordegir publish` in other processes against a local fake resumable-upload server)
_GAPI = (os.environ.get("KHORDEGIR_GOOGLEAPIS_BASE") or "https://www.googleapis.com").rstrip("/")
API = f"{_GAPI}/youtube/v3"
UPLOAD = f"{_GAPI}/upload/youtube/v3"
AUTH_URI = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URI = "https://oauth2.googleapis.com/token"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube",
          "https://www.googleapis.com/auth/yt-analytics.readonly", "https://www.googleapis.com/auth/youtube.force-ssl"]
# youtube.force-ssl: captions.insert accepts only it (or youtubepartner) — https://developers.google.com/youtube/v3/docs/captions/insert
SCOPE_NAMES = {SCOPES[0]: "uploading", SCOPES[1]: "playlists and scheduling", SCOPES[2]: "Analytics", SCOPES[3]: "captions"}
# Preferences → Cloud sync (cloud_sync.py): the Studio's own hidden folder in the user's Google Drive, added to the same
# sign-in on demand (incremental: include_granted_scopes keeps every YouTube permission)
DRIVE_APPDATA = "https://www.googleapis.com/auth/drive.appdata"
ANALYTICS = "https://youtubeanalytics.googleapis.com/v2/reports"
TITLE_MAX = 100
DESC_MAX = 5000
TAGS_MAX = 500
THUMB_MAX = 2 * 1024 * 1024
THUMB_SIZE = (1280, 720)
CHUNK = 4 * 1024 * 1024  # multiple of 256 KiB, as the resumable protocol wants; small enough that a dropped chunk on a slow line costs little


class YouTubeError(RuntimeError):
    """``code`` names the problem for :mod:`youtube_fix` (``api_disabled``, ``access_denied`` …); ``info`` its details."""

    def __init__(self, msg: str = "", code: str = "", **info: Any) -> None:
        super().__init__(msg)
        self.code = code
        self.info = info


class ApiDisabled(YouTubeError):
    """Google answered "API not enabled in project N" (SERVICE_DISABLED / accessNotConfigured): ``info`` holds
    ``api`` (e.g. youtube.googleapis.com), ``project`` and ``fix_url`` — the exact page with the Enable button."""


# ------------------------------------------------------------------ files outside the repo
def config_dir() -> Path:
    from .prefs_store import config_dir as cd
    return cd()


def secret_file() -> Path:
    return config_dir() / "youtube-client-secret.json"


def token_file() -> Path:
    return config_dir() / "youtube-token.json"


# ------------------------------------------------------------------ where the app's Google sign-in setup comes from
APP_CLIENT_NAME = "google_oauth_client.json"
ENV_CLIENT = "KHORDEGIR_GOOGLE_CLIENT"              # a path to the JSON, or the JSON text itself
ENV_CLIENT_ID = "KHORDEGIR_GOOGLE_CLIENT_ID"        # … or the two values
ENV_CLIENT_SECRET = "KHORDEGIR_GOOGLE_CLIENT_SECRET"
ENV_APP_CONFIG = "KHORDEGIR_APP_CONFIG_DIR"         # moves the app-level config folder (tests, packagers)
SOURCE_LABELS = {"env": "set by the environment", "imported": "imported on this computer", "bundled": "built into the app"}


def app_config_dirs() -> List[Path]:
    """Folders searched for the app-level ``google_oauth_client.json``: ``khordegir-studio/config/`` (also inside the
    packaged desktop app, which ships the whole khordegir-studio folder), then the repo's ``config/``."""
    env = os.environ.get(ENV_APP_CONFIG)
    if env:
        return [Path(env).expanduser()]
    studio = Path(__file__).resolve().parent.parent
    return [studio / "config", studio.parent / "config"]


def bundled_client_file() -> Optional[Path]:
    for d in app_config_dirs():
        f = d / APP_CLIENT_NAME
        if f.is_file():
            return f
    return None


def normalize_client(d: Any) -> Dict[str, Any]:
    """Google's downloaded JSON (``{"installed": {…}}``) or the bare ``{"client_id", "client_secret"}`` pair →
    Google's Desktop-app shape with its endpoints filled in."""
    if not isinstance(d, dict):
        raise YouTubeError("not a Google sign-in setup file", code="bad_client")
    if "installed" in d or "web" in d or d.get("type") == "service_account":
        return d
    cid = str(d.get("client_id") or d.get("clientId") or "").strip()
    sec = str(d.get("client_secret") or d.get("clientSecret") or "").strip()
    out = {"client_id": cid, "client_secret": sec, "auth_uri": "https://accounts.google.com/o/oauth2/auth",
           "token_uri": TOKEN_URI, "redirect_uris": ["http://localhost"]}
    if d.get("project_id"):
        out["project_id"] = d["project_id"]
    return {"installed": out}


def _env_client() -> Optional[Dict[str, Any]]:
    cid = os.environ.get(ENV_CLIENT_ID, "").strip()
    if cid:
        return normalize_client({"client_id": cid, "client_secret": os.environ.get(ENV_CLIENT_SECRET, "")})
    raw = os.environ.get(ENV_CLIENT, "").strip()
    if not raw:
        return None
    text = raw if raw.startswith("{") else Path(raw).expanduser().read_text(encoding="utf-8")
    return normalize_client(json.loads(text))


def client_info() -> Dict[str, Any]:
    """The sign-in setup the app uses now: ``source`` env | imported | bundled | "" (none), ``where`` (file or
    variable), ``client`` (Google's inner dict), ``project_id``; ``problems`` lists sources that were present but
    unusable (they are skipped, never fatal)."""
    from . import youtube_setup as ys
    problems: List[str] = []
    cands: List[Tuple[str, str, Callable[[], Optional[Dict[str, Any]]]]] = [
        ("env", ENV_CLIENT_ID if os.environ.get(ENV_CLIENT_ID) else ENV_CLIENT, _env_client),
        ("imported", str(secret_file()), lambda: json.loads(secret_file().read_text(encoding="utf-8")) if secret_file().is_file() else None),
    ]
    bf = bundled_client_file()
    if bf:
        cands.append(("bundled", str(bf), lambda: normalize_client(json.loads(bf.read_text(encoding="utf-8")))))
    for src, where, load in cands:
        try:
            d = load()
        except (OSError, ValueError, YouTubeError) as e:
            problems.append(f"{where}: {e}")
            continue
        if d is None:
            continue
        chk = ys.check_client(json.dumps(d))
        c = d.get("installed") or d.get("web") or {}
        hard = [e for e in chk["errors"] if "does not look like" not in e]   # an odd-looking id is Google's call to make
        if hard or not c.get("client_id"):
            problems.append(f"{where}: " + "; ".join(hard or chk["errors"]))
            continue
        return {"source": src, "where": where, "client": c, "project_id": c.get("project_id", ""), "problems": problems}
    return {"source": "", "where": "", "client": {}, "project_id": "", "problems": problems}


def has_client() -> bool:
    return bool(client_info()["source"])


def _write_private(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # its own temp file per process + thread: two uploads refreshing at once never write into one half-written file
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(obj, indent=1), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(path)


# ------------------------------------------------------------------ HTTP (tests replace this)
def http(method: str, url: str, headers: Optional[Dict[str, str]] = None, data: Optional[bytes] = None,
         timeout: float = 300) -> Tuple[int, Dict[str, str], bytes]:
    """One Google API call through the shared resilient layer (net.request, docs/weak-internet.md): ``timeout`` is a
    stall limit (no byte for that long), never a limit on a slow answer. GET/DELETE and the token endpoint (a refresh
    grant is idempotent) are retried on drops / 429 / 5xx with backoff + jitter; an upload PUT is tried once here — the
    resumable upload loop (upload_video) asks YouTube for its offset and continues itself. A network failure raises
    an OSError (net.NetError), as before."""
    from . import net
    m = method.upper()
    token = "oauth2.googleapis.com/token" in url or url.rstrip("/").endswith("/token")
    idem = m in ("GET", "HEAD", "DELETE") or token
    import http.client
    try:
        r = net.request(m, url, headers or {}, data, idempotent=idem, attempts=None if idem else 1, stall=timeout,
                        what=url.split("?")[0].split("/")[2] if "//" in url else "Google")
    except http.client.HTTPException as e:
        # IncompleteRead / RemoteDisconnected / BadStatusLine are a dropped line, not a bug: as an OSError the upload
        # loop asks YouTube for its offset and the uploader retries, instead of ending the publish as "fatal"
        raise net.NetError(f"the connection to Google dropped mid-answer ({type(e).__name__})", "offline") from e
    return r.status, r.headers, r.body


def _jcall(method: str, url: str, token: str, body: Any = None, ctype: str = "application/json",
           raw: Optional[bytes] = None) -> Dict[str, Any]:
    h = {"Authorization": f"Bearer {token}"}
    data = raw
    if body is not None:
        data = json.dumps(body).encode("utf-8")
    if data is not None:
        h["Content-Type"] = ctype
    st, _, b = http(method, url, h, data)
    if st >= 300:
        dis = api_disabled_info(b)
        if dis:
            raise ApiDisabled(f"{dis['name']} is switched off in your Google Cloud project — turn it on once "
                              f"({dis['fix_url']}), then try again", code="api_disabled", **dis)
        raise YouTubeError(f"{method} {url.split('?')[0]} → HTTP {st}: {_err(b)}")
    return json.loads(b or b"{}")


API_NAMES = {"youtube.googleapis.com": "The YouTube Data API", "youtubeanalytics.googleapis.com": "The YouTube Analytics API",
             "drive.googleapis.com": "The Google Drive API"}


def api_disabled_info(b: bytes) -> Optional[Dict[str, str]]:
    """Google's "API has not been used in project N before or it is disabled" answer → which API, which project and
    the exact page that turns it on. Both shapes: ``errors[].reason == accessNotConfigured`` (+ the link in the
    message) and ``details[]`` ErrorInfo ``SERVICE_DISABLED`` with ``metadata.activationUrl``."""
    try:
        e = json.loads(b or b"{}").get("error")
    except (ValueError, AttributeError):
        return None
    if not isinstance(e, dict):
        return None
    reasons = {str(x.get("reason", "")) for x in e.get("errors") or [] if isinstance(x, dict)}
    meta: Dict[str, Any] = {}
    for d in e.get("details") or []:
        if isinstance(d, dict) and d.get("reason") == "SERVICE_DISABLED":
            meta = d.get("metadata") or {}
            reasons.add("SERVICE_DISABLED")
    msg = str(e.get("message") or "")
    if not (reasons & {"accessNotConfigured", "SERVICE_DISABLED"} or "has not been used in project" in msg):
        return None
    m = re.search(r"https://console\.(?:developers|cloud)\.google\.com/apis/api/([\w.-]+)/overview\?project=(\w[\w-]*)", msg)
    api = str(meta.get("service") or (m.group(1) if m else "") or "youtube.googleapis.com")
    proj = str(meta.get("consumer", "")).replace("projects/", "") or (m.group(2) if m else "")
    if not proj:
        pm = re.search(r"in project (\w[\w-]*)", msg)
        proj = pm.group(1) if pm else ""
    url = str(meta.get("activationUrl") or (m.group(0) if m else "")) or \
        f"https://console.cloud.google.com/apis/library/{api}" + (f"?project={proj}" if proj else "")
    return {"api": api, "project": proj, "fix_url": url, "name": API_NAMES.get(api, api)}


def _err(b: bytes) -> str:
    try:
        e = json.loads(b).get("error")
        if isinstance(e, dict):
            reasons = ", ".join(x.get("reason", "") for x in e.get("errors") or [])
            return f"{e.get('message', '')} ({reasons})" if reasons else str(e.get("message", ""))
        return str(e or b[:300])
    except (ValueError, AttributeError):
        return b[:300].decode("utf-8", "replace")


# ------------------------------------------------------------------ OAuth (installed-app loopback flow + PKCE)
class ReconnectNeeded(YouTubeError):
    """The stored sign-in no longer works (revoked, expired, Testing-mode 7-day limit): the user must press Connect again."""

    def __init__(self, msg: str, reason: str = "revoked") -> None:
        super().__init__(msg, code=reason)
        self.reason = reason


class ScopeMissing(YouTubeError):
    """The sign-in predates a permission this feature needs (e.g. Analytics): reconnect once to grant it."""


SETUP_HINT = "open the Studio → Channel → Connect YouTube (or run `python3 -m khordegir youtube setup`)"
TESTING_MODE_HELP = (
    "Google ended this sign-in because your Google Cloud app is still in “Testing” mode — Google signs Testing apps "
    "out after 7 days. Fix it once: open https://console.cloud.google.com/auth/audience , press “Publish app” "
    "(status “In production”), then press Connect YouTube again. You will see a “Google hasn't verified this app” "
    "screen when you connect: that is expected for your own app — choose Advanced → Continue. (docs/youtube-publish.md)")


def _client(path: Optional[str | Path] = None) -> Dict[str, Any]:
    if not path:
        info = client_info()
        if not info["source"]:
            raise YouTubeError("YouTube is not set up yet (no Google sign-in setup: add config/google_oauth_client.json, "
                               f"import one, or follow the guided setup) — {SETUP_HINT}", code="not_set_up")
        return info["client"]
    p = Path(path).expanduser()
    if not p.is_file():
        raise YouTubeError(f"no such file: {p}", code="not_set_up")
    d = normalize_client(json.loads(p.read_text(encoding="utf-8")))
    c = d.get("installed") or d.get("web") or d
    if not c.get("client_id"):
        raise YouTubeError(f"{p.name} is not an OAuth client file (no client_id)", code="bad_client")
    return c


def auth_url(client: Dict[str, Any], redirect: str, state: str, challenge: str, scopes: Optional[List[str]] = None,
             select_account: bool = False, login_hint: str = "") -> str:
    """``select_account`` makes Google show its account / channel chooser even when one account is signed in (used by
    "Use a different channel" and the client_user_mismatch / no-channel fixes)."""
    q = {"client_id": client["client_id"], "redirect_uri": redirect, "response_type": "code", "scope": " ".join(scopes or SCOPES),
         "access_type": "offline", "prompt": "select_account consent" if select_account else "consent",
         "include_granted_scopes": "true", "state": state, "code_challenge": challenge, "code_challenge_method": "S256"}
    if login_hint:
        q["login_hint"] = login_hint
    return (client.get("auth_uri") or AUTH_URI) + "?" + urllib.parse.urlencode(q)


def exchange_code(client: Dict[str, Any], code: str, redirect: str, verifier: str,
                  scopes: Optional[List[str]] = None) -> Dict[str, Any]:
    body = urllib.parse.urlencode({"code": code, "client_id": client["client_id"], "client_secret": client.get("client_secret", ""),
                                   "redirect_uri": redirect, "grant_type": "authorization_code", "code_verifier": verifier}).encode()
    st, _, b = http("POST", client.get("token_uri") or TOKEN_URI, {"Content-Type": "application/x-www-form-urlencoded"}, body)
    if st >= 300:
        code = _oauth_error(b)
        raise YouTubeError(f"Google refused the sign-in code: {_err(b)}", code=code or "exchange_failed")
    tok = json.loads(b)
    tok["expires_at"] = time.time() + float(tok.get("expires_in", 3600)) - 60
    tok["obtained_at"] = time.time()          # when this refresh token was issued (Testing-mode 7-day detection)
    tok["client_id"] = client["client_id"]    # a token only works with the client that got it
    _note_refresh_expiry(tok, tok)
    tok.setdefault("scope", " ".join(scopes or SCOPES))
    return tok


def _oauth_error(b: bytes) -> str:
    try:
        j = json.loads(b or b"{}")
        return str(j.get("error") or "") if isinstance(j, dict) and isinstance(j.get("error"), str) else ""
    except ValueError:
        return ""


def _note_refresh_expiry(tok: Dict[str, Any], answer: Dict[str, Any]) -> None:
    """Google adds ``refresh_token_expires_in`` (604799 s) when the sign-in itself is time-limited — what a Google Cloud
    app in Testing mode gets. Remember the end so the Studio can warn ahead of time instead of failing on day 7."""
    if answer.get("refresh_token_expires_in") not in (None, ""):
        try:
            tok["refresh_expires_at"] = time.time() + float(answer["refresh_token_expires_in"])
        except (TypeError, ValueError):
            return
        tok["time_limited"] = True


CONSENT_ERRORS = {
    "access_denied": "Sign-in was cancelled, or this Google account may not use the app. If the app is still in Testing, "
                     "add the account as a test user (https://console.cloud.google.com/auth/audience) — or press “Publish app” there.",
    "client_user_mismatch": "Google said “This client is restricted to personal use only” (client_user_mismatch): the app was "
                            "made in Google's Personal mode, which refuses Brand Account channels. Open Google Auth Platform → "
                            "Audience (https://console.cloud.google.com/auth/audience), switch the app to External, press "
                            "“Publish app”, then Reconnect.",
    "org_internal": "The app's audience is “Internal”: only accounts of that Google Workspace organisation can sign in. "
                    "Set the audience to External (https://console.cloud.google.com/auth/audience).",
    "admin_policy_enforced": "Your Google Workspace administrator blocks this app for YouTube. Ask them to allow it, or use a personal Google account.",
    "redirect_uri_mismatch": "Google refused the return address: the setup file is not of the “Desktop app” kind. Create a "
                             "Desktop app client (https://console.cloud.google.com/auth/clients/create) and add its file.",
}


def login(client_secret: Optional[str] = None, open_browser: bool = True, port: int = 0,
          log: Callable[[str], None] = print, on_url: Optional[Callable[[str], None]] = None,
          timeout: float = 300, cancel: Optional[Callable[[], bool]] = None, select_account: bool = False,
          login_hint: str = "", scopes: Optional[List[str]] = None) -> Dict[str, Any]:
    """Copy the client file into ~/.khordegir (when given), open Google's consent page, catch the redirect on
    127.0.0.1 and store the token. ``on_url`` gets the sign-in URL (the Studio opens it in a new tab). Returns whoami().

    ``scopes``: ask for these permissions only, added to the ones already granted (``include_granted_scopes``) — e.g.
    :data:`DRIVE_APPDATA` for cloud sync. The YouTube channel card is left as it is and ``{"scope": ...}`` is returned."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    if client_secret:
        from . import youtube_setup as ys
        ys.save_client(Path(client_secret).expanduser().read_text(encoding="utf-8"))
    client = _client()
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(48)).rstrip(b"=").decode()
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    got: Dict[str, str] = {}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            if q.get("state") == state:
                got.update(q)
            ok = "code" in got
            err = q.get("error", "")
            msg = ("✓ Connected — you can close this tab and go back to Khordegir Studio." if ok
                   else "Sign-in did not finish: " + html_escape(CONSENT_ERRORS.get(err, err or "no code")))
            body = (f"<html><head><meta charset='utf-8'><title>Khordegir Studio</title></head><body style='font:17px system-ui,"
                    f"sans-serif;padding:48px;background:#0A0E15;color:#eee'><h2 style='color:#D4A52A'>Khordegir Studio</h2>"
                    f"<p>{msg}</p></body></html>").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = HTTPServer(("127.0.0.1", port), H)
    redirect = f"http://127.0.0.1:{srv.server_address[1]}"
    url = auth_url(client, redirect, state, challenge, scopes=scopes, select_account=select_account, login_hint=login_hint)
    log("Open this page to connect your YouTube channel (it opens by itself if it can):\n  " + url)
    if on_url:
        on_url(url)
    if open_browser:
        import webbrowser
        webbrowser.open(url)
    srv.timeout = 1.0
    t0 = time.time()
    try:
        while "code" not in got and "error" not in got and time.time() - t0 < timeout:
            if cancel and cancel():
                raise YouTubeError("sign-in cancelled", code="cancelled")
            srv.handle_request()
    finally:
        srv.server_close()
    if "code" not in got:
        e = got.get("error", "")
        raise YouTubeError("sign-in did not finish: " + (CONSENT_ERRORS.get(e, e) if e else f"timed out after {int(timeout)} s"),
                           code=e or "timeout")
    tok = exchange_code(client, got["code"], redirect, verifier, scopes=scopes)
    old = _read_token()
    if not tok.get("refresh_token") and old.get("refresh_token"):
        tok["refresh_token"] = old["refresh_token"]
    _write_private(token_file(), tok)
    if scopes:  # one more permission on the same sign-in: the channel and its cache are untouched
        return {"scope": tok.get("scope", "")}
    cf = channel_cache_file()
    keep = ""
    try:
        keep = json.loads(cf.read_text(encoding="utf-8")).get("selected", "") if cf.is_file() else ""
    except (OSError, ValueError):
        pass
    cf.unlink(missing_ok=True)
    if keep:                      # a reconnect keeps the channel the user picked
        _write_private(cf, {"selected": keep})
    return whoami(refresh=True)


def html_escape(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def channel_cache_file() -> Path:
    return config_dir() / "youtube-channel.json"


def _read_token() -> Dict[str, Any]:
    f = token_file()
    if not f.is_file():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def logout() -> bool:
    f = token_file()
    if not f.is_file():
        return False
    try:
        tok = json.loads(f.read_text(encoding="utf-8"))
        t = tok.get("refresh_token") or tok.get("access_token")
        if t:
            http("POST", "https://oauth2.googleapis.com/revoke", {"Content-Type": "application/x-www-form-urlencoded"},
                 urllib.parse.urlencode({"token": t}).encode(), timeout=20)
    except (OSError, ValueError):
        pass
    f.unlink(missing_ok=True)
    channel_cache_file().unlink(missing_ok=True)
    return True


def granted_scopes(tok: Optional[Dict[str, Any]] = None) -> List[str]:
    tok = _read_token() if tok is None else tok
    # a token saved before scopes were recorded was granted the two scopes of that version
    return (tok.get("scope") or " ".join(SCOPES[:2])).split()


def missing_scopes(tok: Optional[Dict[str, Any]] = None) -> List[str]:
    g = set(granted_scopes(tok))
    return [s for s in SCOPES if s not in g]


def explain_refresh_error(b: bytes, tok: Dict[str, Any], now: Optional[float] = None) -> Tuple[str, str]:
    """(reason, plain message) for a refused refresh. reason: testing_expired | revoked | client | other."""
    try:
        j = json.loads(b or b"{}")
    except ValueError:
        j = {}
    err = str(j.get("error") or "") if isinstance(j, dict) else ""
    desc = str(j.get("error_description") or "") if isinstance(j, dict) else ""
    now = now or time.time()
    age = now - float(tok.get("obtained_at") or 0) if tok.get("obtained_at") else None
    ends = float(tok.get("refresh_expires_at") or 0)
    if err == "invalid_grant":
        if (ends and now >= ends - 3600) or (age is not None and 6.5 * 86400 <= age <= 8.5 * 86400):
            return "testing_expired", TESTING_MODE_HELP
        return "revoked", ("Your YouTube connection was removed or has expired (Google: “" + (desc or err) + "”). "
                           "Press Connect YouTube to sign in again — it takes a few seconds." +
                           (" If this keeps happening every week, your Google Cloud app is still in Testing mode: " + TESTING_MODE_HELP
                            if age is None else ""))
    if err in ("invalid_client", "unauthorized_client", "deleted_client"):
        return "client", ("Google no longer accepts this app's client file (it was deleted or its secret changed). "
                          "Add a fresh client file in Channel → Connect YouTube → Setup.")
    return "other", f"could not refresh the YouTube sign-in ({desc or err or _err(b)})"


class _TokenLock:
    """One refresh of the YouTube sign-in at a time across processes (several uploads / Studio windows): the second one
    waits, then reads the token the first one just saved instead of refreshing again (POSIX flock; a no-op elsewhere)."""

    def __enter__(self):
        self.fh = None
        try:
            import fcntl
            f = token_file()
            f.parent.mkdir(parents=True, exist_ok=True)
            self.fh = open(f.with_name(f.name + ".lock"), "a+")
            fcntl.flock(self.fh.fileno(), fcntl.LOCK_EX)
        except (ImportError, OSError):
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


def access_token(force: bool = False) -> str:
    """A valid access token, refreshed silently when it is about to expire (or when ``force``: after a 401)."""
    f = token_file()
    if f.is_file():
        try:  # fast path: still valid, no lock
            tok = json.loads(f.read_text(encoding="utf-8"))
            if not force and not tok.get("revoked") and tok.get("access_token") and float(tok.get("expires_at", 0)) > time.time():
                return tok["access_token"]
        except (OSError, ValueError):
            pass
    with _TokenLock():
        if force:  # another process may have refreshed while this one waited for the lock: use its token
            try:
                tok = json.loads(f.read_text(encoding="utf-8"))
                if tok.get("access_token") and float(tok.get("refreshed_at", 0)) > time.time() - 30 and float(tok.get("expires_at", 0)) > time.time():
                    return tok["access_token"]
            except (OSError, ValueError):
                pass
        return _access_token_locked(force)


def _access_token_locked(force: bool = False) -> str:
    f = token_file()
    if not f.is_file():
        raise YouTubeError(f"not signed in to YouTube — {SETUP_HINT}")
    tok = json.loads(f.read_text(encoding="utf-8"))
    if tok.get("revoked"):
        raise ReconnectNeeded(tok.get("revoked_message") or "Your YouTube connection has expired — press Connect YouTube again.",
                              tok.get("revoked_reason") or "revoked")
    if not force and tok.get("access_token") and float(tok.get("expires_at", 0)) > time.time():
        return tok["access_token"]
    if not tok.get("refresh_token"):
        raise ReconnectNeeded("the YouTube sign-in expired — press Connect YouTube (or run `python3 -m khordegir youtube login`)")
    client = _client()
    if tok.get("client_id") and tok["client_id"] != client["client_id"]:
        msg = ("The app's Google sign-in setup changed since you connected, so YouTube needs one new Allow. "
               "Press Reconnect — it takes a few seconds.")
        tok.update(revoked=True, revoked_reason="client_changed", revoked_message=msg, access_token="")
        _write_private(f, tok)
        raise ReconnectNeeded(msg, "client_changed")
    body = urllib.parse.urlencode({"client_id": client["client_id"], "client_secret": client.get("client_secret", ""),
                                   "refresh_token": tok["refresh_token"], "grant_type": "refresh_token"}).encode()
    st, b = 0, b""
    for attempt in range(2):           # one quiet retry: a dropped Wi-Fi is not a reason to ask anyone to reconnect
        try:
            st, _, b = http("POST", client.get("token_uri") or TOKEN_URI, {"Content-Type": "application/x-www-form-urlencoded"}, body, timeout=30)
        except OSError as e:
            if attempt:
                raise YouTubeError("could not reach Google to refresh the YouTube sign-in (no internet?) — you are still "
                                   f"connected; it will work again once the connection is back ({e.__class__.__name__})", code="offline")
            time.sleep(RETRY_PAUSE)
            continue
        if st >= 500 and not attempt:
            time.sleep(RETRY_PAUSE)
            continue
        break
    if st >= 300:
        reason, msg = explain_refresh_error(b, tok)
        if reason in ("testing_expired", "revoked", "client"):
            tok.update(revoked=True, revoked_reason=reason, revoked_message=msg, access_token="")
            _write_private(f, tok)
            raise ReconnectNeeded(msg, reason)
        raise YouTubeError(msg)
    new = json.loads(b)
    tok.update({k: v for k, v in new.items() if k != "refresh_token" or v})
    tok["expires_at"] = time.time() + float(new.get("expires_in", 3600)) - 60
    tok["refreshed_at"] = time.time()
    if new.get("refresh_token"):
        tok["obtained_at"] = time.time()
    _note_refresh_expiry(tok, new)
    _write_private(f, tok)
    return tok["access_token"]


RETRY_PAUSE = 1.0
WARN_BEFORE = 2 * 86400     # the reconnect reminder appears this long before a time-limited sign-in ends


def expiry_info(tok: Optional[Dict[str, Any]] = None, now: Optional[float] = None) -> Optional[Dict[str, Any]]:
    """When the sign-in is time-limited (Testing mode): its end, days left, and whether to remind now (≤ 2 days)."""
    tok = _read_token() if tok is None else tok
    ends = float(tok.get("refresh_expires_at") or 0)
    if not ends:
        return None
    left = ends - (now or time.time())
    return {"ends_at": ends, "days_left": max(0.0, round(left / 86400, 1)), "remind": left <= WARN_BEFORE,
            "testing_mode": left <= 8 * 86400}


def api(method: str, url: str, body: Any = None, ctype: str = "application/json", raw: Optional[bytes] = None) -> Dict[str, Any]:
    """An authorised JSON call with silent refresh: a 401 refreshes the token once and retries."""
    try:
        return _jcall(method, url, access_token(), body, ctype, raw)
    except YouTubeError as e:
        if "HTTP 401" not in str(e):
            raise
    return _jcall(method, url, access_token(force=True), body, ctype, raw)


def whoami(refresh: bool = False) -> Dict[str, Any]:
    """The connected channel (title, id, handle, avatar). Cached in ~/.khordegir/youtube-channel.json."""
    cf = channel_cache_file()
    if not refresh and cf.is_file():
        try:
            c = json.loads(cf.read_text(encoding="utf-8"))
            if c.get("channel_id"):
                access_token()  # still proves the sign-in works (silent refresh)
                return c
        except ValueError:
            pass
    old: Dict[str, Any] = {}
    if cf.is_file():
        try:
            old = json.loads(cf.read_text(encoding="utf-8"))
        except ValueError:
            old = {}
    j = api("GET", f"{API}/channels?part=snippet,statistics,contentDetails&mine=true&maxResults=50")
    items = j.get("items") or []
    if not items:
        raise YouTubeError("this Google account has no YouTube channel — press “Use a different channel” and pick the "
                           "channel's account (or its Brand Account) in Google's list", code="no_channel")
    chans = [_channel_card(it) for it in items]
    pick = next((c for c in chans if c["channel_id"] == old.get("selected")), None)
    me = dict(pick or chans[0])
    if len(chans) > 1:
        me["channels"] = chans
        me["selected"] = pick["channel_id"] if pick else ""
        me["needs_pick"] = pick is None
    _write_private(cf, me)
    return me


def _channel_card(it: Dict[str, Any]) -> Dict[str, Any]:
    s = it.get("snippet") or {}
    th = s.get("thumbnails") or {}
    av = ((th.get("default") or th.get("medium") or th.get("high") or {}).get("url")) or ""
    return {"channel_id": it["id"], "title": s.get("title", ""), "custom_url": s.get("customUrl", ""), "avatar": av,
            "uploads": ((it.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads", ""),
            "subscribers": (it.get("statistics") or {}).get("subscriberCount", "")}


def check_services() -> Optional[Dict[str, Any]]:
    """After connecting (and on a verified status): the Data API answered whoami already; is the Analytics API on too?
    Returns the ApiDisabled details when it is off (cached with the channel so the Studio can offer the one-click fix),
    None when it is on or the answer says nothing about it (network, quota …)."""
    today = dt.date.today().isoformat()
    off: Optional[Dict[str, Any]] = None
    try:
        api("GET", f"{ANALYTICS}?ids=channel==MINE&startDate={today}&endDate={today}&metrics=views")
    except ApiDisabled as e:
        off = dict(e.info)
    except YouTubeError:
        return None
    cf = channel_cache_file()
    if cf.is_file():
        try:
            me = json.loads(cf.read_text(encoding="utf-8"))
            if off:
                me["analytics_off"] = off
            else:
                me.pop("analytics_off", None)
            _write_private(cf, me)
        except ValueError:
            pass
    return off


def select_channel(channel_id: str) -> Dict[str, Any]:
    """The user picked one of several channels the sign-in can reach (Studio: the visual picker; CLI: --channel)."""
    cf = channel_cache_file()
    me = json.loads(cf.read_text(encoding="utf-8")) if cf.is_file() else whoami(refresh=True)
    chans = me.get("channels") or [me]
    hit = next((c for c in chans if c.get("channel_id") == channel_id), None)
    if not hit:
        raise YouTubeError("that channel is not reachable with this sign-in — press “Use a different channel”", code="no_channel")
    out = dict(hit)
    if len(chans) > 1:
        out.update(channels=chans, selected=channel_id, needs_pick=False)
    _write_private(cf, out)
    return out


def connection_status(verify: bool = False) -> Dict[str, Any]:
    """state: not_set_up | not_connected | needs_reconnect | needs_channel | connected (+ upgrade: scopes to grant once;
    ``client_source`` env | imported | bundled; ``expiry`` for a time-limited sign-in; ``remind`` only when the user
    really has to act soon; ``problem`` a diagnosed error with its one-click fix — see :mod:`youtube_fix`)."""
    from . import youtube_fix as yf
    info = client_info()
    if not info["source"]:
        return {"state": "not_set_up", "label": "Not set up", "client_source": "", "remind": False,
                "message": "Connect your YouTube channel once — a short guided setup the first time."}
    base = {"client_source": info["source"], "project_id": info["project_id"]}
    tok = _read_token()
    if not tok:
        return {**base, "state": "not_connected", "label": "Not connected", "remind": False,
                "message": "Press Connect YouTube: your browser opens, you press Allow, done."}
    if tok.get("revoked"):
        reason = tok.get("revoked_reason", "revoked")
        return {**base, "state": "needs_reconnect", "label": "Needs reconnect", "reason": reason, "remind": True,
                "message": tok.get("revoked_message") or "Press Reconnect to sign in again.",
                "problem": yf.diagnose(reason, project=info["project_id"])}
    out: Dict[str, Any] = {**base, "state": "connected", "label": "Connected", "remind": False}
    exp = expiry_info(tok)
    if exp:
        out["expiry"] = exp
        if exp["testing_mode"]:
            out["problem"] = yf.diagnose("testing_expiry_soon", project=info["project_id"], days_left=exp["days_left"])
            out["remind"] = exp["remind"]
    miss = missing_scopes(tok)
    if miss:
        out["upgrade"] = miss
        out["message"] = ("Reconnect once to turn on " + ", ".join(SCOPE_NAMES.get(s, s) for s in miss)
                          + " (uploading keeps working meanwhile).")
    try:
        me = whoami(refresh=verify)
        out.update({k: me.get(k, "") for k in ("channel_id", "title", "custom_url", "avatar")})
        if me.get("channels"):
            out["channels"] = me["channels"]
            out["needs_pick"] = bool(me.get("needs_pick"))
        if verify and SCOPES[2] in granted_scopes(tok):
            off = check_services()
        else:
            off = me.get("analytics_off")
        if off and "problem" not in out:
            out["problem"] = yf.diagnose("api_disabled", project=info["project_id"], api_project=off.get("project", ""),
                                         fix_url=off.get("fix_url", ""), name=off.get("name", ""))
            out["message"] = "Connected. Analytics needs one more switch turned on (uploading works)."
    except ReconnectNeeded as e:
        return {**base, "state": "needs_reconnect", "label": "Needs reconnect", "reason": e.reason, "message": str(e),
                "remind": True, "problem": yf.diagnose(e.reason, project=info["project_id"])}
    except YouTubeError as e:
        if e.code == "no_channel":     # signed in with an account that has no channel (its channel is a Brand Account)
            p = yf.from_error(e, project=info["project_id"])
            return {**base, "state": "needs_channel", "label": "Pick your channel", "reason": "no_channel", "remind": True,
                    "message": p["message"], "problem": p}
        out["warning"] = str(e)
        if e.code and e.code != "offline":
            out["problem"] = yf.from_error(e, project=info["project_id"])
    return out


# ------------------------------------------------------------------ reading the project
_PLAN_KEYS = {
    "title": r"(?:recommended\s+|final\s+|best\s+)?title",
    "description": r"(?:youtube\s+)?description",
    "tags": r"(?:youtube\s+)?tags|keywords",
    "thumbnail": r"(?:recommended\s+)?thumbnail(?:\s+file)?",
    "publish": r"publish(?:\s+(?:date|time|at|slot))?|schedule(?:d)?(?:\s+(?:publish|slot|time))?",
    "synthetic": r"contains\s*synthetic\s*media|synthetic\s+media|altered\s+or\s+synthetic(?:\s+content)?|ai[- ]generated\s+(?:realistic\s+)?content",
    "playlist": r"playlist",
    "chapters": r"chapters",
}


def parse_plan(text: str) -> Dict[str, Any]:
    """Pull upload fields out of a PLAN.md written by a person or an AI. Accepts ``## Title`` sections, ``**Title:** x``,
    ``- Title: x`` and ``Title — x`` lines, fenced blocks, and `youtube:` YAML blocks. Unknown shapes are ignored."""
    out: Dict[str, Any] = {}
    # 1) a fenced yaml block with a youtube: mapping wins
    for m in re.finditer(r"```ya?ml\s*\n(.*?)```", text, re.S):
        if re.search(r"^youtube\s*:", m.group(1), re.M):
            from .project import load_yaml
            try:
                yt = load_yaml(m.group(1)).get("youtube")
                if isinstance(yt, dict):
                    out.update({k: v for k, v in yt.items() if v not in (None, "")})
            except Exception:  # noqa: BLE001
                pass
    # 2) heading sections
    sections: Dict[str, str] = {}
    heads = list(re.finditer(r"^#{1,4}\s+(.+?)\s*$", text, re.M))
    for i, h in enumerate(heads):
        body = text[h.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)].strip("\n")
        name = re.sub(r"^[\d.\s)]+", "", re.sub(r"[*_`]", "", h.group(1))).strip().lower()
        for key, rx in _PLAN_KEYS.items():
            if re.fullmatch(rf"(?:{rx})(?:\s*\(.*\))?\s*:?", name) and key not in sections:
                sections[key] = body.strip()
    # 3) key: value lines
    lines: Dict[str, str] = {}
    for line in text.splitlines():
        s = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", line).replace("**", "").replace("__", "").strip()
        m = re.match(r"^([A-Za-z][A-Za-z \-]{1,40}?)\s*(?::|—|–| - )\s*(.+)$", s)
        if not m:
            continue
        k, v = m.group(1).strip().lower(), m.group(2).strip()
        for key, rx in _PLAN_KEYS.items():
            if re.fullmatch(rx, k) and key not in lines:
                lines[key] = v

    def unfence(s: str) -> str:
        m = re.search(r"```[a-z]*\s*\n(.*?)```", s, re.S)
        return (m.group(1) if m else s).strip()

    def first_line(s: str) -> str:
        for ln in unfence(s).splitlines():
            ln = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", ln).replace("**", "").strip().strip('"“”')
            if ln and not ln.lower().startswith(("option", "alt", "a/b")):
                ln = re.sub(r"^(?:best|recommended|final)\s*[:—-]\s*", "", ln, flags=re.I)
                return ln
        return ""

    if "title" not in out:
        t = lines.get("title") or first_line(sections.get("title", ""))
        if t:
            out["title"] = t.strip('"“”')
    if "description" not in out and sections.get("description"):
        out["description"] = unfence(sections["description"])
    if "tags" not in out:
        raw = lines.get("tags") or unfence(sections.get("tags", ""))
        if raw:
            out["tags"] = [t.strip().strip("#`'\"") for t in re.split(r"[,\n]", raw) if t.strip().strip("-* ")]
            out["tags"] = [re.sub(r"^[-*]\s*", "", t) for t in out["tags"] if t]
    th = out.get("thumbnail")
    if not th:
        raw = lines.get("thumbnail") or first_line(sections.get("thumbnail", ""))
        m = re.search(r"[\w./-]+\.(?:jpe?g|png|webp)", raw or "", re.I)
        if m:
            out["thumbnail"] = {"file": m.group(0).strip("`")}
    if "publish_at" not in out:
        raw = lines.get("publish") or first_line(sections.get("publish", ""))
        m = re.search(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?:Z|[+-]\d\d:?\d\d)?", raw or "")
        if m:
            out["publish_at"] = m.group(0)
    if "synthetic_media" not in out:
        raw = (lines.get("synthetic") or first_line(sections.get("synthetic", ""))).lower()
        if raw:
            out["synthetic_media"] = raw.startswith(("true", "yes", "y ", "1")) or raw in ("y", "on")
    if "playlist" not in out and lines.get("playlist"):
        out["playlist"] = lines["playlist"].strip("`")
    if "chapters" not in out and sections.get("chapters"):
        out["chapters"] = [ln.strip("-* ") for ln in unfence(sections["chapters"]).splitlines() if re.match(r"\s*[-*]?\s*\d+:\d\d", ln)]
    return out


# ---------------------------------------------------------------- upload fields edited in the Studio (kept)
# Title / description / tags / playlist / AI-content / publish time typed in Publish to YouTube or Export → Upload are
# SAVED in <episode>/upload-edits.json, so every later upload (Publish, Upload after export, khordegir publish) uses them.
# Not in video.yaml: that file is the stage's (its hash decides whether a take matches the project). Delete a key (or
# "Use generated") to go back to the generated value.
EDITS_FILE = "upload-edits.json"
EDIT_KEYS = ("title", "description", "tags", "playlist", "contains_synthetic_media", "publish_at")


def load_edits(folder: str | Path) -> Dict[str, Any]:
    f = Path(folder) / EDITS_FILE
    try:
        d = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except (OSError, ValueError):
        return {}
    return {k: d[k] for k in EDIT_KEYS if isinstance(d, dict) and k in d and d[k] is not None}


def save_edits(folder: str | Path, changes: Dict[str, Any], reset: bool = False) -> Dict[str, Any]:
    """Merge ``changes`` into the saved edits (a value of None removes that key); ``reset`` removes all. Values are
    checked the way YouTube would take them. Returns the saved edits."""
    folder = Path(folder)
    cur = {} if reset else load_edits(folder)
    for k, v in (changes or {}).items():
        if k not in EDIT_KEYS:
            raise ValueError(f"not an upload field: {k}")
        if v is None:
            cur.pop(k, None)
            continue
        if k == "tags":
            v = [t.strip() for t in (v.split(",") if isinstance(v, str) else v) if str(t).strip()]
        elif k == "contains_synthetic_media":
            v = bool(v)
        elif k == "publish_at":
            v = str(v).strip()
            if v:
                v = chn.iso(chn.parse_when(v))  # ValueError for a time it cannot read
        else:
            v = str(v)
            if k == "title":
                v = v.strip()
                if not v:
                    raise ValueError("the title cannot be empty")
        cur[k] = v
    f = folder / EDITS_FILE
    if cur:
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(cur, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(tmp, f)
    elif f.exists():
        f.unlink()
    return cur


def _yaml_doc(folder: Path) -> Dict[str, Any]:
    y = folder / "video.yaml"
    if not y.is_file():
        return {}
    from .project import load_yaml
    return load_yaml(y.read_text(encoding="utf-8"))


def _credits_images(folder: Path) -> str:
    """Short image-credit lines from img/LICENSES.md: every CC BY* image by name (attribution required), the rest summed up."""
    f = folder / "img" / "LICENSES.md"
    if not f.is_file():
        return ""
    by, pd, ai = [], 0, 0
    for line in f.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or cells[0].lower() in ("file", "---") or set(cells[0]) <= set("-: "):
            continue
        lic = next((c for c in cells if re.search(r"CC[ -]?BY|public domain|CC0|GFDL|AI", c, re.I)), "")
        if re.search(r"CC[ -]?BY|GFDL", lic, re.I):
            subject = cells[1][:70]
            author = cells[2][:60] if len(cells) > 2 else ""
            src = next((c for c in cells if c.startswith("http")), "")
            by.append(f"{subject} — {author} ({lic}) {src}".strip())
        elif re.search(r"\bAI\b", lic):
            ai += 1
        else:
            pd += 1
    L = by[:]
    if pd:
        L.append(f"Plus {pd} public-domain image(s) (Wikimedia Commons, Library of Congress and other archives).")
    if ai:
        L.append(f"{ai} symbolic illustration(s) are AI-generated.")
    return "\n".join(L)


def _music_credits(video: Optional[Path], folder: Path) -> str:
    cands = []
    if video:
        cands.append(video.with_name(video.stem + ".music-credits.txt"))
    cands += sorted(folder.glob("*.music-credits.txt")) + sorted(folder.glob("recordings/*.music-credits.txt"))
    for c in cands:
        if c.is_file():
            return c.read_text(encoding="utf-8").strip()
    return ""


def gather(folder: str | Path, video: Optional[str] = None, when: Optional[str] = None,
           root: Optional[str | Path] = None, overrides: Optional[Dict[str, Any]] = None,
           now: Optional[dt.datetime] = None) -> Dict[str, Any]:
    """Every upload field for one episode, plus where each came from and warnings. No network."""
    folder = Path(folder).resolve()
    r = Path(root) if root else chn.find_root(folder)
    ch = chn.for_episode(chn.load(r), folder, r)   # + the playlist's series type (channel.yaml series_types)
    doc = _yaml_doc(folder)
    yt = dict(doc.get("youtube") or {}) if isinstance(doc.get("youtube"), dict) else {}
    meta_json: Dict[str, Any] = {}
    if (folder / "metadata.json").is_file():
        try:
            meta_json = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
        except ValueError:
            meta_json = {}
    plan = parse_plan((folder / "PLAN.md").read_text(encoding="utf-8")) if (folder / "PLAN.md").is_file() else {}
    src: Dict[str, str] = {}

    def pick(key: str, *alts: str, default: Any = None) -> Any:
        for name, d in (("video.yaml youtube", yt), ("metadata.json", meta_json), ("PLAN.md", plan)):
            for k in (key, *alts):
                v = d.get(k)
                if v not in (None, "", [], {}):
                    src[key] = name
                    return v
        src[key] = "channel.yaml" if default not in (None, "", []) else "—"
        return default

    title = str(pick("title", default=doc.get("title") or folder.name)).strip()
    if src["title"] == "channel.yaml" and doc.get("title"):
        src["title"] = "video.yaml title"
    if ch.get("title_suffix") and "|" not in title:
        title = chn.apply_title_pattern(ch, title)
    tags = pick("tags", default=list(ch.get("default_tags") or []))
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    for t in ch.get("default_tags") or []:
        if t.lower() not in {x.lower() for x in tags}:
            tags.append(t)
    chapters = pick("chapters", default=[])
    if isinstance(chapters, str):
        chapters = [c for c in chapters.splitlines() if c.strip()]
    th = pick("thumbnail", default={})
    th_file = th.get("file") if isinstance(th, dict) else str(th or "")
    thumb = None
    for c in ([th_file] if th_file else []) + ["thumbnail.jpg", "thumbnail.png", "img/thumbnail.jpg", "thumbnails/thumbnail.jpg"]:
        p = (folder / c) if c else None
        if p and p.is_file():
            thumb = p
            break
    if thumb is None:
        tdir = folder / "thumbnails"
        cands = sorted(tdir.glob("*.jp*g")) + sorted(tdir.glob("*.png")) if tdir.is_dir() else []
        thumb = cands[0] if cands else None
    if not video and (overrides or {}).get("video"):
        video = str(overrides["video"])
    vid = Path(video) if video else None
    if vid and not vid.is_absolute():
        vid = (folder / vid) if (folder / vid).is_file() else vid.resolve()
    if vid is None:
        yv = yt.get("video") if isinstance(yt, dict) else None
        vid = (folder / yv) if yv and (folder / yv).is_file() else None
    if vid is None:  # the newest full-length export (Studio → Publish pre-selects it), else the usual finished files
        try:
            from . import exports as _ex
            vid = _ex.default_export(folder)
        except Exception:  # noqa: BLE001
            vid = None
    if vid is None:
        vid = pls.find_render(folder)
    music = _music_credits(vid, folder)
    images = _credits_images(folder)
    desc = pick("description", default="")
    if desc:
        desc = str(desc).strip()
        if chapters and not re.search(r"^\s*0?0:00\b", desc, re.M):
            desc += "\n\nChapters\n" + "\n".join(chapters)
        if music and "music" not in desc.lower()[-1500:] and music.splitlines()[1:2] and music.splitlines()[1] not in desc:
            desc += "\n\n" + music
        if images and "image" not in desc.lower():
            desc += "\n\nImages\n" + images
        hashtags = " ".join((ch.get("description") or {}).get("hashtags") or [])
        if hashtags and "#" not in desc:
            desc += "\n\n" + hashtags
    else:
        srcs = doc.get("sources") or meta_json.get("sources") or []
        desc = chn.render_description(ch, {
            "summary": str(meta_json.get("description") or yt.get("hook_15s") or ""),
            "chapters": "\n".join(chapters), "sources": "\n".join(map(str, srcs)) if isinstance(srcs, list) else str(srcs),
            "music": music, "images": images})
        src["description"] = "channel.yaml template"
    synthetic = pick("synthetic_media", "contains_synthetic_media", "synthetic", default=bool(ch.get("synthetic_media_default")))
    if isinstance(synthetic, str):
        synthetic = synthetic.strip().lower() in ("true", "yes", "1", "on")
    playlist = pick("playlist", default="")
    if isinstance(playlist, dict):
        playlist = playlist.get("slug") or ""
    if not playlist:
        hits = pls.find_episode(folder.name, r)
        if hits:
            playlist, src["playlist"] = hits[0]["playlist"], "playlists/"
    # schedule: --when > youtube.publish_at (if still in the future) > next free channel slot
    nowv = (now or dt.datetime.now(dt.timezone.utc))
    publish_at, src["publish_at"] = None, "—"
    if when:
        publish_at, src["publish_at"] = chn.parse_when(when), "--when"
    else:
        cand = pick("publish_at", "publish", "scheduled")
        try:
            c = chn.parse_when(str(cand)) if cand else None
        except ValueError:
            c = None
        if c and c > nowv:
            publish_at = c
        else:
            publish_at = chn.next_free_slot(ch, pls.taken_slots(r, exclude=folder.name), nowv)
            src["publish_at"] = "next free channel slot" if publish_at else "—"
    meta = {
        "folder": str(folder), "slug": folder.name, "video": str(vid) if vid else "", "title": title,
        "description": desc.strip() + "\n", "tags": [str(t).strip() for t in tags if str(t).strip()],
        "category_id": str(yt.get("category_id") or ch.get("category_id") or "27"),
        "default_language": str(yt.get("language") or ch.get("language") or "en"),
        "default_audio_language": str(yt.get("audio_language") or yt.get("language") or ch.get("language") or "en"),
        "made_for_kids": bool(yt.get("made_for_kids", ch.get("made_for_kids", False))),
        "contains_synthetic_media": bool(synthetic), "notify_subscribers": bool(ch.get("notify_subscribers", True)),
        "privacy": "private" if publish_at else str(yt.get("privacy") or ch.get("privacy") or "private"),
        "publish_at": chn.iso(publish_at) if publish_at else "", "thumbnail": str(thumb) if thumb else "",
        "thumbnail_text": (th.get("text") if isinstance(th, dict) else "") or "", "playlist": str(playlist or ""),
        "chapters": chapters, "sources": src, "edited": [],
    }
    saved = load_edits(folder)
    if saved.get("publish_at"):
        try:
            if when or chn.parse_when(saved["publish_at"]) <= nowv:  # an explicit --when wins; a past time is dropped
                saved.pop("publish_at")
        except ValueError:
            saved.pop("publish_at")
    for k, v in {**saved, **(overrides or {})}.items():
        if k in meta and v is not None:
            if k == "tags" and isinstance(v, str):
                v = [t.strip() for t in v.split(",") if t.strip()]
            if k == "publish_at" and v:
                v = chn.iso(chn.parse_when(str(v)))
                meta["privacy"] = "private"
            meta[k] = v
            meta["sources"][k] = "edited in the Studio" if k in (overrides or {}) else "your edit (saved)"
    # chapters + captions re-timed from this exact final video (youtube_timing.build), when done
    from . import youtube_timing as tim
    trec = tim.load_for(folder, Path(meta["video"])) if meta["video"] else None
    meta["captions"], meta["chapters_method"] = "", ""
    if trec:
        if trec.get("chapters"):
            meta["chapters"] = list(trec["chapters"])
            meta["chapters_method"] = trec.get("method", "")
            meta["sources"]["chapters"] = "re-timed from the final video"
            if "description" not in (overrides or {}) and "description" not in saved:
                meta["description"] = tim.replace_chapters_in_description(meta["description"], meta["chapters"])
        if trec.get("srt") and Path(trec["srt"]).is_file():
            meta["captions"] = trec["srt"]
    meta["edited"] = sorted(saved)
    meta["checks"] = validate(meta, now=nowv)
    if yt:  # the AI-written block itself: missing keys / pattern problems as hints (the upload fields above are already filled)
        b = validate_block(yt, ch)
        meta["checks"]["warnings"] += [m for m in b["errors"] + b["warnings"] if "missing" not in m or "alternate" in m]
    return meta



def relax_for_upload(meta: Dict[str, Any], log: Callable[[str], None] = print) -> List[str]:
    """Nothing but a missing video file stops an upload. Everything else the checks flag is either just shown, or
    quietly adjusted so YouTube accepts it (title / description / tags trimmed to YouTube's limits, a past publish
    time dropped, a scheduled upload made private). Returns the notes, which are logged as warnings."""
    notes: List[str] = []
    t = str(meta.get("title") or "").replace("<", "").replace(">", "").strip() or "Untitled"
    if len(t) > TITLE_MAX:
        t = t[:TITLE_MAX].rstrip()
        notes.append(f"title trimmed to {TITLE_MAX} characters")
    meta["title"] = t
    d = str(meta.get("description") or "").replace("<", "").replace(">", "")
    if len(d.encode("utf-8")) > DESC_MAX:
        d = d.encode("utf-8")[:DESC_MAX].decode("utf-8", "ignore")
        notes.append(f"description trimmed to {DESC_MAX} bytes")
    meta["description"] = d
    tags = list(meta.get("tags") or [])
    while tags and tags_length(tags) > TAGS_MAX:
        tags.pop()
    if len(tags) != len(meta.get("tags") or []):
        notes.append(f"tags trimmed to {TAGS_MAX} characters")
    meta["tags"] = tags
    th = meta.get("thumbnail") or ""
    if th and not Path(th).is_file():
        meta["thumbnail"] = ""
        notes.append(f"thumbnail not found ({th}) — uploading without it")
    pa = meta.get("publish_at")
    if pa:
        try:
            past = chn.parse_when(pa) <= dt.datetime.now(dt.timezone.utc)
        except Exception:  # noqa: BLE001
            past = True
        if past:
            meta["publish_at"] = None
            notes.append(f"publish time {pa} is not in the future — uploaded without a schedule")
        elif meta.get("privacy") != "private":
            meta["privacy"] = "private"
            notes.append("scheduled upload set to private (YouTube requires it for a publish time)")
    for n in notes:
        log("⚠ " + n)
    return notes

def tags_length(tags: List[str]) -> int:
    """How YouTube counts the 500-character tag limit: commas between tags, and a tag with a space counts its quotes."""
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(0, len(tags) - 1)


def validate(meta: Dict[str, Any], now: Optional[dt.datetime] = None) -> Dict[str, List[str]]:
    err, warn = [], []
    t = meta.get("title") or ""
    if not t.strip():
        err.append("title is empty")
    if len(t) > TITLE_MAX:
        err.append(f"title is {len(t)} characters (YouTube max {TITLE_MAX})")
    if re.search(r"[<>]", t):
        err.append("title contains < or > (YouTube rejects them)")
    d = meta.get("description") or ""
    nb = len(d.encode("utf-8"))
    if nb > DESC_MAX:
        err.append(f"description is {nb} bytes (YouTube max {DESC_MAX})")
    if re.search(r"[<>]", d):
        err.append("description contains < or > (YouTube rejects them)")
    tl = tags_length(meta.get("tags") or [])
    if tl > TAGS_MAX:
        err.append(f"tags total {tl} characters (YouTube max {TAGS_MAX}, counting commas and quotes)")
    if not meta.get("tags"):
        warn.append("no tags")
    v = meta.get("video") or ""
    if not v:
        err.append("no rendered video found (give --video, or finish the episode to final.mp4 / recordings/*-final.mp4)")
    elif not Path(v).is_file():
        err.append(f"video file not found: {v}")
    th = meta.get("thumbnail") or ""
    if not th:
        warn.append("no thumbnail (thumbnail.jpg or youtube.thumbnail.file) — YouTube will pick a frame")
    elif not Path(th).is_file():
        err.append(f"thumbnail not found: {th}")
    else:
        sz = Path(th).stat().st_size
        if sz > THUMB_MAX:
            warn.append(f"thumbnail is {sz / 1048576:.1f} MB — it is recompressed to under 2 MB at 1280×720 before upload")
    pa = meta.get("publish_at")
    if pa:
        when = chn.parse_when(pa)
        if when <= (now or dt.datetime.now(dt.timezone.utc)):
            err.append(f"publish time {pa} is in the past (YouTube would publish at once)")
        if meta.get("privacy") != "private":
            err.append("a scheduled video must be uploaded as private (YouTube rule for status.publishAt)")
    else:
        warn.append("no publish time: the video stays private until you publish it in YouTube Studio")
    chs = meta.get("chapters") or []
    if chs and not re.match(r"^0?0:00\b", str(chs[0]).strip()):
        warn.append("chapters must start at 0:00 for YouTube to show them")
    if chs and len(chs) < 3:
        warn.append("YouTube needs at least 3 chapters (10 s or longer) to show them")
    if not meta.get("playlist"):
        warn.append("not in any playlist (add it with `khordegir playlist add`)")
    return {"errors": err, "warnings": warn}


BLOCK_KEYS = ("title", "alternate_titles", "description", "tags", "thumbnail", "playlist", "playlist_position", "publish_at",
              "synthetic_media", "chapters")


def validate_block(yt: Any, ch: Optional[Dict[str, Any]] = None) -> Dict[str, List[str]]:
    """Check the `youtube:` block the master prompt asks the AI for: every key present, 4 A/B alternates, the channel's
    title pattern, YouTube's limits, a parseable publish slot, chapters from 0:00, a thumbnail file + 2–4 word text."""
    ch = ch or chn.DEFAULTS
    err: List[str] = []
    warn: List[str] = []
    if not isinstance(yt, dict):
        return {"errors": ["video.yaml has no `youtube:` block"], "warnings": []}
    for k in BLOCK_KEYS:
        if k not in yt or yt.get(k) in (None, "", []) and k not in ("synthetic_media",):
            (warn if k in ("playlist", "playlist_position", "publish_at") else err).append(f"youtube.{k} is missing")
    suffix = str(ch.get("title_suffix") or "").strip()
    titles = [yt.get("title")] + list(yt.get("alternate_titles") or [])
    if len(yt.get("alternate_titles") or []) < 4:
        warn.append(f"youtube.alternate_titles has {len(yt.get('alternate_titles') or [])} — write 4 A/B alternatives")
    for t in [x for x in titles if x]:
        t = str(t)
        if len(t) > TITLE_MAX:
            err.append(f"title '{t[:40]}…' is {len(t)} characters (max {TITLE_MAX})")
        if suffix and not t.rstrip().endswith(suffix):
            warn.append(f"title '{t[:50]}' does not follow the channel pattern “{ch.get('title_pattern')}”")
    d = str(yt.get("description") or "")
    if len(d.encode("utf-8")) > DESC_MAX:
        err.append(f"youtube.description is {len(d.encode('utf-8'))} bytes (max {DESC_MAX})")
    tags = yt.get("tags") or []
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    if tags_length([str(t) for t in tags]) > TAGS_MAX:
        err.append(f"youtube.tags total {tags_length([str(t) for t in tags])} characters (max {TAGS_MAX})")
    missing = [t for t in ch.get("default_tags") or [] if t.lower() not in {str(x).lower() for x in tags}]
    if tags and missing:
        warn.append("youtube.tags lacks the channel's default tags: " + ", ".join(missing))
    th = yt.get("thumbnail")
    if isinstance(th, dict):
        if not th.get("file"):
            warn.append("youtube.thumbnail.file is missing")
        if len(str(th.get("text") or "").split()) > 4:
            warn.append("youtube.thumbnail.text is over 4 words")
    if yt.get("publish_at"):
        try:
            chn.parse_when(str(yt["publish_at"]))
        except ValueError:
            err.append(f"youtube.publish_at '{yt['publish_at']}' is not a date-time (YYYY-MM-DDTHH:MM:SSZ)")
    if yt.get("synthetic_media") not in (None, True, False):
        err.append("youtube.synthetic_media must be true or false")
    chs = yt.get("chapters") or []
    if chs and not re.match(r"^0?0:00\b", str(chs[0]).strip()):
        err.append("youtube.chapters must start at 0:00")
    if yt.get("playlist_position") not in (None, "") and not str(yt.get("playlist_position")).isdigit():
        err.append("youtube.playlist_position must be a number")
    return {"errors": err, "warnings": warn}


def request_body(meta: Dict[str, Any]) -> Dict[str, Any]:
    status = {"privacyStatus": meta["privacy"], "selfDeclaredMadeForKids": bool(meta["made_for_kids"]),
              "containsSyntheticMedia": bool(meta["contains_synthetic_media"]), "embeddable": True, "license": "youtube"}
    if meta.get("publish_at"):
        status["publishAt"] = meta["publish_at"]
        status["privacyStatus"] = "private"
    return {"snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"],
                        "categoryId": meta["category_id"], "defaultLanguage": meta["default_language"],
                        "defaultAudioLanguage": meta["default_audio_language"]},
            "status": status,
            # since 2026-11-16 this no longer defaults to false: say it explicitly (revision history, docs/youtube-publish.md)
            "paidProductPlacementDetails": {"hasPaidProductPlacement": bool(meta.get("paid_product_placement", False))}}


def format_dry_run(meta: Dict[str, Any]) -> str:
    c = meta["checks"]
    L = ["YouTube upload — dry run (nothing is sent)", ""]
    rows = [("video", meta["video"] or "—"), ("title", f"{meta['title']}  ({len(meta['title'])}/{TITLE_MAX})"),
            ("tags", f"{', '.join(meta['tags'])}  ({tags_length(meta['tags'])}/{TAGS_MAX})"),
            ("category", f"{meta['category_id']} (Education)" if meta["category_id"] == "27" else meta["category_id"]),
            ("language", f"{meta['default_language']} · audio {meta['default_audio_language']}"),
            ("made for kids", str(meta["made_for_kids"]).lower()), ("synthetic media", str(meta["contains_synthetic_media"]).lower()),
            ("privacy", meta["privacy"]), ("publish at", meta["publish_at"] or "— (stays private)"),
            ("notify subscribers", str(meta["notify_subscribers"]).lower()), ("thumbnail", meta["thumbnail"] or "—"),
            ("playlist", meta["playlist"] or "—")]
    for k, v in rows:
        s = meta["sources"].get(k.replace(" ", "_"), "")
        L.append(f"  {k:<19} {v}" + (f"   [{s}]" if s and s != "—" else ""))
    L += ["", f"description ({len(meta['description'].encode('utf-8'))}/{DESC_MAX} bytes) [{meta['sources'].get('description', '')}]",
          "-" * 60, meta["description"].rstrip(), "-" * 60]
    for e in c["errors"]:
        L.append("✗ " + e)
    for w in c["warnings"]:
        L.append("⚠ " + w)
    L.append("✓ ready to upload" if not c["errors"] else f"✗ {len(c['errors'])} problem(s) to fix before upload")
    return "\n".join(L)


# ------------------------------------------------------------------ thumbnail
def prepare_thumbnail(src: str | Path, dst: str | Path) -> Path:
    """1280×720 JPEG under 2 MB (cover-crop to 16:9)."""
    src, dst = Path(src), Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image
        im = Image.open(src).convert("RGB")
        W, H = THUMB_SIZE
        r = max(W / im.width, H / im.height)
        im = im.resize((max(W, round(im.width * r)), max(H, round(im.height * r))), Image.LANCZOS)
        left, top = (im.width - W) // 2, (im.height - H) // 2
        im = im.crop((left, top, left + W, top + H))
        for q in (92, 85, 78, 70, 60, 50, 40):
            im.save(dst, "JPEG", quality=q, optimize=True, progressive=True)
            if dst.stat().st_size < THUMB_MAX:
                break
    except ImportError:
        for q in (2, 4, 6, 10, 15):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf",
                            "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720", "-q:v", str(q), str(dst)], check=True)
            if dst.stat().st_size < THUMB_MAX:
                break
    if dst.stat().st_size >= THUMB_MAX:
        raise YouTubeError(f"could not get {src.name} under 2 MB")
    return dst


# ------------------------------------------------------------------ upload (resumable, survives a crash/restart)
POLL_INTERVAL = 15.0
SESSION_MAX_AGE = 6 * 86400   # Google keeps a resumable session for about a week; start fresh after 6 days


class DuplicateUpload(YouTubeError):
    pass


def session_file(video: Path) -> Path:
    """Where the resumable session URL of an upload is kept (outside the repo, keyed by the file's path + size + mtime)."""
    st = video.stat()
    key = hashlib.sha1(f"{video.resolve()}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:16]
    return config_dir() / "uploads" / f"{video.stem[:40]}-{key}.json"


def _bearer() -> Dict[str, str]:
    return {"Authorization": f"Bearer {access_token()}"}


class _CountingBody(io.BytesIO):
    """The chunk as a file object that reports every block the socket takes, so the bar moves byte by byte (http.client
    sends a file body in 8 KiB reads) instead of jumping once per chunk."""

    def __init__(self, data: bytes, on_sent: Callable[[int], None]) -> None:
        super().__init__(data)
        self._on = on_sent
        self._n = 0
        self._len = len(data)

    def __len__(self) -> int:
        return self._len

    def __bytes__(self) -> bytes:
        return self.getvalue()

    def read(self, n: int = -1) -> bytes:  # type: ignore[override]
        b = super().read(n)
        if b:
            self._n += len(b)
            self._on(self._n)
        return b


def _put(loc: str, headers: Dict[str, str], data: bytes,
         on_sent: Optional[Callable[[int], None]] = None) -> Tuple[int, Dict[str, str], bytes]:
    """One PUT to the upload session with silent token refresh (a 401 mid-upload refreshes and retries the same bytes).
    ``on_sent(n)`` is told how many bytes of this chunk have left the computer so far."""
    def body() -> Any:
        return _CountingBody(data, on_sent) if (on_sent and data) else data
    st, hd, b = http("PUT", loc, {**_bearer(), **headers}, body())
    if st == 401:
        access_token(force=True)
        st, hd, b = http("PUT", loc, {**_bearer(), **headers}, body())
    return st, hd, b


RETRY_WINDOW = 45 * 60      # keep retrying a dead network this long (reset by every byte YouTube confirms), then stop resumable


class _Meter:
    """Exact upload numbers for the UI: bytes confirmed / sent, %, speed (smoothed over the last ~15 s), ETA, state."""

    def __init__(self, size: int, start: int, progress: Optional[Callable[[float], None]],
                 detail: Optional[Callable[[Dict[str, Any]], None]]) -> None:
        self.size, self.progress, self.detail = max(1, size), progress, detail
        self.base = start
        self.samples: List[Tuple[float, int]] = [(time.time(), start)]
        self.state, self.note, self.attempt, self.resumed_at = "uploading", "", 0, start
        self._last = 0.0
        self.pos = start
        self.session = ""

    def at(self, pos: int, force: bool = False) -> None:
        now = time.time()
        self.pos = max(0, min(self.size, pos))
        if not force and now - self._last < 0.25:
            return
        self._last = now
        self.samples.append((now, self.pos))
        while len(self.samples) > 2 and now - self.samples[0][0] > 15:
            self.samples.pop(0)
        t0, p0 = self.samples[0]
        rate = (self.pos - p0) / (now - t0) if now - t0 > 0.5 and self.pos > p0 else None
        eta = (self.size - self.pos) / rate if rate else None
        if self.progress:
            self.progress(self.pos / self.size)
        if self.detail:
            d = {"sent": self.pos, "size": self.size, "pct": round(100.0 * self.pos / self.size, 2),
                 "rate": rate, "eta": None if eta is None else round(eta), "state": self.state, "note": self.note,
                 "attempt": self.attempt, "resumed_at": self.resumed_at}
            if self.session and os.environ.get("KHORDEGIR_UPLOAD_JOB"):
                # the background uploader (upload_worker.py) keeps the resumable session + byte offset in its job file;
                # never sent to a page (the URI lets its holder upload to that video)
                d["session"] = {"uri": self.session, "offset": self.pos, "size": self.size}
            self.detail(d)

    def set(self, state: str, note: str = "") -> None:
        self.state, self.note = state, note
        if state == "uploading":
            self.samples = [(time.time(), self.pos)]
        self.at(self.pos, force=True)


def _range_end(hd: Dict[str, str]) -> int:
    rng = hd.get("range", "")
    return int(rng.rsplit("-", 1)[1]) + 1 if rng else 0


def upload_video(meta: Dict[str, Any], token: Optional[str] = None, progress: Optional[Callable[[float], None]] = None,
                 log: Callable[[str], None] = lambda m: None,
                 detail: Optional[Callable[[Dict[str, Any]], None]] = None) -> Dict[str, Any]:
    """videos.insert, resumable — like YouTube Studio on a bad line. The session URL is saved first, so a crash /
    restart resumes from the last byte YouTube has instead of uploading again. A dropped network, a timeout, a 5xx or a
    429 never ends the upload: it waits (backing off up to a minute), asks YouTube how many bytes it really has, and
    carries on from there, for up to RETRY_WINDOW of no progress. ``progress(fraction)`` and ``detail({sent, size, pct,
    rate, eta, state, note, attempt, resumed_at})`` report exact numbers while bytes leave the computer. ``token`` is
    ignored (kept for old callers): every request takes a fresh token, refreshed silently."""
    path = Path(meta["video"])
    size = path.stat().st_size
    try:  # the size, said up front (a file far above what YouTube keeps gets the Upload-quality hint; never re-encoded here)
        from .perf import size_report
        log("video: " + size_report(path)["note"])
    except Exception:  # noqa: BLE001 — a report only
        pass
    sf = session_file(path)
    loc, sent = "", 0
    if sf.is_file():
        try:
            s = json.loads(sf.read_text(encoding="utf-8"))
            if s.get("size") == size and time.time() - float(s.get("created", 0)) >= SESSION_MAX_AGE:
                log("the earlier upload session is older than YouTube keeps one (about a week) — starting this upload "
                    "again from the first byte")
            if s.get("size") == size and time.time() - float(s.get("created", 0)) < SESSION_MAX_AGE:
                st, hd, b = _put(s["location"], {"Content-Range": f"bytes */{size}", "Content-Length": "0"}, b"")
                if st in (200, 201):
                    sf.unlink(missing_ok=True)
                    log("✓ the earlier upload had already finished")
                    if progress:
                        progress(1.0)
                    return json.loads(b)
                if st in (404, 410):
                    log("the earlier upload session is gone on YouTube's side — starting this upload again from the first byte")
                if st == 308:
                    loc, sent = s["location"], _range_end(hd)
                    log(f"resuming the interrupted upload at {sent / 1048576:.1f} of {size / 1048576:.1f} MB "
                        f"({100.0 * sent / max(1, size):.2f}%) — nothing already sent is uploaded again")
        except (ValueError, KeyError, OSError):
            pass
    if not loc:
        q = urllib.parse.urlencode({"uploadType": "resumable", "part": "snippet,status,paidProductPlacementDetails",
                                    "notifySubscribers": "true" if meta.get("notify_subscribers", True) else "false"})
        hdr = {"Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/*"}
        body = json.dumps(request_body(meta)).encode("utf-8")
        st, hd, b = http("POST", f"{UPLOAD}/videos?{q}", {**_bearer(), **hdr}, body)
        if st == 401:
            access_token(force=True)
            st, hd, b = http("POST", f"{UPLOAD}/videos?{q}", {**_bearer(), **hdr}, body)
        if st >= 300 or not hd.get("location"):
            raise YouTubeError(f"YouTube refused the upload: HTTP {st} {_err(b)}")
        loc = hd["location"]
        _write_private(sf, {"location": loc, "video": str(path), "size": size, "created": time.time(), "title": meta.get("title", "")})
    m = _Meter(size, sent, progress, detail)
    m.session = loc
    if sent:
        m.set("uploading", f"resumed at {sent / 1048576:.1f} MB")
    m.at(sent, force=True)
    tries, stalled_since = 0, None
    from . import pausectl
    from . import net
    # chunk size follows the measured upload rate (a saturated uplink at a few KB/s gets 256 KiB chunks, so a dropped
    # chunk costs seconds, not minutes); never above CHUNK; always a multiple of 256 KiB (the protocol's unit)
    ach = net.AdaptiveChunk(start=CHUNK, lo=min(CHUNK, 256 * 1024), hi=CHUNK, target=30.0, align=min(CHUNK, 256 * 1024))
    bo = net.Backoff(2, 60)
    with path.open("rb") as fh:
        while True:
            if pausectl.requested():
                # Pause: stop between two chunks. The session file (URI) stays, YouTube keeps the bytes it confirmed;
                # the next run asks it for the offset and continues with the next byte (a session older than
                # SESSION_MAX_AGE, or one YouTube forgot, is started again cleanly from the first byte)
                m.set("paused", f"paused at {sent / 1048576:.1f} of {size / 1048576:.1f} MB")
                log(f"⏸ upload paused at {sent / 1048576:.1f} of {size / 1048576:.1f} MB ({100.0 * sent / max(1, size):.2f}%) — "
                    "Resume continues from this byte")
                raise pausectl.Paused(f"upload at {100.0 * sent / max(1, size):.1f}%")
            fh.seek(sent)
            chunk = fh.read(ach.size)
            end = sent + len(chunk) - 1
            t_chunk = time.monotonic()
            h = {"Content-Length": str(len(chunk)), "Content-Range": f"bytes {sent}-{end}/{size}" if chunk else f"bytes */{size}"}
            base = sent
            try:
                st, hd, b = _put(loc, h, chunk, (lambda n, base=base: m.at(base + n)) if (progress or detail) else None)
            except OSError as e:  # network dropped / timed out: ask the server what it has, after a pause
                st, hd, b = 599, {}, str(e).encode()
                ach.failed()
            if st in (200, 201):
                sf.unlink(missing_ok=True)
                m.set("done")
                m.at(size, force=True)
                if progress:
                    progress(1.0)
                return json.loads(b)
            if st == 308:
                new = _range_end(hd)
                if new > sent:
                    ach.ok(new - sent, time.monotonic() - t_chunk)
                    tries, stalled_since = 0, None
                    if m.state != "uploading":
                        log(f"↻ connection back — continuing at {new / 1048576:.1f} MB ({100.0 * new / size:.2f}%)")
                        m.set("uploading")
                sent = new
                m.at(sent, force=True)
                continue
            if st >= 500 or st == 429:
                stalled_since = stalled_since or time.time()
                if time.time() - stalled_since > RETRY_WINDOW:
                    raise YouTubeError(f"no connection to YouTube for {RETRY_WINDOW // 60} minutes — stopped at "
                                       f"{sent / 1048576:.1f} of {size / 1048576:.1f} MB ({100.0 * sent / size:.2f}%). "
                                       "Press Publish again when the network is back: it resumes from this byte")
                tries += 1
                wait = max(1, round(bo.delay(tries))) if POLL_INTERVAL else 0   # backoff + jitter (net.Backoff)
                why = "network dropped" if st == 599 else ("YouTube is busy (429)" if st == 429 else f"YouTube error {st}")
                m.attempt = tries
                m.pos = sent          # only what YouTube confirmed counts while we wait
                m.set("retrying", f"{why} — retry {tries} in {wait} s, kept {sent / 1048576:.1f} MB")
                log(f"⚠ {why} at {100.0 * sent / size:.2f}% — waiting {wait} s, then resuming (attempt {tries})")
                end_wait = time.time() + wait
                while time.time() < end_wait and not pausectl.requested():
                    time.sleep(min(0.5, max(0.0, end_wait - time.time())))
                if pausectl.requested():
                    continue  # the top of the loop pauses
                try:
                    st2, hd2, _ = _put(loc, {"Content-Range": f"bytes */{size}", "Content-Length": "0"}, b"")
                except OSError:
                    continue
                if st2 in (200, 201):
                    continue
                if st2 == 308:
                    sent = _range_end(hd2)
                    m.pos = m.resumed_at = sent
                    log(f"↻ connection back — continuing at {sent / 1048576:.1f} MB ({100.0 * sent / size:.2f}%)")
                    m.set("uploading", f"resumed at {sent / 1048576:.1f} MB")
                elif st2 in (404, 410):
                    st = st2
                else:
                    continue
                if st not in (404, 410):
                    continue
            if st in (404, 410):
                sf.unlink(missing_ok=True)
                raise YouTubeError("the upload session expired on YouTube's side — press Publish again to start a fresh upload")
            raise YouTubeError(f"upload failed: HTTP {st} {_err(b)}")


THUMB_REASONS = {"forbidden": "custom thumbnails need a verified channel — verify it once by phone at "
                              "https://www.youtube.com/verify , then the next Publish (or Resume) sets it",
                 "invalidImage": "YouTube could not read the thumbnail image", "mediaBodyRequired": "the thumbnail file was empty"}


def set_thumbnail(video_id: str, thumb: Path, token: Optional[str] = None) -> Dict[str, Any]:
    q = urllib.parse.urlencode({"videoId": video_id, "uploadType": "media"})
    try:
        return api("POST", f"{UPLOAD}/thumbnails/set?{q}", ctype="image/jpeg", raw=thumb.read_bytes())
    except YouTubeError as e:
        for k, v in THUMB_REASONS.items():
            if k in str(e):
                raise YouTubeError(v) from e
        raise


def upload_captions(video_id: str, srt: Path, language: str = "en", name: str = "English") -> Dict[str, Any]:
    """captions.insert (multipart: snippet JSON + the SRT). Needs the youtube.force-ssl scope (400 quota units)."""
    tok = _read_token()
    if tok and "https://www.googleapis.com/auth/youtube.force-ssl" not in granted_scopes(tok):
        raise ScopeMissing("captions need one more permission — press Connect YouTube once to grant it (then Resume)")
    boundary = "khordegir" + secrets.token_hex(8)
    meta = json.dumps({"snippet": {"videoId": video_id, "language": language, "name": name, "isDraft": False}})
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
            f"--{boundary}\r\nContent-Type: application/octet-stream\r\n\r\n").encode() + srt.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return api("POST", f"{UPLOAD}/captions?uploadType=multipart&part=snippet", ctype=f"multipart/related; boundary={boundary}", raw=body)


_PLAYLIST_LOCK = threading.Lock()


def _playlist_cache_file() -> Path:
    return config_dir() / "youtube-playlists.json"


def _playlist_cache() -> Dict[str, Any]:
    try:
        return json.loads(_playlist_cache_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _remember_playlist(channel_id: str, slug: str, pid: str) -> None:
    c = _playlist_cache()
    c.setdefault(channel_id or "-", {})[slug] = pid
    _write_private(_playlist_cache_file(), c)


def ensure_playlist(slug: str, token: Optional[str], root: Path, log: Callable[[str], None] = print) -> str:
    """The YouTube playlist of this series — created only when the channel really has none with its title.

    The id kept in playlists/<slug>.yaml is lost whenever that tracked file is reset (git pull, self-update, a second
    checkout, the background uploader's own copy), and a dropped answer to the create call made a retry create it
    again — both made a new playlist per upload. Now: the id is also kept outside the repo (per channel), and before
    creating, the channel's own playlists are searched by title; an existing one is reused (the one with the most
    videos when there are several). One create at a time (lock)."""
    pl = pls.load(slug, root)
    try:
        chan = (whoami() or {}).get("channel_id", "")
    except (YouTubeError, OSError):
        chan = ""
    with _PLAYLIST_LOCK, _file_lock(config_dir() / "youtube-playlists.lock"):
        known = (_playlist_cache().get(chan or "-") or {}).get(slug) or pl.get("youtube_playlist_id") or ""
        mine = channel_playlists()
        ids = {x["id"] for x in mine}
        if known and known in ids:
            pid = known
        else:
            same = [x for x in mine if _same_title(x["title"], pl["title"][:150])]
            if same:
                pick = max(same, key=lambda x: x.get("item_count", 0))
                pid = pick["id"]
                log(f"using the channel's existing playlist '{pl['title']}' ({pid})")
                if len(same) > 1:
                    log(f"⚠ the channel has {len(same)} playlists named '{pl['title']}' — kept {pid} "
                        f"({pick.get('item_count', 0)} videos); delete the other copies in YouTube Studio: "
                        + ", ".join(f"https://www.youtube.com/playlist?list={x['id']} ({x.get('item_count', 0)} videos)"
                                    for x in same if x["id"] != pid))
            else:
                ch = chn.load(root)
                body = {"snippet": {"title": pl["title"][:150], "description": pl["description"][:5000], "tags": pl["tags"],
                                    "defaultLanguage": ch.get("language", "en")},
                        "status": {"privacyStatus": pl.get("privacy") or "public"}}
                j = api("POST", f"{API}/playlists?part=snippet,status", body)
                pid = j["id"]
                log(f"created the YouTube playlist '{pl['title']}' ({pid})")
        _remember_playlist(chan, slug, pid)
    if pl.get("youtube_playlist_id") != pid:
        pl["youtube_playlist_id"] = pid
        pls.save(pl, root)
    return pid


def _file_lock(path: Path):
    """An exclusive lock across processes (the Studio and the background uploader); a no-op where fcntl is missing."""
    import contextlib

    @contextlib.contextmanager
    def cm():
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            import fcntl
        except ImportError:
            yield
            return
        with open(path, "a+") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)
    return cm()


def add_to_playlist(playlist_id: str, video_id: str, token: Optional[str] = None) -> Dict[str, Any]:
    body = {"snippet": {"playlistId": playlist_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}}
    return api("POST", f"{API}/playlistItems?part=snippet", body)


# ------------------------------------------------------------------ the channel's own videos (duplicates, slots, stats)
def channel_videos(limit: int = 200) -> List[Dict[str, Any]]:
    """The channel's uploads, newest first: id, title, publishedAt, privacy, publishAt, duration, views (1 unit / 50)."""
    me = whoami()
    up = me.get("uploads")
    if not up:
        me = whoami(refresh=True)
        up = me.get("uploads")
    if not up:
        return []
    ids: List[str] = []
    page = ""
    while len(ids) < limit:
        q = {"part": "contentDetails", "playlistId": up, "maxResults": "50"}
        if page:
            q["pageToken"] = page
        j = api("GET", f"{API}/playlistItems?" + urllib.parse.urlencode(q))
        ids += [it["contentDetails"]["videoId"] for it in j.get("items") or [] if it.get("contentDetails")]
        page = j.get("nextPageToken") or ""
        if not page:
            break
    out: List[Dict[str, Any]] = []
    for i in range(0, len(ids[:limit]), 50):
        j = api("GET", f"{API}/videos?" + urllib.parse.urlencode({"part": "snippet,status,contentDetails,statistics",
                                                                   "id": ",".join(ids[i:i + 50]), "maxResults": "50"}))
        for it in j.get("items") or []:
            sn, st = it.get("snippet") or {}, it.get("status") or {}
            out.append({"id": it["id"], "title": sn.get("title", ""), "published_at": sn.get("publishedAt", ""),
                        "privacy": st.get("privacyStatus", ""), "publish_at": st.get("publishAt", ""),
                        "upload_status": st.get("uploadStatus", ""), "duration": (it.get("contentDetails") or {}).get("duration", ""),
                        "views": int((it.get("statistics") or {}).get("viewCount") or 0),
                        "thumbnail": (((sn.get("thumbnails") or {}).get("medium") or {}).get("url", ""))})
    return out


def channel_playlists(limit: int = 200) -> List[Dict[str, Any]]:
    """The channel's own playlists on YouTube: id, title, item count (1 unit per 50)."""
    out: List[Dict[str, Any]] = []
    page = ""
    while len(out) < limit:
        q = {"part": "snippet,contentDetails", "mine": "true", "maxResults": "50"}
        if page:
            q["pageToken"] = page
        j = api("GET", f"{API}/playlists?" + urllib.parse.urlencode(q))
        for it in j.get("items") or []:
            out.append({"id": it["id"], "title": (it.get("snippet") or {}).get("title", ""),
                        "item_count": int((it.get("contentDetails") or {}).get("itemCount") or 0)})
        page = j.get("nextPageToken") or ""
        if not page:
            break
    return out


def playlist_items(playlist_id: str, limit: int = 500) -> List[Dict[str, Any]]:
    """What is really in a YouTube playlist: video id + its privacy (public / unlisted / private)."""
    out: List[Dict[str, Any]] = []
    page = ""
    while len(out) < limit:
        q = {"part": "contentDetails,status", "playlistId": playlist_id, "maxResults": "50"}
        if page:
            q["pageToken"] = page
        j = api("GET", f"{API}/playlistItems?" + urllib.parse.urlencode(q))
        for it in j.get("items") or []:
            vid = (it.get("contentDetails") or {}).get("videoId")
            if vid:
                out.append({"video_id": vid, "privacy": (it.get("status") or {}).get("privacyStatus", "")})
        page = j.get("nextPageToken") or ""
        if not page:
            break
    return out


def _same_title(a: str, b: str) -> bool:
    n = lambda s: re.sub(r"\s+", " ", str(s or "")).strip().casefold()  # noqa: E731
    return bool(a) and n(a) == n(b)


def find_duplicate(meta: Dict[str, Any], videos: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    return next((v for v in videos if _same_title(v["title"], meta["title"]) and v.get("upload_status") not in ("deleted", "rejected", "failed")), None)


def _saved_sessions() -> List[Tuple[Path, Dict[str, Any]]]:
    d = config_dir() / "uploads"
    out: List[Tuple[Path, Dict[str, Any]]] = []
    for f in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            out.append((f, json.loads(f.read_text(encoding="utf-8"))))
        except (OSError, ValueError):
            continue
    return out


def own_interrupted_upload(meta: Dict[str, Any], dup: Dict[str, Any]) -> Optional[str]:
    """Is the same-title video on the channel the Studio's own unfinished upload of this episode? A resumable upload
    shows up on the channel (private, uploadStatus "uploaded") as soon as it starts, so after a dropped line the
    duplicate check would otherwise block the very upload it belongs to.

    "resume": a saved session for this exact file still exists — upload_video continues it from YouTube's offset.
    "stale": the Studio started an upload with this title but it can no longer continue (the file was rendered again,
    or the session is older than YouTube keeps one) — a fresh upload replaces the unfinished copy.
    None: someone else's / a finished video — the guard stays."""
    if dup.get("upload_status") not in ("uploaded", ""):
        return None
    dur = str(dup.get("duration") or "")
    if dur not in ("", "P0D", "PT0S"):
        return None          # it has a length → YouTube received the whole file; a real duplicate
    mine = [s for _, s in _saved_sessions() if _same_title(s.get("title", ""), meta["title"])]
    if not mine:
        return None
    video = Path(meta["video"]) if meta.get("video") else None
    if video and video.is_file():
        sf = session_file(video)
        if sf.is_file():
            try:
                s = json.loads(sf.read_text(encoding="utf-8"))
                if s.get("size") == video.stat().st_size and time.time() - float(s.get("created", 0)) < SESSION_MAX_AGE:
                    return "resume"
            except (OSError, ValueError):
                pass
    return "stale"


def scheduled_slots(videos: List[Dict[str, Any]], now: Optional[dt.datetime] = None) -> List[dt.datetime]:
    """publishAt of the channel's videos still waiting to go public."""
    now = now or dt.datetime.now(dt.timezone.utc)
    out = []
    for v in videos:
        if v.get("publish_at") and v.get("privacy") == "private":
            try:
                t = chn.parse_when(v["publish_at"])
            except ValueError:
                continue
            if t > now:
                out.append(t)
    return out


def resolve_slot(meta: Dict[str, Any], videos: List[Dict[str, Any]], root: Path, now: Optional[dt.datetime] = None) -> Optional[str]:
    """When meta's publish time collides (±60 min) with a video already scheduled on the channel, the next free slot
    (channel.yaml slots, skipping local and channel bookings) as ISO; None when there is no collision."""
    if not meta.get("publish_at"):
        return None
    want = chn.parse_when(meta["publish_at"])
    sched = scheduled_slots(videos, now)
    if not any(abs((want - s).total_seconds()) < 3600 for s in sched):
        return None
    ch = chn.load(root)
    taken = list(pls.taken_slots(root, exclude=Path(meta["folder"]).name)) + sched + [want]
    nxt = chn.next_free_slot(ch, taken, max(now or dt.datetime.now(dt.timezone.utc), want - dt.timedelta(minutes=1)))
    return chn.iso(nxt) if nxt else None


# ------------------------------------------------------------------ processing status after upload
PROCESSING_WORDS = {
    "rejected": {"duplicate": "YouTube rejected it as a duplicate of a video already on the channel",
                 "copyright": "YouTube rejected it for a copyright claim — check the music/images credits",
                 "length": "YouTube rejected it: too long for this channel (verify the channel for videos over 15 min)",
                 "termsOfUse": "YouTube rejected it under its Terms of Service", "inappropriate": "YouTube rejected it as inappropriate",
                 "legal": "YouTube rejected it for a legal reason", "uploaderAccountSuspended": "the channel is suspended",
                 "trademark": "YouTube rejected it for a trademark claim", "claim": "YouTube rejected it for a claim"},
    "failed": {"codec": "YouTube could not decode the video codec — export again with H.264",
               "conversion": "YouTube could not convert the video — export again", "emptyFile": "the uploaded file was empty",
               "invalidFile": "YouTube could not read the file", "tooSmall": "the file was too small", "uploadAborted": "the upload was aborted"},
}


def processing_status(video_id: str) -> Dict[str, Any]:
    j = api("GET", f"{API}/videos?" + urllib.parse.urlencode({"part": "status,processingDetails", "id": video_id}))
    items = j.get("items") or []
    if not items:
        return {"state": "missing", "problem": "the video is not on the channel any more (deleted?)"}
    st = items[0].get("status") or {}
    pd = items[0].get("processingDetails") or {}
    up = st.get("uploadStatus", "")
    proc = pd.get("processingStatus", "")
    out = {"upload_status": up, "processing_status": proc, "privacy": st.get("privacyStatus", ""), "publish_at": st.get("publishAt", "")}
    if up == "rejected":
        r = st.get("rejectionReason", "")
        out.update(state="rejected", problem=PROCESSING_WORDS["rejected"].get(r, f"YouTube rejected the video ({r})"))
    elif up == "failed" or proc in ("failed", "terminated"):
        r = st.get("failureReason") or pd.get("processingFailureReason", "")
        out.update(state="failed", problem=PROCESSING_WORDS["failed"].get(r, f"YouTube could not process the video ({r or proc})"))
    elif up == "deleted":
        out.update(state="deleted", problem="the video was deleted on YouTube")
    elif up == "processed" or proc == "succeeded":
        out["state"] = "ready"
    else:
        out["state"] = "processing"
    return out


def wait_processed(video_id: str, timeout: float = 600, log: Callable[[str], None] = print) -> Dict[str, Any]:
    t0 = time.time()
    while True:
        s = processing_status(video_id)
        if s["state"] != "processing" or time.time() - t0 >= timeout:
            if s["state"] == "processing":
                s["note"] = "still processing on YouTube — that is normal for long videos; check later with `khordegir youtube status`"
            return s
        log("YouTube is processing the video…")
        time.sleep(POLL_INTERVAL)


# ------------------------------------------------------------------ the one-click publish: pre-flight → upload → captions → thumbnail → playlist → schedule
def upload_record(folder: Path) -> Dict[str, Any]:
    f = folder / "youtube-upload.json"
    if not f.is_file():
        return {}
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        return {}


def retime(folder: Path, video: Path, log: Callable[[str], None] = print, use_asr: bool = True) -> Optional[Dict[str, Any]]:
    """Chapters + captions timed to the final video (skipped when already done for this exact file)."""
    from . import youtube_timing as tim
    rec = tim.load_for(folder, video)
    if rec:
        return rec
    if not (folder / "video.yaml").is_file():
        return None
    try:
        rec = tim.build(folder, video, use_asr=use_asr)
    except Exception as e:  # noqa: BLE001 — timing is a help, never a blocker
        log(f"⚠ chapters/captions could not be timed: {e}")
        return None
    log(f"✓ chapters + captions timed from the final video ({rec['method']}): " + " · ".join(rec["chapters"][:6]))
    for n in rec.get("notes") or []:
        log("  ⚠ " + n)
    return rec


def publish(folder: str | Path, video: Optional[str] = None, when: Optional[str] = None, dry_run: bool = False,
            root: Optional[str | Path] = None, overrides: Optional[Dict[str, Any]] = None,
            log: Callable[[str], None] = print, progress: Optional[Callable[[float], None]] = None,
            force: bool = False, preflight: bool = True, timing: bool = True, captions: bool = True,
            wait: bool = True, wait_timeout: float = 600, stage: Optional[Callable[[str], None]] = None,
            now: Optional[dt.datetime] = None, detail: Optional[Callable[[Dict[str, Any]], None]] = None) -> Dict[str, Any]:
    """Pre-flight → upload (resumable) → captions → thumbnail → playlist → schedule → processing check.

    Every step after the upload is resumable (khordegir/steps.py job in ``<episode>/.khordegir-jobs/``): pressing Publish
    again after a failure continues where it stopped and never uploads twice. An episode already uploaded
    (``youtube-upload.json``) or a video with the same title on the channel is refused unless ``force``."""
    from . import steps as stp
    from . import youtube_preflight as pf
    folder = Path(folder).resolve()
    r = Path(root) if root else chn.find_root(folder)
    stage = stage or (lambda s: None)
    prev = upload_record(folder)
    if prev.get("video_id") and prev.get("complete", True) and not force and not dry_run:
        raise DuplicateUpload(f"this episode is already on YouTube: {prev.get('url')} (uploaded {prev.get('uploaded_at', '')}) — "
                              "use --force (Studio: “Upload again”) to upload a second copy")
    meta = gather(folder, video, when, r, overrides)
    if dry_run:
        out = {"ok": not meta["checks"]["errors"], "dry_run": True, "meta": meta}
        if preflight:
            out["preflight"] = pf.run(meta, chn.load(r), Path(meta["captions"]) if meta.get("captions") else None)
            out["ok"] = out["ok"] and out["preflight"]["ok"]
        return out
    blocking = [e for e in meta["checks"]["errors"] if e.startswith("no rendered video") or e.startswith("video file not found")]
    if blocking:
        raise YouTubeError("fix these first: " + "; ".join(blocking))
    for e in meta["checks"]["errors"]:
        if e not in blocking:
            log("⚠ " + e + " (not blocking the upload)")
    relaxed = relax_for_upload(meta, log)
    if timing and meta.get("video") and Path(meta["video"]).is_file():
        stage("timing")
        if retime(folder, Path(meta["video"]), log):
            meta = gather(folder, video, when, r, overrides)
            relax_for_upload(meta, lambda m: None)
    pre = None
    if preflight:
        stage("preflight")
        pre = pf.run(meta, chn.load(r), Path(meta["captions"]) if meta.get("captions") else None)
        log(pf.format_text(pre))
        for c in pre["checks"]:
            if c["status"] == "fail":
                log(f"⚠ pre-flight: {c['label']}: {c['detail']} (shown only, not blocking the upload)")
    access_token()  # signed in? (fails early with a plain message)
    job = stp.Job("publish-" + stp.stable_hash(str(folder))[:12], folder, kind="publish", title=f"Publish · {folder.name}", log=log, parallel=1)
    if force and prev.get("video_id"):
        job.reset()
    upload_done = (job.manifest.get("steps", {}).get("upload") or {}).get("status") == "done" and prev.get("video_id") and not force
    warnings: List[str] = []
    stale_stub = ""
    if not upload_done:
        stage("checks")
        try:
            vids = channel_videos()
        except YouTubeError as e:
            vids = []
            warnings.append(f"could not read the channel's videos to check duplicates / slots: {e}")
            log("⚠ " + warnings[-1])
        dup = find_duplicate(meta, vids)
        own = own_interrupted_upload(meta, dup) if dup and not force else None
        if own == "resume":
            log(f"↻ https://youtu.be/{dup['id']} is this episode's own interrupted upload — continuing it, not a duplicate")
            dup = None
        elif own == "stale":
            log(f"⚠ https://youtu.be/{dup['id']} is an unfinished upload of this episode that can't be continued (the file "
                "changed or the session expired) — uploading again; the unfinished copy is removed once the new one is in")
            stale_stub = dup["id"]
            dup = None
        if dup and not force:
            raise DuplicateUpload(f"a video with this title is already on the channel: https://youtu.be/{dup['id']} "
                                  f"({dup['privacy']}) — use --force to upload anyway")
        moved = resolve_slot(meta, vids, r, now)
        if moved:
            log(f"⚠ {meta['publish_at']} is already taken by a video scheduled on the channel → moved to the next free slot {moved}")
            warnings.append(f"slot {meta['publish_at']} was taken on the channel; scheduled for {moved} instead")
            meta["publish_at"] = moved
    warnings = relaxed + warnings
    res: Dict[str, Any] = {"ok": True, "meta": meta, "warnings": warnings, "preflight": pre}
    sig = stp.file_sig(Path(meta["video"]))

    def do_upload(ctx):
        stage("upload")
        if prev.get("video_id") and not prev.get("complete", True) and not force:
            log(f"the video was already uploaded ({prev['url']}) — continuing with the steps after it")
            return {k: prev[k] for k in ("video_id", "url", "publish_at", "privacy", "title", "uploaded_at") if k in prev}
        size = Path(meta["video"]).stat().st_size
        log(f"uploading {Path(meta['video']).name} ({size / 1048576:.0f} MB) …")
        v = upload_video(meta, None, progress, log, detail)
        rec = {"video_id": v["id"], "url": f"https://youtu.be/{v['id']}", "publish_at": meta["publish_at"],
               "privacy": (v.get("status") or {}).get("privacyStatus", meta["privacy"]), "title": meta["title"],
               "uploaded_at": chn.iso(dt.datetime.now(dt.timezone.utc)), "video": Path(meta["video"]).name, "complete": False}
        stp.atomic_write_json(folder / "youtube-upload.json", rec)
        if stale_stub and stale_stub != v["id"]:
            try:
                api("DELETE", f"{API}/videos?" + urllib.parse.urlencode({"id": stale_stub}))
                log(f"✓ removed the unfinished earlier upload https://youtu.be/{stale_stub}")
            except (YouTubeError, OSError) as e:
                log(f"⚠ could not remove the unfinished earlier upload https://youtu.be/{stale_stub} ({e}) — delete it in YouTube Studio")
        log(f"✓ uploaded: {rec['url']} ({rec['privacy']}" + (f", publishes {meta['publish_at']}" if meta["publish_at"] else "") + ")")
        return rec

    def vid(ctx) -> str:
        return (ctx.result("upload") or {})["video_id"]

    def do_captions(ctx):
        stage("captions")
        srt = meta.get("captions")
        if not srt or not Path(srt).is_file():
            return {"skipped": "no captions file"}
        upload_captions(vid(ctx), Path(srt), meta.get("default_language", "en"))
        log("✓ captions uploaded (English)")
        return {"file": Path(srt).name}

    def do_thumb(ctx):
        stage("thumbnail")
        if not meta["thumbnail"]:
            return {"skipped": "no thumbnail"}
        th = prepare_thumbnail(meta["thumbnail"], folder / "out" / "youtube-thumbnail.jpg")
        set_thumbnail(vid(ctx), th)
        log("✓ thumbnail set")
        return {"file": th.name}

    def do_playlist(ctx):
        stage("playlist")
        if not meta["playlist"]:
            return {"skipped": "no playlist"}
        pid = ensure_playlist(meta["playlist"], None, r, log)
        if any(it["video_id"] == vid(ctx) for it in playlist_items(pid)):
            log(f"✓ already in playlist {meta['playlist']}")
        else:
            add_to_playlist(pid, vid(ctx), None)
            log(f"✓ added to playlist {meta['playlist']}")
        return {"playlist_id": pid}

    def do_schedule(ctx):
        stage("schedule")
        u = ctx.result("upload") or {}
        # forward only; a new link replaces the old one only on "Upload again" (force) — episode_status.py
        pls.auto_status(folder, "published", u["url"], r, force=bool(force), publish_at=meta["publish_at"], video_id=u["video_id"])
        return {"publish_at": meta["publish_at"]}

    def do_wait(ctx):
        stage("processing")
        if not wait:
            return {"state": "not checked"}
        return wait_processed(vid(ctx), wait_timeout, log)

    job.add(stp.Step("upload", do_upload, label="Upload video", options={"video": sig, "force": bool(force)}, retries=1, weight=20))
    if captions:
        job.add(stp.Step("captions", do_captions, label="Captions", deps=["upload"], required=False,
                         options={"srt": stp.file_sig(Path(meta["captions"])) if meta.get("captions") and Path(meta["captions"]).is_file() else None}))
    job.add(stp.Step("thumbnail", do_thumb, label="Thumbnail", deps=["upload"], required=False,
                     options={"thumb": stp.file_sig(Path(meta["thumbnail"])) if meta.get("thumbnail") else None}))
    job.add(stp.Step("playlist", do_playlist, label="Playlist", deps=["upload"], required=False, options={"pl": meta["playlist"]}))
    job.add(stp.Step("schedule", do_schedule, label="Schedule + playlist status", deps=["upload"], options={"at": meta["publish_at"]}))
    job.add(stp.Step("processing", do_wait, label="YouTube processing check", deps=["upload"], required=False, retries=0))
    try:
        job.run()
    except stp.StepFailed as e:
        raise YouTubeError(f"{e.reason} — {e.hint}" if e.hint else e.reason) from e
    up = job.result("upload") or {}
    res.update(video_id=up.get("video_id"), url=up.get("url"), publish_at=meta["publish_at"], privacy=up.get("privacy"), job=job.id)
    for n in ("captions", "thumbnail", "playlist", "processing"):
        rec = job.manifest["steps"].get(n) or {}
        if rec.get("status") == "failed":
            msg = re.sub(r"^\w+Error: ", "", str(rec.get("error") or ""))
            res["warnings"].append(f"{n}: {msg}")
            log(f"⚠ {n}: {msg}")
    pl = job.result("playlist") or {}
    if pl.get("playlist_id"):
        res["playlist_id"] = pl["playlist_id"]
    proc = job.result("processing") or {}
    res["processing"] = proc
    if proc.get("problem"):
        res["warnings"].append("processing: " + proc["problem"])
        log("✗ " + proc["problem"])
    final = dict(up, complete=True, steps={n: (job.manifest["steps"].get(n) or {}).get("status") for n in job.steps},
                 processing=proc.get("state", ""), warnings=res["warnings"])
    stp.atomic_write_json(folder / "youtube-upload.json", final)
    stage("done")
    return res


# ------------------------------------------------------------------ manual upload kit
def write_kit(folder: str | Path, out: Optional[str | Path] = None, video: Optional[str] = None, when: Optional[str] = None,
              root: Optional[str | Path] = None, overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    folder = Path(folder).resolve()
    meta = gather(folder, video, when, root, overrides)
    kit = Path(out) if out else folder / "out" / "upload-kit"
    kit.mkdir(parents=True, exist_ok=True)
    (kit / "title.txt").write_text(meta["title"] + "\n", encoding="utf-8")
    (kit / "description.txt").write_text(meta["description"], encoding="utf-8")
    (kit / "tags.txt").write_text(",".join(meta["tags"]) + "\n", encoding="utf-8")
    (kit / "chapters.txt").write_text("\n".join(meta["chapters"]) + ("\n" if meta["chapters"] else ""), encoding="utf-8")
    sched = meta["publish_at"] or "(not scheduled)"
    (kit / "schedule.txt").write_text(f"{sched}\nPrivacy: {meta['privacy']} · Category {meta['category_id']} · "
                                      f"Made for kids: {'yes' if meta['made_for_kids'] else 'no'} · Altered or synthetic content: "
                                      f"{'yes' if meta['contains_synthetic_media'] else 'no'} · Playlist: {meta['playlist'] or '—'}\n",
                                      encoding="utf-8")
    files = ["title.txt", "description.txt", "tags.txt", "chapters.txt", "schedule.txt"]
    if meta["thumbnail"]:
        prepare_thumbnail(meta["thumbnail"], kit / "thumbnail.jpg")
        files.append("thumbnail.jpg")
    (kit / "metadata.json").write_text(json.dumps({k: v for k, v in meta.items() if k != "sources"}, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    files.append("metadata.json")
    return {"kit": str(kit), "files": files, "meta": meta}
