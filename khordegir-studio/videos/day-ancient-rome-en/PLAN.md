# What Was a Normal Day Like in Ancient Rome? — Mazda Podcast publish plan

**Mazda Podcast · A Day in the Ancient World, Episode 1** (series plan: `playlists/a-day-in-the-ancient-world.md`;
format: PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World").
One summer day in the Roman world, c. AD 100, told through Pliny the Younger's own letter to his friend Fuscus (Letter 9.36),
with his uncle Pliny the Elder, old Spurinna, his wife Calpurnia, and Martial's hours of the Roman day.

Status (2026-12-24): script fact-checked (`FACT-AUDIT.md`, F1–F18), 33 beats / 1,528 words, est. **14:49** at 110 wpm incl.
pauses (≤ 15:00), 5 calm chapters; `video.yaml` lint **0 errors, 0 warnings** (calm cinema); prompter (LTR); 23 real
pictures (Wikimedia Commons, no AI) + 2 PD/CC0 clips, licences in `img/LICENSES.md`; 2 thumbnails; music wired.
**Next: record the narration** (`RECORDING-CHECKLIST.md`), then finish with the music bed and publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (33 beats, F-numbers → FACT-AUDIT) |
| `process/images.py` | Downloads + grades the Commons pictures into `img/` and `img/hd/`, writes `img/licences.json` |
| `process/visuals.py` | The camera: 1–3 shots per beat, moves, ambient life, chapter cards |
| `process/gen_en.py` | Builds `video.yaml` (with `music:` and `sources:`), `script.md`, `prompter/` |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source URL · every picture → author, licence, date, origin |
| `thumbnail.jpg` · `thumbnails/` | Recommended thumbnail (= A) + drafts + `preview-320.png` + `make_thumbs.py` |

## 1. Title
**Pick: What Was a Normal Day Like in Ancient Rome? | Calm History** (61 chars). Series title format (no "for Bedtime").
Alternatives (Test & compare):
1. A Day in Ancient Rome, in a Roman's Own Words | Calm History (60) ← pair with thumbnail B
2. How a Roman Spent His Day, 1,900 Years Ago | Calm History (56)
3. Ancient Rome, Hour by Hour | Calm History (41)

Avoid: "secret", "shocking", "real life of a Roman emperor" (Pliny was a senator), "typical Roman" without saying he was wealthy.

## 2. Thumbnails (1280×720)
- **A: "A day in · Ancient Rome"** (`thumbnails/thumb-A-a-day-in-rome.png`, = `thumbnail.jpg`) ← **RECOMMENDED**. Alma-Tadema's
  *A Reading from Homer* (1885): a sunlit marble terrace and people listening, which is the episode's mood (reading aloud,
  calm days). Series look: gold kicker "A DAY IN" + the place, same layout every episode.
- B: "A normal day · in Rome" (`thumb-B-roman-faces.png`): the Pompeii couple fresco, real Roman faces.

## 3. Description
```
What did a Roman actually do all day? Almost two thousand years ago, a friend asked the writer Pliny the Younger exactly that, and Pliny's answer survives. Tonight we follow his summer day, hour by hour: thinking in a darkened room before dawn, dictating to a secretary, a ride through the Tuscan hills, a rest at the sixth hour, the baths, and a long dinner with books read aloud.

Along the way: how Romans counted their hours, the household gods, the morning calls of Rome, his tireless uncle Pliny the Elder, old Spurinna's perfect routine, oil and strigils at the baths, and his wife Calpurnia singing his verses to the lyre.

Every detail comes from Roman sources: Pliny's own letters and the poet Martial. Paintings by Victorian artists are used as mood pictures, not as portraits of Pliny.

Chapters
00:00 The first hour
03:55 A room kept dark
07:09 The middle of the day
09:39 The baths
12:01 Dinner and dusk

Sources
- Pliny the Younger, Letters 9.36, 3.1, 3.5, 4.19, 1.9, 5.6, 6.16 (tr. J. B. Firth): https://www.attalus.org/pliny/ep9.html
- Martial, Epigrams 4.8 (Bohn tr.): https://www.tertullian.org/fathers/martial_epigrams_book04.htm
- Roman timekeeping: https://en.wikipedia.org/wiki/Roman_timekeeping
- Lares: https://en.wikipedia.org/wiki/Lares
- Salutatio: https://en.wikipedia.org/wiki/Salutatio
- Food and dining in the Roman Empire: https://en.wikipedia.org/wiki/Food_and_dining_in_the_Roman_Empire
- Thermae (Roman baths): https://en.wikipedia.org/wiki/Thermae
- Triclinium: https://en.wikipedia.org/wiki/Triclinium
- Siesta (etymology): https://www.etymonline.com/word/siesta

Images via Wikimedia Commons: Lawrence Alma-Tadema, A Reading from Homer (1885) and The Baths of Caracalla (1899); John William Godward, On the Terrace (1904); Luigi Bazzani, Lararium of the House of the Vettii (1895); Jacob Calmeyer after J. C. Dahl, An Eruption of Vesuvius; Villa of Livia garden fresco (photos Gleb Simonov) — public domain. Pompeii couple portrait by Chappsnet (CC BY-SA 4.0); 'Sappho' fresco by Joel Bellviure (CC BY 4.0); Pompeii banquet by ArchaiOptix (CC BY-SA 4.0); Vettii lararium (CC BY-SA 2.5); Pliny statue, Como, by Howwi (CC BY-SA 3.0); Città di Castello by Adri08 (CC BY-SA 3.0); writing tablet by Zunkir (CC BY-SA 4.0); sundial by Zde (CC BY-SA 4.0); carriage relief by Uoaei1 (CC BY-SA 4.0); Roman Baths, Bath, by Mmilne15 and Simon Burchell (CC BY-SA 4.0); Villa Romana del Casale mosaic by Clemensfranz (CC BY 2.5); oil lamp, The Met (CC0); strigil, LACMA (public domain). Video: Candle by Bautsch (CC0); Valley Forge Yule Log, National Park Service (public domain).

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.

A Day in the Ancient World: one ordinary day in one real place in history, told calmly. Next: the tomb-builders of ancient Egypt.

#history #ancientrome #calmhistory
```
Chapters follow `script.md` (110 wpm estimate); **re-time them from the real take** before publishing (00:00 first, ≥ 10 s each).

## 4. Tags
calm history, history for bedtime, relaxing history, history stories, a day in the life, ancient rome, daily life in ancient rome, roman daily life, pliny the younger, pliny letters, roman baths, roman hours, roman dinner, martial epigrams, ancient history documentary, history to fall asleep to, mazda podcast

## 5. Pinned comment
> Thank you for spending a Roman summer day with us. 🏛️ Pliny thought in a darkened room every morning before letting in the light. Which part of his day would you keep: the quiet first hour, the rest at the sixth hour, or the long dinner with a book read aloud?

## 6. Music
Same bed as the channel's calm episodes: **"Too Brief A Time To Be Anything" by HoliznaCC0** (FMA, CC0 1.0), bundled as
`sleep-ambient-drift-cc0` (see `videos/medieval-christmas-en/PLAN.md` §6 for the verification). Wired in `video.yaml` →
`music:`. Finish: `python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`.

## 7. Publish date
**Sunday 27 December 2026, 20:00 UTC** (channel slot; 23:30 Tehran, 15:00 ET) if recorded by then; otherwise the next free
slot (Mon/Wed/Fri/Sun 20:00 UTC; `khordegir publish --dry-run` picks it). Upload private, publish at the slot.
Add to playlist **A Day in the Ancient World | Calm History** (`playlists/a-day-in-the-ancient-world.yaml`).

## 8. Shorts (optional)
1. "Romans had stretchy hours" (beat 5): summer hours 75 min, winter 45 min.
2. "Siesta is a Roman word" (beat 17): the sixth hour.
