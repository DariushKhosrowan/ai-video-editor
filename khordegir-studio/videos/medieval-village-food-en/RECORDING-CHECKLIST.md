# What Medieval Villagers Ate Through the Year (Mazda Podcast, calm history): recording checklist

Presenter is **hidden** (voice only): you record **narration only**; the deck plays the pictures with slow moves and soft fades.
Open: `cd khordegir-studio && python3 -m khordegir live videos/medieval-village-food-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a second screen or phone. **One key = next beat**
(Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] If you change any wording, change it in `process/beats.py` (never in `video.yaml`), run `python3 process/gen_en.py`,
      then `python3 -m khordegir lint videos/medieval-village-food-en` (must stay **0 errors, 0 warnings**). Any new fact
      needs a line in `FACT-AUDIT.md`.
- [ ] Quiet room, evening if possible. Mic 15–20 cm, pop filter, a little closer and softer than usual; 10 s of room tone.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `mazda-media`), one beat per key.
- [ ] Warm up by reading the welcome (beats 1–2) and the close (beat 32) out loud twice.

## Pace and delivery (calm format)
- **Slow, soft, low.** Target **~110 wpm**: 1,419 words + marked pauses ≈ **13:59**. The hard limit is **15:00**.
  Beats 1–2 should take about 70 s together; if they take under 55 s you are rushing.
- **The hook (beats 1–2):** let the smells land (woodsmoke, leeks, warm bread), then ask "What was in that pot?" softly,
  with a real 1 s pause, and the second question as a slow invitation. No dramatic lift.
- **Pauses are part of the script.** `[pause 1s]` / `[pause 2s]` = real silence. Don't fill or shorten them.
- Press Next on the **last word** of each beat, then let the fade carry you.
- The narration **never mentions sleep or tiredness**; please don't ad-lib any (no "drift off", "close your eyes", "bedtime").
- Keep the hedges exactly as written: "may have given … about four fifths", "on paper, about half the days of the year",
  "In many villages", "some of it barley", "on the whole, ate better". They are what the fact audit signed off.

## Words to get right
- Numbers: "thirteen hundred", "four fifths", "thirteen thirty", "eight times cheaper", "the twelve hundreds", "the fourteen
  hundreds", "nearly a gallon", "the thirteen forties", "the eleventh of November", "forty days".
- Words: pottage (POT-ij) · maslin (MAZ-lin) · leek-tun (LAY-ock-toon) · Leighton (LAY-tn) · Laughton (LAW-tn) · whey (WAY) ·
  Assize (uh-SIZE) · stockfish · Sedgeford (SEDGE-ferd) · Lawling (LAW-ling) · Martinmas (MAR-tin-muss) · Luttrell (LUT-rul).
- Beat 25 (the Essex menu): read the two meals slowly, like a list read aloud from an old book.

## Energy map (all low; the differences are small)
| Beats | Chapter | Feel |
|---|---|---|
| 1–7 | Welcome + I · Daily bread | 4/10, warm; the questions in beat 2 gentle and curious |
| 8–14 | II · The pottage pot | 4/10, homely; a smile on the leek-tun (12) |
| 15–20 | III · A cup of ale | 4/10, companionable |
| 21–28 | IV · Fish days and harvest | 4/10; a little brighter for the harvest meals (24–26) |
| 29–34 | V · Martinmas | 3/10, settling; slowest of all on 33–34; the thank-you soft and sincere |

## Keep it ≤ 15:00
- There is about a minute in hand (est. 13:59). If the take runs over 15:00, cut **beat 32** ("As the year ends, the stores
  are full again…", ≈ 25 s) first: a mood beat with no fact, so the audit is unaffected. Cut them in
  `process/beats.py` and `process/visuals.py`, regenerate, re-lint, and re-time the chapters in PLAN.md.
- Never cut by speeding up or by shortening the pauses.

## After recording
- [ ] Finish with the music bed (from `video.yaml` → `music:`):
      `python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`
- [ ] Listen to the first 2 minutes and the last minute on headphones at low volume: no clicks, no breaths louder than words.
- [ ] Re-time the five chapter timestamps in PLAN.md from the real take; total must stay ≤ 15:00.
- [ ] Upload with thumbnail A, the title, description, tags and pinned comment from PLAN.md; schedule **Mon 28 Dec 2026, 20:00 UTC**.
