# HANDOFF — day-edo-en (package complete 2026-12-24; only picking the hook and the recording are left)

Series: **A Day in the Ancient World | Calm History**, Episode 5 (plan and episode list: `playlists/a-day-in-the-ancient-world.md`).

## Done
- Narration: `process/beats.py` — **33 beats, 1,450 words, est. 13:54** at 110 wpm incl. pauses. Never mentions sleep.
  Chapters: The doctor who danced (0:00) · The road to the Bridge of Japan (2:36) · A city of wood and paper (4:49) ·
  Hours that stretch and shrink (7:40) · Behind the lattice (9:56).
- **Shape (distinct from Eps 1–4, 6):** opens on the climax (Kaempfer made to dance before the shogun, 1691), rewinds to the road and the city
  seen through a foreigner's eyes, and returns to the audience hall for the full scene and its meaning.
- **Story craft (owner direction 2026-12-24), kept inside the calm voice:**
  - Cold open (b1, ≈ 30 s) on one true, named moment from the anchor source: **"In 1691, in a great hall in Edo, the city we now call Tokyo,
    a German doctor was asked by the ruler of Japan to dance."** Then jump, play drunk, speak broken Japanese, sing; "So he did. He sang a love song,
    in German." How we know: "he wrote it all down" (Kaempfer, History of Japan, 1727).
  - Payoff promise (b2): the road into what may have been the largest city in the world, how a city of wood and paper lived with fire, hours that
    changed length, why the shogun wanted to watch him dance.
  - **Open loops, all paid off:** why ask a doctor to dance? (b1–b2 → b27–b29) · what did he see on the way in? (b5 → b8–b18) · a city of wood and paper,
    what happens when it burns? (b12 → b13–b17) · how do you tell the time when the hours change length? (b19 → b19–b21).
  - Named people with stakes: Kaempfer, his interpreter Imamura Genemon, the shogun Tokugawa Tsunayoshi ("the Dog Shogun"), Shizuki Tadao, Hiroshige.
  - Surprising verified numbers: 50 paces, about 100 firemen in leather coats, 1657 (34 years before), 47 brigades, six hours of day and six of night,
    tens of thousands of dogs, 1801 (sakoku), 1868 (Tokyo).
  - Delight beats: "Sal volatile oleosum Sylvii" repeated for the court; "He said yes, but not here."; the love song in High German.
  - Resonant last line (b32): "A shogun watched a stranger dance, to learn what the outside world was like. And the stranger watched back, and wrote it
    down…" Tease of Ep 7 (b33): Thomas Becket's clerk, boys skating on bones across a frozen marsh, a public cookshop by the river.
  - **Calm-rule tension, noted honestly:** questions asked softly and always answered within the episode; no hype words, no executions, no
    persecutions, no fire death toll.
- `FACT-AUDIT.md`: F1–F15. Anchor read in full: Kaempfer, *History of Japan*, 1906 ed., vol. 3 (archive.org `historyofjapanto03kaem`): the audience,
  the entry into Edo over Nihonbashi, houses, water tubs, firemen, the Osaka night watch. **Softened**: Edo's population ("historians believe… more than a
  million by the early seventeen hundreds… by many estimates the largest city in the world"), the Meireki fire ("perhaps two thirds"), the kennels
  ("are said to have held tens of thousands", source says 80,000), the reason for the dance (b28: our reading, flagged), the Osaka night watch said to be Osaka,
  not Edo. **Left out**: the Meireki death toll, bathhouse attendants and mixed bathing, Kaempfer's remarks on executions on the road, the Christian persecutions.
- Pictures: **32 real Wikimedia Commons pictures (no AI)**: Kaempfer's own plates (the audience hall, the procession, the Edo map, the road map), his manuscript,
  the 1727 frontispiece, Dejima in Nagasaki Bay, Kuwagata Keisai's panorama (1803), the Meireki handscroll (1814), a wadokei, a fireman's helmet (MET CC0),
  the Nakano kennel plan, Hiroshige's views; 1 clip (candle, CC0). **Stand-ins labelled** in `img/LICENSES.md` and the description: the audience plate is tied to
  the 1692 audience; Hiroshige shows the city ~165 years later (the narration says so); the kennel plan is a 1928 reconstruction; Fukagawa Edo Museum and the
  Kodakara-yu bathhouse are modern reconstructions. No nudity, no violence in focus.
- Camera: `process/visuals.py` (2–3 shots per beat; `P()` picks `img/hd/` when it exists). `video.yaml` with complete **`youtube:` block** (title,
  4 alternates, thumbnail, hook_15s, description, tags, playlist position 5, publish_at, chapters, pinned comment, 2 Shorts); **lint 0 errors, 0 warnings**.
- `PLAN.md`: publish slot **Mon 25 Jan 2027 20:00 UTC (23:30 Tehran)**. `thumbnail.jpg` = A ("Edo, 1691 · Dance for the shogun"), B = "Old Tokyo · A day in Edo"
  (Pillow fallback).
- Playlist episode status: `scripted` (yaml + plan md).

## Hook options — pick one before recording
**Hook 1 is in the deck now** (b1 + b2). Options 2–4 replace **beats 1 and 2 together** in `process/beats.py`, then `python3 process/gen_en.py` and the lint.
All facts are in FACT-AUDIT (F1, F2, F5–F8, F11).

**1 · The dance (in the deck) — a named man, a funny, true scene (OverSimplified / Johnny Harris: the strangest true moment first).**
> b1: In 1691, in a great hall in Edo, the city we now call Tokyo, a German doctor was asked by the ruler of Japan to dance. [pause 1s] Then to jump, to pretend to be drunk, to speak broken Japanese, and to sing. [pause 1s] So he did. He sang a love song, in German. How do we know? Because he wrote it all down.
> b2: His name was Engelbert Kaempfer, and his book about Japan was read across Europe for more than a century. [pause 1s] By the end of tonight, you'll know what he saw on the road into what may have been the largest city in the world, how a city of wood and paper lived with fire, how its people told the time with hours that changed length, and why the shogun wanted to watch him dance.

**2 · The city of wood and paper (Fall of Civilizations: open on the place, in the mood).**
> b1: Picture a city of low wooden houses, with walls of thin clay and rooms divided by paper screens. [pause 1s] On almost every roof, a tub of water, a couple of mops, and a ladder. In the street below, a hundred firemen march past in brown leather coats, carrying fire hooks. [pause 1s] This was Edo, the city that became Tokyo, in 1691. How do we know? Because a German doctor walked in, and wrote it all down.
> b2: His name was Engelbert Kaempfer, and before he left, the ruler of Japan would ask him to dance. [pause 1s] By the end of tonight, you'll know what he saw on the road into what may have been the largest city in the world, how that city lived with fire, how its people told the time with hours that changed length, and why the shogun wanted to watch him dance.

**3 · The question (Kurzgesagt: one strange fact, then the why).**
> b1: In old Japan, an hour was not always an hour. [pause 1s] Daytime was split into six parts, summer or winter, so a summer hour was long and a winter hour was short. And in 1691, in the capital, Edo, the ruler of Japan asked a visiting German doctor to dance for him. [pause 1s] Why? And how do we know? Because the doctor wrote it all down.
> b2: His name was Engelbert Kaempfer, and his book about Japan was read across Europe for more than a century. [pause 1s] By the end of tonight, you'll know what he saw on the road into what may have been the largest city in the world, how a city of wood and paper lived with fire, how those stretching hours were told, and why the shogun wanted to watch him dance.

**4 · Second person ("a day in the life").**
> b1: Imagine it is 1691. You are a foreigner, and you have just crossed the most famous bridge in Japan, the Bridge of Japan, in Edo. [pause 1s] The street is fifty paces wide and packed with people. Ladies pass in palanquins. Shops of silk and medicine line both sides. [pause 1s] And soon, the ruler of this country will ask you to dance. How could we possibly know what that day was like?
> b2: Because one man lived it. His name was Engelbert Kaempfer, a German doctor, and he wrote it all down. [pause 1s] By the end of tonight, you'll know what he saw on the road in, how a city of wood and paper lived with fire, how its people told the time with hours that changed length, and why the shogun wanted to watch him dance.

My pick: **1** (thumbnail A and alternate title 1 promise exactly it); **2** with thumbnail B and the main title if the owner wants a mood-first open.

## Not done
- `preview/` stills contact sheet (`python3 -m khordegir stills videos/day-edo-en`) — needs Chromium (not available in this sandbox). Thumbnails used the Pillow fallback.

## Left (owner)
1. Pick the hook, record (`RECORDING-CHECKLIST.md`), finish with the music command in PLAN §6.
2. Re-time the chapter stamps from the real take; upload and schedule.

## Next episode
Ep 7 `day-medieval-london-en` (b33 teases it) — see the series plan §6; same pipeline (copy `process/` from this folder).
