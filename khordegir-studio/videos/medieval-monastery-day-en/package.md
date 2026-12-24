# A Day Inside a Medieval Monastery — Mazda Media publish package

**Mazda Media · calm night-time history** (format: PRINCIPLES.md, "Mazda Media channel theme: calm night-time history", 2026-12-21).
One winter day at Rievaulx Abbey (North Yorkshire) in the 1160s, under the Rule of St Benedict: the night bell and the night
stair, Vigils and Lauds, the chapter house, reading in the cloister, work, the warming house, one silent meal with a reader and
hand signs, Vespers, Compline and the silence after it. Episode 2 of the playlist *Calm Medieval Life | History for Bedtime*.

Status (2026-12-24): script fact-checked (`FACT-AUDIT.md`, F1–F31), **34 beats / 1,412 words, est. 13:55** at 110 wpm incl.
pauses (≤ 15:00), 5 calm chapters; `video.yaml` lint **0 errors / 0 warnings** (`lint` and `lint --fit`); calm cinema edit (`edit_style: calm`, 75 shots, 2–3 per beat, chapter cards, ambient life); 34 stills, 0 QA flags
(`preview/contact-sheet.jpg`); 3 thumbnails; **43 real public-domain / CC pictures (+ 2880 px versions in img/hd/), 0 AI**, all made by `khordegir generate` from
`generate.yaml` with one calm grade; music wired (`music:` in video.yaml). **Next: record the narration**, finish with the
music command below, then publish (`python3 -m khordegir publish videos/medieval-monastery-day-en --dry-run` first).

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (34 beats, F-numbers → FACT-AUDIT) |
| `process/gen_en.py` | Builds `video.yaml` (incl. `music:`, `youtube:`, `sources:`), `script.md`, `prompter/` |
| `generate.yaml` | Every picture (Commons file, crop, beat) + `grade: calm`; `python3 -m khordegir generate videos/medieval-monastery-day-en` |
| `video.yaml` | The deck: theme `mazda-media`, presenter hidden, `edit_style: calm` (2–3 slow-moving shots per beat, gentle dissolves, ambient life, chapter cards), film grain |
| `script.md`, `prompter/` | Readable script with timestamps; teleprompter files |
| `FACT-AUDIT.md` | Every claim → source URL |
| `metadata.json` | Titles, description, chapters, tags, Shorts, end screen, pinned comment |
| `thumbnails/` | 3 thumbnails (1280×720) + `make_thumbs.py` + `preview-320.png`; `thumbnail.jpg` = A |
| `img/` + `img/LICENSES.md` | 34 graded pictures; author, licence, source page for each |

## 1. Titles (≤ 60 characters, channel pattern)
**Pick: A Day Inside a Medieval Monastery | Calm History for Bedtime** (60 chars) — plain, searched wording ("medieval monastery", "monk daily life").
Alternatives (Test & compare):
1. How Medieval Monks Lived | Calm History for Bedtime (51)
2. A Winter Day in a Medieval Abbey | Calm History for Bedtime (59)
3. Silence, Bells and Candlelight | Calm History for Bedtime (57)

Avoid: "secret", "shocking", "brutal", "you won't believe"; anything implying every picture is Rievaulx.

## 2. Thumbnails (1280×720; checked at 320×180 in `thumbnails/preview-320.png`)
- **A: "A Monk's Winter Day"** (`thumb-A-monks-winter-day.png`, = `thumbnail.jpg`) ← **RECOMMENDED**. The real 13th-century night
  stair at Hexham rising into the dark; four words, gold on charcoal, reads at phone size.
- B: "Inside a Monastery" — Rievaulx in its valley on a winter afternoon.
- C: "Silence & Bells" — Eadwine the scribe (c. 1160–70) over the warming-room hearth.

## 3. Description
```
Welcome to Mazda Media. Settle in, get comfortable, and join me for a calm story from history.

Tonight we spend one winter day at Rievaulx Abbey, in a quiet Yorkshire valley, in the 1160s: the bell in the small hours, the night stair down into the dark church, psalms in the choir, the daily chapter meeting, slow reading in the cloister, a fire in the warming house from November to Good Friday, one late meal eaten in silence with a reader at the pulpit and a sign language for bread and fish, and the deep quiet after Compline.

Every detail comes from the Rule of Saint Benedict and from the records of English Cistercian abbeys. Where a detail belongs to another abbey (the night stair at Hexham, the fireplaces at Fountains, the sign list from Canterbury), the story says so.

Chapters
00:00 The valley
02:10 Before the dawn
04:53 Morning in the cloister
08:57 Fire and bread
11:48 The quiet hours

Sources
- The Rule of St Benedict, tr. L. J. Doyle: https://www.gutenberg.org/ebooks/50040
- English Heritage, Rievaulx Abbey Teachers' Kit: https://www.english-heritage.org.uk/siteassets/home/visit/places-to-visit/rievaulx-abbey/schools/accordion-items/rievaulx_abbey_teachers_kit.pdf
- Cistercians in Yorkshire, Fountains Abbey warming house: https://www.dhi.ac.uk/blogs/cistercians/fountains-abbey/buildings/warming-house
- Cistercians in Yorkshire, The Cistercian Order: https://www.dhi.ac.uk/cistercians/cistercian_life/the_cistercians/index.php
- Hexham Abbey, The Night Stair: https://hexhamabbey.org.uk/night-stair
- A. Hamilton Thompson, English Monasteries (1913): https://www.gutenberg.org/cache/epub/49832/pg49832-images.html
- Monasteriales Indicia (the Old English monastic sign list): https://signa.kub.cz/rukopisy/21
- Westminster Abbey, The Benedictine monastery: https://www.westminster-abbey.org/history/explore-our-history/benedictine-monastery

If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.

#history #calmhistory #historystories

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.
```
Chapters are estimates at 110 wpm (total 13:55). **Re-time them from the real take** before publishing.

## 4. Tags
calm history, history for bedtime, history stories, relaxing history, medieval monastery, medieval monks, monastic life, rievaulx abbey, cistercian monks, rule of saint benedict, middle ages, medieval history, monk daily life, medieval england, mazda media

## 5. Pinned comment
> Thank you for spending a winter day at Rievaulx with us. Which part of the monks' day would you keep: the quiet reading in the cloister, the fire in the warming house, or the deep silence after Compline?

## 6. End screen (last 20 s)
1. *What Christmas Was Really Like for Medieval Peasants* (videos/medieval-christmas-en) — the same quiet medieval world, one winter earlier in the year.
2. Playlist *Calm Medieval Life | History for Bedtime*. Plus the subscribe element (the closing line invites it gently).

## 7. Shorts (9:16, `python3 -m khordegir shorts videos/medieval-monastery-day-en`)
- beats 8–8 (~33 s): **The 800-year-old stairs monks walked in the dark** — caption: THE NIGHT STAIR
- beats 23–24 (~46 s): **The only fire medieval monks could sit by** — caption: ONE FIRE, ALL WINTER
- beats 28–29 (~52 s): **Medieval monks had their own sign language** — caption: FISH, BREAD, HONEY: IN SIGNS

## 8. Music
"Too Brief A Time To Be Anything" by HoliznaCC0 (FMA, CC0 1.0) = bundled `sleep-ambient-drift-cc0` (15:00 bed covers 13:55).
Finish: `python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`

## 9. Publish
Slot **Fri 25 Dec 2026, 20:00 UTC** (`youtube.publish_at`; the next free calm slot after the medieval Christmas episode on
Wed 23 Dec). Playlist `calm-medieval-life`, position 2. Not synthetic media (no AI pictures).
