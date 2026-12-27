# Why Do Ethiopia and Italy Remember the Battle of Adwa So Differently? — Mazda Podcast publish plan

**One Past, Two Memories · Episode 6** — A Mazda Podcast history series. *The past happened once. Its meaning did not.*
Series bible: `playlists/one-past-two-memories.md` · format: documentary series type (PRINCIPLES.md → "Series: One Past, Two Memories").

One battle, many memories: the Ethiopian state's victory (Menelik II, Empress Taytu, Adwa Victory Day, the cannon required by law, the 2024 Adwa Victory Memorial); the Treaty of Wuchale and its Article 17; Italy's 'shame of Adua' in 1896 and the Fascist 'revenge' of 1935–36 (the Mussolini head at Adwa, mustard gas, the Aksum stele); the pan-African memory (Ethiopianism, Garvey's anthem, Rastafari, Ghana's colours); Italy's post-war silence (Italiani brava gente, Del Boca, Montanelli, the 1996 admission, the 2005 return); and what fits neither: the Eritrean askari, Tigray and Ras Alula's three memories, and the peoples of the south.

Status: script fact-checked (`FACT-AUDIT.md`), 43 beats / 1910 words, est. **13:35** at ~145 wpm incl. pauses; `video.yaml` lint 0 errors; prompter; real pictures only (`img/LICENSES.md`); 3 JPG thumbnails. **Next: record the narration** (`RECORDING-CHECKLIST.md`), re-time the chapters from the take, publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (C-numbers → FACT-AUDIT; open loops and their payoffs in the docstring) |
| `process/visuals.py` · `process/images.py` | The camera (2–3 shots per beat) · the Commons pictures |
| `process/gen_en.py` | Titles, summary, sources, tags → `video.yaml`, `script.md`, `prompter/`, this PLAN (series name from the playlist YAML) |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source · every picture → author, licence, origin |
| `thumbnails/` · `thumbnail.jpg` | 3 JPG covers + preview strip · the recommended one |

## 1. Hook

> Every year on the second of March, at six in the morning, the government of Ethiopia fires a cannon. The law requires it. It marks a battle fought in 1896, near a town in the northern highlands called Adwa. In that town stands a small stone cross. Its Italian words read: to the fallen, Adwa, 1896. We must not forget you.

Open loops: the cross that asks not to be forgotten (paid at b29–b32 and b42); a single word in a treaty (b5–b6, b11); a stone that travelled to Rome and back (b24, b33); the people for whom Adwa was never a victory (b34–b38, gathered at b40); 'it kept Eritrea' (b35); 'never only Ethiopia's' (b25–b28, b39). No greeting; sign-on at the start of b2.

## 2. Title

**Pick: Why Do Ethiopia and Italy Remember the Battle of Adwa So Differently?** (69 chars).

Alternatives (all in `youtube.alternate_titles`):
1. Adwa 1896: A Victory Celebrated, a Defeat Avenged, a Silence Kept (65 chars)
2. Could or Must? The One Word That Led to the Battle of Adwa (58 chars)
3. Why Did One Battle in Ethiopia Become a Symbol for All of Africa? (65 chars)
4. A Cannon in Addis Ababa, a Cross at Adwa: The Memories of 1896 (62 chars)

Why the pick: it is the playlist's planned title and the clearest search title (subject + contradiction), and its question shape differs from Ep 5's 'name: subtitle' title. Alt 1 names the three memories the episode actually follows (Ethiopian state, Fascist Italy, post-war Italy) without saying any nation 'remembers' one thing — the strongest A/B challenger. The bible asks to vary the 'Why do X and Y' pattern across the season; Ep 4 used it too, so the owner may prefer Alt 1 as the pick.

## 3. Thumbnails (1280×720 JPG, 0–4 words, text never repeats the title)

- **A · VICTORY OR SHAME?** `thumbnails/thumb-A-victory-or-shame.jpg` ← **RECOMMENDED** (= `thumbnail.jpg`): Two real portraits of the two commanders' sides — Menelik and Baratieri — face to face; the two words are the two memories, and they complement the title without repeating it.
- **B · WE MUST NOT FORGET** `thumbnails/thumb-B-we-must-not-forget.jpg`: The cold open's own object: the Italian cross at Adwa; quiet, human, a real inscription (translated).
- **C · THE STONE CAME HOME** `thumbnails/thumb-C-the-stone-came-home.jpg`: The Aksum stele, taken to Rome in 1937 and returned in 2005 — architecture, calm and premium; a curiosity gap the episode pays off.

## 4. Description

```
Every 2 March, Ethiopia's government fires a cannon at six in the morning to mark the Battle of Adwa. At Adwa itself, a small Italian cross reads: 'We must not forget you.' How did one battle of 1896 become a founding victory for a state, a symbol for a continent, a shame for a kingdom to avenge, and later a silence?

We follow the evidence from the Treaty of Wuchale and the one word in its Article 17 to the battle itself, then the memories: the Ethiopian state's victory, with Menelik II, Empress Taytu, the holiday and the 2024 Adwa Victory Memorial; Italy's 'shame of Adua', Crispi's fall and Fascism's 'revenge' in 1935–36, the mustard gas and the stele taken from Aksum; the pan-African memory of Ethiopianism, Marcus Garvey's anthem, Rastafari and the colours on Africa's flags; Italy's post-war silence and the 1996 admission; and the people neither story holds comfortably: the Eritrean askari, Tigray and Ras Alula, and the peoples of the south. A note on numbers: armies and casualties are given as the ranges historians publish.

Chapters
0:00 A cannon and a cross
1:17 One word in Article 17
3:54 The victory of Adwa
5:40 The shame of Adua
7:41 A beacon and a silence
10:26 What fits neither story
12:23 What each memory needed

Sources
- R. Pankhurst, The Ethiopians: A History (Blackwell, 1998), quoted in: Battle of Adwa (forces, casualties, aftermath, significance, present-day celebrations): https://en.wikipedia.org/wiki/Battle_of_Adwa
- Proclamation No. 1334/2024 to Determine Public Holidays (art. 4 and 10: 2 March, Adwa Victory Day; cannon at 6 a.m.): https://www.metaappz.com/References/ethiopian_laws/federal/pr_1334_2024/en/txt
- U. Chelati Dirar, 'Le diverse memorie di Adua', Africa (Rivista), 24 March 2024: https://www.africarivista.it/le-diverse-memorie-di-adua/227867
- S. Palma, 'Il colonialismo italiano tra riabilitazioni e rimozioni', ISPI, 16 Sept 2019: https://www.ispionline.it/it/pubblicazione/il-colonialismo-italiano-tra-riabilitazioni-e-rimozioni-23929
- Treaty of Wuchale (Article 17): https://en.wikipedia.org/wiki/Treaty_of_Wuchale ; Trattato di Uccialli: https://it.wikipedia.org/wiki/Trattato_di_Uccialli
- Treaty of Addis Ababa (26 October 1896): https://en.wikipedia.org/wiki/Treaty_of_Addis_Ababa
- Siege of Mekelle: https://en.wikipedia.org/wiki/Siege_of_Mekelle
- Francesco Crispi (telegram of 25 Feb 1896; fall): https://en.wikipedia.org/wiki/Francesco_Crispi
- Taytu Betul (Wuchale; Adwa; 'Queen Taitù' in Italy): https://en.wikipedia.org/wiki/Taytu_Betul
- Adwa Victory Day (celebrations; controversies): https://en.wikipedia.org/wiki/Adwa_Victory_Day
- Ethiopian News Agency, 'PM Abiy, President Sahlework Inaugurate Adwa Victory Memorial', 11 Feb 2024: https://www.ena.et/web/eng/w/eng_4001475
- St. George's Cathedral, Addis Ababa: https://en.wikipedia.org/wiki/St._George%27s_Cathedral,_Addis_Ababa
- Second Italo-Ethiopian War (Adwa taken 6 Oct 1935; mustard gas; 1996 acknowledgement): https://en.wikipedia.org/wiki/Second_Italo-Ethiopian_War
- A. Alpozzi, 'Adua 1935. Chi realizzò l'enorme effige del Duce?' (L'Illustrazione italiana, 16 Feb 1936), Italia Coloniale, 2020: https://italiacoloniale.com/2020/05/27/adua-1935-chi-scolpi-nella-roccia-lenorme-effige/
- Obelisk of Axum (1937 removal; 1947 agreement; 2005 return; 2008 re-erection): https://en.wikipedia.org/wiki/Obelisk_of_Axum
- Ethiopian movement (Ethiopianism; Psalm 68:31; Mokone, 1892): https://en.wikipedia.org/wiki/Ethiopian_movement
- UNIA, Declaration of Rights of the Negro Peoples of the World (1920), resolution 40 and the Universal Ethiopian Anthem: https://www.unia-acl.org/archive/declare.html
- Marcus Garvey (1935–36 criticism of Haile Selassie): https://en.wikipedia.org/wiki/Marcus_Garvey
- Rastafari: https://en.wikipedia.org/wiki/Rastafari
- Pan-African colours (Ghana, 1957): https://en.wikipedia.org/wiki/Pan-African_colours
- Italiani brava gente (and A. Del Boca, Italiani, brava gente?, Neri Pozza): https://en.wikipedia.org/wiki/Italiani_brava_gente
- S. Francolini, 'Writing the History of Colonialism in Postwar Italy', Global History Dialogues, 2023 (Del Boca, Montanelli, 1996): https://globalhistorydialogues.org/stories/writing-the-history-of-colonialism-in-postwar-italy
- Royal Corps of Eritrean Colonial Troops (askari at Adwa): https://en.wikipedia.org/wiki/Royal_Corps_of_Eritrean_Colonial_Troops
- Alula Engida (his role at Adwa; his contested legacy): https://en.wikipedia.org/wiki/Alula_Engida
- Mengesha Yohannes: https://en.wikipedia.org/wiki/Mengesha_Yohannes

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Images via Wikimedia Commons: 14 public-domain / CC0 pictures; photos and scans by A. Davey from Where I Live Now: Pacific Northwest, Sculptor: Karl Haertel, died 1941, Photographer VBzi (CC BY 2.0); Sailko (CC BY 3.0); Bair175, Ji-Elle (CC BY-SA 3.0); Issala, Samuel-girm (CC BY-SA 4.0). Full list: img/LICENSES.md in the project.

One Past, Two Memories — A Mazda Podcast history series. The past happened once. Its meaning did not. Every episode compares how different societies remember the same past.
Next in One Past, Two Memories: Raiders or Settlers? How Britain and Scandinavia Remember the Vikings

Subscribe to Mazda Podcast for the next episode of the series.

#history #historydocumentary #adwa #ethiopia #mazdapodcast
```
Chapters are estimates at 145 wpm: **re-time them from the real take** (0:00 first, ≥ 10 s each).

## 5. Tags

battle of adwa, adwa 1896, adwa victory day, menelik ii, empress taytu, treaty of wuchale, first italo-ethiopian war, italian colonialism, pan-africanism, obelisk of axum, ethiopian history, how history is remembered, historical memory, one past two memories, history documentary, history explained, mazda podcast

## 6. Pinned comment

Did you learn about the Battle of Adwa at school, and what were you told: a victory, a defeat, a symbol, or nothing at all? Tell us where you grew up. 📜

This is episode 6 of One Past, Two Memories, a mazda podcast history series: how different societies remember the same past. Next: Raiders or Settlers? How Britain and Scandinavia Remember the Vikings

## 7. End screen (last 20 s)

Next in One Past, Two Memories: Raiders or Settlers? How Britain and Scandinavia Remember the Vikings · the full One Past, Two Memories playlist — elements: next episode + the playlist.

## 8. Music

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Finish: `python3 -m khordegir finish <take> --music documentary` (bed ducks under the voice; credit goes in the description).

## 9. Publish slot

**2027-01-13T20:00:00Z** (20:00 UTC; 23:30 Tehran). Series cadence after Ep 5 (Sun 10 Jan 2027): Wed 13 Jan 2027; set in the playlist YAML.

## 10. Shorts (optional)

- Why Ethiopia fires a cannon every 2 March — beats [1, 2], ~45 s, caption "A CANNON AND A CROSS"
- The one word in a treaty that led to a war — beats [5, 6], ~40 s, caption "COULD OR MUST?"
- The 1,600-year-old stone that went to Rome and came back — beats [24, 33], ~35 s, caption "THE STONE CAME HOME"
