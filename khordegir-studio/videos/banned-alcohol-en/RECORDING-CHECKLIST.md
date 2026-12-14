# Alcohol Was Banned (Banned & Backfired ep. 3, English channel): recording checklist

Presenter is **hidden** (voice-only): you record **narration only**, the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/banned-alcohol-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/banned-alcohol-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room; 10 s of room tone at the start.
- [ ] Studio → Record → Podcast voice ON, or record dry and run `enhance-voice` after.
- [ ] Read the hook (beats 1–5) out loud twice as a warm-up.
- [ ] Prompter: font large, mirror OFF, **LTR** (theme `english-convey`).

## Pace and delivery
- Target **~145 wpm** (1,481 words ≈ 10:15). Beats 1–6 should take 40–50 s; much faster and you're rushing.
- Want it under 10:00? Drop beats **15** ("He was right…"), **31** (organized crime phrase) and **50** ("Picture it from Washington…") — ≈ 25 s, no fact or loop lost.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 4, after "People drank it anyway."). Don't fill it.
- Conversational, not "announcer". Contractions as written.
- Numbers: "nineteen twenty-six", "nineteen twenty", "nineteen thirty-three"; "thirty-two thousand"; "one hundred million"; "three point two percent"; "eleven billion".
- Names: Bellevue (BELL-vyoo) · Volstead (VOL-sted) · Henry Cabot Lodge (CAB-ut) · Capone (kuh-POHN) · Alcatraz (AL-kuh-traz) · Charles Norris · Cullen–Harrison (not read aloud) · Zwiebel (ZWEE-bel) · Miron (MY-ron) · Brehm ("breem") · Mazis (not read aloud) · Tampa.
- The statute title (beat 53): read it slowly, slightly formal, like a clerk: "An Act… to provide revenue… by the taxation of certain nonintoxicating liquor." Then 54 ("Revenue. Not morals. Not crime. Money.") flat and punchy, one beat per word.
- Hedges are part of the script, lean on them: "estimated" (29), "reportedly" (30, 55), "one estimate… hold that number loosely" (45), "small study" (70).

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–3 | Hook: Bellevue | **8/10**, tense, close to the mic; slight disbelief on "Santa Claus" |
| 4–5 | "People drank it anyway." + promise | drop, SILENCE, then curious and direct |
| 6 | Roadmap (series name) | 6/10, light |
| 7–17 | The noble experiment | 6/10 storyteller; quiz-show snap on "False." (9); wry on "He was right." (15) |
| 18–26 | Speakeasy nation | 7/10, playful; whisper-ish on "Speak easy." (19); lean in on "running Chicago" (26) |
| 27–36 | The boss | 7→8/10; subscribe line (27) warm, not salesy; real guess on 34; punch "Taxes." (35) |
| 37–46 | The chemist's war | 6/10, serious and slower; let the Norris quote (42) land; honest on 45 |
| 47–59 | The bill | 7/10, building; enjoy "Paying, to lose money" (49); 53–54 is the payoff, slow then punchy |
| 60–75 | Why bans backfire | 6/10, fair and grounded on 60–63; grin on "Suddenly better." (69); let the test (71) breathe |
| 76–80 | Ending | warm; quiet on the Bellevue callback (78); genuine comment ask (79); upbeat tease (80) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–11 min.
- [ ] `python3 -m khordegir reel videos/banned-alcohol-en --cues-only` (cue sheet).
- [ ] Shorts: beats 1–5 and 32–35 (PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with B, then C.
- [ ] Description: re-time chapters from the real take; paste sources + the image credit block from `img/LICENSES.md`.
- [ ] End screen: link the Coffee episode (and Christmas); update the Coffee episode's end screen to point here once live.
- [ ] Do **not** merge to master until approved.
