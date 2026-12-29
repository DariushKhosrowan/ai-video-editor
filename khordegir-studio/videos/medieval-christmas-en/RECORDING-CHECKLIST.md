# What Christmas Was Really Like for Medieval Peasants (Mazda Podcast, calm history): recording checklist

Presenter is **hidden** (voice only): you record **narration only**; the deck plays the pictures with slow moves and soft fades.
Open: `cd khordegir-studio && python3 -m khordegir live videos/medieval-christmas-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a second screen or phone. **One key = next beat**
(Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] If you change any wording, change it in `process/beats.py` (never in `video.yaml`), run `python3 process/gen_en.py`,
      then `python3 -m khordegir lint videos/medieval-christmas-en` (must stay **0 errors**; the 4 "opening shot > 5 s"
      WARNs are intended for the calm edit). Any new fact needs a line in `FACT-AUDIT.md`.
- [ ] Quiet room, evening if possible (the voice relaxes). Mic 15–20 cm, pop filter, a little closer and softer than
      usual; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `mazda-media`), a slow scroll or one beat per key.
- [ ] Warm up by reading the welcome (beat 1) and the close (beat 33) out loud twice.
- [ ] If Chromium fails to start (missing system libs): `sudo python3 -m playwright install-deps chromium`.

## Pace and delivery (calm format)
- **Slow, soft, low.** Target **~110 wpm**: 1,447 words + marked pauses ≈ **14:09**. The hard limit is **15:00**.
  Beats 1–3 should take about 70 s together; if they take under 55 s you are rushing.
- **Pauses are part of the script.** `[pause 1s]` / `[pause 2s]` = real silence of that length. Don't fill them, don't
  shorten them. Breathe in the pauses.
- Press Next on the **last word** of each beat, then let the fade carry you.
- Even, warm rhythm. No "announcer" lift, no dramatic stress, no hype. Smile on the welcome ("settle in") and the close.
- The narration **never mentions sleep or tiredness**; please don't ad-lib any (no "relax and drift off", "close your eyes").
- Keep the hedges exactly as written: "probably", "in some places", "on some manors", "often", "In time",
  "Not every small parish managed all three". They are what the fact audit signed off.

## Words to get right
- Numbers: "six or seven hundred years ago", "the twelve hundreds" (1200s), "thirteen fourteen" (1314), "the fourteen
  hundreds" (1400s), "fourteen thirteen" (1413), "the late eight hundreds", "the fourteen nineties", "the sixteen hundreds",
  "the seventeen hundreds", "four pence", "the sixth of January".
- Names and places: Glastonbury (GLASS-tun-bree) · North Curry (North CURR-ee, Somerset) · Bleadon (BLEE-dun) ·
  Durham (DURR-um) · John Stow (rhymes with "go") · Robert Herrick · King Alfred · Henry the Seventh · Candlemas
  (CAN-dl-muss) · Epiphany (ih-PIFF-uh-nee) · Advent · pottage (POT-ij) · wassailers (WOSS-ul-ers) · mumming · holm (home).
- The carol (beat 11): read the old lines plainly, almost sung under the breath: "Holly stands in the hall, fair to behold
  … Ivy stands outside the door, and she is sore a-cold."
- Beat 20 (the brushwood): a small smile on "his greens would be served raw". Gentle, not a punchline.

## Energy map (all low; the differences are small)
| Beats | Chapter | Feel |
|---|---|---|
| 1–2 | Welcome | 4/10, warm, unhurried; smile on "settle in" |
| 3–8 | I · The longest night | 3/10, hushed, wintry; slow on the hearth (4–5) |
| 9–15 | II · Getting the house ready | 4/10, gentle interest; light on the carol (11), honest on the Yule log (12–13) |
| 16–22 | III · Christmas Day | 4/10, candlelit; a little brighter for the dinner (19–21), then quiet on the walk home (22) |
| 23–28 | IV · Twelve days of rest | 4/10, easy and companionable; slow on "fire, and food, and company" (28) |
| 29–33 | V · Back to the plough | 3/10, settling; slowest of all on 32–33; the thank-you is soft and sincere |

## Keep it ≤ 15:00
- Check the take length before finishing. If it runs over 15:00, cut **beat 22** ("Picture the hall…", ≈ 21 s) first,
  then **beat 28** ("In the village, the holiday was simpler…", ≈ 23 s): together ≈ 44 s. Both are mood beats with no
  fact, so the audit is unaffected. Cut them in `process/beats.py`, regenerate, re-lint, and re-time the chapters in PLAN.md.
- Never cut by speeding up or by shortening the pauses.

## After recording
- [ ] Finish with the music bed (from `video.yaml` → `music:`):
      `python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`
      The bed should sit around -30 LUFS, felt more than heard; if any word is masked, lower it (e.g. `--music-level -16`), never duck it.
- [ ] Listen to the first 2 minutes and the last minute on headphones at low volume: no clicks, no breaths louder than words.
- [ ] Re-time the five chapter timestamps in PLAN.md from the real take; total must stay ≤ 15:00.
- [ ] Upload with thumbnail A, the title, description (sources, image credits, music credit), tags and pinned comment from PLAN.md;
      schedule **Wed 23 Dec 2026, 20:00 GMT**.
