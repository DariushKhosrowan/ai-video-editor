"""Every way connecting YouTube can go wrong → one plain sentence and one "Fix it" action.

``diagnose(code, project=…)`` returns ``{"code", "title", "message", "fix": {"label", "action", "url"}}``. ``action``:

* ``open``            open ``url`` in the system browser (a Google Cloud page already set to the right project), then
                      the Studio re-checks by itself every few seconds;
* ``reconnect``       run the same one-button sign-in again;
* ``reconnect_other`` the same sign-in, but Google shows its account / channel chooser (wrong account, Brand Account);
* ``import``          add a fresh sign-in setup (paste the two values or choose the downloaded file);
* ``setup``           show the guided setup again from step 1 (a new project; the new file is taken from Downloads);
* ``retry``           try the same thing again (network, Google busy).

The copy is for a newcomer: no "OAuth", "scope", "client", "token". ``from_error`` maps a raised
:class:`youtube.YouTubeError` (its ``code`` / ``info``) or a bare error text onto the same table.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

CONSOLE = "https://console.cloud.google.com"


def console(path: str, project: str = "") -> str:
    """A Google Cloud console link opened on the right project (``?project=`` / ``&project=``)."""
    url = f"{CONSOLE}/{path.lstrip('/')}"
    if project:
        url += ("&" if "?" in url else "?") + "project=" + project
    return url


def enable_apis_url(project: str = "", apis: str = "youtube.googleapis.com,youtubeanalytics.googleapis.com") -> str:
    """One page that turns on both YouTube APIs in that project (Google's enable-API flow)."""
    return console(f"flows/enableapi?apiid={apis}", project)


def _table(project: str, info: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    days = info.get("days_left")
    when = (f"in {days:g} day" + ("" if days == 1 else "s")) if isinstance(days, (int, float)) and days >= 1 else "soon"
    api_name = info.get("name") or "A YouTube service"
    return {
        "api_disabled": {
            "title": "One YouTube switch is off",
            "message": f"{api_name} is switched off in your Google Cloud project. Turn it on once — the Studio notices by itself.",
            "fix": {"label": "Turn it on", "action": "open",
                    "url": info.get("fix_url") or enable_apis_url(info.get("api_project") or project)}},
        "access_denied": {
            "title": "Google said no",
            "message": "Your Google Cloud app only lets listed testers in. Make it open to you (press “Publish app”), then connect again.",
            "fix": {"label": "Fix it", "action": "open", "url": console("auth/audience", project), "then": "reconnect"}},
        "not_test_user": {
            "title": "This account isn't on the list",
            "message": "Your Google Cloud app is in Testing and this Google account isn't a tester. Press “Publish app” (or add yourself as a tester), then connect again.",
            "fix": {"label": "Fix it", "action": "open", "url": console("auth/audience", project), "then": "reconnect"}},
        "testing_expired": {
            "title": "Google signed you out after 7 days",
            "message": "Your Google Cloud app is still in Testing, which Google ends every 7 days. Press “Publish app” once, then reconnect — it won't happen again.",
            "fix": {"label": "Fix it", "action": "open", "url": console("auth/audience", project), "then": "reconnect"}},
        "testing_expiry_soon": {
            "title": f"Your connection ends {when}",
            "message": f"Google will end this connection {when} because your Google Cloud app is in Testing. Press “Publish app” once and reconnect, and it never expires.",
            "fix": {"label": "Fix it now", "action": "open", "url": console("auth/audience", project), "then": "reconnect"}},
        "client_user_mismatch": {
            "title": "Your app is set to “personal use only”",
            "message": "Google refused your Brand Account channel because the app was made in Personal mode, which can't be changed later. Make a new project the guided way (about 5 minutes); the Studio takes the new file by itself.",
            "fix": {"label": "Fix it", "action": "setup", "url": console("projectcreate"), "then": "import",
                    "steps": ["Make a new Google Cloud project (a Personal app can't be switched to External).",
                              "Branding: app name, support email, homepage (your channel's address) and a privacy policy link — the Studio gives you the text.",
                              "Audience: External → “Publish app” (In production).",
                              "Clients: Desktop app → Download JSON — the Studio picks it up, then turn on YouTube and Reconnect with your Brand Account.",
                              "Google may say “Google hasn't verified this app”: press Advanced → Go to your app → Continue."]}},
        "no_channel": {
            "title": "No channel on this account",
            "message": "That Google account has no YouTube channel of its own — your channel is probably a Brand Account. Choose it in Google's list.",
            "fix": {"label": "Choose a different account / Brand Account", "action": "reconnect_other"}},
        "redirect_uri_mismatch": {
            "title": "The setup file is the wrong kind",
            "message": "Google needs a “Desktop app” setup for this. Make one (one page), download it, and the Studio picks it up.",
            "fix": {"label": "Fix it", "action": "open", "url": console("auth/clients/create", project), "then": "import"}},
        "client": {
            "title": "The setup file stopped working",
            "message": "Google no longer knows this app setup (it was deleted or changed). Add a fresh one.",
            "fix": {"label": "Add a new one", "action": "import"}},
        "client_changed": {
            "title": "One more Allow needed",
            "message": "The app's setup changed since you connected. Press Reconnect and Allow — a few seconds.",
            "fix": {"label": "Reconnect", "action": "reconnect"}},
        "revoked": {
            "title": "You were signed out",
            "message": "Google ended this connection (removed in your Google account, or expired). Reconnect — a few seconds.",
            "fix": {"label": "Reconnect", "action": "reconnect"}},
        "org_internal": {
            "title": "Only for one organisation",
            "message": "Your Google Cloud app is set to “Internal”, so only one company's accounts can use it. Set it to External.",
            "fix": {"label": "Fix it", "action": "open", "url": console("auth/audience", project), "then": "reconnect"}},
        "admin_policy_enforced": {
            "title": "Blocked by your administrator",
            "message": "Your organisation's Google administrator blocks this. Ask them to allow it, or connect a personal Google account.",
            "fix": {"label": "Use a different account", "action": "reconnect_other"}},
        "timeout": {
            "title": "Sign-in wasn't finished",
            "message": "Google's page was not completed in time. Start again — your browser opens to the same page.",
            "fix": {"label": "Try again", "action": "reconnect"}},
        "cancelled": {
            "title": "Sign-in cancelled",
            "message": "Nothing was changed. Connect whenever you like.",
            "fix": {"label": "Connect", "action": "reconnect"}},
        "offline": {
            "title": "No internet",
            "message": "Google could not be reached. You're still connected — it works again once the internet is back.",
            "fix": {"label": "Try again", "action": "retry"}},
        "quota": {
            "title": "YouTube's daily limit reached",
            "message": "Your project used today's YouTube allowance. It resets at midnight Pacific time; nothing is lost.",
            "fix": {"label": "Try again later", "action": "retry"}},
        "not_set_up": {
            "title": "Not set up yet",
            "message": "Connect your YouTube channel once — a short guided setup the first time.",
            "fix": {"label": "Set up", "action": "import"}},
        "bad_client": {
            "title": "That file isn't the right one",
            "message": "Use the file Google gives you after creating a “Desktop app” (it starts with client_secret).",
            "fix": {"label": "Choose another file", "action": "import"}},
    }


ALIASES = {"invalid_client": "client", "unauthorized_client": "client", "deleted_client": "client",
           "invalid_grant": "revoked", "exchange_failed": "revoked", "quotaExceeded": "quota"}


def diagnose(code: str, project: str = "", **info: Any) -> Dict[str, Any]:
    code = ALIASES.get(code, code)
    t = _table(project, info)
    row = t.get(code) or {"title": "Something went wrong", "message": str(info.get("detail") or "YouTube did not answer as expected."),
                          "fix": {"label": "Try again", "action": "retry"}}
    out = {"code": code if code in t else "other", **row}
    out["fix"] = dict(out["fix"])
    if info.get("detail") and code in t:
        out["detail"] = str(info["detail"])
    return out


_TEXT = [
    (r"accessNotConfigured|SERVICE_DISABLED|has not been used in project|is disabled", "api_disabled"),
    (r"not completed the Google verification|test user|access_denied", "access_denied"),
    (r"client_user_mismatch", "client_user_mismatch"),
    (r"redirect_uri_mismatch", "redirect_uri_mismatch"),
    (r"invalid_client|deleted_client|unauthorized_client", "client"),
    (r"quotaExceeded|dailyLimitExceeded", "quota"),
    (r"no YouTube channel|youtubeSignupRequired", "no_channel"),
    (r"timed out after", "timeout"),
]


def from_error(err: Any, project: str = "") -> Dict[str, Any]:
    """A raised YouTubeError (``code`` + ``info``) or an error text → :func:`diagnose`."""
    code: Optional[str] = getattr(err, "code", "") or None
    info: Dict[str, Any] = dict(getattr(err, "info", {}) or {})
    text = str(err)
    if not code:
        for rx, c in _TEXT:
            if re.search(rx, text):
                code = c
                break
    if code == "api_disabled" and not info.get("fix_url"):
        m = re.search(r"https://console\.(?:developers|cloud)\.google\.com/apis/api/([\w.-]+)/overview\?project=([\w-]+)", text)
        if m:
            info.update(api=m.group(1), project=m.group(2), fix_url=m.group(0))
    info["api_project"] = info.pop("project", "")
    return diagnose(code or "other", project=project, detail=text, **{k: v for k, v in info.items() if k != "detail"})
