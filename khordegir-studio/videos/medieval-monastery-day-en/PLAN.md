# A Quiet Day Inside a Medieval Monastery — Mazda Podcast publish plan

**Mazda Podcast · calm night-time history** (format: PRINCIPLES.md, "Mazda Podcast channel theme: calm night-time history", 2026-12-21).
Episode 3 of the playlist **Calm Medieval Life | History for Bedtime** (`playlists/calm-medieval-life.yaml`). One winter day at
Rievaulx Abbey, North Yorkshire, in the 1160s under Abbot Aelred: the bell before dawn and the night stair, the psalms in the
dark, the chapter house, slow reading in the cloister, copying and the lay brothers' farms, the warming house fire, the one
meal of the winter day eaten in silence with a sign language, and Compline. Searched topic ("what did medieval monks do all
day", "a day in the life of a monk", "Rievaulx Abbey").

Status (2026-12-22): built on this branch's earlier draft (autobuild checkpoint of 2026-12-21: generate.yaml pictures,
first script) and brought to the episode-1 template: hook rewritten, sleep/rest wording removed, two unverifiable Fountains
details replaced; script fact-checked (`FACT-AUDIT.md`, F1–F28); 34 beats / 1,497 words, est. **14:42** at 110 wpm incl.
pauses (≤ 15:00), 5 calm chapters; calm cinema visuals; `video.yaml` lint **0 errors, 0 warnings**; prompter (LTR);
34 stills + contact sheet + slides PDF (0 QA flags); 3 calm thumbnails; music wired; `img/LICENSES.md` complete.
**Next: record the narration** (`RECORDING-CHECKLIST.md`), then finish with the music bed and publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (34 beats, 1,497 words, F-numbers → FACT-AUDIT) |
| `process/visuals.py` | The picture: 2–3 shots per beat with slow eased moves, ambient life, transitions, chapter cards |
| `process/gen_en.py` | Builds `video.yaml` (incl. `music:` and `sources:`), `script.md`, `prompter/` |
| `generate.yaml` | The 34 Commons pictures (`python3 -m khordegir generate`, licences → `img/LICENSES.md` managed block) |
| `process/images.py` + `image_jobs.py` | High-resolution versions in `img/hd/` (Girtin, Turner, 1908 painting, Penny Magazine, Terrace) |
| `process/licenses.py` | Adds the `img/hd/` and `img/clips/` entries to `img/LICENSES.md` |
| `video.yaml` · `script.md` · `prompter/` | Deck (`edit_style: calm`), readable script with timestamps, teleprompter |
| `FACT-AUDIT.md` · `RECORDING-CHECKLIST.md` | Every claim → source URL; how to read it and keep it ≤ 15:00 |
| `preview/contact-sheet.jpg` · `exports/medieval-monastery-day-en-slides.pdf` | 34 rendered stills, stills PDF |
| `thumbnails/` | 3 thumbnails (`.jpg` kept in git) + `make_thumbs.py` + `preview-320.jpg` |

## 1. Title
**Pick: A Quiet Day Inside a Medieval Monastery | Calm History for Bedtime** (68 chars; the playlist's planned title).

Alternatives (YouTube Test & compare; all supported by the audit):
1. A Medieval Monk's Day, from the First Bell to the Last | Calm History for Bedtime (78) ← pair with thumbnail A
2. One Winter Day at Rievaulx Abbey | Calm History for Bedtime (60) ← pair with thumbnail C
3. What Did Medieval Monks Do All Day? | Calm History for Bedtime (63)
4. Before Dawn in a Medieval Abbey | Calm History for Bedtime (58) ← pair with thumbnail B

Avoid: "secret life of monks", "brutal", "starved"; anything about sleep, beds or the dormitory as a place to rest;
"vow of silence" (the Rule asks for silence; it is not a separate vow).

## 2. Thumbnails (1280×720; checked at 320×180 in `thumbnails/preview-320.jpg`)
- **A: "Medieval · A Monk's Day"** (`thumbnails/thumb-A-medieval-monastery.jpg`) ← **RECOMMENDED**. Rievaulx's presbytery
  arcades in their green valley beside the title on charcoal: the series layout (episodes 1–2), instantly "abbey", reads at
  phone size, and the words promise exactly the video.
- B: "Before Dawn" (`thumb-B-before-dawn.jpg`): the night stair at Hexham, worn steps going down into the dark. The most
  atmospheric; test second.
- C: "The White Monks" (`thumb-C-white-monks.jpg`): Rievaulx in winter with Eadwine the scribe inset. For alternative title 2.

## 3. Description (≈ 3,600 characters)
```
Come in from the cold. Long before dawn, in a valley in the north of England, a small bell rings, and a line of monks in pale wool walk down a stone stair to the church. Tonight we spend one whole winter day with them at Rievaulx Abbey in the 1160s, from the first bell to the last quiet hour: psalms in the dark, slow reading in the cloister, the warming house fire, one meal eaten in silence, and Compline.

Every detail comes from the Rule of Saint Benedict, the abbey's own history and the archaeology of its buildings. Where a detail belongs to another abbey, the story says so.

Part of the playlist "Calm Medieval Life | History for Bedtime": calm stories of everyday life in the Middle Ages, one episode at a time.

Chapters
00:00 The valley
02:29 Before the dawn
05:18 Morning in the cloister
09:18 Fire and bread
12:18 The quiet hours

Sources
- English Heritage, Rievaulx Abbey Teachers' Kit: https://www.english-heritage.org.uk/siteassets/home/visit/places-to-visit/rievaulx-abbey/schools/accordion-items/rievaulx_abbey_teachers_kit.pdf
- The Rule of St Benedict, tr. L. J. Doyle (Project Gutenberg): https://www.gutenberg.org/ebooks/50040
- Cistercians in Yorkshire (University of Sheffield): https://www.dhi.ac.uk/cistercians/cistercian_life/the_cistercians/index.php
- Hexham Abbey, The Night Stair: https://hexhamabbey.org.uk/night-stair
- A. Hamilton Thompson, English Monasteries (1913): https://www.gutenberg.org/cache/epub/49832/pg49832-images.html
- Monasteriales Indicia (Signa database): https://signa.kub.cz/rukopisy/21
- Trinity College Library, Cambridge, The Eadwine Psalter: https://trinitycollegelibrarycambridge.wordpress.com/2018/11/30/anglo-saxon-manuscripts-in-trinity-college-library-the-eadwine-psalter
- Westminster Abbey, The Benedictine monastery: https://www.westminster-abbey.org/history/explore-our-history/benedictine-monastery

Images: Thomas Girtin, Rievaulx Abbey (c. 1798) and J. M. W. Turner, Rivaux Abbey (Liber Studiorum, 1812; The Met), public domain; The Greater Abbeys of England (1908) and Penny Magazine (1836), public domain; Cîteaux manuscripts (Dijon, Bibliothèque municipale), Eadwine Psalter (Trinity College, Cambridge), Regularis Concordia (BL Cotton Tiberius A iii) and Luttrell Psalter (BL), public domain / CC0. Photos of Rievaulx, Fountains, Hexham, Gloucester, Chester, Sénanque and Silvacane via Wikimedia Commons (CC BY-SA / CC BY; authors and licences in the video folder's img/LICENSES.md). Video via Wikimedia Commons: Valley Forge Yule Log by Gregory Purifoy, NPS (public domain); Candles by Pixelmaniac pictures (public domain); Candle by Bautsch (CC0); Snowfall by Cody Logan (CC BY 3.0).

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.

Mazda Podcast: calm stories from history, told slowly.

#history #medieval #calmhistory
```
Before upload, paste the photographers' names from `img/LICENSES.md` into the Images line (CC BY / BY-SA need attribution).
Chapters follow `script.md` (total 14:42). **Re-time them from the real take** and keep the total ≤ 15:00.

## 4. Tags
calm history, history for bedtime, history stories, relaxing history, medieval monastery, medieval monks, a day in the life of a monk, rievaulx abbey, cistercians, white monks, rule of saint benedict, aelred of rievaulx, medieval abbey, monastic life, night stair, warming house, medieval england, middle ages, calm stories, mazda podcast

## 5. Pinned comment
> Thank you for spending a winter day at Rievaulx with us. 🕯️ At table the monks asked for things with signs: for honey, a finger laid on the tongue; for fish, a hand moving like a fish's tail. Which part of their day would you have liked best: the reading in the cloister, the warming house fire, or the quiet after Compline?

## 6. Music
Same bed as episodes 1–2: **"Too Brief A Time To Be Anything" by HoliznaCC0** (Free Music Archive, **CC0 1.0**), bundled as
`sleep-ambient-drift-cc0`; `music:` in video.yaml. Finish:
`python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`.
The 15:00 bed covers 14:42 without looping.

## 7. Publish date
**Sunday 27 December 2026, 20:00 UTC** (`2026-12-27T20:00:00Z`) = 20:00 GMT · 15:00 ET · 12:00 PT · 21:00 CET · 23:30 Tehran.
The next channel slot after episode 2 (Fri 25 Dec), in playlist order; the quiet Sunday evening between Christmas and New
Year suits a slow, contemplative episode. Upload private and schedule (`publishAt`).
Next in the playlist: episode 4, *What Medieval Villagers Ate Through the Year*, Mon 28 Dec 2026 20:00 UTC.

Shorts: not required for calm episodes (PRINCIPLES #21 scope note).
