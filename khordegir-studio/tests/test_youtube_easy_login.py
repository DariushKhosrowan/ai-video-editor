"""YouTube easy login: the app-level sign-in setup (config/google_oauth_client.json, environment, Import setup) that
turns Connect into one button, the first-run welcome card, the fallback wizard (External + Publish app by default,
links set to the project, Downloads watched), plain-language problems with one "Fix it" (API off, access_denied,
client_user_mismatch on Brand Account channels, an account without a channel, redirect_uri_mismatch, Testing-mode
expiry), staying connected, and CLI parity. Google is mocked (``youtube.http``); the loopback redirect is real."""
from __future__ import annotations

import json
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

from khordegir import live_publish as lp
from khordegir import publish_cli
from khordegir import youtube as yt
from khordegir import youtube_fix as yf
from khordegir import youtube_setup as ys
from khordegir.cli import main

DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
CID = "555-brand.apps.googleusercontent.com"
DESKTOP = {"installed": {"client_id": CID, "client_secret": "sec", "project_id": "my-studio-123",
                         "auth_uri": "https://accounts.google.com/o/oauth2/auth", "token_uri": "https://oauth2.googleapis.com/token",
                         "redirect_uris": ["http://localhost"]}}


def _item(cid, title, av="https://yt3.example/a.jpg"):
    return {"id": cid, "snippet": {"title": title, "customUrl": "@" + title.lower().replace(" ", ""),
                                   "thumbnails": {"default": {"url": av}}},
            "statistics": {"subscriberCount": "10"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU" + cid}}}


DISABLED = {"error": {"code": 403, "message": "YouTube Analytics API has not been used in project 4242 before or it is disabled. "
                      "Enable it by visiting https://console.developers.google.com/apis/api/youtubeanalytics.googleapis.com/overview?project=4242 then retry.",
                      "errors": [{"reason": "accessNotConfigured"}],
                      "details": [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": "SERVICE_DISABLED",
                                   "metadata": {"service": "youtubeanalytics.googleapis.com", "consumer": "projects/4242",
                                                "activationUrl": "https://console.developers.google.com/apis/api/youtubeanalytics.googleapis.com/overview?project=4242"}}]}}


class Google:
    """Fake OAuth + Data API + Analytics API. ``channels`` per sign-in (the account picked on Google's page)."""

    def __init__(self, channels=None, data_off=False, analytics_off=False, token_extra=None, refresh=None):
        self.calls = []
        self.channels = [_item("UC1", "Mazda Podcast")] if channels is None else channels
        self.data_off, self.analytics_off = data_off, analytics_off
        self.token_extra = token_extra or {}
        self.refresh = refresh or [(200, {"access_token": "new", "expires_in": 3600})]

    def __call__(self, method, url, headers=None, data=None, timeout=300):
        self.calls.append((method, url, dict(headers or {}), data))
        if url.startswith("https://oauth2.googleapis.com/token"):
            body = urllib.parse.parse_qs((data or b"").decode())
            if body.get("grant_type") == ["authorization_code"]:
                if body.get("code") == ["khordegir-probe"]:
                    return 400, {}, b'{"error": "invalid_grant"}'
                return 200, {}, json.dumps({"access_token": "acc1", "refresh_token": "ref1", "expires_in": 3599,
                                            "scope": " ".join(yt.SCOPES), **self.token_extra}).encode()
            r = self.refresh.pop(0) if len(self.refresh) > 1 else self.refresh[0]
            if isinstance(r, Exception):
                raise r
            return r[0], {}, json.dumps(r[1]).encode()
        if "channels?" in url:
            if self.data_off:
                d = json.loads(json.dumps(DISABLED).replace("youtubeanalytics", "youtube").replace("YouTube Analytics API", "YouTube Data API v3"))
                return 403, {}, json.dumps(d).encode()
            return 200, {}, json.dumps({"items": self.channels}).encode()
        if url.startswith(yt.ANALYTICS):
            if self.analytics_off:
                return 403, {}, json.dumps(DISABLED).encode()
            return 200, {}, b'{"columnHeaders": [], "rows": []}'
        if "revoke" in url:
            return 200, {}, b"{}"
        return 404, {}, b'{"error": {"message": "unexpected"}}'


def _bundle(tmp_path, monkeypatch, content=None):
    d = tmp_path / "appcfg"
    d.mkdir(exist_ok=True)
    (d / yt.APP_CLIENT_NAME).write_text(json.dumps(content or {"client_id": CID, "client_secret": "sec", "project_id": "my-studio-123"}))
    monkeypatch.setenv(yt.ENV_APP_CONFIG, str(d))
    return d / yt.APP_CLIENT_NAME


def _token(**kw):
    tok = {"access_token": "tok", "refresh_token": "r1", "expires_at": 9e12, "scope": " ".join(yt.SCOPES),
           "obtained_at": time.time(), "client_id": CID}
    tok.update(kw)
    yt._write_private(yt.token_file(), tok)


class Browser:
    """Stands in for the system browser: records the page the Studio opened, then plays Google's redirect."""

    def __init__(self, monkeypatch):
        self.urls = []
        monkeypatch.setattr(lp, "open_system_browser", lambda u: self.urls.append(u) or True)

    def q(self):
        for _ in range(200):
            if self.urls:
                break
            time.sleep(0.02)
        return dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.urls[-1]).query))

    def answer(self, **params):
        q = self.q()
        params.setdefault("state", q["state"])
        return DIRECT.open(q["redirect_uri"] + "/?" + urllib.parse.urlencode(params), timeout=5).read().decode()


def _wait_login():
    for _ in range(300):
        s = lp.login_status()
        if not s["running"]:
            return s
        time.sleep(0.02)
    raise AssertionError("login did not finish")


# ------------------------------------------------------------------ where the setup comes from
def test_bundled_client_makes_connect_one_step(tmp_path, monkeypatch):
    assert yt.connection_status()["state"] == "not_set_up" and not yt.has_client()
    _bundle(tmp_path, monkeypatch)
    info = yt.client_info()
    assert info["source"] == "bundled" and info["client"]["client_id"] == CID and info["project_id"] == "my-studio-123"
    st = lp.youtube_status()
    assert st["state"] == "not_connected" and st["client"] and st["client_source"] == "bundled" and "Allow" in st["message"]
    g = Google()
    monkeypatch.setattr(yt, "http", g)
    br = Browser(monkeypatch)
    r = lp.login_start({})
    assert r["opened"] is True and r["url"] == br.urls[0]           # the system browser was opened by the Studio itself
    q = br.q()
    assert q["client_id"] == CID and q["prompt"] == "consent" and q["code_challenge_method"] == "S256"
    assert "Connected" in br.answer(code="CODE1")
    s = _wait_login()
    assert s["done"] and s["status"]["state"] == "connected" and s["status"]["title"] == "Mazda Podcast"
    assert json.loads(yt.token_file().read_text())["client_id"] == CID
    assert not yt.secret_file().exists()                             # nothing copied out of the app's config


def test_client_source_order_env_imported_bundled_and_broken_ones_skipped(tmp_path, monkeypatch):
    _bundle(tmp_path, monkeypatch, {"web": {"client_id": "x.apps.googleusercontent.com"}})   # wrong kind → skipped
    info = yt.client_info()
    assert info["source"] == "" and "Desktop app" in " ".join(info["problems"])
    _bundle(tmp_path, monkeypatch)
    assert yt.client_info()["source"] == "bundled"
    imp = json.loads(json.dumps(DESKTOP))
    imp["installed"]["client_id"] = "777-mine.apps.googleusercontent.com"
    yt._write_private(yt.secret_file(), imp)
    assert yt.client_info()["source"] == "imported" and yt._client()["client_id"].startswith("777")
    f = tmp_path / "env.json"
    f.write_text(json.dumps({"installed": {**DESKTOP["installed"], "client_id": "888-env.apps.googleusercontent.com"}}))
    monkeypatch.setenv(yt.ENV_CLIENT, str(f))
    assert yt.client_info()["source"] == "env" and yt._client()["client_id"].startswith("888")
    monkeypatch.setenv(yt.ENV_CLIENT_ID, "999-id.apps.googleusercontent.com")
    monkeypatch.setenv(yt.ENV_CLIENT_SECRET, "s")
    c = yt._client()
    assert c["client_id"].startswith("999") and c["client_secret"] == "s" and c["token_uri"] == yt.TOKEN_URI


def test_a_changed_setup_asks_for_one_reconnect(tmp_path, monkeypatch):
    _bundle(tmp_path, monkeypatch)
    _token(expires_at=0, client_id="old-client.apps.googleusercontent.com")
    monkeypatch.setattr(yt, "http", Google())
    with pytest.raises(yt.ReconnectNeeded) as e:
        yt.access_token()
    st = yt.connection_status()
    assert e.value.reason == "client_changed" and st["state"] == "needs_reconnect" and st["remind"]
    assert st["problem"]["fix"]["action"] == "reconnect"


# ------------------------------------------------------------------ Import setup + the Downloads watcher
def test_import_setup_values_file_and_route(tmp_path, monkeypatch):
    monkeypatch.setattr(yt, "http", Google())
    with pytest.raises(yt.YouTubeError, match="apps.googleusercontent.com"):
        ys.import_values("nope", "x")
    with pytest.raises(yt.YouTubeError, match="secret"):
        ys.import_values(CID, "")
    r = ys.import_values(CID + " ", " sec ")
    assert r["verified"] is True and yt.client_info()["source"] == "imported"
    saved = json.loads(yt.secret_file().read_text())
    assert saved["installed"]["client_id"] == CID and saved["installed"]["client_secret"] == "sec"

    class App:
        pdir = tmp_path
    bad = lp.post_route(App, "/live/youtube/import", {"client_id": "bad", "client_secret": "x"})
    assert bad["ok"] is False and bad["problem"]["fix"]["action"] == "import"
    ok = lp.post_route(App, "/live/youtube/import", {"text": json.dumps(DESKTOP)})
    assert ok["ok"] and ok["status"]["state"] == "not_connected" and ok["status"]["project_id"] == "my-studio-123"


def test_downloads_watcher_picks_up_the_file_the_moment_it_lands(tmp_path, monkeypatch):
    dl = tmp_path / "Downloads"
    dl.mkdir()
    monkeypatch.setenv("KHORDEGIR_DOWNLOADS", str(dl))
    monkeypatch.setattr(yt, "http", Google())
    old = dl / "client_secret_old.json"
    old.write_text(json.dumps(DESKTOP))
    import os
    os.utime(old, (time.time() - 3600, time.time() - 3600))
    since = time.time()

    class App:
        pdir = tmp_path
    assert lp.get_route(App, "/live/youtube/watch", {"since": str(since)})["found"] is None     # an old file is not "new"
    (dl / "client_secret_web.json").write_text(json.dumps({"web": DESKTOP["installed"]}))
    w = lp.get_route(App, "/live/youtube/watch", {"since": str(since)})
    assert w["imported"] is False and "Desktop app" in w["error"]
    time.sleep(0.02)
    (dl / "client_secret_123.json").write_text(json.dumps(DESKTOP))
    w = lp.get_route(App, "/live/youtube/watch", {"since": str(since)})
    assert w["imported"] and w["status"]["state"] == "not_connected" and yt.client_info()["source"] == "imported"


# ------------------------------------------------------------------ the fallback wizard
def test_wizard_defaults_to_external_published_app_and_fills_in_the_project(monkeypatch):
    doc = ys.setup_doc()
    ids = [s["id"] for s in doc["steps"]]
    assert ids == ["project", "branding", "publish", "key", "client", "api", "connect"]
    urls = {s["id"]: s["url"] for s in doc["steps"]}
    assert urls["project"].endswith("/projectcreate") and "personal" not in json.dumps(urls)
    assert urls["branding"].endswith("/auth/branding")
    assert urls["publish"].endswith("/auth/audience") and urls["key"].endswith("/auth/clients/create")
    text = json.dumps(doc["steps"], ensure_ascii=False)
    assert "External" in text and "Publish app" in text and "Brand Account" in text
    # told upfront: Publish app needs four Branding fields; channel URL as homepage; privacy policy via a Google Doc
    for w in ("app name", "support email", "homepage", "privacy policy"):
        assert w in doc["publish_needs"], w
    assert "youtube.com/@" in doc["publish_needs"] and "youtube.com/@" in text
    assert "docs.new" in " ".join(doc["google_doc_steps"]) and "Publish to the web" in " ".join(doc["google_doc_steps"])
    assert "hasn't verified this app" in text and "Advanced" in text and "Continue" in text
    assert "personal" in doc["alternative"]["steps"][0]["url"] and "client_user_mismatch" in doc["alternative"]["note"]
    assert "new project" in doc["alternative"]["note"]
    assert "Brand Account" in doc["alternative"]["title"]
    monkeypatch.setattr(yt, "http", Google())
    ys.save_client(json.dumps(DESKTOP))
    doc = ys.setup_doc()
    urls = {s["id"]: s["url"] for s in doc["steps"]}
    assert all(u.endswith("project=my-studio-123") for k, u in urls.items() if u and k != "project")
    assert "flows/enableapi?apiid=youtube.googleapis.com,youtubeanalytics.googleapis.com&project=my-studio-123" in urls["api"]
    assert doc["client_source"] == "imported" and doc["enable_url"] == urls["api"]


# ------------------------------------------------------------------ Brand Account channels (the reported bug)
def test_account_without_channel_offers_the_account_and_brand_account_chooser(tmp_path, monkeypatch):
    """Signing in with the personal account of a Brand Account channel: no channel → offer Google's chooser at once."""
    _bundle(tmp_path, monkeypatch)
    g = Google(channels=[])
    monkeypatch.setattr(yt, "http", g)
    br = Browser(monkeypatch)
    lp.login_start({})
    assert br.q()["prompt"] == "consent"
    br.answer(code="CODE1")
    s = _wait_login()
    p = s["problem"]
    assert s["error"] and p["code"] == "no_channel" and p["fix"]["action"] == "reconnect_other"
    assert "Brand Account" in p["fix"]["label"] and "Brand Account" in p["message"]
    st = yt.connection_status()
    assert st["state"] == "needs_channel" and st["remind"] and st["problem"]["code"] == "no_channel"   # same offer in the dialog
    # "Choose a different account / Brand Account": Google's chooser is shown again, and the brand channel connects
    g.channels = [_item("UCbrand", "Brand Channel")]
    lp.login_start({"other_account": True})
    q = br.q()
    assert q["prompt"] == "select_account consent"
    br.answer(code="CODE1")
    s = _wait_login()
    assert s["done"] and s["status"]["title"] == "Brand Channel" and s["status"]["state"] == "connected"
    assert "prompt=select_account+consent" in yt.auth_url(yt._client(), "http://127.0.0.1:1", "s", "c", select_account=True)


def test_client_user_mismatch_gets_a_guided_one_click_fix(tmp_path, monkeypatch):
    """Picking the Brand Account with a Personal-mode app: “restricted to personal use only … client_user_mismatch”."""
    _bundle(tmp_path, monkeypatch)
    monkeypatch.setattr(yt, "http", Google())
    br = Browser(monkeypatch)
    # (a) Google sends the error back to the Studio
    lp.login_start({})
    page = br.answer(error="client_user_mismatch")
    assert "personal use only" in page and "External" in page
    s = _wait_login()
    p = s["problem"]
    # a Personal app can't be switched to External: the fix is the guided setup again, in a NEW project
    assert p["code"] == "client_user_mismatch" and p["fix"]["action"] == "setup"
    assert p["fix"]["url"] == "https://console.cloud.google.com/projectcreate" and "can't be changed" in p["message"]
    steps = " ".join(p["fix"]["steps"])
    for w in ("new Google Cloud project", "Branding", "homepage", "privacy policy", "External", "Publish app", "Brand Account", "Advanced"):
        assert w in steps, w
    # (b) Google shows it on its own page and never comes back: one click names it, the pending sign-in stops
    lp.login_start({})
    br.q()

    class App:
        pdir = tmp_path
    r = lp.post_route(App, "/live/youtube/login/report", {"code": "client_user_mismatch"})
    assert r["problem"]["code"] == "client_user_mismatch" and r["problem"]["fix"]["action"] == "setup"
    s = _wait_login()
    assert s["code"] == "cancelled"
    with pytest.raises(ValueError):
        lp.post_route(App, "/live/youtube/login/report", {"code": "evil"})
    # the new project's file lands in Downloads → taken by the watcher (replacing the Personal one) → connect with the chooser
    dl = tmp_path / "Downloads"
    dl.mkdir()
    monkeypatch.setenv("KHORDEGIR_DOWNLOADS", str(dl))
    since = time.time()
    newc = {"installed": {**DESKTOP["installed"], "client_id": "666-new.apps.googleusercontent.com", "project_id": "brand-ok"}}
    (dl / "client_secret_666.json").write_text(json.dumps(newc))
    w = lp.get_route(App, "/live/youtube/watch", {"since": str(since)})
    assert w["imported"] and yt.client_info()["project_id"] == "brand-ok"
    lp.login_start({"other_account": True})
    assert br.q()["prompt"].startswith("select_account")
    br.answer(code="CODE1")
    assert _wait_login()["done"]


# ------------------------------------------------------------------ other errors → one line + Fix it
def test_api_switched_off_points_at_that_exact_api_and_clears_by_itself(tmp_path, monkeypatch):
    _bundle(tmp_path, monkeypatch)
    _token()
    g = Google(data_off=True)
    monkeypatch.setattr(yt, "http", g)
    with pytest.raises(yt.ApiDisabled) as e:
        yt.whoami(refresh=True)
    assert e.value.info["api"] == "youtube.googleapis.com" and e.value.info["project"] == "4242"
    st = yt.connection_status(verify=True)
    p = st["problem"]
    assert p["code"] == "api_disabled" and p["fix"]["action"] == "open" and "Data API" in p["message"]
    assert p["fix"]["url"] == "https://console.developers.google.com/apis/api/youtube.googleapis.com/overview?project=4242"
    g.data_off, g.analytics_off = False, True                       # uploads on, Analytics still off
    st = yt.connection_status(verify=True)
    assert st["state"] == "connected" and st["problem"]["code"] == "api_disabled" and "youtubeanalytics" in st["problem"]["fix"]["url"]
    assert not st["remind"]
    g.analytics_off = False                                           # turned on → the problem goes away by itself
    st = yt.connection_status(verify=True)
    assert "problem" not in st and yt.connection_status().get("problem") is None


def test_every_known_error_has_a_plain_line_and_a_single_fix():
    for code in ("api_disabled", "access_denied", "not_test_user", "testing_expired", "testing_expiry_soon", "client_user_mismatch",
                 "no_channel", "redirect_uri_mismatch", "client", "client_changed", "revoked", "timeout", "offline", "quota",
                 "invalid_client", "admin_policy_enforced"):
        d = yf.diagnose(code, project="p1", days_left=2)
        assert d["title"] and d["message"] and d["fix"]["label"] and d["fix"]["action"] in ("open", "reconnect", "reconnect_other", "import", "retry", "setup")
        assert not any(w in (d["title"] + d["message"]).lower() for w in ("oauth", "scope", "token")), code
        if d["fix"]["action"] in ("open", "setup"):
            assert d["fix"]["url"].startswith("https://console.")
    assert yf.diagnose("access_denied", "p1")["fix"]["url"].endswith("/auth/audience?project=p1")
    assert yf.diagnose("redirect_uri_mismatch", "p1")["fix"]["url"].endswith("/auth/clients/create?project=p1")
    assert yf.from_error("Error 400: redirect_uri_mismatch")["code"] == "redirect_uri_mismatch"
    assert yf.from_error("quotaExceeded")["code"] == "quota"
    assert yf.diagnose("something-new")["code"] == "other"


def test_access_denied_and_redirect_uri_mismatch_from_the_redirect(tmp_path, monkeypatch):
    _bundle(tmp_path, monkeypatch)
    monkeypatch.setattr(yt, "http", Google())
    br = Browser(monkeypatch)
    lp.login_start({})
    br.answer(error="access_denied")
    p = _wait_login()["problem"]
    assert p["code"] == "access_denied" and p["fix"]["url"].endswith("auth/audience?project=my-studio-123") and p["fix"]["then"] == "reconnect"
    lp.login_start({})
    br.answer(error="redirect_uri_mismatch")
    assert _wait_login()["problem"]["code"] == "redirect_uri_mismatch"


# ------------------------------------------------------------------ stay connected
def test_time_limited_sign_in_warns_ahead_and_reminds_only_near_the_end(tmp_path, monkeypatch):
    _bundle(tmp_path, monkeypatch)
    monkeypatch.setattr(yt, "http", Google(token_extra={"refresh_token_expires_in": 604799}))
    br = Browser(monkeypatch)
    lp.login_start({})
    br.answer(code="CODE1")
    s = _wait_login()
    st = s["status"]
    assert st["state"] == "connected" and st["expiry"]["testing_mode"] and 6.9 <= st["expiry"]["days_left"] <= 7
    assert st["problem"]["code"] == "testing_expiry_soon" and st["remind"] is False    # told in the dialog, no nagging yet
    assert "Publish app" in st["problem"]["message"] and st["problem"]["fix"]["url"].endswith("auth/audience?project=my-studio-123")
    _token(refresh_expires_at=time.time() + 30 * 3600, time_limited=True)
    st = yt.connection_status()
    assert st["remind"] is True and st["problem"]["title"].startswith("Your connection ends")
    # the end passed: Google refuses → the Testing story, even when "obtained_at" is unknown
    _token(expires_at=0, refresh_expires_at=time.time() - 10, obtained_at=None)
    monkeypatch.setattr(yt, "http", Google(refresh=[(400, {"error": "invalid_grant"})]))
    with pytest.raises(yt.ReconnectNeeded) as e:
        yt.access_token()
    st = yt.connection_status()
    assert e.value.reason == "testing_expired" and st["problem"]["code"] == "testing_expired" and st["remind"]
    # a published app's sign-in carries no end: no warning at all
    _token()
    monkeypatch.setattr(yt, "http", Google())
    st = yt.connection_status()
    assert "expiry" not in st and "problem" not in st and not st["remind"]


def test_silent_refresh_survives_a_network_blip_and_google_busy(tmp_path, monkeypatch):
    _bundle(tmp_path, monkeypatch)
    monkeypatch.setattr(yt, "RETRY_PAUSE", 0)
    _token(expires_at=0)
    monkeypatch.setattr(yt, "http", Google(refresh=[OSError("down"), (200, {"access_token": "after-blip", "expires_in": 3600})]))
    assert yt.access_token() == "after-blip"
    _token(expires_at=0)
    monkeypatch.setattr(yt, "http", Google(refresh=[(503, {"error": "backendError"}), (200, {"access_token": "after-503", "expires_in": 3600})]))
    assert yt.access_token() == "after-503"
    _token(expires_at=0)
    monkeypatch.setattr(yt, "http", Google(refresh=[OSError("down")]))
    with pytest.raises(yt.YouTubeError) as e:
        yt.access_token()
    assert e.value.code == "offline" and not isinstance(e.value, yt.ReconnectNeeded)
    assert not json.loads(yt.token_file().read_text()).get("revoked")


def test_several_channels_are_picked_visually_and_the_pick_survives_a_reconnect(tmp_path, monkeypatch):
    _bundle(tmp_path, monkeypatch)
    monkeypatch.setattr(yt, "http", Google(channels=[_item("UCa", "Alpha"), _item("UCb", "Beta", "https://yt3.example/b.jpg")]))
    br = Browser(monkeypatch)
    lp.login_start({})
    br.answer(code="CODE1")
    st = _wait_login()["status"]
    assert st["needs_pick"] and [c["title"] for c in st["channels"]] == ["Alpha", "Beta"] and st["channels"][1]["avatar"].endswith("b.jpg")

    class App:
        pdir = tmp_path
    r = lp.post_route(App, "/live/youtube/channel", {"channel_id": "UCb"})
    assert r["status"]["title"] == "Beta" and not r["status"]["needs_pick"]
    with pytest.raises(yt.YouTubeError):
        yt.select_channel("UCnope")
    lp.login_start({})
    br.answer(code="CODE1")
    assert _wait_login()["status"]["title"] == "Beta"


# ------------------------------------------------------------------ first-run welcome card
def test_welcome_card_first_run_later_and_connected(tmp_path, monkeypatch):
    monkeypatch.delenv("KHORDEGIR_NO_WELCOME", raising=False)

    class App:
        pdir = tmp_path
    st = lp.get_route(App, "/live/youtube", {})
    assert st["onboarding"] == {"show": True, "step": 1, "first_run": True}
    lp.post_route(App, "/live/youtube/onboarding", {"action": "later"})
    assert lp.get_route(App, "/live/youtube", {})["onboarding"]["show"] is False
    f = yt.config_dir() / "youtube-onboarding.json"
    f.write_text(json.dumps({"later_at": time.time() - 4 * 86400}))
    assert lp.get_route(App, "/live/youtube", {})["onboarding"]["show"] is True     # snoozed for 3 days only
    _bundle(tmp_path, monkeypatch)
    _token()
    monkeypatch.setattr(yt, "http", Google())
    assert lp.get_route(App, "/live/youtube", {})["onboarding"]["show"] is False    # connected → never at start
    monkeypatch.setenv("KHORDEGIR_NO_WELCOME", "1")
    yt.token_file().unlink()
    assert lp.get_route(App, "/live/youtube", {})["onboarding"]["show"] is False
    with pytest.raises(ValueError):
        lp.post_route(App, "/live/youtube/onboarding", {"action": "x"})


# ------------------------------------------------------------------ CLI parity
def test_cli_import_client_and_fix(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(yt, "http", Google())
    f = tmp_path / "client_secret_x.json"
    f.write_text(json.dumps(DESKTOP))
    assert main(["youtube", "import-client", str(f)]) == 0 and yt.client_info()["source"] == "imported"
    assert main(["youtube", "import-client", "--id", "999-z.apps.googleusercontent.com", "--secret", "q"]) == 0
    assert yt._client()["client_id"].startswith("999")
    assert main(["youtube", "import-client", "--id", "nope", "--secret", "q"]) == 1
    assert main(["youtube", "fix", "client_user_mismatch"]) == 0
    out = capsys.readouterr().out
    assert "youtube connect" in out and "projectcreate" in out and "Publish app" in out and "import-client" in out and "Branding" in out


def test_cli_connect_one_step_with_a_bundled_setup(tmp_path, monkeypatch, capsys):
    _bundle(tmp_path, monkeypatch)
    seen = {}

    def fake_login(**kw):
        seen.update(kw)
        _token()
        yt._write_private(yt.channel_cache_file(), {"channel_id": "UC1", "title": "Mazda Podcast"})
        return {"channel_id": "UC1", "title": "Mazda Podcast"}
    monkeypatch.setattr(yt, "login", fake_login)
    monkeypatch.setattr(yt, "http", Google())
    assert main(["youtube", "connect", "--no-browser"]) == 0
    out = capsys.readouterr().out
    assert "✓ connected: 'Mazda Podcast'" in out and "Make your app" not in out and seen["open_browser"] is False


def test_cli_connect_no_channel_and_mismatch_explained(tmp_path, monkeypatch, capsys):
    _bundle(tmp_path, monkeypatch)
    calls = []

    def fake_login(**kw):
        calls.append(kw)
        if not kw.get("select_account"):
            raise yt.YouTubeError("this Google account has no YouTube channel", code="no_channel")
        raise yt.YouTubeError("sign-in did not finish", code="client_user_mismatch")
    monkeypatch.setattr(yt, "login", fake_login)
    monkeypatch.setattr(publish_cli, "_ask", lambda q, default=True: True)        # "Choose a different account?" → yes
    assert main(["youtube", "connect", "--no-browser"]) == 1
    out = capsys.readouterr().out
    assert [c["select_account"] for c in calls] == [False, True]
    assert "Brand Account" in out and "personal use only" in out and "projectcreate" in out and "new Google Cloud project" in out


def test_cli_connect_without_setup_watches_downloads(tmp_path, monkeypatch, capsys):
    dl = tmp_path / "Downloads"
    dl.mkdir()
    monkeypatch.setenv("KHORDEGIR_DOWNLOADS", str(dl))
    monkeypatch.setattr(yt, "http", Google())
    assert main(["youtube", "connect", "--no-wait"]) == 1
    assert "Publish app" in capsys.readouterr().out
    monkeypatch.setattr(publish_cli, "WATCH_EVERY", 0.05)
    threading.Timer(0.3, lambda: (dl / "client_secret_new.json").write_text(json.dumps(DESKTOP))).start()
    monkeypatch.setattr(yt, "login", lambda **kw: {"channel_id": "UC1", "title": "Mazda Podcast"})
    monkeypatch.setattr(yt, "check_services", lambda: None)
    assert main(["youtube", "connect", "--no-browser", "--wait", "20"]) == 0
    out = capsys.readouterr().out
    assert "found client_secret_new.json" in out and "flows/enableapi" in out and "project=my-studio-123" in out and "✓ connected" in out


def test_privacy_policy_ready_to_paste(tmp_path, monkeypatch, capsys):
    t = ys.privacy_policy(app="My Studio", channel="Mazda Podcast", email="me@example.com")
    assert "Mazda Podcast" in t and "me@example.com" in t and "myaccount.google.com/permissions" in t
    assert "YouTube API Services" in t and "youtube.com/t/terms" in t and "policies.google.com/privacy" in t
    assert "[your email]" in ys.privacy_policy()

    class App:
        pdir = tmp_path
    r = lp.get_route(App, "/live/youtube/privacy-policy", {"channel": "Mazda Podcast", "email": "a@b.c"})
    assert r["ok"] and "Mazda Podcast" in r["text"] and "a@b.c" in r["text"] and len(r["steps"]) == 3
    assert main(["youtube", "privacy-policy", "--channel", "Mazda Podcast"]) == 0
    out = capsys.readouterr().out
    assert "Privacy Policy" in out and "Publish to the web" in out
