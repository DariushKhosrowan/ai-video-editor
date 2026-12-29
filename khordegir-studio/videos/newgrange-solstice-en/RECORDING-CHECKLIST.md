# Newgrange and the Winter Sun (Mazda Podcast, calm history): recording checklist

Presenter is **hidden** (voice only): record **narration only**; the deck plays the pictures with slow moves and soft fades.
Open: `cd khordegir-studio && python3 -m khordegir live videos/newgrange-solstice-en`
-> `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a second screen or phone. **One key = next beat**
(Right / Space / PageDown). `F` = flag a slip, then re-record that beat. Paper copy: `script.md` (same text, timestamps).

## Before you hit Record
- [ ] If you change any wording, change it in `process/beats.py` (never in `video.yaml`), run `python3 process/gen_en.py`,
      then `python3 -m khordegir lint videos/newgrange-solstice-en` (must stay **0 errors**; the "opening shot > 5 s" and
      picture-reuse WARNs are intended for the calm edit). Any new fact needs a line in `FACT-AUDIT.md`.
- [ ] Quiet room, evening if possible. Mic 15-20 cm, pop filter, a little closer and softer than usual; 10 s of room tone first.
- [ ] Studio -> Record -> Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Prompter: large font, mirror OFF, **LTR**, one beat per key.
- [ ] Warm up with the welcome (beat 1) and the close (beat 35) read aloud twice.

## Pace and delivery (calm format)
- **Slow, soft, low voice, about 110 words a minute.** 1,450 words + marked pauses = about **14:20**. Hard limit **15:00**.
  The first three beats should take about a minute and a quarter together; under a minute means you are rushing.
- **Pauses are part of the script.** `[pause 1s]` / `[pause 2s]` = real silence. Don't fill them, don't shorten them.
  **Keep your breaths**: breathe audibly-softly in the pauses; do not edit them out.
- Press Next on the **last word** of each beat, then let the fade carry you.
- Even, warm rhythm. No announcer lift, no dramatic stress. Smile on "comfortable place" and the final "keep warm, and be well".
- The narration never mentions sleep or tiredness. Don't ad-lib any ("drift off", "close your eyes").
- Keep the hedges as written ("likely", "one estimate", "some scholars", "an idea, and no more than that"); they are what the fact audit signed off.

## Words to get right
- Newgrange (new-GRAYNJ) · Boyne (boyn) · Brú na Bóinne (broo na BOH-nya) · Knowth (nowth, rhymes with "mouth") · Dowth (rhymes with "mouth").
- grianstad (GREE-an-stad) · Tuatha Dé Danann (TOO-a-ha day DAN-an) · the Dagda (the DAG-da) · Boann (BO-an) · Aengus (ENG-us).
- Edward Lhwyd (LLOO-id; "Lh" like Welsh "ll", or just say "Lloyd") · Michael O'Kelly · Wicklow (WICK-low) · Mourne (morn).
- Dates: "about three thousand two hundred B.C.", "sixteen ninety-nine", "nineteen sixty-two to nineteen seventy-five",
  "the twenty-first of December, nineteen sixty-seven", "two thousand and twenty-six".
- Beats 17-18 (the light): slowest of all. Let "A thin line of gold slips through the opening" sit in its pause.
- Beats 24-27: the legend. Say "legends" clearly: it is a story, not a record.

## After recording
- Finish with the music (PLAN section 6 command), listen to the first and last minute, check the bed sits well under the voice (about -30 LUFS).
- Re-time the chapter stamps in the description from the real take.
