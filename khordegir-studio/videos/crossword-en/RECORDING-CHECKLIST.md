# The Crossword That Almost Gave Away D-Day (English Convey): recording checklist

Presenter is **hidden** (voice only): you record **narration only**, and the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/crossword-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/crossword-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–6) out loud twice as a warm-up.
- [ ] Prompter: large font, mirror OFF, **LTR** (theme `english-convey`).
- [ ] If Chromium fails to start (missing system libs): `sudo python3 -m playwright install-deps chromium`.
- [ ] Record by **Sat 19 Dec** so the video can be uploaded and scheduled for Mon 21 Dec, 17:00 GMT.

## Pace and delivery
- Target **~145–150 wpm** (1,392 words ≈ 9:36 at 145 wpm; 9:54 on the lint clock). Beats 1–7 should take 40–50 s. Much faster and you're rushing.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 5, after "came forward with the answer"). Don't fill it.
- Conversational, not "announcer". Use the contractions as written.
- Crossword clues are quotes: read them in a slightly different "reading-the-paper" voice, then pause before "Answer:". Beat 1: "seventeen across… One of the U.S.… Four letters." Give the viewer a second to guess before beat 2.
- Numbers: "nineteen forty-four", "nineteen thirteen", "nineteen fifteen", "nineteen twenty-four", "nineteen twenty-five", "nineteen forty-one", "nineteen forty-two", "nineteen eighty-four"; "three thousand six hundred"; "twenty-five"; "a hundred pounds"; "twelve minutes"; "seventeen across".
- Names: Arthur Wynne (WIN) · Margaret Petherbridge (PETH-er-bridge) · Farrar (FAR-er) · Richard Simon · Max Schuster (SHOO-ster) · Baltimore and Ohio · Leonard Dawe (DAW) · Melville Jones · Strand School · Stanley Sedgewick (SEDGE-wick) · Bletchley (BLETCH-lee) · Enigma · Dieppe (dee-EP) · Overlord · Mulberry · Neptune · Effingham (EFF-ing-um) · Surrey · Ronald French · Wolverhampton (WOOL-ver-HAMP-tun).
- "L S D" (beat 35): say the letters, "ell, ess, dee".
- Beat 55 ("Red Indian on the Missouri"): it's a verbatim 1944 clue; read it neutrally, as a quote.
- Beat 62 (MI5 quote): slower, deadpan, a little official. Beat 63: a wry smile on "not to shoot us after all".
- Beat 72: "So the leak, French said, was a schoolboy." (beat) "Him." Let it land.
- Beats 74–75: fair and level; you're not debunking French, just being honest that it's one memory.

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–4 | Hook: 17 across, Utah, the codenames, MI5 | **8/10**, tight, conspiratorial |
| 5–6 | Promise + question | drop, SILENCE, then direct |
| 7 | Roadmap | 6/10, light |
| 8–15 | A puzzle for Christmas | 6/10, warm storyteller; smile on "FUN" |
| 16–29 | The craze | 8/10, comic: the aunt, the pencil, the outraged editorials; quiz voice (26); sober turn at Pearl Harbor (27) |
| 30–37 | The cryptic twist | 7/10; affectionate on Dawe (glasses, Moneybags); lean on "Remember that." (36) |
| 38–49 | Twelve minutes | 7/10, tense-fun; subscribe line (38) warm, not salesy; darker on Dieppe (47–48); build "again… again" (49) |
| 50–66 | Five answers | 8/10, thriller pacing; each date like a ticking clock (54–58); quiz (60); quiet on 65 |
| 67–75 | The real leak | 7/10, reveal then honesty; punch 72; level 74–75 |
| 76–80 | The puzzle today | warm; genuine comment ask (79); upbeat sign-off (80) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–10 min (if long, cut beats 34, 22, 77 first: ≈ 25 s).
- [ ] `python3 -m khordegir reel videos/crossword-en --cues-only` (cue sheet).
- [ ] Shorts: beats 1–6, 40–46 and 67–72 (PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with B (+ title #2), then C (+ title #4).
- [ ] Description: re-time chapters from the real take; paste sources + the credit block from `img/LICENSES.md` (CC BY / CC BY-SA photos need attribution).
- [ ] End-screen element → Christmas Was Banned. Here's Why It Backfired (published 19 Dec).
- [ ] Publish **Mon 21 Dec 2026, 17:00 GMT** (20:30 Tehran).
- [ ] Do **not** merge to master until approved.
