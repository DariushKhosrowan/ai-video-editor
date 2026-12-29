# How Medieval Peasants Got Through the Long Winter Nights (Mazda Podcast, calm history): recording checklist

Presenter is **hidden** (voice only): you record **narration only**; the deck plays the pictures with slow moves and soft fades.
Open: `cd khordegir-studio && python3 -m khordegir live videos/medieval-winter-nights-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a second screen or phone. **One key = next beat**
(Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] If you change any wording, change it in `process/beats.py` (never in `video.yaml`), run `python3 process/gen_en.py`,
      then `python3 -m khordegir lint videos/medieval-winter-nights-en` (must stay **0 errors, 0 warnings**). Any new fact
      needs a line in `FACT-AUDIT.md`.
- [ ] Quiet room, evening if possible. Mic 15–20 cm, pop filter, a little closer and softer than usual; 10 s of room tone.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `mazda-media`), one beat per key.
- [ ] Warm up by reading the welcome (beats 1–2) and the close (beat 32) out loud twice.

## Pace and delivery (calm format)
- **Slow, soft, low.** Target **~110 wpm**: 1,482 words + marked pauses ≈ **14:27**. The hard limit is **15:00**.
  Beats 1–2 should take about 70 s together; if they take under 55 s you are rushing.
- **The hook (beats 1–2):** paint the house in the snow first, then ask the question at the end of beat 2 ("So how did
  people fill all those long, dark hours…?") gently, as a real question, with the 2 s pause before it. No dramatic lift.
- **Pauses are part of the script.** `[pause 1s]` / `[pause 2s]` = real silence. Don't fill or shorten them.
- Press Next on the **last word** of each beat, then let the fade carry you.
- The narration **never mentions sleep or tiredness**; please don't ad-lib any (no "drift off", "close your eyes", "bedtime").
- Keep the hedges exactly as written: "In some villages", "One explanation, and it is only one", "Perhaps", "it seems",
  "We cannot know exactly", "Most readers think". They are what the fact audit signed off.

## Words to get right
- Numbers: "six or seven hundred years ago", "about sixteen hours", "after eight", "by four", "thirteen thirty",
  "thirteen seventy seven", "about a thousand years ago", "nearly a hundred", "the second of February".
- Names and places: Hound Tor (HOWND TOR) · Dartmoor (DART-mor) · firebote (FIRE-boat) · couvre-feu (koov-ruh-FUH) ·
  curfew · distaff (DISS-taff) · Luttrell (LUT-rul) Psalter (SAWL-ter) · Lincolnshire (LINK-un-sher) · pottage (POT-ij) ·
  Piers Plowman (PEERZ) · Exeter (EX-it-er) · merrills (MERR-ilz) · Candlemas (CAN-dl-muss).
- The riddle (beat 25): read it slowly, like a riddle told to a child: "A wonder happened on the way. [pause] Water became bone."
- Beat 20: "Thump, and thump." Soft and rhythmic, not loud.

## Energy map (all low; the differences are small)
| Beats | Chapter | Feel |
|---|---|---|
| 1–3 | Welcome + hook | 4/10, warm; the question in beat 2 is curious, not urgent |
| 4–7 | I · The early dark | 3/10, hushed, wintry; a little wonder at Hound Tor (7) |
| 8–14 | II · Fire and light | 4/10, close and intimate; the curfew cover (14) gentle and precise |
| 15–21 | III · Work by the hearth | 4/10, companionable; slow on the threshing rhythm (20) and the supper (21) |
| 22–28 | IV · Stories and games | 4/10, a small smile on Robin Hood (23) and the riddle (25) |
| 29–32 | V · Toward the light | 3/10, settling; slowest of all on 31–32; the thank-you soft and sincere |

## Keep it ≤ 15:00
- If the take runs over 15:00, cut **beat 19** ("The men's hands are busy too…", ≈ 19 s) first, then **beat 22**
  ("And when the work is put away…", ≈ 19 s): both are mood beats with no fact, so the audit is unaffected. Cut them in
  `process/beats.py` and `process/visuals.py`, regenerate, re-lint, and re-time the chapters in PLAN.md.
- Never cut by speeding up or by shortening the pauses.

## After recording
- [ ] Finish with the music bed (from `video.yaml` → `music:`):
      `python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`
- [ ] Listen to the first 2 minutes and the last minute on headphones at low volume: no clicks, no breaths louder than words.
- [ ] Re-time the five chapter timestamps in PLAN.md from the real take; total must stay ≤ 15:00.
- [ ] Upload with thumbnail A, the title, description, tags and pinned comment from PLAN.md; schedule **Fri 25 Dec 2026, 20:00 UTC**.
