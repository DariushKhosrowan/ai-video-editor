# The Day a Wave of Molasses Hit Boston (English Convey): recording checklist

Presenter is **hidden** (voice-only): you record **narration only**, the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/molasses-flood-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/molasses-flood-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–6) out loud twice as a warm-up.
- [ ] Prompter: font large, mirror OFF, **LTR** (theme `english-convey`).

## Pace and delivery
- Target **~145 wpm** (1,426 words ≈ 9:50). Beats 1–7 should take 40–50 s; much faster and you're rushing.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 5, after "even stranger"). Don't fill it.
- Conversational, not "announcer". Contractions as written.
- Numbers: "nineteen nineteen", "nineteen fifteen", "nineteen eighteen", "nineteen twenty-five"; "twelve forty"; "two point three million gallons"; "twenty-six million pounds"; "one hundred and sixteen"; "one hundred and nineteen"; "six hundred and twenty-eight thousand dollars".
- Names: Arthur Jell (JELL) · Isaac Gonzalez (gon-ZAH-lez) · Anthony di Stasio (dee STAH-see-oh) · Maria (ma-REE-ah) · Pasquale Iantosca (pas-KWAH-lay yan-TOSS-ka) · George Layhe (LAY-hee) · Nantucket (nan-TUCK-it) · Hugh Ogden (OG-den) · Ronald Mayville (MAY-vil) · Nicole Sharp · Langone (lan-GOH-nee) · bocce (BOTCH-ee) · Puleo (PUL-ee-oh).
- The quotes: beat 3 ("there's a wave of molasses…") urgent, like a shout down a phone line; beat 30 (Boston Post) and beat 68 (the amendment) slower and slightly formal, like reading a document.
- Beats 37–39 (Anthony, Maria, Pasquale, George Layhe): slow down, no music sting in your voice. These are real children and a firefighter.
- Myth beats: 60 snap on "False."; 76 set up like a quiz, 77 "Probably false." calm and factual. Beat 74: lean on "might" and "Or it might just be old landscaping."

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–4 | Hook: the call box | **8/10**, tense, short |
| 5–6 | Promise + questions | drop, SILENCE, then curious and direct |
| 7 | Roadmap | 6/10, light |
| 8–19 | The tank | 6→7/10 storyteller; wry on "They paint the tank brown" (18) |
| 20–31 | The wave | 7→9/10: quiet ordinary lunchtime (21), then fast and physical (22–29); land "It stays." (31) |
| 32–42 | Trapped | 6/10, human, slower; gentle on 37–39 |
| 43–53 | The physics | 7/10, curious, explainer voice; punch "trap you" (51) |
| 54–65 | The anarchist alibi | 7/10, courtroom; fair on 56 ("didn't sound crazy"), firm on 60–62 |
| 66–71 | The next day | 8/10, the twist; subscribe line (66) warm, not salesy; honest on 70 |
| 72–80 | Today | warm, reflective; genuine comment ask (79); upbeat tease (80) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–11 min (if long, cut beats 21, 47, 63 first).
- [ ] `python3 -m khordegir reel videos/molasses-flood-en --cues-only` (cue sheet).
- [ ] Shorts: beats 1–5, 15–18 and 66–71 (PLAN §7).
- [ ] Thumbnail B for launch; Test & compare with A, then C.
- [ ] Description: re-time chapters from the real take; paste sources + the image credit block from `img/LICENSES.md` (4 images need attribution).
- [ ] End-screen element → Banned & Backfired ep. 3 (Alcohol) if live, otherwise ep. 2 (Coffee).
- [ ] Do **not** merge to master until approved.
