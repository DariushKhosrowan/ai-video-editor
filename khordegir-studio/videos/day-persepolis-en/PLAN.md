# What Was a Day Like at Persepolis? — Mazda Podcast publish plan

**Mazda Podcast · A Day in the Ancient World, Episode 3** (series plan: `playlists/a-day-in-the-ancient-world.md`;
format: PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World", hook rules §4b).
One working day at Persepolis under Darius the Great, read through the pay slips of the **Persepolis Fortification Archive** (Elamite clay tablets, 509–493 BC, found in 1933 in two bricked-up rooms of the fortification wall; Hallock's edition, OIP 92). Tablets carry it: **PF 1224** (23 Ionian mothers, extra grain, boys twice girls), **PF 849** (Irdabama's 43 workers, monthly grain), **Fort. 1383** (Parnakka's daily flour and 300 'boys'), **PF 2067** (Parnakka's new seal), **PF 1318** (Abbatema from India to Susa with a sealed document of the king), **PF 1550** (a woman escorted from Susa to Kandahar), **PF 1795** (200 marris of wine for Irtashduna, ordered by the king). Shape (distinct from Eps 1, 2, 6): no single narrator; the empire is read from the bottom up through its paperwork, from one mother's ration to the director, the road and the royal women, and back to the mothers for the meaning.

Status (2026-12-24): script fact-checked (`FACT-AUDIT.md`, F1–F17), 32 beats / 1,507 words, est. **14:36** at 110 wpm incl. pauses (≤ 15:00), 5 chapters; `video.yaml` lint **0 errors, 0 warnings** (calm cinema) with a complete `youtube:` block; prompter (LTR); 35 real pictures (Wikimedia Commons, no AI) + 2 PD/CC0 clips, licences in `img/LICENSES.md`; 2 thumbnails; music wired. **Next: pick a hook (HANDOFF.md), record the narration** (`RECORDING-CHECKLIST.md`), then finish with the music bed and publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (32 beats, F-numbers → FACT-AUDIT, open loops listed in the docstring) |
| `process/images.py` | Downloads + grades the Commons pictures into `img/` and `img/hd/` (kinds: cover, pillar, frame), writes `img/licences.json` |
| `process/visuals.py` | The camera: 2–3 shots per beat, moves, ambient life, chapter cards |
| `process/gen_en.py` | Builds `video.yaml` (with `music:`, `sources:` and the `youtube:` block), `script.md`, `prompter/` |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source URL · every picture → author, licence, date, origin (incl. the stand-in note) |
| `thumbnail.jpg` · `thumbnails/` | Recommended thumbnail (= A) + B + `preview-320.png` + `make_thumbs.py` |

## 1. Title
**Pick: What Was a Day Like at Persepolis? | Calm History** (49 chars). Series title from the plan.
Alternatives (Test & compare; all in `youtube.alternate_titles`):
1. The Pay Slips of the Persian Empire: A Day at Persepolis | Calm History
2. Twenty-Three Mothers: What Clay Tablets Reveal About Persepolis | Calm History
3. How Did the Persian Empire Pay Its Workers? | Calm History
4. A Day at Persepolis, Told by Its Own Paperwork | Calm History

Avoid: "built by slaves" (the tablets show paid workers; their exact legal status varied and is debated), "built for Nowruz" as fact (a theory), "first maternity leave" (the payments were a one-off reward, not leave), any shock framing of the boy/girl difference.

## 2. Thumbnails (1280×720, ≤ 4 words)
- **A: "Persepolis · Twenty-three mothers"** (`thumbnails/thumb-A-twenty-three-mothers.png`, = `thumbnail.jpg`) ← **RECOMMENDED**. Real Persepolis Fortification tablets in an Oriental Institute tray; the cold open's line.
- B: "Persepolis · Paid in grain" (`thumb-B-paid-in-grain.png`): the Apadana's gift-bearing delegations.
(Made with the Pillow fallback in `make_thumbs.py`; Chromium was not available.)

## 3. Description
```
Welcome to Mazda Podcast. Settle in, get comfortable, and join me for a calm story from history.

About 2,500 years ago, in the last month of the year, twenty-three women from Ionia gave birth at Persepolis, and a clerk pressed their extra grain into a clay tablet (PF 1224): nine mothers of sons, about twenty quarts each; fourteen mothers of daughters, half as much.

That tablet is one of tens of thousands found in 1933, bricked up inside the fortification wall of Persepolis: the Persepolis Fortification Archive, the pay slips of Darius the Great's heartland (509-493 BC). Tonight we spend a day at Persepolis through them: the workers from across the empire and their monthly grain, the women who led work groups at the top of the pay list, Parnakka the director and his new seal, priests paid in wine, a guide bringing travellers from India, the royal women Irdabama and Irtashduna, and what the birth payments really tell us.

A note on pictures: the tablets quoted here have no freely licensed photos, so we show real Persepolis and Achaemenid tablets of the same kind (credited below). The idea that Persepolis was built for Nowruz is a theory, not a proven fact.

Chapters
0:00 Twenty-three mothers
2:53 The terrace at first light
5:41 The man with the seal
8:15 On the king's road
10:20 The women of the tablets

Sources
- R. T. Hallock, Persepolis Fortification Tablets, OIP 92 (Chicago 1969): PF 1224, 1318, 1550, 1795, 2067, Fort. 1383, mothers' rations and travel texts: https://isac-assets.s3.amazonaws.com/isac-publications/oip92.pdf
- Full text of OIP 92 (archive.org): https://archive.org/stream/oip92/oip92_djvu.txt
- Wikipedia, Persepolis Administrative Archives (discovery 1933, 2,353 boxes, 509-493 BC, Elamite/Aramaic): https://en.wikipedia.org/wiki/Persepolis_Administrative_Archives
- M. Brosius, Women i. In Pre-Islamic Persia, Encyclopaedia Iranica (Irdabama, Irtashduna, arashshara, mothers' rations): https://www.iranicaonline.org/articles/women-i
- M. Brosius, The Persians: An Introduction (2006), PF 849 translated (archive.org): https://archive.org/stream/ThePersians/Brosius2006ThePersiansAnIntroduction_djvu.txt
- Wikipedia, Persepolis (Parsa, c. 515 BC, Herzfeld and Nowruz, 330 BC, Nowruz today): https://en.wikipedia.org/wiki/Persepolis
- Herodotus 8.98 (the royal couriers), tr. A. D. Godley: https://www.perseus.tufts.edu/hopper/text?doc=Perseus%3Atext%3A1999.01.0126%3Abook%3D8%3Achapter%3D98
- Herodotus 7.69 (Artystone, the gold image), tr. A. D. Godley: https://www.perseus.tufts.edu/hopper/text?doc=Perseus%3Atext%3A1999.01.0126%3Abook%3D7%3Achapter%3D69
- Wikipedia, James A. Farley Building (the postal inscription): https://en.wikipedia.org/wiki/James_A._Farley_Building
- Wikipedia, Ionian Revolt (499-493 BC): https://en.wikipedia.org/wiki/Ionian_Revolt

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.

Images via Wikimedia Commons: Persepolis tablets by Pentocelo (public domain), Ardeshir Khosravi (CC BY-SA 4.0), Pfa16 (Persepolis Fortification Archive tablets at the Oriental Institute, CC BY-SA 4.0) and Dorieo (MARQ, CC BY-SA 4.0); gold daric, Bibliothèque nationale de France (public domain); Persepolis by Diego Delso (CC BY-SA 4.0), Bernd81 (CC BY-SA 4.0), Taranis-iuppiter (CC BY-SA 3.0), Stefan Krasowski (CC BY 2.0), Laurens R. Krol (CC BY 4.0), Carole Raddato (CC BY-SA 2.0), 4009dayton (CC BY-SA 4.0), Philipp Bock (CC BY-SA 2.0), Gary Todd (CC0); photographs by Luigi Pesce, 1840s-1850s (The Metropolitan Museum of Art, CC0; BnF, public domain); Annemarie Schwarzenbach, 1933-34 (Swiss National Library, public domain); drawings by Eugène Flandin (1840) and Charles Chipiez (public domain); painting by Alberto Pasini, 1856 (public domain). Video: Candle by Bautsch (CC0); Valley Forge Yule Log, National Park Service (public domain).

A Day in the Ancient World: one ordinary day in one real place in history, told calmly. Next: winter in a Viking longhouse.

If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.

#history #calmhistory #historystories #persepolis #ancientpersia
```
Chapters follow `process/gen_en.py` (110 wpm estimate); **re-time them from the real take** before publishing (00:00 first, ≥ 10 s each),
in `process/gen_en.py` output → `video.yaml youtube.chapters` and here.

## 4. Tags
calm history, history for bedtime, relaxing history, history stories, history to fall asleep to, a day in the life, persepolis, ancient persia, achaemenid empire, darius the great, persian empire daily life, persepolis fortification tablets, persepolis tablets, ancient iran, elamite, royal road, women in ancient persia, nowruz history, ancient persia documentary, mazda podcast

## 5. Pinned comment
Thank you for spending a day at Persepolis with us. 🏺 Twenty-three mothers from Ionia, a director who had to announce his new seal, a guide on the road from India. If a clerk kept your pay slip for 2,500 years, what would it say?

## 6. Music (Sleep Stories profile)
"Too Brief A Time To Be Anything" by HoliznaCC0 (CC0), wired in `video.yaml music:`. Finish:
```
python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10
```

## 7. Publish slot
**Mon 11 Jan 2027 20:00 UTC (23:30 Tehran)** — next weekly series slot after Ep 2 (28 Dec) and Ep 6 (4 Jan), channel slots Mon/Wed/Fri/Sun 20:00 UTC; the dry-run picks the next free slot if taken. Option from the series plan: hold for **Nowruz (Sat 20 Mar 2027)** for search interest; if so, publish Ep 4 in this slot instead and keep the global rotation (no two neighbours from the same region).

## 8. Shorts (optional for calm episodes)
- A 2,500-year-old maternity payment — beats 1–2, ~58 s, caption "23 MOTHERS, ONE CLAY TABLET"; link the full episode.
- The Persian official who changed his seal — beats 13–15, ~55 s, caption "HE REPLACED HIS SEAL"; link the full episode.

Dry-run first: `python3 -m khordegir publish videos/ --dry-run`.
