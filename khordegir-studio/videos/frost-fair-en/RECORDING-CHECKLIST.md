# The Thames Froze Solid. So London Threw a Party. (English Convey): recording checklist

Presenter is **hidden** (voice only): you record **narration only**, and the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/frost-fair-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] **Re-check one fact:** open https://www.metoffice.gov.uk/blog/ and look for the latest Three-Month Outlook. If it no longer says a colder-than-average winter is more likely than usual, change beat 72 in `process/beats.py` (e.g. "Even in a cold winter, a frozen Thames in central London? Extremely unlikely.") and re-run the generator.
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/frost-fair-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–6) out loud twice as a warm-up.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `english-convey`).
- [ ] If Chromium fails to start (missing system libs): `sudo python3 -m playwright install-deps chromium`.

## Pace and delivery
- Target **~150 wpm** (1,488 words ≈ 9:55; at 145 wpm ≈ 10:15). Beats 1–7 should take 40–50 s. Much faster and you're rushing.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 5, after "the real culprit"). Don't fill it.
- Conversational, not "announcer". Use the contractions as written.
- Numbers: "sixteen eighty-four", "sixteen eighty-three into sixteen eighty-four", "sixteen fifty-nine", "fourteen hundred", "eighteen thirty-one", "eighteen fourteen", "seventeen thirty-nine into seventeen forty", "seventeen eighty-nine", "twelve-oh-nine", "eighteen seventy", "nineteen sixty-three", "nineteen sixty-eight", "twenty seventeen"; "minus two point nine degrees"; "sixpence"; "five pounds"; "two or three pence"; "a hundred-and-twenty-four-page book".
- Names: John Evelyn (EEV-lin) · Whitehall · Croom · Hans in Kelder (HAHNS in KEL-der) · Katharine · Chipperfield · Rotherhithe (ROTH-er-hythe) · Blackfriars · Southwark (SUTH-uk) · purl (rhymes with "pearl") · Mum (the beer) · Frostiana (frost-ee-AH-na) · starling · Lake Havasu (HAV-a-soo) · Robert McCulloch (muh-KUL-uh) · Windsor.
- Beat 21 (Evelyn's diary): read it like an old diary, slightly slower, with relish on "quite across as in a town".
- Beat 33 (the card): read the names as a list, like a herald: "Charles, King. James, Duke…" then lean in on "And one more name."
- Beat 36 (the stillborn baby): a touch quieter. Then lift again for 37.
- Beat 44: "The cable held." (beat) "The house didn't." Let it land.
- Twist beats: 63 set up like a quiz, then a confident "False." 74–77: build, then a wry smile on "the Arizona desert".

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–4 | Hook: 1684, the street on the river | **8/10**, vivid, short |
| 5–6 | Promise + question | drop, SILENCE, then playful and direct |
| 7 | Roadmap | 6/10, light |
| 8–15 | When rivers froze | 6/10, storyteller; curious on the clue (14) |
| 16–26 | The Great Frost | 7/10; relish the diary (20–23); sober on "a disaster" (25) |
| 27–38 | Printed on the ice | 8/10, fun; quiz voice (34); soft on 36 |
| 39–46 | Thin ice | 6/10, darker; subscribe line (39) warm, not salesy; punch 44 |
| 47–56 | The last fair | 8/10, festive; big on the elephant (51–52); quieter on 55 |
| 57–69 | The real culprit | 7/10, clear explainer voice; quiz on 63 |
| 70–80 | Could it happen again? | warm; twist 74–77; genuine comment ask (79); upbeat sign-off (80) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–11 min (if long, cut beats 37, 41, 73 first: ≈ 45 s).
- [ ] `python3 -m khordegir reel videos/frost-fair-en --cues-only` (cue sheet).
- [ ] Shorts: beats 1–6, 31–36 and 74–77 (PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with B (+ title #3), then C (+ title #2).
- [ ] Description: re-time chapters from the real take; paste sources + the credit block from `img/LICENSES.md` (3 CC BY-SA photos need attribution).
- [ ] End-screen element → Why New York Drops a Ball at Midnight (published 30 Dec).
- [ ] Publish **Sat 9 Jan 2027, 19:00 GMT** (22:30 Tehran).
- [ ] Do **not** merge to master until approved.
