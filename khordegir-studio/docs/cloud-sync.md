# Cloud sync — My words and game progress in your Google Drive

**File → Preferences → Cloud sync → Connect Google Drive.** After that, every computer where you connect the same
Google account has the same ★ My words and the same Word Play progress.

## What syncs

| Synced | Not synced |
|---|---|
| ★ My words: each word with its 📌 pinned definition, context, meaning, Persian meaning, date added | Dictionary pictures and pronunciations (each computer keeps its own cache) |
| ▶ Word Play: Leitner box, due date, reviews per word; XP, rounds, the days you studied (streak), best streak | Dictionary downloads, recordings, projects, videos, settings |
| Word Levels progress, once that game is installed (one line in `khordegir/sync_stores.py`) | Your Google sign-in / tokens — never uploaded |

## Privacy

* One file, `khordegir-sync.json`, in your Drive's **hidden app folder** (the *appDataFolder*). It does not appear in
  drive.google.com, and the permission the Studio asks for (`drive.appdata`, "see, create and delete its own
  configuration data") lets it see **only that folder** — none of your other files.
* It rides on the Studio's YouTube sign-in with one extra permission (Google shows one Allow). YouTube publishing keeps
  working. Pick the **same Google account** as your channel; if you pick another one, the Studio says so and keeps
  your YouTube sign-in as it was.
* Nothing goes anywhere except your own Google Drive.

## How the merge works (two computers never overwrite each other)

* Each word is one record stamped with the time of the change and the computer's id; the newer change wins.
* Removing a word leaves a *tombstone*: it is removed on every computer, and an older copy elsewhere cannot bring it
  back. Saving it again later is a newer change, so that does.
* Leitner state: the record with the newer last review wins.
* XP and rounds: each computer counts its own; the total is the sum, so syncing many times never counts twice.
* Streak: the union of the days you studied on any computer.
* Two computers syncing at the same moment: the upload is conditional on the cloud file's version (and ETag); the
  second one downloads again, merges and uploads. A deleted or unreadable `words.json` is restored from the cloud, never
  read as "delete everything".

## When

At Studio start, about 10 seconds after a change, every 10 minutes while the Studio is open, and when you press
**⟳ Sync now**. Offline, changes are kept on the computer and uploaded when the connection is back — the dot turns
grey, nothing stops working. The dot in the Preferences tab, ★ My words and ▶ Word Play: green = synced,
pulsing amber = syncing / changes waiting, grey = offline, red = needs you (click it).

## On a new computer

Install the Studio, connect YouTube's Google sign-in setup as usual, then Preferences → Cloud sync → **Connect Google
Drive**. The first sync brings everything down (it merges with anything already on the computer).
**⬇ Download from Drive / restore** does the same at any time without uploading anything.

## How to delete

* **Preferences → Cloud sync → What syncs, privacy, how to delete → Delete my cloud copy…** removes the file from
  Drive and turns sync off on this computer; your words stay on the computer. Turn sync off on your other computers
  first, or they upload their copy again.
* Turning the switch off keeps the cloud copy (and YouTube connected).
* To remove the Studio's access to your Google account entirely: https://myaccount.google.com/connections (this also
  disconnects YouTube publishing).

## One-time setup in Google Cloud

The Studio uses your own Google Cloud project (the one made for YouTube publishing). Turn on the **Google Drive API**
there once: https://console.cloud.google.com/apis/library/drive.googleapis.com (pick your project, press Enable). If
it is off, the Cloud sync tab shows a red dot and a one-click link to that page.

## Command line

    python3 -m khordegir sync            # status: on/off, account, last sync, counts
    python3 -m khordegir sync --now      # sync now (through the running Studio when one is open)
    python3 -m khordegir sync --restore  # download from Drive only

Files on this computer: `~/.khordegir/cloud-sync/` (`device.json` = this computer's id, `replica.json` = the merged
document, `state.json` = last sync, what was seen locally).
