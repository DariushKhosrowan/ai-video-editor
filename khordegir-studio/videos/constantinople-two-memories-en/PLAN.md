# Why Do Greece and Turkey Remember the Fall of Constantinople So Differently? — Mazda Podcast publish plan

**One Past, Two Memories · Episode 4** — A Mazda Podcast history series. *The past happened once. Its meaning did not.*
Series bible: `playlists/one-past-two-memories.md` · format: documentary series type (PRINCIPLES.md → "Series: One Past, Two Memories").

One morning, two words: the Ottoman and Turkish memory of the Fetih (Fatih, the prophecy, Kayser-i Rum, Ulubatlı Hasan, the Republic's distance and the anniversary's return) and the Greek memory of the Halosis (laments, the Marble Emperor, the Great Idea, Mystras); Hagia Sophia from 1453 to 2020; and what fits neither: Christian troops on both sides, the Union quarrel, Critobulus, Gennadios, the Romans, and the 1955 pogrom.

Status: script fact-checked (`FACT-AUDIT.md`), 38 beats / 1637 words, est. **11:43** at ~145 wpm incl. pauses; `video.yaml` lint 0 errors; prompter; real pictures only (`img/LICENSES.md`); 3 JPG thumbnails. **Next: record the narration** (`RECORDING-CHECKLIST.md`), re-time the chapters from the take, publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (C-numbers → FACT-AUDIT; open loops and their payoffs in the docstring) |
| `process/visuals.py` · `process/images.py` | The camera (2–3 shots per beat) · the Commons pictures |
| `process/gen_en.py` | Titles, summary, sources, tags → `video.yaml`, `script.md`, `prompter/`, this PLAN (series name from the playlist YAML) |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source · every picture → author, licence, origin |
| `thumbnails/` · `thumbnail.jpg` | 3 JPG covers + preview strip · the recommended one |

## 1. Hook

> Every year on the twenty-ninth of May, Istanbul celebrates. Bands in Ottoman dress march along the old land walls, and actors re-enact the moment the city was taken. On the same day, in a ruined Byzantine town in southern Greece, a memorial service is held for the last emperor.

Open loops: conquest or fall (paid at beats 11–12, 16 and the closing image 37); Tuesday (beats 8, 18); the emperor nobody saw die (beats 9, 17); what each memory leaves out (beats 28–33, 36). No greeting.

## 2. Title

**Pick: Why Do Greece and Turkey Remember the Fall of Constantinople So Differently?** (76 chars).

Alternatives (all in `youtube.alternate_titles`):
1. Conquest or Fall? How Greece and Turkey Remember 29 May 1453 (60 chars)
2. Fetih or Halosis: The Two Memories of Constantinople (52 chars)
3. The Emperor Nobody Saw Die: Why 1453 Has Two Memories (53 chars)
4. One Building, Three Lives: Hagia Sophia and the Memory of 1453 (62 chars)

Why the pick: it is the playlist's planned title and names both memories; Alt 1 (conquest or fall?) is the strongest A/B challenger, and echoes Ep 2's naming question without repeating its wording.

## 3. Thumbnails (1280×720 JPG, 0–4 words, text never repeats the title)

- **A · CONQUEST OR FALL?** `thumbnails/thumb-A-conquest-or-fall.jpg` ← **RECOMMENDED** (= `thumbnail.jpg`): The two rulers, both authentic 15th-century portraits, face to face; the two words of the episode; complements the title.
- **B · THREE LIVES** `thumbnails/thumb-B-three-lives.jpg`: The building where the memories collide; instantly recognisable; calm and premium.
- **C · 29 MAY** `thumbnails/thumb-C-29-may.jpg`: A vivid real Greek folk painting and one date; strong colour; the A/B challenger.

## 4. Description

```
On 29 May, Istanbul celebrates the Fetih, the conquest; in Greece, the same morning in 1453 is the Halosis, the fall, and Tuesday is still an unlucky day. How did one event become a triumph in one memory and a lament in the other?

We follow the evidence from the fifty-three-day siege, the ships dragged overland and the emperor nobody saw die, to the Ottoman memory of the Conqueror and 'Caesar of Rome', the Greek laments and legends and the Great Idea, and the modern politics of the anniversary and of Hagia Sophia, from 1934 to 2020. Then what fits neither memory: Christian soldiers on both sides, a Greek historian who wrote for Mehmed, the Church that carried on, and a people who called themselves Romans. A note on numbers: army sizes are given as the ranges historians use.

Chapters
0:00 One morning, two words
0:55 Fifty-three days
3:03 The conquest
4:39 The fall
6:28 One building, three lives
8:39 What fits neither story
10:28 The city of two names

Sources
- N. Danforth, 'A Contested Conquest: The Many Meanings of 1453 in Turkish Political Rhetoric', ELIAMEP Policy Paper (2022): https://www.eliamep.gr/en/mia-amfilegomeni-alosi-to-1453-stin-tourkiki-politiki-ritoriki-nicholas-danforth/
- A. Çınar, 'National History as a Contested Site: The Conquest of Istanbul and Islamist Negotiations of the Nation', Comparative Studies in Society and History 43 (2001): https://repository.bilkent.edu.tr/server/api/core/bitstreams/a4becb6b-83a3-4014-b0e5-c498d743cff7/content
- Fall of Constantinople (siege 6 April - 29 May 1453; strengths; ships overland; final assault; legends; Tuesday): https://en.wikipedia.org/wiki/Fall_of_Constantinople
- Constantine XI Palaiologos (death; Critobulus; laments; the Palaiologeia at Mystras): https://en.wikipedia.org/wiki/Constantine_XI_Palaiologos
- Mehmed II (born 1432; the hadith in Musnad Ahmad; Abu Ayyub): https://en.wikipedia.org/wiki/Mehmed_II
- Ottoman claim to Roman succession (Kayser-i Rum; George of Trebizond): https://en.wikipedia.org/wiki/Ottoman_claim_to_Roman_succession
- Michael Critobulus: https://en.wikipedia.org/wiki/Michael_Critobulus
- Loukas Notaras (the 'turban and mitre' line attributed by Doukas): https://en.wikipedia.org/wiki/Loukas_Notaras
- Gennadius Scholarius (Patriarch from 6 January 1454): https://en.wikipedia.org/wiki/Gennadius_Scholarius
- Megali Idea (Kolettis, 1844): https://en.wikipedia.org/wiki/Megali_Idea
- Hagia Sophia (mosque 1453; museum 1934/35; mosque again 2020; reactions): https://en.wikipedia.org/wiki/Hagia_Sophia
- Byzantine Empire (the name; 'Romans'): https://en.wikipedia.org/wiki/Byzantine_Empire
- Ulubatlı Hasan: https://en.wikipedia.org/wiki/Ulubatl%C4%B1_Hasan
- Panorama 1453 History Museum (opened 2009): https://en.wikipedia.org/wiki/Panorama_1453_History_Museum
- Ankara (capital from 13 October 1923): https://en.wikipedia.org/wiki/Ankara
- Greek Independence Day (25 March): https://en.wikipedia.org/wiki/Greek_Independence_Day

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Images via Wikimedia Commons: 7 public-domain / CC0 pictures; photos and scans by Carole Raddato from FRANKFURT, Germany (CC BY-SA 2.0); Arild Vågen, Ronan Reinart, Кардам (CC BY-SA 3.0); Bombon mi, Peter Christian Riemann (CC BY-SA 4.0). Full list: img/LICENSES.md in the project.

One Past, Two Memories — A Mazda Podcast history series. The past happened once. Its meaning did not. Every episode compares how different societies remember the same past.
Next in One Past, Two Memories: Why Do America and Vietnam Remember the Vietnam War So Differently?

Subscribe to Mazda Podcast for the next episode of the series.

#history #historydocumentary #constantinople #1453 #mazdapodcast
```
Chapters are estimates at 145 wpm: **re-time them from the real take** (0:00 first, ≥ 10 s each).

## 5. Tags

fall of constantinople, 1453, constantinople, istanbul, mehmed the conqueror, constantine xi, hagia sophia, byzantine empire, ottoman empire, greece and turkey, how history is remembered, historical memory, one past two memories, history documentary, history explained, mazda podcast

## 6. Pinned comment

In your school, was 1453 taught as a conquest or as a fall? Tell us where you studied, and what you learned about it. 📜

This is episode 4 of One Past, Two Memories, a mazda podcast history series: how different societies remember the same past. Next: Why Do America and Vietnam Remember the Vietnam War So Differently?

## 7. End screen (last 20 s)

Next in One Past, Two Memories: Why Do America and Vietnam Remember the Vietnam War So Differently? · the full One Past, Two Memories playlist — elements: next episode + the playlist.

## 8. Music

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Finish: `python3 -m khordegir finish <take> --music documentary` (bed ducks under the voice; credit goes in the description).

## 9. Publish slot

**2027-01-08T20:00:00Z** (20:00 UTC; 23:30 Tehran). Owner's choice (Fri 8 Jan 2027); matches the playlist slot.

## 10. Shorts (optional)

- Why 29 May 1453 has two names — beats [1, 2], ~40 s, caption "CONQUEST OR FALL?"
- The legend of the emperor turned to marble — beats [16, 17], ~40 s, caption "THE MARBLE EMPEROR"
- Church, mosque, museum, mosque: Hagia Sophia — beats [21, 22], ~45 s, caption "ONE BUILDING, THREE LIVES"
