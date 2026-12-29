# Why Does Every Country Tell a Different Story About World War II? — Mazda Podcast publish plan

**One Past, Two Memories · Episode 3** — A Mazda Podcast history series. *The past happened once. Its meaning did not.*
Series bible: `playlists/one-past-two-memories.md` · format: documentary series type (PRINCIPLES.md → "Series: One Past, Two Memories").

One war, many memories: the Soviet and Russian Great Patriotic War (1941–45, the Immortal Regiment) and the 1939 pact it leaves out; the American and British Good War (Brokaw, Terkel, Churchill, Calder) and the IFOP poll that turned upside down; Germany's 'day of liberation' (Weizsäcker 1985); Japan's Hiroshima, Yasukuni, Ienaga and Murayama; China's Nanjing and its fourteen-year war; Ukraine's move to 8 May; then Katyn, Vel d'Hiv, the Enola Gay exhibit and the Indian Army, which fit no single memory.

Status: script fact-checked (`FACT-AUDIT.md`), 40 beats / 1702 words, est. **12:12** at ~145 wpm incl. pauses; `video.yaml` lint 0 errors; prompter; real pictures only (`img/LICENSES.md`); 3 JPG thumbnails. **Next: record the narration** (`RECORDING-CHECKLIST.md`), re-time the chapters from the take, publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (W-numbers → FACT-AUDIT; open loops and their payoffs in the docstring) |
| `process/visuals.py` · `process/images.py` | The camera (2–3 shots per beat) · the Commons pictures |
| `process/gen_en.py` | Titles, summary, sources, tags → `video.yaml`, `script.md`, `prompter/`, this PLAN (series name from the playlist YAML) |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source · every picture → author, licence, origin |
| `thumbnails/` · `thumbnail.jpg` | 3 JPG covers + preview strip · the recommended one |

## 1. Hook

> In London and Paris, the Second World War in Europe ended on the eighth of May, 1945. In Moscow, it ended on the ninth. Same surrender, same signatures, a different day. And that is only the last day.

Open loops: 8 May or 9 May (paid at beat 4, at Weizsäcker 21–23, at Ukraine 29 and the closing image 38); four beginnings (beats 5, 12–13, 28); what each story leaves out (beats 30–34). No greeting.

## 2. Title

**Pick: Why Does Every Country Tell a Different Story About World War II?** (65 chars).

Alternatives (all in `youtube.alternate_titles`):
1. 8 May or 9 May? How One War Became Many Different Memories (58 chars)
2. 1931, 1939 or 1941? When Did World War II Really Begin, and Who Decides? (72 chars)
3. The Good War, the Patriotic War, the War of Resistance: One War, Many Memories (78 chars)
4. Why Russia, America, Germany, Japan and China Remember World War II Differently (79 chars)

Why the pick: it is the playlist's planned title, broad enough to hold five national memories and the promise of a 'why'. Alt 1 (the two last days) is the strongest A/B challenger: concrete and surprising.

## 3. Thumbnails (1280×720 JPG, 0–4 words, text never repeats the title)

- **A · WHEN DID IT START?** `thumbnails/thumb-A-when-did-it-start.jpg`: Two real memorials that date the same war differently; the statue is small at phone size, so it is the A/B challenger.
- **B · 8 MAY · 9 MAY** `thumbnails/thumb-B-8-may-9-may.jpg` ← **RECOMMENDED** (= `thumbnail.jpg`): One authentic photograph of the surrender and the two dates: the cold open in one glance; reads best at phone size.
- **C · WHOSE MEMORY?** `thumbnails/thumb-C-whose-memory.jpg`: The most recognisable ruin of the war, calm and restrained; strong for search.

## 4. Description

```
The Second World War ended in Europe on 8 May 1945, unless you were in Moscow, where it was already 9 May. It began in 1939, or 1941, or 1937, or 1931, depending on whose history you read. Why does almost every country that fought it remember a different war?

We follow the evidence from the first invasions to the surrenders, then the Soviet and Russian memory of the Great Patriotic War, the American and British memory of the Good War and the finest hour, and the harder memories of the countries that lost: Weizsäcker's 'day of liberation', Hiroshima's dome, Yasukuni, Nanjing. Then what every memory leaves out: the 1939 pact, Katyn, the Vel d'Hiv roundup, the Enola Gay exhibit, the Indian Army. A note on numbers: casualty figures are given as the ranges historians use.

Chapters
0:00 One war, two last days
0:49 What happened
2:03 The Patriotic War
3:59 The Good War
6:01 Guilt, grief and glory
8:58 What every memory leaves out
10:52 Different feelings, one war

Sources
- R. von Weizsäcker, speech in the Bundestag, 8 May 1985 (official English translation): https://www.bundespraesident.de/SharedDocs/Downloads/DE/Reden/2015/02/150202-RvW-Rede-8-Mai-1985-englisch.pdf?__blob=publicationFile
- IFOP, 'La nation qui a le plus contribué à la défaite de l'Allemagne' (1945, 1994, 2004, 2014, 2015, 2024 series): https://www.ifop.com/wp-content/uploads/2024/06/120531_23-resultats.pdf
- IFOP for Metronews, May 2015: https://www.ifop.com/article/la-nation-qui-a-le-plus-contribue-a-la-defaite-de-lallemagne
- Wikipedia: Victory in Europe Day, Invasion of Poland, Soviet invasion of Poland, Second Sino-Japanese War, World War II casualties, Great Patriotic War (term), World War II casualties of the Soviet Union, Siege of Leningrad, Immortal Regiment, Molotov–Ribbentrop Pact, The Greatest Generation, The Good War, This was their finest hour, Angus Calder, Hiroshima Peace Memorial, Yasukuni Shrine, Nanjing Massacre, Nanjing Massacre Memorial Hall, Day of Remembrance and Victory over Nazism in World War II 1939–1945, Katyn massacre, Vel d'Hiv Roundup, Enola Gay, Saburo Ienaga, Murayama Statement, British Indian Army (full list with links in FACT-AUDIT.md)

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Images via Wikimedia Commons: 7 public-domain / CC0 pictures; photos and scans by Flickr user: 陈鹰 Beijing https://www.flickr.com/photos/40713859@N00/ (CC BY 2.0); APK, Jakub Hałun, duma.gov.ru, Правительство города Москвы (CC BY 4.0); Myrabella, Visem (CC BY-SA 3.0); Unknown authorUnknown author (CC BY-SA 3.0 de); Christian David, Derbrauni, 維基小霸王 (CC BY-SA 4.0). Full list: img/LICENSES.md in the project.

One Past, Two Memories — A Mazda Podcast history series. The past happened once. Its meaning did not. Every episode compares how different societies remember the same past.
Next in One Past, Two Memories: Why Do Greece and Turkey Remember the Fall of Constantinople So Differently?

Subscribe to Mazda Podcast for the next episode of the series.

#history #historydocumentary #ww2 #secondworldwar #mazdapodcast
```
Chapters are estimates at 145 wpm: **re-time them from the real take** (0:00 first, ≥ 10 s each).

## 5. Tags

world war 2, ww2, second world war, victory day, 9 may, ve day, great patriotic war, hiroshima, nanjing, weizsacker 1985, how history is remembered, historical memory, one past two memories, history documentary, history explained, mazda podcast

## 6. Pinned comment

On what date does your country remember the end of the Second World War, and what was the war called at your school? Tell us where you studied. 📜

This is episode 3 of One Past, Two Memories, a mazda podcast history series: how different societies remember the same past. Next: Why Do Greece and Turkey Remember the Fall of Constantinople So Differently?

## 7. End screen (last 20 s)

Next in One Past, Two Memories: Why Do Greece and Turkey Remember the Fall of Constantinople So Differently? · the full One Past, Two Memories playlist — elements: next episode + the playlist.

## 8. Music

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Finish: `python3 -m khordegir finish <take> --music documentary` (bed ducks under the voice; credit goes in the description).

## 9. Publish slot

**2027-01-06T20:00:00Z** (20:00 UTC; 23:30 Tehran). Owner's choice (Wed 6 Jan 2027); matches the playlist slot; Mon 4 Jan is taken by A Day in the Ancient World.

## 10. Shorts (optional)

- Why WW2 ended on two different days — beats [1, 4], ~40 s, caption "8 MAY OR 9 MAY?"
- The French poll that turned upside down — beats [19, 20], ~40 s, caption "57% → 23%"
- Why China and the US hesitated over Hiroshima's dome — beats [24, 25], ~45 s, caption "ONE RUIN, THREE READINGS"
