# Gemini rounds — what was used, what was rejected (2026-12-14)

Model: `gemini-3-flash-preview`, `thinkingLevel: high`, JSON output, via `g.py` (key injected by the proxy as a shell credential; never in a command). Three large batched calls:

| Call | Files | What it did |
|---|---|---|
| 01 | `01-hooks-rewrite-titles.*` | (a) 3 English cold opens + pick, (b) full 83-beat English narration, (d) 5 titles + 3 thumbnail concepts. Context: all verified facts + the full Persian 86-beat narration as structure reference. |
| 02 | `02-critique-fix.*` | (c) critique of my fact-checked v1 (`v1-draft.py`: hook, retention, pacing, payoff, fact risk, tone) + a revised beat list, revised titles, thumbnails limited to our images. |
| 03 | `03-packaging.*` | Title ranking, description hook/body, pinned comment, 3 Shorts, tags, hashtags, publish time. |

## Call 01 → v1 (`v1-draft.py`)
Hook pick: **"The Riot Focus (Action)"** (London 1647 → Canterbury → football → promise of the 1966 experiment). Kept as the base of the cold open; the other two (concept-led "forbidden fruit", "Cromwell myth-buster") were not used as openers, but the Cromwell myth-bust stays at beat 14.

Rejected / corrected from call 01:
- "banning anything usually makes us want it more" (hook): overclaim → "Why does a banned celebration come back stronger?".
- Puritans "believed Christmas was a 'monstrous superstition'": that phrase belongs to the mince-pie story (F6), not to Puritan doctrine → Bible / excess objection.
- "ignored the 1652 order that said shops MUST stay open": not stated by the sources as a mass ignoring of 1652 → used F10 (1656) only.
- The woodcut used twice (mid-England and the end) → kept only as the ending payoff.
- "Most people spend the day celebrating Kim Jong-un's grandmother": not verified → "Christmas Eve is the birthday of Kim Jong-suk, Kim Jong-un's grandmother" (F19).
- "By 1947, January 1st was made a day off": muddled (decree 1947, effective 1948) → dropped.
- Tajikistan "in 2015" only → 2015 and 2017, schools and universities (F16).
- "Forbidden fruit is always more tempting", "you can't stop the human brain from wanting exactly what it's told it can't have": absolute claims → softened ("can", "sometimes", "tends to").
- Spoken "Chapter One/Two…" labels dropped (they clashed with the deck's 7-chapter numbering).
- Thumbnail concepts needing images we don't have (a soldier with a sword over mince pies, a painted riot) → not used.

## Call 02 → final (`process/beats.py`)
Gemini's critique (score 7.5/10) and what I applied:
- Hook too wordy (97 words) → cut to 7 beats ≈ 39 s on the lint clock, football + the 1966 promise kept. ✔
- "wild detail" sounds like an AI transition → removed. ✔
- Cromwell: say "absent" (F9b's exact word) → "Cromwell was absent from Parliament when the 1647 ban passed." ✔
- Acts 4–5 risk becoming a list → added "Think about that…" (38), "The state couldn't kill the tradition, so it rebranded it" (43, Gemini's line), split North Korea into two beats, twist framing on Brunei true/false. ✔
- Stronger "so what" for the viewer's own psychology → new beat 77 ("do I want it, or do I just want my choice back?") and Gemini's line "A warning doesn't always repel. Sometimes it works like an invitation." (68). ✔
- Lines adopted from Gemini's revision: "So the law stood. Obedience didn't." (15), "Before the ban, it's just a thing. After the ban, it can become a symbol." (74, adapted). ✔

Rejected from call 02's revised beats (it introduced errors, and its word count fell to 1,355):
- "In America… the fines got bigger" / "The Fifty-Dollar Fine": false (same five shillings; ≈ $48) ✘
- Tajikistan moved into the Soviet chapter as "Even today, Tajikistan occasionally bans…": not verified wording ✘
- "smash shop stalls", "Christmas returned immediately": not in the sources ✘
- "often marking the birth of Christ on January 6th" (Iran): changes F23 → kept "Iranian Armenians mark the birth of Christ on 6 January" ✘
- "Brunei and the Maldives still restrict…": Fulidhoo is one island council, not the Maldives ✘ (also rejected in call 03's description)
- Dropped dates (11 May 1659, 28 Dec 1935) and the Brunei holiday twist → restored ✘
- "humans do not like being told what to celebrate" as the closing pattern → replaced by "Almost four centuries, one stubborn pattern." ✘

## Titles and thumbnails
- Call 01 titles: "Why Banning Christmas Usually Backfires" (pick), "The Failed 400-Year War on Christmas", "Why Governments Banned Christmas (And Why It Failed)", "The Psychology of Forbidden Holidays", "Christmas vs. The State: A History of Bans".
- Call 02 titles: "Christmas Banned: Why the Fight Often Backfires" (pick), "Why Banning Christmas Makes People Want It More", …
- Call 03 ranked my shortlist; #1 = **"Christmas Was Banned. Here's Why It Backfired"** (chosen), #2 "Christmas Was Illegal. So They Played Football." (A/B test candidate).
- Call 02 thumbnail pick: the 1652 woodcut concept → built as thumbnail A ("IT WAS ILLEGAL"), recommended.

## Call 03 (packaging)
Used with edits in `PLAN.md`: description hook (edited: "no holly" → "not even a green branch"), description body (fixed the Maldives overclaim), pinned comment (lightly edited), Shorts (beat ranges adjusted), tags (trimmed), publish time (Gemini: Sat 19 Dec 2026 18:00–20:00 GMT; I kept 19:00 GMT and added the reasoning for US/EU evenings).
