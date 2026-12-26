# A Quiet Day Inside a Medieval Monastery (Mazda Podcast, calm history): recording checklist

Presenter is **hidden** (voice only): you record **narration only**; the deck plays the pictures with slow moves and soft fades.
Open: `cd khordegir-studio && python3 -m khordegir live videos/medieval-monastery-day-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a second screen or phone. **One key = next beat**
(Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] If you change any wording, change it in `process/beats.py` (never in `video.yaml`), run `python3 process/gen_en.py`,
      then `python3 -m khordegir lint videos/medieval-monastery-day-en` (must stay **0 errors, 0 warnings**). Any new fact
      needs a line in `FACT-AUDIT.md`.
- [ ] Quiet room, evening if possible. Mic 15–20 cm, pop filter, a little closer and softer than usual; 10 s of room tone.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `mazda-media`), one beat per key.
- [ ] Warm up by reading the welcome (beats 1–2) and the close (beat 32) out loud twice.

## Pace and delivery (calm format)
- **Slow, soft, low.** Target **~110 wpm**: 1,497 words + marked pauses ≈ **14:42**. The hard limit is **15:00**.
  Beats 1–2 should take about 70 s together; if they take under 55 s you are rushing.
- **The hook (beats 1–2):** paint the bell, the stair and the lamps first, then ask "Why would anyone choose to begin every
  day like this…?" gently, as a real question, and let the 2 s pause after it breathe. No dramatic lift.
- **Pauses are part of the script.** `[pause 1s]` / `[pause 2s]` = real silence. Don't fill or shorten them.
- Press Next on the **last word** of each beat, then let the fade carry you.
- The narration **never mentions sleep or tiredness**; please don't ad-lib any (no "drift off", "close your eyes", "bedtime").
- Keep the hedges exactly as written: "about six hundred and forty", "perhaps around two in the morning", "about seventy
  three metres", "about five hours", "where a detail belongs to another abbey". They are what the fact audit signed off.

## Words to get right
- Numbers: "more than eight hundred and fifty years ago", "eleven thirty two" (1132), "ten ninety eight" (1098), "the five
  hundreds", "the early eleven sixties", "six hundred and forty", "seventy three metres", "thirty five steps", "one hundred and
  fifty psalms", "one hundred and twenty seven", "fifteen thirty eight" (1538).
- Names and places: Rievaulx (REE-voh) · Cistercian (sis-TER-shun) · Cîteaux (see-TOH) · Aelred (AIL-red) · Hexham (HEX-um) ·
  Vigils · Lauds (LAWDZ) · Prime · Terce (TURSE) · Sext · None (NOHN) · Vespers · Compline (COM-plin) · lavatorium
  (lav-uh-TOR-ee-um) · refectory (rih-FEC-tuh-ree) · Eadwine (AY-uh-dwin) · granges (GRAYN-jiz).
- The list of offices (beat 12): slow, evenly spaced, like a quiet count.

## Energy map (all low; the differences are small)
| Beats | Chapter | Feel |
|---|---|---|
| 1–5 | Welcome + I · The valley | 4/10; the question in beat 2 curious and warm |
| 6–11 | II · Before the dawn | 3/10, hushed, dark; softest on "Then, softly, they begin to sing" (9) |
| 12–21 | III · Morning in the cloister | 4/10, gentle interest; a small smile on Eadwine (19) |
| 22–28 | IV · Fire and bread | 4/10, warm by the fire; a smile on the signs for fish and honey (28) |
| 29–34 | V · The quiet hours | 3/10, settling; slowest of all on 32–34; the thank-you soft and sincere |

## Keep it ≤ 15:00
- This episode is close to the limit (est. 14:42). If the take runs over 15:00, cut **beat 9** ("The church is cold…",
  ≈ 20 s) first, then **beat 21** ("Rievaulx reared sheep…", ≈ 17 s); remove F18 from the beat map if 21 goes. Cut them in
  `process/beats.py` and `process/visuals.py`, regenerate, re-lint, and re-time the chapters in PLAN.md.
- Never cut by speeding up or by shortening the pauses.

## After recording
- [ ] Finish with the music bed (from `video.yaml` → `music:`):
      `python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`
- [ ] Listen to the first 2 minutes and the last minute on headphones at low volume: no clicks, no breaths louder than words.
- [ ] Re-time the five chapter timestamps in PLAN.md from the real take; total must stay ≤ 15:00.
- [ ] Upload with thumbnail A, the title, description, tags and pinned comment from PLAN.md; schedule **Sun 27 Dec 2026, 20:00 UTC**.
