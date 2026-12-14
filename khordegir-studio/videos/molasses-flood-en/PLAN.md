# The Day a Wave of Molasses Hit Boston — ENGLISH channel publish plan

**English Convey · standalone history episode, cross-linked to Banned & Backfired** (the Prohibition twist in chapter 7 hands viewers straight to the series' Alcohol episode).

Status (2026-12-14): native English script written from fact-checked sources (see `FACT-AUDIT.md`, facts M1–M26 with URLs), 80-beat viral-v2 deck on theme `english-convey` (English, LTR, presenter hidden; lint: 0 errors / 0 warnings), prompter bundle, stills + contact sheet + 80-page slides PDF (0 QA flags), 3 thumbnails, image licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (80 beats, 1,426 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/molasses-flood-en-slides.pdf` | Stills review |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 20 Wikimedia images (16 PD, 4 CC BY / BY-SA) with credits |

Length: 1,426 words ≈ **9:50 at 145 wpm** (10:08 on the 150-wpm lint clock incl. the pause). Hook (beats 1–6) ≈ 37 s; roadmap beat 7 ends at 0:46.

## Why this topic, why now
- **Anniversary hook:** 15 January 2027 is the 108th anniversary, and the very next day (16 Jan) is the anniversary of the 18th Amendment's ratification — the episode's twist. Searches for "molasses flood" spike every mid-January.
- **Proven viral history question:** HISTORY's year-end "Most Astonishing True Stories of 2026" compilation (published 9 Dec 2026) features Boston's Great Molasses Flood; "weird but true" animated history explainers are the format trending in Dec 2026 (AI Video Radar, 1 Dec 2026).
- **Channel fit:** "wait, that really happened?" + a myth check (40-ft wave, anarchist bomb) + a Prohibition link that feeds the Banned & Backfired series (ep. 3 Alcohol, pencilled for Tue 5 Jan 2027 / Dry January).
- Not a repeat: no branch or folder covers it (checked all `video/*` branches and `khordegir-studio/videos/` on 2026-12-14).

## 1. Title
**Pick: The Day a Wave of Molasses Hit Boston** (37 chars). Plain, true, and the image does the work: molasses + wave is the paradox.

A/B (YouTube Test & compare):
1. The Day a Wave of Molasses Hit Boston ← launch
2. How a Slow, Sticky Syrup Killed 21 People in Boston
3. Boston's Strangest Disaster Was Made of Molasses
4. They Blamed Anarchists. The Molasses Tank Had Leaked for Years.

All four are supported by the audit (21 deaths M3; leaks from 1915 M8; anarchist claim M18–M19). Avoid "deadliest", "40-foot" or "tsunami" in titles: the first is untrue, the second is the myth we bust, the third is a figure of speech.

## 2. The hook (beats 1–6, ≈ 37 s)
> Boston, January 15th, 1919. Just after noon, a police officer picks up a street call box to phone in his report. / Then he hears a sound like machine guns. / He shouts into the phone: there's a wave of molasses coming down Commercial Street! / Molasses. Sweet, sticky, famously slow. It will kill twenty-one people. / And the very next day, America makes a decision that makes this story even stranger. *(pause)* / So how does a slow syrup outrun a crowd? And who was really to blame?

Date + place + person in the first line. Promise ("the very next day, America makes a decision") is paid off at beats 66–71 (ratification of Prohibition, 16 Jan 1919), with a callback at beat 65. The two hook questions are answered in chapters 5 (physics) and 6 (the anarchist alibi).

## 3. Thumbnails (1280×720, text checked at full size and at 320×180)
- **B: "SYRUP AT 35 MPH"** (`thumbnails/thumb-B-35-mph.png`) ← **RECOMMENDED**. Glossy molasses dripping off a spoon vs the wrecked elevated railway, split by a red bar; red pill BOSTON · 1919. It complements the title instead of repeating it (title = what happened, thumbnail = the paradox), and the number is the most readable element at 320 px. 35 mph is the standard historical estimate (M11).
- A: "A WAVE OF MOLASSES" (`thumb-A-wave-of-molasses.png`): the 1919 aftermath photo tinted molasses-brown. Strongest pairing with title #2 or #3; best second test.
- C: "THEY HID THE LEAKS" (`thumb-C-they-hid-the-leaks.png`): the tank before the disaster, red ring. Pair with title #4; test last.

## 4. Description
```
On 15 January 1919, a 50-foot tank on Boston's waterfront burst, and a wave of molasses swept through the North End at an estimated 35 mph. Twenty-one people died and about 150 were injured.

How does a famously slow syrup become deadly? Why did the company blame anarchists? And what did America decide the very next day? The leaking tank that was painted brown, the 116 cadets who ran into the flood, the 2016 Harvard experiments with corn syrup in a walk-in fridge, the six-year case that changed building rules, and the Prohibition twist.

Chapters
00:00 Boston, 15 January 1919
00:46 The tank that leaked
02:18 12:40 p.m.
03:31 Trapped
04:52 The physics of a slow killer
06:17 The anarchist alibi
07:52 The next day
08:47 Under the ball field

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits
(paste the credit block from img/LICENSES.md, "Credit block for the description")

Watch next: Banned & Backfired — Coffee Was Banned. Here's Why It Backfired. / Alcohol (episode 3)

#History #Boston #MolassesFlood
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 5. Tags
great molasses flood, boston molasses disaster, molasses flood 1919, boston 1919, north end boston history, purity distilling, united states industrial alcohol, molasses tank, weird history, strange disasters, history explainer, prohibition 1919, eighteenth amendment, nicole sharp molasses physics, non-newtonian fluid history, langone park, english convey

## 6. Pinned comment
> 108 years ago this week, a wave of molasses ran down Commercial Street in Boston. 🍯 Had you heard of it before today, and where are you watching from? The twist in chapter 7 leads straight into our Banned & Backfired episode on alcohol. 🍺

## 7. Shorts (9:16, `python3 -m khordegir reel videos/molasses-flood-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 1–5 (+ end card "full story on the channel") | 30 s | "A wave of… molasses?" | The Molasses Wave That Hit Boston 🍯 |
| 2 | 15–18 | 25 s | "They fixed the leaks by…" | They Painted the Leaking Tank Brown |
| 3 | 66–71 | 45 s | "The very next day…" | The Day After the Molasses Flood, America Banned… |

## 8. Publish time
**Friday 15 January 2027, 19:00 GMT** = 14:00 ET (Boston) · 11:00 PT · 20:00 CET · 22:30 Tehran.
Why: the **108th anniversary** of the flood, on the day people search it; 19:00 GMT catches UK/EU evening and US early afternoon, and the 16 January Prohibition anniversary keeps it relevant the next day. Post Short 1 on Tue 12 Jan (teaser), Short 2 on Thu 14 Jan, Short 3 on Sat 16 Jan (ratification anniversary), each pointing to the full video. End screen → Banned & Backfired ep. 3 (Alcohol), if it is live by then; otherwise ep. 2 (Coffee).

## 9. Retention map (lint clock)
```
00:00 · 1–3   · hook-evidence   · 15 Jan 1919, call box, "a wave of molasses coming down Commercial Street"
00:18 · 4     · stakes          · 21 dead
00:23 · 5     · payoff-promise  · "the very next day, America makes a decision" (paid off 66–71)
00:30 · 6     · questions       · how? who was to blame? (answered ch. 5–6)
01:53 · 17    · guess           · what did they do about the leaks? → paint it brown (18)
02:05 · 19    · open loop       · "fills the tank almost to the top. What happens next?"
02:51 · 26    · open loop       · "How tall was it? … Hold that thought." (paid off 76–77)
03:24 · 31    · but_wait        · "molasses doesn't drain away… It stays."
04:17 · 38    · freeze          · "Maria, 10, did not."
04:44 · 42    · question        · "How can a liquid that slow be that deadly?"
05:51 · 51    · payoff          · fast enough to knock you down, thick enough to trap you
06:08 · 53    · but_wait        · "Why did it burst? The company had an answer ready."
07:02 · 60    · myth-bust       · TRUE OR FALSE: anarchists blew it up → FALSE
07:45 · 65    · callback        · "remember that decision… the very next day?"
07:52 · 66    · subscribe       · cine_subscribe
08:16 · 69    · PAYOFF          · one day after the flood, the nation locked in Prohibition
08:36 · 71    · open loop       · "beverage purposes" → "what's on that spot today?"
09:20 · 76–77 · myth-bust       · the 40-ft plaque → probably false (≈15–25 ft)
09:51 · 79    · comment ask     · had you heard of it? where are you watching from?
10:00 · 80    · tease           · Banned & Backfired: Alcohol
```
