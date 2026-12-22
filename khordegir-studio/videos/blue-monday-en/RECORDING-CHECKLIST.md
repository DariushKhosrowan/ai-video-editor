# Blue Monday Was Invented by a Travel Agency (Banned & Backfired ep. 4, English channel): recording checklist

Presenter is **hidden** (voice-only): you record **narration only**, the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/blue-monday-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/blue-monday-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–4) out loud twice as a warm-up.
- [ ] Prompter: font large, mirror OFF, **LTR** (theme `english-convey`).

## Pace and delivery
- Target **~145 wpm** (1,492 words ≈ 10:17). Beats 1–5 should take 40–50 s.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 4, after "Guess who that one was for."). Don't fill it.
- Tone: amused and sceptical about the PR, **never mocking people who feel low**. Fair to Cliff Arnall: wry, not sneering.
- Numbers: "two thousand and five", "twenty-four", "one-one-six, one-two-three", "nine-eight-eight".
- Names: Arnall (AR-nul) · Porter Novelli (no-VEL-ee) · Goldacre (GOLD-ay-ker) · Eriksson (ERR-ik-son) · Weisberg (WICE-berg) · Burnett · Wall's · Samaritans.
- Formula beats (9–10): read the letters slowly and clearly, slightly "maths teacher"; "Big D… little d".
- Quotes (16, 25, 35, 44, 50, 69): a touch slower; the Cardiff correction (35) read dry and literal.
- Helpline beat (73): warm, slow, direct to camera-voice; no music sting.

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–4 | Hook | **7/10**, curious, conspiratorial; SILENCE after 4 |
| 5 | Roadmap (series name) | 6/10, light |
| 6–12 | The formula | 6/10 storyteller; lean in on "gives the whole game away" (12) |
| 13–23 | PR machine | 7/10, investigative; "The answer came first. The science came second." (22) slow |
| 24–32 | The maths | 8/10, fun; quiz-show snap on "True." (28) |
| 33–37 | The university | 6/10, dry, fair |
| 38–45 | Happiest day | 8/10 payoff; genuine guess (39); subscribe (45) warm |
| 46–55 | Recycled | 7/10 wry; build to "book a trip" (53) |
| 56–65 | Psychology | 6/10, slower; let the guesses (59, 64) breathe |
| 66–74 | The kind part | 4/10, gentle and sincere |
| 75–78 | Ending | warm; genuine comment ask (77); upbeat loop to episode 1 (78) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–11 min (if long, cut beats 29, 31, 43 first).
- [ ] `python3 -m khordegir reel videos/blue-monday-en --cues-only` (cue sheet).
- [ ] Shorts: beats 24–28 and 38–44 (PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with B, then C.
- [ ] Description: re-time chapters; paste sources + image credits (CC BY / CC BY-SA images NEED the credit line); keep the helpline line.
- [ ] End screen: Christmas (ep. 1) + Alcohol (ep. 3).
- [ ] Do **not** merge to master until approved.
