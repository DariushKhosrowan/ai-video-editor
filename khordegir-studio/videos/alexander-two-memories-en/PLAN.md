# Why Do Persian and Greek Histories Tell Different Stories About Alexander the Great? — Mazda Podcast publish plan

**One Past, Two Memories · Episode 1** — A Mazda Podcast history series. *The past happened once. Its meaning did not.*
Series bible: `playlists/one-past-two-memories.md` · format: documentary series type (PRINCIPLES.md → "Series: One Past, Two Memories").

One man, three memories: the conqueror and civiliser of Greek writers under Rome, the accursed destroyer of the Zoroastrian priestly books, and Iskandar, the half-Persian king of Ferdowsi and Nizami; then the modern national narratives, and a Babylonian tablet that saw him simply as the next king. Owner's brief: Greek views of Persia ranged from admiration to contempt; Alexander presented himself as a legitimate Persian ruler after the conquest.

Status: script fact-checked (`FACT-AUDIT.md`), 35 beats / 1749 words, est. **12:36** at ~145 wpm incl. pauses; `video.yaml` lint 0 errors; prompter; real pictures only (`img/LICENSES.md`); 3 JPG thumbnails. **Next: record the narration** (`RECORDING-CHECKLIST.md`), re-time the chapters from the take, publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (F-numbers → FACT-AUDIT; open loops and their payoffs in the docstring) |
| `process/visuals.py` · `process/images.py` | The camera (2–3 shots per beat) · the Commons pictures |
| `process/gen_en.py` | Titles, summary, sources, tags → `video.yaml`, `script.md`, `prompter/`, this PLAN (series name from the playlist YAML) |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source · every picture → author, licence, origin |
| `thumbnails/` · `thumbnail.jpg` | 3 JPG covers + preview strip · the recommended one |

## 1. Hook

> History has given Alexander one of its most extraordinary titles: the Great. But history is not remembered from only one side of a conquest. For the people whose empire he defeated, his story begins somewhere very different.

Open loops: 'somewhere very different' (paid at the accursed Alexander, beats 11–13), the statue of Xerxes (beat 6 → the closing image, beat 34), 'a witness neither side quotes' (beat 27 → the Babylonian diary). Cold open to the question in ~55 s; no greeting.

## 2. Title

**Pick: Why Do Persian and Greek Histories Tell Different Stories About Alexander the Great?** (84 chars).

Alternatives (all in `youtube.alternate_titles`):
1. Alexander the Great or Alexander the Accursed? Two Histories of One Conqueror (77 chars)
2. Hero to Greek Writers, Accursed to Persian Priests: The Two Memories of Alexander (81 chars)
3. How Persian Poets Turned Alexander the Great Into a Persian Prince (66 chars)
4. The Burning of Persepolis and the Two Memories of Alexander the Great (69 chars)

Why the pick: subject (Alexander) + the contradiction (Persian vs Greek histories) + the promise of an explanation; it names *histories* (traditions), not nations. Alt 1 is the strongest A/B challenger (curiosity: 'the Accursed').

## 3. Thumbnails (1280×720 JPG, 0–4 words, text never repeats the title)

- **A · TWO LEGACIES** `thumbnails/thumb-A-two-legacies.jpg` ← **RECOMMENDED** (= `thumbnail.jpg`): The brief: bust and the remains of Persepolis side by side, two words; reads on a phone; complements (does not repeat) the title.
- **B · THAT MAN** `thumbnails/thumb-B-that-man.jpg`: One element (the bust) and the guide's phrase from the cold open; strongest curiosity, slightly less self-explanatory.
- **C · ISKANDAR** `thumbnails/thumb-C-iskandar.jpg`: A real Persian manuscript painting of Alexander enthroned at Persepolis: surprising for viewers who know only the Greek hero.

## 4. Description

```
Greek and Roman-era writers remembered Alexander as a conqueror and civiliser. Zoroastrian priestly books called him "the accursed", the man who burned their scriptures. And Persian poets turned him into Iskandar, a Persian prince. How did one man become all three?

We follow the evidence: the conquest of the Persian Empire and the burning of Persepolis in 330 BC (and the two ancient accounts of why it happened), the Greek tradition that ranged from admiration of Persia to contempt, the Zoroastrian "accursed Alexander", Ferdowsi's Shahnameh and Nizami's Iskandarnameh, the modern Greek and Iranian national narratives, and a Babylonian clay tablet written in the weeks after Gaugamela. A note on evidence: the Zoroastrian accounts were written down more than a thousand years later, and most scholars doubt their details; the Thais story of the fire is one ancient version among several.

Chapters
0:00 The Great?
1:00 Fire on the terrace
3:28 The Greek memory
5:29 The accursed
7:20 Iskandar, son of Darab
9:49 What the clay says
11:28 One man, many memories

Sources
- Arrian, Anabasis of Alexander 3.18 (Persepolis, Parmenion's advice, the revenge motive), tr. E. J. Chinnock: https://en.wikisource.org/wiki/The_Anabasis_of_Alexander/Book_III/Chapter_XVIII
- Arrian, Anabasis 6.29 (the tomb of Cyrus restored): https://en.wikisource.org/wiki/The_Anabasis_of_Alexander/Book_VI/Chapter_XXIX
- Arrian, Anabasis 7.4 (the Susa weddings): https://en.wikisource.org/wiki/The_Anabasis_of_Alexander/Book_VII/Chapter_IV
- Plutarch, Life of Alexander 34-43 (the treasure, the statue of Xerxes, Thais, the death of Darius), Loeb tr.: https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Plutarch/Lives/Alexander*/5.html
- Plutarch, On the Fortune of Alexander I (the 'civilising' claim): https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Plutarch/Moralia/Fortuna_Alexandri*/1.html
- Herodotus 1.136 (Persian education), tr. G. C. Macaulay: https://en.wikisource.org/wiki/The_History_of_Herodotus_(Macaulay)/Book_I
- Isocrates, Panegyricus 150, tr. G. Norlin: https://www.perseus.tufts.edu/hopper/text?doc=Perseus%3Atext%3A1999.01.0144%3Aspeech%3D4%3Asection%3D150
- P. Briant, 'Alexander the Great', Encyclopaedia Iranica: https://www.iranicaonline.org/articles/alexander-the-great
- P. G. Kreyenbroek & F. M. P. Kotwal, 'Alexander the Great ii. In Zoroastrian Tradition', Encyclopaedia Iranica: https://www.iranicaonline.org/articles/alexander-the-great-ii
- Arda Wiraz Namag 1, tr. M. Haug (1872): https://www.avesta.org/mp/viraf.html
- W. L. Hanaway, 'Eskandar-nama', Encyclopaedia Iranica (Ferdowsi, Nizami, the Persian Alexander): https://www.iranicaonline.org/articles/eskandar-nama
- Astronomical Diary for 331 BC (BM 36761), tr. after Sachs & Hunger / van der Spek: https://www.livius.org/sources/content/oriental-varia/a-contemporary-account-of-the-battle-of-gaugamela
- M.-T. Imanpour, 'Re-establishment of Achaemenid History...', Iranian Studies 48 (2015): https://doi.org/10.1080/00210862.2014.881083
- A. Ansari, 'Alexander the not so Great: History through Persian eyes', BBC (2012): https://www.bbc.co.uk/news/magazine-18803290
- G. Taietti, The Greek Reception of Alexander the Great (PhD, Liverpool 2017): https://livrepository.liverpool.ac.uk/3007776/
- Prespa Agreement (2018), art. 7: https://en.wikipedia.org/wiki/Prespa_Agreement
- Persepolis (Takht-e Jamshid; the 1971 celebration): https://en.wikipedia.org/wiki/Persepolis

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Images via Wikimedia Commons: 19 public-domain / CC0 pictures; photos and scans by TyB (CC BY 2.0); Laurens R. Krol (CC BY 4.0); Carole Raddato (CC BY-SA 2.0); Nizami Ganjevi (CC BY-SA 3.0); 4009dayton, Arashk rp2, Diego Delso, Kritzolina, Livioandronico2013, Sefer azeri, Zunkir (CC BY-SA 4.0). Full list: img/LICENSES.md in the project.

One Past, Two Memories — A Mazda Podcast history series. The past happened once. Its meaning did not. Every episode compares how different societies remember the same past.
Next in One Past, Two Memories: Why Do Britain and India Remember the British Empire So Differently?

Subscribe to Mazda Podcast for the next episode of the series.

#history #historydocumentary #alexanderthegreat #persepolis #mazdapodcast
```
Chapters are estimates at 145 wpm: **re-time them from the real take** (0:00 first, ≥ 10 s each).

## 5. Tags

alexander the great, persepolis, alexander the great persia, iskandar, shahnameh, nizami, zoroastrian, achaemenid empire, darius iii, persian history, greek history, ancient persia, how history is remembered, historical memory, one past two memories, history documentary, history explained, mazda podcast

## 6. Pinned comment

Which Alexander did you learn about first: the Greek conqueror, the accursed destroyer, or Iskandar of the Shahnameh? Tell us where you went to school, and what you were taught. 📜

This is episode 1 of One Past, Two Memories, a mazda podcast history series: how different societies remember the same past. Next: Why Do Britain and India Remember the British Empire So Differently?

## 7. End screen (last 20 s)

Next in One Past, Two Memories: Why Do Britain and India Remember the British Empire So Differently? · the full One Past, Two Memories playlist — elements: next episode + the playlist.

## 8. Music

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Finish: `python3 -m khordegir finish <take> --music documentary` (bed ducks under the voice; credit goes in the description).

## 9. Publish slot

**2027-01-01T20:00:00Z** (20:00 UTC; 23:30 Tehran). Owner's choice (Fri 1 Jan 2027); checked against master: free.

## 10. Shorts (optional)

- What Persepolis guides call Alexander — beats [2, 3], ~40 s, caption "NOT 'THE GREAT'"
- How Persian poets made Alexander a Persian prince — beats [20, 22], ~58 s, caption "A PERSIAN PRINCE?"
- The Babylonian tablet that recorded Alexander — beats [27, 29], ~52 s, caption "WHAT THE CLAY SAYS"
