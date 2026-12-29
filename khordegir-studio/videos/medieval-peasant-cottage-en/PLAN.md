# Inside a Medieval Peasant Cottage: Hearth, Home and Animals — Mazda Podcast publish plan

**Mazda Podcast · calm night-time history** (format: PRINCIPLES.md, "Mazda Podcast channel theme: calm night-time history", 2026-12-21).
Episode 5 of the playlist **Calm Medieval Life | History for Bedtime** (`playlists/calm-medieval-life.yaml`). One peasant house,
its yard and its animals, room by room, as archaeology has found them: the toft and croft, the great rebuilding, crucks and
box frames, wattle and daub and thatch, the hall and its open hearth, the chamber, the brass pot and the Staxton bowls, a
child's shoe patched four times, small sheep and bantam-sized hens, the dung heap and the barn, spindle whorls and buzz bones.
Searched topic ("medieval peasant house", "what was inside a medieval house", "Wharram Percy").

Status (2026-12-22): script fact-checked (`FACT-AUDIT.md`, F1–F22), 31 beats / 1,384 words, est. **13:31** at 110 wpm incl.
pauses (≤ 15:00), 5 calm chapters; `video.yaml` lint **0 errors, 0 warnings**; prompter (LTR); 31 stills + contact sheet +
slides PDF (0 QA flags); 3 calm thumbnails; music wired; `img/LICENSES.md` complete. **Next: record the narration**
(`RECORDING-CHECKLIST.md`), then finish with the music bed and publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (31 beats, 1,384 words, F-numbers → FACT-AUDIT) |
| `process/visuals.py` | The picture: 2–3 shots per beat with slow eased moves, ambient life, transitions, chapter cards |
| `process/gen_en.py` | Builds `video.yaml` (incl. `music:` and `sources:`), `script.md`, `prompter/` |
| `process/images.py` + `image_jobs.py` · `process/licenses.py` | 10 new Commons pictures graded to the series look; `img/LICENSES.md` |
| `video.yaml` · `script.md` · `prompter/` | Deck (`edit_style: calm`), readable script with timestamps, teleprompter |
| `FACT-AUDIT.md` · `RECORDING-CHECKLIST.md` | Every claim → source URL; how to read it and keep it ≤ 15:00 |
| `preview/contact-sheet.jpg` · `exports/medieval-peasant-cottage-en-slides.pdf` | 31 rendered stills, stills PDF |
| `thumbnails/` | 3 thumbnails (`.jpg` kept in git) + `make_thumbs.py` + `preview-320.jpg` |
| `img/` | 24 graded pictures (14 shared with episode 1, 10 new), 3 high-resolution versions, 2 muted PD/CC clips |

## 1. Title
**Pick: Inside a Medieval Peasant Cottage: Hearth, Home and Animals | Calm History for Bedtime** (92 chars; the playlist's planned title; ≤ 100).

Alternatives (YouTube Test & compare; all supported by the audit):
1. Inside a Medieval Peasant Cottage | Calm History for Bedtime (61) ← pair with thumbnail A (shorter; reads fully on phones)
2. What Was Inside a Medieval Peasant's House? | Calm History for Bedtime (71)
3. A Medieval Family Home, Room by Room | Calm History for Bedtime (64) ← pair with thumbnail C
4. Timber, Clay and Thatch: A Medieval Cottage | Calm History for Bedtime (70) ← pair with thumbnail B

Avoid: "mud hut", "filthy", "squalid", "lived with animals" as a blanket claim (only some longhouses), anything about beds or sleep.

## 2. Thumbnails (1280×720; checked at 320×180 in `thumbnails/preview-320.jpg`)
- **A: "Medieval · Inside the Cottage"** (`thumbnails/thumb-A-peasant-cottage.jpg`) ← **RECOMMENDED**. The Limbourg brothers'
  February: a peasant house drawn cut open, the family by the hearth, sheep and beehives in the snowy yard. A real medieval
  picture of exactly this subject, in the series layout.
- B: "Hearth and Home" (`thumb-B-hearth-and-home.jpg`): a thatched cruck-framed cottage at Upton Magna (a surviving later
  building, so B says "home", not "medieval").
- C: "A Family Home" (`thumb-C-a-family-home.jpg`): the Wharram Percy valley with the Luttrell Psalter sheep pen inset.

## 3. Description (≈ 3,500 characters)
```
Come in, and close the door behind you. Tonight we step inside a peasant house in an English village, some six or seven hundred years ago, and look slowly, room by room: the timber frame and the thatch, the hall with its open hearth, the quiet chamber, the brass pot by the fire, the animals in the yard, and the small things a family left behind.

Almost everything here comes from archaeology: the excavated houses of deserted villages such as Wharram Percy in Yorkshire and Hound Tor on Dartmoor. Where the evidence is thin, the story says so.

Part of the playlist "Calm Medieval Life | History for Bedtime": calm stories of everyday life in the Middle Ages, one episode at a time.

Chapters
00:00 A house in its yard
02:44 Timber, clay and thatch
05:27 The hall and the chamber
08:23 The animals
10:40 Evening at home

Sources
- C. Dyer, The material world of English peasants, 1200–1540, Agricultural History Review 62 (2014): https://bahs.org.uk/AGHR/PDFS/ARTICLES/62_1_Dyer.pdf
- English Heritage, History of Wharram Percy Deserted Medieval Village: https://www.english-heritage.org.uk/visit/places/wharram-percy-deserted-medieval-village/history/
- English Heritage, History of Hound Tor Deserted Medieval Village: https://www.english-heritage.org.uk/visit/places/hound-tor-deserted-medieval-village/history
- Dartmoor National Park, Medieval longhouses: https://www.dartmoor.gov.uk/wildlife-and-heritage/dartmoor-story/dartmoor-story-pages/shaped/moor-medieval

Images: Très Riches Heures du duc de Berry, February (c. 1412–16, Musée Condé, Chantilly), Pieter Bruegel the Elder, The Hunters in the Snow and The Census at Bethlehem (1565–66), public domain; Luttrell Psalter (c. 1325–35) and The Golf Book (c. 1520–30), British Library (CC0). Photos via Wikimedia Commons: Wharram Percy by T Eyre, Gordon Hatton and Richard Croft (CC BY-SA 2.0); Wharram Percy Church by HallCastleKing (CC0); Hound Tor longhouse by Nenniu (CC BY-SA 3.0); Cruck Cottage, Upton Magna by Richard Law (CC BY-SA 2.0); Wattle and daub by MrPanyGoff (CC BY-SA 3.0); Bayleaf Farmstead by A J Paxton (CC BY-SA 2.0); Frosty field near Bolton by yorkshirelad (CC BY-SA 2.0); medieval key (York Museums Trust / PAS, CC BY 2.0) and spindle whorl (National Museums Liverpool / PAS, CC BY-SA 4.0); medieval jug by Maggie Jones (public domain). Video via Wikimedia Commons: Valley Forge Yule Log by Gregory Purifoy, NPS (public domain); Candle by Bautsch (CC0).

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.

Mazda Podcast: calm stories from history, told slowly.

#history #medieval #calmhistory
```
Chapters follow `script.md` (total 13:31). **Re-time them from the real take** and keep the total ≤ 15:00.

## 4. Tags
calm history, history for bedtime, history stories, relaxing history, medieval house, medieval peasant house, medieval cottage, inside a medieval house, wharram percy, deserted medieval village, hound tor, longhouse, cruck frame, wattle and daub, medieval peasants, medieval village life, middle ages, archaeology, calm stories, mazda podcast

## 5. Pinned comment
> Thank you for stepping inside with us. 🏡 At Wharram Percy, archaeologists found a child's goat-skin shoe in the village pond that had been patched four separate times. Which small find from the cottage would you most like to hold: the key, the spindle whorl, or a humming buzz bone?

## 6. Music
Same bed as episodes 1–4: **"Too Brief A Time To Be Anything" by HoliznaCC0** (Free Music Archive, **CC0 1.0**), bundled as
`sleep-ambient-drift-cc0`; `music:` in video.yaml. Finish:
`python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`.

## 7. Publish date
**Wednesday 30 December 2026, 20:00 UTC** (`2026-12-30T20:00:00Z`) = 20:00 GMT · 15:00 ET · 12:00 PT · 21:00 CET · 23:30 Tehran.
The next channel slot after episode 4 (Mon 28 Dec), in playlist order; it closes the playlist's first run before New Year.
Upload private and schedule (`publishAt`). This is the last episode the playlist lists; the next free slot is Fri 1 Jan 2027.

Shorts: not required for calm episodes (PRINCIPLES #21 scope note).
