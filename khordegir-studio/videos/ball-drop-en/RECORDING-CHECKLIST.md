# Why New York Drops a Ball at Midnight (English Convey): recording checklist

Presenter is **hidden** (voice only): you record **narration only**, and the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/ball-drop-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] **Re-check one fact:** open https://www.rmg.co.uk/royal-observatory/attractions/greenwich-time-ball. If the Greenwich Time Ball is back in service, change beat 76 in `process/beats.py` to "And it's still dropping today, at one o'clock." and re-run the generator.
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/ball-drop-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–6) out loud twice as a warm-up.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `english-convey`).
- [ ] If Chromium fails to start (missing `libatk` etc.): `sudo python3 -m playwright install-deps chromium` (that fixed it on 2026-12-14).

## Pace and delivery
- Target **~145 wpm** (1,439 words ≈ 9:55). Beats 1–7 should take 40–50 s. Much faster and you're rushing.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 5, after "ever since"). Don't fill it.
- Conversational, not "announcer". Use the contractions as written.
- Numbers: "nineteen-oh-seven", "eighteen twenty-nine", "eighteen thirty-three", "eighteen forty-five", "eighteen fifty-five", "eighteen seventy-seven", "nineteen-oh-four", "nineteen-oh-eight", "nineteen thirteen", "nineteen forty-two / forty-three", "nineteen fifty-five", "nineteen eighty-one to eighty-eight", "the year two thousand", "two thousand seven", "twenty twenty-six", "twenty eleven", "twenty eighteen"; "eleven fifty-nine"; "twelve thousand three hundred and fifty pounds"; "five thousand two hundred and eighty crystals"; "three hundred and fifty-five days".
- Names: Robert Wauchope (WAW-kup) · Flamsteed (FLAM-steed) · Greenwich (GREN-itch) · Adolph Ochs (AY-dolf OX) · Longacre (LONG-ay-ker) · Jacob Starr · Artkraft Strauss (ART-craft STROWSS) · Waterford · Lyttelton (LIT-ul-tun) · Boise (BOY-see) · Mount Olive.
- The 1908 quote (beat 51): read it like a newspaper, slightly old-fashioned, and lift on "Hurrah for 1908!"
- Beat 36 (Titanic memorial): a touch quieter; it's a memorial.
- Twist beats: 67 set up like a quiz, then a confident "True." 68: wry and warm, it's a shrug, not a gotcha.

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–4 | Hook: 1907, the ball, the sailors | **8/10**, vivid, short |
| 5–6 | Promise + question | drop, SILENCE, then playful and direct |
| 7 | Roadmap | 6/10, light |
| 8–14 | Lost at sea | 6/10, storyteller; curious on the guess (13) |
| 15–27 | The ball on the hill | 7/10; crisp on the routine (20–21); smile on "astronomers were busy" (24) |
| 28–37 | Time by wire | 7/10; enjoy "twelve minutes early" (33); soft on the Titanic (36) |
| 38–45 | A party at the Times | 8/10, festive; punch "bans the fireworks" (44) |
| 46–53 | The first drop | 8/10, celebratory; quote (51); land "doesn't drop at all" (53) |
| 54–62 | The dark years | 6/10 quiet for the dimout (55–56), then 8/10 through the makeovers; subscribe line (54) warm, not salesy |
| 63–68 | Doing it wrong | 8/10, the twist; clear explainer voice |
| 69–79 | Pickles to Greenwich | warm, fun, then reflective on 77; genuine comment ask (78); upbeat sign-off (79) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–11 min (if long, cut beats 12, 25, 57 first).
- [ ] `python3 -m khordegir reel videos/ball-drop-en --cues-only` (cue sheet).
- [ ] Shorts: beats 1–6, 20–24 and 69–71 (PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with B (+ title #2), then C.
- [ ] Description: re-time chapters from the real take; paste sources + the image credit block from `img/LICENSES.md` (8 images need attribution).
- [ ] End-screen element → Banned & Backfired: Coffee (published 29 Dec).
- [ ] Publish **Wed 30 Dec 2026, 19:00 GMT** (22:30 Tehran).
- [ ] Do **not** merge to master until approved.
