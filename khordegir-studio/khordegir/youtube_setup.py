"""The Google Cloud step — only a fallback now (Studio → Channel → Connect YouTube → Setup).

When the app already has a sign-in setup (``config/google_oauth_client.json``, the environment, or one imported once —
see :func:`youtube.client_info`), Connect is a single button and nothing here is shown. Otherwise the wizard below
takes over, as short as possible: every console link opens on the right project, the Downloads folder is watched
and the file is picked up the moment it lands (:func:`watch_downloads`), and the values can also be pasted
(:func:`import_values`).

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
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import youtube as yt

CONSOLE = "https://console.cloud.google.com"
UNVERIFIED_NOTE = ("When you connect, Google shows “Google hasn't verified this app”. That is normal for your own app: "
                   "press Advanced → Go to <your app> → Continue. It is your app and your channel — nothing is shared.")


def _pl(url: str, project: str) -> str:
    return url + (("&" if "?" in url else "?") + f"project={project}" if project else "")


PUBLISH_NEEDS = ("Before you start: Google only lets you press “Publish app” once Branding has four things — an app "
                 "name, a support email, a homepage link and a privacy policy link. Use your channel's address as the "
                 "homepage (e.g. https://www.youtube.com/@yourchannel), and for the privacy policy press “Copy privacy "
                 "policy text” and publish it as a Google Doc (steps below) — two minutes.")
GOOGLE_DOC_STEPS = ["Open https://docs.new (a new Google Doc) and paste the text; put your channel name and email in.",
                    "File → Share → Publish to the web → Publish → OK.",
                    "Copy the link it shows (…/pub) and paste it as the privacy policy link in Branding."]
PRIVACY_POLICY = """Privacy Policy — {app}

{app} is a personal tool used by {owner} to publish videos to the YouTube channel {channel}. It is not offered to the public.

What it accesses: when the channel owner signs in with Google, {app} gets permission to upload videos, captions and thumbnails, manage playlists and scheduled videos, and read the channel's YouTube Analytics. It uses this only to publish and review the owner's own videos.

What it stores: the sign-in (a Google access token) and the channel's name and picture are kept only on the owner's own computer, in a private settings folder. Nothing is sent to anyone else, sold, or used for advertising. {app} has no server and collects no data from viewers.

YouTube: {app} uses the YouTube API Services. By using it you agree to the YouTube Terms of Service (https://www.youtube.com/t/terms) and Google's Privacy Policy (https://policies.google.com/privacy).

Removing access: you can remove {app}'s access at any time at https://myaccount.google.com/permissions , or by pressing Disconnect in the app; this deletes the stored sign-in.

Contact: {email}
"""


def privacy_policy(app: str = "", channel: str = "", email: str = "", owner: str = "") -> str:
    """A ready-to-paste privacy policy for the owner's own app (Google requires its link before “Publish app”)."""
    return PRIVACY_POLICY.format(app=app or "My Studio", channel=channel or "[your channel name]",
                                 email=email or "[your email]", owner=owner or "the channel owner")


def _pl(url: str, project: str) -> str:
    return url + (("&" if "?" in url else "?") + f"project={project}" if project else "")


def steps(project: str = "") -> List[Dict[str, Any]]:
    """The wizard, plain words — the path that works for Brand Account channels too: a new project → Branding (name,
    support email, homepage, privacy policy: “Publish app” is blocked without them) → Audience External → Publish app
    (“In production”: no 7-day sign-out) → Desktop key. Personal mode refuses Brand Accounts (client_user_mismatch)
    and an app's user type cannot be switched from Personal later, so it is only the alternative. Once the file is in,
    ``project`` pre-fills every link, and one link turns on both YouTube APIs."""
    from . import youtube_fix as yf
    return [
        {"id": "project", "title": "Make a new Google Cloud project",
         "url": f"{CONSOLE}/projectcreate",
         "do": ["Sign in with the Google account that owns or manages your channel (also for a Brand Account channel).",
                "Any name, e.g. “my-studio” → Create. Make sure it is selected at the top afterwards."]},
        {"id": "branding", "title": "Branding: name, support email, homepage, privacy policy",
         "url": _pl(f"{CONSOLE}/auth/branding", project),
         "do": ["App name: anything, e.g. “My Studio”. User support email: yours.",
                "Homepage: your channel's address, e.g. https://www.youtube.com/@yourchannel",
                "Privacy policy: press “Copy privacy policy text”, then: " + " ".join(GOOGLE_DOC_STEPS),
                "Developer contact email: yours → Save. (Google blocks “Publish app” until these are filled.)"]},
        {"id": "publish", "title": "Audience: External, then “Publish app”",
         "url": _pl(f"{CONSOLE}/auth/audience", project),
         "do": ["User type: External.",
                "Press “Publish app” → Confirm (it then says “In production”).",
                "This lets Brand Account channels in and stops Google signing you out every 7 days. No review is needed for your own channel."]},
        {"id": "key", "title": "Make the Desktop key and download it",
         "url": _pl(f"{CONSOLE}/auth/clients/create", project),
         "do": ["Application type: Desktop app → Create.",
                "Press Download JSON. Keep this window open: the Studio spots the file in Downloads by itself."]},
        {"id": "client", "title": "The Studio picks up the file",
         "url": "",
         "do": ["Nothing to do: it is found in Downloads within a few seconds and checked.",
                "Or drop it here, press Choose file…, or paste the two values (Import setup)."]},
        {"id": "api", "title": "Turn on YouTube for your app (one click)",
         "url": yf.enable_apis_url(project),
         "do": ["Check the project name at the top is your new one, then press Enable / Confirm.",
                "This turns on uploading and Analytics together."]},
        {"id": "connect", "title": "Connect",
         "url": "",
         "do": ["Press Connect YouTube: your browser opens.", UNVERIFIED_NOTE,
                "Pick your channel — a Brand Account channel is in the same list — and press Allow. Done; you stay connected."]},
    ]


STEPS: List[Dict[str, Any]] = steps()
ALTERNATIVE: Dict[str, Any] = {
    "title": "Alternative: Personal mode — only if the channel is on your own Google account (not a Brand Account)",
    "steps": [
        {"title": "One page: Desktop app → Continue → Download JSON (then steps 5–7 above)", "url": f"{CONSOLE}/auth/overview/personal"},
    ],
    "note": ("Personal mode skips the “unverified app” screen, but Google lets only the account that made it sign in: a "
             "Brand Account channel gets “This client is restricted to personal use only” (client_user_mismatch). "
             "A Personal app cannot be switched to External later, so the fix is a new project the default way above."),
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
    """Offline check of a client JSON (Google's download, or the bare client_id + client_secret pair): the right kind
    (Desktop app), an id, a secret, Google's endpoints."""
    err: List[str] = []
    warn: List[str] = []
    try:
        d = json.loads(text)
    except ValueError:
        return {"ok": False, "errors": ["this is not a JSON file — download the OAuth client again (Download JSON)"], "warnings": []}
    if not isinstance(d, dict):
        return {"ok": False, "errors": ["unexpected JSON — expected Google's OAuth client file"], "warnings": []}
    d = yt.normalize_client(d)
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
    try:
        text = json.dumps(yt.normalize_client(json.loads(text)))
    except (ValueError, yt.YouTubeError):
        pass                                  # check_client explains a broken file
    chk = check_client(text)
    if not chk["ok"]:
        raise yt.YouTubeError("; ".join(chk["errors"]), code="bad_client")
    res = dict(chk)
    if probe:
        res.update(probe_client(text))
        if res.get("verified") is False:
            raise yt.YouTubeError(res["note"], code="client")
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


def import_values(client_id: str, client_secret: str, probe: bool = True) -> Dict[str, Any]:
    """"Import setup" with the two values pasted from Google's page (Clients → the Desktop client)."""
    cid, sec = (client_id or "").strip(), (client_secret or "").strip()
    if not cid:
        raise yt.YouTubeError("paste the ID (it ends with .apps.googleusercontent.com)", code="bad_client")
    if not cid.endswith(".apps.googleusercontent.com"):
        raise yt.YouTubeError("that ID does not look right — it ends with .apps.googleusercontent.com", code="bad_client")
    if not sec:
        raise yt.YouTubeError("paste the secret too (shown next to the ID on Google's page)", code="bad_client")
    return save_client(json.dumps({"client_id": cid, "client_secret": sec}), probe=probe)


def watch_downloads(since: float, auto_import: bool = True, probe: bool = True,
                    dirs: Optional[List[Path]] = None) -> Dict[str, Any]:
    """The wizard polls this every few seconds: a good ``client_secret*.json`` that landed in Downloads (or on the
    Desktop) after ``since`` is imported at once. A wrong one is reported in one plain line."""
    fresh = [f for f in find_client_files(dirs) if f["mtime"] >= since - 2]
    if not fresh:
        return {"found": None}
    f = fresh[0]
    if not f["ok"]:
        return {"found": f, "imported": False, "error": f["problem"]}
    if not auto_import:
        return {"found": f, "imported": False}
    try:
        res = save_client(Path(f["path"]).read_text(encoding="utf-8"), probe=probe)
    except (OSError, yt.YouTubeError) as e:
        return {"found": f, "imported": False, "error": str(e)}
    return {"found": f, "imported": True, "result": res}


def setup_doc() -> Dict[str, Any]:
    st = yt.connection_status()
    info = yt.client_info()
    from . import youtube_fix as yf
    return {"ok": True, "status": st, "steps": steps(info["project_id"]), "alternative": ALTERNATIVE,
            "found": find_client_files(), "client_saved": bool(info["source"]), "client_source": info["source"],
            "project_id": info["project_id"], "enable_url": yf.enable_apis_url(info["project_id"]),
            "publish_needs": PUBLISH_NEEDS, "google_doc_steps": GOOGLE_DOC_STEPS,
            "now": time.time(), "testing_help": yt.TESTING_MODE_HELP}
