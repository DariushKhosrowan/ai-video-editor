# Handoff — YouTube Pro (connect, one-click publish, analytics), exports list, one-click update (branch `studio-youtube-pro`, 2026-12-21)

> **Superseded in part (2026-12-21, `HANDOFF-youtube-easy-login.md`):** Personal mode is no longer recommended — it refuses Brand Account channels (`client_user_mismatch`) and cannot be switched later. The wizard now defaults to a new project → Branding → External → Publish app.

Base: master 853a8f9 (playlists PR #32). Goal from the owner: "everything related to the YouTube channel automatic,
login must be so easy, like a really advanced studio that even shows the analytics of the channel".

## What the owner does once

Studio → **Channel → Connect YouTube…** and follow the 5 steps on screen (≈ 3 minutes):
1. <https://console.cloud.google.com/auth/overview/personal> → Desktop app → Continue → **Download JSON**;
2. enable **YouTube Data API v3**; 3. enable **YouTube Analytics API** (both links are in the dialog);
4. drop the JSON on the dialog (or *Find it in Downloads*); 5. **Connect YouTube** → pick the channel → Allow.
If the channel is a Brand Account and Personal mode refuses it (`client_user_mismatch`), use the dialog's
"Alternative": External app, **Publish app** (In production), Desktop client. Details: `docs/youtube-publish.md` §1.

## Done

### A. Effortless login — `khordegir/youtube.py` (auth part), `youtube_setup.py`, `live_publish.py`
- Connect button (Studio) / `youtube login` (CLI): loopback + PKCE, `include_granted_scopes`, the Studio opens Google's
  page in a new tab and polls; consent errors (`access_denied`, `client_user_mismatch`, `org_internal`,
  `admin_policy_enforced`) explained in plain words on the redirect page and in the dialog.
- Token + client in `~/.khordegir/` (mode 600), channel name / avatar / uploads playlist cached in
  `youtube-channel.json`. `youtube.api()` refreshes silently and retries once on 401; the upload refreshes per request.
- A refused refresh: `invalid_grant` ≈ 7 days after consent → "Testing mode" explanation + the one fix (Publish app);
  other `invalid_grant` → plain reconnect; `invalid_client` → add a fresh client file. The token is marked revoked so the
  status shows **Needs reconnect**; transient errors never do.
- Scopes: `youtube.upload`, `youtube`, `yt-analytics.readonly` **and `youtube.force-ssl`** — added because
  `captions.insert` accepts only force-ssl / youtubepartner (verified on Google's reference page). Older tokens: status
  *connected* + "Reconnect once to turn on Analytics, captions" (uploads keep working).
- Guided setup wizard with direct console links; client JSON by drop / file picker / auto-detected
  `client_secret*.json` in ~/Downloads + Desktop (`KHORDEGIR_DOWNLOADS`); checked offline (Desktop vs Web vs service
  account, ids, Google endpoints) and online (dummy code → `invalid_grant` = client OK, `invalid_client` = deleted).
  Changing the client clears the old token.
- Status everywhere: menu-bar chip (avatar + name), Channel menu dot, Publish dialog, Analytics, `youtube status`.
- Policy verified on Google's pages 2026-12-21: Testing = 7-day expiry; **Personal mode** = no verification, no 7-day
  expiry, no warning screen (support.google.com/cloud/answer/15549945 and /15544987); In production = no expiry,
  unverified warning + 100-user cap. The docs recommend Personal mode, In production as the alternative.

### B. Smarter uploader — `youtube.py` (publish), `youtube_timing.py`, `youtube_preflight.py`
- Chapters re-timed from the final video: ASR (faster-whisper, optional, not installed here) → the take's
  `.beats.json` → acoustic (ffmpeg silencedetect, words spread over voiced time, snapped to speech onsets) → video.yaml
  durations. YouTube rules enforced; description chapter lines replaced; result bound to the file's content hash.
- Captions SRT/VTT from the script aligned to the narration, uploaded with `captions.insert` (400 units).
- Pre-flight on the actual file: pass/warn/fail list (duration ≤ 15:00, resolution/codec/fps, audio, loudness LUFS +
  true peak, no sleep words in narration/captions, title pattern, description ≤ 5000 B, tags ≤ 500, thumbnail < 2 MB,
  chapters). Cached per file. A fail blocks Publish.
- Resumable upload session persisted in `~/.khordegir/uploads/` before the first byte; resumes after a crash/restart.
- Duplicate guard (local `youtube-upload.json` complete, or same title on the channel) unless `--force` / *Upload again*.
- Slot collision against videos scheduled on the channel → next free slot (logged + warning).
- Processing poll (status + processingDetails): rejected / failed / deleted explained; "still processing" noted.
- The whole pipeline is a `steps.py` job (PRINCIPLES #24): pressing Publish again resumes from the failed step and
  never re-uploads. Studio: file picker, pre-flight list, Re-time button, one-click **Publish** with a step view.

### C. Analytics — `youtube_analytics.py`, Channel → Analytics…, `youtube stats`
Totals 7/28/90 days with trend vs the previous period, per-video table, retention curves (click a row), traffic
sources, top countries, per-playlist (local playlist ids summed), best slot / weekday, plain-language insights
("Viewers drop at 2:10 in …"). Cache 3 h, stale cache + reason on quota/network errors, last updated + Refresh.
**Skipped:** impressions / CTR — not exposed by the Analytics API (metrics page checked); said in the UI and docs.

### D. Exports list — `exports.py`, Channel → Exports of this video…, 🎞 in Playlists, Publish file picker
Registry `videos/<slug>/.khordegir-exports.json` (git-ignored) filled by `finish` (with settings) and by a disk scan;
deleted files dropped; newest full export pre-selected in Publish; pre-flight runs on the chosen file; the Studio only
accepts a listed export as the upload file (no arbitrary paths).

### E. One-click update — `selfupdate.py`, Help → Update… + badge, desktop App → Update…, `khordegir update`
Stash → fetch → fast-forward only → reinstall only what changed (npm root / desktop, `khordegir setup`, build check) →
rollback (`git reset --keep`) on failure → stash back (a clash keeps it in the stash) → restart (desktop relaunch via
`khordegirDesktop.restartApp`, browser: server re-exec + page reload) → "what changed" once. `--check`, `--rollback`.
`docs/self-update.md`.

### Security
The YouTube / analytics / publish / exports / update routes answer only loopback clients and refuse cross-site
`Origin`s (the server listens on 0.0.0.0 for the phone prompter).

## Tests
`tests/test_youtube_pro.py` (18), `tests/test_selfupdate.py` (8, real git repos), `desktop/test/update.test.js` (2);
`tests/test_playlists_publish.py` adapted (fake Google answers the new calls; `preflight=False` / `--no-preflight`
where its stand-in MP4 is not decodable). Screenshots of the new views were checked in headless Chromium (no page
errors).

Full run on this branch (2026-12-21, one file at a time): Python 58 files — 531 passed, 9 skipped, 0 failed
(`test_timeline_project_switch` failed once with "execution context was destroyed" while a screenshot run competed
for the CPU, then 4/4 on rerun). `npm test` 72/73 — the failing `stageRenderer resolves Chromium binary` fails the same
way on master 853a8f9 (no Chromium headless shell for Node in this sandbox). `npm run lint`, `npm run build`,
`desktop: npm run check` OK; desktop tests 16/16.

## Open / notes
- ASR alignment needs `pip install faster-whisper` (optional; not installed by setup). Without it, the beat sidecar or
  the acoustic method is used.
- Real Google calls were not exercised (no credentials in this environment); every call is mocked in tests.
