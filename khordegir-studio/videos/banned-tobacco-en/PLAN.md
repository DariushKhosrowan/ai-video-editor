# Banned by Birthday: The 400-Year Fight to Ban Tobacco — ENGLISH channel publish plan

**Banned & Backfired, episode 4** (Christmas → Coffee → Alcohol → Tobacco). Built for the **1 January 2027** news hook: from that day it is an offence in the UK to sell tobacco to anyone born on or after 1 January 2009 (Tobacco and Vapes Act 2026, Royal Assent 29 April 2026; sources: legislation.gov.uk, LGA, House of Commons Library). It lands in the same week as New Year's resolutions ("quit smoking" is a top resolution), BBC/Guardian/NHS coverage, and "smoke-free generation" searches. Evergreen afterwards: "history of tobacco bans", "Murad IV smoking ban", "King James Counterblaste".

Status (2026-12-19): native English script (every fact sourced, see `FACT-AUDIT.md` F1–F40), 80-beat viral-v2 deck on theme `english-convey` (English, LTR; **lint: 0 errors / 0 warnings**), prompter bundle, stills + contact sheet + slides PDF, 3 thumbnails, image licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (80 beats, ~1,490 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/banned-tobacco-en-slides.pdf` | Stills review |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 19 Wikimedia images (PD / CC0 / CC BY / CC BY-SA) with credits; **CC images need the credit block in the description** |

Length: ~1,490 words ≈ **10:15 at 145 wpm** (10:36 on the 150-wpm lint clock incl. the pause). Hook (beats 1–5) ≈ 38 s; roadmap beat 6 ends at 0:48. Want it shorter (~9:45)? Cut beat **33** (Murad "in disguise" legend, also the only unverified line), **47** (tobacco as currency) and **36** (Japan): ≈ 28 s, no open loop lost.

## 1. Title
**Pick: Banned by Birthday: The 400-Year Fight to Ban Tobacco** (53 chars; "ban tobacco" + the 1 Jan 2027 birthday rule matches the news searches; "400-year fight" is the curiosity hook; tobacco bans date from the 1500s–1600s, so "400-year" is fair).

A/B (YouTube Test & compare):
1. Banned by Birthday: The 400-Year Fight to Ban Tobacco ← launch
2. The Sultan Who Banned Smoking (and Why Kings Kept Losing)
3. Two People, One Day Apart: One Can Buy Cigarettes Forever, One Never Can
4. Why Tobacco Bans Backfired for 400 Years
5. From King James to 2027: The Real History of Banning Tobacco

Accuracy notes: #2: "Kings kept losing" is a summary of F16–F32 (ban → tax or repeal), but several bans did last years, so never say "every ban failed". #3: true only for the UK from 1 Jan 2027, and only for someone born 31 Dec 2008 versus 1 Jan 2009 (F1–F2): add "UK" if the title has room. #4 "backfired" is accurate for the King James tax/monopoly, Ottoman/Russian reversals (F16–F32) but the video also shows what did work. Rejected: "The Sultan Who Executed Smokers" (executions are "later accounts", F23), "Tobacco Was Banned Everywhere and It Failed" (overclaim).

## 2. The hook (beats 1–5, ≈ 38 s)
> Two people, born one day apart. One can buy cigarettes for the rest of their life. The other never can. / From the first of January 2027, that's UK law: a tobacco ban by birth date. / It sounds new. It isn't. For four hundred years, rulers have tried to ban tobacco. Kings. Sultans. Tsars. / And almost every one of those bans ended in the same surprising way. *(pause)* / Stay to the end. I'll show you what finally worked, and the country that passed this exact law, then scrapped it.

Promises and payoffs: **"same surprising way"** → beat 45 "Banned. Then taxed." (and 49 "The ledgers won"). **"What finally worked"** → beats 64–67 ("a mix, not one ban"). **"The country that passed this exact law, then scrapped it"** → beats 70–71 (New Zealand, same 1 Jan 2009 cutoff, repealed March 2024).

## 3. Chapters (lint clock; re-time from the real take)
```
00:00 Cold open: two birthdays
00:48 A sacred herb becomes a vice
02:13 The king who wrote a book against it
03:41 The sultan, the tsar and the emperor
05:13 The bans that backfired
06:39 From vice to empire
07:31 The evidence arrives
08:55 The birthday rule
```

## 4. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "31 DEC 2008 YES / 1 JAN 2009 NEVER"** (`thumbnails/thumb-A-one-day-apart.png`) ← **RECOMMENDED**. Split screen, green YES vs red NEVER, same no-smoking sign; reads in a glance at 320×180 and is the hook line made visual.
- B: **"HE BANNED SMOKING OR ELSE"** (`thumb-B-sultan.png`): Murad IV portrait; strong curiosity, accurate (he banned it; executions are "later accounts"), best second test.
- C: **"40X TAX HIKE · STILL SMOKED"** (`thumb-C-king-tax.png`): King James + the Counterblaste page; accurate (F16–F17), more niche.

## 5. Description
```
Two people, born one day apart. One can buy cigarettes for the rest of their life. The other never can. From 1 January 2027, that's UK law. But banning tobacco is not new: kings, sultans, tsars and emperors tried it for 400 years. How did those bans end? What finally worked? And why did New Zealand pass this exact law, then scrap it?

A true story from King James's 1604 "Counterblaste to Tobacco", Murad IV's ban, Tsar Michael's decree, China's 1638 beheading edict, the Bonsack cigarette machine, Richard Doll's 1950 study, Ireland's 2004 smoke-free law, and the Maldives.

Chapters
00:00 Cold open: two birthdays
00:48 A sacred herb becomes a vice
02:13 The king who wrote a book against it
03:41 The sultan, the tsar and the emperor
05:13 The bans that backfired
06:39 From vice to empire
07:31 The evidence arrives
08:55 The birthday rule
(re-time from the real take before publishing)

Sources: Tobacco and Vapes Act 2026 (legislation.gov.uk); Local Government Association FAQs; House of Commons Library; RNZ and NZ Legislation; BBC News (Maldives); Wikipedia (History of tobacco, Smoking ban, Murad IV, A Counterblaste to Tobacco); B. Laufer, Tobacco and its use in Asia; Encyclopedia.com; History News Network.

[paste the image credit block from img/LICENSES.md here — required for the CC images]

This video is history and public information, not medical advice. If you want to quit, NHS and local services can help.

#History #Tobacco #BannedAndBackfired
```

## 6. Tags
tobacco ban history, history of tobacco, generational smoking ban, smokefree generation, tobacco and vapes act, born 2009 cigarettes, murad iv smoking ban, king james counterblaste to tobacco, why were cigarettes banned, history of smoking bans, banned and backfired, english convey, history facts, untold history

## 7. Pinned comment
"Do you think a birthday ban will work, or does history say it will backfire like the sultan's and the king's? Also: which fact surprised you most, the 40× tax, the sultan who died at 27, or New Zealand scrapping the same law? 🚬"

## 8. Shorts (≈ 45 s each, from the same deck)
1. **"Two people born one day apart"**: beats 1–5 + 70–72.
2. **"The king who taxed tobacco 40×"**: beats 17–26.
3. **"The sultan who banned smoking"**: beats 29–34 (drop 33 unless you keep the "legend" label).

## 9. Publish time
**Monday 28 December 2026, 17:00 GMT**: four days before the law starts, so it is indexed by the time the news cycle peaks on 1 January. Order with other packages: Resolutions (Sun 27 Dec) → **this (Mon 28 Dec)** → Coffee (Tue 29 Dec) → Auld Lang Syne (Wed 30 Dec). Re-share on **1 January 2027** (community post + Short 1: "it starts today").

## 10. Retention map (real script.md times, lint clock)
| Time | Beat | Device |
|---|---|---|
| 0:00 | 1 | hook: two birthdays, one day apart |
| 0:22 | 4 | pause + "same surprising way" open loop |
| 0:29 | 5 | payoff promise (what worked / New Zealand) |
| 1:52 | 15 | true/false quiz: first bans and lung cancer |
| 2:48–2:54 | 21–22 | "Taxed. Still smoked." + "But wait. Did anyone quit?" |
| 3:10 | 25 | twist: the royal monopoly |
| 4:26 | 34 | irony: Murad dies of cirrhosis at 27 |
| 5:56 | 45 | payoff: "Banned. Then taxed." |
| 6:15 | 48 | twist: tobacco and slavery (serious tone) |
| 7:10 | 55 | "But wait. Who would ever dare to cut it?" |
| 7:53 | 62 | "But wait. It kept rising" |
| 9:05 | 71 | twist: New Zealand repealed it |
| 9:32 | 74 | true/false quiz: is smoking illegal if you're born 2009? |
| 10:21 | 79 | comment question |
