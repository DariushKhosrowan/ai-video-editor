"""The one unavoidable Google Cloud step, made as short as possible (Studio → Channel → Connect YouTube → Setup).

Google only lets an app upload to a channel through an OAuth client that the channel owner creates in their own Google
Cloud project. Nobody can ship that client for them (a shared client would put every user's uploads under one quota
and one consent screen). So the Studio walks the owner through it once, with direct console links, then takes the
downloaded ``client_secret_….json`` by drag-and-drop, by "Choose file", or by finding it in ``~/Downloads`` itself,
and checks it on the spot.

Policy (checked 2026-12-21 on Google's own pages, see docs/youtube-publish.md §6):

* **Personal mode** (Google Auth Platform → Audience → user type Personal, one-page onboarding at
  https://console.cloud.google.com/auth/overview/personal): "Personal mode apps do not require OAuth app verification,
  are not subject to the OAuth user cap or 7-day test user token expiration, and do not display the unverified app
  screen" — https://support.google.com/cloud/answer/15549945 . Only the Google account that created it can sign in.
* **External + Testing**: "Authorizations by a test user will expire seven days from the time of consent" — same page,
  and https://developers.google.com/identity/protocols/oauth2#expiration .
* **External + In production** (Publish app): no 7-day expiry; an unverified app shows the "Google hasn't verified this
  app" screen and has a 100-new-user lifetime cap — fine for the owner alone.
"""
from __future__ import annotations

import json
import os
import re
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import youtube as yt

CONSOLE = "https://console.cloud.google.com"
STEPS: List[Dict[str, Any]] = [
    {"id": "project", "title": "Create the app and its Desktop client (Personal mode, one page)",
     "url": f"{CONSOLE}/auth/overview/personal",
     "do": ["Sign in with the Google account that owns the YouTube channel.",
            "Keep the suggested project (or create one, e.g. “mazda-media-publisher”).",
            "Application type: Desktop app → accept the terms → Continue.",
            "In “OAuth client created”, press Download JSON (the file lands in Downloads).",
            "If your channel is on a Brand Account, or the page offers no Personal mode, use the alternative below."]},
    {"id": "api", "title": "Turn on the YouTube Data API v3",
     "url": f"{CONSOLE}/apis/library/youtube.googleapis.com",
     "do": ["Check the project name at the top is the one from step 1.", "Press Enable."]},
    {"id": "analytics", "title": "Turn on the YouTube Analytics API",
     "url": f"{CONSOLE}/apis/library/youtubeanalytics.googleapis.com",
     "do": ["Same project.", "Press Enable. (Needed for Channel → Analytics.)"]},
    {"id": "client", "title": "Give the downloaded file to the Studio",
     "url": "",
     "do": ["Drop client_secret_….json onto this window, press Choose file…, or press Find it in Downloads.",
            "The Studio checks it at once and keeps it in your private settings folder (never in the project)."]},
    {"id": "connect", "title": "Connect YouTube",
     "url": "",
     "do": ["Press Connect YouTube: Google's page opens, pick the channel's account (or its Brand Account), Allow.",
            "Done — the Studio stays connected; you won't be asked again."]},
]
ALTERNATIVE: Dict[str, Any] = {
    "title": "Alternative (Brand Account channel, or no Personal mode): External app, In production",
    "steps": [
        {"title": "Create a project", "url": f"{CONSOLE}/projectcreate"},
        {"title": "Branding: app name + your email", "url": f"{CONSOLE}/auth/branding"},
        {"title": "Audience: External, then press “Publish app” (status In production — this is what stops the weekly sign-out)",
         "url": f"{CONSOLE}/auth/audience"},
        {"title": "Clients: Create client → Desktop app → Download JSON", "url": f"{CONSOLE}/auth/clients/create"},
        {"title": "Enable both APIs (steps 2 and 3 above)", "url": f"{CONSOLE}/apis/library/youtube.googleapis.com"},
    ],
    "note": ("When you connect, Google shows “Google hasn't verified this app”. That is expected for your own app: "
             "press Advanced → Go to <app name> (unsafe) → Allow. Verification is not needed for the owner's own channel."),
}


def downloads_dirs() -> List[Path]:
    home = Path.home()
    out = [home / "Downloads", home / "downloads", home / "Desktop"]
    env = os.environ.get("KHORDEGIR_DOWNLOADS")
    if env:
        out.insert(0, Path(env).expanduser())
    return [d for d in out if d.is_dir()]


def find_client_files(dirs: Optional[List[Path]] = None, limit: int = 8) -> List[Dict[str, Any]]:
    """client_secret*.json files in ~/Downloads (and the Desktop), newest first, each already checked."""
    seen, found = set(), []
    for d in dirs or downloads_dirs():
        try:
            cands = list(d.glob("client_secret*.json"))
        except OSError:
            continue
        for p in cands:
            rp = p.resolve()
            if rp in seen or not p.is_file():
                continue
            seen.add(rp)
            try:
                text = p.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            chk = check_client(text)
            found.append({"path": str(p), "name": p.name, "mtime": p.stat().st_mtime, "ok": chk["ok"],
                          "problem": "; ".join(chk["errors"]), "client_id_tail": chk.get("client_id_tail", "")})
    found.sort(key=lambda x: -x["mtime"])
    return found[:limit]


def check_client(text: str) -> Dict[str, Any]:
    """Offline check of a client JSON: the right kind (Desktop app), an id, a secret, Google's endpoints."""
    err: List[str] = []
    warn: List[str] = []
    try:
        d = json.loads(text)
    except ValueError:
        return {"ok": False, "errors": ["this is not a JSON file — download the OAuth client again (Download JSON)"], "warnings": []}
    if not isinstance(d, dict):
        return {"ok": False, "errors": ["unexpected JSON — expected Google's OAuth client file"], "warnings": []}
    if "web" in d and "installed" not in d:
        err.append("this is a “Web application” client — create the client with application type “Desktop app” instead")
    if d.get("type") == "service_account":
        err.append("this is a service-account key — YouTube uploads need an OAuth client of type “Desktop app”")
    c = d.get("installed") or d.get("web") or {}
    cid = str(c.get("client_id") or "")
    if not cid:
        if not err:
            err.append("no client_id — this is not an OAuth client file (Google Auth Platform → Clients → Download JSON)")
    elif not cid.endswith(".apps.googleusercontent.com"):
        err.append("the client_id does not look like a Google OAuth client id")
    if cid and not c.get("client_secret"):
        warn.append("no client_secret in the file — Google usually includes one for Desktop clients; if sign-in fails, download the JSON again")
    for k in ("auth_uri", "token_uri"):
        v = str(c.get(k) or "")
        if v and not re.match(r"https://(accounts\.google\.com|oauth2\.googleapis\.com)/", v):
            err.append(f"{k} is not a Google address")
    return {"ok": not err, "errors": err, "warnings": warn, "project_id": c.get("project_id", ""),
            "client_id_tail": cid.split("-")[0][-6:] if cid else ""}


def probe_client(text: str) -> Dict[str, Any]:
    """Online check: ask Google's token endpoint to redeem a dummy code with this client. ``invalid_grant`` = the client
    is real and its secret right; ``invalid_client`` = deleted / wrong secret. Offline → unknown (not an error)."""
    c = (json.loads(text).get("installed") or json.loads(text).get("web") or {})
    body = urllib.parse.urlencode({"code": "khordegir-probe", "client_id": c.get("client_id", ""),
                                   "client_secret": c.get("client_secret", ""), "redirect_uri": "http://127.0.0.1",
                                   "grant_type": "authorization_code", "code_verifier": "x" * 43}).encode()
    try:
        st, _, b = yt.http("POST", c.get("token_uri") or yt.TOKEN_URI, {"Content-Type": "application/x-www-form-urlencoded"}, body, timeout=15)
    except OSError as e:
        return {"verified": None, "note": f"could not reach Google to double-check ({e.__class__.__name__}) — the file looks right"}
    try:
        e = json.loads(b or b"{}").get("error", "")
    except ValueError:
        e = ""
    if e in ("invalid_client", "unauthorized_client", "deleted_client"):
        return {"verified": False, "note": "Google does not know this client (deleted, or the secret is wrong) — download a fresh JSON"}
    if e in ("invalid_grant", "invalid_request") or st < 300:
        return {"verified": True, "note": "Google recognises this client"}
    return {"verified": None, "note": f"Google answered {st} {e}".strip()}


def save_client(text: str, probe: bool = False) -> Dict[str, Any]:
    """Validate and store the client file privately (mode 600) in the settings folder. A changed client drops the old
    token (it belongs to the old client)."""
    chk = check_client(text)
    if not chk["ok"]:
        raise yt.YouTubeError("; ".join(chk["errors"]))
    res = dict(chk)
    if probe:
        res.update(probe_client(text))
        if res.get("verified") is False:
            raise yt.YouTubeError(res["note"])
    f = yt.secret_file()
    old = f.read_text(encoding="utf-8") if f.is_file() else ""
    new_id = (json.loads(text).get("installed") or json.loads(text).get("web") or {}).get("client_id")
    old_id = ""
    if old:
        try:
            old_id = (json.loads(old).get("installed") or json.loads(old).get("web") or {}).get("client_id", "")
        except ValueError:
            pass
    yt._write_private(f, json.loads(text))
    if old_id and old_id != new_id:
        yt.token_file().unlink(missing_ok=True)
        yt.channel_cache_file().unlink(missing_ok=True)
        res["token_cleared"] = True
    res["saved"] = str(f)
    return res


def setup_doc() -> Dict[str, Any]:
    st = yt.connection_status()
    return {"ok": True, "status": st, "steps": STEPS, "alternative": ALTERNATIVE, "found": find_client_files(),
            "client_saved": yt.secret_file().is_file(), "testing_help": yt.TESTING_MODE_HELP}
