# Fact audit — What Christmas Was Really Like for Medieval Peasants (Mazda Podcast, calm history), 2026-12-21

Every narration beat (33, see `script.md` / `process/beats.py`) is mapped to the fact(s) it states. Each fact was checked on
2026-12-21 against a source that was **opened** (URLs below; the archive.org editions were read in their full-text OCR,
the two *Agricultural History Review* articles and the Millington thesis as PDFs). Sources: a Yale UP extract by a leading
historian of the medieval church (Orme), museums (London Museum, Reading Museum, Museum of English Rural Life, Met Museum),
English Heritage historians, peer-reviewed articles (Birrell 2015, Dyer 2014), primary-source editions (Laws of Alfred;
Glastonbury custumals ed. Elton 1891; Cheyney's *English Manorial Documents*; Durham Priory almoner's account via REED
North-East), university pages (Liverpool) and Wikipedia used only alongside a second source.

Status key: **verified** = the source says it; **softened** = wording changed or hedged to match the source; **cut/replaced** =
the claim was not supported and the line was rewritten. Script edits were made in `process/beats.py` and regenerated
(`python3 process/gen_en.py` → `video.yaml`, `script.md`, `prompter/`). New length: 1,447 words, est. **14:09** at 110 wpm incl. pauses.

## Script changes made by this audit

| Beat | Was | Now | Why |
|---|---|---|---|
| 06 | "For about four weeks, two great hymns of praise fall silent" | "For three or four weeks, …" | Advent Sunday falls 27 Nov–3 Dec (Orme), so Advent lasts 22–28 days; London Museum says "three weeks". **softened** |
| 10 | "John Stow, recalled that …" | "John Stow, wrote that …" | English Heritage: Stow "found an account from 1444"; he is reporting, not remembering. **softened** |
| 13 | "tenants carried in logs for the fire at the lord's Christmas dinner" | "a tenant was given a log from the lord's wood against Christmas" | The Glastonbury custumal says the reverse: the tenant *receives* "wdetale contra Natale, scilicet, unum truncum" (wood-tale against Christmas, namely one log) — Elton p. 83. **cut/replaced** |
| 19 | "usually hens, and sometimes bread or ale" | "usually hens, and sometimes bread or a few pence" | Hens: Cheyney ("a cock and two hens at Christmas"), Elton ("iij gallinas et j gallum"); "present bread of the customary tenants … at Christmas" (Cheyney); pence "ad lardarium ad Natale" (Elton). Ale owed *by* tenants not found. **softened** |
| 20 | "a bundle of brushwood, so that the cook would not serve his share raw" | "a bundle of brushwood to cook his food. If he did not, the custom says, his greens would be served raw." | Elton p. 83: "j fascem de busca ad escam suam coquendam, quod si non fecerit, habebit olera sua cruda" (*olera* = greens/pottage herbs). **softened** to the exact custom |
| 25 | "The word carol first meant a ring dance with singing. One voice sang the verse, and everyone joined in the refrain" | "The word carol probably comes from an old French word for a ring dance with singing. A chorus came round again after every verse, as the circle turned." | English Heritage (M. Carter): origin "much debated but it probably relates to the French *carole*, a ring dance"; form = a chorus repeated after each verse. Solo-leader/all-join detail not in the source. **softened** |
| 27 | "great households, colleges, and the royal court" | "great households and the royal court" | Colleges only in a TV-channel article; English Heritage and Liverpool support households and court. **softened** |
| 31 | "especially in the east and north of England, ploughmen kept a candle … Ploughs were drawn from house to house, to gather a little money for the light." | "especially in the east of England, a candle burned in the church for the ploughmen … In some places, a plough was drawn around the village, to gather a little money for the church." | Pre-Reformation plough lights are recorded in Lincolnshire, Northamptonshire and East Anglia; the north only later (Wikipedia, Plough Monday); MERL says only "it is thought" the money kept the light. **softened** |

## Careful wordings kept on purpose (flags from HANDOFF)

- **Yule log (12–13).** First English evidence for a special Christmas log is Robert Herrick's *Hesperides* (1648); the name "Yule log" first in John Aubrey (1650–87) (Wikipedia "Yule log", citing Hutton 1996 and Herrick). Narration: "clear records … only appear in the 1600s, in the poems of Robert Herrick"; luck/saved-brand lore labelled "later folklore". **verified**
- **Lord of Misrule (27).** English Heritage (Carter): a "bean king" under Edward II/III; Henry VII "revived the tradition, with a Lord of Misrule presiding over festivities during the Twelve Days". Payments to a Lord/Abbot of Misrule (William Ringley) in 1491–2, 1492–3, 1495–6 (E. K. Chambers, cited in *Early Theatre* 10.1, 2007). Narration: "Henry the Seventh paid one to lead the revels in the 1490s … mostly a late medieval and Tudor figure, not a village one." **verified**
- **Mummers' plays (26).** Mumming by the 14th c. = "a winter perambulation by masked, disguised, non-speaking groups … seeking admission to private homes" (Traditional Drama Research Group). The St George / quack-doctor plays: "no evidence can be found for these plays before the 18th century" (Millington 2002, abstract). Narration separates the two. **verified**
- **Plough Monday (30).** Durham Priory almoner 1413: "given on the day after Epiphany in Old Elvet for the plough drawing, 4d" — REED says this "probably" records one of the earliest such ceremonies and that the day "has more recently been called Plough Monday"; the earliest source naming "Plough Monday" is Cambridgeshire 1529 (Wikipedia). Narration: "In time, … came to be called Plough Monday … One of the earliest records comes from Durham, in 1413." **verified**
- **"Six or seven hundred years ago" (01).** = c. 1325–1425; the custumals (1200s–1314), carols (1400s), mumming (1300s) and the 1413 record all sit in or near that window; the Yule log and Lord of Misrule beats say explicitly when they are later. **verified (framing)**
- **Region.** The episode is an *English* village. Continental pictures (Bruegel, Très Riches Heures, Grimani, Golf Book, Bodley 264) are mood pictures only; no beat claims they show England (see `img/LICENSES.md`).

## Facts and source URLs

- **F1** — Little farm work in "the dark winter days"; at least 12 days of feasting; peasants danced, sang, played dice and went mumming; Christmas a quarter day; "one of the rare times that they would get to eat meat"; back to work after Epiphany (6 Jan). Darkness itself: in England the solstice sun sets before ~16:00 (general astronomical fact).
  https://sarahpeverley.com/2013/12/16/medieval-christmas/ — **verified**
- **F2** — Late medieval peasant houses "of one storey, were heated by a single open hearth, and the hole through which smoke escaped was surrounded by tiles or slates to protect the thatched roof"; timber-framed (a 1335 three-bay house used timber from 111 trees); "thatched roofs blackened (and preserved) by smoke from an open hearth"; malt kilns. (Bayleaf picture is a Wealden hall house at the Weald & Downland Museum — a later, better-off house, used as a mood picture.)
  https://bahs.org.uk/AGHR/PDFS/ARTICLES/62_1_Dyer.pdf (Dyer 2014, pp. on houses and crops) — **verified**
- **F3** — Advent Sunday 27 Nov–3 Dec; Isaiah readings looking to Christ's birth; "Two hymns of praise disappeared from the liturgy: *Te Deum* at matins and *Gloria in excelsis* at mass."
  https://yalebooks.co.uk/blog/christmas-in-medieval-england/ — **verified** (length softened, beat 06)
- **F4** — Advent fasting: "you were meant to give up meat and animal products like cheese and eggs … If you could afford it, you could swap meat for fish" (London Museum); fasting "recommended … not compulsory", kept in some households, "less so in others"; "Advent lasted until the afternoon of Christmas Eve: a vigil and therefore a fasting day" (Orme).
  https://www.londonmuseum.org.uk/collections/london-stories/how-did-medieval-londoners-celebrate-christmas ; https://yalebooks.co.uk/blog/christmas-in-medieval-england/ — **verified**
- **F5** — "By the late Middle Ages almost all surviving church records include entries for the purchase of holly and ivy"; Stow's account of 1444: "every man's house and also his parish church was decked with holme, ivie, bayes, and whatever the season of the year afforded to be green" (English Heritage); "Churchwardens' accounts in towns mention the putting up of holly and ivy" (Orme).
  https://www.english-heritage.org.uk/learn/histories/christmas-greenery-history/ — **verified** ("recalled" → "wrote")
- **F6** — 15th-century carol: "Holy stond in the hall / Faire to behold: / Ivy stond without the dore— / She is ful sore acold"; "A group of English carols set down in the fifteenth century preserves evidence of a ritual contest" between holly and ivy.
  https://www.metmuseum.org/articles/medieval-garden-enclosed-holly-and-ivy — **verified**
- **F7** — Yule log: Herrick 1648 first English evidence; Aubrey first "Yule log"; supernatural benefit first in Aubrey (Wikipedia, citing Hutton). Glastonbury custumal (Sturminster Newton, mid-13th c.): the tenant "debet habere wdetale contra Natale, scilicet, unum truncum" — receives one log against Christmas.
  https://en.wikipedia.org/wiki/Yule_log ; https://archive.org/details/somersetpub05someuoft (Elton, *Rentalia et Custumaria*, p. 83) — **verified / beat 13 replaced**
- **F8** — Peasants marked Christmas with "simply a larger portion of food and drink"; for most, "the choice of beverage was limited to ale … Christmas … represented the opportunity to enjoy ale in greater quantities" (English Heritage). Malt kilns on peasant sites (Dyer).
  https://www.english-heritage.org.uk/christmas/medieval-christmas-food — **verified**
- **F9** — Before the holidays people "ensured that chores were completed … such as slaughtering and salting animals in preparation for Christmas and the winter months" (Liverpool). Peasants ate pork from old sows (Dyer).
  https://news.liverpool.ac.uk/2023/12/21/the-history-of-christmas-traditions — **verified** (narration says "often")
- **F10** — "three masses could be celebrated: at midnight, dawn, and mid morning … certainly done in large churches with several clergy and possibly more widely, since the usual rule that a priest could celebrate only one mass a day was relaxed"; holly, ivy and extra candles "perhaps with the midnight and dawn services in mind"; *Gloria* silent in Advent (Orme). Services "celebrated almost entirely in Latin plainsong" (English Heritage, Battle Abbey carol).
  https://yalebooks.co.uk/blog/christmas-in-medieval-england/ — **verified** ("Not every small parish managed all three" matches "possibly more widely")
- **F11** — Food "not always different" from other feasts, peasants ate "a larger portion" (English Heritage); "Christmas was one of the rarer times when the lower ranks of society got to eat meat" (Liverpool; also Peverley).
  https://www.english-heritage.org.uk/christmas/medieval-christmas-food ; https://news.liverpool.ac.uk/2023/12/21/the-history-of-christmas-traditions — **verified**
- **F12** — "the much less well-documented Christmas dinner which was provided to tenants – and often their wives – on some manors; the peasants eligible … were usually required to make more or less substantial contributions … described as 'gifts', though more likely in reality obligatory" (Birrell p. 5). Christmas dues: "a cock and two hens at Christmas" and "present bread of the customary tenants … at the feast of Christmas" (Cheyney); "iij gallinas et j gallum", pence "ad lardarium ad Natale Domini" (Elton).
  https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/63_1_Birrell.pdf ; https://archive.org/details/englishmanoriald00chey ; https://archive.org/details/somersetpub05someuoft — **verified** (wording softened, beat 19)
- **F13** — Glastonbury estate: the yardlander "to bring his own plate, cup and cloth (*discum et cifum et mappam*) to the Christmas dinner; at Burton in Marnhul the phrase 'should he wish to eat off a cloth' … has been added" (Birrell p. 14); Elton p. 83: "debet portare … j fascem de busca ad escam suam coquendam, quod si non fecerit, habebit olera sua cruda"; the meal = 2 white loaves, 2 dishes of meat, enough ale, for him and his wife.
  https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/63_1_Birrell.pdf ; https://archive.org/details/somersetpub05someuoft — **verified** (beat 20 made exact)
- **F14** — "At the Christmas dinner at North Curry, Somerset, some tenants were to have 'as much ale as they will drink in the day'" (Homans p. 358, 1314); "the custumal for North Curry specifies that mustard should be provided with the beef and bacon at the Christmas dinner"; Bleadon: "the yardlanders could sit and drink as long as it was light enough for candles not to be needed" (Birrell pp. 6–7, 9).
  https://www.bahs.org.uk/AGHR/PDFS/ARTICLES/63_1_Birrell.pdf — **verified** ("better-off tenants" = yardlanders)
- **F15** — Laws of Alfred c. 43: "To all freemen let these days be given, but not to theow-men and esne-workmen: twelve days at Yule …" (Alfred reigned 871–899).
  https://sourcebooks.fordham.edu/source/560-975dooms.asp — **verified**
- **F16** — Villein "works through the whole year except 1 week at Christmas, 1 week at Easter, and 1 at Whitsuntide" (Cheyney); "exceptis ebdomadis Natalis Domini, Pasche et Pentecostes" (Elton); "The twelve days were also allowed to some serfs … the holidays were probably shorter too for wage-earning labourers and servants" (Orme).
  https://archive.org/details/englishmanoriald00chey ; https://archive.org/details/somersetpub05someuoft ; https://yalebooks.co.uk/blog/christmas-in-medieval-england/ — **verified**
- **F17** — Carol "probably relates to the French *carole*, a ring dance"; "a song must have an opening chorus which is repeated after each verse"; "of the 500 or so English medieval carols that survive, over half have Christmas as their subject".
  https://www.english-heritage.org.uk/visit/places/1066-battle-of-hastings-abbey-and-battlefield/history-and-stories/battle-abbey-carol/ — **verified** (origin softened, beat 25)
- **F18** — Mumming by the 14th century (TDRG); folk plays with St George and the quack doctor not before the 18th century (Millington; TDRG "earliest examples come from the eighteenth century").
  https://folkplay.info/about/mummers-play ; https://etheses.whiterose.ac.uk/13/1/MillingtonP_Thesis_with_hyperlinks.pdf — **verified**
- **F19** — Lord of Misrule: see the flag above.
  https://www.english-heritage.org.uk/members-area/members-magazine/2021/the-lord-of-misrule ; https://doi.org/10.12745/et.10.1.744 — **verified** (beat 27 softened)
- **F20** — "wassailers … went from house to house, singing and handing out wine or ale in return for food or money" (London Museum; the page is about London, the custom is general).
  https://www.londonmuseum.org.uk/collections/london-stories/how-did-medieval-londoners-celebrate-christmas — **verified**
- **F21** — Twelve days 25 Dec–6 Jan; Epiphany 6 Jan (London Museum); "Christ's baptism, known as Twelfth Day in England" (Reading Museum). Twelfth Night = the eve of Twelfth Day.
  https://www.readingmuseum.org.uk/very-medieval-christmas-what-was-christmas-like-medieval-reading — **verified**
- **F22** — Durham Priory almoner, 1413 (Friday 7 Jan): "Item dati in Crastino Epiphanie in veteri Elvet trahentibus aratrum – iiij d." (REED North-East); MERL: Plough Monday "dates back to the fifteenth century"; Wikipedia: first named 1529.
  https://reed-ne.webspace.durham.ac.uk/?p=3494 ; https://merl.reading.ac.uk/news-and-views/plough-monday — **verified**
- **F23** — "In the fifteenth century, churches lit candles called 'plough lights' to bless farmworkers … in some parishes, the plough was paraded around the village to raise money for the church"; pre-Reformation plough lights in Lincolnshire, Northamptonshire and East Anglia (Wikipedia, Plough Monday); MERL: "It is thought that the money … would help maintain a 'plough light'".
  https://en.wikipedia.org/wiki/Plough_Monday ; https://merl.reading.ac.uk/news-and-views/plough-monday — **verified** (beat 31 softened)
- **F24** — Candlemas 2 Feb, "people would take candles to churches to be blessed" (London Museum); "Christmas could be considered as lasting until Candlemas on 2 February" (Orme).
  https://www.londonmuseum.org.uk/collections/london-stories/how-did-medieval-londoners-celebrate-christmas ; https://yalebooks.co.uk/blog/christmas-in-medieval-england/ — **verified**

## Beat map

| Beat | ≈ start | Fact(s) | Status |
|---|---|---|---|
| 01–02 | 00:00 | framing | — |
| 03 | 00:51 | F1 | verified |
| 04–05 | 01:11 | F2 | verified |
| 06 | 02:01 | F3 | softened |
| 07 | 02:29 | F4 | verified |
| 08 | 02:57 | framing (cattle kept close: no claim beyond mood) | — |
| 09 | 03:15 | F5 | verified |
| 10 | 03:41 | F5 | softened |
| 11 | 04:07 | F6 | verified |
| 12 | 04:34 | F7 | verified |
| 13 | 04:58 | F7 | replaced |
| 14 | 05:24 | F8 | verified |
| 15 | 05:46 | F9 | verified |
| 16–17 | 06:14 | F10 | verified |
| 18 | 07:03 | F11 | verified |
| 19 | 07:33 | F12 | softened |
| 20 | 08:01 | F13 | softened |
| 21 | 08:34 | F14 | verified |
| 22 | 09:03 | framing | — |
| 23 | 09:24 | F15 | verified |
| 24 | 09:45 | F16 | verified |
| 25 | 10:10 | F17 | softened |
| 26 | 10:41 | F18 | verified |
| 27 | 11:10 | F19 | softened |
| 28 | 11:35 | F20 | verified |
| 29 | 11:58 | F21 | verified |
| 30 | 12:18 | F22 | verified |
| 31 | 12:45 | F23 | softened |
| 32 | 13:12 | framing (lengthening days) | — |
| 33 | 13:32 | F24 + close | verified |

**Not used / not claimed:** a medieval English "Yule log" custom; village Lords of Misrule; St George plays before 1700; that
the 1413 day was a Monday; turkey; gift-giving on 25 December (it was New Year: Orme, Liverpool).
