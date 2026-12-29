# The Fire That Got Us to the Moon (English Convey): recording checklist

Presenter is **hidden** (voice only): you record **narration only**, and the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/apollo-fire-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/apollo-fire-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–6) out loud twice as a warm-up.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `english-convey`).
- [ ] If Chromium fails to start (missing system libs): `sudo python3 -m playwright install-deps chromium`.
- [ ] Record by **Sat 23 Jan 2027** so the video can be uploaded and scheduled for Wed 27 Jan, 17:00 GMT (and Short 1 can go out Sun 24 Jan).

## Pace and delivery
- Target **~145–150 wpm** (1,433 words ≈ 9:53 at 145 wpm; 10:12 on the lint clock). Beats 1–7 should take 40–50 s.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 5, after "Stay to the end to see what."). Don't fill it.
- This is a story where three men die. Respectful, not sensational: no "horror" voice, no relish on the fire beats (29–39). Let the facts carry it; slow down rather than get louder.
- Quotes (beats 3, 16, 27, 30, 53–55): a slightly different, plainer "reading the record" voice. Beat 16 (the prayer-photo note) is a joke: let a small smile in. Beat 27 (Grissom's "How are we going to get to the Moon…"): exasperated, not angry.
- Beat 17 (the lemon): light, wry. Beat 18 is for English learners: clear and slow on "a lemon is a machine that just doesn't work properly."
- Beat 36: "The last radio call ends with a cry of pain." (beat) "Then nothing." — real silence after "nothing".
- Beat 54: "Tough." (beat) "And Competent." Firm, like Kranz.
- Beat 71: "Their spacecraft never left the ground." (beat) "But their patch is on the Moon." This is the emotional payoff; land it softly.
- Numbers: "nineteen sixty-seven", "nineteen sixty-six", "nineteen sixty-one", "nineteen sixty-two", "nineteen sixty-eight", "nineteen sixty-nine", "twenty twenty-eight"; "six thirty-one p.m."; "a hundred and thirteen", "six hundred and twenty-three"; "thirty-four square feet"; "sixty percent… forty percent"; "Launch Complex thirty-four"; "Apollo one / two / three / four / seven / eleven".
- Names: Virgil "Gus" Grissom (GRISS-um) · Ed White · Roger Chaffee (CHAY-fee) · Joe Shea (SHAY) · Gene Kranz (KRANZ) · Wally Schirra (shuh-RAH) (not narrated, on cards only) · Neil Armstrong · Buzz Aldrin · Liberty Bell 7 · Navi (NAH-vee) · Dnoces (DNO-sez) · Regor (REE-gor) · Ad astra per aspera (ahd AH-strah per AH-sper-ah) · Beta cloth (BAY-tuh).
- Beat 30: no speaker is named on purpose (who said "fire in the cockpit" is disputed). Don't ad-lib "Chaffee said".
- Beat 49: say "blew open", not "he blew the hatch" (the cause was disputed and Grissom always denied it).

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–4 | Hook: date, no fuel, the radio call, the door | **7/10**, tight and quiet-serious |
| 5–6 | Promise + question | lift on "reached the Moon", SILENCE, then direct |
| 7 | Roadmap | 6/10, light |
| 8–19 | The lemon | 6/10, warm; smile on the prayer photo and the lemon |
| 20–28 | The rehearsal | 6/10, slow-building tension; subscribe line (20) warm, not salesy |
| 29–40 | Fifteen seconds | 7/10 but **slower**; short sentences; respectful |
| 41–51 | Why pure oxygen? | 7/10, investigative; quiz voice (44); irony on 50–51 |
| 52–58 | Tough and Competent | 7/10, firm; Kranz lines with weight |
| 59–67 | The new door | 7/10, momentum returns; quiz (64); "It works." (66) |
| 68–80 | The Moon | 6→8/10, wonder; soft payoff 71; warm comment ask (79); upbeat sign-off (80) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–10 min (if long, cut beats 18, 37, 74 first: ≈ 25 s).
- [ ] `python3 -m khordegir reel videos/apollo-fire-en --cues-only` (cue sheet).
- [ ] Shorts: beats 14–18, 48–51 and 69–74 (PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with B (+ title #2), then C (+ title #4).
- [ ] Description: re-time chapters from the real take; paste sources + the credit block from `img/LICENSES.md` (3 CC BY-SA photos need attribution).
- [ ] End-screen element → The Day a Wave of Molasses Hit Boston (published 15 Jan).
- [ ] Publish **Wed 27 Jan 2027, 17:00 GMT** (20:30 Tehran).
- [ ] Do **not** merge to master until approved.
