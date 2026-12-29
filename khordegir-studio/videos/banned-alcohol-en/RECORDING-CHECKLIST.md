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
- Target **~145 wpm** (1,480 words ≈ 10:15). Beats 1–6 should take 40–50 s.
- Press Next on the **last word** of each beat.
- `(pause)` = a full 1.5 s silence (beat 4, after "never a federal crime"). Don't fill it.
- Conversational, not "announcer". Contractions as written. Never sound like you're glamorising or shaming drinking.
- Numbers: "nineteen twenty", "nineteen nineteen", "nineteen thirty-three"; "ten thousand"; "forty million dollars"; "thirty thousand to a hundred thousand"; "three point two percent".
- Names: Volstead (VOL-sted) · Norris · Wickersham (WICK-er-shum) · Cullen–Harrison · Cicero (SIS-er-oh) · Capone (kuh-POHN) · pyridine (PEER-ih-deen) · benzene (BEN-zeen) · methanol (METH-uh-nol) · Brehm ("breem").
- Beat 30: stress the contrast — "Forty million **dollars**. Not forty million **prescriptions**."
- Beats 2, 43: "by one estimate / an estimated… at least" — don't drop the hedge.
- Norris quotes (3, 41–42): slower, grave, like reading a coroner's report.

## Energy map
| Beats | Section | Energy |
|---|---|---|
| 1–5 | Hook: the poison | **8/10**, tense; drop + SILENCE after beat 4; curious on 5 |
| 6 | Roadmap (series name) | 6/10, light |
| 7–13 | The dry day | 6/10 storyteller; punchy on "The enforcement: tiny" (12) |
| 14–24 | Loopholes | 7/10, wry; quiz-show snap on the grape juice true/false (21–22); "Funny, that." deadpan (23) |
| 25–32 | Doctors | 7→9/10 build to "$40 million" (29); subscribe line (32) warm, then darker |
| 33–44 | The poison | 5/10, low and serious; no jokes; let Norris breathe |
| 45–55 | Speakeasy city | 7/10, lively; honest and careful on 52–53 |
| 56–62 | The honest part | 6/10, "plot twist" tone, not lecture |
| 63–69 | Repeal | 7/10, release; "only once" (67) with weight |
| 70–80 | Psychology | 6/10, slower; let the Dry January question (77) breathe; friendly, never preachy |
| 81–84 | Ending | warm; genuine comment ask (83); upbeat tease (84) |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: hook ≤ 40 s, total 9–11 min (if long, cut beats 10, 23, 64 first).
- [ ] `python3 -m khordegir reel videos/banned-alcohol-en --cues-only` (cue sheet).
- [ ] Shorts: beats 25–31 and 37–43 (PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with B, then C.
- [ ] Description: re-time chapters from the real take; paste sources + the image credit block.
- [ ] End screen: Coffee (ep. 2) now; swap to Blue Monday (ep. 4) once it's live.
- [ ] Do **not** merge to master until approved.
