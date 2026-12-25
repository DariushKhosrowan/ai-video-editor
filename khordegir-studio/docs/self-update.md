# Updating Khordegir Studio (one click)

**Help → Update Khordegir Studio…** in the Studio, **App → Update Khordegir Studio…** in the desktop app, or:

```bash
python3 -m khordegir update --check      # fetch and list the new commits
python3 -m khordegir update              # update now (prints each step and the download: MB, %, speed, time left)
python3 -m khordegir update --rollback   # back to the version before the last update
python3 -m khordegir update --no-stash   # stop instead of putting uncommitted changes aside
```

An **Update available (n)** badge appears in the Studio's menu bar when GitHub has newer commits for this copy's branch
(checked when the Studio opens, at most every 30 minutes, and whenever the dialog opens). The check only asks GitHub
for the newest commit id (`git ls-remote`, 20 s limit) and, for a GitHub origin, the list of new commits (the compare
API) — it never downloads the update, so “Checking GitHub…” takes a second even when the update is large. (A
non-GitHub origin, such as a local mirror, is fetched directly.) The code is
`khordegir-studio/khordegir/selfupdate.py`; the desktop app only adds the menu item and restarts itself
(`desktop/lib/update.js`).

## Automatic updates (on by default)

**Help → Install updates automatically.** 20 s after the Studio opens and then every 30 minutes it asks GitHub for a
newer version. When there is one and nothing is recording or exporting (the server checks too, and answers
`{"deferred": true}` otherwise; uploads in the background uploader do not hold it back), it runs the same update as **Update now** in the background: your edits are put aside
and back, only what changed is reinstalled, a failed install rolls back. A failed automatic update is not tried again
for 6 hours (Help → Update… shows why).

**It never restarts by itself.** The badge then reads **✓ Updated — restart when ready**; the new version runs after you
restart (**Restart now** in Help → Update…, or close and reopen the Studio / app). The same holds for Update now and
Roll back: no countdown, the restart is always your click.

## What the dialog shows

- **Up to date**: “✓ You're up to date”, *Installed* and *Latest on GitHub* (commit, title, date), when it was checked
  and how long it took. **Update now** is not offered (the reason is shown next to the buttons).
- **Update available**: the same two lines, “What's new” (commit / pull-request titles, linked to GitHub) and
  **Update now (n changes)**.
- **Your local edits**: “n files with your own local edits — kept safe during an update”, expandable to the list
  (edited / new file / deleted) with what happens to them.
- **Roll back the last update** says which update it undoes: from → to, with titles and the date of that update.
- **While updating** (one background run; *Check again*, a second click and the desktop menu never start another):
  the step list **Checking GitHub → Downloading → Verifying → Installing → Restart**, each with ✓ / ✗ / spinner and
  its time; the download as `24.2 MB of ≈48.4 MB · 50% · 4.84 MB/s · 0:05 left` with a bar (git's own progress,
  parsed; the total is estimated from the object count until the end); a spinner + elapsed time in the headline; an
  expandable **Live log**. The desktop app mirrors the bar on its taskbar / dock icon. Closing the dialog does not
  stop the update — opening it again shows the same run.
- **Done**: a report — from → to (commit, title, date), MB downloaded, how long it took, files changed, what changed
  (with PR links), what was reinstalled — then **Restart now** — the Studio never restarts by itself; the same report is shown once
  after you restart.
- **Failed**: “✗ Stopped at *Downloading*” (the step that failed), the reason in plain words, whether anything was
  changed, the technical details folded away, and **Retry** (“Retry download” / “Retry from Installing”). Finished
  steps go quickly the second time: a completed download is not repeated (git fetches only what is missing); a
  download that was cut off starts again.
- **Weak / filtered internet** (see [weak-internet.md](weak-internet.md)): a slow but moving download is never cut
  off; a stall (no byte at all for an adaptive 2–15 min) or a dropped connection is retried automatically
  (“Weak connection, retrying (attempt 3/6) in 8 s…”), then the next method is tried (“Switching to file-by-file
  download…”). The error appears only after git, small steps and file-by-file all failed — and what arrived is kept
  for Retry. **Pause** / **Resume** while downloading; **Download in background** downloads gently and installs only
  when you press **Install now**. When the new version is already on this computer, nothing is downloaded at all.

Progress is a list of events on the server (`selfupdate.progress(since=seq)`): the page follows
`GET /live/update/stream` (Server-Sent Events, the job snapshot after each event) and falls back to polling
`GET /live/update/progress?since=n`. `POST /live/update {"resume": true}` is Retry. The texts are built by
`khordegir/live_ui/update_view.js` (pure functions, tested by `desktop/test/update.test.js`).

## What happens

1. **Your work first.** Uncommitted changes (including new files) are put aside with `git stash push -u`
   (message `khordegir-update <time>`) and put back afterwards.
2. **Check + download**: `git ls-remote` (which commit GitHub has), then `git fetch --progress origin` with the 30 s
   stall watchdog. Offline → "could not reach GitHub … nothing was changed". **Verify**: the downloaded branch is the
   commit GitHub announced and moves forward cleanly; only then are your changes put aside (step 1).
3. **Fast-forward only**: the current branch moves to `origin/<branch>` (or `origin/master` when the branch has no
   upstream). If this copy has commits of its own that are not on GitHub, nothing is changed and the message says so.
   A detached checkout or a merge/rebase in progress is refused.
4. **Only what changed is reinstalled**: `package.json` / `package-lock.json` → `npm install` at the repo root;
   `desktop/package*.json` → `npm install` in `desktop/`; `khordegir-studio/requirements*.txt` / `pyproject.toml` →
   `python -m khordegir setup`; JavaScript changes → `npm run build` (the syntax check).
5. **Rollback**: if an install or the build fails, the checkout goes back to the previous commit
   (`git reset --keep`), the previous dependencies are reinstalled, and your stashed work is put back.
6. **Your changes back**: `git stash apply`. If they clash with the update, the updated version stays and your changes
   remain in the stash (named in the message) — nothing is lost (`git stash list`, `git stash apply`).
   **Episode status and YouTube links are always kept**: before the update the Studio takes a snapshot of every
   playlist (statuses, links, upload receipts) and afterwards merges it back forward-only, so an update whose copy of
   a playlist is older — or a clash that leaves your changes in the stash — can never move an episode back to
   *scripted* or drop a published link. The upload receipts (`videos/<slug>/youtube-upload.json`) are git-ignored, so
   the update never stashes or cleans them away ([episode-status.md](episode-status.md)).
7. **Restart (yours) and what changed**: when you press Restart now, the desktop app relaunches itself; in a browser the
   Studio server restarts and the page reloads. Nothing restarts on its own. The next start shows the list of new commits once.
   While a take records it is refused; while an **export** runs you are asked first (the job, step, % and ETA) and can
   choose **Restart when finished** — it then restarts by itself as soon as the export ends (App → Cancel “Restart when
   finished” drops it). **Update now** is held back the same way (*update when finished*), because the checkout must not
   change under a running export.

## Uploads go on through an update

YouTube uploads of Export → Upload + schedule run in the **background uploader** (`khordegir upload-worker`, see
`docs/resumable-jobs.md`): a detached process that runs a **pinned copy** of the code (`~/.khordegir/upload-queue/code/
<hash>/`), so an update — automatic or Update now — and the restart after it neither stop an upload nor swap its files
mid-run. The automatic update and Restart now do not wait for them; the restarted Studio shows the upload again with its
live progress. (An upload started from Channel → Publish to YouTube… still runs inside the Studio and holds back an
update / restart like an export.)

The installed AppImage / .deb is not a git checkout: it says so and is updated by installing the new release.

## Exports and uploads during an update

Exports and uploads run in the background workers (`docs/resumable-jobs.md`), each from a snapshot of the code taken
when it was queued, so **Update now** and **Restart now** no longer wait for them: the checkout changes, the Studio
restarts, and the running jobs keep their own copy; the new Studio re-attaches to them. Only a job still running inside
the Studio (`KHORDEGIR_EXPORT_WORKER=0` / `KHORDEGIR_UPLOAD_WORKER=0`, Channel → Publish) is guarded as before.
