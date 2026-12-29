# What Was Winter Like in a Viking Longhouse? — Mazda Podcast publish plan

**Mazda Podcast · A Day in the Ancient World, Episode 4** (series plan: `playlists/a-day-in-the-ancient-world.md`;
format: PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World", hook rules §4b).
One midwinter day in the Viking north, around 900, in a longhouse on the coast of Hålogaland, where the sun does not rise for weeks. One real Norseman speaks for himself: **Ohthere**, whose account to King Alfred (c. 890) survives in the Old English Orosius (600 reindeer, 20 pigs, the Sami tax, the walrus teeth he brought the king). The house comes from archaeology (Borg in Lofoten, Stöng in Iceland, Danish and Swedish museum evidence); the evening from the **Hávamál**'s guest-verses ("Fire he needs who with frozen knees…"); the outsider's eye from **Ibn Fadlan** (922). Shape (distinct from Eps 1–3, 6): the day starts in the dark and barely gets light; a single voice from the edge of the world, and a poem.

Status (2026-12-24): script fact-checked (`FACT-AUDIT.md`, F1–F14), 33 beats / 1,483 words, est. **14:19** at 110 wpm incl. pauses (≤ 15:00), 5 chapters; `video.yaml` lint **0 errors, 0 warnings** (calm cinema) with a complete `youtube:` block; prompter (LTR); 28 real pictures (Wikimedia Commons, no AI) + 2 PD/CC0 clips, licences in `img/LICENSES.md`; 2 thumbnails; music wired. **Next: pick a hook (HANDOFF.md), record the narration** (`RECORDING-CHECKLIST.md`), then finish with the music bed and publish.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (33 beats, F-numbers → FACT-AUDIT, open loops listed in the docstring) |
| `process/images.py` | Downloads + grades the Commons pictures into `img/` and `img/hd/` (kinds: cover, pillar, frame), writes `img/licences.json` |
| `process/visuals.py` | The camera: 2–3 shots per beat, moves, ambient life, chapter cards |
| `process/gen_en.py` | Builds `video.yaml` (with `music:`, `sources:` and the `youtube:` block), `script.md`, `prompter/` |
| `FACT-AUDIT.md` · `img/LICENSES.md` | Every claim → source URL · every picture → author, licence, date, origin (incl. the stand-in note) |
| `thumbnail.jpg` · `thumbnails/` | Recommended thumbnail (= A) + B + `preview-320.png` + `make_thumbs.py` |

## 1. Title
**Pick: What Was Winter Like in a Viking Longhouse? | Calm History** (58 chars). Series title from the plan.
Alternatives (Test & compare; all in `youtube.alternate_titles`):
1. The Viking Who Told a King About His Reindeer | Calm History
2. Fire for Frozen Knees: A Winter Day in a Viking Longhouse | Calm History
3. How Did the Vikings Survive Winter? | Calm History
4. A Day in the Viking North, Where the Sun Never Rose | Calm History

Avoid: horned helmets, "bloodthirsty raiders", "cursed", Ibn Fadlan's funeral scene, and any claim that the reconstructions are original Viking buildings.

## 2. Thumbnails (1280×720, ≤ 4 words)
- **A: "Viking winter · Fire for frozen knees"** (`thumbnails/thumb-A-fire-for-frozen-knees.png`, = `thumbnail.jpg`) ← **RECOMMENDED**. The reconstructed chieftain's longhouse at Borg; the Hávamál line the episode turns on.
- B: "The far north · 600 reindeer" (`thumb-B-600-reindeer.png`): Tromsø in the midday polar twilight; pairs with Hook 1 and alternate title 1.
(Made with the Pillow fallback in `make_thumbs.py`; Chromium was not available.)

## 3. Description
```
Welcome to Mazda Podcast. Settle in, get comfortable, and join me for a calm story from history.

Around the year 890, a Norwegian named Ohthere told Alfred, king of the English, that he lived further north than any other Norseman. He owned 600 tame reindeer but only 20 cattle, 20 sheep and 20 pigs, and the king's scholars wrote his words down in Old English.

Tonight we spend a winter day in the Viking north, where around midwinter the sun does not rise for weeks: the longhouse with its long fire, benches and cattle under the same roof, the chieftain's hall at Borg in Lofoten, the skyr vats of Stöng in Iceland, the loom, the game of hnefatafl, the midwinter feast, the Hávamál's rules for a guest who comes in with frozen knees, Ibn Fadlan's outsider's eye, and what Ohthere carried all the way to the king.

A note on pictures: the longhouses shown are modern reconstructions built on excavated sites (Borg, Stöng, Hedeby); the illustration of the stranger at the door is W. G. Collingwood's (1908).

Chapters
0:00 A man from the far north
2:27 The day that never dawns
4:55 Fire, food and the loom
7:44 The stranger at the door
10:27 Words that never die

Sources
- Wikipedia, Ohthere of Hålogaland (his account in the Old English Orosius, after Thorpe 1900: reindeer, cattle, Sami tax, walrus teeth, the voyage north, manuscripts): https://en.wikipedia.org/wiki/Ohthere_of_H%C3%A5logaland
- Hávamál, tr. H. A. Bellows, The Poetic Edda (1936), at sacred-texts: https://sacred-texts.com/neu/poe/poe04.htm
- Wikipedia, Hávamál (date estimate 900-1000, Codex Regius, guest's section): https://en.wikipedia.org/wiki/H%C3%A1vam%C3%A1l
- Wikipedia, Codex Regius (1270s, 45 vellum leaves, 1662 gift to Frederick III, return 21 April 1971): https://en.wikipedia.org/wiki/Codex_Regius
- National Museum of Denmark, Viking homes (long fireplace, plank beds, animals at one end, no chimneys or windows): https://en.natmus.dk/historical-knowledge/denmark/prehistoric-period-until-1050-ad/the-viking-age/the-people/viking-homes/
- Hurstwic, Longhouses in the Viking Age (benches, smoke holes, box-beds): https://www.hurstwic.com/history/articles/daily_living/text/longhouse.htm
- Hurstwic, Turf Houses in the Viking Age (Stöng, Hekla 1104, skyr vats): https://www.hurstwic.com/history/articles/daily_living/text/Turf_Houses.htm
- Swedish History Museum, The Viking World: Dark - but warm and colourful (lamps, torches, benches, warp-weighted loom): https://vikingar.historiska.se/objects.php?e=no&l=en&showcase=89746b11-7de6-4711-8288-c096ef1b36ff
- Wikipedia, Lofotr Viking Museum (the chieftain's house at Borg, 83 m): https://en.wikipedia.org/wiki/Lofotr_Viking_Museum
- Wikipedia, Þjóðveldisbærinn Stöng (reconstruction, Hekla 1104): https://en.wikipedia.org/wiki/%C3%9Ej%C3%B3%C3%B0veldisb%C3%A6rinn_St%C3%B6ng
- Wikipedia, Polar night (Tromsø, about 1 December to 10 January): https://en.wikipedia.org/wiki/Polar_night
- Wikipedia, Tafl games (hnefatafl; pieces from Birka): https://en.wikipedia.org/wiki/Tafl_games
- Wikipedia, Yule (Hákonar saga góða: midwinter night, three days): https://en.wikipedia.org/wiki/Yule
- Wikipedia, Ahmad ibn Fadlan (922, the Rus on the Volga): https://en.wikipedia.org/wiki/Ahmad_ibn_Fadlan

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.

Images via Wikimedia Commons: British Library, Cotton Tiberius B i (public domain); B. Thorpe's edition (1900); Codex Regius (public domain); W. G. Collingwood, The Stranger at the Door (1908, public domain); Ibn Fadlan manuscript, Mashhad (public domain); silver penny of Alfred, CNG (CC BY-SA 2.5); Tromsø by Osopolar (CC BY-SA 3.0); polar night by Algkalv (CC BY 3.0); J. C. Dahl, Megalith Grave in Winter (public domain); Sami photographs, National Library of Norway (CC BY 2.0) and Granbergs (public domain); walrus by Nixette (CC BY-SA 4.0); walrus skull by Mike Peel (CC BY-SA 2.0 UK); Lofotr Viking Museum by Gerd Eichmann (CC BY-SA 4.0), Brage Aronsen (CC BY-SA 4.0), Jon Olav Eikenes (CC BY 2.0) and Finn Bjørklid (CC BY-SA 4.0); Stöng reconstruction by Thomas Ormston (CC BY-SA 3.0) and Gernot Keller (CC BY 3.0); loom at Hedeby by Kai-Erik Ballak (CC BY-SA 3.0); loom drawing, Alfred Barlow 1878 (public domain); Birka game pieces, picture stones and clothing, Swedish History Museum, by Berig (CC BY-SA 4.0) and the museum (CC BY 2.5). Video: Candle by Bautsch (CC0); Valley Forge Yule Log, National Park Service (public domain).

A Day in the Ancient World: one ordinary day in one real place in history, told calmly. Next: Edo, the city that became Tokyo.

If you enjoyed this quiet walk through the past, you are warmly welcome to subscribe for the next story.

#history #calmhistory #historystories #vikings #norsehistory
```
Chapters follow `process/gen_en.py` (110 wpm estimate); **re-time them from the real take** before publishing (00:00 first, ≥ 10 s each),
in `process/gen_en.py` output → `video.yaml youtube.chapters` and here.

## 4. Tags
calm history, history for bedtime, relaxing history, history stories, history to fall asleep to, a day in the life, vikings, viking longhouse, viking winter, viking daily life, norse history, havamal, ohthere, ottar of halogaland, king alfred, polar night, lofotr, viking age documentary, norse mythology poems, mazda podcast

## 5. Pinned comment
Thank you for spending a winter night in the longhouse with us. 🔥 'Fire he needs who with frozen knees has come from the cold without.' Ohthere brought a king walrus ivory. What would you bring to show someone where you live?

## 6. Music (Sleep Stories profile)
"Too Brief A Time To Be Anything" by HoliznaCC0 (CC0), wired in `video.yaml music:`. Finish:
```
python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10
```

## 7. Publish slot
**Mon 18 Jan 2027 20:00 UTC (23:30 Tehran)** — next weekly series slot after Ep 3 (11 Jan); channel slots Mon/Wed/Fri/Sun 20:00 UTC; the dry-run picks the next free slot if taken. Midwinter fits the subject; if Ep 3 is held for Nowruz, this episode can move up to 11 Jan.

## 8. Shorts (optional for calm episodes)
- The Viking who told a king about his reindeer — beats 1–2, ~58 s, caption "600 REINDEER, 20 PIGS"; link the full episode.
- The Viking rules for a guest — beats 19–20, ~55 s, caption "FIRE FOR FROZEN KNEES"; link the full episode.

Dry-run first: `python3 -m khordegir publish videos/ --dry-run`.
