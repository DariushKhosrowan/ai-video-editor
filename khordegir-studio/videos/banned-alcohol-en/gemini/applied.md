# Gemini rounds — what was used, what was rejected (2026-12-14)

Model `gemini-3-flash-preview`, `thinkingLevel: high`, JSON output, via `g.py` (key injected as a shell credential, never in the command; retries with back-off on 503 / bad JSON). **Two large batched calls**:

| Call | Files | What it did |
|---|---|---|
| 01 | `01-draft-hooks.*` | Full beat draft (53 beats, ~1,020 words) + 3 hook options + pick. Context: verified facts A1–A15 + the full Coffee (ep. 2) narration as style/structure reference. |
| 02 | `02-critique-titles.*` | Critique of my fact-checked v1 (`v1-beats.py`, 79 beats / 1,372 words; score 8.2/10) + edit list + 5 titles + 3 thumbnail concepts + pinned comment + 2 Shorts. |

## Call 01 → v1 (`v1-beats.py`)
Used: hook "The Poison Twist" as the base (government poison → ≥10,000 estimated deaths → "drinking itself wasn't even illegal"), the "drinking was a federal crime? FALSE" myth-bust idea, the chapter order, the grape-juice and Section 29 loophole beats, the homicide true/false with an honest "it's complicated", the "choosing to stop vs being forced to stop" Dry January you-moment.

Rejected / corrected from call 01:
- Hook 2 "doctors were making **40 million dollars** selling whiskey prescriptions… the most profitable 'ban' in history": superlative unverified → "$40 million in fees, 1921–1930" with an explicit "not 40 million prescriptions" beat.
- "Imagine the government **intentionally** poisoning your drink to teach you a lesson" (intent/motive not in sources) → "it makes the alcohol more poisonous" (Treasury required more deadly additives, A5).
- "anyone with enough money just bought out the liquor stores" (unverified) → "a lot of people… stockpiled" (A3).
- "Some cities saw a suspicious spike in the number of people needing wine for ceremonies" (unverified) → dropped.
- "a pint of whiskey every ten days… the only legal way to get hard liquor" (unverified) → dropped.
- FDR "I think this would be a good time for a beer" (quote not verified today) → dropped.
- "Prohibition caused the highest homicide rate in U.S. history" (wrong scope: the source says "first half of the 20th century") → busted as FALSE with the correct scope.
- "We release a new 'Banned' story every week" (not true) → plain subscribe line.
- "it didn't stop the bootleggers; it just killed the customers" (unverified absolute) → Norris's own words.
- "Blue Monday is a lie" in the tease → "turns out to be a marketing stunt" (ep. 4 handles the nuance: low mood is real).
- 19% Dry January stat: kept out of narration (not re-opened today); only the Dry January framing is used.
- Draft was ~1,020 words → v1 written to 1,372, final 1,480.

## Call 02 critique → final (`process/beats.py`)
Applied:
- Chapters ending without an open loop (linter + Gemini) → bridges added: "where did all those drinkers go?" (end of THE POISON), "why do the health records tell a different story?" (end of SPEAKEASY CITY), "better health numbers… a booming black market… it took an economic collapse" (end of HONEST PART), "why did a ban that won a landslide in 1919 collapse within fourteen years?" (end of REPEAL). ✔
- "Expand the poison chapter" → one fact-safe beat: "drinking it wasn't a federal crime. The bottle didn't care." ✔
- Titles #1, #4 (reworded), #5 used (PLAN §1); thumbnail concepts A ("THEY POISONED IT") and B ("$40M LOOPHOLE") used; C rewritten; both Shorts ideas used (re-numbered to the final deck).

Rejected from call 02 (fact-risk or overclaim):
- Hook add-on "the government… started a **chemical war on their own citizens**" (loaded framing, not in sources).
- "Methanol alone can cause blindness or permanent nerve damage" (true in general, but not in the verified list for this video) and "the Treasury was essentially **weaponizing the bottle to force compliance**" (motive not in sources).
- "Thirteen years of dry law were gone **in a single afternoon**" (wrong) → "collapse within fourteen years".
- "more power for the mob" → "a booming black market" (A10 wording).
- Title "The Time the US Government Poisoned the Alcohol Supply" (it was *industrial* alcohol) → "The US Made Alcohol More Poisonous. It Didn't Stop Drinking."
- Title "Why Banning Alcohol Only Made It More Popular" (contradicts A11: consumption fell at first).
- Title "How Doctors Won Prohibition" (overclaim) → "The $40 Million Prescription Loophole".
- Thumbnail C text "IT BACKFIRED" (repeats the title) → "DRY FOR 13 YEARS".
- Pinned comment "…that choice was taken away—and that's exactly why it failed" (single-cause overclaim) → rewritten.
- Launch thumbnail "The Doctor's Secret" → I recommend A (face-less but the strongest emotion + the cold open); B is the first A/B test.
