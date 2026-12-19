# Offline dictionary & Persian translator on the prompter

Tap a word in the Studio prompter to learn it while you read: Persian meaning (right-to-left, Vazirmatn), IPA,
part of speech, English definitions, an example, synonyms, 🔊 pronunciation and ★ Save. Select a phrase or a whole
sentence to see its Persian translation. Everything runs on your computer — no internet after the one-time setup.

## Setup (once)

```bash
pip install wn ctranslate2 sentencepiece
python3 -m khordegir dictionary --install     # ~156 MB download → ~433 MB in ~/.cache/khordegir/dictionary/
```

The install downloads each file, checks its SHA-256, converts the dictionaries into one SQLite file, then looks up
"remarkable" and "running" and translates a sentence to prove it works. Run `python3 -m khordegir dictionary` any time
to see the status; `--lookup WORD` and `--translate "TEXT"` try it from the terminal. Restart `khordegir live` and
reload the Studio afterwards. (`KHORDEGIR_CACHE` / `KHORDEGIR_DICT_DIR` move the folder.)

For 🔊 the Studio's offline English voice is used when installed (`pip install piper-tts` +
`python3 -m khordegir voices --install`, see `offline-reader.md`); otherwise the browser's own voice.

## In the Studio

| Do | Result |
|---|---|
| Click / tap a word | popup: word, IPA, ← base form (running ← run), Persian meaning, definitions, example, 🔊, ★ Save, more… |
| Select a phrase / sentence (drag, double-tap + drag, long-press on a phone) | its Persian translation |
| Esc, ✕, a click elsewhere, the next beat | closes the popup |
| Click blank prompter space | steps back / forward as before |
| View → Dictionary: tap a word | on by default; off = taps step the prompter everywhere |
| View → Persian translation under the prompter text | the current beat in Persian (off by default) |
| View → ★ My words… | your saved words (remove ×, Export CSV, opens in Excel with Persian intact) |

Never while recording: the popup and the Persian line vanish the moment Record starts and nothing opens until it
stops (they are outside the recorded stage anyway). The popup never takes keyboard focus, so → / Space / R / A … keep
driving the prompter while it is open.

## Server API (`khordegir live`)

* `GET /dict?word=running` (alias `/live/dict`) → `{word, lemma, lemmas, ipa, pos, senses:[{pos, definition, examples, synonyms}], examples, synonyms, fa:[{pos, text}], fa_source, sources, ms}`
* `GET /translate?text=…&to=fa` (alias `/live/translate`, also POST JSON) → `{translation, sentences:[{en, fa}], cached, ms}`
* `GET /live/dict/status`
* `GET /live/words`, `GET /live/words.csv`, `POST /live/words {word, lemma, fa, definition, context}`, `POST /live/words/remove {word}` — stored in `~/.khordegir/words.json` beside `prefs.json` (per user, every project).
* Not installed → HTTP 503 `{"ok": false, "error": "not installed", "hint": "…", "install": "python3 -m khordegir dictionary --install"}`.

Results are cached: word lookups in memory, translations in memory and in `cache.sqlite` (a repeated sentence answers
in well under a millisecond).

## Sources and licences

| Part | Source | Licence |
|---|---|---|
| Definitions, POS, examples, synonyms, lemmatisation | Open English WordNet 2024 via the `wn` package (Morphy) | CC BY 4.0 (data), MIT (`wn`) |
| Persian meanings of words (primary) | English–Persian Dictionary v3.1 (shahabahreini), 164k entries | MIT — note its CREDITS: built on hossein1376's v2.4 (MIT), originally from the "MHM Advance English-Persian Dictionary" whose own terms are unknown, and the v3.1 rewrites were AI-generated, not reviewed by a human editor |
| IPA, extra Persian meanings | koreader-dicts en-fa v1.5.0 (English Wiktionary via kaikki.org + Princeton WordNet 3.0) | CC BY-SA 4.0 |
| Sentence translation (and words missing from both dictionaries) | Argos Translate en→fa 1.5 model, run with CTranslate2 + SentencePiece | runtimes MIT / Apache-2.0; the model package has no licence file of its own — it is trained on OPUS corpora (OpenSubtitles, MIZAN, CCMatrix, WikiMatrix …) with mixed terms; it is downloaded by the user, never bundled |

The `argostranslate` package itself is not needed: its runtime pulls in stanza + PyTorch (~1–2 GB) and an AGPL sentence
splitter, so the Studio loads the Argos model directly. None of the data is in the repository.
