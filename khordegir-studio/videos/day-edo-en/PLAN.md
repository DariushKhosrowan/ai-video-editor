# What Was a Normal Day Like in Edo, the City That Became Tokyo? — Mazda Podcast publish plan

**Mazda Podcast · A Day in the Ancient World, Episode 5** (series plan: `playlists/a-day-in-the-ancient-world.md`;
format: PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World", hook rules §4b).
One day in Edo, the city that became Tokyo, in 1691, seen through the eyes of **Engelbert Kaempfer**, the German doctor of the Dutch post at Dejima, whose *History of Japan* (1727) describes the road in, the Bridge of Japan (Nihonbashi), the firemen and the houses of wood and paper, and the audience at which the shogun **Tokugawa Tsunayoshi** had him take off his cloak, walk, jump, play drunk, dance and sing. Shape (distinct from Eps 1–4, 6): opens on the climax, rewinds through the road and the city, and returns to the hall for the full scene and its meaning (Japan's one small window on the West; the word sakoku later coined from Kaempfer's book). Hiroshige's views (1856–58) show the same city later, and the narration says so.

Status (2026-12-24): script fact-checked (`FACT-AUDIT.md`, F1–F15), 33 beats / 1,450 words, est. **13:54** at 110 wpm incl. pauses (≤ 15:00), 5 chapters; `video.yaml` lint **0 errors, 0 warnings** (calm cinema) with a complete `youtube:` block; prompter (LTR); 32 real pictures (Wikimedia Commons, no AI) + 1 CC0 clip, licences in `img/LICENSES.md`; 2 thumbnails; music wired. **Next: pick a hook (HANDOFF.md), record the narration** (`RECORDING-CHECKLIST.md`), then finish with the music bed and publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (33 beats, F-numbers → FACT-AUDIT, open loops listed in the docstring) |
| `process/images.py` | Downloads + grades the Commons pictures into `img/` and `img/hd/` (kinds: cover, pillar, frame), writes `img/licences.json` |
| `process/visuals.py` | The camera: 2–3 shots per beat, moves, ambient life, chapter cards |
| `process/gen_en.py` | Builds `video.yaml` (with `music:`, `sources:` and the `youtube:` block), `script.md`, `prompter/` |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source URL · every picture → author, licence, date, origin (incl. the stand-in note) |
| `thumbnail.jpg` · `thumbnails/` | Recommended thumbnail (= A) + B + `preview-320.png` + `make_thumbs.py` |

## 1. Title
**Pick: What Was a Normal Day Like in Edo, the City That Became Tokyo? | Calm History** (77 chars). Series title from the plan.
Alternatives (Test & compare; all in `youtube.alternate_titles`):
1. The Day the Shogun Made a European Doctor Dance | Calm History
2. Edo in 1691: A Foreigner's Day in the City That Became Tokyo | Calm History
3. Fire, Bells and the Dog Shogun: A Day in Old Tokyo | Calm History
4. What Did a European See in Edo, Japan's Closed Capital? | Calm History

Avoid: "samurai" clickbait, "geisha", "Japan banned all foreigners" (the Dutch and Chinese traded at Nagasaki), "humiliated" (Kaempfer's tone is wry, not outraged), any claim that Hiroshige's prints show 1691.

## 2. Thumbnails (1280×720, ≤ 4 words)
- **A: "Edo, 1691 · Dance for the shogun"** (`thumbnails/thumb-A-dance-for-the-shogun.png`, = `thumbnail.jpg`) ← **RECOMMENDED**. Kaempfer's own plate of the audience hall; the cold open's moment.
- B: "Old Tokyo · A day in Edo" (`thumb-B-a-day-in-edo.png`): Kuwagata Keisai's panorama of Edo (1803); pairs with the main title for search.
(Made with the Pillow fallback in `make_thumbs.py`; Chromium was not available.)

## 3. Description
```
Welcome to Mazda Podcast. Settle in, get comfortable, and join me for a calm story from history.

In 1691, in the audience hall in Edo, the shogun Tokugawa Tsunayoshi asked a German doctor to take off his cloak, walk, jump, pretend to be drunk, speak broken Japanese, dance and sing. Engelbert Kaempfer sang a love song in German, and wrote it all down in his History of Japan (1727).

Tonight we follow him into Edo, the city that became Tokyo: the road from Dejima, the Bridge of Japan from which every distance was measured, streets fifty paces wide and shops of silk and medicine, houses of wood and paper with water tubs on the roofs, firemen in leather coats, the Great Fire of 1657, the bathhouses, hours that stretched and shrank with the seasons, the 'Dog Shogun' and his kennels, and why the ruler of Japan wanted to watch a European dance.

Pictures: Kaempfer's own plates and maps (1727) and Hiroshige's One Hundred Famous Views of Edo (1856-58), which show the same city about 165 years later.

Chapters
0:00 The doctor who danced
2:36 The road to the Bridge of Japan
4:49 A city of wood and paper
7:40 Hours that stretch and shrink
9:56 Behind the lattice

Sources
- E. Kaempfer, The History of Japan (1727), ed. J. G. Scheuchzer, Glasgow 1906, vol. 3 (the 1691 journey, Nihonbashi, the firemen, the houses, the audience): https://archive.org/details/historyofjapanto03kaem
- Wikipedia, Engelbert Kaempfer (life, Dejima, two visits to Edo, Imamura Genemon, History of Japan 1727): https://en.wikipedia.org/wiki/Engelbert_Kaempfer
- Wikipedia, Tokugawa Tsunayoshi (1680-1709; Noh; the Dutch embassy of 1691; edicts on compassion; the Nakano kennels): https://en.wikipedia.org/wiki/Tokugawa_Tsunayoshi
- Wikipedia, Dejima (the only Japanese territory open to Westerners, 1641-1858): https://en.wikipedia.org/wiki/Dejima
- Wikipedia, Edo (population over 1 million by the early 18th century; renamed Tokyo 1868): https://en.wikipedia.org/wiki/Edo
- Wikipedia, Great fire of Meireki (1657; 60-70% of Edo; three days; the castle keep): https://en.wikipedia.org/wiki/Great_fire_of_Meireki
- Wikipedia, Hikeshi (machi-bikeshi official in 1718; 47 brigades named by the iroha): https://en.wikipedia.org/wiki/Hikeshi
- Wikipedia, Sento (yuya, the hot-water shops of Edo): https://en.wikipedia.org/wiki/Sent%C5%8D
- Wikipedia, Japanese clock (temporal hours; wadokei): https://en.wikipedia.org/wiki/Japanese_clock
- Wikipedia, Sakoku (the word coined by Shizuki Tadao in 1801 translating Kaempfer): https://en.wikipedia.org/wiki/Sakoku
- Wikipedia, One Hundred Famous Views of Edo (Hiroshige, 1856-58): https://en.wikipedia.org/wiki/One_Hundred_Famous_Views_of_Edo

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.

Images via Wikimedia Commons: Engelbert Kaempfer's plates and maps from The History of Japan (1727/1729, public domain; book photo CC BY-SA 4.0; frontispiece and Kaempfer with Imamura, CC0 via Wolfgang Michel); Kaempfer's manuscript (public domain); Dejima in Nagasaki Bay (public domain); Kuwagata Keisai, Famous Places of Edo (1803, public domain); the Great Fire of Meireki handscroll (1814, public domain); Map of Edo 1844-48 (University of Texas scan, public domain); Utagawa Hiroshige, One Hundred Famous Views of Edo and Nihonbashi at dawn (public domain); wadokei, Musée Paul Dupuy, by Didier Descouens (CC BY-SA 4.0); fireman's helmet, The Metropolitan Museum of Art (CC0); firefighters' equipment, attr. Raimund von Stillfried (public domain); Nakano dog shelters plan (public domain); Fukagawa Edo Museum by DryPot (CC BY 2.5); Kodakara-yu bathhouse by Wiiii (CC BY-SA 3.0). Video: Candle by Bautsch (CC0).

A Day in the Ancient World: one ordinary day in one real place in history, told calmly. Next: medieval London.

If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.

#history #calmhistory #historystories #edo #japanesehistory
```
Chapters follow `process/gen_en.py` (110 wpm estimate); **re-time them from the real take** before publishing (00:00 first, ≥ 10 s each),
in `process/gen_en.py` output → `video.yaml youtube.chapters` and here.

## 4. Tags
calm history, history for bedtime, relaxing history, history stories, history to fall asleep to, a day in the life, edo, edo period, old tokyo, tokugawa japan, engelbert kaempfer, tokugawa tsunayoshi, dog shogun, dejima, nihonbashi, hiroshige, japanese history, edo period daily life, sakoku, mazda podcast

## 5. Pinned comment
Thank you for spending a day in Edo with us. 🏮 Kaempfer was asked to dance, jump and sing for the shogun, and chose a German love song. What song would you have sung?

## 6. Music (Sleep Stories profile)
"Too Brief A Time To Be Anything" by HoliznaCC0 (CC0), wired in `video.yaml music:`. Finish:
```
python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10
```

## 7. Publish slot
**Mon 25 Jan 2027 20:00 UTC (23:30 Tehran)** — next weekly series slot after Ep 4 (18 Jan); channel slots Mon/Wed/Fri/Sun 20:00 UTC; the dry-run picks the next free slot if taken.

## 8. Shorts (optional for calm episodes)
- The shogun who made a European doctor dance — beats 1–2, ~58 s, caption "DANCE FOR THE SHOGUN"; link the full episode.
- The shogun who built kennels for Edo's dogs — beats 23–24, ~50 s, caption "THE DOG SHOGUN"; link the full episode.

Dry-run first: `python3 -m khordegir publish videos/ --dry-run`.
