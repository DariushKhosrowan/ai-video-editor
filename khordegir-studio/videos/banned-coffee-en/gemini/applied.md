# Gemini rounds — what was used, what was rejected (2026-12-14)

Model `gemini-3-flash-preview`, `thinkingLevel: high`, JSON output, via `g.py` (key injected as a shell credential; retries with back-off on 503 / bad JSON). **Two large batched calls** (budget):

| Call | Files | What it did |
|---|---|---|
| 01 | `01-draft-hooks.*` | Full beat draft (72 beats, 1,073 words) + 3 hook options + pick. Context: verified facts C1–C11 + the full Christmas narration as style/structure reference. |
| 02 | `02-critique-titles.*` | Critique of my fact-checked v1 (`v1-beats.py`, 74 beats / 1,279 words; score 7.5/10) + edit list + 5 titles + 3 thumbnail concepts + pinned comment + 2 Shorts. |

## Call 01 → v1 (`v1-beats.py`)
Used: overall chapter flow, hook "The King vs The Cup" as the base (rewritten), the Khair Beg true/false myth-bust, "Women only serving" caveat, recognizance / two-day informing beats, the stolen-watches first mention, Lloyd's true/false idea (became a promise/payoff instead).

Rejected / corrected from call 01:
- Hook 2 "It survived fires, fatwas, and the secret police": "secret police" not in facts.
- "Chapter One/Two…" spoken labels (clash with the deck's chapter numbering, as in ep. 1).
- Murad "looking for someone to blame. And somewhere to stop the talk": motive not in facts → "answers with a crackdown" (C4 says "after the fire").
- "The King faces a financial and social revolt": overclaim → the petition only (C6).
- "He believes coffee is making his soldiers weak" (Frederick): not verified → dropped.
- "The scent of roasting coffee is hard to hide… kept their habits, just more quietly": unverified → rhetorical question "Did Germany give up coffee?".
- "From Mecca to London, the result is the same. The ban fails": absolute → "does every ban fail? No…".
- "A whole nation trying to stop a whole continent from drinking" (tease): wrong → "America bans alcohol."
- Ban "lasted less than a year" → "about a year" (June 1511 → by 1512).
- Draft was 1,073 words → v1 written to 1,279, final 1,396.

## Call 02 critique → final (`process/beats.py`)
Applied:
- Hook too long (45 s) → cut to ≈ 38 s on the lint clock; the 10-day failure lands at ~0:17. ✔
- "What we can say is" / "To be fair" sound like Wikipedia → rewritten. ✔
- Mecca → Istanbul dead zone → bridge/open loop "the next ban came with a fire, a sultan, and some very dark legends." ✔
- Prussia felt like an afterthought → open-loop guess beat before it ("which drink did he want instead?") + "roasting coffee becomes the king's business" beat. ✔
- Psychology too lecture-like → viewer "gotcha" beat ("coffee is illegal from tomorrow — want one now?"). ✔
- "17th-century internet" idea → kept as an analogy ("a social network, with real tables"), but grounded in the verified Prévost line (lord, baronet, shoemaker, tailor reading the same newspapers). ✔
- "Edward Lloyd sold data" idea → grounded in Lloyd's own page (regular news sheet on ships, cargo, foreign events; correspondents in European ports). ✔
- Titles #1–#4 and thumbnail concepts used (see PLAN §1, §3); thumbnail A text reworded; Short 1 used.

Rejected from call 02 (fact-risk or overclaim):
- "King Charles the Second just declared war on a bean" (vaguer than the real date and order).
- "the King panics" (inner state not in sources).
- "Their job? Prove coffee is a public health crisis" (intent not in sources).
- "he was erasing the places where people gathered to think" (interpretation stated as fact).
- "a clerk could learn the secrets of the Levant" (invented).
- "before the telegraph, his shop was the only place to find out…" ("only place" unverified).
- "the world's first global insurance hub" (unverified) → attributed line "its own history says it founded the modern insurance industry".
- Coffee sniffers "like bloodhounds" (embellishes a "reportedly" claim).
- "The more he squeezed, the more the black market boiled" (no source).
- Title "The Illegal Bean That Built the World Economy" (overclaim).
- Pinned comment "your morning latte is a 'threat to the government'" (misquotes the proclamation).
- Short on the "coffee sniffers" (unverified claim without its hedge).
