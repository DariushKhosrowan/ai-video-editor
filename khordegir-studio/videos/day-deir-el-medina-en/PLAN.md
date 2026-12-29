# What Was Life Like for the Workers Who Built Egypt's Royal Tombs? — Mazda Podcast publish plan

**Mazda Podcast · A Day in the Ancient World, Episode 2** (series plan: `playlists/a-day-in-the-ancient-world.md`;
format: PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World", hook rules §4b).
One working day — and one hungry season — in Deir el-Medina, the village of the men who cut and painted the royal tombs in the
Valley of the Kings. Three real documents carry it: the absence register **BM EA 5634** (year 40 of Ramesses II: "the scorpion stung
him", "brewing beer"), the scribe **Kenherkhepeshef** and his dream book (**P. Chester Beatty III, BM EA 10683**), and the
**Turin Strike Papyrus** (year 29 of Ramesses III: "We are hungry"). Shape (distinct from Ep 1 and Ep 6): it opens on one named
worker's excuse, follows a scribe as the guide, and builds from ordinary days to late rations to the earliest strike on record.

Status (2026-12-24): script fact-checked (`FACT-AUDIT.md`, F1–F16), 32 beats / 1,500 words, est. **14:44** at 110 wpm incl.
pauses (≤ 15:00), 5 chapters; `video.yaml` lint **0 errors, 0 warnings** (calm cinema) with a complete `youtube:` block; prompter
(LTR); 29 real pictures (Wikimedia Commons, no AI) + 2 PD/CC0 clips, licences in `img/LICENSES.md`; 2 thumbnails; music wired.
**Next: pick a hook (HANDOFF.md), record the narration** (`RECORDING-CHECKLIST.md`), then finish with the music bed and publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (32 beats, F-numbers → FACT-AUDIT, open loops listed in the docstring) |
| `process/images.py` | Downloads + grades the Commons pictures into `img/` and `img/hd/` (kinds: cover, pillar, frame), writes `img/licences.json` |
| `process/visuals.py` | The camera: 2–4 shots per beat, moves, ambient life, chapter cards |
| `process/gen_en.py` | Builds `video.yaml` (with `music:`, `sources:` and the `youtube:` block), `script.md`, `prompter/` |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source URL · every picture → author, licence, date, origin (incl. the stand-in note) |
| `thumbnail.jpg` · `thumbnails/` | Recommended thumbnail (= A) + B + `preview-320.png` + `make_thumbs.py` |

## 1. Title
**Pick: What Was Life Like for the Workers Who Built Egypt's Royal Tombs? | Calm History** (80 chars). Series title from the plan.
Alternatives (Test & compare; all in `youtube.alternate_titles`):
1. The Tomb Builders Behind History's First Recorded Strike | Calm History ← pair with thumbnail B ("We are hungry")
2. Ancient Egypt's Sick Notes: A Day with the Pharaoh's Tomb Builders | Calm History ← pair with thumbnail A
3. 'Brewing Beer': Excuses from Egypt's Royal Tomb Builders | Calm History
4. A Day in Deir el-Medina, the Village of the Tomb Builders | Calm History

Avoid: "slaves built the pyramids" (they were neither slaves nor pyramid builders), "cursed", "secret", "lost", any overclaim
("first strike" only with "recorded"/"we know of").

## 2. Thumbnails (1280×720, ≤ 4 words)
- **A: "The scorpion · stung him"** (`thumbnails/thumb-A-scorpion-stung-him.png`, = `thumbnail.jpg`) ← **RECOMMENDED**.
  A real hieratic absence ostracon from the village (Museo Egizio S 9619) in warm light; the cold open's line. Promises exactly
  what beat 1 delivers.
- B: "We are · hungry" (`thumb-B-we-are-hungry.png`): the vaulted mud-brick grain stores of the Ramesseum, where the strikers sat.
(Made with the Pillow fallback in `make_thumbs.py`; Chromium was not available.)

## 3. Description
```
Welcome to Mazda Podcast. Settle in, get comfortable, and join me for a calm story from history.

More than 3,200 years ago, a man named Seba missed a day of work, and a scribe wrote down why: "the scorpion stung him". His name is on a limestone register in the British Museum (EA 5634), with forty workmen and almost a year of excuses: ill, bad eyes, brewing beer, carrying stones for the scribe.

These were the men who carved and painted the tombs in the Valley of the Kings. Tonight we spend a day in their village, Deir el-Medina, the Place of Truth: the walk over the cliffs, the ten-day week, work by counted lamplight, the cobra goddess of the Peak, the scribe Kenherkhepeshef with his famously messy handwriting and his ancient dream book, wages paid in bread and beer, and the day, in year 29 of Ramesses III, when the rations did not come and the crew sat down and said: "We are hungry." It is the earliest strike we know of in history.

A note on pictures: the register, the dream book and the Strike Papyrus have no freely licensed photos, so we show real ostraca and papyri of the same kind from the same village (credited below).

Chapters
0:00 The day Seba stayed home
2:26 Over the hill to the king's tomb
5:31 The scribe and his papers
9:19 Paid in bread and beer
11:06 We are hungry

Sources
- British Museum EA 5634, ostracon with a register of workmen's absences, year 40 of Ramesses II (c. 1250 BC): https://www.britishmuseum.org/collection/object/Y_EA5634
- N. Gräßler, 'Stung by a scorpion', CSMC Manuscript of the Month 2016.06 (EA 5634): https://www.csmc.uni-hamburg.de/publications/aom/mom/54-en.html
- J. J. Janssen, 'Absence from Work by the Necropolis Workmen of Thebes', SAK 8 (1980), 127-152: https://teachtorah.org/shemot/Janssen%20Article.pdf
- Museo Egizio, the Turin Strike Papyrus (Cat. 1880): https://collezionepapiri.museoegizio.it/en-GB/section/Papyrus-Collection/History-and-content/Highlights-Turin-Strike-Papyrus
- Turin Strike Papyrus, tr. P. J. Frandsen, 'Editing Reality: The Turin Strike Papyrus' (1990), reproduced at libcom: https://libcom.org/article/records-strike-egypt-under-ramses-iii-c1157bce
- A. H. Gardiner, Hieratic Papyri in the British Museum, Third Series (1935), Papyrus III, the Dream-book: https://sacred-texts.com/book/hieratic-papyri-in-the-british-museum-third-series-volume-i/papyrus-iii
- British Museum EA 10683,3 (Papyrus Chester Beatty III, dream book; verso by Qenherkhepshef): https://www.britishmuseum.org/collection/object/Y_EA10683-3
- Theban Mapping Project, Tomb Builders (village, week, shifts, huts, Qenherkhepeshef, library found 1928): https://thebanmappingproject.com/index.php/articles/tomb-builders
- UCLA Encyclopedia of Egyptology, Ration System (4 sacks emmer + 1.5 barley): https://escholarship.org/uc/item/8g74r617
- Wikipedia, Deir el-Medina: https://en.wikipedia.org/wiki/Deir_el-Medina
- Wikipedia, Meretseger (the stela of Neferabu): https://en.wikipedia.org/wiki/Meretseger
- Wikipedia, Deir el-Medina strikes: https://en.wikipedia.org/wiki/Deir_el-Medina_strikes
- J. Roos, Construction management in the Valley of the Kings (lamps and wicks, red and black drafts): https://egyptoblogie.wordpress.com/wp-content/uploads/2021/04/construction-management-in-the-valley-of-the-kings-2.pdf
- Wikipedia, TT1 (Sennedjem) and TT359 (Inherkhau): https://en.wikipedia.org/wiki/TT1 ; https://en.wikipedia.org/wiki/TT359
- Wikipedia, Ramesseum (granaries): https://en.wikipedia.org/wiki/Ramesseum

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.

Images via Wikimedia Commons: Museo Egizio, Turin (ostracon S 9619, cat ostracon S 9564, stela C 1521, Amenhotep I C 1372, archive photo of the workmen's huts; CC0); Ashmolean Museum ostraca by SpeakingArch (CC BY-SA 4.0); HO 118 by Zunkir (CC BY-SA 4.0); Papyrus Kiseleff 2 by Daderot (public domain); Leiden ostracon by Rob Koopman (CC BY-SA 2.0); Louvre N 4193 by Marie-Lan Nguyen (public domain); stela of Neferabu, British Museum (CC BY-SA 3.0); The Metropolitan Museum of Art (Wilkinson's facsimile of TT1; Francis Frith, Valley of the Kings; CC0); tombs of Sennedjem and Inherkhau (public domain); TT3 and TT359 by R Prazeres (CC BY-SA 4.0); Deir el-Medina by Djehouty (CC BY-SA 4.0), Diego Delso (CC BY-SA 4.0), Andrew (CC BY 2.0), Roland Unger (CC BY-SA 3.0), the great pit (public domain); el-Qurn by M. T. Hébert & J. R. Thibault (CC BY-SA 2.0) and Vyacheslav Argenberg (CC BY 4.0); Ramesseum granaries by Flemming Ubbesen (CC BY 3.0) and Ramesseum overview (CC BY-SA 2.5). Video: Candle by Bautsch (CC0); Valley Forge Yule Log, National Park Service (public domain).

A Day in the Ancient World: one ordinary day in one real place in history, told calmly. Next: Persepolis.

If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.

#history #calmhistory #historystories #ancientegypt
```
Chapters follow `process/gen_en.py` (110 wpm estimate); **re-time them from the real take** before publishing (00:00 first, ≥ 10 s each),
in `process/gen_en.py` output → `video.yaml youtube.chapters` and here.

## 4. Tags
calm history, history for bedtime, relaxing history, history stories, history to fall asleep to, a day in the life, ancient egypt, deir el-medina, valley of the kings, tomb builders, ancient egypt daily life, first strike in history, turin strike papyrus, ramesses ii, ramesses iii, ostracon, ancient egyptian sick notes, egyptian dream book, ancient egypt documentary, mazda podcast

## 5. Pinned comment
> Thank you for spending a day in the Place of Truth with us. 🏺 Seba's excuse was "the scorpion stung him"; others wrote "brewing beer". If a scribe kept your attendance list, what would your excuse be?

## 6. Music
Same bed as the channel's calm episodes: **"Too Brief A Time To Be Anything" by HoliznaCC0** (FMA, CC0 1.0), bundled as
`sleep-ambient-drift-cc0` (verification in `videos/medieval-christmas-en/PLAN.md` §6). Wired in `video.yaml` → `music:`.
Finish: `python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`.

## 7. Publish date
**Monday 28 December 2026, 20:00 UTC** (23:30 Tehran, 15:00 ET) = `youtube.publish_at`: the series-order slot after Ep 1 (Sun 27 Dec)
on the channel's Mon/Wed/Fri/Sun 20:00 UTC grid (`channel.yaml`), as laid out in Ep 6's plan (Ep 1 Sun 27 Dec → **Ep 2 Mon 28 Dec** →
Ep 3 Wed 30 Dec → … → Ep 6 Mon 4 Jan). If the recording lands later, `khordegir publish videos/day-deir-el-medina-en --dry-run`
picks the next free slot (a past `publish_at` is ignored automatically). Upload private, publish at the slot.
Playlist **A Day in the Ancient World | Calm History** (`playlists/a-day-in-the-ancient-world.yaml`), position 2.

## 8. Shorts (optional)
1. "A 3,200-year-old sick note" (beats 1–2): Seba and the scorpion; "brewing beer".
2. "The first strike in recorded history" (beats 25–27): "We are hungry".
