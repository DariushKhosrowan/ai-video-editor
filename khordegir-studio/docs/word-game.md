# Word Play — learn your saved words

A short game in the Studio that asks **only the words you saved** with ★ in the dictionary popup
([dictionary.md](dictionary.md)), with spaced review so each word comes back when it is about to be forgotten.

## Open it

* **View → ▶ Word Play… (learn your saved words)**, or
* **View → ★ My words… → ▶ Play**.

It never opens while recording, and it closes the moment Record starts (nothing is read aloud then).

## A session

About **10 rounds**, mixing these modes (each round picks one the word supports, never the same mode twice in a row):

| Mode | You see | You answer |
|---|---|---|
| Picture → word | the picture of the word's meaning (Wikimedia Commons when online; the offline OpenMoji icon otherwise) | 1 of 4 words |
| Definition → word | its **simple** definition (Simple English Wiktionary; else the pinned / WordNet one), the word hidden | 1 of 4 words |
| Word → definition | the word, IPA, 🔊 | 1 of 4 definitions (the pinned definition first) |
| Listen → spell | 🔊, IPA, number of letters | type it (one letter off says "so close" but counts as wrong) |
| Fill the gap | an example sentence (dictionary examples, or the prompter sentence you saved it from) with the word hidden | 1 of 4 words |
| Synonym / antonym | "Which word means the same as / the opposite of …?" | 1 of 4 words |
| Matching pairs | 4 words and 4 short meanings (at most one board per session) | tap a word, then its meaning |

**Distractors** come from your other saved words (similar ones first: same part of speech, same first letter, similar
length) — never a synonym of the asked word. With few saved words, similar dictionary words (same beginning, from the
offline word list) and common words fill in; they are never graded. **0–3 saved words:** the game offers common words
(apple, journey, brave, whisper…) to add with one tap, and with 1–3 words you can also play with just those.

Keys: **1–4** choose (pairs: **1–4** the words, **5–8** the meanings), **Enter** checks / next / play again, **Esc**
closes. Everything is a big button for touch.

Sound: 🔊 always plays on a tap. A word is read aloud **by itself** (when the answer is shown, and at the start of a
listening round) only when **View → Dictionary: read the word aloud when tapped** is on. The offline Studio voice is used
when installed, else the browser's voice. Pictures follow Preferences → Prompter → **Show pictures of the meanings**
(off = no picture rounds, nothing from the network).

## Review scheduling (Leitner)

Each saved word sits in a box 1–5:

| Box | Next review after a right answer |
|---|---|
| 1 | 1 day |
| 2 | 2 days |
| 3 | 4 days |
| 4 | 8 days |
| 5 | 16 days |

* A new word answered right goes to box 2; a due word answered right moves up one box.
* A wrong answer sends it back to box 1, due again today.
* Practising a word before it is due counts the answer but does not move it up (no inflation).
* Only the first answer for a word in a session moves its box; later rounds of it give XP only.
* A session asks the due words first (lowest box, oldest due), then up to 5 new ones, then the soonest-due rest.

The top bar shows 🔥 the **day streak** (days in a row with at least one round; it survives until the end of the next
day), ⭐ **XP** (10 per right answer, 12 for spelling, +2 per combo step up to +10; pairs: 4 a pair + 5 for no misses)
and 📅 how many saved words are **due** today. The end screen has a small CSS-only celebration, your score and the words
to practise.

## Storage and API

Progress is kept in `~/.khordegir/words-progress.json`, beside `words.json` (per user, for every project). The game
sends it in **batches**: every 4 reviewed words, at the end of a session, when you close it, and with `sendBeacon` when
the page goes away — never on a timer.

* `GET /live/words/progress?today=YYYY-MM-DD` → `{ok, progress: {word: {box, due, reps, lapses, right, wrong, last}},
  stats: {xp, streak, best, day, days, rounds, played_today}, due, new, total, today}` — only words that are still saved.
* `POST /live/words/progress {day, reviews: [{word, box, due, reps, lapses, right, wrong, last}], xp, rounds}` → the
  same snapshot plus `updated`. The server clamps the box to 1–5, ignores bad dates and words that are no longer saved,
  and never lets an older `day` (a skewed clock) break the streak. Bad JSON → 400.

Works offline: the words, definitions, examples, synonyms, IPA and icons come from the offline dictionary; only the
Wikimedia pictures need the network, and they are skipped (icon or no picture round) without it. Without the dictionary
installed, the saved definition is used (definition, pairs and listening rounds only).

Code: `khordegir/live_ui/wordplay.js` (logic + UI), `wordplay.css`, `khordegir/word_progress.py`; tests:
`tests/test_word_play.py` (store, endpoints, the game logic in node, a whole session in Chromium).
