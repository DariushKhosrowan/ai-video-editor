# Offline English dictionary on the prompter

Tap a word in the Studio prompter to learn it while you read — **in English**: the word, its base form, IPA, how
common it is, ▶ pronunciation (offline voice; 🌐 a real speaker's recording only when you ask), **pictures** of its meanings, a **simple definition** in easy English first, then — as "More detail" —
WordNet's numbered definitions for each part of speech (📌 pins your favourite), 1–2 examples, **synonyms** and
**antonyms**. **Every word** inside a definition, an example or a synonym list is a link: tap it to look it up (← walks
back). A 🔍 box looks up any word you type, with offline autocomplete. ★ Save keeps it in My words. The text
dictionaries run on your computer — no internet after the one-time setup; only the pictures themselves come from the
network (Wikimedia Commons), and when you are offline you see an icon where there is one, or no picture. Persian is
optional and off (see the end).

## Setup (once)

Automatic: `python3 -m khordegir live` installs it in the background ([self-setup.md](self-setup.md)). By hand:

```bash
.venv/bin/python -m pip install wn          # or: python3 -m khordegir setup
python3 -m khordegir dictionary --install     # English only (default): ~34 MB download → ~192 MB on disk
```

What the English install contains (each file SHA-256 checked; the v2 packs also after unpacking):

| Part | Download | On disk |
|---|---|---|
| WordNet (via `wn`) | 12.9 MB | 125.4 MB |
| CMUdict → IPA | 3.6 MB | 3.6 MB |
| Simple definitions `en-simple.sqlite` (v2) | 15.4 MB | 52.9 MB |
| Picture index `en-pictures.sqlite` (v2, incl. 479 offline icons) | 2.3 MB | 6.0 MB |

Pictures are not downloaded at install: each one is a ~10–40 KB Wikimedia Commons thumbnail (330 px wide; 1280 px when
enlarged) fetched only when you open a word that has one. An installed v1 dictionary gets the two v2 packs
automatically on the next `khordegir live` (background setup) or with the same `--install`.

`--english-only` is the default; `--with-persian` also installs the Persian dictionaries and the sentence translator
(`pip install ctranslate2 sentencepiece` too; ~143 MB more download, ~440 MB on disk in total).

The install downloads each file, checks its SHA-256, builds the IPA table, then looks up "remarkable", "running",
"happy" and "increase" (and their simple definitions) and checks that "apple" has a picture, to prove it works (with `--with-persian` it also translates a sentence). Run
`python3 -m khordegir dictionary` any time to see the status; `--lookup WORD` and `--translate "TEXT"` try it from the
terminal. Restart `khordegir live` and reload the Studio afterwards. (`KHORDEGIR_CACHE` / `KHORDEGIR_DICT_DIR` move
the folder `~/.cache/khordegir/dictionary/`.)

### Pronunciation: offline by default, 🌐 online sample on request

▶ (in the popup, ★ My words, Word Play and Word Levels) plays the **offline** pronunciation by default: the Studio's own
English voice on this computer (`pip install piper-tts` + `python3 -m khordegir voices --install`, see
`offline-reader.md`), else one of the browser's **on-device** voices — never an online Google / Microsoft voice, and it
never waits on the network. With no offline voice at all the status bar says how to install it.

**🌐** next to ▶ (single words only) plays an **online sample** — a real speaker's recording — only when you tap it.
The Studio asks a chain of **free sources that need no key** (`khordegir/pronounce.py`), each only while the ones
before it found nothing in your preferred accent:

1. **Wiktionary / Wikimedia Commons** — the word's English pronunciation section (accent from `a=US` / the file name,
   part of speech from the section or the file name);
2. **Lingua Libre** — volunteers' recordings on Commons (`LL-Q1860 (eng)-<speaker>-<word>.wav`);
3. **Free Dictionary API** (dictionaryapi.dev) — its `phonetics` audio.

It also tries the word's **other spellings in case** (warsaw → *Warsaw*, nasa → *NASA*, in the same request) and, when
nothing has the word itself, its **base form** from the offline dictionary data (the simple pack's inflection table:
tomatoes → *tomato*, children → *child*; then WordNet / suffix rules: recorded → *record*) — the status bar then says
"base form “tomato”". A word with **several recordings** keeps them all: *record* plays "noun · US" and shows small 🌐
buttons under the word for every other one ("verb · US", "verb · UK" …). Preferences → Prompter → Dictionary →
**Accent of online samples**: **US** (default — it matches the US IPA shown), UK, or Any; the others are still offered.

Each recording is downloaded once (through the Studio's resilient network layer) and kept in `say-cache/` beside the
pictures, so the next time it plays without internet and without data. The answers are cached too: found recordings
(their addresses) for 60 days, "no recording anywhere" for 7 days. When a source **rate-limits** the Studio (HTTP 429 /
503) it waits and retries a few seconds (Retry-After honoured), then leaves that source alone for a while and says
"🌐 The pronunciation servers are busy right now — try again in a moment" — never "offline", and that answer is not
remembered. When the network is slow (up to ~20 s) or fails the status bar says so quietly ("The online sample could not
be loaded (offline or slow network) — ▶ plays the offline voice") and ▶ keeps working; a word no source has says
"No online sample for …". **The dictionary text never needs the network — only this audio does.**

Pronunciations come out of Preferences → Prompter → Dictionary → **Pronunciation output**: *Same as Studio sound*
(default — Preferences → Recording → **Sound output device**, see below), System default, or any output, e.g. the
laptop speakers while headphones carry everything else.

Preferences → Prompter → Dictionary → **Pronunciation source**:

| Setting | ▶ and "read the word aloud when tapped" |
|---|---|
| **Offline (default)** | the offline voice; 🌐 only on request |
| **Online sample when available** | the online sample (cached, or fetched with a ~6 s limit), else — no recording, offline, slow — the offline voice at once |

The choice is saved the moment you pick it (no Save needed); Preferences → Prompter → ↺ Reset this section brings back
Offline. Phrases and sentences are always read with the offline voice. Nothing is played while recording. Taps on ▶ / 🌐
never change slides (← → do).

## In the Studio

| Do | Result |
|---|---|
| Click / tap a word | popup: word, IPA, ← base form (running ← run), frequency band (very common / common / less common / rare), ▶ (offline voice) and 🌐 (online sample, on request); pictures of its meanings (each captioned with the meaning it shows); **Simple** definitions (Simple English Wiktionary; English Wiktionary where Simple lacks the word or a part of speech); **More detail · WordNet** per part of speech: definitions (2 shown, up to 4 with more…; 1 when Simple is shown first), an example, synonyms, antonyms (— when none), a small picture beside a sense that has one; ★ Save |
| Tap a picture | enlarged, with the meaning it shows and its credit line — "Picture: author · licence (link) · Wikimedia Commons (link)"; ✕ or Esc goes back to the entry |
| Tap any word inside a definition or example | looks that word up in the same popup (its base form: "fruits" → fruit; punctuation stripped; small words like "of" are links too); ← walks back through every word you followed |
| 🔍 at the bottom of the popup | type any word: suggestions from the offline word list as you type (↑ ↓, Enter, or tap one); Enter looks it up and gives the keyboard back to the prompter; Esc clears |
| View → **Dictionary: read the word aloud when tapped** (also Preferences → Prompter) | off by default; on: the word you tap — in the prompter, inside the popup, a suggestion — is spoken at once with the **Pronunciation source** (offline voice by default). Never while recording |
| Preferences → Prompter → Dictionary → **Show first** | Simple definitions (default) or WordNet (detailed) first; the other one follows |
| Preferences → Prompter → Dictionary → **Show pictures of the meanings** | on by default; off = no pictures, nothing loaded from the network |
| 📍 beside a definition | pins it as your favourite for that word (📌, shown on top next time; kept with My words — pinning saves the word) |
| Tap a synonym / antonym | looks that word up in the same popup; ← returns |
| more… | the 3rd–4th definitions, each definition's own examples (up to 2), all synonyms (≤ 24) / antonyms (≤ 16), sources |
| Esc, ✕, a click elsewhere, the next beat | closes the popup |
| Click the prompter | never changes slides — use ← → (or Space / clicker) |
| Select a word or a phrase of up to 5 words (thin out) | dictionary entry for it |
| View → Dictionary: tap a word | on by default; off = taps step the prompter everywhere |
| View → ★ My words… | your saved words with the pinned definition (remove ×, Export CSV); its 🔍 box filters the list and looks any word up (the popup opens over the dialog) |
| View → ▶ Word Play… (or ▶ Play in ★ My words) | a ~10-round game with your saved words — pictures, simple definitions, listening + spelling, gaps, synonyms / antonyms, matching pairs — with Leitner spaced review, XP and a day streak; see [word-game.md](word-game.md) |

Never while recording: the popup vanishes the moment Record starts and nothing opens (and nothing is read aloud) until
it stops. The popup never takes keyboard focus, so → / Space / R / A … keep driving the prompter while it is open — only
the 🔍 box takes the keyboard while you type in it.

### Pictures: how a picture is matched to a meaning

A picture belongs to one WordNet **sense**, never just to a spelling — "bank" (the money one) shows a bank building,
"bank" (the river side) shows nothing unless that sense has its own. The index (built by `tools/build_dictionary_v2.py`)
comes from:

1. **Wikidata items that carry a WordNet 3.1 synset ID (P8814) and an image (P18)** — 27,568 senses. The ID is mapped
   to Open English WordNet 2024 through the Collaborative Interlingual Index (CILI `ili-map-pwn31.tab` → the OEWN
   synset's ILI); 50 IDs had no OEWN synset and were dropped.
2. **English noun lexemes on Wikidata whose sense names an item with an image (P5137 → P18)** and no WordNet ID —
   1,787 more senses. The lemma is matched to its only OEWN noun sense, or to the sense whose definition shares ≥ 2
   content words with the item's description; 1,914 ambiguous ones were skipped (a wrong picture is worse than none).
3. **OpenMoji icons** (479 senses, stored in the pack, work offline) — the emoji's name matched to an OEWN noun sense
   under its emoji group's WordNet category (food → food / fruit / dish, animals → animal / plant, objects → artifact…),
   ranked by the emoji's tags.

Only files whose Commons licence is public domain, CC0, CC BY or CC BY-SA (any version / port) are kept — 772 GFDL,
FAL, "Attribution", "No restrictions", GPL, OGL … files were dropped. Each picture keeps its author, licence and links.

Coverage (data of 2026-12-23): **29,355 senses with photos/drawings (34,833 images)** + 479 with icons = 29,429 senses;
18,856 of them are common-noun senses, the rest are people, places and other names; **55,220 words** have at least one
pictured sense. Common concrete nouns are covered well (apple, dog, bicycle, bank, chair, guitar, house, car, tree…);
abstract words (happy, remarkable) have none. Wikidata's WordNet links are community-made, so an odd picture is
possible.

### Simple definitions

From **Simple English Wiktionary** (written for learners, in basic English) — 23,526 words — and, for words or parts of
speech it lacks, **English Wiktionary** glosses — 72,239 words; 92,542 words in all, plus 108,688 inflected forms
(ran → run, children → child, happier → happy). Inflection-only senses ("The simple past of run.") are turned into
links to the base word; obsolete, archaic, rare, offensive senses are left out; for a word WordNet knows, English
Wiktionary only adds the parts of speech WordNet also has (no "to apple"). The frequency band comes from **wordfreq**
(Zipf ≥ 5 very common, ≥ 4 common, ≥ 3 less common, else rare). The 🔍 autocomplete reads the same pack's 161,598
headwords (WordNet lemmas included), most frequent first.

Antonyms come from WordNet's sense-level antonym relations; for a "satellite" adjective (remarkable, which WordNet
files under *extraordinary* and *significant*) the head adjective's antonyms count too (ordinary, insignificant), and
un-ADJECTIVE is added when WordNet has it (unremarkable). Synonyms are every other lemma of the matched senses.

### Persian (optional, off by default)

Preferences → Prompter → **Show Persian translations** (needs `--install --with-persian`) brings back the Persian
meaning in the popup, the Persian translation of a selected phrase / sentence, and View → "Persian translation under
the prompter text". With it off, nothing Persian is shown and selecting a phrase opens nothing.

## Server API (`khordegir live`)

* `GET /dict?word=running` (alias `/live/dict`) → `{word, lemma, lemmas, ipa, ipa_all, groups:[{pos, lemma, senses:[{id, pos, definition, examples, synonyms, antonyms, pictures?, emoji?}], examples, synonyms, antonyms}], senses, pos, examples, synonyms, antonyms, fa, sources, saved, pinned, ms}` plus (v2, added fields only — older clients keep working):
  * `simple: [{pos, word, lemma, source: "simple"|"wikt", source_name, senses:[{id, pos, definition, examples, labels}]}]` — base form first (running → run), `[]` without the pack;
  * `level: {zipf, band}`;
  * `pictures: [{id, pos, lemma, definition, picture: {thumb, full, page, file, w, h, licence, licence_url, artist, wikidata, credit} | null, emoji: {hex, name, url, credit} | null}]` (≤ 6 senses), and the same `pictures` / `emoji` on each WordNet sense;
  * `installed.simple`, `installed.pictures`.
  Works with WordNet alone (`fa` stays `[]` without the Persian data; IPA needs CMUdict); with only the simple pack it answers from that.
* `GET /live/dict/say?word=thorough[&accent=us|uk|any][&variant=ID][&cached=1][&timeout=S]` → the word's online sample (audio; headers `X-Khordegir-Cache: hit|miss`, `X-Khordegir-Variant` (its id), `X-Khordegir-Variants` (how many recordings), `X-Khordegir-Label` (URL-encoded, e.g. "verb · US"), `X-Khordegir-Source`), fetched only when the Studio asks for it (🌐 or the "online" Pronunciation source). `cached=1` never touches the network; `timeout` is the stall limit (1–15 s). No clip → `{ok: false, reason, error}`: 404 `none` (no source has a recording of the word or its base form; remembered 7 days), 404 `not_cached`, 404 `invalid`, 503 `busy` (rate-limited; `retry_after` + a `Retry-After` header; not remembered), 503 `offline` (network failed / too slow; asked again next time).
* `GET /live/dict/say/variants?word=record[&accent=][&cached=1]` → `{ok, status, variants: [{id, label, accent, pos, source, source_name, form, via: exact|case|lemma, file, url}]}` (no audio downloaded).
* `GET /live/dict/suggest?q=ban&limit=8` → `{words: ["ban", "bank", "band", …]}` (offline; CMUdict words when the simple pack is missing)
* `GET /live/dict/emoji/<HEX>.svg` → an OpenMoji icon from the picture pack (offline)
* `GET /translate?text=…&to=fa` (alias `/live/translate`, also POST JSON) → `{translation, sentences:[{en, fa}], cached, ms}` — Persian extras only; 503 otherwise
* `GET /live/dict/status` → `{wordnet, ipa, simple, pictures, persian_dictionary, translator, english, learner, persian, complete, simple_stats, pictures_stats}` — `complete` = English + the two v2 packs
* `GET /live/words`, `GET /live/words.csv`, `POST /live/words {word, lemma, definition, context, fa?}`, `POST /live/words/pin {word, pinned: {id, pos, definition} | null}`, `POST /live/words/remove {word}` — stored in `~/.khordegir/words.json` beside `prefs.json` (per user, every project).
* `GET /live/words/progress?today=` / `POST /live/words/progress` — Word Play's spaced-review state, XP and streak in `~/.khordegir/words-progress.json` ([word-game.md](word-game.md)).
* Not installed → HTTP 503 `{"ok": false, "error": "not installed", "hint": "…", "install": "python3 -m khordegir dictionary --install"}`.

Word lookups are cached in memory; translations in memory and in `cache.sqlite`.

## Sound output device (every Studio sound)

Preferences → Recording → **Sound output device (Studio sounds)**: System default (default), 🔈 Laptop speakers (listed
even while a plug in the combo jack — e.g. the BOYA mic — hides them), the jack, HDMI, USB, Bluetooth. Every Studio
*playback* sound follows it: pronunciations (🌐 and the offline voice), Word Play / Word Levels, the job-done chime, the
stage's sound effects, the read-aloud voice and the previews (voice before/after, music, takes). Its own overrides:
Prompter → Dictionary → **Pronunciation output** (*Same as Studio sound* by default) and the 🎧 vibe music's Output device
(its own pick, or *Same as Studio sound*). Saved at once, remembered by device id + name, ↺ Reset this section brings
back System default; an unplugged device → System default until it comes back. **Recording is not affected**: the take
is always the microphone alone.

Choosing the hidden laptop speakers runs the same helper as the vibe picker (`audio_out.py`: forced Speakers port +
WirePlumber rule → auto-mute off → Pro Audio → a direct sink); **Still silent? Try the next way**, **↩ Undo** and
**▶ Test** sit under the list. Chrome, Edge and the desktop app route each sound with `setSinkId`; where the page can't
reach the output (Firefox, or a sink the browser doesn't list yet) the Studio server plays pronunciations into that
sink (`POST /live/audio/play?sink=` → ffmpeg → pacat / pw-cat; only listed playback sinks) and other sounds stay on
System default. The browser's own speech voice (used only when the Studio's offline voice is not installed) can't be
routed. The mic monitor (hearing yourself) is not moved. Code: `live_ui/sound-output.js`; tests:
`tests/test_sound_output.py`.

## Sources and licences

| Part | Source | Licence |
|---|---|---|
| Definitions, POS, examples, synonyms, antonyms, lemmatisation | Open English WordNet 2024 via the `wn` package (Morphy) | CC BY 4.0 (data), MIT (`wn`) |
| IPA (US) | CMU Pronouncing Dictionary (cmusphinx/cmudict @7479086, 126k words), ARPAbet converted to IPA by the Studio | BSD-2-Clause |
| Simple definitions | Simple English Wiktionary (dump 2026-12-02) + English Wiktionary, extracted by kaikki.org / wiktextract (Tatu Ylonen, LREC 2022) | CC BY-SA 4.0 |
| Frequency band, autocomplete ranking | wordfreq (Robyn Speer et al.) word frequencies | data CC BY-SA 4.0 (code Apache-2.0; only the numbers are in the pack) |
| Picture index | Wikidata (P8814, P18, lexeme P5137) mapped through CILI (globalwordnet/cili) | CC0 (Wikidata), CC BY 4.0 (CILI) |
| 🌐 Online pronunciation (audio only, on request) | Wiktionary / Wikimedia Commons recordings, Lingua Libre (Commons), Free Dictionary API (dictionaryapi.dev) | each recording's own licence (mostly CC BY-SA / CC0); downloaded on request, never bundled |
| Pictures | Wikimedia Commons — each file's own licence and author, shown on the picture | public domain, CC0, CC BY, CC BY-SA only; loaded from the network, never bundled |
| Offline icons | OpenMoji 15.1 ("All emojis designed by OpenMoji – the open-source emoji and icon project") | CC BY-SA 4.0 |
| *Persian (optional)* — word meanings | English–Persian Dictionary v3.1 (shahabahreini), 164k entries | MIT — built on hossein1376's v2.4 (MIT), originally the "MHM Advance English-Persian Dictionary" (terms unknown); v3.1 rewrites were AI-generated |
| *Persian (optional)* — extra meanings, IPA fallback | koreader-dicts en-fa v1.5.0 (English Wiktionary via kaikki.org + PWN 3.0) | CC BY-SA 4.0 |
| *Persian (optional)* — sentence translation | Argos Translate en→fa 1.5, run with CTranslate2 + SentencePiece | runtimes MIT / Apache-2.0; model trained on OPUS corpora (mixed terms), downloaded by the user, never bundled |

None of the data is in the repository. The v2 packs (`en-simple.sqlite.gz`, `en-pictures.sqlite.gz`) are assets of the
GitHub release [`dictionary-data-v2`](https://github.com/DariushKhosrowan/ai-video-editor/releases/tag/dictionary-data-v2),
built by `python3 tools/build_dictionary_v2.py --work /tmp/dv2 all` (WDQS + Commons API + kaikki.org; ~10 min, ~560 MB
of downloads cached in `--work`); rebuild, upload, then update the sizes + SHA-256 in `SOURCES` (`khordegir/dictionary.py`).
