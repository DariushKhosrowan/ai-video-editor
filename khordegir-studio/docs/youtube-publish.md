# Publishing to YouTube: setup in 3 minutes, one-click publish, analytics

This covers `khordegir publish`, `khordegir youtube …`, `khordegir playlist …`, `channel.yaml` and the Studio's
**Channel** menu (Connect YouTube… / Analytics… / Exports of this video… / Playlists… / Publish to YouTube…). The code
is in `khordegir/youtube.py` (sign-in, upload, publish pipeline), `youtube_setup.py` (the guided Google Cloud step),
`youtube_timing.py` (chapters + captions from the narration), `youtube_preflight.py`, `youtube_analytics.py`,
`exports.py`, `playlists.py`, `channel.py`, `publish_cli.py` and `live_publish.py` (Studio routes).

Nothing here needs a Google client library. Calls go over plain HTTPS (urllib). Secrets never go into the repo.

## 1. Setup in 3 minutes (once)

In the Studio: **Channel → Connect YouTube…**. The dialog walks you through the one step Google does not let any app
do for you, with a direct link for each part, then signs you in. From a terminal the same steps are printed by
`python3 -m khordegir youtube setup`.

Why there is a Google Cloud step at all: Google only lets an app upload to a channel through an *OAuth client* that
belongs to the channel owner's own Google Cloud project. A client shipped inside the Studio would share one quota and
one consent screen between everybody, so each owner makes their own, once.

**Recommended: Personal mode (one page, no weekly sign-out, no warning screen).**

1. Open <https://console.cloud.google.com/auth/overview/personal> signed in with the Google account that owns the
   channel. Keep the suggested project, choose application type **Desktop app**, accept the terms, **Continue**, then
   **Download JSON** in the "OAuth client created" box.
2. Turn on the **YouTube Data API v3**: <https://console.cloud.google.com/apis/library/youtube.googleapis.com> → Enable.
3. Turn on the **YouTube Analytics API**: <https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com>
   → Enable (Channel → Analytics needs it).
4. Give the file to the Studio: drop `client_secret_….json` on the dialog, press *Choose file…*, or press **Find it in
   Downloads** (the Studio looks for `client_secret*.json` in `~/Downloads` and on the Desktop). It is checked at once
   (right kind of client — *Desktop app*, not *Web* or a service-account key — and Google is asked whether it knows the
   client) and stored privately in `~/.khordegir/youtube-client-secret.json` (mode 600), never in the project.
5. Press **Connect YouTube**. Google's page opens in your browser; pick the channel's account (or its Brand Account) and
   press *Allow*. The Studio catches the answer on `http://127.0.0.1:<random port>` (loopback + PKCE), stores the
   token in `~/.khordegir/youtube-token.json` (mode 600) and shows the channel's name and avatar.

That is all. The connection then stays: access tokens are refreshed silently before every call — including in the
middle of a long upload (a 401 refreshes and resends the same bytes). You are only asked to reconnect when Google has
really ended the sign-in (revoked in your Google account, the client deleted, or the Testing-mode limit below).

**Alternative: External app, In production** — use this when the channel lives on a **Brand Account** and Personal
mode answers `client_user_mismatch`, or when your console has no Personal mode:
create a project (<https://console.cloud.google.com/projectcreate>) → *Branding*: app name + your email
(<https://console.cloud.google.com/auth/branding>) → *Audience*: **External**, then press **Publish app** so the status
is **In production** (<https://console.cloud.google.com/auth/audience>) → *Clients*: Create client → **Desktop app** →
Download JSON (<https://console.cloud.google.com/auth/clients/create>) → enable both APIs (steps 2–3). When you connect,
Google shows "Google hasn't verified this app": that is expected for your own app — *Advanced → Go to <app>* → Allow.
You do not need Google's verification to use your own channel.

> **Why not "Testing"?** Google signs a Testing app out **7 days** after you connect: "Authorizations by a test user
> will expire seven days from the time of consent. If your OAuth client requests an offline access type and receives a
> refresh token, that token will also expire" (<https://support.google.com/cloud/answer/15549945>, checked
> 2026-12-21; also <https://developers.google.com/identity/protocols/oauth2#expiration>). Personal mode "is not
> subject to the OAuth user cap or 7-day test user token expiration, and do[es] not display the unverified app
> screen" (same page). An **In production** app has no 7-day limit; unverified, it shows the warning screen and may be
> authorised by at most 100 new users in its lifetime — irrelevant for one owner.
>
> If you set things up earlier in Testing mode, the Studio recognises the weekly expiry (Google answers
> `invalid_grant` about 7 days after you connected) and says so in plain words: open the Audience page, press
> **Publish app**, then Connect again — once.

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
| name / language | Mazda Media / `en` |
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

**Status moves forward on its own:** planned → scripted → recorded → published.

| Step | Status it sets |
|---|---|
| `khordegir new <slug> --from package.md` (package ingested) | scripted |
| `khordegir finish …` (a take finished for that episode) | recorded |
| `khordegir publish videos/<slug>` (upload done) | published, plus `url`, `publish_at`, `video_id` |

Status never moves backwards automatically. Use `playlist status` to set it by hand.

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
- **Testing-mode tokens** expire after 7 days; Personal mode and In production do not (see §1, Google's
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
- **Traffic sources** (`insightTrafficSourceType`, named in plain words), **top countries**, **per playlist** (the
  playlist's published episodes summed), **best posting slot / weekday** (average views per video by the weekday and
  UTC hour it went public; needs 2+ videos in 2+ slots before it says anything).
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
| `no OAuth client file at …` | `youtube login --client-secret <downloaded json>` |
| `YouTube is not set up yet` | Channel → Connect YouTube → follow the 3-minute setup (§1) |
| `not signed in to YouTube` / `Needs reconnect` | Channel → Connect YouTube → Reconnect (or `youtube login`) |
| "Google ended this sign-in because your Google Cloud app is still in Testing mode" | Audience page → **Publish app** (In production), then Reconnect — once (§1) |
| `access_denied` on the consent page | You pressed Cancel, or (Testing mode) the account is not a test user — add it, or Publish app |
| `client_user_mismatch` | Personal-mode client: sign in with the account that created it, or use the External / In production alternative (§1) |
| "Reconnect once to turn on Analytics, captions" | Press Reconnect once; uploads keep working meanwhile |
| `this episode is already on YouTube` / `a video with this title is already on the channel` | Intended duplicate guard; *Upload again* / `--force` to send a second copy |
| `pre-flight failed: …` | Fix the ✗ lines (e.g. re-export a too-long cut, reword a line that mentions sleep) |
| `the YouTube Analytics API is not turned on` | Enable it (§1 step 3), then Refresh |
| `quotaExceeded` | Wait for the midnight-PT reset, or request more quota (form above) |
| `thumbnail not set` warning | Verify the channel (phone) in YouTube Studio to allow custom thumbnails, then set it there or re-run `thumbnails.set` |
| `publish time … is in the past` | Pass `--when` or clear `youtube.publish_at` to take the next free slot |
