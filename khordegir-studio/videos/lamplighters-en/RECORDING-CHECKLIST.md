# The Lamplighters (Mazda Podcast, calm history): recording checklist

Presenter is **hidden** (voice only): record **narration only**; the deck plays the pictures with slow moves and soft fades.
Open: `cd khordegir-studio && python3 -m khordegir live videos/lamplighters-en`
-> `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a second screen or phone. **One key = next beat**
(Right / Space / PageDown). `F` = flag a slip, then re-record that beat. Paper copy: `script.md` (same text, timestamps).

## Before you hit Record
- [ ] If you change any wording, change it in `process/beats.py` (never in `video.yaml`), run `python3 process/gen_en.py`,
      then `python3 -m khordegir lint videos/lamplighters-en` (must stay **0 errors**; the "opening shot > 5 s" WARNs are intended for the calm edit). Any new fact needs a line in `FACT-AUDIT.md`.
- [ ] Quiet room, evening if possible. Mic 15-20 cm, pop filter, a little closer and softer than usual; 10 s of room tone first.
- [ ] Studio -> Record -> Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Prompter: large font, mirror OFF, **LTR**, one beat per key.
- [ ] Warm up with the welcome (beat 1) and the close (beat 35) read aloud twice.

## Pace and delivery (calm format)
- **Slow, soft, low voice, about 110 words a minute.** 1,476 words + marked pauses = about **14:28**. Hard limit **15:00**.
  The first two beats should take about a minute together; under 50 seconds means you are rushing.
- **Pauses are part of the script.** `[pause 1s]` / `[pause 2s]` = real silence. Don't fill them, don't shorten them.
  **Keep your breaths**: breathe softly in the pauses; do not edit them out.
- Press Next on the **last word** of each beat, then let the fade carry you.
- Even, warm rhythm. No announcer lift, no dramatic stress. Smile on "somewhere warm" and on the final "keep warm, and be well".
- The narration never mentions sleep or tiredness. Don't ad-lib any ("drift off", "close your eyes").
- Keep the hedges as written ("the date usually given", "The London Museum says", "thought to be", "hold it lightly, as a story"); the fact audit signed off those.
- Beat 9 (the lamplighter): say "we will **imagine** a lamplighter" clearly: he is a composite, not a real person.
- Beat 18 (Murdoch's bladder lantern): it is a **story**; keep the smile and the pause after "as a story".

## Words to get right
- Redruth (red-ROOTH) · Cornwall · Boulton and Watt (BOHL-tun) · Soho (SOH-hoh) · Lowther (LOW-ther, "low" as in "slow") · Winsor (WIN-zer) · Carlton House · St James's Park · Pall Mall (pal mal, or pell mell: either is fine; be consistent) · Clegg · Hallowtide · Candlemas · Wrocław (VROTS-wahf) · Zagreb (ZAH-greb) · Prague (prahg).
- Dates: "fourteen seventeen", "seventeen sixteen", "seventeen thirty-three", "seventeen ninety-two", "eighteen oh two", "the fourth of June, eighteen oh seven", "the end of eighteen thirteen", "eighteen fifteen", "nineteen thirties", "the nineteen fifties".
- Beats 23-24 (the lit wall, the crowd): slowest of all. Let "A whole row of small flames glowed along the wall" sit in its pause.

## After recording
- Finish with the music (PLAN section 6 command), listen to the first and last minute, check the bed sits well under the voice (about -30 LUFS).
- Re-time the chapter stamps in the description from the real take.
