# Agatha Christie Vanished for 11 Days (English channel): recording checklist

Presenter is **hidden** (voice-only): you record **narration only**, the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/christie-vanished-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/christie-vanished-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–5) out loud twice as a warm-up.
- [ ] Prompter: font large, mirror OFF, **LTR** (theme `english-convey`).

## Pace and delivery
- Target **~145 wpm** (1,440 words ≈ 9:56). Beats 1–6 should take 40–50 s.
- Want it shorter? Drop beats **31** (Sayers), **43** (Charleston) and **75** ("Maybe that novel…") — ≈ 18 s; no fact or loop lost.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 4, after "nobody finds her."). Don't fill it.
- Tone: true-crime storyteller, calm and close, not spooky-voice. Contractions as written.
- Dates: "December fourth, nineteen twenty-six"; "the third", "the eleventh", "the fourteenth". Money: "a hundred pounds", "twenty-five pounds". "Box R seven-oh-two".
- Names: Agatha (AG-uh-thuh) · Rosalind (ROZ-uh-lind) · Nancy **Neele** ("neel") · Newlands Corner · Guildford (GIL-ford) · Sunningdale · McAlister (mac-AL-is-ter) · Harrogate (HARR-uh-gut) · Hydropathic (hy-dro-PATH-ic) · Arthur Conan Doyle · Dorothy L. Sayers ("sairz") · Jared Cade · Janet Morgan · Laura Thompson · Michael Anderson · Max Mallowan (MAL-oh-wun) · Mary Westmacott (WEST-muh-cot).
- Quotes (20, 23, 36, 48, 53, 54, 65): read slightly slower, a touch formal, like reading a document. Beat 48 (the advert) is the payoff — slow, almost deadpan, then a beat of silence before 49.
- Hedges are part of the script, lean on them: "it's said" (16), "some press reports said" (32), "reportedly" (44), "most accounts" (49, 51), "nobody knows for sure" (71).

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–5 | Hook: the car | **8/10**, tense, close to the mic; drop for the pause at 4 |
| 6 | Roadmap | 6/10, light |
| 7–15 | The worst year | 6/10 storyteller; sympathetic on 10–11; quiz snap on "False." (14) |
| 16–24 | The night she vanished | 7/10, slow and quiet on 17 (the goodnight kiss); document voice on 20 and 23 |
| 25–37 | The hunt | 7→8/10; subscribe line warm (25); grin on "Yes, really." (30); enjoy the deflation on 35 ("about twenty-five pounds") |
| 38–50 | Mrs Teresa Neele | 7/10, playful on 42–43, then serious on 44; 48 is the payoff |
| 51–58 | Found | 7/10, tense on 52–54; brisk on the timeline (55) |
| 59–71 | Theories | 6/10, fair and careful; gentle on 67–70 |
| 72–80 | Ending | warm and reflective; genuine comment ask (79); upbeat tease (80) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–11 min.
- [ ] `python3 -m khordegir reel videos/christie-vanished-en --cues-only` (cue sheet).
- [ ] Shorts: beats 1–5, 32–36, 45–49 (PLAN §8).
- [ ] Thumbnail A for launch; Test & compare with B, then C.
- [ ] Description: re-time chapters from the real take; paste sources + the **image credit block** from `img/LICENSES.md` (required for the CC photos).
- [ ] Publish fast: centenary coverage is live now (PLAN §9).
- [ ] Do **not** merge to master until approved.
