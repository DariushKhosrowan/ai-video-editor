# Why New York Drops a Ball at Midnight — ENGLISH channel publish plan

**English Convey · standalone history episode** (time balls → Times Square), timed for New Year's Eve and cross-linked to Banned & Backfired (end screen → Coffee, which publishes the day before).

Status (2026-12-14): native English script written from fact-checked sources (see `FACT-AUDIT.md`, facts B1–B34 with URLs), 79-beat viral-v2 deck on theme `english-convey` (English, LTR, presenter hidden; lint: **0 errors / 0 warnings**), prompter bundle, stills + contact sheet + 79-page slides PDF (0 QA flags), 3 thumbnails, image licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (79 beats, 1,439 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py (same tool as banned-coffee-en / molasses-flood-en) |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/ball-drop-en-slides.pdf` | Stills review (rendered in batches of ≤15; sheet + PDF assembled from the batch JPEGs) |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 24 Wikimedia images (+2 thumbnail crops): PD / CC0 / CC BY / CC BY-SA, with credits |

Length: 1,439 words ≈ **9:55 at 145 wpm** (10:16 on the 150-wpm lint clock incl. the pause). Hook (beats 1–6) ≈ 37 s; roadmap beat 7 ends at 0:44.

## Why this topic, why now
- **Search peak:** "ball drop" / "Times Square ball" / "why does the ball drop" spike every year in the last week of December; New Year's Eve 2026 is Thursday 31 Dec.
- **Fresh news hooks:** the Times Square Alliance's 2027 run-up is in the news now (Wishing Wall opened 1 Dec, 2027 numerals arrive 17 Dec, confetti test 29 Dec, America250 back as partner, announced 3 Dec 2026; Constellation Ball crystals on sale from late Nov). And in **July 2026 the ball dropped on the Fourth of July for the first time ever**, eight times; people will be curious what the ball is *for*.
- **Viral history question with a twist:** "why do we drop a ball?" → sailors and a red ball at Greenwich that falls at 1 p.m. → New York "does it wrong". "Wait, that really happened?" plus a fair myth-style twist.
- **Channel fit:** history + surprising facts, no self-help. Doesn't repeat the Resolutions episode (that one covers Babylon, Janus, calendars; this one covers time signals and Times Square).
- **Not a repeat:** checked every `video/*` branch and every folder under `khordegir-studio/videos/` on 2026-12-14 (Christmas, Coffee, Alcohol, Resolutions, Molasses Flood, english-convey-video1/2/3, ensaf-mehrabani). Branch claimed first.

## 1. Title
**Pick: Why New York Drops a Ball at Midnight (Sailors Started It)** (56 chars). The question people actually type, plus a curiosity gap in brackets.

A/B (YouTube Test & compare):
1. Why New York Drops a Ball at Midnight (Sailors Started It) ← launch
2. The Times Square Ball Drop Has Been "Wrong" Since 1907 (pair with thumbnail B)
3. The 1833 Invention Behind the New Year's Eve Ball Drop (pair with thumbnail A)
4. Before Times Square, a Ball Dropped Every Day for Sailors (pair with thumbnail C)

All four are supported by the audit (Greenwich 1833: B2; first drop 1907: B1; time-ball convention vs Times Square: B4–B5; daily drops for mariners: B2, B6). Keep "wrong" in quotes in title #2: it's the time-ball convention, not a factual error. Avoid "first time ball ever" (Portsmouth trial, 1829), "1 billion viewers" (organiser estimate), and any "secret"/"they lied" framing.

## 2. The hook (beats 1–6, ≈ 37 s)
> New York, New Year's Eve, 1907. Above Times Square hangs a ball of iron and wood, covered in light bulbs. / Seven hundred pounds of it. At midnight, it comes down. / But the idea came from sailors, on a hill above the River Thames. / A red ball, sailors with watches in hand, and a strange rule: it falls at one, not noon. / And by the inventors' own rules, New York has been doing it wrong ever since. *(pause)* / So what's New York getting wrong?

Date + place in the first line. Two promises: "it falls at one, not noon" is paid off at beats 23–24 (astronomers busy at noon); "doing it wrong" is called back at beat 62 and paid off at 63–68 (a time ball signals when it *starts* falling; Times Square counts the *landing*), with the closing payoff at 77 ("when the ball starts moving at 11:59… that's the moment a sailor would have checked his watch").

## 3. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "SAILORS DID IT IN 1833"** (`thumbnails/thumb-A-1833.png`) ← **RECOMMENDED**. Greenwich's red time ball vs today's Times Square ball, split by a red bar, with GREENWICH / TIMES SQUARE pills. Two balls side by side tell the story in one glance; "1833" is the most readable element at 320 px; it complements the title (title = the question, thumbnail = the surprising answer).
- B: "DOING IT WRONG?" (`thumb-B-doing-it-wrong.png`): the lit ball on black, red "WRONG?". Highest curiosity, so test it second, with title #2. The question mark keeps it honest.
- C: "THE BALL THAT FALLS AT 1 P.M." (`thumb-C-falls-at-1pm.png`): Greenwich ball against blue sky. Pair with title #4; test last.

## 4. Description
```
In 1907, The New York Times lowered a 700-pound ball of iron and wood over Times Square at midnight, and a tradition was born. But the idea is 74 years older, and it was built for sailors.

Why did ships need a falling ball? Why does Greenwich's ball fall at 1 p.m. instead of noon? How did a telegraph signal from Washington drop a ball over Broadway (12 minutes early)? Why was there no ball in 1942 and 1943? And by the rules of the people who invented time balls, what is New York doing "wrong"?

Chapters
00:00 New York, New Year's Eve 1907
00:44 Lost at sea
01:43 The ball on the hill
03:12 Time by wire
04:38 A party at the Times
05:35 The first drop
06:36 The dark years
07:56 Doing it wrong

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits
(paste the credit block from img/LICENSES.md, "Credit block for the description")

Watch next: Banned & Backfired — Coffee Was Banned. Here's Why It Backfired.

#History #NewYearsEve #TimesSquare
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 5. Tags
times square ball drop, ball drop history, why does the ball drop on new years eve, new years eve history, time ball, greenwich time ball, royal observatory greenwich, times square history, new york times 1907, adolph ochs, history of new years eve, new year traditions, titanic memorial lighthouse, mount olive pickle drop, lyttelton timeball, history explainer, weird history, english convey

## 6. Pinned comment
> The Times Square ball counts down to the moment it *lands*. A real time ball signals the moment it *starts* to fall. ⏱️ So this year, watch the top at 11:59! Where are you watching from, and what does your town drop at midnight? 🥒🧅🥔

## 7. Shorts (9:16, `python3 -m khordegir reel videos/ball-drop-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 1–6 (+ end card "full story on the channel") | 37 s | "The ball drop was invented for… sailors?" | New York Is Dropping the Ball Wrong ⏱️ |
| 2 | 20–24 | 30 s | "Why 1 p.m. and not noon?" | Why London's Time Ball Falls at 1 P.M. |
| 3 | 69–71 | 22 s | "A pickle. At 7 p.m." | The Town That Drops a Pickle at 7 P.M. 🥒 |

## 8. Publish time
**Wednesday 30 December 2026, 19:00 GMT** = 14:00 ET · 11:00 PT · 20:00 CET · 22:30 Tehran.
Why: the day before New Year's Eve, when "why does the ball drop" searches climb, so the video has 30+ hours to pick up views before the drop itself; 19:00 GMT catches UK/EU evening and US early afternoon. It doesn't clash with the other episodes' slots (Christmas 19 Dec, Resolutions 27 Dec, Coffee 29 Dec, Alcohol 5 or 16 Jan, Molasses 15 Jan). Post Short 1 on Mon 28 Dec (teaser), Short 2 on Tue 29 Dec, Short 3 on Thu 31 Dec at ~22:00 GMT (before the US evening and the 7 p.m. ET pickle drop), each pointing to the full video. End screen → Banned & Backfired: Coffee (live from 29 Dec).

## 9. Retention map (lint clock)
```
00:00 · 1–2   · hook-consequence · NYE 1907, 700-lb ball
00:12 · 3–4   · hook-evidence    · sailors, Greenwich, "falls at one, not noon" (paid off 23–24)
00:26 · 5     · payoff-promise   · "doing it wrong ever since" (paid off 63–68, 77)
00:34 · 6     · question         · what's New York getting wrong?
01:24 · 13    · guess            · how do you show the time to a whole harbor? (light / flag / ball)
01:34 · 14    · open loop        · "in 1829, a Royal Navy captain had exactly that idea"
02:35 · 23    · guess            · why 1 p.m.? → astronomers busy at noon (24)
03:04 · 27    · open loop        · "the next big step would take the ball far from the sea"
04:07 · 35    · open loop        · "a new one, with a sad purpose" → Titanic memorial (36)
04:26 · 37    · open loop        · "a newspaper was planning a party"
05:24 · 45    · but_wait         · "where do you think he looked?"
06:09 · 51    · evidence         · NYT 1 Jan 1908: "Hurrah for 1908"
06:27 · 53    · but_wait         · "two years in a row, the ball doesn't drop at all"
06:34 · 54    · subscribe        · cine_subscribe
07:37 · 61    · re-hook          · July 2026: first non-NYE drop, 8 times
07:50 · 62    · callback         · "remember the mistake I promised you?"
08:26 · 67    · PAYOFF           · TRUE OR FALSE → TRUE (by the sailors' rules)
08:54 · 70    · re-hook          · pickle at 7 p.m. = midnight in Greenwich
09:48 · 77    · payoff           · "when the ball starts moving at 11:59… a sailor would have checked his watch"
09:58 · 78    · comment ask      · where are you watching from? what does your town drop?
10:06 · 79    · tease            · Banned & Backfired: Coffee
```
Longest gap between re-hooks: 69 s (54 → 61); every chapter ends on an open loop or callback.
