# Offline English dictionary on the prompter

Tap a word in the Studio prompter to learn it while you read — **in English**: the word, its base form, IPA, 🔊, then
for each part of speech its numbered definitions (📌 pins your favourite), 1–2 examples, **synonyms** and
**antonyms** (tap any of them to look it up; ← goes back), and ★ Save. Everything runs on your computer — no internet
after the one-time setup. Persian is optional and off (see the end).

## Setup (once)

Automatic: `python3 -m khordegir live` installs it in the background ([self-setup.md](self-setup.md)). By hand:

```bash
.venv/bin/python -m pip install wn          # or: python3 -m khordegir setup
python3 -m khordegir dictionary --install     # English only (default): ~16.5 MB download → ~133 MB on disk
```

`--english-only` is the default; `--with-persian` also installs the Persian dictionaries and the sentence translator
(`pip install ctranslate2 sentencepiece` too; ~143 MB more download, ~440 MB on disk in total).

The install downloads each file, checks its SHA-256, builds the IPA table, then looks up "remarkable", "running",
"happy" and "increase" to prove it works (with `--with-persian` it also translates a sentence). Run
`python3 -m khordegir dictionary` any time to see the status; `--lookup WORD` and `--translate "TEXT"` try it from the
terminal. Restart `khordegir live` and reload the Studio afterwards. (`KHORDEGIR_CACHE` / `KHORDEGIR_DICT_DIR` move
the folder `~/.cache/khordegir/dictionary/`.)

For 🔊 the Studio's offline English voice is used when installed (`pip install piper-tts` +
`python3 -m khordegir voices --install`, see `offline-reader.md`); otherwise the browser's own voice.

## In the Studio

| Do | Result |
|---|---|
| Click / tap a word | popup: word, IPA, ← base form (running ← run), 🔊; per part of speech: definitions (2 shown, up to 4 with more…), an example, synonyms, antonyms (— when none); ★ Save |
| 📍 beside a definition | pins it as your favourite for that word (📌, shown on top next time; kept with My words — pinning saves the word) |
| Tap a synonym / antonym | looks that word up in the same popup; ← returns |
| more… | the 3rd–4th definitions, each definition's own examples (up to 2), all synonyms (≤ 24) / antonyms (≤ 16), sources |
| Esc, ✕, a click elsewhere, the next beat | closes the popup |
| Click the prompter | never changes slides — use ← → (or Space / clicker) |
| Select a word or a phrase of up to 5 words (thin out) | dictionary entry for it |
| View → Dictionary: tap a word | on by default; off = taps step the prompter everywhere |
| View → ★ My words… | your saved words with the pinned definition (remove ×, Export CSV) |

Never while recording: the popup vanishes the moment Record starts and nothing opens until it stops. The popup never
takes keyboard focus, so → / Space / R / A … keep driving the prompter while it is open.

Antonyms come from WordNet's sense-level antonym relations; for a "satellite" adjective (remarkable, which WordNet
files under *extraordinary* and *significant*) the head adjective's antonyms count too (ordinary, insignificant), and
un-ADJECTIVE is added when WordNet has it (unremarkable). Synonyms are every other lemma of the matched senses.

### Persian (optional, off by default)

Preferences → Prompter → **Show Persian translations** (needs `--install --with-persian`) brings back the Persian
meaning in the popup, the Persian translation of a selected phrase / sentence, and View → "Persian translation under
the prompter text". With it off, nothing Persian is shown and selecting a phrase opens nothing.

## Server API (`khordegir live`)

* `GET /dict?word=running` (alias `/live/dict`) → `{word, lemma, lemmas, ipa, ipa_all, groups:[{pos, lemma, senses:[{id, pos, definition, examples, synonyms, antonyms}], examples, synonyms, antonyms}], senses, pos, examples, synonyms, antonyms, fa, sources, saved, pinned, ms}` — works with WordNet alone (`fa` stays `[]` without the Persian data; IPA needs CMUdict)
* `GET /translate?text=…&to=fa` (alias `/live/translate`, also POST JSON) → `{translation, sentences:[{en, fa}], cached, ms}` — Persian extras only; 503 otherwise
* `GET /live/dict/status` → `{wordnet, ipa, persian_dictionary, translator, english, persian, complete}`
* `GET /live/words`, `GET /live/words.csv`, `POST /live/words {word, lemma, definition, context, fa?}`, `POST /live/words/pin {word, pinned: {id, pos, definition} | null}`, `POST /live/words/remove {word}` — stored in `~/.khordegir/words.json` beside `prefs.json` (per user, every project).
* Not installed → HTTP 503 `{"ok": false, "error": "not installed", "hint": "…", "install": "python3 -m khordegir dictionary --install"}`.

Word lookups are cached in memory; translations in memory and in `cache.sqlite`.

## Sources and licences

| Part | Source | Licence |
|---|---|---|
| Definitions, POS, examples, synonyms, antonyms, lemmatisation | Open English WordNet 2024 via the `wn` package (Morphy) | CC BY 4.0 (data), MIT (`wn`) |
| IPA (US) | CMU Pronouncing Dictionary (cmusphinx/cmudict @7479086, 126k words), ARPAbet converted to IPA by the Studio | BSD-2-Clause |
| *Persian (optional)* — word meanings | English–Persian Dictionary v3.1 (shahabahreini), 164k entries | MIT — built on hossein1376's v2.4 (MIT), originally the "MHM Advance English-Persian Dictionary" (terms unknown); v3.1 rewrites were AI-generated |
| *Persian (optional)* — extra meanings, IPA fallback | koreader-dicts en-fa v1.5.0 (English Wiktionary via kaikki.org + PWN 3.0) | CC BY-SA 4.0 |
| *Persian (optional)* — sentence translation | Argos Translate en→fa 1.5, run with CTranslate2 + SentencePiece | runtimes MIT / Apache-2.0; model trained on OPUS corpora (mixed terms), downloaded by the user, never bundled |

None of the data is in the repository.
