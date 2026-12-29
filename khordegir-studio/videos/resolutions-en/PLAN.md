# The 4,000-Year-Old Promise You'll Break in January — ENGLISH Convey publish plan (history)

Status (2026-12-14): native English **history** script (reframed from a psychology draft on the producer's brief: history and surprising facts, psychology kept to one short closing chapter), 80-beat viral-v2 deck on theme `english-convey` (English, LTR, presenter hidden; lint: **0 errors / 0 warnings**), prompter bundle, stills + contact sheet + slides PDF (80 slides, 0 QA flags), 3 thumbnails, licences, fact audit, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (80 beats, 1,425 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py (same tool as banned-coffee-en) |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/resolutions-en-slides.pdf` | Stills review |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 16 Wikimedia images (PD / CC0 / CC BY / CC BY-SA) with credits |
| `FACT-AUDIT.md` | 24 verified facts with URLs + beat-by-beat source map |

Length: 1,425 words ≈ **9:50 at 145 wpm** (10:12 on the 150-wpm lint clock incl. the pause). Hook (beats 1–5) ≈ 39 s; roadmap beat 6 ends at 0:49.

## 1. Title
**Pick: The 4,000-Year-Old Promise You'll Break in January** (50 chars). Curiosity + time span + a personal stake; the video earns "4,000" with the Akitu story and is honest that the Babylonian "promises" are the popular version.

A/B (YouTube Test & compare):
1. The 4,000-Year-Old Promise You'll Break in January ← launch
2. Why January 1st Wasn't Always New Year's Day
3. The King Who Got Slapped for New Year's
4. The Weird 4,000-Year History of New Year's Resolutions
5. 200 Knights Swore an Oath on a Pheasant. None Kept It. (pair with thumbnail C)

Avoid: "92% of resolutions fail" (no source; the video busts it), "the first New Year's resolution" (superlative not supportable).

## 2. The hook (beats 1–5, ≈ 39 s)
> Babylon, New Year's festival. The king enters the temple of Marduk. / A priest takes away his crown. And slaps him across the face. / Then he's made to kneel and swear to the god that he has done no wrong. / Then a second slap. The tablet says: if his tears flow, the god is pleased. If not, an enemy will rise. *(pause)* / It's one of the most dramatic New Year's vows on record. And your New Year has a secret too: for centuries, England didn't start the year on January first.

Promise ("England didn't start the year on January first") is called back at beat 40 ("remember that secret I promised you?") and paid off in chapter 5 (Lady Day, 1752, the 282-day year, Washington's birthday).

## 3. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "SLAPPED FOR NEW YEAR"** (`thumbnails/thumb-A-slapped-for-new-year.png`) ← **RECOMMENDED**. Babylon's walls, a red hand print, two-line text. It is the cold open in one frame (the viewer gets the payoff in the first 10 s, good for early retention) and it complements the title instead of repeating it.
- B: "THE 445 DAY YEAR" (`thumb-B-445-day-year.png`): Caesar's Tusculum head, a strong face + a number. Best second test.
- C: "200 KNIGHTS · 0 CRUSADES" (`thumb-C-200-knights-0-crusades.png`): Feast of the Pheasant painting. Test with title #5.

## 4. Description
```
Every January we make promises we probably won't keep. People have been doing it for a very long time.

In Babylon's New Year festival, a priest slapped the king, and if the king cried, the god was pleased. Romans gave their New Year to a two-faced god, Janus, and gave each other honey so the year would be sweet. Two hundred knights swore a crusade on a live pheasant in 1454 (it never happened). England didn't even start its year on January 1st until 1752. And a Boston newspaper in 1813 already mocked people who "sin all the month of December" before starting fresh.

Plus: where the famous "92% of resolutions fail" number really comes from (spoiler: no study).

Chapters
00:00 Cold open: the king who got slapped
00:49 Babylon: promises to the gods
02:06 Rome: the two-faced god
03:39 Knights and a pheasant
05:04 The year that started in March
06:29 From chapels to newspapers
08:18 The number that isn't real
09:42 4,000 years of promises

Sources
(paste the "sources" list from video.yaml / script.md; full fact audit in the repo)

Image credits
(paste the credit block from img/LICENSES.md, "Credit block for the description")

#History #NewYear #NewYearsResolutions
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 5. Tags
new year's resolutions history, history of new year, why january 1 is new year, akitu festival, babylonian new year, janus roman god, julian calendar, year of confusion 46 bc, feast of the pheasant, vows of the peacock, calendar act 1750, lady day new year, 1752 calendar change, george washington birthday calendar, john wesley covenant service, anne halkett resolutions, 92 percent resolutions myth, quitter's day, history facts, english convey

## 6. Pinned comment
> In 1751, England's year lasted only 282 days, and George Washington's birthday moved by a year and 11 days. 📅 What's the longest you've ever kept a New Year's resolution? Best answer gets a heart. 🎆

## 7. Shorts (9:16, `python3 -m khordegir reel videos/resolutions-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title | Post |
|---|---|---|---|---|---|
| 1 | 1–5 (+ end card "full story on the channel") | 39 s | "Slapped for New Year's?" | The King Who Got Slapped for New Year's 🤚 | Wed 30 Dec 2026 |
| 2 | 34–39 | 41 s | "200 knights. 1 pheasant." | 200 Knights, 1 Pheasant, 0 Crusades 🦚 | Fri 8 Jan 2027 ("Quitter's Day") |
| 3 | 43–49 | 51 s | "England's 282-day year" | The Year England Lost 83 Days 📅 | mid-January |

(Short 3 title math: 1751 ran 25 Mar–31 Dec = 282 days, i.e. 83 fewer than 365.)

## 8. Publish time
**Sunday 27 December 2026, 16:00 GMT** = 11:00 ET · 08:00 PT · 17:00 CET · 19:30 Tehran.
Why: the "dead week" between Christmas and New Year is when people search and think about resolutions; Sunday afternoon GMT catches UK/EU evenings and US late morning. It lands two days before the coffee episode (Tue 29 Dec), so the two don't compete for the same first hours. The end screen points to the Christmas episode (already live), not coffee.

## 9. Retention map (lint clock)
```
00:00 · 1–4   · hook-evidence  · the king's slap → "if his tears flow…" (pause)
00:27 · 5     · payoff-promise · "England didn't start the year on January first" (paid off ch. 5)
01:34 · 13    · myth vs fact   · Babylon invented resolutions? → PARTLY (Frahm)
01:59 · 16    · open loop      · "a god with two faces"
02:21 · 20    · but_wait       · the Roman year started in March
02:55 · 24    · stat           · 445-day year
03:31 · 29    · open loop      · "Why did Europe drop January 1st?"
03:39 · 30    · subscribe      · cine_subscribe
03:58 · 32    · true/false     · peacock vow → unproven
04:31 · 36    · slam           · musicians in a giant pie
04:47 · 38    · payoff         · 0 crusades
04:59 · 40    · callback       · "remember that secret?"
05:40 · 47–48 · payoff + rehook· 282-day year → Washington's birthday
06:06 · 50    · re-hook        · two New Years at once
07:04 · 58    · true/false     · Wesley's first covenant: August, not New Year
07:48 · 63–64 · payoff/freeze  · Boston 1813 "sin all December" → FAMILIAR?
08:11 · 66    · guess          · what share fail? 50/80/92
08:21 · 68    · myth-bust      · 92% → no study
09:03 · 73    · Quitter's Day  · 8 Jan 2027
09:42 · 77–80 · ending         · callback, comment ask, Christmas end screen
```
