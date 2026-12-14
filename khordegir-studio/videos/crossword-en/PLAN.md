# The Crossword That Almost Gave Away D-Day — ENGLISH channel publish plan

**English Convey · standalone history episode** (the crossword from its 1913 birth to the 1944 D-Day codeword scare), timed for **Crossword Puzzle Day, Mon 21 Dec 2026** (the puzzle's 113th birthday) and cross-linked to "Christmas Was Banned" (end screen; it publishes two days earlier).

Status (2026-12-14): native English script written from fact-checked sources (see `FACT-AUDIT.md`, facts C1–C33 with URLs), 80-beat viral-v2 deck on theme `english-convey` (English, LTR, presenter hidden; lint: **0 errors / 0 warnings**), prompter bundle, stills + contact sheet + 80-page slides PDF (0 QA flags), 3 thumbnails, image licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (80 beats, 1,392 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py (same tool as banned-coffee-en / frost-fair-en) |
| `process/fetch_images.py` | Downloads the Wikimedia images, records licences (`img/licenses.json`), fits to 1920×1080 |
| `process/make_previews.py` | Builds the contact sheet + slides PDF from batch-rendered stills |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/crossword-en-slides.pdf` | Stills review (rendered in batches of ≤12; sheet + PDF assembled from the batch JPEGs) |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 24 Wikimedia images + 7 `-full` crops for thumbnails: PD / CC BY / CC BY-SA, with credits |

Length: 1,392 words ≈ **9:36 at 145 wpm**, ≈ 9:00 at a brisk 155 wpm (9:54 on the 150-wpm lint clock incl. the pause). Hook (beats 1–6) ≈ 38 s; roadmap beat 7 ends at 0:46. If the take runs long, cut beats 34 (football), 22 (LA library) and 77 (still everywhere) first: ≈ 25 s.

## Why this topic, why now
- **A date hook on publish day:** 21 December is Crossword Puzzle Day, the anniversary of Arthur Wynne's first "Word-Cross" (New York World, 21 Dec 1913). In 2026 it falls on a Monday and it's the puzzle's 113th birthday; calendar/explainer sites are already pushing it (AnyTopic, 13 Dec 2026; Days of the Day; crossword.tools, Dailydle and Gralon history pieces, 26 Nov – 10 Dec 2026).
- **The D-Day crossword is back in the news:** British Heritage published new archive detail from the Cornelius Ryan papers (Ohio University) on 16 Nov 2026; Sky HISTORY ran "Were D-Day secrets leaked in a newspaper crossword puzzle?" (Sept 2026) alongside *World War II with Tom Hanks*; Bryan Agoncillo's "secret history of the crossword" (22 Nov 2026).
- **Word games are peak mainstream:** daily-puzzle culture (NYT Games, Wordle-likes) keeps "crossword" a huge search term; USA Today's crossword celebrities piece (11 Dec 2026), the Guardian's setter project (1 Dec 2026), Will Shortz interview (4 Dec 2026).
- **Viral history question with layers:** "a crossword nearly gave away D-Day?" → the puzzle was invented as a Christmas filler → America panicked about it → the Telegraph used it to find codebreakers → five D-Day codenames in five weeks → MI5 at the door → a 14-year-old's confession 40 years later (and doubts about it). Several "wait, that really happened?" moments.
- **Channel fit:** history + surprising facts, no self-help, not winter/cold-weather. Not a repeat: checked every remote `video/*` branch and every folder under `khordegir-studio/videos/` on 2026-12-14 (Christmas, Coffee, Alcohol/Prohibition, Resolutions, Molasses Flood, Ball Drop, Frost Fair, english-convey-video1/2/3, ensaf-mehrabani). Branch `video/crossword-en` claimed first (commit 702dc1f).

## 1. Title
**Pick: The Crossword That Almost Gave Away D-Day** (41 chars). A concrete, surprising pairing (a puzzle + D-Day); "almost" keeps it honest.

A/B (YouTube Test & compare):
1. The Crossword That Almost Gave Away D-Day ← launch (pair with thumbnail A)
2. How a 12-Minute Crossword Test Found Codebreakers for Bletchley Park (pair with thumbnail B)
3. Five D-Day Secrets Turned Up in a Newspaper Crossword (pair with thumbnail A)
4. Was the D-Day Crossword "Leak" a 14-Year-Old Schoolboy? (pair with thumbnail C)

All four are supported by the audit: codenames in the answers (C1–C4); "almost gave away" = alarm, not an actual leak to the enemy (C8); the 12-minute contest and recruitment (C16–C18; "found codebreakers" = some solvers were recruited, not "all codebreakers"); five codenames 2 May – 1 June (C3); the schoolboy is a claim, so #4 is a question with "leak" in quotes (C9–C13). Avoid: "spy", "MI5 arrested a spy", "the crossword that leaked D-Day", "the Nazis knew", "Enigma was cracked by a crossword".

## 2. The hook (beats 1–6, ≈ 38 s)
> England, May the second, 1944. The Daily Telegraph crossword: seventeen across, One of the U.S. Four letters. / The answer is Utah. Harmless. Except Utah is also the secret codename for a beach in Normandy. / Within a month, the answers include Omaha, Overlord, Mulberry and Neptune. All D-Day secrets. / And the headmaster behind the crossword gets a visit from MI5. / Was he a spy? Stay to the end, because forty years later, someone came forward with the answer. *(pause)* / So how did a crossword nearly give away D-Day?

Date + place + named paper in the first line, plus a clue the viewer can solve in their head. Promise ("forty years later, someone came forward") is paid off at beats 67–72 (Ronald French) and honestly complicated at 74–75. The hook's "Utah" is called back at 54, and "made weeks ahead" (36) is called back at 64.

## 3. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "OVERLORD · IN THE CROSSWORD"** (`thumbnails/thumb-A-overlord-grid.png`) ← **RECOMMENDED**. "Into the Jaws of Death" (Omaha Beach, 6 June 1944) under a row of eight crossword squares spelling OVERLORD, a red TOP SECRET stamp and a MAY 1944 pill. The grid + the landing craft tell the whole story in one glance; the letters stay readable at 320 px; it complements the title (title = what almost happened, thumbnail = the actual answer word).
- B: "12 MINUTES · CODEBREAKER TEST" (`thumb-B-12-minutes.png`): Bletchley Park mansion, giant gold 12. Pair with title #2; test second.
- C: "THE LEAK WAS A KID?" (`thumb-C-schoolboy.png`): Utah Beach, AGE 14 · 1944 pill. Question mark because French's account is disputed. Pair with title #4; test last.

## 4. Description
```
On 2 May 1944, the Daily Telegraph crossword asked for "One of the U.S." in four letters. The answer was UTAH, which was also the top-secret codename for a D-Day beach. Within a month the answers included OMAHA, OVERLORD, MULBERRY and NEPTUNE, and MI5 came to see the headmaster who set the puzzles.

How did a game invented as a Christmas filler in 1913 end up in a wartime security scare? Why did the New York Times call crosswords a "sinful waste", then start its own after Pearl Harbor? How did a 12-minute crossword test help find codebreakers for Bletchley Park? And who, 40 years later, said he knew where the D-Day words really came from?

Happy Crossword Puzzle Day: the crossword is 113 years old today.

Chapters
00:00 England, May 1944
00:46 A puzzle for Christmas
01:47 The craze
03:30 The cryptic twist
04:27 Twelve minutes
06:03 Five answers
08:04 The real leak
09:17 The puzzle today

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits
(paste the "Credit block for the description" from img/LICENSES.md)

Watch next: Christmas Was Banned. Here's Why It Backfired.

#History #DDay #Crossword
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 5. Tags
d-day crossword, daily telegraph crossword, crossword history, first crossword, arthur wynne, crossword puzzle day, leonard dawe, operation overlord, d-day codenames, utah beach, omaha beach, mulberry harbour, mi5, bletchley park, bletchley park crossword, codebreakers, ww2 history, weird history, history explainer, english convey

## 6. Pinned comment
> 17 across, May 1944: "One of the U.S." (4). The answer was UTAH, and a few weeks later MI5 was asking questions. 🧩 So what do you believe: spy, coincidence, or schoolboy? And could you finish a cryptic crossword in under 12 minutes?

## 7. Shorts (9:16, `python3 -m khordegir reel videos/crossword-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 1–6 (+ end card "full story on the channel") | 38 s | "This crossword answer was a D-Day secret" | The Crossword That Almost Gave Away D-Day 🧩 |
| 2 | 40–46 | 56 s | "Solve it in 12 minutes, get a secret job?" | The 12-Minute Crossword That Found Codebreakers |
| 3 | 67–72 | 46 s | "40 years later, a schoolboy spoke up" | Who Put D-Day's Secrets in the Crossword? |

## 8. Publish date
**Monday 21 December 2026, 17:00 GMT** = 12:00 ET · 09:00 PT · 18:00 CET · 20:30 Tehran.
Why: 21 December is Crossword Puzzle Day, the exact anniversary of the first crossword (21 Dec 1913), so the title, description line and a community post ("113 years ago today, the first crossword was printed") all land on the day people search for it. 17:00 GMT = UK early evening and US lunchtime on the first day of the Christmas week, when people have time for puzzles. No clash with the other episodes (Christmas 19 Dec, Resolutions 27 Dec, Coffee 29 Dec, Ball Drop 30 Dec, Alcohol 5 or 16 Jan, Frost Fair 9 Jan, Molasses 15 Jan): nearest neighbours are Sat 19 Dec (Christmas, which this video's end screen points to) and Sun 27 Dec (Resolutions).
Shorts: Short 1 on **Sun 20 Dec** (teaser; not Sat 19 Dec, which is Christmas's launch day), Short 2 on Wed 23 Dec, Short 3 on Mon 28 Dec, each pointing to the full video. End screen → Christmas Was Banned. Here's Why It Backfired (live since 19 Dec).

## 9. Retention map (lint clock)
```
00:00 · 1     · hook-consequence · 2 May 1944, 17 across "One of the U.S." (4)
00:07 · 2     · hook-evidence    · UTAH = secret beach (called back at 54)
00:14 · 3     · hook-evidence    · Omaha, Overlord, Mulberry, Neptune
00:25 · 5     · payoff-promise   · "forty years later, someone came forward" (paid off 67–72, complicated 74–75)
00:34 · 6     · question         · how did a crossword nearly give away D-Day?
01:40 · 15    · but_wait         · "in 1924, it explodes"
02:59 · 26    · true/false       · did the NYT start its own? TRUE (payoff 27–28)
03:23 · 29    · open loop        · "something much more devious"
04:12 · 36    · open loop        · "they work weeks ahead. Remember that." (callback 64)
04:21 · 37    · chapter progress · "serious people start reading the crossword"
04:27 · 38    · subscribe        · cine_subscribe
05:13 · 44    · cine_tease       · "Confidential", a matter of national importance
05:57 · 49    · but_wait         · "it happens again. And again. And again."
06:30 · 54    · callback         · UTAH from the hook
07:09 · 60    · guess            · spy, fluke, or something else?
07:44 · 64    · callback         · made weeks ahead, no calendar
07:58 · 66    · but_wait         · "hidden for forty years"
08:46 · 72    · PAYOFF           · "the leak, French said, was a schoolboy. Him."
09:00 · 74    · true/false       · everyone accepts it? FALSE
09:06 · 75    · open loop        · "so which story is true?"
09:40 · 79    · comment ask      · spy, coincidence, or schoolboy?
09:46 · 80    · tease            · Christmas Was Banned episode
```
Longest gap between re-hooks: ≈ 79 s (15 → 26); every chapter ends on an open loop, but_wait, chapter progress or tease.
