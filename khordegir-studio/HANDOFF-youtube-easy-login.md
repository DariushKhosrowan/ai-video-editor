# Handoff — YouTube easy login + Analytics fixes (branch `youtube-easy-login`, 2026-12-21)

Base: master eed973a (PR #33 "Studio YouTube Pro"). Goal from the owner (a newcomer): connecting YouTube must be
one step, not manual. Google refuses sign-in inside embedded web views, so sign-in stays in the system browser;
everything around it is automatic.

## Where the app's Google sign-in setup goes (zero further steps)

**`khordegir-studio/config/google_oauth_client.json`** — git-ignored, packed into the desktop AppImage/deb (it ships
the whole `khordegir-studio` folder). Google's downloaded Desktop-app JSON as is, or
`{"client_id": "…apps.googleusercontent.com", "client_secret": "GOCSPX-…"}` (template:
`config/google_oauth_client.example.json`). Order (first hit wins, `youtube.client_info()`):
`KHORDEGIR_GOOGLE_CLIENT` (path or JSON) / `KHORDEGIR_GOOGLE_CLIENT_ID` + `_SECRET` → imported
(`~/.khordegir/youtube-client-secret.json`) → `khordegir-studio/config/…` → `<repo>/config/…`.
The owning project must be External + **In production** with both YouTube APIs on (the Studio says so with a Fix it if not).

## Done

1. **Bundled / imported setup** — with any source present the Cloud wizard is skipped: Connect → system browser
   (opened by the Studio server, `live_publish.open_system_browser`) → Allow → done. *Import setup* (paste ID + secret
   or choose the file), `khordegir youtube import-client`. Token records its `client_id`; a changed setup asks for one
   Reconnect (`client_changed`).
2. **First-run welcome card** (`#dlgWelcome`): 1 Connect your YouTube channel → 2 channel name + avatar; several
   channels → visual picker (`/live/youtube/channel`); *Use a different channel* = Google's chooser
   (`prompt=select_account consent`). Later = 3 days; Help → Welcome; `KHORDEGIR_NO_WELCOME=1` off.
3. **Smarter fallback wizard** — after the owner's real Brand Account run: **new project → Branding (app name, support
   email, homepage = channel URL, privacy policy link — Google blocks Publish app without them; ready-to-paste policy +
   Google Doc "Publish to the web" steps) → Audience External → Publish app → Desktop key**; Downloads watched
   (`/live/youtube/watch`), links carry `?project=`, one `flows/enableapi` link for both APIs. Personal mode only as the
   alternative (it refuses Brand Accounts and cannot be switched later → fix = new project).
   **Errors** (`youtube_fix.py`): one line + one Fix it — API off (Google's activation URL for that API/project,
   auto re-check), access_denied, client_user_mismatch (→ guided setup in a new project), no channel (→ chooser),
   redirect_uri_mismatch, deleted client, Testing expiry; "Google showed an error page instead?" for errors Google
   never sends back (`/live/youtube/login/report`).
4. **Stay connected** — silent refresh with one quiet retry on network/5xx (never a sign-out); `refresh_token_expires_in`
   → Testing mode detected at connect, warned in the dialog, reminder pill only ≤ 2 days before the end or when
   signed out / no channel; Reconnect = same flow, keeps the picked channel.
5. **CLI** — `youtube connect [--other-account] [--channel] [--no-browser] [--no-wait]`, `youtube import-client
   <file|--id --secret>`, `youtube fix <code>`, `youtube privacy-policy`.
6. **Analytics fixes** (first live run): best posting slot now uses the window's views (was lifetime) and is ranked only
   with 2+ videos per slot and 2+ slots (else muted "Need more data", same as the insight); "Not enough views yet to
   show countries"; playlists counted from their real YouTube items (id, else same-title playlist) + "no videos yet";
   date range on every section (dialog + CLI + retention).

## Tests
`tests/test_youtube_easy_login.py` (20), `tests/test_analytics_window.py` (5), `test_youtube_pro.py` adapted (wizard
steps). Real loopback redirect, Google mocked. conftest isolates `KHORDEGIR_APP_CONFIG_DIR`, clears
`KHORDEGIR_GOOGLE_CLIENT*`, sets `KHORDEGIR_NO_WELCOME`. Headless screenshots checked (welcome, wizard, error helper,
client_user_mismatch, no channel, connected, analytics) — no page errors.

## Notes
- The in-app channel picker shows when `channels.list mine=true` returns several channels (rare outside content
  owners); the usual way to reach a Brand Account is Google's own chooser, which *Use a different channel* opens.
- Real Google calls not exercised here (no credentials); the owner confirmed the External + Publish app path live.
