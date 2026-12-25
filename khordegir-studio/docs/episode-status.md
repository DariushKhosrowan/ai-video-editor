# Episode status and YouTube links: forward only, never lost

**The rule (PRINCIPLES #31):** an episode's status only ever moves forward, and a published episode's link is never
removed or replaced. Writing a new episode never rewrites the other episodes.

```
planned  <  scripted  <  recorded  <  exported  <  published
```

## Why this exists (the bug, 2026-12-25)

> "When I publish a video and ask Hark to write new episodes, it overwrites all of them as 'scripted' and removes the
> links of the published videos."

What happened, in plain words:

1. Publishing at home wrote `published` + the link into `playlists/<series>.yaml` on the owner's computer. The old
   writer rewrote the **whole file** (new header comment, description re-wrapped), so a one-line change became a
   whole-file change that was never committed.
2. The AI that writes new episodes works on its own copy of the repository, which still said `scripted` for every
   episode. It edited the same file (and the series plan's status prose) and pushed it.
3. When the Studio updated itself, the owner's uncommitted file clashed with the AI's version. The updater keeps the
   new version and puts the owner's changes aside in a git stash — and the `git clean` after the clash also removed the
   untracked upload receipts. From the owner's side: every episode back to `scripted`, every link gone.

Nothing in the tools stopped a write from moving an episode back or dropping a link, and the instructions told the AI to
"set the playlist episode to scripted" by editing the files.

## How it works now

| Piece | What it does |
|---|---|
| `playlists/<series>.yaml` | **The one source of truth** for each episode's `status`, `url`, `video_id`, `publish_at`, `published_at` (and `youtube_title` when the title on YouTube differs). |
| `khordegir/episode_status.py` | The rules: `merge_episode` / `merge_playlist` (forward-only merge, protected fields), `problems` (what a change would lose), upload-receipt evidence, the generated Markdown table. |
| `playlists.save()` | Every write — CLI, Studio, publish, `new`, `finish`, export — merges with the file on disk first, then changes **only the lines of what changed** (other episodes stay byte for byte, the hand-written header and description untouched). A stale rewrite of the whole list cannot move an episode back, clear a link, or drop an episode (it is kept, with a warning). |
| `playlists.set_status()` | Adds to or advances ONE episode. Moving back or replacing a published link raises `DowngradeRefused` unless `force`. |
| `videos/<slug>/youtube-upload.json` | The upload receipt `khordegir publish` writes. Machine-local and **git-ignored**, so an update never stashes or cleans it away. Every `load()` reads it: an episode with a receipt shows as published with its link even if the YAML is stale. `playlist sync` writes it back into the YAML. |
| Studio update (`selfupdate.py`) | Takes a snapshot of every playlist before the update and merges it back forward-only afterwards (also after a stash clash or a rollback). Its log says "episode status kept: …". |
| `playlists/<series>.md` | The status table between `<!-- episode-status:begin … -->` and `<!-- episode-status:end -->` is **generated** from the YAML on every save / `playlist sync`. The rest of the plan is prose and never carries a status. |
| Master prompt / channel context | Tells every AI the statuses and links are read-only for it, and to change only its own episode with the command below. |

Automatic moves: `khordegir new --from` → scripted · `khordegir finish` (a take) → recorded · a full-length export →
exported · `khordegir publish` (upload done) → published + `url`, `video_id`, `publish_at`, `published_at`.

## Commands

```bash
# add or advance ONE episode (never touches the others; refuses to go back)
python3 -m khordegir playlist status <playlist> <slug> scripted
python3 -m khordegir playlist status <playlist> <slug> published --url https://youtu.be/XXXXXXXXXXX   # uploaded by hand
python3 -m khordegir playlist add <playlist> <slug>                     # a new episode (scripted when its folder exists)

# receipts → YAML, regenerate the tables in playlists/*.md (safe any time)
python3 -m khordegir playlist sync

# before committing a playlist change: what would be lost compared with git (exit 1 on any problem)
python3 -m khordegir playlist check            # against HEAD
python3 -m khordegir playlist check --against origin/master

# a deliberate fix (a wrong link, an episode marked published by mistake)
python3 -m khordegir playlist status <playlist> <slug> recorded --force
python3 -m khordegir playlist remove <playlist> <slug> --force        # a recorded/published episode needs --force
```

In the Studio, **Channel → Playlists…** uses the same rules: the status select can only move an episode forward
(the back end refuses a downgrade unless the request says `force`), and pasting a link records its video id.

## Rules for an AI (or anyone) writing episodes

1. Never regenerate or rewrite `playlists/*.yaml`, and never edit the generated table in `playlists/*.md`.
2. Change only the episode you are working on, with `playlist add` / `playlist status`.
3. Never set another episode's status, never clear or change a `url` / `video_id`.
4. Run `python3 -m khordegir playlist check` before committing; it must print "no episode moved back, no link lost".
5. When the owner says an episode is published, record it with `playlist status … published --url …` and commit it,
   so every copy of the repository knows.

## Tests

`tests/test_episode_status.py`: the merge rules, the byte-for-byte writer, refusal of downgrades and link replacement,
the regression "publish ep 1, then add ep 7 from an older copy" (ep 1 stays published with its link), receipt healing +
`playlist sync` + the generated table, snapshot/restore, `playlist check` against git, and a real Studio self-update
whose stash clashes on the playlist file (ep 1 stays published, the update's new episode is there too).
