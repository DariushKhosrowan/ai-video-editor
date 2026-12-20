# Handoff — playlists, YouTube publish, channel.yaml + master prompt (branch `playlists`, 2026-12-21)

Pushed early because the owner ran low on credits. No PR yet. Base: master f1490c6.

## Done (code + tests, `tests/test_playlists_publish.py` 22/22 pass; the other suites checked so far pass)
- **Playlists**: `khordegir/playlists.py` holds the YAML model (`playlists/<slug>.yaml`, planned episodes need no folder, status planned→scripted→recorded→published + url/publish_at/video_id), export text, and `compile` (2 s xfade/acrossfade, scale/pad to the first episode's size, silent audio for clips with no sound, the `sleep` bed via music.mix when no episode has music, `.chapters.txt`, missing renders skipped with a warning).
- **CLI** (`khordegir/publish_cli.py`, wired in cli.py): `playlist new|list|show|add|remove|move|status|export|compile`, `publish [--dry-run|--kit|--when|--video]`, `youtube login|logout|whoami`, `prompt --context [--episode]`, and `new` with no `--from`, which writes `videos/<next planned>/PROMPT.md`.
- **Automatic status updates**: `new --from` sets the episode to scripted, `finish` sets it to recorded, and `publish` sets it to published with the URL. Status only ever moves forward.
- **YouTube** (`khordegir/youtube.py`, standard library only): OAuth loopback sign-in with PKCE. The token is kept at `~/.khordegir/youtube-token.json` (KHORDEGIR_CONFIG_DIR), outside the repo. Upload is resumable (videos.insert) with categoryId 27, en/en, made for kids false, containsSyntheticMedia, private + publishAt and notifySubscribers. After upload it runs thumbnails.set (thumbnail resized to 1280×720 and kept under 2 MB), then creates the playlist once (its id is saved to the yaml) and runs playlistItems.insert. It also writes `youtube-upload.json`. Field sources, in order: video.yaml `youtube:` → metadata.json → PLAN.md (robust parser) → channel.yaml. Music credits come from `*.music-credits.txt` and image credits from `img/LICENSES.md`. There are limit checks, an upload kit, and `validate_block()` for the AI's youtube block.
- **channel.yaml**: Mazda Media profile, default tags, cat 27, sleep music, description template, slots Mon/Wed/Fri/Sun 20:00 UTC. `channel.next_free_slot()` skips slots already taken in the playlists or in youtube-upload.json.
- **Master prompt**: `catalog.py` has a CONTEXT placeholder and a full `youtube:` block in the VIDEO.YAML shape. `prompt_with_context()` fills in the channel, the playlists, this episode and the next free slot. `/quest/prompt` (Copy master prompt) serves the filled version. MASTER-PROMPT.md and quest.html have been regenerated.
- **Studio**: a new **Channel** menu with Playlists… (reorder by drag or ▲▼, status select, 📂 open folder, Copy export text, add planned episode) and Publish to YouTube… (editable fields with counters, thumbnail preview, checks, Copy per field, Dry run / Write upload kit / Upload with progress and link). Back end is in `khordegir/live_publish.py`, routes in live.py (`/live/playlists*`, `/live/publish*`, `/live/youtube`).
- Seed playlist `playlists/calm-medieval-life.yaml` with 5 titles (Christmas = scripted, 4 planned).
- **Policy finding** (Google revision history, 2 Nov 2026): uploads from unverified API projects are **no longer locked to private**, so no audit is needed for that. Since 1 Jun 2026, videos.insert has its own quota bucket of 100 calls/day at 1 unit each. The other calls come from the 10,000 units/day pool: thumbnails.set 50, playlists.insert 50, playlistItems.insert 50. An OAuth app in Testing mode gets refresh tokens that expire after 7 days.

## Finished (2026-12-21, second pass)
- `docs/youtube-publish.md`: GCP project → YouTube Data API v3 → OAuth consent screen (External, Testing, test user) → Desktop OAuth client → `khordegir youtube login --client-secret <file>`. It also covers channel.yaml, playlists, automatic status, the master prompt's `youtube:` block, the publish flow, and the policy and quota findings with links (re-checked against Google's pages on 2026-12-21).
- README section listing the new commands, and a **Publishing** line in the PRINCIPLES.md calm section.
- `paidProductPlacementDetails.hasPaidProductPlacement: false` is now sent on upload. Since 2026-11-16 it no longer defaults to false (revision history). A test covers it.
- studio-features.json now has rows for channel.playlists / channel.publish, and STUDIO-FEATURES.md has a section for them.
- The full test suite was run (see the PR description).

## Still open
- Screenshot check of the Playlists / Publish dialogs (not done; the inventory test covers that the elements exist).
- Owner: create the Google Cloud OAuth client and run `khordegir youtube login` once (docs/youtube-publish.md §1).
