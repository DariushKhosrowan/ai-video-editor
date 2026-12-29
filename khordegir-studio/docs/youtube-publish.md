# Publishing to YouTube: one-button connect, one-click publish, analytics

This covers `khordegir publish`, `khordegir youtube …`, `khordegir playlist …`, `channel.yaml` and the Studio's
**Channel** menu (Connect YouTube… / Analytics… / Exports of this video… / Playlists… / Publish to YouTube…). The code
is in `khordegir/youtube.py` (sign-in, upload, publish pipeline), `youtube_setup.py` (the fallback Google Cloud wizard),
`youtube_fix.py` (every connect error → one line + one fix),
`youtube_timing.py` (chapters + captions from the narration), `youtube_preflight.py`, `youtube_analytics.py`,
`exports.py`, `playlists.py`, `channel.py`, `publish_cli.py` and `live_publish.py` (Studio routes).

Nothing here needs a Google client library. Calls go over plain HTTPS (urllib). Secrets never go into the repo.

## 1. Connecting your channel

### 1.1 The one-button way (when the app has its sign-in setup)

Google lets an app upload to a channel only through an *OAuth client* (here: the app's "sign-in setup") that belongs
to a Google Cloud project. When the Studio already has one, connecting is **one button**: your system browser opens
Google's page, you pick your channel (a Brand Account channel is in the same list), press **Allow**, done. No Google
Cloud console, no files. Google blocks sign-in inside embedded web views, so this always happens in your real browser
— the Studio opens it itself (desktop app and browser tab alike) and catches the answer on
`http://127.0.0.1:<random port>` (loopback + PKCE).

**Where the Studio looks for the sign-in setup** (first hit wins — `youtube.client_info()`):

| Order | Source | For whom |
|---|---|---|
| 1 | `KHORDEGIR_GOOGLE_CLIENT` (a path to the JSON, or the JSON itself), or `KHORDEGIR_GOOGLE_CLIENT_ID` + `KHORDEGIR_GOOGLE_CLIENT_SECRET` | scripts, packagers, CI |
| 2 | One imported on this computer: `~/.khordegir/youtube-client-secret.json` (mode 600) — Studio *Import setup*, the wizard, or `khordegir youtube import-client` | one person, one machine |
| 3 | **`khordegir-studio/config/google_oauth_client.json`** (then `<repo>/config/google_oauth_client.json`) | the app itself: git-ignored, and shipped inside the desktop AppImage/deb (it packs the whole `khordegir-studio` folder) |

**To make Connect a single click with zero further steps, put the file at
`khordegir-studio/config/google_oauth_client.json`.** Either Google's downloaded Desktop-app JSON as it is
(`{"installed": {…}}`) or just the two values:

```json
{"client_id": "1234567890-abc.apps.googleusercontent.com", "client_secret": "GOCSPX-…"}
```

(`config/google_oauth_client.example.json` is a template.) The status then reads *Not connected* (not *Not set
up*), the welcome card and the Connect dialog show only the **Connect YouTube** button, and `khordegir youtube
connect` goes straight to the browser. The project that owns this client must be **External + In production** (see
1.2 — otherwise Brand Account channels are refused and sign-ins end every 7 days) and have both YouTube APIs turned
on; the Studio tells you in one line, with a *Fix it* link to the exact page, if either is not the case.

**Import setup** (Channel → Connect YouTube… → *Import setup*): paste the ID and the secret from Google Auth Platform
→ Clients → your Desktop app, or choose the downloaded file. CLI:
`khordegir youtube import-client ~/Downloads/client_secret_….json` or `… import-client --id … --secret …`. Both are
checked offline (Desktop app, not Web / service account) and with Google (a dummy code: `invalid_grant` = Google knows
the client, `invalid_client` = deleted / wrong secret). Changing the setup clears the old sign-in (it belonged to the
old client); a sign-in made with a different client than the current one asks for one *Reconnect*.

**First run.** On first launch (and while the channel is not connected) a two-step welcome card appears:
**1 Connect your YouTube channel** → **2** the channel's name and avatar (pick one visually if the sign-in reaches
several channels). *Later* hides it for 3 days; Help → *Welcome — connect your channel…* brings it back any time.
`KHORDEGIR_NO_WELCOME=1` turns it off (kiosks, automated runs).

### 1.2 The guided setup (only when there is no sign-in setup yet)

Channel → Connect YouTube… (or *Start the setup* on the welcome card, or `khordegir youtube connect` in a terminal)
walks you through it. **Default: a new project with an External app that is published ("In production")** — the path
that works for **Brand Account channels** and never signs you out after 7 days (confirmed on a real Brand Account
channel, 2026-12-21).

> **Before you start:** Google only lets you press **Publish app** once *Branding* has four things — an **app name**, a
> **user support email**, a **homepage link** and a **privacy policy link**. Use your channel's address as the homepage
> (`https://www.youtube.com/@yourchannel`). For the privacy policy the Studio gives you ready-to-paste text
> (*Copy privacy policy text* in the wizard, or `khordegir youtube privacy-policy --channel "…" --email …`); publish it
> as a Google Doc: open <https://docs.new>, paste, put in your channel name and email, **File → Share → Publish to the
> web → Publish**, and copy the `…/pub` link it shows.

1. **New project** — <https://console.cloud.google.com/projectcreate>, signed in with the Google account that owns or
   manages the channel (also for a Brand Account channel). Any name; make sure it is selected afterwards.
2. **Branding** — <https://console.cloud.google.com/auth/branding>: app name, support email, homepage (channel URL),
   privacy policy (the Google Doc link), developer email → Save.
3. **Audience** — <https://console.cloud.google.com/auth/audience>: user type **External**, then **Publish app** →
   Confirm (status *In production*). No review is needed to use your own channel.
4. **Desktop key** — <https://console.cloud.google.com/auth/clients/create>: *Desktop app* → Create → **Download JSON**.
5. **Nothing to do:** the Studio watches `~/Downloads` (and the Desktop; `KHORDEGIR_DOWNLOADS` adds a folder) and takes
   a `client_secret*.json` the moment it lands; a wrong kind of file is named in one line. Dropping the file, *Choose
   file…* and *Import setup* still work.
6. **Turn on YouTube (one click)** — from here every link carries `?project=<your project>`; one page,
   `https://console.cloud.google.com/flows/enableapi?apiid=youtube.googleapis.com,youtubeanalytics.googleapis.com&project=<id>`,
   turns on the YouTube Data API v3 and the YouTube Analytics API together.
7. **Connect** — your browser opens. Google shows **"Google hasn't verified this app"**: that is normal for your own
   app — press **Advanced → Go to <your app> → Continue**. Pick your channel (Brand Accounts are in the list), Allow.

**Alternative — Personal mode** (<https://console.cloud.google.com/auth/overview/personal>, one page, no warning
screen): only for a channel that lives on your **own** Google account. Google lets only the account that created a
Personal-mode app sign in, so a **Brand Account channel is refused**: picking it ends on Google's page with
*"This client is restricted to personal use only … Error 403: client_user_mismatch"*, and signing in with the personal
account instead connects to an account that has **no channel**. An app's user type **cannot be switched from
Personal** afterwards, so the fix is a **new project** the default way above. Both cases are handled (1.3).

### 1.3 When something goes wrong: one line, one "Fix it"

Every problem is shown as one plain sentence with a single button (`khordegir/youtube_fix.py`; the same table drives
the Studio, the reminder and `khordegir youtube fix <code>`):

| What happened | What you see | Fix it does |
|---|---|---|
| **Brand Account + Personal-mode app** — Google: "restricted to personal use only … `client_user_mismatch`" | "Your app is set to “personal use only”" + 5 short steps | Personal can't be switched, so **Fix it** reopens the guided setup in a **new project** (1.2: Branding with the four fields → External → Publish app → Desktop key); the Studio takes the new file from Downloads (replacing the old setup), then **Reconnect** with Google's chooser (`prompt=select_account`) to pick the Brand Account |
| **Signed in with an account that has no channel** (your channel is a Brand Account) | "No channel on this account" (status *Pick your channel*) | **Choose a different account / Brand Account**: the same sign-in with `prompt=select_account consent`, so Google shows the account / channel list again |
| An API is switched off (`SERVICE_DISABLED` / `accessNotConfigured`) | "The YouTube Data API is switched off…" | opens Google's own enable page for **that API in that project**; the Studio re-checks every 4 s and the message goes away by itself |
| `access_denied` / not a test user | "Your Google Cloud app only lets listed testers in" | Audience page → Publish app, then Reconnect |
| `redirect_uri_mismatch` | "The setup file is the wrong kind" | Clients → Create → Desktop app (then the new file is picked up) |
| Testing-mode 7-day end (`invalid_grant`, or the sign-in carried `refresh_token_expires_in`) | ahead of time: "Your connection ends in N days"; afterwards "Google signed you out after 7 days" | Audience page → Publish app, then Reconnect |
| deleted / changed client | "The setup file stopped working" | Import setup |

Google shows some refusals (like `client_user_mismatch` or `redirect_uri_mismatch`) **on its own page and never
returns to the Studio**. While waiting, the Studio offers *"Google showed an error page instead?"*: one click names the
error, cancels the pending sign-in and shows its fix. In a terminal: `khordegir youtube fix client_user_mismatch`.

### 1.4 Staying connected

Access tokens refresh silently before every call (also mid-upload). A dropped connection or a busy Google (5xx) gets
one quiet retry and is never treated as a sign-out. A reminder (the menu-bar pill with one **Reconnect** / **Fix it**
button) appears **only** when you really must act: Google ended the sign-in, the channel is missing, or a time-limited
(Testing-mode) sign-in ends within 2 days — the dialog mentions such an end from day one, the pill only near the end.
Reconnect is the same one-button flow and keeps the channel you picked.

CLI equivalents:

```bash
python3 -m khordegir youtube connect                       # one step; guides + watches Downloads when there is no setup
python3 -m khordegir youtube connect --other-account       # Google's account / Brand Account chooser
python3 -m khordegir youtube connect --channel UC…         # when the sign-in reaches several channels
python3 -m khordegir youtube import-client ~/Downloads/client_secret_….json   # or --id … --secret …
python3 -m khordegir youtube fix client_user_mismatch      # explain an error Google showed, with its fix
python3 -m khordegir youtube privacy-policy --channel "Mazda Podcast" --email you@example.com   # for Branding
python3 -m khordegir youtube status                        # connected / needs reconnect / pick your channel / not set up
python3 -m khordegir youtube logout                        # revoke + delete the sign-in
```

`youtube setup` (prints the steps) and `youtube login` still work. On a machine without a browser:
`youtube connect --no-browser` prints the address (the redirect must still reach this machine; `--port N` fixes the
loopback port).

> **Why not "Testing"?** Google ends a Testing app's sign-in **7 days** after consent
> (<https://support.google.com/cloud/answer/15549945>; <https://developers.google.com/identity/protocols/oauth2#expiration>),
> and its token answer then carries `refresh_token_expires_in` (≈ 604799 s) — which is how the Studio warns ahead of
> time. An **In production** app has no 7-day limit; unverified, it shows the warning screen and may be authorised by
> at most 100 new users in its lifetime — irrelevant for one owner.

**Permissions asked:** `youtube.upload` (upload), `youtube` (playlists, the channel's scheduled videos for the slot
check, processing status), `yt-analytics.readonly` (Analytics) and `youtube.force-ssl` (captions: `captions.insert`
accepts only this scope or `youtubepartner` — <https://developers.google.com/youtube/v3/docs/captions/insert>). A token
from before a permission was added keeps working for what it already allows; the Studio shows "Reconnect once to turn
on Analytics, captions" until you do.

**Status everywhere:** the menu bar chip (avatar + channel name), the Channel menu dot, the Publish dialog and
`khordegir youtube status` show *Connected* / *Needs reconnect* / *Not connected* / *Not set up*.

CLI equivalents:

```bash
python3 -m khordegir youtube setup                         # the steps + links; finds client files in Downloads
python3 -m khordegir youtube setup --client-secret ~/Downloads/client_secret_….json   # check + save
python3 -m khordegir youtube login                         # browser sign-in (uses the saved / newest Downloads client)
python3 -m khordegir youtube status                        # connected / needs reconnect / not set up
python3 -m khordegir youtube logout                        # revoke + delete the token
```

On a machine without a browser: `youtube login --no-browser` prints the URL (the redirect must still reach this
machine; `--port N` fixes the loopback port).

## 2. channel.yaml: the channel profile

`khordegir-studio/channel.yaml` is read by `publish`, `playlist compile`, `new` and the master prompt. Any key you
leave out falls back to `khordegir/channel.py` `DEFAULTS`. Current values:

| Key | Value |
|---|---|
| name / language | Mazda Podcast / `en` |
| title_pattern | `{story} \| Calm History for Bedtime` |
| default_tags | calm history, history for bedtime, history stories, relaxing history |
| category_id / made_for_kids | `27` (Education) / `false` |
| privacy | `private`: uploads go up private and YouTube makes them public at `status.publishAt` |
| music_profile | `sleep` (the "Sleep Stories" bed) |
| description | welcome → summary → chapters → sources → music → images → subscribe → hashtags |
| schedule.slots | **Mon, Wed, Fri, Sun at 20:00 UTC**, `min_lead_hours: 2` |
| rules | the calm format, mirrored from PRINCIPLES.md (a test keeps the two in sync) |

**Next free slot.** `channel.next_free_slot()` picks the first slot at least `min_lead_hours` from now that isn't
already taken. A slot counts as taken when any playlist episode has a `publish_at` within 60 minutes of it, or when any
`videos/*/youtube-upload.json` records an upload for it.

## 3. Playlists

A playlist is one file, `playlists/<slug>.yaml`, holding a title, description, tags, privacy, `youtube_playlist_id`
and an ordered list of episodes. Each episode has a `slug` (= `videos/<slug>`), `title`, `status`, `url`,
`publish_at` and `video_id`. A *planned* episode needs no folder yet. The seed playlist is
`playlists/calm-medieval-life.yaml`.

```bash
python3 -m khordegir playlist list
python3 -m khordegir playlist new "Calm Ancient Rome | History for Bedtime" --description "…" --tags "ancient rome,calm history"
python3 -m khordegir playlist add calm-medieval-life --title "A Medieval Market Day | Calm History for Bedtime"   # planned
python3 -m khordegir playlist add calm-medieval-life medieval-harvest-en --at 2                                    # a folder
python3 -m khordegir playlist move calm-medieval-life medieval-harvest-en up        # 1…n | up | down | first | last
python3 -m khordegir playlist status calm-medieval-life medieval-christmas-en published --url https://youtu.be/…
python3 -m khordegir playlist show calm-medieval-life
python3 -m khordegir playlist export calm-medieval-life -o playlist.txt   # YouTube-ready title + description
python3 -m khordegir playlist compile calm-medieval-life --out compilation.mp4   # one long video + .chapters.txt
```

**Status moves forward on its own:** planned → scripted → recorded → exported → published.

| Step | Status it sets |
|---|---|
| `khordegir new <slug> --from package.md` (package ingested) | scripted |
| `khordegir finish …` (a take finished for that episode) | recorded |
| a full-length export finished (Studio export / `khordegir finish`) | exported |
| `khordegir publish videos/<slug>` (upload done) | published, plus `url`, `publish_at`, `video_id`, `published_at` |

Status never moves backwards and a published link is never removed — not by the Studio, not by a rewrite of the YAML
from an older copy, not by an update. Uploaded by hand on youtube.com? Mark it with
`python3 -m khordegir playlist status <playlist> <slug> published --url https://youtu.be/…` (or the status select in
Channel → Playlists). How the guard works, and how to undo a mistake on purpose (`--force`): [episode-status.md](episode-status.md).

`compile` joins the rendered episodes in playlist order with 2 s dissolves (`--xfade`). Every clip is scaled and padded
to the first episode's size, and a clip with no audio gets silence. When no episode has its own music it adds the
channel's `sleep` bed (`--music auto|sleep|off|<track id>`). It writes `<out>.chapters.txt` for the long video's
description and skips missing renders with a warning.

In the Studio, **Channel → Playlists…** does the same things: drag or ▲▼ to reorder, a status select, 📂 open folder,
Copy export text, and add a planned episode.

## 4. A new episode with every field filled (master prompt)

```bash
python3 -m khordegir new                 # → videos/<next planned slug>/PROMPT.md
python3 -m khordegir prompt --context    # print the filled master prompt (--episode <slug> for one episode)
```

`new` with no `--from` takes the next *planned* episode from the playlists. It writes the master prompt with the
**channel profile, the playlists (titles, order, status), this episode's working title and position, and the next
free publish slot** filled in. Studio → Create → **Copy master prompt** (`/quest/prompt`) serves the same filled
version. The prompt asks the AI for the complete `youtube:` block of `video.yaml`:

```yaml
youtube:
  title: "<Story> | Calm History for Bedtime"
  alternate_titles: ["…", "…", "…", "…"]
  description: |
    …welcome, summary, Chapters (00:00 first), Sources, subscribe line, hashtags…
  tags: ["calm history", "…"]            # ≤ 500 characters in total
  thumbnail: {file: thumbnail.jpg, text: "<2–4 WORDS>", concept: "<one sentence>"}
  playlist: calm-medieval-life
  playlist_position: 2
  publish_at: "2026-12-23T20:00:00Z"     # the NEXT FREE SLOT from the context
  synthetic_media: false
  chapters: ["00:00 …", "…"]
```

`youtube.validate_block()` checks that block: every key present, the title pattern, YouTube's limits, a parseable
slot, chapters starting at 00:00, and a thumbnail file with 2–4 words of text. Save the AI's answer as
`package.md`, then run `python3 -m khordegir new <slug> --from package.md`. This sets the episode to *scripted*.

## 5. Publishing (one click)

Studio: **Channel → Publish to YouTube…** → **Publish**. CLI:

```bash
python3 -m khordegir publish videos/<slug> --dry-run      # every field + YouTube limits + pre-flight on the file, no API call
python3 -m khordegir publish videos/<slug>                # the whole pipeline below
python3 -m khordegir publish videos/<slug> --video exports/ep-v2.mp4 --when 2026-12-23T20:00:00Z
python3 -m khordegir publish videos/<slug> --kit          # out/upload-kit/ for a manual upload in YouTube Studio
python3 -m khordegir youtube exports videos/<slug>        # the episode's exports (★ = the default file)
python3 -m khordegir youtube preflight videos/<slug>      # the checks only
python3 -m khordegir youtube retime videos/<slug>         # chapters + captions from the final video
python3 -m khordegir youtube status --video <id>          # YouTube's processing state of an upload
```

**Which file.** The dialog's *File to upload* lists every export of the episode (§8), newest full-length export
pre-selected; pre-flight runs on whichever you pick. CLI: `--video`, else the same newest export.

**The pipeline** (the dialog shows each step; it is a resumable job in `<episode>/.khordegir-jobs/`, so pressing
Publish again after any failure continues from the failed step and never uploads twice):

1. **Chapters + captions from the narration** (`youtube_timing.py`). The script's beats (video.yaml `say`,
   chapters from `chapter_title`, labels from `youtube.chapters`) are timed against *this* file, best source first:
   ASR with word timestamps when `faster-whisper` is installed (optional; `KHORDEGIR_ASR=off` disables) → the take's
   beat sidecar `<take>.beats.json` (exact: when each beat came on screen) → acoustic alignment (speech/pause detection
   with ffmpeg `silencedetect`, words spread over the voiced time, beat starts snapped to speech onsets) → the
   `duration:` plan scaled to the video. YouTube's rules are enforced: first chapter 0:00, every chapter ≥ 10 s (a
   shorter one merges into its neighbour), ≥ 3 chapters (else a warning). The description's chapter lines are replaced
   (the old "estimated at 150 wpm" note goes). Captions: cues of ≤ 2 × 42 characters and ≤ 6.5 s, never across beats,
   `[pause]` markers removed → `out/youtube/captions.srt` / `.vtt`, `chapters.json` (bound to the file's content hash;
   another export is timed again).
2. **Pre-flight on the actual file** (`youtube_preflight.py`), a pass / warn / fail list: length ≤ 15:00 (channel
   `format.max_minutes`), resolution ≥ 720p and 16:9, codecs and frame rate, audio present, integrated loudness
   (-20…-12 LUFS; calm narration aims at -16) and true peak ≤ -1 dBTP (ffmpeg loudnorm analysis, cached per file),
   **no "sleep" words in the narration** (script + captions: sleep, asleep, drowsy, doze …), the title pattern
   "<Story> | Calm History for Bedtime", description ≤ 5,000 bytes, tags ≤ 500 characters, thumbnail present and
   < 2 MB (bigger ones are recompressed), chapter rules. Any *fail* stops the publish.
3. **Duplicate guard.** An episode with a complete `youtube-upload.json`, or a video with the same title already on the
   channel (`playlistItems.list` of the uploads playlist + `videos.list`), is refused — `--force` / *Upload again*.
4. **Slot check.** When the publish time is within 60 min of a video already *scheduled on the channel* (private +
   `publishAt`, also ones uploaded outside the Studio), the next free channel slot is taken and the log says so.
5. **Upload**, `videos.insert` resumable in 8 MiB chunks. The session URL is saved first
   (`~/.khordegir/uploads/<file>-<hash>.json`), so after a crash, a closed laptop or a restart the next Publish asks
   YouTube how many bytes it has and continues from there (sessions older than 6 days start fresh). 5xx / 429 / a
   dropped network retry with backoff; a 401 refreshes the token silently. The request sets snippet (title,
   description, tags, category 27, en/en), status (`private` + `publishAt`, made for kids false,
   `containsSyntheticMedia`) and `paidProductPlacementDetails.hasPaidProductPlacement: false` (no default since
   16 Nov 2026). `youtube-upload.json` is written as soon as the video exists.
6. **Captions** (`captions.insert`, English, 400 quota units), 7. **thumbnail** (`thumbnails.set`, 1280×720 JPEG under
   2 MB; "custom thumbnails need a verified channel" is explained), 8. **playlist** (created once, id saved to the
   yaml; `playlistItems.insert`), 9. **schedule**: the playlist episode becomes *published* with URL, `publish_at`,
   `video_id`. Steps 6–8 never block the rest; a failed one is listed and retried on the next Publish.
10. **Processing check**: `videos.list?part=status,processingDetails` every 15 s (up to 10 min): *rejected*
    (duplicate, copyright, length, terms …), *failed* (codec, conversion …) or *deleted* are reported in plain words;
    "still processing" after 10 minutes is normal for long videos (`youtube status --video <id>` later).

**Checks before any call** are unchanged (title ≤ 100, description ≤ 5,000 bytes, no `<`/`>`, tags ≤ 500, the files
exist, the publish time is in the future and the upload private).

## 6. Google's policy and quota (checked 2026-12-21)

- **Unverified projects are no longer locked to private.** As of **2 Nov 2026**, videos uploaded through
  `videos.insert` from unverified API projects are no longer restricted to private viewing. This reverses the
  28 Jul 2020 policy that required an audit first. A personal project in Testing mode can therefore publish normally
  (we still upload private + `publishAt` so the video goes live at its slot). Source:
  <https://developers.google.com/youtube/v3/revision_history> (entry "November 2, 2026").
- **Quota.** Since **1 Jun 2026**, `videos.insert` (and `search.list`) have their own quota buckets: **100 calls a
  day at 1 unit each**. Every other method shares the default **10,000 units/day**: `thumbnails.set` 50,
  `playlists.insert` 50, `playlistItems.insert` 50, and list calls 1. One episode therefore costs 1 upload call plus
  about 100–150 units, far below the limits for four episodes a week. Quotas reset at midnight Pacific Time. Sources:
  <https://developers.google.com/youtube/v3/determine_quota_cost> and the revision history (entry "June 1, 2026").
- **More quota / audit.** The YouTube API Services quota-extension and audit form,
  <https://support.google.com/youtube/contact/yt_api_form>, is only needed if you ever want more than the default
  quota. Uploading publicly no longer needs it.
- **Paid product placement.** Since 16 Nov 2026 `paidProductPlacementDetails.hasPaidProductPlacement` no longer
  defaults to `false`, so the publish request sets it explicitly (revision history, "November 16, 2026").
- **Altered or synthetic content.** `status.containsSyntheticMedia` comes from `youtube.synthetic_media` (default
  `synthetic_media_default: false` in channel.yaml). Set it to `true` on any episode with realistic AI scenes.
- **Testing-mode tokens** expire after 7 days; Personal mode and In production do not — but Personal mode refuses Brand
  Account channels (`client_user_mismatch`), so the Studio defaults to External + In production (see §1, Google's
  <https://support.google.com/cloud/answer/15549945>, checked 2026-12-21).
- **Captions** cost 400 units (`captions.insert`), so one episode is about 550 units of the 10,000/day — still ~18
  episodes a day. Analytics uses the separate YouTube Analytics API quota.

## 7. Channel analytics

Studio: **Channel → Analytics…** (period 7 / 28 / 90 days, *Refresh*, "last updated"). CLI:
`python3 -m khordegir youtube stats [--days 7|28|90] [--refresh] [--json]`, one video's retention:
`youtube stats --video <id>`.

- **Totals with trend** against the period before: subscribers (now), views, watch time, average view duration,
  subscribers gained / lost; a daily views sparkline.
- **Per video**: views, watch hours, average view duration, average % viewed, subscribers gained; click a row for its
  **audience retention curve** (`elapsedVideoTimeRatio` → `audienceWatchRatio`).
- **One window for every number.** Every section header carries its date range (e.g. *Videos · Nov 23 – Dec 20, 2026*;
  a retention curve shows its own 365-day range). Nothing mixes lifetime counts into the window.
- **Traffic sources** (`insightTrafficSourceType`, named in plain words) and **top countries**. YouTube leaves rows out
  below its privacy thresholds; an empty answer reads "Not enough views yet to show countries" (or "…where they come
  from") instead of an empty chart.
- **Per playlist**: what is really in the playlist on YouTube — its `youtube_playlist_id`, or, while the yaml has none,
  the channel's playlist with the same title (`playlists.list mine=true` → `playlistItems.list`), plus episodes with a
  local `video_id`. Shown as "N views · X of Y published" (public items), or "no videos yet" when it is empty.
- **Best posting slot / weekday**: average views per video **in the same window as the totals** (a video with no views in
  the window counts 0 — never its lifetime views), by the weekday and UTC hour it went public. A slot is ranked only with
  2+ videos, and the list appears only when 2+ slots qualify; until then it shows a muted "Need more data", matching the
  insight.
- **Insights** in plain language, e.g. "Viewers drop at 2:10 in “…” — about 18% of the audience leaves there", "Views are
  up 40% on the 28 days before", "Most views come from YouTube search (61%)".
- **Not available:** impressions and impressions click-through rate are not exposed by the YouTube Analytics API
  (its metrics list has only card/annotation impressions — <https://developers.google.com/youtube/analytics/metrics>,
  checked 2026-12-21); YouTube Studio shows them. They are left out, not estimated.
- Responses are cached for 3 h in `~/.khordegir/youtube-analytics.json`. On a quota or network error the last saved
  report is shown with the reason. "API not turned on" and "permission missing" errors say exactly what to press.

## 8. Exports: every finished video, remembered

**Channel → Exports of this video…** (and 🎞 on each episode in *Playlists…*) lists every finished MP4 of the episode:
file, date, length, resolution, size and **how it was made** (source take, slides as recorded / re-rendered, quality,
Podcast voice, music, logo) — `★` marks the newest full-length one, which Publish pre-selects; *Publish this…* opens
Publish with that file. The list lives in `videos/<slug>/.khordegir-exports.json` (git-ignored, paths relative to the
episode). `khordegir finish` (Export…) records every new export with its settings; exports already on disk are found
by a scan (`final.mp4`, `exports/`, `out/` without the upload kit, finished takes in `recordings/`; raw takes with a
`.beats.json` sidecar and `.part.mp4` files are not exports), probed once with ffprobe, and their settings read from
the `.provenance.json` / music-credits sidecars. Entries whose file was deleted disappear. Shorts (9:16) are listed but
never pre-selected. CLI: `khordegir youtube exports videos/<slug>`.

## 9. Troubleshooting

| Message | Fix |
|---|---|
| `YouTube is not set up yet` | Put the app's setup at `khordegir-studio/config/google_oauth_client.json`, or Import setup, or follow the guided setup (§1) |
| `not signed in to YouTube` / `Needs reconnect` | The reminder's / dialog's **Reconnect** (or `youtube connect`) |
| "Google signed you out after 7 days" / "Your connection ends in N days" | Fix it → Audience page → **Publish app**, then Reconnect — once (§1.3) |
| `access_denied` on the consent page | You pressed Cancel, or (Testing mode) the account is not a test user — Fix it → Publish app |
| `client_user_mismatch` — "This client is restricted to personal use only" (Brand Account channel) | A Personal app can't be switched: Fix it → guided setup in a **new project** (Branding: name, support email, homepage = channel URL, privacy policy link → External → Publish app → Desktop key), then Reconnect and pick the Brand Account (§1.2–1.3). CLI: `youtube fix client_user_mismatch` |
| "Publish app" is greyed out / refused | Branding is missing a field: app name, support email, homepage, privacy policy link (§1.2) |
| Analytics: "Need more data" under Best posting slot | Expected until 2+ posting slots each have 2+ public videos (§7) |
| Analytics: "Not enough views yet to show countries" | YouTube hides countries below its privacy thresholds; it fills in as views grow |
| "this Google account has no YouTube channel" / *Pick your channel* | **Choose a different account / Brand Account** (Google's chooser), or `youtube connect --other-account` |
| `redirect_uri_mismatch` | The setup is not a *Desktop app* client: create one (Fix it) and add its file |
| "Reconnect once to turn on Analytics, captions" | Press Reconnect once; uploads keep working meanwhile |
| `this episode is already on YouTube` / `a video with this title is already on the channel` | Intended duplicate guard; *Upload again* / `--force` to send a second copy |
| `pre-flight failed: …` | Fix the ✗ lines (e.g. re-export a too-long cut, reword a line that mentions sleep) |
| "The YouTube Analytics API is switched off…" | **Turn it on** (opens that API's page for your project); the Studio notices by itself |
| `quotaExceeded` | Wait for the midnight-PT reset, or request more quota (form above) |
| `thumbnail not set` warning | Verify the channel (phone) in YouTube Studio to allow custom thumbnails, then set it there or re-run `thumbnails.set` |
| `publish time … is in the past` | Pass `--when` or clear `youtube.publish_at` to take the next free slot |
