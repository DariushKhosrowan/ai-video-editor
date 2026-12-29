# Video #3 «کریسمسِ ممنوع»: recording checklist

Presenter is **hidden** (voice-only, like Video #1): you record **narration only**; the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/english-convey-video3-banned-christmas`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps and phrase boxes).

## Before you hit Record
- [ ] Re-run `python3 process/gen_video3.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/english-convey-video3-banned-christmas` (must stay 0 errors).
- [ ] Mic 15–20 cm, pop filter, quiet room (fridge or heater off; if there is a power cut, record on the laptop battery).
- [ ] Studio → Record → Podcast voice ON (v3 defaults) or record dry and run `enhance-voice` after.
- [ ] 10 s of room tone at the start (for the editor).
- [ ] Water, no dairy; warm up with the 10 English phrases out loud twice (list below).
- [ ] Prompter: font large, mirror OFF, RTL (it is a Persian deck: theme `khordegir-dark`).

## Where to look / how to read
- Eyes on the prompter's **current beat** only; press Next on the **last word** of each beat (the stage times animations to the narration, so don't press early).
- Read `(pause)` as a full 1.5 s silence (beats 5 and 67). Don't fill it.
- English phrases: slow down by about 20%, say each **twice** where the script does, and land the stress (bæk-**FIRE**, **CUM**-bæk, fər-**BID**-n). Persian around them stays at normal speed.
- Numbers: read years in Persian («هزار و ششصد و چهل و هفت»), and the 420,000 as «چهارصد و بیست هزار».

## Energy map (beat ranges)
| Beats | Section | Energy |
|---|---|---|
| 1–5 | Cold open (London, Canterbury, football) | **8/10**, tense, cinematic, short sentences; a smile on «فوتبال»; drop to a near-whisper on «It backfired.» then SILENCE |
| 6–8 | Promise + you-moment | 6/10, curious, direct to the viewer («تو هم…») |
| 9–27 | England | 6–7/10, storyteller; playful on the mince pies (16), the «حدس می‌زنی چقدر؟» question (19), the myth-bust «غلط!» (13) |
| 28–36 | Massachusetts → 2026 | 6/10; lift on «دسامبر ۲۰۲۶» (32), warm on the parents' carols (35) |
| 37–47 | USSR | 5→8/10: low and serious for the apartment checks (40–41), then a big lift at Postyshev and the tree's comeback (42–46) |
| 48–62 | Today's map | 7/10, quick, quiz-show energy on the true/false beats (49, 52); **neutral and calm** for Iran (59–60): no irony, no emphasis |
| 63–76 | Psychology | 6→8/10, slower; let the guess (66) breathe before «بالا رفت!» (67); excited on Streisand's numbers (72) |
| 77–81 | Quiz | 7/10, teacher-friendly, leave the countdowns («سه، دو، یک…») real |
| 82–86 | Payoff + CTA | 5/10, warm, slower; the last English line («The more you push…») clearly and slowly; a genuine ask in the CTA |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 10:30–12:00 (if long, cut beats 46, 57, 78 first).
- [ ] `python3 -m khordegir reel videos/english-convey-video3-banned-christmas --cues-only` (cue sheet / edit list).
- [ ] Shorts: beats 1–5, 64–67+70, 71–72+74 (see VIDEO3-PLAN §8).
- [ ] Thumbnail A for launch; set up Test & compare with C and B.
- [ ] Description: chapters (re-time from the real take), sources, **image credit block** from `img/LICENSES.md` §3.
- [ ] Golden snapshot once final: `python3 -m khordegir golden videos/english-convey-video3-banned-christmas`.
- [ ] Do **not** merge to master before the critique/revision round.

## Phrase warm-up (say each twice)
to backfire · to crack down on · to turn a blind eye · a slap on the wrist (w silent: «ریست») · behind closed doors (closed with z) · to put a damper on · to go underground · to make a comeback · forbidden fruit · the more you push, the more they pull
