# Why Do Mongolia and China Remember Genghis Khan So Differently? — Mazda Podcast publish plan

**One Past, Two Memories · Episode 8** — A Mazda Podcast history series. *The past happened once. Its meaning did not.*
Series bible: `playlists/one-past-two-memories.md` · format: documentary series type (PRINCIPLES.md → "Series: One Past, Two Memories").

One conqueror, many memories: the Mongolian memory (the Secret History's wolf and doe, the Buddhist cult and the Eight White Yurts, Soviet-era condemnation and the 1962 affair, the post-1990 revival — Chinggis Khan Avenue, the Sükhbaatar Square monument, the airport, banknotes, vodka, the Tsonjin Boldog statue, the 2026 resolution); the Chinese memory (Taizu and the History of Yuan, the legitimacy debate, Mao's 1936 poem, 1939 at Yan'an, the Ejin Horo mausoleum and 1962, the Cultural Revolution, today's official view); the conquered and the West (Juvayni, Rashid al-Din, Merv's numbers, the 'Tatar yoke', Weatherford); and what fits neither (the Ming transcription, the cenotaph, Batu and Długosz, the DNA claim, Nantes 2020–2023).

Status: script fact-checked (`FACT-AUDIT.md`), 42 beats / 1933 words, est. **13:40** at ~145 wpm incl. pauses; `video.yaml` lint 0 errors; prompter; real pictures only (`img/LICENSES.md`); 3 JPG thumbnails. **Next: record the narration** (`RECORDING-CHECKLIST.md`), re-time the chapters from the take, publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (C-numbers → FACT-AUDIT; open loops and their payoffs in the docstring) |
| `process/visuals.py` · `process/images.py` | The camera (2–3 shots per beat) · the Commons pictures |
| `process/gen_en.py` | Titles, summary, sources, tags → `video.yaml`, `script.md`, `prompter/`, this PLAN (series name from the playlist YAML) |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source · every picture → author, licence, origin |
| `thumbnails/` · `thumbnail.jpg` | 3 JPG covers + preview strip · the recommended one |

## 1. Hook

> In 1962, Mongolia printed postage stamps for the eight-hundredth birthday of Genghis Khan. By September, the party secretary who had organised them was out of the leadership, accused of trying to inflame nationalist passions. That same year, across the border, a mausoleum built by the Chinese state held an especially large ceremony for the same man.

Open loops: the party secretary and the birthday (paid at b13–b14); the ceremony across the border (b22); a book that survived only in Chinese characters (b31–b32); a grave no one has found (b7 → b32, b40); a museum in France that halted a show over three words (b35–b36); 'Juvayni was no victim' (b25–b26); 'the empire that had kept Russia under its yoke' (b13 → b29, b33). No greeting; sign-on at the start of b2.

## 2. Title

**Pick: Why Do Mongolia and China Remember Genghis Khan So Differently?** (63 chars).

Alternatives (all in `youtube.alternate_titles`):
1. Founding Father or Emperor Taizu? The Two Memories of Genghis Khan (66 chars)
2. Why Was Genghis Khan's 800th Birthday Cancelled in 1962? (56 chars)
3. The Punishment of God: How Iran, Russia and the West Remember Genghis Khan (74 chars)
4. Mongolia's Founder, China's Emperor, Persia's Catastrophe: Who Was Genghis Khan? (80 chars)

Why the pick: it is the playlist's planned title and the clearest search title (subject + the two named memories), 63 characters, so nothing is cut on mobile. Its 'Why do X and Y…' shape differs from Ep 7's 'Raiders or Settlers? How…'. Alt 1 is the A/B challenger (the two names the episode turns on); Alt 2 is the curiosity title built on the cold open; Alt 3 names the third and fourth memories (Iran, Russia, the West).

## 3. Thumbnails (1280×720 JPG, 0–4 words, text never repeats the title)

- **A · WHOSE HERO?** `thumbnails/thumb-A-whose-hero.jpg` ← **RECOMMENDED** (= `thumbnail.jpg`): A landscape cover (Ep 6 was a portrait split, Ep 7 a single object): the statue small against the sky, the question the episode answers, without repeating the title.
- **B · EMPEROR TAIZU** `thumbnails/thumb-B-emperor-taizu.jpg`: Architecture: the Chinese state's mausoleum, with the Chinese temple name most viewers have never heard — a curiosity gap.
- **C · PUNISHMENT OF GOD** `thumbnails/thumb-C-punishment-of-god.jpg`: A 1290 Persian manuscript page: the conquered's memory; quiet, premium, a real quotation (Juvayni) paid off in chapter V.

## 4. Description

```
In 1962, Mongolia printed stamps for Genghis Khan's 800th birthday, and the party secretary who organised the celebrations lost his post for 'inflaming nationalist passions'. That same year, a mausoleum built by the Chinese state in Inner Mongolia held a large ceremony for the same man. How can one conqueror be a founding father, a Chinese emperor and a punishment from God?

We follow the evidence from Temüjin's childhood and the conquests to Kublai's Yuan dynasty, then the memories: the Mongols' own Secret History, the Buddhist cult, Soviet-era suppression and the revival after 1990 (the square, the airport, the vodka, the 40-metre statue); the Chinese memory of 'Taizu' (the History of Yuan, Mao's poem, 1939, the Ejin Horo mausoleum, the Cultural Revolution, today's official view); the Persian chroniclers Juvayni and Rashid al-Din, Russia's 'Tatar yoke' and the Western swing from barbarian to globaliser; and what fits neither: a Mongol epic saved by Chinese scribes, a cenotaph, the DNA claim, and a museum in Nantes asked to remove three words.

Chapters
0:00 Two birthdays
1:08 What the record shows
2:27 The wolf's descendants
5:19 Emperor Taizu
7:41 The punishment of God
9:46 What fits neither story
12:11 One man, many ancestors

Sources
- The Secret History of the Mongols, tr. I. de Rachewiltz (shorter version, ed. J. C. Street, 2015): https://cedar.wwu.edu/cedarbooks/4
- Juvayni, The History of the World-Conqueror, tr. J. A. Boyle (1958), vol. I: https://archive.org/details/historyoftheworl011691mbp
- D. O. Morgan, 'Čengīz Khan', Encyclopaedia Iranica: https://www.iranicaonline.org/articles/cengiz-khan
- R. Y. Eng, 'Chinggis Khan on Film', Asia-Pacific Journal: Japan Focus 16.22 (2018): https://apjjf.org/2018/22/eng
- A. Wang, Studies in Ethnicity and Nationalism 16.3 (2016): https://doi.org/10.1111/sena.12207
- Mao Zedong, 'Snow' (1936): https://www.marxists.org/reference/archive/mao/selected-works/poems/poems18.htm
- AFP, 'French museum halts Genghis Khan show after Chinese pressure', 13 Oct 2020: https://www.france24.com/en/20201013-french-museum-halts-genghis-khan-show-after-chinese-pressure
- The Guardian, 3 Nov 2023: https://www.theguardian.com/world/2023/nov/03/blockbuster-show-on-genghis-khan-opens-in-france-after-row-with-china
- Al Jazeera, 'Genghis Khan to get respect', 5 Oct 2006: https://www.aljazeera.com/news/2006/10/5/genghis-khan-to-get-respect
- G. Baker, 'China's adoption of Genghis Khan infuriates Mongolians', SMH/Telegraph, 3 Jan 2007: https://www.smh.com.au/world/chinas-adoption-of-genghis-khan-infuriates-mongolians-20070103-gdp5vl.html
- T. Zerjal et al., AJHG 72 (2003): https://doi.org/10.1086/367774 ; L.-H. Wei et al., EJHG 26 (2018): https://doi.org/10.1038/s41431-017-0012-3
- eguur.mn on the State Great Khural resolution of 6 Nov 2026 (Mongolian): https://eguur.mn/701791/
- Wikipedia: Genghis Khan, The Secret History of the Mongols, Daramyn Tömör-Ochir, Mausoleum of Genghis Khan, Yuan dynasty, History of Yuan, Sükhbaatar Square, Genghis Khan Equestrian Statue, Ata-Malik Juvayni, Jami' al-tawarikh, Mongol invasion of Kievan Rus', 2020 Inner Mongolia protests, Jack Weatherford (full list in FACT-AUDIT.md)

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Images via Wikimedia Commons: 14 public-domain / CC0 pictures; photos and scans by Jasmine Halki, John Pavelka from Austin, TX, USA (CC BY 2.0); ノボホショコロトソ (CC BY 4.0); BabelStone (CC BY-SA 3.0); Caugris, Chinneeb, Liuxingy, ScareCriterion12 (CC BY-SA 4.0). Full list: img/LICENSES.md in the project.

One Past, Two Memories — A Mazda Podcast history series. The past happened once. Its meaning did not. Every episode compares how different societies remember the same past.
Next in One Past, Two Memories: Why Do India and Pakistan Remember Partition So Differently?

Subscribe to Mazda Podcast for the next episode of the series.

#history #historydocumentary #genghiskhan #mongolia #mazdapodcast
```
Chapters are estimates at 145 wpm: **re-time them from the real take** (0:00 first, ≥ 10 s each).

## 5. Tags

genghis khan, chinggis khaan, mongol empire, mongolia, inner mongolia, yuan dynasty, kublai khan, secret history of the mongols, juvayni, rashid al-din, tatar yoke, mongol conquests, chinese history, mongolian history, how history is remembered, historical memory, one past two memories, history documentary, history explained, mazda podcast

## 6. Pinned comment

In the history you learned at school, who was Genghis Khan: a founder, an emperor, a conqueror or a catastrophe? Tell us where you went to school. 🐎

This is episode 8 of One Past, Two Memories, a mazda podcast history series: how different societies remember the same past. Next: Why Do India and Pakistan Remember Partition So Differently?

## 7. End screen (last 20 s)

Next in One Past, Two Memories: Why Do India and Pakistan Remember Partition So Differently? · the full One Past, Two Memories playlist — elements: next episode + the playlist.

## 8. Music

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Finish: `python3 -m khordegir finish <take> --music documentary` (bed ducks under the voice; credit goes in the description).

## 9. Publish slot

**2027-01-17T20:00:00Z** (20:00 UTC; 23:30 Tehran). Series cadence after Ep 7 (Fri 15 Jan 2027): Sun 17 Jan 2027; set in the playlist YAML.

## 10. Shorts (optional)

- In 1962, a party chief lost his job over Genghis Khan's birthday — beats [13, 14], ~40 s, caption "A BANNED BIRTHDAY"
- Mongolia's national epic survived only in Chinese characters — beats [31, 32], ~40 s, caption "SAVED BY CHINESE SCRIBES"
- Why a French museum cancelled its Genghis Khan show over three words — beats [35, 36], ~40 s, caption "THREE WORDS"
