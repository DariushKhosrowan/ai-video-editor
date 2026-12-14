# Why America Banned Haggis (And Who Really Invented It) — ENGLISH channel publish plan

**English Convey · Banned & Backfired ep. 3** (after coffee and alcohol): what haggis is, the wild-haggis joke, who invented it (necessity / Romans / Vikings vs. the c. 1430 English recipes), Robert Burns and the 1786 "Address to a Haggis", the first Burns suppers and the wrong birthday, the 2009 "haggis is English" row, the 1969 USDA lung study and the 17 June 1971 rule, the 2026 World Cup "Make Haggis Legal Again" campaign and Governor Healey's joke order, the USDA's May 2026 petition denial, and Burns Night 2027.

Status (2026-12-14): native English script from fact-checked sources (`FACT-AUDIT.md`, claims H1–H48, every source opened), 82-beat viral-v2 deck on theme `english-convey` (English, LTR, presenter hidden), `python3 -m khordegir lint .` → **0 errors, 0 warnings**. Branch `video/banned-haggis-en`, based on `video/banned-coffee-en`; only this folder added.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (82 beats, 1,386 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py (same tool as insulin-en / banned-coffee-en) |
| `process/fetch_images.py` | Downloads the Wikimedia Commons images, records licences (`img/licenses.json`), fits to 1920×1080 |
| `process/make_previews.py` | Builds the contact sheet + slides PDF from batch-rendered stills |
| `video.yaml` | The deck (generated) — lint 0/0 |
| `script.md` | Full narration with timestamps (generated) |
| `prompter/` | Teleprompter bundle: `prompter.html`, `prompter.txt`, `steps.json`, `steps_data.lua` |
| `preview/contact-sheet.jpg` | All 82 slides at a glance |
| `exports/banned-haggis-en-slides.pdf` | All 82 slides, one per page |
| `thumbnails/` | 3 drafts 1280×720 + `make_thumbs.py` |
| `img/` | 21 PD / CC Wikimedia images + `LICENSES.md` + `licenses.json` |
| `FACT-AUDIT.md`, `RECORDING-CHECKLIST.md` | Fact check with URLs; recording steps |

**Length:** 82 beats · 1,386 words · 9:52 on the lint clock (150 wpm), ≈ 9:36 read at 145 wpm. Hook (beats 1–5) = 37.6 s.

## Why this topic, why now
- **Channel fit:** history + surprising facts (food origins + an odd law + a hoax), no self-help; not winter, WWII, space, ancient Greece or medicine. Continues the proven "Banned & Backfired" series (coffee, alcohol, Christmas).
- **Not a repeat:** checked all 13 remote `video/*` branches and every folder under `khordegir-studio/videos/` on 2026-12-14 (alexander-tomb, apollo-fire, ball-drop, banned-alcohol, banned-christmas, banned-coffee, crossword, english-convey-video1/2/3, frost-fair, insulin, molasses-flood, resolutions, ensaf-mehrabani). Claimed by pushing `video/banned-haggis-en` before any other work.
- **Trend hooks:** (1) **Burns Night, Mon 25 Jan 2027** — haggis searches peak every year in the week before it. (2) The **2026 World Cup "Make Haggis Legal Again"** campaign and Gov. Healey's joke "executive order" (17 Jun 2026) went global (campaign claims 357 m reach; BBC, CBS, ESPN, Euronews, Boston Globe, STV, Daily Mail covered it). (3) The **USDA denied the lung petition on 8 May 2026** — fresh, little-known news. (4) "Why is haggis banned in the US?" is an evergreen viral question (Quartz "19 things banned in the U.S.", Oct 2026; explainer pieces Nov 2026).
- **Bonus date:** Sat 19 Dec 2026 is the **240th anniversary** of "Address to a Haggis" first appearing in the Caledonian Mercury — use it for a community-post teaser.

## Publish
- **Thu 21 Jan 2027, 17:00 GMT** (12:00 ET) — four days before Burns Night, while search interest climbs; no other episode is scheduled that day.
- Community post Sat 19 Dec 2026 (240 years of the poem) teasing "the dish America banned"; second post Mon 25 Jan 2027 (Burns Night) linking the video.

## Title (A/B — all accurate)
1. **Why America Banned Haggis (And Who Really Invented It)** ← main
2. America Has Banned Scotland's National Dish Since 1971. Here's Why
3. Haggis Is Illegal in the USA. A Governor Tried to "Fix" It
4. The 1969 Study That Still Keeps Haggis Out of America

## Thumbnails (1280×720, checked at 320×180)
- **A — recommended:** `thumbnails/thumb-A-banned-since-1971.png` — the dish cut open + "BANNED IN THE USA · SINCE 1971". Pairs with title 1/2; strongest at phone size.
- B: `thumbnails/thumb-B-legal-joke.png` — Gov. Healey (public-domain official portrait) + "HAGGIS LEGAL? · IT WAS A JOKE". Pairs with title 3.
- C: `thumbnails/thumb-C-is-it-an-animal.png` — the joke "wild haggis" + "IS HAGGIS AN ANIMAL?". Curiosity variant for test 2.

## Description
```
Real Scottish haggis has been illegal in the United States since 1971. In June 2026, during the World Cup, the governor of Massachusetts "legalised" it on camera... and the next day admitted it was a joke. So why is Scotland's national dish banned, and who really invented it? The answer involves a 1430 English cookbook, a poet's toast to a sausage, a historian who said "haggis is English", and a 1969 study of cow lungs that the US government defended again in 2026.

Burns Night is Monday 25 January. Here's the story behind the haggis.

00:00 Boston, 2026: a governor "legalises" haggis
00:44 What is haggis? (and is it an animal?)
01:58 Who invented it? Necessity, Romans, Vikings… or England
03:12 The poet: Robert Burns, 1786
04:34 "Haggis is English": the 2009 row
05:37 The ban: a 1969 study and a 1971 rule
06:51 Make Haggis Legal Again: World Cup 2026
08:21 Burns Night today

Sources: 9 CFR 310.16 (36 FR 11639, 17 Jun 1971); USDA FSIS final response to petition 23-01 (8 May 2026); BBC News (7 Jun 2026; 3 Aug 2009); Euronews, CBS Boston (18 Jun 2026); Boston.com (19 Jun 2026); Wikipedia: Haggis, Wild haggis, Haggis hurling, Burns supper, Address to a Haggis. Full list with links in the pinned comment.

Images: Wikimedia Commons — public domain, CC0, CC BY and CC BY-SA (authors: Biology Big Brother, Kaihsu, SUSmeyes, Emoscopes, DeFacto, Petter Ulleland, Lucas Kendall, Gudlator, King of Hearts and others; see licences).

#haggis #BurnsNight #history #Scotland #banned
```

## Tags
haggis, why is haggis banned, haggis banned in usa, haggis illegal, burns night, burns supper, robert burns, address to a haggis, scottish food history, scotland national dish, make haggis legal again, world cup 2026 scotland, tartan army boston, maura healey haggis, usda lung ban, banned foods, food history, weird laws, wild haggis, haggis hurling, english convey, banned and backfired

## Pinned comment
```
Quick facts check: the US rule (9 CFR 310.16) never names haggis. It says "Livestock lungs shall not be saved for use as human food." Sheep lung is roughly 10-15% of a traditional haggis, so the real thing can't be sold. Haggis made in the US leaves the lungs out.
Should America lift the ban? Lift it / Keep it / I'd never eat it 👇
Sources: ecfr.gov/current/title-9/section-310.16 · fsis.usda.gov (petition 23-01 final response, 8 May 2026) · bbc.co.uk/news/articles/cy52xw5gpz9o · news.bbc.co.uk/2/hi/8180791.stm · en.wikipedia.org/wiki/Haggis
```

## End screen
Next: **Banned & Backfired: Coffee** (`video/banned-coffee-en`) + subscribe.
