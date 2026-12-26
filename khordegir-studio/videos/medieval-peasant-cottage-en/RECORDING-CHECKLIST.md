# Inside a Medieval Peasant Cottage (Mazda Podcast, calm history): recording checklist

Presenter is **hidden** (voice only): you record **narration only**; the deck plays the pictures with slow moves and soft fades.
Open: `cd khordegir-studio && python3 -m khordegir live videos/medieval-peasant-cottage-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a second screen or phone. **One key = next beat**
(Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] If you change any wording, change it in `process/beats.py` (never in `video.yaml`), run `python3 process/gen_en.py`,
      then `python3 -m khordegir lint videos/medieval-peasant-cottage-en` (must stay **0 errors, 0 warnings**). Any new fact
      needs a line in `FACT-AUDIT.md`.
- [ ] Quiet room, evening if possible. Mic 15–20 cm, pop filter, a little closer and softer than usual; 10 s of room tone.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `mazda-media`), one beat per key.
- [ ] Warm up by reading the welcome (beats 1–2) and the close (beat 32) out loud twice.

## Pace and delivery (calm format)
- **Slow, soft, low.** Target **~110 wpm**: 1,384 words + marked pauses ≈ **13:31**. The hard limit is **15:00**.
  Beats 1–2 should take about 70 s together; if they take under 55 s you are rushing.
- **The hook (beats 1–2):** open the door slowly (latch, dim room, woodsmoke, the cow in the yard), then ask "So what was it
  really like to live here…?" gently, as a real question. No dramatic lift.
- **Pauses are part of the script.** `[pause 1s]` / `[pause 2s]` = real silence. Don't fill or shorten them.
- Press Next on the **last word** of each beat, then let the fade carry you.
- The narration **never mentions sleep or tiredness**; please don't ad-lib any (no "drift off", "close your eyes", "bedtime").
- Keep the hedges exactly as written: "often", "in some houses", "In parts of the Midlands, it seems", "about forty",
  "probably bought in the market town". They are what the fact audit signed off.

## Words to get right
- Numbers: "about fifteen metres long and six metres wide", "the eleven hundreds", "the early thirteen hundreds", "the early
  fifteen hundreds", "about forty", "thirteen thirty five", "a hundred and eleven trees", "fifteen miles", "four separate times".
- Words and places: Wharram Percy (WORR-um PER-see) · toft · croft · crucks (KRUKS) · wattle and daub (WOT-ul, DAWB) · cob ·
  Mapledurham (MAY-pl-DUR-um) · Staxton (STAX-tn) · bantam · spindle whorl (WURL) · jew's harp · Hound Tor · Dartmoor.
- Beat 28 (buzz bones): a small smile; "and hums" softly.

## Energy map (all low; the differences are small)
| Beats | Chapter | Feel |
|---|---|---|
| 1–6 | Welcome + I · A house in its yard | 4/10, close and curious; opening the door |
| 7–12 | II · Timber, clay and thatch | 4/10, quiet admiration for the carpenters |
| 13–19 | III · The hall and the chamber | 4/10, homely; tender on the patched shoe (19) |
| 20–24 | IV · The animals | 4/10, a small smile on the knee-high sheep (22) |
| 25–31 | V · Evening at home | 3/10, settling; slowest of all on 30–31; the thank-you soft and sincere |

## Keep it ≤ 15:00
- There is about 90 s in hand (est. 13:31). If the take runs over 15:00, cut **beat 30** ("So the evening settles…", ≈ 26 s):
  a mood beat with no fact, so the audit is unaffected. Cut them in
  `process/beats.py` and `process/visuals.py`, regenerate, re-lint, and re-time the chapters in PLAN.md.
- Never cut by speeding up or by shortening the pauses.

## After recording
- [ ] Finish with the music bed (from `video.yaml` → `music:`):
      `python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`
- [ ] Listen to the first 2 minutes and the last minute on headphones at low volume: no clicks, no breaths louder than words.
- [ ] Re-time the five chapter timestamps in PLAN.md from the real take; total must stay ≤ 15:00.
- [ ] Upload with thumbnail A, the title, description, tags and pinned comment from PLAN.md; schedule **Wed 30 Dec 2026, 20:00 UTC**.
