# Banned Christmas (English channel): recording checklist

Presenter is **hidden** (voice-only): you record **narration only**, the deck plays the visuals.
Open: `cd khordegir-studio && python3 -m khordegir live videos/banned-christmas-en`
→ `/studio` (record in the studio) or `/stage` (OBS) + `/prompter` on a 2nd screen or phone. **One key = next beat** (Right / Space / PageDown). `F` = flag a slip, then re-record that beat from the take menu.
Paper copy: `script.md` (same text, with timestamps).

## Before you hit Record
- [ ] Re-run `python3 process/gen_en.py` if you edited `process/beats.py`, then `python3 -m khordegir lint videos/banned-christmas-en` (must stay 0 errors / 0 warnings).
- [ ] Mic 15–20 cm, pop filter, quiet room (fridge or heater off; on a power cut, record on the laptop battery).
- [ ] Studio → Record → Podcast voice ON (v3 defaults) or record dry and run `enhance-voice` after.
- [ ] 10 s of room tone at the start.
- [ ] Water, no dairy; read the cold open (beats 1–7) out loud twice as a warm-up.
- [ ] Prompter: font large, mirror OFF, **LTR** (theme `english-convey`).

## Pace and delivery
- Target **~145 wpm** (the full script is 1,571 words ≈ 10:50). If a test read of beats 1–9 takes over 50 s, you're slow; under 40 s, you're rushing.
- Press Next on the **last word** of each beat (the stage times animations to the narration).
- `(pause)` = a full 1.5 s silence (beats 6 and 65). Don't fill it.
- Conversational, not "announcer". Contractions as written (it's, doesn't, can't). Smile on the jokes, don't sell them.
- Numbers: years as people say them ("sixteen forty-seven", "nineteen twenty-nine", "twenty twenty-six"); "four hundred and twenty thousand"; "forty-eight dollars".
- Names: Fairfax (FAIR-fax) · Norwich (NOR-itch) · Whitsun (WIT-sun) · Postyshev (pos-TEE-shev) · Pravda (PRAHV-da) · Brehm ("breem") · Bushman & Stack · Langfang (lahng-fahng) · Dushanbe (doo-shan-BEH) · Fulidhoo (foo-lee-DHOO) · Mirza-ye Shirazi (meer-ZAH-yeh shee-rah-ZEE) · St. Sarkis (SAR-kis) · Kim Jong-suk.
- Quoted lines (beats 16, 40, 78, 79): change your voice slightly so the quote is audible as a quote. "O Sir, I bring good cheer" warm and a bit theatrical.

## Energy map (beat ranges)
| Beats | Section | Energy |
|---|---|---|
| 1–5 | Cold open (London, Canterbury, football) | **8/10**, tense, short sentences; a smile on "football" |
| 6–7 | "The ban? It backfired." + promise | drop to near-whisper, SILENCE, then curious and direct |
| 8–9 | Roadmap + you-moment | 6/10, light; "now I really want to" with a grin |
| 10–24 | England | 6–7/10 storyteller; playful on the mince pies (16) and "Guess how much?" (18); snap on "False!" (14) |
| 25–33 | Massachusetts → 2026 | 6/10; lift on "December 2026" (29); warm on the carols (32); lean in on "a superpower versus a tree" (33) |
| 34–44 | USSR | 5→8/10: low and serious for the apartment checks (37–38), big lift at Postyshev and the comeback (39–42) |
| 45–56 | Today's map | 7/10, quick, quiz-show energy on the true/false beats (46, 49) |
| 57–58 | Iran | **neutral and calm**: plain, factual, no irony, no emphasis |
| 59–72 | Psychology | 6→8/10, slower; let the guess (64) breathe before "Up." (65); enjoy the Streisand numbers (70); honest and grounded on 71 |
| 73–77 | Banning anything today | 5/10, reflective, one idea per breath; beat 77 directly to the viewer |
| 78–82 | Woodcut payoff + CTA | warm, slower; "Joy tends to find another way in." clearly and slowly; a genuine ask in the CTA |

## After the take
- [ ] Studio → Export → Finish last take (`khordegir finish <take>.webm`, or `--rerender` for crisp slides on your timings).
- [ ] Check: cold open ≤ 40 s, total 10–12 min (if long, cut beats 38, 59, 74 first).
- [ ] `python3 -m khordegir reel videos/banned-christmas-en --cues-only` (cue sheet / edit list).
- [ ] Shorts: beats 1–6, 62–66, 69–71 (see PLAN §7).
- [ ] Thumbnail A for launch; Test & compare with C and B.
- [ ] Description: re-time chapters from the real take, paste sources, **image credit block** from `img/LICENSES.md` §3 (already in PLAN §4).
- [ ] Golden snapshot once final: `python3 -m khordegir golden videos/banned-christmas-en`.
- [ ] Do **not** merge to master until approved.
