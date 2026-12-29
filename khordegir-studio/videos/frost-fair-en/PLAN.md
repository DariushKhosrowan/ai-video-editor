# The Thames Froze Solid. So London Threw a Party. — ENGLISH channel publish plan

**English Convey · standalone history episode** (the Thames frost fairs, 1608–1814, and why they stopped), timed for the coldest weeks of the year, with a Met Office cold-winter outlook in the news, and cross-linked to the Ball Drop episode (end screen; both stories start on the Thames).

Status (2026-12-14): native English script written from fact-checked sources (see `FACT-AUDIT.md`, facts F1–F19 with URLs), 80-beat viral-v2 deck on theme `english-convey` (English, LTR, presenter hidden; lint: **0 errors / 0 warnings**), prompter bundle, stills + contact sheet + 80-page slides PDF (0 QA flags), 3 thumbnails, image licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (80 beats, 1,488 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py (same tool as banned-coffee-en / ball-drop-en) |
| `process/fetch_images.py` | Downloads the Wikimedia images, records licences (`img/licenses.json`), fits to 1920×1080 |
| `process/make_previews.py` | Builds the contact sheet + slides PDF from batch-rendered stills |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/frost-fair-en-slides.pdf` | Stills review (rendered in batches of ≤10; sheet + PDF assembled from the batch JPEGs) |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 23 Wikimedia images + 1 crop (royal card) + 7 `-full` crops for thumbnails: PD / CC0 / CC BY-SA, with credits |

Length: 1,488 words ≈ **10:15 at 145 wpm**, ≈ 9:35 at a brisk 155 wpm (10:32 on the 150-wpm lint clock incl. the pause). Hook (beats 1–6) ≈ 38 s; roadmap beat 7 ends at 0:46. If the take runs long, cut beats 37 (Chipperfield), 41 (waterman definition) and 73 (frieze) first: ≈ 45 s.

## Why this topic, why now
- **It's in the news this month:** the History of Parliament published "the Frost Fair of 1739–40" on 8 Dec 2026; HistoryExtra's time-machine feature (Nov 2026) picked "London, 1 February 1814, the final frost fair"; Apollo / Museum of the Home's *Winter Past* exhibition (Dec 2026) features frost fairs; Time Out lists Cody Dock's Frost Fair (Nov 2026); London Now asked "Could the Thames freeze again this winter?" (28 Nov 2026); several frost-fair explainers went up 5–12 Dec 2026 (Icy Sedgwick, London Taxi Tour "The Elephant on the Thames", Badiyaa).
- **Cold-weather search hook:** the Met Office says the UK has around double the usual chance of a cold winter (30 Nov 2026), and continental forecasters point to a possible cold window from mid-January (polar-vortex stories, 14 Dec 2026). "Thames frozen", "frost fair", "Little Ice Age" are seasonal searches that rise in cold snaps.
- **Viral history question with a twist:** "London partied on a frozen river?" → a royal souvenir with a secret seventh name → an elephant on the ice → the culprit was a bridge, and that bridge's replacement is now in the Arizona desert. Several "wait, that really happened?" moments.
- **Channel fit:** history + surprising facts, no self-help. Not a repeat: checked every `video/*` branch and every folder under `khordegir-studio/videos/` on 2026-12-14 (Christmas, Coffee, Alcohol/Prohibition, Resolutions, Molasses Flood, Ball Drop, english-convey-video1/2/3, ensaf-mehrabani). Branch `video/frost-fair-en` claimed first.

## 1. Title
**Pick: The Thames Froze Solid. So London Threw a Party.** (48 chars). Concrete, visual, a small story in two sentences; the surprise ("party") is the click.

A/B (YouTube Test & compare):
1. The Thames Froze Solid. So London Threw a Party. ← launch (pair with thumbnail A)
2. Why London's River Stopped Freezing (Blame the Bridge) (pair with thumbnail C)
3. An Elephant Walked Across the Frozen Thames in 1814 (pair with thumbnail B)
4. When London Partied on a Frozen River for 200 Years

All four are supported by the audit: froze solid / fairs (F1–F3); bridge + embankment as the reason it stopped (F3, F7, F8, F11, F12; "blame the bridge" = playful, the video says "not just the weather"); elephant 1814 (F2, F7, F8: reported by eyewitness accounts; okay in a title because the video itself says "according to reports"); fairs 1608–1814 ≈ 200 years (F2, F3). Avoid "every winter", "the sun froze London", "Charles II's secret", and any "they hid it" framing.

## 2. The hook (beats 1–6, ≈ 38 s)
> London, the ninth of January, 1684. A man named John Evelyn walks across the River Thames. / Not over a bridge. On the water itself, frozen so hard that people have built a street on it. / Shops, pubs, coaches, bull-baiting, and a printing press that sells you your own name. / London did this for two hundred years. Then, after 1814, never again. / Most people blame the weather. But stay to the end, and you'll meet the real culprit. *(pause)* / So why did it freeze, and why can't it now?

Date + place + person in the first line. Promises: "the real culprit" is set up as a clue at beat 14 ("the same thing keeps turning up in the background"), called back at 57 (Old London Bridge), paid off at 61–69, with the twist at 74–77 (the 1831 bridge now in Arizona). "A printing press that sells you your own name" is paid off at 27–36 (the King's card and Hans in Kelder).

## 3. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "A PARTY ON THE ICE"** (`thumbnails/thumb-A-party-on-ice.png`) ← **RECOMMENDED**. Thomas Wyke's bright frost-fair painting (coloured tents, crowds and the frozen river) with big two-line text in the sky and a LONDON · 1684 pill. Reads instantly at 320 px; complements the title (title = what happened, thumbnail = the scene) without repeating it.
- B: "AN ELEPHANT ON ICE?" (`thumb-B-elephant.png`): Clennell's 1814 fair, gold ELEPHANT. Highest curiosity; the question mark keeps it honest (the elephant is reported, not pictured). Test second, with title #3.
- C: "BLAME THE BRIDGE" (`thumb-C-blame-the-bridge.png`): Old London Bridge vs Lake Havasu, LONDON / ARIZONA?! pills. Pair with title #2; test last.

## 4. Description
```
In January 1684, the River Thames froze so hard that Londoners built a street of shops on it: pubs, coach rides, bull-baiting, and a printing press that sold you your own name, "printed on the Thames". For about two hundred years, London partied on its frozen river. Then, after 1814, it never happened again.

Who was the mysterious seventh name on King Charles II's souvenir card? Did an elephant really walk across the ice? Was it the Little Ice Age, the sun, or something else entirely? And why is the bridge that helped end the frost fairs now standing in the Arizona desert?

Chapters
00:00 London, January 1684
00:46 When rivers froze
01:43 The Great Frost
03:09 Printed on the ice
04:41 Thin ice
05:48 The last fair, 1814
07:06 The real culprit
09:02 Could it happen again?

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits
(paste the "Credit block for the description" from img/LICENSES.md)

Watch next: Why New York Drops a Ball at Midnight

#History #London #FrostFair
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 5. Tags
frost fair, thames frost fair, river thames frozen, frozen thames, little ice age, great frost 1683, frost fair 1814, elephant on the thames, old london bridge, london bridge lake havasu, john evelyn diary, charles ii, hans in kelder, london history, history of london, weird history, history explainer, winter history, english convey

## 6. Pinned comment
> The 1684 card printed for King Charles II's family has a seventh name: "Hans in Kelder", Jack in the cellar, a baby not yet born. 🧊 If the Thames froze this winter, would you walk on it? And what would you print on your souvenir card?

## 7. Shorts (9:16, `python3 -m khordegir reel videos/frost-fair-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 1–6 (+ end card "full story on the channel") | 38 s | "London partied on a frozen river?" | The Winter London Partied on the Thames 🧊 |
| 2 | 31–36 | 40 s | "The King's souvenir had a secret seventh name" | The Mystery Name on Charles II's Frost Fair Card |
| 3 | 74–77 | 25 s | "London Bridge… in Arizona?" | Why London Bridge Is in the Arizona Desert |

## 8. Publish date
**Saturday 9 January 2027, 19:00 GMT** = 14:00 ET · 11:00 PT · 20:00 CET · 22:30 Tehran.
Why: 9 January is the date in John Evelyn's diary when he walked across the frozen Thames in 1684 (Old Style), so the hook line and a community post ("343 years ago today, by his diary, a man walked across the Thames") line up with the publish day. Early January is the coldest stretch of the British winter, and forecasters are flagging a possible cold window from mid-January, so the video has a week to gather views before any cold-snap search spike. 19:00 GMT Saturday = UK/EU evening and US early afternoon on a weekend. It doesn't clash with the other episodes' slots (Christmas 19 Dec, Resolutions 27 Dec, Coffee 29 Dec, Ball Drop 30 Dec, Alcohol 5 or 16 Jan, Molasses 15 Jan): nearest neighbours are Tue 5 Jan (Alcohol's alternative slot) and Fri 15 Jan (Molasses).
Shorts: Short 1 on Thu 7 Jan (teaser), Short 2 on Mon 11 Jan, Short 3 on Wed 13 Jan, each pointing to the full video. End screen → Why New York Drops a Ball at Midnight (live since 30 Dec).

## 9. Retention map (lint clock)
```
00:00 · 1–2   · hook-consequence · 9 Jan 1684, Evelyn walks on the Thames
00:14 · 3     · hook-evidence    · street of shops, printing press "sells you your own name" (paid off 27–36)
00:26 · 5     · payoff-promise   · "the real culprit" (clue 14, callback 57, payoff 61–69, twist 74–77)
00:34 · 6     · question         · why did it freeze, and why can't it now?
01:26 · 14    · open loop        · "the same thing keeps turning up in the background"
01:35 · 15    · but_wait         · "the coldest winter England has ever measured"
02:59 · 26    · but_wait         · "a little slip of paper, made for a king"
03:58 · 34    · guess            · who was Hans in Kelder? (servant / dog / baby) → 35
04:34 · 38    · open loop        · "ice doesn't always melt politely"
04:41 · 39    · subscribe        · cine_subscribe
05:28 · 44    · punch            · "The cable held. The house didn't."
05:41 · 46    · re-hook          · chapter progress: "the one with an elephant"
06:22 · 51    · guess            · what walked across the ice? → elephant (52)
07:01 · 56    · but_wait         · "so why did the fairs simply stop?"
07:06 · 57    · callback         · the clue = Old London Bridge
07:58 · 63    · PAYOFF / myth    · TRUE OR FALSE: the sun went quiet → FALSE
08:53 · 69    · open loop        · "that bridge's replacement has a strange story of its own"
09:35 · 74    · payoff           · "the twist I promised… it isn't in London anymore"
10:00 · 77    · payoff           · from frost fairs to the Arizona desert
10:14 · 79    · comment ask      · would you walk on it?
10:23 · 80    · tease            · Ball Drop episode
```
Longest gap between re-hooks: ≈ 84 s (15 → 26); every chapter ends on an open loop, but_wait or tease.
