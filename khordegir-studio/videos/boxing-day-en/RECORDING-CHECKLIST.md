# Boxing Day (English Convey): recording checklist

Presenter is **hidden** (voice only): you record **narration**, the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/boxing-day-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat.
Paper copy: `script.md` (same text, with timestamps). Also: `prompter/prompter.html`, `prompter/prompter.txt`.

## Before you hit Record
- [ ] If you edit `process/beats.py`: `python3 process/gen_en.py`, then `python3 -m khordegir lint videos/boxing-day-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone.
- [ ] Studio → Record → Podcast voice ON (or record dry and run `enhance-voice`).
- [ ] Read the hook (beats 1–5) aloud twice.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `english-convey`).

## Pace and delivery
- Target **~145 wpm** (1,500 words ≈ 10:20). Beats 1–5 should take 33–38 s.
- Want it shorter (≈ 9:30)? Drop beats **31** (13th-century tune), **43** (Downton Abbey caution), **52** (Bermuda), **73** (hunts/football). ≈ 40 s; no loop lost.
- Press Next on the **last word** of each beat. `(pause)` = full 1.5 s silence (beats 2 and 59). Don't fill it.
- Tone: curious, warm storyteller; a little wry on the myths; serious on the funeral of the wren (59).
- Say years like this: "fifteen fifty-eight", "sixteen eleven", "sixteen sixty-three", "seventeen forty-three", "eighteen fifty-three", "eighteen seventy-one", "nineteen seventy-one", "nineteen ninety-four". "1980" = "nineteen eighty".
- Names: Pepys (PEEPS) · Cotgrave (COT-grave) · Wenceslas (WEN-sess-lass) · Bohemia · Neale (NEEL) · Tempus adest floridum (TEM-pus AD-est FLOR-ih-dum) · Old Bailey · Wilton · Lubbock (LUB-uck) · Gombey (GOM-bee) · Weld · Wrenboys (REN-boys) · Armstrong · Dingle · Middleton · Suffolk · MCG ("M-C-G").
- Quotes (14, 18, 39): a touch slower and formal. Beat 18 is the diary line: read it plain, then let beat 19 land ("Before Christmas. Not the day after.").
- Hedges are part of the script, lean on them: "the idea goes" (24), "sketchy evidence" (25), "the story goes" (42), "legends" (60), "a guess, not proof" (63), "nobody can say exactly" (76).

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–5 | Hook | **8/10**, punchy; hold the pause at 2 |
| 6–11 | The myth | 7/10; quiz snap on "False." (7) |
| 12–22 | The gamblers' box | 6→7/10; document voice on 14 and 18; build to "But wait" (20) |
| 23–33 | Church and king | 6/10, light; grin on "False. He was a duke." (29) |
| 34–45 | First written | 7/10; detective voice at 34–36; Dickens line playful (39) |
| 46–54 | The law | 6/10; wry on "St Lubbock's Days" (49) |
| 55–66 | The bird | 7/10, slow on 59; fair and careful on 60–63 |
| 67–79 | Today and ending | warm; honest on 76; genuine comment ask (78); upbeat tease (79) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender`).
- [ ] Title/description/tags/pinned comment from `PLAN.md`; thumbnail A (test B).
- [ ] Add the image credit block from `img/LICENSES.md` to the description.
- [ ] Update chapter times in the description from the final cut.
- [ ] Add the real URLs on the end screen (Christmas + Alcohol videos).
