# Word Play and Word Levels

* **Word Play** asks the words you saved (★ My words) with spaced review — below.
* **Word Levels** teaches new words from the dictionary, world by world and level by level, the most useful words
  first — [further down](#word-levels--learn-new-words-level-by-level). Words you learn there join Word Play's review.

## Word Play — learn your saved words

A short game in the Studio that asks **only the words you saved** with ★ in the dictionary popup
([dictionary.md](dictionary.md)), with spaced review so each word comes back when it is about to be forgotten.

### Open it

* **View → ▶ Word Play… (learn your saved words)**, or
* **View → ★ My words… → ▶ Play**.

It never opens while recording, and it closes the moment Record starts (nothing is read aloud then).

### A session

About **10 rounds**, mixing these modes (each round picks one the word supports, never the same mode twice in a row):

| Mode | You see | You answer |
|---|---|---|
| Picture → word | the picture of the word's meaning (Wikimedia Commons when online; the offline OpenMoji icon otherwise) | 1 of 4 words |
| Definition → word | its **simple** definition (Simple English Wiktionary; else the pinned / WordNet one), the word hidden | 1 of 4 words |
| Word → definition | the word, IPA, ▶ 🌐 | 1 of 4 definitions (the pinned definition first) |
| Listen → spell | ▶ 🌐, IPA, number of letters | type it (one letter off says "so close" but counts as wrong) |
| Fill the gap | an example sentence (dictionary examples, or the prompter sentence you saved it from) with the word hidden | 1 of 4 words |
| Synonym / antonym | "Which word means the same as / the opposite of …?" | 1 of 4 words |
| Matching pairs | 4 words and 4 short meanings (at most one board per session) | tap a word, then its meaning |

**Distractors** come from your other saved words (similar ones first: same part of speech, same first letter, similar
length) — never a synonym of the asked word. With few saved words, similar dictionary words (same beginning, from the
offline word list) and common words fill in; they are never graded. **0–3 saved words:** the game offers common words
(apple, journey, brave, whisper…) to add with one tap, and with 1–3 words you can also play with just those.

Keys: **1–4** choose (pairs: **1–4** the words, **5–8** the meanings), **Enter** checks / next / play again, **Esc**
closes. Everything is a big button for touch.

Sound: ▶ always plays on a tap — the **offline** voice by default (the Studio voice, else an on-device browser voice;
never the network) — and 🌐 next to it plays the word's online sample (a real speaker's recording, downloaded once and
kept) only when tapped; see [dictionary.md](dictionary.md#pronunciation-offline-by-default--online-sample-on-request).
Preferences → Prompter → Dictionary → **Pronunciation source** = "Online sample when available" makes ▶ use the sample
when there is one. A word is read aloud **by itself** (when the answer is shown, and at the start of a listening round)
only when **View → Dictionary: read the word aloud when tapped** is on. Pictures follow Preferences → Prompter → **Show pictures of the meanings**
(off = no picture rounds, nothing from the network).

### Review scheduling (Leitner)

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

### Storage and API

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

## Word Levels — learn new words level by level

Open it with **View → 🗺 Word Levels… (learn new words level by level)**, **★ My words → 🗺 Levels** or the
**🗺 Levels** button at the top of Word Play. Like Word Play it never opens while recording and closes the moment Record
starts.

### Worlds

Every word of the offline dictionary has a category — the WordNet *lexicographer file* of its main sense
(`noun.food`, `verb.motion`, `adj.all` …). Word Levels merges the 45 categories into 15 friendly **worlds**:

| World | WordNet categories |
|---|---|
| 🍎 Food & Drink | noun.food, verb.consumption |
| 🧑 People | noun.person |
| 💪 Body & Health | noun.body, verb.body, noun.state |
| 💛 Feelings | noun.feeling, verb.emotion, noun.motive |
| 🐾 Animals | noun.animal |
| 🌿 Nature & Weather | noun.plant, noun.object, noun.phenomenon, noun.substance, verb.weather |
| 🗺️ Places | noun.location |
| 🔧 Things & Tools | noun.artifact |
| 🏃 Moving & Travel | verb.motion |
| 💬 Talking & Writing | noun.communication, verb.communication |
| 🧠 Mind & Senses | noun.cognition, verb.cognition, verb.perception |
| ⏰ Time & Events | noun.time, noun.event, noun.process |
| 🏛️ Work, Money & Society | noun.act, noun.group, noun.possession, verb.possession, verb.social, verb.competition |
| ✋ Everyday Actions | verb.contact, verb.change, verb.creation, verb.stative |
| 🎨 Describing Words | adj.all, adj.ppl, adj.pert, adv.all, noun.attribute, noun.shape, noun.quantity, noun.relation |

A word belongs to one world: the category of the first WordNet sense of its main part of speech (the first part of
speech of its learner entry). *bank* is in Work, Money & Society, *run* in Moving & Travel.

### Levels

Inside a world the words are sorted by **value** — how often they are used (wordfreq Zipf frequency; +0.25 when Simple
English Wiktionary has a learner definition) — and cut into **levels of 10 words**: level 1 has the most useful words,
the later levels rarer ones (each level shows its band: very common, common, less common, rare). A world has at most 60
levels (600 words); a last chunk of fewer than 5 words joins the level before it.

Left out: words rarer than Zipf 2.5 (very obscure), offensive words (a block list, and entries whose main meaning — or
every meaning — is labelled vulgar, offensive, derogatory or a slur; *head* with one slang sense stays), proper nouns
(names: only capitalised in WordNet or the learner entry), function words (*the*, *of*: no WordNet sense), inflections
without their own entry (*ran* → *run*), non-letters and one-letter words.

The worlds are built **offline** from the installed packs (`en-simple.sqlite` + WordNet) by `khordegir/word_levels.py`
and cached in `word-levels.json` in the dictionary folder; they are rebuilt only when a pack or the builder changes.
The first time Word Levels opens it builds them in the background (the map says "Preparing the word worlds…"); `python3
-m khordegir dictionary --levels` builds them at once, and `dictionary --install` does it after installing.

### Playing a level

1. **Meet the words** — the 10 words with IPA, ▶ (the offline voice; 🌐 beside it plays a real speaker's
   recording on request), part of speech, the simple meaning and the offline icon when the dictionary has one.
2. **The quiz** — one round per word, in Word Play's round types (picture → word, definition → word, word →
   definition, ▶ listen → spell, fill the gap, synonym / antonym, one matching-pairs board). Distractors come from the
   level's neighbours in the same world and are never graded. Keys **1–4** (pairs **1–8**), **Enter**, **Esc**.
3. **The result** — 8 of 10 right (**80 %**) passes: ★ (80 %), ★★ (90 %), ★★★ (100 %). Passing opens the next level of
   that world; the best stars are kept. Level 1 of every world is always open.

The **map** shows each world with its current level, its stars and a progress bar, plus the total stars and how many
words you have passed. **★ Most valuable next** (or **Enter** on the map) opens the best level to play across all
worlds: in each world the first level not passed yet, and of those the one with the most frequent words.

### Spaced review, XP and streak

The words of a **passed** level are added to **★ My words** with their Leitner state (right → box 2, due in 2 days;
wrong → box 1, due today), so **Word Play** brings them back when they are about to be forgotten. Turn this off on the
map ("Add the words of passed levels to ★ My words"); words you had saved already are always updated. XP (same points
as Word Play) and the day streak are shared with Word Play.

### Pictures, sound, offline

Everything works offline except Wikimedia pictures and the 🌐 online samples (only when asked for). A picture is loaded only for the round that
shows it, through the cached proxy `/live/dict/img` (offline: the OpenMoji icon, or the meaning as the clue); the "Meet
the words" list shows only the offline icons. Words are read aloud by themselves only with **View → Dictionary: read
the word aloud when tapped**; ▶ (offline) and 🌐 (online sample) always work on a tap; nothing is read while recording.

### Storage and API

`~/.khordegir/levels-progress.json`, beside `words.json` and `words-progress.json`:
`{"levels": {"food:1": {stars, best, right, total, plays, last}}, "settings": {"feed": true}}`. A level's result is
sent **once**, when it ends; closing the window mid-level (or leaving the page, with `sendBeacon`) sends only the XP of
the rounds played — never one request per answer.

* `GET /live/levels?today=YYYY-MM-DD` → `{ok, ready, building, error?, hint?, worlds: [{id, name, icon, blurb, words,
  levels: [{n, band, zipf, count}]}], progress: {levels, settings}, next: {world, level, name, icon, band}, summary:
  {stars, max_stars, levels_passed, levels, words_done, words_total}, stats, review_due, word_progress}`.
* `GET /live/levels/level?world=food&n=3` → `{ok, world, name, icon, n, band, words, pool, levels}` (404: no such level).
* `POST /live/levels/progress {day, world, level, results: [{word, correct}], reviews: [{word, box, due, …}],
  meanings: {word: text}, xp, rounds, settings?: {feed}}` → the snapshot plus `level: {stars, best, right, total,
  plays, earned, passed, unlocked_next}`. A locked level, an unknown level or bad JSON → 400; words that are not in the
  level are ignored.

Code: `khordegir/word_levels.py` (builder, cache, progress), `khordegir/live_ui/wordlevels.js` + `wordlevels.css` (the
game; it reuses the round logic of `wordplay.js`); tests: `tests/test_word_levels.py`.
