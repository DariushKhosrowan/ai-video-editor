# Publishing to YouTube: setup, playlists and the publish flow

This covers `khordegir publish`, `khordegir youtube …`, `khordegir playlist …`, `channel.yaml` and the Studio's
**Channel** menu (Playlists… / Publish to YouTube…). The code is in `khordegir/youtube.py`, `khordegir/playlists.py`,
`khordegir/channel.py`, `khordegir/publish_cli.py` and `khordegir/live_publish.py`.

Nothing here needs a Google client library. Calls go over plain HTTPS (urllib). Secrets never go into the repo.

## 1. One-time setup (about 10 minutes)

You need a Google account that owns or manages the YouTube channel (Mazda Media).

1. **Create a Google Cloud project.** Go to <https://console.cloud.google.com/projectcreate>. Name it anything, for
   example `mazda-media-publisher`.
2. **Enable the YouTube Data API v3** for that project. Open *APIs & Services → Library*, search for
   "YouTube Data API v3" and click **Enable**.
3. **Set up the OAuth consent screen** (*APIs & Services → OAuth consent screen*, also called *Google Auth Platform →
   Branding / Audience*):
   - User type: **External**.
   - App name, support email and developer email: your own.
   - Publishing status: leave it in **Testing**.
   - **Test users:** add the Google account that manages the channel. Only test users can sign in while the app is in
     Testing.
   - Scopes: you don't need to add any here. The app requests `youtube.upload` and `youtube` when you sign in.
4. **Create an OAuth client ID.** Go to *APIs & Services → Credentials → Create credentials → OAuth client ID*,
   choose application type **Desktop app**, then **Download JSON**. You get a file named
   `client_secret_<…>.apps.googleusercontent.com.json`.
5. **Sign in once** from `khordegir-studio/`:

   ```bash
   python3 -m khordegir youtube login --client-secret ~/Downloads/client_secret_….json
   python3 -m khordegir youtube whoami        # prints the channel name and id
   ```

   The login copies the client file to `~/.khordegir/youtube-client-secret.json`, opens Google's consent page, and
   catches the redirect on `http://127.0.0.1:<random port>` (loopback flow with PKCE). It then saves the token to
   `~/.khordegir/youtube-token.json` (mode 600). Both files live outside the repo. Set `KHORDEGIR_CONFIG_DIR` to use
   another folder.
   - On a machine without a browser, use `--no-browser`. It prints the URL so you can open it yourself (the redirect
     still has to reach this machine). Use `--port N` to fix the loopback port.
   - Pick the channel's Google account (or its Brand Account) on the consent page. If Google warns "Google hasn't
     verified this app", that is expected for your own Testing app: choose *Continue*.
   - `python3 -m khordegir youtube logout` revokes the token and deletes it.

> **Testing mode means you sign in again every 7 days.** Google expires refresh tokens for apps in Testing after 7
> days. When that happens, `publish` says "the YouTube sign-in expired" and you run `youtube login` again (the client
> file is kept, so `--client-secret` isn't needed). To avoid this, move the app to **In production** on the consent
> screen. With only the `youtube`/`youtube.upload` scopes and a single user, Google may ask for app verification
> first. Staying in Testing is fine for one channel.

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

## 5. Publishing

```bash
python3 -m khordegir publish videos/<slug> --dry-run      # every field + YouTube limit checks, no API call
python3 -m khordegir publish videos/<slug>                # upload → thumbnail → playlist → status
python3 -m khordegir publish videos/<slug> --when 2026-12-23T20:00:00Z --video recordings/take-final.mp4
python3 -m khordegir publish videos/<slug> --kit          # out/upload-kit/ for a manual upload in YouTube Studio
```

**Where each field comes from (first hit wins):** the `youtube:` block of `video.yaml` → `metadata.json` → `PLAN.md`
(headings or `Key: value` lines) → `channel.yaml`. Music credits come from `<video>.music-credits.txt`. Image credits
come from `img/LICENSES.md`. The title gets the channel pattern. When there is no `--when` and no `publish_at`, the
publish time is the next free slot. The video is `final.mp4` or the newest finished export unless `--video` is given.

**Checks before any call:** title ≤ 100 characters, description ≤ 5,000 bytes, no `<` or `>` in either, tags ≤ 500
characters (counting commas and quotes), the video and thumbnail exist, and the publish time is in the future and
uploaded as private. Warnings cover a missing thumbnail, chapters that don't start at 0:00 or number fewer than 3, and
an episode that is in no playlist.

**What the upload does:**

1. `videos.insert`, resumable, in 8 MiB chunks. A server error resumes from the last byte YouTube has. The request
   sets snippet (title, description, tags, category 27, `defaultLanguage`/`defaultAudioLanguage` en) and status
   (`private` + `publishAt` + `selfDeclaredMadeForKids: false` + `containsSyntheticMedia`, plus
   `notifySubscribers`). It also sets `paidProductPlacementDetails.hasPaidProductPlacement: false` explicitly. That
   field has had no default since 16 Nov 2026, so leaving it out would leave the video undeclared.
2. `thumbnails.set`. The thumbnail is resized to 1280×720 JPEG and kept under 2 MB. The API has accepted up to 50 MB
   since 14 Sep 2026, but 2 MB works under both the old and the new limit. If it fails (for example, the channel isn't verified for custom thumbnails yet), you get a warning
   and the upload still counts.
3. `playlists.insert`, only the first time for each playlist. The new id is saved to `youtube_playlist_id` in the
   yaml. Then `playlistItems.insert` adds the video.
4. The playlist episode becomes **published** with its URL, `publish_at` and `video_id`. The upload is recorded in
   `videos/<slug>/youtube-upload.json`, which also marks the slot as taken for the next episode.

In the Studio, **Channel → Publish to YouTube…** shows the same fields. Each one is editable, with character
counters, a thumbnail preview, the checks, and a Copy button per field. The buttons are *Dry run*, *Write upload kit*
and *Upload* (with a progress bar and the link). Dry run and the upload kit work without signing in.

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
- **Testing-mode tokens** expire after 7 days (see §1).

## 7. Troubleshooting

| Message | Fix |
|---|---|
| `no OAuth client file at …` | `youtube login --client-secret <downloaded json>` |
| `not signed in to YouTube` / `sign-in expired` | `python3 -m khordegir youtube login` (Testing mode: every 7 days) |
| `access_denied` on the consent page | Add the account as a **test user** on the OAuth consent screen |
| `quotaExceeded` | Wait for the midnight-PT reset, or request more quota (form above) |
| `thumbnail not set` warning | Verify the channel (phone) in YouTube Studio to allow custom thumbnails, then set it there or re-run `thumbnails.set` |
| `publish time … is in the past` | Pass `--when` or clear `youtube.publish_at` to take the next free slot |
