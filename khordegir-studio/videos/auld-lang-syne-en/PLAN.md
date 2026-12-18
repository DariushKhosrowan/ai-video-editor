# Auld Lang Syne: The Real Story Behind the Song Nobody Understands — ENGLISH channel publish plan

**Standalone history/facts episode** (not part of Banned & Backfired). Built for **New Year's Eve 2026**: "Auld Lang Syne meaning / history / who wrote it / why do we sing it" searches peak every 31 December, and BBC, Library of Congress, Smithsonian and Britannica all publish explainers each year. Evergreen every December, and again at **Burns Night, Monday 25 January 2027**.

Status (2026-12-18): native English script (every fact sourced, see `FACT-AUDIT.md` F1–F50), 80-beat viral-v2 deck on theme `english-convey` (English, LTR; **lint: 0 errors / 0 warnings**), prompter bundle, stills + contact sheet + slides PDF, 3 thumbnails, image licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (80 beats, ~1,495 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/auld-lang-syne-en-slides.pdf` | Stills review |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 23 Wikimedia images (PD / CC0 / CC BY / CC BY-SA) with credits — **CC images need the credit block in the description** |

Length: ~1,495 words ≈ **10:20 at 145 wpm** (10:35 on the 150-wpm lint clock incl. the pause). Hook (beats 1–5) ≈ 37 s; roadmap beat 6 ends at 0:47. Want it shorter (~9:45)? Cut beats **14** (Ramsay), **38** (the Queen, single-source) and **65** (China): ≈ 25 s, no loop lost.

## 1. Title
**Pick: Auld Lang Syne: The Real Story Behind the Song Nobody Understands** (65 chars; "Auld Lang Syne" + "real story" matches the searches that spike on 31 Dec; "nobody understands" is the curiosity gap, backed by the BBC's own framing: "words most people do not know or fully understand".)

A/B (YouTube Test & compare):
1. Auld Lang Syne: The Real Story Behind the Song Nobody Understands ← launch
2. Burns Didn't Write All of "Auld Lang Syne" (The Real Story)
3. The Strange Story of Auld Lang Syne: Late Tune, Cigars and Malaga Wine
4. Nobody Knows What "Auld Lang Syne" Means. Here's the Answer.
5. "Auld Lang Syne" Explained: Who Wrote It, What It Means, Why We Sing It

Accuracy notes: #2 — Burns wrote at least two verses and reworked the rest from older material (F6, F10, F11), so "not all" is accurate, "didn't write it" would not be. "Late tune": the tune was paired with the words after Burns died — never say Burns hated today's tune (F13). #4 is accurate: the video explains the meaning (F43–F46), but "nobody knows" is hyperbole, so use it only as a test. Rejected: "Burns Stole Auld Lang Syne" (overclaim), "Guy Lombardo Invented New Year's Eve" (false, F23/YALE).

## 2. The hook (beats 1–5, ≈ 37 s)
> Every New Year's Eve, millions of people link arms and sing a song they don't understand. / The words are in Scots. The tune came after its poet died. And he claimed he only wrote it down. / So who really wrote Auld Lang Syne? And why does the whole world sing it at midnight? / And the man who popularised it in America was Canadian. A cigar company paid for it. *(pause)* / Stay to the end. I'll show you the tune that came late, the cigars, and what it really means.

Promises and payoffs: **who really wrote it** → beats 7–17 (Aytoun's 1711 poem, Burns's rewrites, the Malaga manuscript at 16, quiz at 17). **The tune that came late** → ch.3 (19–29, paid at 23: "1799, three years after Burns was dead"). **The Canadian / the cigars** → ch.5 (40–45; cigars at 45). **What it really means** → ch.8 (70–75; the "for the sake of" myth-buster at 75).

## 3. Chapters (lint clock; re-time from the real take)
```
00:00 Cold open: millions singing, nobody understands
00:48 An old song, written down (Burns, 1788)
02:30 The tune that came late (1799)
03:54 From Hogmanay to New York
05:14 The Canadian who owned midnight (Guy Lombardo)
06:36 The song of truces (1914, 1865, 1997)
07:49 A song that conquered the world (Japan, Korea)
09:01 What it actually means
```

## 4. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "WHO REALLY WROTE IT?"** (`thumbnails/thumb-A-who-really-wrote-it.png`) ← **RECOMMENDED**. Burns's portrait beside his own manuscript, red divider, pill AULD LANG SYNE. A face, a handwritten page, and a question: the clearest read at 320×180; matches the title's curiosity gap.
- B: **"THE TUNE WAS ADDED AFTER HE DIED"** (`thumb-B-tune-after-death.png`): sheet music from the 1799 Thomson setting. Strong curiosity; accurate (F14). Best second test.
- C: **"NEW YEAR'S SPONSORED BY CIGARS"** (`thumb-C-cigars.png`): Guy Lombardo in a gold ring over Times Square. Funniest, but only accurate as "the Lombardo New Year broadcast was sponsored by Robert Burns cigars" (F30), so test last and keep the title honest.

## 5. Description
```
Every New Year's Eve, millions of people link arms and sing "Auld Lang Syne". But who really wrote it? Why was the tune added only after Robert Burns died? How did a Canadian bandleader, and a cigar brand, help make it the sound of midnight? And what do the words actually mean?

A true story from a 1788 letter to Mrs Dunlop, a 1711 poem, a lost "Malaga wine" verse, the Christmas Truce, a Japanese graduation song and a Korean anthem.

Chapters
00:00 Cold open
00:48 An old song, written down
02:30 The tune that came late
03:54 From Hogmanay to New York
05:14 The Canadian who owned midnight
06:36 The song of truces
07:49 A song that conquered the world
09:01 What it actually means
(re-time from the real take before publishing)

Sources: Library of Congress (Folklife Today, "Auld Acquaintance for the New Year"); BBC News, "How Auld Lang Syne took over the world"; Smithsonian Sidedoor, "Auld Lang What?"; Illinois Public Media, "A Brief History of Auld Lang Syne"; Yale UP London blog; Britannica; Wikipedia.

[paste the image credit block from img/LICENSES.md here — required for the CC images]

#AuldLangSyne #NewYearsEve #History
```

## 6. Tags
auld lang syne, auld lang syne history, auld lang syne meaning, who wrote auld lang syne, robert burns, why do we sing auld lang syne, new year's eve traditions, hogmanay, guy lombardo, history of new year's eve, scottish history, english convey, history facts, untold history

## 7. Pinned comment
"Which fact surprised you most: the tune arriving after Burns died, the Malaga wine in his first draft, or the cigars? And what do you do at midnight: cross arms at the last verse, or from the start? 🥂"

## 8. Shorts (≈ 45 s each, from the same deck)
1. **"Burns's first draft toasts Malaga wine"**: beats 12–16.
2. **"The cigar brand behind Auld Lang Syne"**: beats 40–46.
3. **"You're crossing your arms wrong (the Scottish way)"**: beats 35–37.

## 9. Publish time
**Wednesday 30 December 2026, 16:00 GMT**: one day before New Year's Eve, so it is indexed when searches peak on the 31st. Order with other packages: Resolutions (Sun 27 Dec) → Coffee (Tue 29 Dec) → this (Wed 30 Dec). Re-promote on Burns Night, **Monday 25 January 2027** (community post + Short 3).

## 10. Retention map (real script.md times, lint clock)
| Time | Beat | Device |
|---|---|---|
| 0:00 | 1 | hook: "a song they don't understand" |
| 0:22 | 4 | pause + Canadian/cigar open loop |
| 0:30 | 5 | payoff promise |
| 1:17 | 11 | question "writer or collector?" |
| 2:01 | 16 | Malaga-wine twist |
| 2:10 | 17 | true/false quiz (re-hook) |
| 2:29 | 19 | "the twist I promised" |
| 3:31 | 27 | "But wait" (Burns's real tune?) |
| 4:36 | 35 | "But wait" (crossed arms) |
| 5:45 | 45 | cigars payoff |
| 5:59 | 47 | "But wait" (another theory) |
| 7:00–7:18 | 54–55 | Civil War / Grant |
| 8:35 | 66 | "why does it travel?" |
| 9:45 | 75 | true/false "for the sake of" (re-hook) |
| 10:22 | 79 | comment question |
