# What Christmas Was Really Like for Medieval Peasants — Mazda Podcast publish plan

**Mazda Podcast · calm night-time history** (format: PRINCIPLES.md, "Mazda Podcast channel theme: calm night-time history", 2026-12-21).
One English village through its Christmas, c. 1300–1450: Advent, greenery, Christmas Day and the manor dinner, the twelve
days, Plough Monday and Candlemas. Searched topic in the week of Christmas ("medieval christmas", "what did peasants do at
christmas", "twelve days of christmas history").

Status (2026-12-21): script fact-checked (`FACT-AUDIT.md`, F1–F24, 8 wording fixes), 33 beats / 1,447 words, est. **14:09**
at 110 wpm incl. pauses (≤ 15:00), 5 calm chapters; `video.yaml` lint **0 errors** (4 intentional calm-format WARNs: opening
holds > 5 s, which the calm edit wants); prompter (LTR); 33 stills + contact sheets + slides PDF (0 QA flags);
3 calm thumbnails; music wired (`music:` in video.yaml); image dates/origins in `img/LICENSES.md`. **Next: record the
narration** (`RECORDING-CHECKLIST.md`), then finish with the music bed and publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (33 beats, 1,447 words, F-numbers → FACT-AUDIT) |
| `process/gen_en.py` | Builds `video.yaml` (incl. `music:` and `sources:`), `script.md`, `prompter/` |
| `video.yaml` | The deck: theme `mazda-media`, presenter hidden, soft fades, film grain, chapter titles only |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `FACT-AUDIT.md` | Every claim → source URL, verified / softened / replaced, beat map |
| `RECORDING-CHECKLIST.md` | How to read it (slow, soft, low) and keep it ≤ 15:00 |
| `preview/contact-sheet.jpg` | 33 rendered stills (`khordegir stills`, batches) |
| `preview/img-contact-sheet.jpg` | Grid of the 25 graded images in `img/` |
| `exports/medieval-christmas-en-slides.pdf` | 33-page stills PDF |
| `thumbnails/` | 3 thumbnails (1280×720) + `make_thumbs.py` + `preview-320.png` (phone-size check) |
| `img/` + `img/LICENSES.md` | 25 graded Wikimedia images + 1 thumbnail crop; licence, date and origin per file |

## 1. Title
**Pick: What Christmas Was Really Like for Medieval Peasants | Calm History for Bedtime** (79 chars).
Plain, searched wording; the story half answers a question people type; the suffix is the channel's required format.

Alternatives (YouTube Test & compare; all in the required format, all supported by the audit):
1. A Medieval Peasant's Christmas | Calm History for Bedtime (57) ← pair with thumbnail A
2. Christmas in a Medieval English Village | Calm History for Bedtime (66)
3. How Medieval Peasants Spent the Twelve Days of Christmas | Calm History for Bedtime (83) ← pair with thumbnail C
4. The Holly, the Hearth and the Plough: A Medieval Christmas | Calm History for Bedtime (85)

Avoid: "secret", "shocking", "you won't believe", "the real Yule log", "Lord of Misrule ruled the village" (the audit says he
belonged to great households and the court), and anything implying the pictures are English (most are Flemish/French).

## 2. Thumbnails (1280×720; checked at 320×180 in `thumbnails/preview-320.png`)
Calm rules applied: warm, dim grade; brand gold #D4A52A and cream on charcoal #0A0E15; ≤ 4 words; no red pills, outlines,
arrows or shock faces; small Mazda Podcast flame mark; no overclaim.
- **A: "Medieval · A Peasant's Christmas"** (`thumbnails/thumb-A-peasants-christmas.png`) ← **RECOMMENDED**. The Limbourg
  brothers' February (Très Riches Heures, c. 1412–16): a snowy farmyard, sheep in the fold, a family warming themselves
  at the fire. A real medieval picture of peasants in winter, so the image matches the words; reads clearly at phone size;
  quiet, warm and inviting rather than loud.
- B: "Christmas, Long Ago" (`thumb-B-christmas-long-ago.png`): Bruegel's Hunters in the Snow, full-bleed and dimmed. The
  most recognisable winter picture there is, but it is 1565 and Flemish, so it says "long ago" rather than "medieval".
- C: "The Twelve Days" (`thumb-C-twelve-days.png`): holly in snow with a 14th-century ring dance (MS Bodley 264) inset.
  Softest of the three; test with alternative title 3.

## 3. Description (≈ 4,100 characters; YouTube max 5,000)
```
Come in from the cold. Tonight we follow one English village, some six or seven hundred years ago, through its Christmas: the quiet weeks of Advent, holly and ivy brought in from the hedges, midnight Mass by candlelight, a dinner in the lord's hall where each tenant brought his own plate and cup, twelve days of rest, and the morning the ploughs went back to the fields.

Every custom in this story comes from records of the time: manor customs, church accounts, carols and laws. Where the records are thin, or a tradition came later (the Yule log, the mummers' plays), the story says so.

Chapters
00:00 The longest night
03:15 Getting the house ready
06:14 Christmas Day
09:24 Twelve days of rest
11:58 Back to the plough

Sources
- N. Orme, Christmas in Medieval England (Yale UP extract): https://yalebooks.co.uk/blog/christmas-in-medieval-england/
- London Museum, How did medieval Londoners celebrate Christmas?: https://www.londonmuseum.org.uk/collections/london-stories/how-did-medieval-londoners-celebrate-christmas
- English Heritage, Christmas Greenery: https://www.english-heritage.org.uk/learn/histories/christmas-greenery-history/
- English Heritage, Christmas Food the Medieval Way: https://www.english-heritage.org.uk/christmas/medieval-christmas-food
- English Heritage, The Lord of Misrule: https://www.english-heritage.org.uk/members-area/members-magazine/2021/the-lord-of-misrule
- English Heritage, The Battle Abbey Carol: https://www.english-heritage.org.uk/visit/places/1066-battle-of-hastings-abbey-and-battlefield/history-and-stories/battle-abbey-carol/
- J. Birrell, Peasants eating and drinking, AgHR 63 (2015): https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/63_1_Birrell.pdf
- C. Dyer, The material world of English peasants, AgHR 62 (2014): https://bahs.org.uk/AGHR/PDFS/ARTICLES/62_1_Dyer.pdf
- Elton (ed.), Glastonbury custumals (1891): https://archive.org/details/somersetpub05someuoft
- Cheyney (ed.), English Manorial Documents: https://archive.org/details/englishmanoriald00chey
- Laws of King Alfred (Fordham): https://sourcebooks.fordham.edu/source/560-975dooms.asp
- REED North-East, Epiphanytide in Medieval Durham: https://reed-ne.webspace.durham.ac.uk/?p=3494
- Museum of English Rural Life, Plough Monday: https://merl.reading.ac.uk/news-and-views/plough-monday
- Traditional Drama Research Group, The Mummers' Play: https://folkplay.info/about/mummers-play
- P. Millington, English Folk Plays (thesis, 2002): https://etheses.whiterose.ac.uk/13/1/MillingtonP_Thesis_with_hyperlinks.pdf
- The Met, The Holly and the Ivy: https://www.metmuseum.org/articles/medieval-garden-enclosed-holly-and-ivy
- S. Peverley, Medieval Christmas: https://sarahpeverley.com/2013/12/16/medieval-christmas/
- University of Liverpool, History of Christmas Traditions: https://news.liverpool.ac.uk/2023/12/21/the-history-of-christmas-traditions
- Reading Museum, A very medieval Christmas: https://www.readingmuseum.org.uk/very-medieval-christmas-what-was-christmas-like-medieval-reading
- Early Theatre 10.1 (2007), Henry VII's Lords of Misrule: https://doi.org/10.12745/et.10.1.744
- Wikipedia, Yule log / Plough Monday (with Hutton, Herrick)

Images: Pieter Bruegel the Elder, The Hunters in the Snow (1565, Kunsthistorisches Museum, Vienna; public domain) and The Census at Bethlehem (1566, Royal Museums of Fine Arts of Belgium, Brussels; public domain); Très Riches Heures du duc de Berry (c. 1411–16 and later, Musée Condé, Chantilly; public domain); MS Bodley 264 (c. 1338–44, Bodleian Library; public domain); Luttrell Psalter (c. 1325–35) and The Golf Book (c. 1520–30), British Library (CC0); Grimani Breviary (c. 1490–1510, Biblioteca Marciana; public domain). Photos via Wikimedia Commons: Bayleaf Farmstead by A J Paxton (CC BY-SA 2.0); Baron's Hall, Penshurst Place by Marathon (CC BY-SA 2.0); Frosty field near Bolton by yorkshirelad (CC BY-SA 2.0); Winter holly by McKay Savage (CC BY 2.0); Ivy with rime by Uoaei1 (CC BY-SA 4.0); Wharram Percy Church by HallCastleKing (CC0). Video via Wikimedia Commons: Valley Forge Yule Log by Gregory Purifoy, National Park Service (public domain); Candles by Pixelmaniac pictures (public domain); Candle by Bautsch (CC0); Snowfall by Cody Logan (CC BY 3.0).

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.

Mazda Podcast: calm stories from history, told slowly.

#history #medieval #christmas
```
Chapters follow `script.md` (110 wpm estimate incl. pauses; total 14:09). **Re-time them from the real take** before
publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s), and keep the total ≤ 15:00.

## 4. Tags
calm history, history for bedtime, history stories, relaxing history, medieval christmas, christmas history, medieval peasants, medieval england, middle ages, twelve days of christmas, history of christmas, plough monday, wassail, holly and the ivy, medieval village life, yule log history, lord of misrule, mummers, candlemas, calm stories, mazda podcast

## 5. Pinned comment
> Thank you for spending a winter evening in the village with us. 🕯️ One record from the 1200s says that if a tenant forgot to bring his bundle of firewood to the lord's Christmas dinner, his greens would be served raw. Which old custom would you keep: twelve quiet days off, holly and ivy carols, or the plough going door to door in January?

## 6. Music
**"Too Brief A Time To Be Anything" by HoliznaCC0**, album *Space, Sleep, Meditation*, Free Music Archive,
**CC0 1.0** (public domain; credit not required, credited anyway). Source page:
https://freemusicarchive.org/music/holiznacc0/space-sleep-meditation/too-brief-a-time-to-be-anything/ (licence link on the
page: https://creativecommons.org/publicdomain/zero/1.0/). Downloaded from FMA on 2026-12-21 (45:00, 256 kbps,
sha256 `161daca3…71703cd4f`); the repo's bundled `sleep-ambient-drift-cc0` (master, `khordegir/assets/music/`) is
exactly 0:20–15:20 of that file (waveform match 1.0), levelled to -18 LUFS with 3 s / 10 s fades, so no new audio file is
added here. Wired in `video.yaml` → `music:` with the "sleep" profile settings (level -14 dB re -16 LUFS ≈ -30 LUFS bed,
no ducking, 5 s fade-in, 10 s fade-out). Finish command:
`python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`
(or Studio → Export profile "Sleep Stories" and pick the track "Too Brief A Time To Be Anything"; the preset name alone
would give the default piano bed). The 15:00 bed covers the 14:09 episode without looping.

## 7. Publish date
**Wednesday 23 December 2026, 20:00 GMT** = 15:00 ET · 12:00 PT · 21:00 CET · 23:30 Tehran.
Why: the evening before Christmas Eve, when "medieval Christmas" and "twelve days of Christmas" searches peak and people
look for a quiet watch at the end of the day; 20:00 UK is a natural wind-down hour in the UK/EU and mid-afternoon in the US
(it keeps gathering views through Christmas week and the twelve days to 6 January). Community post on 6 January
(Twelfth Day) and 11 January 2027 (Plough Monday) pointing back to the episode.

Shorts: not required for calm episodes (PRINCIPLES #21 scope note).
