# Mutiny or War of Independence? Why Britain and India Remember the Empire So Differently — Mazda Podcast publish plan

**One Past, Two Memories · Episode 2** — A Mazda Podcast history series. *The past happened once. Its meaning did not.*
Series bible: `playlists/one-past-two-memories.md` · format: documentary series type (PRINCIPLES.md → "Series: One Past, Two Memories").

Two memories of two hundred years: the imperial story of improvement (Macaulay, the Crown's proclamation, Ferguson) and its British critics (Burke, Porter); the nationalist story of drain, massacre and famine (Naoroji, Jallianwala Bagh, Bengal 1943, Savarkar, Tharoor); how words, polls, statues and street names shape both; and the soldiers and partners who fit neither. Partition is left for its own episode (Season 1, #9).

Status: script fact-checked (`FACT-AUDIT.md`), 38 beats / 1729 words, est. **12:23** at ~145 wpm incl. pauses; `video.yaml` lint 0 errors; prompter; real pictures only (`img/LICENSES.md`); 3 JPG thumbnails. **Next: record the narration** (`RECORDING-CHECKLIST.md`), re-time the chapters from the take, publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (E-numbers → FACT-AUDIT; open loops and their payoffs in the docstring) |
| `process/visuals.py` · `process/images.py` | The camera (2–3 shots per beat) · the Commons pictures |
| `process/gen_en.py` | Titles, summary, sources, tags → `video.yaml`, `script.md`, `prompter/`, this PLAN (series name from the playlist YAML) |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source · every picture → author, licence, origin |
| `thumbnails/` · `thumbnail.jpg` | 3 JPG covers + preview strip · the recommended one |

## 1. Hook

> In the centre of New Delhi stands a stone canopy, built for a king. For years, a marble statue of George the Fifth stood beneath it. Then the king was taken away, and for decades, the canopy stood empty.

Open loops: who stands under the canopy (paid at beat 26 and the closing image), the name of 1857 (beats 22–23, 28), the poll that changed with its question (beat 25), the soldiers under the arch (beats 29–30). No greeting.

## 2. Title

**Pick: Mutiny or War of Independence? Why Britain and India Remember the Empire So Differently** (87 chars).

Alternatives (all in `youtube.alternate_titles`):
1. Progress or Plunder? How the British Empire Is Remembered in Britain and India (78 chars)
2. The Empty Canopy: Why the British Raj Has Two Memories (54 chars)
3. Why the British Empire Looks So Different From London and From Delhi (68 chars)
4. 1857: The Year Britain and India Still Name Differently (55 chars)

Why the pick: it opens on a real, concrete disagreement (the name of 1857), names both sides of the memory, and promises the why. Varied from Ep 1's wording, as the bible asks.

## 3. Thumbnails (1280×720 JPG, 0–4 words, text never repeats the title)

- **A · WHO STANDS HERE?** `thumbnails/thumb-A-who-stands-here.jpg` ← **RECOMMENDED** (= `thumbnail.jpg`): Two authentic photographs of the same place, decades apart: the episode's cold open in one glance; complements the title.
- **B · TWO VERDICTS** `thumbnails/thumb-B-two-verdicts.jpg`: One imperial building, still standing and still visited: calm, premium, readable.
- **C · 1857** `thumbnails/thumb-C-1857.jpg`: A single year as the whole argument; vivid real painting; works for viewers searching the rebellion.

## 4. Description

```
In New Delhi, a canopy built for a statue of King-Emperor George V now holds a statue of Subhas Chandra Bose, who sought help from Germany and Japan to end British rule. Was 1857 a mutiny or a war of independence? Was the empire progress, or a long extraction?

We follow the evidence from the East India Company's charter and Plassey to 1857, the Crown, and 1947; the imperial memory of Macaulay and its modern defenders and critics; the nationalist memory of Naoroji, Jallianwala Bagh and the Bengal famine; how words, polls, statues and street names shaped both; and the soldiers, partners and buildings that fit neither story. A note on numbers: casualty and famine figures are given as the ranges historians use.

Chapters
0:00 The empty canopy
1:01 From Company to Crown
2:47 The imperial memory
4:51 The nationalist memory
7:19 How the memories were made
9:27 What fits neither story
11:08 One empire, many endings

Sources
- T. B. Macaulay, Minute on Education (2 Feb 1835), full text (Sharp, Selections from Educational Records, 1920): http://www.columbia.edu/itc/mealac/pritchett/00generallinks/macaulay/txt_minute_education_1835.html
- Proclamation by the Queen in Council to the Princes, Chiefs and People of India (1 Nov 1858): https://en.wikisource.org/wiki/Proclamation_by_the_Queen_in_Council,_to_the_princes,_chiefs,_and_people_of_India
- R. C. Majumdar, The Sepoy Mutiny and the Revolt of 1857 (1957): https://archive.org/stream/in.gov.ignca.6048/6048_djvu.txt
- R. C. Majumdar, History of the Freedom Movement in India, vol. 1 (preface: 'neither first, nor national, nor a war of independence'): https://archive.org/stream/in.ernet.dli.2015.98688/2015.98688.History-Of-The-Freedom-Movement-In-India-Vol-1_djvu.txt
- YouGov, GB adults, 24-25 July 2014 (proud 59 / ashamed 19 / don't know 23): https://ygo-assets-websites-editorial-emea.yougov.net/documents/Internal_Results_140725_Commonwealth_Empire-W_8srPbfo.pdf
- YouGov, GB adults, 10-11 June 2019 (proud 32 / neither 37 / ashamed 19): https://d3nkl3psvxxpe9.cloudfront.net/documents/YouGov_-_British_empire_attitudes.pdf
- YouGov, 'British attitudes to the British Empire' (29 Jan 2025; neither 39%, the largest group): https://yougov.com/en-gb/articles/51483-british-attitudes-to-the-british-empire
- India Gate (canopy, George V statue 1936-1968, Bose statue 2022): https://en.wikipedia.org/wiki/India_Gate
- Statue of Subhas Chandra Bose (unveiled 8 Sept 2022): https://en.wikipedia.org/wiki/Statue_of_Subhas_Chandra_Bose
- Coronation Park, Delhi (durbars of 1877 and 1911; the George V statue): https://en.wikipedia.org/wiki/Coronation_Park,_Delhi
- Rajpath / Kartavya Path (Kingsway; renamed 2022): https://en.wikipedia.org/wiki/Rajpath
- East India Company (charter 31 Dec 1600): https://en.wikipedia.org/wiki/East_India_Company
- Battle of Plassey (23 June 1757; Mir Jafar): https://en.wikipedia.org/wiki/Battle_of_Plassey
- Indian Rebellion of 1857 (names of the revolt; Government of India Act 1858; Savarkar 1909): https://en.wikipedia.org/wiki/Indian_Rebellion_of_1857
- Impeachment of Warren Hastings (1788-1795): https://en.wikipedia.org/wiki/Impeachment_of_Warren_Hastings
- N. Ferguson, Empire: How Britain Made the Modern World (2003), and B. Porter's LRB review: https://en.wikipedia.org/wiki/Niall_Ferguson
- The Porter-MacKenzie debate: https://en.wikipedia.org/wiki/Porter%E2%80%93MacKenzie_debate
- D. Naoroji, Poverty and Un-British Rule in India (1901): https://en.wikipedia.org/wiki/Dadabhai_Naoroji
- Jallianwala Bagh massacre (13 April 1919; 379 official, ~700 Datta, ~1,000 Malaviya; Vincent's statement; Cameron 2013; May 2019): https://en.wikipedia.org/wiki/Jallianwala_Bagh_massacre
- Bengal famine of 1943 (0.8-3.8 million deaths; causes debated): https://en.wikipedia.org/wiki/Bengal_famine_of_1943
- S. Tharoor, Inglorious Empire (2017) and the 2015 Oxford Union debate: https://en.wikipedia.org/wiki/Inglorious_Empire
- Indian Army in the First World War (over one million overseas, over 60,000 dead): https://en.wikipedia.org/wiki/Indian_Army_during_World_War_I
- British Indian Army (2.5 million in the Second World War): https://en.wikipedia.org/wiki/British_Indian_Army
- Victoria Memorial, Kolkata (opened 1921; Ministry of Culture museum): https://en.wikipedia.org/wiki/Victoria_Memorial,_Kolkata

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Images via Wikimedia Commons: 14 public-domain / CC0 pictures; photos and scans by Municipal Archives of Trondheim from Trondheim, Norway (CC BY 2.0); Pinakpani (CC BY 4.0); Bernard Gagnon, Joe Ravi, Nvvchar, Yann (CC BY-SA 3.0); Bernard Gagnon, DeepanjanGhosh, Habbakadal, Rickard Törnblad, Yann (CC BY-SA 4.0). Full list: img/LICENSES.md in the project.

One Past, Two Memories — A Mazda Podcast history series. The past happened once. Its meaning did not. Every episode compares how different societies remember the same past.
Next in One Past, Two Memories: Why Does Every Country Tell a Different Story About World War II?

Subscribe to Mazda Podcast for the next episode of the series.

#history #historydocumentary #britishempire #india #mazdapodcast
```
Chapters are estimates at 145 wpm: **re-time them from the real take** (0:00 first, ≥ 10 s each).

## 5. Tags

british empire, british raj, india history, 1857, indian rebellion of 1857, jallianwala bagh, bengal famine 1943, east india company, colonialism, british india, how history is remembered, historical memory, one past two memories, history documentary, history explained, mazda podcast

## 6. Pinned comment

Was 1857 called a mutiny or a war of independence in your school books? Tell us where you studied, and what you were taught about the British Empire. 📜

This is episode 2 of One Past, Two Memories, a mazda podcast history series: how different societies remember the same past. Next: Why Does Every Country Tell a Different Story About World War II?

## 7. End screen (last 20 s)

Next in One Past, Two Memories: Why Does Every Country Tell a Different Story About World War II? · the full One Past, Two Memories playlist — elements: next episode + the playlist.

## 8. Music

Music: "Echoes of Time v2" by Kevin MacLeod (incompetech.com); "Desert City" by Kevin MacLeod (incompetech.com); "Lost Frontier" by Kevin MacLeod (incompetech.com) — licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/

Finish: `python3 -m khordegir finish <take> --music documentary` (bed ducks under the voice; credit goes in the description).

## 9. Publish slot

**2027-01-03T20:00:00Z** (20:00 UTC; 23:30 Tehran). Owner's choice (Sun 3 Jan 2027); checked against master and the open series PRs: free.

## 10. Shorts (optional)

- The canopy in Delhi that changed its statue — beats [1, 2], ~40 s, caption "THE EMPTY CANOPY"
- Why 1857 has two names — beats [22, 23], ~40 s, caption "MUTINY OR WAR?"
- How one poll question changed British pride in empire — beats [14, 25], ~45 s, caption "59% → 32%"
