# How Medieval Peasants Got Through the Long Winter Nights — Mazda Podcast publish plan

**Mazda Podcast · calm night-time history** (format: PRINCIPLES.md, "Mazda Podcast channel theme: calm night-time history", 2026-12-21).
Episode 2 of the playlist **Calm Medieval Life | History for Bedtime** (`playlists/calm-medieval-life.yaml`). The same English
village as episode 1, now in January, after the twelve days: the early dark, firewood and the right to gather it, rushlights,
tallow and the curfew, spinning and threshing, Robin Hood rhymes, an Exeter Book riddle and merrills, and the evenings
slowly stretching toward Candlemas. Searched topic in the dark weeks after Christmas ("how did medieval people spend winter",
"medieval winter nights", "what did peasants do in winter").

Status (2026-12-22): script fact-checked (`FACT-AUDIT.md`, F1–F17, 7 wording fixes), 32 beats / 1,482 words, est. **14:27**
at 110 wpm incl. pauses (≤ 15:00), 5 calm chapters; `video.yaml` lint **0 errors, 0 warnings** (calm cinema rules);
prompter (LTR); 32 stills + contact sheet + slides PDF (0 QA flags); 3 calm thumbnails; music wired (`music:` in video.yaml);
licence, date and origin for every picture and clip in `img/LICENSES.md`. **Next: record the narration**
(`RECORDING-CHECKLIST.md`), then finish with the music bed and publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (32 beats, 1,482 words, F-numbers → FACT-AUDIT) |
| `process/visuals.py` | The picture: 2–3 shots per beat with slow eased moves, ambient life, transitions, chapter cards |
| `process/gen_en.py` | Builds `video.yaml` (incl. `music:` and `sources:`), `script.md`, `prompter/` |
| `process/images.py` + `image_jobs.py` | Fetches and grades the 10 new Commons pictures (+ `img/hd/`), writes `image_meta.json` |
| `process/licenses.py` | Writes `img/LICENSES.md` (shared pictures logged as in episode 1, new ones from the Commons record) |
| `video.yaml` | The deck: theme `mazda-media`, presenter hidden, `edit_style: calm`, film grain, chapter cards only |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `FACT-AUDIT.md` | Every claim → source URL, verified / softened, beat map |
| `RECORDING-CHECKLIST.md` | How to read it (slow, soft, low) and keep it ≤ 15:00 |
| `preview/contact-sheet.jpg` | 32 rendered stills (`khordegir stills`) |
| `exports/medieval-winter-nights-en-slides.pdf` | 32-page stills PDF |
| `thumbnails/` | 3 thumbnails (1280×720, `.jpg` kept in git, `.png` regenerated) + `make_thumbs.py` + `preview-320.jpg` (phone-size check) |
| `img/` + `img/LICENSES.md` | 27 graded pictures (17 shared with episode 1, 10 new), 6 high-resolution versions, 4 muted PD/CC clips |

## 1. Title
**Pick: How Medieval Peasants Got Through the Long Winter Nights | Calm History for Bedtime** (85 chars; the playlist's planned title).
It answers a question people type, promises a gentle "how" rather than a shock, and keeps the channel's required suffix.

Alternatives (YouTube Test & compare; all in the required format, all supported by the audit):
1. Long Winter Nights in a Medieval Village | Calm History for Bedtime (68) ← pair with thumbnail A
2. A Medieval Winter Evening by Firelight | Calm History for Bedtime (65) ← pair with thumbnail B
3. Sixteen Hours of Night: Winter in the Middle Ages | Calm History for Bedtime (77) ← pair with thumbnail C
4. Rushlights, Riddles and Robin Hood: A Medieval Winter | Calm History for Bedtime (80)

Avoid: "survived", "brutal", "freezing to death", "dark ages", "what they did in the dark"; any line about sleep or the night
being for sleeping (channel rule); "the curfew was the Conqueror's law" (a later tradition, not in the script).

## 2. Thumbnails (1280×720; checked at 320×180 in `thumbnails/preview-320.jpg`)
Calm rules applied: warm, dim grade; brand gold #D4A52A and cream on charcoal #0A0E15; ≤ 4 words; no red pills, outlines,
arrows or shock faces; small Mazda Podcast flame mark; no overclaim.
- **A: "Medieval · Long Winter Nights"** (`thumbnails/thumb-A-long-winter-nights.jpg`) ← **RECOMMENDED**. Bruegel's snowy
  village roofs with chimney smoke (*Hunters in the Snow*, 1565) beside the title on charcoal. Same layout as episode 1's
  recommended thumbnail, so the playlist reads as a series on the channel page; the words say exactly what the video is.
- B: "By Firelight" (`thumb-B-by-firelight.jpg`): the Limbourg brothers' February, a family warming themselves at the fire
  in a snowy farmyard, full-bleed. Warmest image; the same painting as episode 1's thumbnail, so test it second.
- C: "Sixteen Hours of Night" (`thumb-C-sixteen-hours.jpg`): Hound Tor in snow with a rushlight-holder inset. The most
  curious of the three (true: F1); test with alternative title 3.

## 3. Description (≈ 3,900 characters; YouTube max 5,000)
```
Come in, and find a place near the fire. Tonight we return to an English village, some six or seven hundred years ago, in the deep of January. The Christmas feast is over, the light goes before four, and the night lasts for about sixteen hours. How did people fill those long, dark evenings? With a fire kept alive, a little light, busy hands, old stories and a game scratched in stone.

Every custom in this story comes from records, archaeology and books of the time. Where the records are thin, the story says so.

Part of the playlist "Calm Medieval Life | History for Bedtime": calm stories of everyday life in the Middle Ages, one episode at a time.

Chapters
00:00 The early dark
03:32 Fire and light
06:38 Work by the hearth
09:34 Stories and games
12:41 Toward the light

Sources
- English Heritage, History of Hound Tor Deserted Medieval Village: https://www.english-heritage.org.uk/visit/places/hound-tor-deserted-medieval-village/history
- Historic England, Heritage Gateway, Building 1, Houndtor (MDV70771): https://historicengland.org.uk/listing/heritage-gateway/results/record/c39bc47e-3b72-4a06-9863-681629e456a2/MDV70771
- C. Dyer, The material world of English peasants, AgHR 62 (2014): https://bahs.org.uk/AGHR/PDFS/ARTICLES/62_1_Dyer.pdf
- English Heritage, The illuminating history of lighting: https://www.english-heritage.org.uk/visit/inspire-me/blog/blog-posts/history-of-lighting
- History Today, Custom, Crime and Conflict in the English Woodland: https://www.historytoday.com/archive/custom-crime-and-conflict-english-woodland
- Wordorigins, by hook or by crook: https://www.wordorigins.org/big-list-entries/hook-or-by-crook
- British Library, Women at work (Luttrell Psalter f. 193r): https://blogs.bl.uk/digitisedmanuscripts/2024/11/women-at-work.html
- D. A. Hinton, Barns, granaries and security, Journal of Medieval History 49 (2023): https://www.tandfonline.com/doi/abs/10.1080/03044181.2023.2253677
- H. La Poutré, The contribution of legumes to the diet of English peasants, AgHR 63 (2015): https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/63_1_LaPoutre.pdf
- International Robin Hood Bibliography, Piers Plowman (1377): https://www.irhb.org/w/index.php/1377_-_Langland,_William_-_Piers_Plowman
- The Riddle Ages (University of Birmingham), Exeter Riddles 68 and 69: https://theriddleages.bham.ac.uk/riddles/post/exeter-riddles-68-and-69/
- English Heritage, 2,000 Years of Board Games: https://www.english-heritage.org.uk/learn/histories/board-games
- Digital Medievalist, The Labors of January: https://www.digitalmedievalist.com/things/manuscripts/books-of-hours/labors-of-the-months/the-labors-of-january/
- The Met, Getting Warm: https://blog.metmuseum.org/cloistersgardens/2010/02/19/getting-warm
- timeanddate.com, London sunrise and sunset: https://www.timeanddate.com/sun/uk/london

Images: Pieter Bruegel the Elder, The Hunters in the Snow (1565, Kunsthistorisches Museum, Vienna; public domain); Très Riches Heures du duc de Berry (c. 1411–16 and later, Musée Condé, Chantilly; public domain); Luttrell Psalter (c. 1325–35) and The Golf Book (c. 1520–30), British Library (CC0); Grimani Breviary (c. 1490–1510, Biblioteca Marciana; public domain); Tacuinum Sanitatis (late 14th century; public domain); Exeter Book (Exeter Cathedral Library; public domain); Piers Plowman manuscript page (CC0); rushlight holder, The Metropolitan Museum of Art (CC0). Photos via Wikimedia Commons: Hound Tor in winter, after Herbythyme (CC BY-SA 3.0); Hound Tor longhouses by Nenniu (CC BY-SA 3.0); Rocca San Silvestro merrills board by LepoRello (CC BY-SA 3.0); Icicles on the thatch by Virginia Knight (CC BY-SA 2.0); Bayleaf Farmstead by A J Paxton (CC BY-SA 2.0); Frosty field near Bolton by yorkshirelad (CC BY-SA 2.0); Ivy with rime by Uoaei1 (CC BY-SA 4.0). Video via Wikimedia Commons: Valley Forge Yule Log by Gregory Purifoy, National Park Service (public domain); Candles by Pixelmaniac pictures (public domain); Candle by Bautsch (CC0); Snowfall by Cody Logan (CC BY 3.0).

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.

Mazda Podcast: calm stories from history, told slowly.

#history #medieval #calmhistory
```
Chapters follow `script.md` (110 wpm estimate incl. pauses; total 14:27). **Re-time them from the real take** before
publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s), and keep the total ≤ 15:00.

## 4. Tags
calm history, history for bedtime, history stories, relaxing history, medieval winter, medieval life, medieval peasants, middle ages, medieval england, winter nights history, rushlight, tallow candles, medieval longhouse, hound tor, spinning wheel history, luttrell psalter, piers plowman, robin hood history, exeter book riddles, nine men's morris, medieval village life, calm stories, mazda podcast

## 5. Pinned comment
> Thank you for spending a long winter evening in the village with us. 🕯️ A rushlight about as long as your arm burned for roughly half an hour, so every evening was measured in small flames. Which would you have spent your winter nights on: a game of merrills, an old riddle, or a rhyme of Robin Hood?

## 6. Music
Same bed as episode 1, for one sound across the playlist: **"Too Brief A Time To Be Anything" by HoliznaCC0**, album
*Space, Sleep, Meditation*, Free Music Archive, **CC0 1.0** (credited anyway). Source:
https://freemusicarchive.org/music/holiznacc0/space-sleep-meditation/too-brief-a-time-to-be-anything/ — bundled as
`sleep-ambient-drift-cc0` (`khordegir/assets/music/`, verified in episode 1's PLAN §6). Wired in `video.yaml` → `music:`
(level -14 dB re -16 LUFS ≈ -30 LUFS bed, no ducking, 5 s fade-in, 10 s fade-out). Finish command:
`python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`
(or Studio → Export profile "Sleep Stories", track "Too Brief A Time To Be Anything"). The 15:00 bed covers 14:27 without looping.

## 7. Publish date
**Friday 25 December 2026, 20:00 UTC** (`2026-12-25T20:00:00Z`) = 20:00 GMT · 15:00 ET · 12:00 PT · 21:00 CET · 23:30 Tehran.
Why: the first free channel slot after episode 1 (Wed 23 Dec), in playlist order; Christmas evening is when people look for
something quiet after the day, and the episode opens "the Christmas feast is over", so it follows episode 1 naturally
and keeps gathering views through the dark weeks to Candlemas (2 Feb). Upload private and schedule (`publishAt`).
Next in the playlist: episode 3, *A Quiet Day Inside a Medieval Monastery*, Sun 27 Dec 2026 20:00 UTC.

Shorts: not required for calm episodes (PRINCIPLES #21 scope note).
