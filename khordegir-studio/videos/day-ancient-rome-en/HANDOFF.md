# HANDOFF — day-ancient-rome-en (package complete 2026-12-24; only the recording is left)

Series: **A Day in the Ancient World | Calm History**, Episode 1 (plan and episode list: `playlists/a-day-in-the-ancient-world.md`).

## Done
- Narration: `process/beats.py` — 33 beats, 1,528 words, est. **14:49** at 110 wpm incl. pauses. Never mentions sleep.
- `FACT-AUDIT.md`: F1–F18, anchor Letter 9.36 read in full; 2 wordings softened (lararium offerings; Calpurnia, Letter 4.19).
- Pictures: 23 real Wikimedia Commons pictures (no AI), graded by `process/images.py` (cached originals, `img/hd/` for
  traverses), 2 PD/CC0 clips (candle, hearth fire) reused from medieval-christmas-en; `img/LICENSES.md` with dates and origins.
  Three Alma-Tadema bath paintings were dropped on purpose (nudity, advertiser-friendly).
- Camera: `process/visuals.py` (calm cinema). `video.yaml` / `script.md` / `prompter/` by `process/gen_en.py`;
  lint **0 errors, 0 warnings**.
- `PLAN.md`: title + 3 alternatives, 2 thumbnails, description (chapters, sources, credits, music), tags, pinned comment,
  publish slot Sun 27 Dec 2026 20:00 UTC.
- `thumbnail.jpg` = thumbnails/thumb-A (Pillow fallback in `make_thumbs.py` when Chromium can't start).
- Playlist episode status: `scripted`.

## Hook pass (2026-12-24, owner: "make the hooks and script really interesting")
- Beat 1 is now a cold open on the most surprising true detail (thinking in the dark with the shutters closed, dictating from a carriage, reading aloud for digestion, a comic actor at dinner), then "the letter survived". Welcome moved to beat 2.
- Beat 26 gained the Elder's "we have lost more than ten lines" anecdote (Letter 3.5).

## Not done
- `preview/` stills contact sheet (`python3 -m khordegir stills videos/day-ancient-rome-en`) — needs Chromium.

## Left (owner)
1. Record the narration (`RECORDING-CHECKLIST.md`), finish with the music command in PLAN §6.
2. Re-time the chapter stamps from the real take; upload and schedule.

## Next episode
Ep 2 `day-deir-el-medina-en` (Egypt) — see the series plan §6; same pipeline (copy `process/` from this folder).
