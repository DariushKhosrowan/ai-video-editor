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

Secrets never touch the repo: the OAuth client and token live in ``~/.khordegir/`` (``KHORDEGIR_CONFIG_DIR``).
No Google client library is needed — plain HTTPS (urllib); tests replace :func:`http`.
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import channel as chn
from . import playlists as pls

API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"
AUTH_URI = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URI = "https://oauth2.googleapis.com/token"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"]
TITLE_MAX = 100
DESC_MAX = 5000
TAGS_MAX = 500
THUMB_MAX = 2 * 1024 * 1024
THUMB_SIZE = (1280, 720)
CHUNK = 8 * 1024 * 1024  # multiple of 256 KiB, as the resumable protocol wants


class YouTubeError(RuntimeError):
    pass


# ------------------------------------------------------------------ files outside the repo
def config_dir() -> Path:
    from .prefs_store import config_dir as cd
    return cd()


def secret_file() -> Path:
    return config_dir() / "youtube-client-secret.json"


def token_file() -> Path:
    return config_dir() / "youtube-token.json"


def _write_private(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(path)


# ------------------------------------------------------------------ HTTP (tests replace this)
def http(method: str, url: str, headers: Optional[Dict[str, str]] = None, data: Optional[bytes] = None,
         timeout: float = 300) -> Tuple[int, Dict[str, str], bytes]:
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, e.read() or b""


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
        raise YouTubeError(f"{method} {url.split('?')[0]} → HTTP {st}: {_err(b)}")
    return json.loads(b or b"{}")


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
def _client(path: Optional[str | Path] = None) -> Dict[str, Any]:
    p = Path(path).expanduser() if path else secret_file()
    if not p.is_file():
        raise YouTubeError(f"no OAuth client file at {p} — download client_secret_….json from your Google Cloud project "
                           "(APIs & Services → Credentials → OAuth client ID, type Desktop app) and run "
                           "`python3 -m khordegir youtube login --client-secret <file>` (docs/youtube-publish.md)")
    d = json.loads(p.read_text(encoding="utf-8"))
    c = d.get("installed") or d.get("web") or d
    if not c.get("client_id"):
        raise YouTubeError(f"{p.name} is not an OAuth client file (no client_id)")
    return c


def auth_url(client: Dict[str, Any], redirect: str, state: str, challenge: str) -> str:
    q = {"client_id": client["client_id"], "redirect_uri": redirect, "response_type": "code", "scope": " ".join(SCOPES),
         "access_type": "offline", "prompt": "consent", "state": state, "code_challenge": challenge,
         "code_challenge_method": "S256"}
    return (client.get("auth_uri") or AUTH_URI) + "?" + urllib.parse.urlencode(q)


def exchange_code(client: Dict[str, Any], code: str, redirect: str, verifier: str) -> Dict[str, Any]:
    body = urllib.parse.urlencode({"code": code, "client_id": client["client_id"], "client_secret": client.get("client_secret", ""),
                                   "redirect_uri": redirect, "grant_type": "authorization_code", "code_verifier": verifier}).encode()
    st, _, b = http("POST", client.get("token_uri") or TOKEN_URI, {"Content-Type": "application/x-www-form-urlencoded"}, body)
    if st >= 300:
        raise YouTubeError(f"Google refused the sign-in code: {_err(b)}")
    tok = json.loads(b)
    tok["expires_at"] = time.time() + float(tok.get("expires_in", 3600)) - 60
    return tok


def login(client_secret: Optional[str] = None, open_browser: bool = True, port: int = 0,
          log: Callable[[str], None] = print) -> Dict[str, Any]:
    """Copy the client file into ~/.khordegir (when given), open Google's consent page, catch the redirect on
    127.0.0.1 and store the token. Returns whoami()."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    if client_secret:
        src = Path(client_secret).expanduser()
        client = _client(src)
        secret_file().parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, secret_file())
        try:
            os.chmod(secret_file(), 0o600)
        except OSError:
            pass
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
            msg = ("Signed in — you can close this tab and go back to Khordegir Studio." if ok
                   else "Sign-in did not finish: " + q.get("error", "no code"))
            body = f"<html><body style='font:16px sans-serif;padding:40px'>{msg}</body></html>".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = HTTPServer(("127.0.0.1", port), H)
    redirect = f"http://127.0.0.1:{srv.server_address[1]}"
    url = auth_url(client, redirect, state, challenge)
    log("Open this page to let Khordegir upload to your channel (it opens by itself if it can):\n  " + url)
    if open_browser:
        import webbrowser
        webbrowser.open(url)
    srv.timeout = 300
    t0 = time.time()
    while "code" not in got and "error" not in got and time.time() - t0 < 300:
        srv.handle_request()
    srv.server_close()
    if "code" not in got:
        raise YouTubeError("sign-in did not finish: " + got.get("error", "timed out after 5 minutes"))
    tok = exchange_code(client, got["code"], redirect, verifier)
    _write_private(token_file(), tok)
    return whoami()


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
    return True


def access_token() -> str:
    f = token_file()
    if not f.is_file():
        raise YouTubeError("not signed in to YouTube — run `python3 -m khordegir youtube login` (docs/youtube-publish.md)")
    tok = json.loads(f.read_text(encoding="utf-8"))
    if tok.get("access_token") and float(tok.get("expires_at", 0)) > time.time():
        return tok["access_token"]
    if not tok.get("refresh_token"):
        raise YouTubeError("the YouTube sign-in expired — run `python3 -m khordegir youtube login` again")
    client = _client()
    body = urllib.parse.urlencode({"client_id": client["client_id"], "client_secret": client.get("client_secret", ""),
                                   "refresh_token": tok["refresh_token"], "grant_type": "refresh_token"}).encode()
    st, _, b = http("POST", client.get("token_uri") or TOKEN_URI, {"Content-Type": "application/x-www-form-urlencoded"}, body)
    if st >= 300:
        raise YouTubeError(f"could not refresh the YouTube sign-in ({_err(b)}) — run `python3 -m khordegir youtube login` again "
                           "(an OAuth app in 'Testing' mode gets refresh tokens that expire after 7 days)")
    new = json.loads(b)
    tok.update(new)
    tok["expires_at"] = time.time() + float(new.get("expires_in", 3600)) - 60
    _write_private(f, tok)
    return tok["access_token"]


def whoami() -> Dict[str, Any]:
    j = _jcall("GET", f"{API}/channels?part=snippet&mine=true", access_token())
    items = j.get("items") or []
    if not items:
        raise YouTubeError("this Google account has no YouTube channel")
    s = items[0]["snippet"]
    return {"channel_id": items[0]["id"], "title": s.get("title", ""), "custom_url": s.get("customUrl", "")}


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
    ch = chn.load(r)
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
    vid = Path(video) if video else None
    if vid and not vid.is_absolute():
        vid = (folder / vid) if (folder / vid).is_file() else vid.resolve()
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
        "chapters": chapters, "sources": src,
    }
    for k, v in (overrides or {}).items():
        if k in meta and v is not None:
            if k == "tags" and isinstance(v, str):
                v = [t.strip() for t in v.split(",") if t.strip()]
            if k == "publish_at" and v:
                v = chn.iso(chn.parse_when(str(v)))
                meta["privacy"] = "private"
            meta[k] = v
            meta["sources"][k] = "edited in the Studio"
    meta["checks"] = validate(meta, now=nowv)
    if yt:  # the AI-written block itself: missing keys / pattern problems as hints (the upload fields above are already filled)
        b = validate_block(yt, ch)
        meta["checks"]["warnings"] += [m for m in b["errors"] + b["warnings"] if "missing" not in m or "alternate" in m]
    return meta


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


# ------------------------------------------------------------------ upload
def upload_video(meta: Dict[str, Any], token: str, progress: Optional[Callable[[float], None]] = None) -> Dict[str, Any]:
    path = Path(meta["video"])
    size = path.stat().st_size
    q = urllib.parse.urlencode({"uploadType": "resumable", "part": "snippet,status,paidProductPlacementDetails",
                                "notifySubscribers": "true" if meta.get("notify_subscribers", True) else "false"})
    st, hd, b = http("POST", f"{UPLOAD}/videos?{q}", {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8",
                                                     "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/*"},
                     json.dumps(request_body(meta)).encode("utf-8"))
    if st >= 300 or not hd.get("location"):
        raise YouTubeError(f"YouTube refused the upload: HTTP {st} {_err(b)}")
    loc, sent, tries = hd["location"], 0, 0
    with path.open("rb") as fh:
        while True:
            fh.seek(sent)
            chunk = fh.read(CHUNK)
            end = sent + len(chunk) - 1
            h = {"Authorization": f"Bearer {token}", "Content-Length": str(len(chunk)),
                 "Content-Range": f"bytes {sent}-{end}/{size}" if chunk else f"bytes */{size}"}
            st, hd, b = http("PUT", loc, h, chunk)
            if st in (200, 201):
                if progress:
                    progress(1.0)
                return json.loads(b)
            if st == 308:
                rng = hd.get("range", "")
                sent = int(rng.rsplit("-", 1)[1]) + 1 if rng else 0
                tries = 0
                if progress:
                    progress(sent / size if size else 1.0)
                continue
            if st >= 500 and tries < 5:  # resume: ask the server how much it has
                tries += 1
                time.sleep(min(30, 2 ** tries))
                st2, hd2, _ = http("PUT", loc, {"Authorization": f"Bearer {token}", "Content-Range": f"bytes */{size}",
                                                "Content-Length": "0"}, b"")
                rng = hd2.get("range", "") if st2 == 308 else ""
                sent = int(rng.rsplit("-", 1)[1]) + 1 if rng else 0
                continue
            raise YouTubeError(f"upload failed: HTTP {st} {_err(b)}")


def set_thumbnail(video_id: str, thumb: Path, token: str) -> Dict[str, Any]:
    q = urllib.parse.urlencode({"videoId": video_id, "uploadType": "media"})
    return _jcall("POST", f"{UPLOAD}/thumbnails/set?{q}", token, ctype="image/jpeg", raw=thumb.read_bytes())


def ensure_playlist(slug: str, token: str, root: Path, log: Callable[[str], None] = print) -> str:
    pl = pls.load(slug, root)
    if pl.get("youtube_playlist_id"):
        return pl["youtube_playlist_id"]
    ch = chn.load(root)
    body = {"snippet": {"title": pl["title"][:150], "description": pl["description"][:5000], "tags": pl["tags"],
                        "defaultLanguage": ch.get("language", "en")}, "status": {"privacyStatus": pl.get("privacy") or "public"}}
    j = _jcall("POST", f"{API}/playlists?part=snippet,status", token, body)
    pl["youtube_playlist_id"] = j["id"]
    pls.save(pl, root)
    log(f"created the YouTube playlist '{pl['title']}' ({j['id']})")
    return j["id"]


def add_to_playlist(playlist_id: str, video_id: str, token: str) -> Dict[str, Any]:
    body = {"snippet": {"playlistId": playlist_id, "resourceId": {"kind": "youtube#video", "videoId": video_id}}}
    return _jcall("POST", f"{API}/playlistItems?part=snippet", token, body)


def publish(folder: str | Path, video: Optional[str] = None, when: Optional[str] = None, dry_run: bool = False,
            root: Optional[str | Path] = None, overrides: Optional[Dict[str, Any]] = None,
            log: Callable[[str], None] = print, progress: Optional[Callable[[float], None]] = None) -> Dict[str, Any]:
    folder = Path(folder).resolve()
    r = Path(root) if root else chn.find_root(folder)
    meta = gather(folder, video, when, r, overrides)
    if dry_run:
        return {"ok": not meta["checks"]["errors"], "dry_run": True, "meta": meta}
    if meta["checks"]["errors"]:
        raise YouTubeError("fix these first: " + "; ".join(meta["checks"]["errors"]))
    token = access_token()
    log(f"uploading {Path(meta['video']).name} ({Path(meta['video']).stat().st_size / 1048576:.0f} MB) …")
    v = upload_video(meta, token, progress)
    vid = v["id"]
    url = f"https://youtu.be/{vid}"
    log(f"✓ uploaded: {url} ({v.get('status', {}).get('privacyStatus', meta['privacy'])}"
        + (f", publishes {meta['publish_at']}" if meta["publish_at"] else "") + ")")
    res: Dict[str, Any] = {"ok": True, "video_id": vid, "url": url, "publish_at": meta["publish_at"],
                           "privacy": v.get("status", {}).get("privacyStatus", meta["privacy"]), "meta": meta, "warnings": []}
    if meta["thumbnail"]:
        try:
            th = prepare_thumbnail(meta["thumbnail"], folder / "out" / "youtube-thumbnail.jpg")
            set_thumbnail(vid, th, token)
            log("✓ thumbnail set")
        except (YouTubeError, OSError) as e:  # e.g. channel not verified for custom thumbnails
            res["warnings"].append(f"thumbnail: {e}")
            log(f"⚠ thumbnail not set: {e}")
    if meta["playlist"]:
        try:
            pid = ensure_playlist(meta["playlist"], token, r, log)
            add_to_playlist(pid, vid, token)
            res["playlist_id"] = pid
            log(f"✓ added to playlist {meta['playlist']}")
        except (YouTubeError, OSError, ValueError) as e:
            res["warnings"].append(f"playlist: {e}")
            log(f"⚠ playlist: {e}")
    pls.auto_status(folder, "published", url, r, publish_at=meta["publish_at"], video_id=vid)
    rec = {k: res[k] for k in ("video_id", "url", "publish_at", "privacy")}
    rec["uploaded_at"] = chn.iso(dt.datetime.now(dt.timezone.utc))
    rec["title"] = meta["title"]
    (folder / "youtube-upload.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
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
