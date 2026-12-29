# Coffee Was Banned (Banned & Backfired ep. 2, English channel): recording checklist

Presenter is **hidden** (voice-only): you record **narration only**, the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/banned-coffee-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/banned-coffee-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–6) out loud twice as a warm-up.
- [ ] Prompter: font large, mirror OFF, **LTR** (theme `english-convey`).

## Pace and delivery
- Target **~145 wpm** (1,396 words ≈ 9:40). Beats 1–7 should take 40–50 s; much faster and you're rushing.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 5, after "never even started"). Don't fill it.
- Conversational, not "announcer". Contractions as written.
- Numbers: "sixteen seventy-five", "fifteen eleven", "sixteen thirty-three", "seventeen seventy-seven", "seventeen eighty-one"; "five hundred pounds"; "one hundred and twenty".
- Names: Khair Beg (KHIRE BEG) · Mamluk (MAM-look) · Murad (moo-RAHD) · Cibali (jee-BAH-lee) · Eyüp (eh-YOOP) · Mehmed (meh-MED) · fatwa (FAT-wah) · sherbet (SHUR-bit) · Prévost (pray-VOH) · Lombard (LOM-bard) · Brehm ("breem").
- The proclamation quotes (beats 3, 37, 72): read "False, Malitious and Scandalous Reports" slowly and slightly formal, like reading a royal document. "Malitious" is pronounced "malicious".
- The legend beats (23–24): set up 23 like gossip, then 24 ("Legend.") flat and firm. "Reportedly" in 62–63: lean on the word.

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–4 | Hook: the proclamation | **8/10**, tense, short; formal voice on the quote |
| 5–6 | "Ten days." + promise | drop, SILENCE, then curious and direct |
| 7 | Roadmap (series name) | 6/10, light |
| 8–17 | Mecca | 6/10 storyteller; quiz-show snap on "False." (14); lean in on "dark legends" (17) |
| 18–27 | Istanbul | 6→8/10; serious on 120 demolished; playful on "movie trailer" (25) |
| 28–45 | London | 7/10, the emotional centre; enjoy "talking about me" (38) and "Your Majesty, you've already taxed this" (40); slow and pointed on "his informer" (44) |
| 46–56 | Lloyd's | 7→9/10: build to "Lloyd's of London" (54); genuine guess on 56 |
| 57–64 | Prussia | 7/10, wry; the subscribe line (57) warm, not salesy; honest on 63 |
| 65–76 | Psychology | 6/10, slower; let the test (69) breathe; "Now I really want to go." (71) with a grin; honest and grounded on 75 |
| 77–80 | Ending | warm; genuine comment ask (79); upbeat tease (80) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–11 min (if long, cut beats 25, 40, 61 first).
- [ ] `python3 -m khordegir reel videos/banned-coffee-en --cues-only` (cue sheet).
- [ ] Shorts: beats 1–6 and 47–55 (PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with B, then C.
- [ ] Description: re-time chapters from the real take; paste sources + the image credit block from `img/LICENSES.md`.
- [ ] Update the end-screen element to the Christmas episode (and to ep. 3 once it's live).
- [ ] Do **not** merge to master until approved.
