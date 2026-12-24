# HANDOFF — day-tenochtitlan-en (package complete 2026-12-24; only the recording is left)

Series: **A Day in the Ancient World | Calm History**, Episode 6 (plan and episode list: `playlists/a-day-in-the-ancient-world.md`).

## Done
- Narration: `process/beats.py` — 30 beats, 1,543 words, est. **14:54** at 110 wpm incl. pauses. Never mentions sleep.
  Shape (distinct from Ep 1): opens on the market and the outsider's eye, then turns to the Mexica's own painted book for the
  family day; chapters: A market heard a league away · Morning on the lake · The great market · A child of the lake · Evening, and what remains.
- Hook (§4b): beat 1 is a cold open on Díaz's market (ch. 92): lake-algae cakes that taste like cheese, gold dust in clear
  quills, three judges, a hum heard more than a league away → "he wrote it down ... half a century later. And his book survived."
  Welcome is beat 2; the question ("what did people here actually do all day?") is beat 4. Delight beats in every chapter
  (breathing on the maize; "some gentlemen laugh at this"; the tortilla rations "someone ... counted"; fifty jugs of chocolate; the 1978 stone).
- Spanish eyewitness bias handled on screen (beats 3, 15, 17, 23) and in `FACT-AUDIT.md`; no gore (temple chapter of Díaz
  not used; conquest in one sentence; Codex punishments one general line, never in focus).
- `FACT-AUDIT.md`: F1–F19, anchor ch. 92 read in full (Maudslay tr.); softened: conch-shell hours ("by later accounts"),
  Cortés's 60,000, Codex patron and the pirate story, population deliberately not given.
- Pictures: 25 real Wikimedia Commons pictures (no AI), graded by `process/images.py` (cached originals, `img/hd/` for
  traverses and push-ins; new "frame" kind keeps small codex vignettes sharp), 2 PD/CC0 clips (candle, hearth) copied from Ep 1;
  `img/LICENSES.md` with dates and origins.
- Camera: `process/visuals.py` (calm cinema). `video.yaml` / `script.md` / `prompter/` by `process/gen_en.py`;
  lint **0 errors, 0 warnings** (`khordegir lint` rewrites `script.md` in the studio format, same as Ep 1).
- `PLAN.md`: title + 3 alternatives, 2 thumbnails, description (chapters, sources, credits, music), tags, pinned comment,
  publish slot Mon 4 Jan 2027 20:00 UTC (series order; dry-run decides).
- `thumbnail.jpg` = thumbnails/thumb-A (Pillow fallback in `make_thumbs.py`, Chromium unavailable).
- Playlist episode status: `scripted`.

## Not done
- `preview/` stills contact sheet (`python3 -m khordegir stills videos/day-tenochtitlan-en`) — needs Chromium.

## Left (owner)
1. Record the narration (`RECORDING-CHECKLIST.md`), finish with the music command in PLAN §6.
2. Re-time the chapter stamps from the real take; upload and schedule.

## Rebuild notes
- `process/images.py` uses the channel grade reference `videos/medieval-christmas-en/img/wm-bodley-feast.jpg` (as Ep 1).
- The museum model of the Tlatelolco market (`tn-market-model`) is a modern reconstruction (Mexican FoP, CC BY-SA 3.0); swap it
  if a reviewer prefers only historical images.
