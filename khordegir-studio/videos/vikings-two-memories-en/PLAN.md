# Raiders or Settlers? How Britain and Scandinavia Remember the Vikings — Mazda Podcast publish plan

**One Past, Two Memories · Episode 7** — A Mazda Podcast history series. *The past happened once. Its meaning did not.*
Series bible: `playlists/one-past-two-memories.md` · format: documentary series type (PRINCIPLES.md → "Series: One Past, Two Memories").

One people, many memories: the Anglo-Saxon churchmen's heathens (Alcuin's letter of 793, the Chronicle's omens and 'great heathen army', St Edmund); the 19th-century Scandinavian nation-builders' founders (the Gothic League, Tegnér's Frithiof, Oehlenschläger, the Gokstad and Oseberg ships and 1905, Iceland's manuscripts in 1971); how the memories were made (the Victorians' ancestors, Doepler's 1876 helmets, the Nazi and Nasjonal Samling appropriation and the Stiklestad monolith buried in 1945, Jorvik in York); and what fits neither (Viking Dublin, Clontarf and its rival readings, Wood Quay, the St Edmund memorial pennies, the Gosforth Cross, the DNA debate, Up Helly Aa's 1880s galley, metal and television).

Status: script fact-checked (`FACT-AUDIT.md`), 44 beats / 1883 words, est. **13:21** at ~145 wpm incl. pauses; `video.yaml` lint 0 errors; prompter; real pictures only (`img/LICENSES.md`); 3 JPG thumbnails. **Next: record the narration** (`RECORDING-CHECKLIST.md`), re-time the chapters from the take, publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (C-numbers → FACT-AUDIT; open loops and their payoffs in the docstring) |
| `process/visuals.py` · `process/images.py` | The camera (2–3 shots per beat) · the Commons pictures |
| `process/gen_en.py` | Titles, summary, sources, tags → `video.yaml`, `script.md`, `prompter/`, this PLAN (series name from the playlist YAML) |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source · every picture → author, licence, origin |
| `thumbnails/` · `thumbnail.jpg` | 3 JPG covers + preview strip · the recommended one |

## 1. Hook

> "Never before has such terror appeared in Britain as we have now suffered from a pagan race." A Northumbrian scholar named Alcuin wrote those words in 793, after raiders from the sea attacked the monastery of Lindisfarne. Today, every January, in Lerwick in Shetland, hundreds of people carry torches through the streets behind a Viking longship, and then set it on fire, singing.

Open loops: a scholar who blamed his own people's haircuts (paid at b12–b13); a stone still buried in a Norwegian field (b29–b30); a festival younger than the railway (b39); 'the word Danelaw came later' (b7 → b38, the DNA); who paid for coins in Edmund's name (b15 → b37); Ireland's third story (b9 → b33–b36). No greeting; sign-on at the start of b2.

## 2. Title

**Pick: Raiders or Settlers? How Britain and Scandinavia Remember the Vikings** (69 chars).

Alternatives (all in `youtube.alternate_titles`):
1. From Heathen Raiders to National Heroes: How the Vikings Were Remembered (72 chars)
2. Why Do We Picture Vikings in Horned Helmets? The Memories Behind the Myth (73 chars)
3. Monks, Poets and a Burning Ship: The Many Memories of the Vikings (65 chars)
4. Lindisfarne to Lerwick: How Britain, Ireland and Scandinavia Remember the Vikings (81 chars)

Why the pick: it is the playlist's planned title; it opens on the episode's own two-word contradiction ('Raiders or Settlers?') and then names the subject, so its shape differs from Ep 6's 'Why do X and Y…' question. It is 69 characters, so nothing is cut on mobile. Alt 1 names the arc the episode actually follows (churchmen's heathens → nation-builders' heroes) and is the strongest A/B challenger; Alt 2 is the search-friendly myth angle. The title says 'Britain and Scandinavia'; the episode also gives Ireland its own chapter (Alt 4 names it).

## 3. Thumbnails (1280×720 JPG, 0–4 words, text never repeats the title)

- **A · NO HORNS** `thumbnails/thumb-A-no-horns.jpg` ← **RECOMMENDED** (= `thumbnail.jpg`): One real object, the 10th-century Gjermundbu helmet, quietly contradicting the picture everyone carries; a curiosity gap the episode pays off (Doepler 1876) without repeating the title.
- **B · SONS OF THE NORTH** `thumbnails/thumb-B-sons-of-the-north.jpg`: The Oseberg prow: architecture-like, premium, and the national-romantic memory's own icon.
- **C · RAIDERS?** `thumbnails/thumb-C-raiders.jpg`: The cold open's modern half: the galley at Up Helly Aa among the torches; human and dramatic, no gore.

## 4. Description

```
In 793, after the raid on Lindisfarne, the scholar Alcuin wrote that never before had such terror appeared in Britain. Today, in Lerwick in Shetland, hundreds of people carry torches behind a Viking longship every January and then burn it, singing. How did the same people become heathen raiders in one memory and founders, ancestors and heroes in another?

We follow the evidence from Lindisfarne and the 'great heathen army' to Alfred, the Danelaw and Viking Dublin, then the memories: the Anglo-Saxon churchmen who wrote the record (Alcuin, the Chronicle, the cult of St Edmund); the 19th-century Scandinavian poets, archaeologists and nation-builders (Tegnér's Frithiof, the Gokstad and Oseberg ships, Iceland's manuscripts coming home in 1971); the Victorians who adopted the Vikings as ancestors and the 1876 Bayreuth costumes behind the horned helmet; the Nazi appropriation and the monolith buried at Stiklestad in 1945; York's Jorvik; and what fits neither story: Clontarf and Wood Quay in Ireland, memorial coins for a king the army killed, a cross that mixes Christ and Norse myth, the DNA debate, and a festival that only took its Viking form in the 1880s.

Chapters
0:00 A terror from the sea
1:10 What the record shows
3:03 Heathen men
4:47 Sons of the North
7:12 Horns, banners and time cars
9:46 What fits neither story
12:17 Raiders and settlers

Sources
- Alcuin to King Æthelred, 793, tr. D. Whitelock (EHD I): https://danmarkshistorien.lex.dk/Alcuins_brev_til_%C3%86thelred,_konge_af_Northumbria,_793
- Anglo-Saxon Chronicle, tr. J. Ingram (1823): https://www.gutenberg.org/cache/epub/657/pg657.txt
- Annals of Ulster U841.4 (CELT): https://celt.ucc.ie/published/T100001A/text411.html
- A. Wawn, 'The Viking Revival', BBC History: https://www.bbc.co.uk/history/ancient/vikings/revival_01.shtml
- J. R. Kyllingstad, Measuring the Master Race (OBP, 2014), ch. 2: https://books.openedition.org/obp/2380
- Árni Magnússon Institute, history of the collection: https://arnastofnun.is/en/history-arni-magnusson-collection
- Government of Iceland, 'Einsdæmi í mannkynssögunni' (2020): http://www.stjornarradid.is/efst-a-baugi/eldri-frettir/stok-frett/2020-08-25-Einsdaemi-i-mannkynssogunni
- T. H. Sørensen, European Review 30 (2022), on Stiklestad: https://doi.org/10.1017/S1062798722000400
- JORVIK Viking Centre, 'JORVIK Story': https://www.jorvikvikingcentre.co.uk/about/jorvik-story/
- C. Downham, History Ireland 13.5 (2005), on Clontarf: https://historyireland.com/the-battle-of-clontarf-in-irish-history-and-legend
- S. Duffy, The Irish Times, 25 Jan 2014: https://www.irishtimes.com/culture/heritage/brian-boru-at-the-battle-of-clontarf-a-medieval-version-of-1916-1.1667155
- Wellcome Trust on Leslie et al., Nature 2015: https://wellcome.org/press-release/who-do-you-think-you-really-are-first-fine-scale-genetic-map-british-isles
- J. Kershaw & E. C. Røyrvik, Antiquity 90 (2016): https://www.cambridge.org/core/journals/antiquity/article/people-of-the-british-isles-project-and-viking-settlement-in-england/54E19CAFF9AC2BEB39EAEC826BEDBC63
- A. Margaryan et al., Nature 585 (2020): https://www.nature.com/articles/s41586-020-2688-8
- Up Helly Aa Committee (B. Smith), History: https://www.uphellyaa.org/about-up-helly-aa/history
- Wikipedia: Great Heathen Army, Danelaw, Edmund the Martyr, Gosforth Cross, Horned helmet, Gjermundbu helmet, Gokstad ship, Oseberg ship, Geatish Society, Esaias Tegnér, Vikings, Coppergate Helmet, Battle of Clontarf, Wood Quay (full list in FACT-AUDIT.md)

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Images via Wikimedia Commons: 6 public-domain / CC0 pictures; photos and scans by Richard Mortel from Riyadh, Saudi Arabia, Salisbury and South Wiltshire Museum, Wil Partridge, 2019-01-03 14:24:23 (CC BY 2.0); Griceylipper (CC BY 4.0); Michael Garlick (CC BY-SA 2.0); Carl Emil Doepler, Chemical Engineer, Christian Cooijmans, DingRawD, Dougsim, JackGavin, Kulturhistorisk museum, UiO (Museum of Cultural History, part of the University of Oslo, Norway), Petter Ulleland, Photographed by: York Museums Trust Staff, Yair-haklai (CC BY-SA 4.0). Full list: img/LICENSES.md in the project.

One Past, Two Memories — A Mazda Podcast history series. The past happened once. Its meaning did not. Every episode compares how different societies remember the same past.
Next in One Past, Two Memories: Why Do Mongolia and China Remember Genghis Khan So Differently?

Subscribe to Mazda Podcast for the next episode of the series.

#history #historydocumentary #vikings #vikinghistory #mazdapodcast
```
Chapters are estimates at 145 wpm: **re-time them from the real take** (0:00 first, ≥ 10 s each).

## 5. Tags

vikings, viking history, lindisfarne 793, great heathen army, danelaw, alfred the great, anglo-saxon chronicle, viking age, horned helmets myth, oseberg ship, gokstad ship, jorvik, up helly aa, battle of clontarf, viking dublin, how history is remembered, historical memory, one past two memories, history documentary, history explained, mazda podcast

## 6. Pinned comment

When you first heard about the Vikings, at school, in a book, on TV or in a song, were they raiders, explorers or ancestors? Tell us where you grew up. ⚓

This is episode 7 of One Past, Two Memories, a mazda podcast history series: how different societies remember the same past. Next: Why Do Mongolia and China Remember Genghis Khan So Differently?

## 7. End screen (last 20 s)

Next in One Past, Two Memories: Why Do Mongolia and China Remember Genghis Khan So Differently? · the full One Past, Two Memories playlist — elements: next episode + the playlist.

## 8. Music

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Finish: `python3 -m khordegir finish <take> --music documentary` (bed ducks under the voice; credit goes in the description).

## 9. Publish slot

**2027-01-15T20:00:00Z** (20:00 UTC; 23:30 Tehran). Series cadence after Ep 6 (Wed 13 Jan 2027): Fri 15 Jan 2027; set in the playlist YAML.

## 10. Shorts (optional)

- In 793, a scholar blamed the Viking raids on haircuts — beats [12, 13], ~40 s, caption "BLAMED THE HAIRCUTS"
- Vikings never wore horned helmets. So who invented them? — beats [26, 27], ~40 s, caption "NO HORNS"
- 15,000 people waited at a harbour for two books — beats [21, 22], ~35 s, caption "IT IS TWO BOOKS"
