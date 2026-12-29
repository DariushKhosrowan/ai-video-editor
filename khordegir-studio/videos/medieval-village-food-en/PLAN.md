# What Medieval Villagers Ate Through the Year — Mazda Podcast publish plan

**Mazda Podcast · calm night-time history** (format: PRINCIPLES.md, "Mazda Podcast channel theme: calm night-time history", 2026-12-21).
Episode 4 of the playlist **Calm Medieval Life | History for Bedtime** (`playlists/calm-medieval-life.yaml`). The same English
village as episodes 1–2, followed through one year of meals: bread from the mill, the pottage pot of oats, peas and leeks,
fresh ale brewed every few days, fish days and Lent, the lord's harvest meals (Lawling, Sedgeford), and Martinmas. Searched
topic ("what did medieval peasants eat", "medieval food", "medieval diet").

Status (2026-12-22): script fact-checked (`FACT-AUDIT.md`, F1–F22), 34 beats / 1,419 words, est. **13:59** at 110 wpm incl.
pauses (≤ 15:00), 5 calm chapters; `video.yaml` lint **0 errors, 0 warnings**; prompter (LTR); 34 stills + contact sheet +
slides PDF (0 QA flags); 3 calm thumbnails; music wired; licence, date and origin for every picture and clip in
`img/LICENSES.md`. **Next: record the narration** (`RECORDING-CHECKLIST.md`), then finish with the music bed and publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (34 beats, 1,419 words, F-numbers → FACT-AUDIT) |
| `process/visuals.py` | The picture: 2–3 shots per beat with slow eased moves, ambient life, transitions, chapter cards |
| `process/gen_en.py` | Builds `video.yaml` (incl. `music:` and `sources:`), `script.md`, `prompter/` |
| `process/images.py` + `image_jobs.py` | Fetches and grades the 10 new Commons pictures (+ `img/hd/`), writes `image_meta.json` |
| `process/licenses.py` | Writes `img/LICENSES.md` (shared pictures logged as in episode 1, new ones from the Commons record) |
| `video.yaml` · `script.md` · `prompter/` | Deck (`edit_style: calm`), readable script with timestamps, teleprompter |
| `FACT-AUDIT.md` · `RECORDING-CHECKLIST.md` | Every claim → source URL; how to read it and keep it ≤ 15:00 |
| `preview/contact-sheet.jpg` · `exports/medieval-village-food-en-slides.pdf` | 34 rendered stills, stills PDF |
| `thumbnails/` | 3 thumbnails (`.jpg` kept in git) + `make_thumbs.py` + `preview-320.jpg` |
| `img/` | 24 graded pictures (14 shared with episode 1, 10 new), 4 high-resolution versions, 2 muted PD/CC clips |

## 1. Title
**Pick: What Medieval Villagers Ate Through the Year | Calm History for Bedtime** (73 chars; the playlist's planned title).

Alternatives (YouTube Test & compare; all supported by the audit):
1. A Year of Meals in a Medieval Village | Calm History for Bedtime (65) ← pair with thumbnail A
2. What Did Medieval Peasants Really Eat? | Calm History for Bedtime (66)
3. Bread, Pottage and Ale: Medieval Food Through the Seasons | Calm History for Bedtime (84) ← pair with thumbnail C
4. Daily Bread in the Middle Ages | Calm History for Bedtime (57) ← pair with thumbnail B

Avoid: "disgusting", "they never drank water" (false, and not in the script), "starving peasants", spices or banquet imagery.

## 2. Thumbnails (1280×720; checked at 320×180 in `thumbnails/preview-320.jpg`)
- **A: "Medieval · A Year of Meals"** (`thumbnails/thumb-A-medieval-food.jpg`) ← **RECOMMENDED**. Bruegel's harvesters at
  their midday meal (*The Harvesters*, 1565) beside the title on charcoal: the series layout, warm golden field, people eating
  together, and the words match the video.
- B: "Daily Bread" (`thumb-B-daily-bread.jpg`): the Luttrell Psalter's watermill (c. 1325–35), English and of the period.
- C: "Pottage and Ale" (`thumb-C-pottage-and-ale.jpg`): Bayleaf farmstead with a Tacuinum leek-harvest inset.

## 3. Description (≈ 3,900 characters)
```
Come in, and sit down by the fire. In a small house in an English village, some six or seven hundred years ago, a pot is simmering at the edge of the hearth. What was in it, and how did it change as the year turned? Tonight we follow one village through a year of meals: bread from the mill, the pottage pot, fresh ale, fish days and Lent, the lord's harvest dinners, and the pigs fattening on acorns before Martinmas.

Everything here comes from manor records, archaeology and the work of food historians. Where the records are thin, the story says so.

Part of the playlist "Calm Medieval Life | History for Bedtime": calm stories of everyday life in the Middle Ages, one episode at a time.

Chapters
00:00 Daily bread
03:03 The pottage pot
05:52 A cup of ale
08:16 Fish days and harvest
11:37 Martinmas

Sources
- C. Dyer, Changes in diet in the late Middle Ages: the case of harvest workers, AgHR 36 (1988): https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/36n1a2.pdf
- C. Dyer, A simple food with many meanings: bread in late medieval England, JMH 49 (2023): https://www.tandfonline.com/doi/full/10.1080/03044181.2023.2250947
- H. La Poutré, The contribution of legumes to the diet of English peasants, AgHR 63 (2015): https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/63_1_LaPoutre.pdf
- J. Birrell, Peasants eating and drinking, AgHR 63 (2015): https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/63_1_Birrell.pdf
- G. Müldner and M. Richards, Fast or feast, Journal of Archaeological Science 32 (2005): https://os.pennds.org/archaeobib_filestore/pdf_articles/JAS/2005_32_1_MuklnerRichards.pdf
- M. Kowaleski, Fishing in medieval England: https://www.academia.edu/31503234/Fishing_in_Medieval_England
- R. Smith, Ale-brewing, ale-houses and ale-selling in medieval Suffolk: https://heritagecircle.onesuffolk.net/assets/Uploads/20160622Richard-Smith.pdf
- JSTOR Daily, A Pint for the Alewives: https://daily.jstor.org/a-pint-for-the-alewives/
- Fordham Medieval Sourcebook, The Assize of Bread and Beer: https://sourcebooks.fordham.edu/source/breadbeer.asp
- Bosworth-Toller Anglo-Saxon Dictionary, leác-tún: https://bosworthtoller.com/21239
- Victoria and Albert Museum, Labours of the Months: https://collections.vam.ac.uk/item/O1241625/labours-of-the-months-roundel

Images: Pieter Bruegel the Elder, The Harvesters (1565, The Metropolitan Museum of Art) and The Hunters in the Snow (1565, Kunsthistorisches Museum), public domain; Luttrell Psalter (c. 1325–35) and The Golf Book (c. 1520–30), British Library (CC0); Très Riches Heures du duc de Berry (Musée Condé, Chantilly), Grimani Breviary (Biblioteca Marciana), MS Bodley 264 (Bodleian Library) and Tacuinum Sanitatis manuscripts (late 14th century), public domain. Photos via Wikimedia Commons: Bayleaf Farmstead by A J Paxton (CC BY-SA 2.0). Video via Wikimedia Commons: Valley Forge Yule Log by Gregory Purifoy, NPS (public domain); Candle by Bautsch (CC0).

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.

Mazda Podcast: calm stories from history, told slowly.

#history #medieval #calmhistory
```
Chapters follow `script.md` (total 13:59). **Re-time them from the real take** and keep the total ≤ 15:00.

## 4. Tags
calm history, history for bedtime, history stories, relaxing history, medieval food, what did medieval peasants eat, medieval diet, pottage, medieval bread, medieval ale, alewives, fasting in the middle ages, medieval harvest, martinmas, medieval peasants, medieval village life, middle ages, food history, calm stories, mazda podcast

## 5. Pinned comment
> Thank you for sharing a year of meals in the village with us. 🥣 One manor in Essex wrote down exactly what harvest workers got: at midday a wheaten loaf, milk and cheese; in the evening ale, pottage, a platter of meat, and bread and milk with cheese. Which would you have looked forward to most: fresh bread, the pottage pot, or the harvest supper?

## 6. Music
Same bed as episodes 1–3: **"Too Brief A Time To Be Anything" by HoliznaCC0** (Free Music Archive, **CC0 1.0**), bundled as
`sleep-ambient-drift-cc0`; `music:` in video.yaml. Finish:
`python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`.

## 7. Publish date
**Monday 28 December 2026, 20:00 UTC** (`2026-12-28T20:00:00Z`) = 20:00 GMT · 15:00 ET · 12:00 PT · 21:00 CET · 23:30 Tehran.
The next channel slot after episode 3 (Sun 27 Dec), in playlist order; food history is searched most in the feasting week
between Christmas and New Year. Upload private and schedule (`publishAt`).
Next in the playlist: episode 5, *Inside a Medieval Peasant Cottage*, Wed 30 Dec 2026 20:00 UTC.

Shorts: not required for calm episodes (PRINCIPLES #21 scope note).
