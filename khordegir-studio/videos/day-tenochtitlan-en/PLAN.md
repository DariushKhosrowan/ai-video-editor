# What Was a Day Like in Tenochtitlan, the City on a Lake? — Mazda Podcast publish plan

**Mazda Podcast · A Day in the Ancient World, Episode 6** (series plan: `playlists/a-day-in-the-ancient-world.md`;
format: PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World", hook rules §4b).
One day in the Mexica capital in 1519, seen two ways: from outside, through a Spanish soldier's memory of the great market of
Tlatelolco (Bernal Díaz del Castillo, *True History*, ch. 92), and from inside, through the Mexica painters' own pages of
family life in the Codex Mendoza (c. 1541). The episode keeps asking who is telling the story.

Status (2026-12-24): script fact-checked (`FACT-AUDIT.md`, F1–F19), 30 beats / 1,543 words, est. **14:54** at 110 wpm incl.
pauses (≤ 15:00), 5 calm chapters; `video.yaml` lint **0 errors, 0 warnings** (calm cinema); prompter (LTR); 25 real
pictures (Wikimedia Commons, no AI) + 2 PD/CC0 clips, licences in `img/LICENSES.md`; 2 thumbnails; music wired.
**Next: record the narration** (`RECORDING-CHECKLIST.md`), then finish with the music bed and publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (30 beats, F-numbers → FACT-AUDIT) |
| `process/images.py` | Downloads + grades the Commons pictures into `img/` and `img/hd/` (kinds: cover, pillar, frame), writes `img/licences.json` |
| `process/visuals.py` | The camera: 2–4 shots per beat, moves, ambient life, chapter cards |
| `process/gen_en.py` | Builds `video.yaml` (with `music:` and `sources:`), `script.md`, `prompter/` (`khordegir lint` then rewrites `script.md` in the studio format, as for Ep 1) |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source URL · every picture → author, licence, date, origin |
| `thumbnail.jpg` · `thumbnails/` | Recommended thumbnail (= A) + B + `preview-320.png` + `make_thumbs.py` |

## 1. Title
**Pick: What Was a Day Like in Tenochtitlan, the City on a Lake? | Calm History** (71 chars). Series title from the plan.
Alternatives (Test & compare):
1. The Aztec Market That Amazed Visitors from Rome | Calm History (60) ← pair with thumbnail A
2. A Day in Tenochtitlan, the Aztec City on a Lake | Calm History (60) ← pair with thumbnail B
3. Aztec Daily Life, Hour by Hour | Calm History (45)

Avoid: "lost city", "secret", "brutal", "savage", "golden city", anything about sacrifice; no overclaim on population.
Note on 1: true to the source (Díaz's soldiers "had been ... in Rome" and said they had never seen such a market).

## 2. Thumbnails (1280×720, ≤ 4 words)
- **A: "A day in · Tenochtitlan"** (`thumbnails/thumb-A-a-day-in-tenochtitlan.png`, = `thumbnail.jpg`) ← **RECOMMENDED**.
  The 1524 Nuremberg map, the first European map of the city: the island, its canals and causeways in the round lake.
  Series look (gold kicker "A DAY IN" + the place).
- B: "The city · on a lake" (`thumb-B-city-on-a-lake.png`): the 1755 Leipzig engraving "Alt Mexico", the island city and
  causeways across the water.
(Made with the Pillow fallback in `make_thumbs.py`; Chromium was not available.)

## 3. Description
```
Welcome to Mazda Podcast. Settle in, get comfortable, and join me for a calm story from history.

What did people actually do all day in Tenochtitlan, the Aztec city on a lake? In November 1519 a Spanish soldier, Bernal Díaz del Castillo, walked into its great market at Tlatelolco and never forgot it: cakes made from lake algae that tasted like cheese, gold dust traded in clear feather quills, judges keeping order, and a hum of voices heard more than a league away. Tonight we follow a day on the lake, from the first canoes and the chinampa gardens to the market, the family home and the evening cup of chocolate.

For life inside the houses we turn to the Mexica painters themselves and the Codex Mendoza: a baby's naming day, children's tortilla rations counted year by year, chores, school and a wedding with the couple's cloaks tied in a knot. Along the way we keep asking who is telling the story: Díaz wrote fifty years later as one of the invaders, and the Codex was painted for the new Spanish rulers.

Chapters
00:00 A market heard a league away
02:31 Morning on the lake
05:24 The great market
08:19 A child of the lake
11:58 Evening, and what remains

Sources
- Bernal Díaz del Castillo, The True History of the Conquest of New Spain, ch. 87, 91, 92 (tr. A. P. Maudslay): https://www.fulcrum.org/concern/monographs/3n203z483
- Codex Mendoza, Bodleian Library MS. Arch. Selden. A. 1: https://digital.bodleian.ox.ac.uk/objects/2fea788e-2aa2-4f08-b6d9-648c00486220/
- Bodleian catalogue record (date, glosses, Thevet, Hakluyt, Purchas): https://medieval.bodleian.ox.ac.uk/catalog/manuscript_8834
- Hernán Cortés, Second Letter to Charles V (1520): https://sourcebooks.fordham.edu/mod/1520cortes.asp
- Digital Florentine Codex (Getty Research Institute): https://florentinecodex.getty.edu/
- 1545 Tlaxcala cacao price list: https://exhibits.library.cornell.edu/chocolate-food-of-the-gods/feature/when-money-grew-on-trees
- Tecuitlatl (spirulina) in 16th-century sources: https://quod.lib.umich.edu/m/mdia/0522508.0015.104/1:13/--aquatic-component-of-aztec-subsistence-hunters-fishers?rgn=div1;view=fulltext
- Chinampas: https://en.wikipedia.org/wiki/Chinampa
- Tenochtitlan: https://en.wikipedia.org/wiki/Tenochtitlan
- INAH, Templo Mayor Project (1978): https://templomayor.inah.gob.mx/historia/proyecto-templo-mayor

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.

Images via Wikimedia Commons: Codex Mendoza ff. 2r, 47r, 57r, 58r, 60r, 61r (Bodleian Library, public domain); Florentine Codex (Sahagún and Nahua collaborators, 1577) and Codex Tudela (Museo de América), public domain; Nuremberg map of Tenochtitlan (1524) and "Alt Mexico" (Leipzig, 1755), public domain; title page of the Historia verdadera (1632), public domain; Ola Apenes, Xochimilco (1940s), public domain. Florentine Codex in the Laurenziana by Sailko (CC BY 3.0); Tlatelolco market model, Museo Nacional de Antropología, by Wolfgang Sauber (CC BY-SA 3.0); cacao beans by Tamorlan (CC BY 3.0); Templo Mayor by Juan Carlos Fonseca Mata (CC BY-SA 4.0); Tlatelolco by Octavio Alonso Maya (CC BY-SA 3.0); Xochimilco by Emmanuel Eslava and AlanRsasG (CC BY-SA 4.0) and Feria de Productores (CC BY 2.0). Video: Candle by Bautsch (CC0); Valley Forge Yule Log, National Park Service (public domain).

A Day in the Ancient World: one ordinary day in one real place in history, told calmly. Next: medieval London.

If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.

#history #calmhistory #historystories #aztecs
```
Chapters follow `process/gen_en.py` (110 wpm estimate); **re-time them from the real take** before publishing (00:00 first, ≥ 10 s each).

## 4. Tags
calm history, history for bedtime, relaxing history, history stories, history to fall asleep to, a day in the life, tenochtitlan, aztecs, aztec daily life, mexica, aztec market, tlatelolco market, bernal diaz del castillo, codex mendoza, chinampas, xochimilco, cacao money, aztec history documentary, mexico city history, mazda podcast

## 5. Pinned comment
> Thank you for spending a day on the lake with us. 🌽 The Codex Mendoza counts children's tortillas year by year: half at three, two by thirteen. Which part of the day would you most like to have seen: the canoes at dawn, the great market, or the evening cup of chocolate?

## 6. Music
Same bed as the channel's calm episodes: **"Too Brief A Time To Be Anything" by HoliznaCC0** (FMA, CC0 1.0), bundled as
`sleep-ambient-drift-cc0` (verification in `videos/medieval-christmas-en/PLAN.md` §6). Wired in `video.yaml` → `music:`.
Finish: `python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`.

## 7. Publish date
**Monday 4 January 2027, 20:00 UTC** (23:30 Tehran, 15:00 ET): the next free channel slot (Mon/Wed/Fri/Sun 20:00 UTC,
`channel.yaml`) after Episodes 1–5 in series order (Ep 1 Sun 27 Dec → Ep 2 Mon 28 Dec → Ep 3 Wed 30 Dec → Ep 4 Fri 1 Jan →
Ep 5 Sun 3 Jan). If an earlier episode moves (Ep 3 Persepolis may be held for Nowruz) or this one is recorded first,
`khordegir publish videos/day-tenochtitlan-en --dry-run` picks the real next free slot. Upload private, publish at the slot.
Add to playlist **A Day in the Ancient World | Calm History** (`playlists/a-day-in-the-ancient-world.yaml`).

## 8. Shorts (optional)
1. "The Aztec market that amazed men who had seen Rome" (beats 1, 16): Díaz's soldiers and the hum heard a league away.
2. "Aztec children's food, counted in tortillas" (beat 19): Codex Mendoza ff. 58r–60r.
