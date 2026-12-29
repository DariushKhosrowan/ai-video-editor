# Gemini rounds — what was used, what was rejected (2026-12-14)

Model `gemini-3-flash-preview`, `thinkingLevel: high`, JSON output, via `g.py` (key injected as a shell credential, never in the command; retries with back-off on 503 / bad JSON). **Two large batched calls**:

| Call | Files | What it did |
|---|---|---|
| 01 | `01-draft-hooks.*` | Full beat draft (55 beats, ~1,030 words) + 3 hook options + pick. Context: verified facts M1–M13 + the full Coffee (ep. 2) narration as style/structure reference. |
| 02 | `02-critique-titles.*` | Critique of my fact-checked v1 (`v1-beats.py`, 75 beats / 1,380 words; score 8.5/10) + edit list + 5 titles + 3 thumbnail concepts + pinned comment + 2 Shorts. |

## Call 01 → v1 (`v1-beats.py`)
Used: hook "The PR Calculation" + the happiest-day promise from hook 2 ("the same man… found the happiest day… for an ice-cream brand") as the cold-open payoff; "The Invented Feeling" framing (nobody bans anything; a feeling is invented) for the roadmap and the ending; the formula-variables beats, the "infinitely good weekend" true/false, the "did the equation make it feel more real?" you-moment, the Brew Monday beat, the helpline beat, the loop back to Christmas via "time since Christmas".

Rejected / corrected from call 01:
- "It is, **officially**, the most depressing day of the year" → "You'll hear it… they'll say" (nothing official about it).
- "A spokesperson for Porter Novelli **admitted** the goal was…" (loaded verb) → their own quoted words.
- "The formula might have been written **before the scientist even saw it**" (not in sources for Arnall specifically) → Goldacre's general finding "almost fully formed" + the other academic's offer.
- "a former part-time tutor who had actually **left the university months before the story broke**" — WRONG: the correction (Nov 2006) says he left in February (2006), *after* the Jan 2005 story → quoted verbatim, no timing claim.
- "The Royal College of Psychiatrists **calls** Blue Monday 'dangerously misleading'" — wrong attribution: those are Mind's words (quoted by RCPsych) → attributed to Mind.
- "the Canary Islands Tourism Board even **hired** Arnall" → "publicised Arnall visiting the islands" (source wording).
- "**Purely by coincidence**, it always fell in June" (sarcasm stated as fact) → "Always early summer. Always ice-cream weather."
- "People **consistently** rated the one with the math as higher quality" → "tended to be judged higher quality" + the maths/science/medicine exception.
- "Blue Monday is a lie" type absolutes → "the one saddest day is the invention; seasonal low mood is real".
- Draft was ~1,030 words → v1 written to 1,380, final 1,492.

## Call 02 critique → final (`process/beats.py`)
Applied:
- Hook too short (~26 s) → beat 1 lengthened and beat 5 now names all three earlier bans; hook beats 1–4 ≈ 32 s, roadmap ends 0:46. ✔
- Happiest-day chapter: an extra "best day to sell a holiday / an ice cream" beat (Gemini's idea, without its invented "quarterly sales targets"). ✔
- Backfire chapter: "First, the problem gets a name. Years later, the cure gets a campaign. Both times: book a trip." (Gemini's idea, without "get paid to debunk"). ✔
- Bridge at the end of WHY WE FALL FOR FORMULAS: "if the formula is fake, are the January blues fake too?" ✔
- Bridge at the end of THE REAL JANUARY: "the real problem… is the idea that your mood runs on a calendar… let's put this episode next to the other three." ✔
- Titles #2 (reworded) and #5 used; thumbnail ideas "formula trick" (→ B "FAKE MATHS") used; both Shorts ideas used (re-numbered to the final deck); pinned comment kept with edits.

Rejected from call 02 (fact-risk, fairness or tone):
- Seductive-allure insert after beat 60 (already in the script as the Eriksson-cited 2008 study).
- "It was about the **quarterly sales targets of frozen desserts**" (invented).
- "you **get paid** to debunk the problem you created" (implies payment to Arnall; not in sources).
- Title "Why You Feel Sad Every January (Is a Lie)" (contradicts M10 and is unkind to people with real low mood).
- Title "The Most Successful PR **Scam** in History" (defamation risk + unverifiable superlative).
- Thumbnail text "THEY LIED" (defamation risk) and "IT'S ALL FAKE" (seasonal low mood is real) → "IT'S A HOLIDAY AD" (A, recommended), "FAKE MATHS" (B), "SADDEST DAY?" (C).
- Launch thumbnail "The Formula Trick" → I recommend A: the grey-vs-sunny split tells the whole twist with no maths needed; B is the first A/B test.
