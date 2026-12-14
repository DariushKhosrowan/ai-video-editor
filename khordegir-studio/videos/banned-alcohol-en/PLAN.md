# Alcohol Was Banned. Here's Why It Backfired. — ENGLISH channel publish plan

**Series: Banned & Backfired, episode 3** (after "Christmas Was Banned…" and "Coffee Was Banned…").

Status (2026-12-14): native English script (hand-written on the ep. 2 structure, every fact re-sourced, see `FACT-AUDIT.md` A1–A22; self-critique against the MASTER-PROMPT retention rules, see `gemini/self-critique.md` — no Gemini call this round), 80-beat viral-v2 deck on theme `english-convey` (English, LTR; **lint: 0 errors / 0 warnings**), prompter bundle, stills + contact sheet + slides PDF (80 slides, 0 QA flags), 3 thumbnails, licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (80 beats, 1,481 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/banned-alcohol-en-slides.pdf` | Stills review |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 21 Wikimedia images (PD / CC0 / "no restrictions") with credits |
| `gemini/self-critique.md` | Critique round (rules → fixes, rejected claims) |

Length: 1,481 words ≈ **10:15 at 145 wpm** (10:29 on the 150-wpm lint clock incl. the pause). Hook (beats 1–5) ≈ 38 s; roadmap beat 6 ends at 0:47. For < 10:00 cut beats 15, 31, 50 (see checklist).

## 1. Title
**Pick: Alcohol Was Banned. Here's Why It Backfired.** (44 chars; keeps the series pattern so the playlist reads as a set; "alcohol" + "banned" + "backfired" are the search words.)

A/B (YouTube Test & compare):
1. Alcohol Was Banned. Here's Why It Backfired. ← launch
2. America Banned Alcohol. Al Capone Got Rich.
3. When the US Government Made Alcohol More Poisonous
4. Why Prohibition Failed (And What It Actually Got Right)
5. Why America Really Brought Beer Back in 1933

Accuracy notes: #3 is about *industrial* alcohol (A15) — accurate, but keep the thumbnail away from "they poisoned your drink". #4 is the honest search title (Miron & Zwiebel: it did cut drinking). #5 rests on the Cullen–Harrison Act's title "To provide revenue…" (A18); it doesn't claim revenue was the only reason for repeal. Rejected: "The Ban That Created the Mafia" (the Mafia predates 1920), "The Government Killed 10,000 People" (one contested estimate).

## 2. The hook (beats 1–5, ≈ 38 s)
> Christmas Eve, 1926. A man stumbles into Bellevue Hospital in New York, telling the nurses Santa Claus is right behind him, with a baseball bat. / He dies. By Christmas night, eight people are dead from what they drank. / This is Prohibition. Alcohol is banned. And Washington has ordered industrial alcohol made more poisonous, to scare people off it. / People drank it anyway. *(pause)* / America banned alcohol to fix the country. It backfired. And at the end, I'll show you the one word that says the quiet part out loud.

Promise ("the one word") is paid off at beats 53–54: the 1933 beer law's official title, "An Act **To provide revenue** by the taxation of certain nonintoxicating liquor". The Bellevue scene is called back at 37 (ch. 5 opener) and 78 (ending).

## 3. Chapters (lint clock; re-time from the real take)
```
00:00 Cold open: Bellevue, Christmas Eve 1926
00:47 The noble experiment (1920)
02:08 Speakeasy nation
03:23 The boss: Al Capone
04:42 The chemist's war
06:08 The bill: how Prohibition ended
07:39 Why bans backfire (the numbers + your brain)
09:41 Banned & Backfired
```

## 4. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "THE BAN MADE HIM RICH"** (`thumbnails/thumb-A-made-him-rich.png`) ← **RECOMMENDED**. Capone's 1931 mugshot (a face looking straight at you) vs agents pouring liquor into a sewer, red divider, pill USA · 1920–1933. Face + conflict + a payoff the title doesn't say; still legible at 320×180.
- B: **"32,000 SECRET BARS"** (`thumb-B-32000-secret-bars.png`): du Bois' 1925 *Speakeasy* painting, big gold number. Best second test (number + mystery; the figure is the 1930 police estimate).
- C: **"THE GOVERNMENT ADDED IT" + ☠ POISON** (`thumb-C-more-poison.png`): the sewer raid with a poison label. Strongest curiosity, but the most likely to be read as an overclaim (it was industrial alcohol); test last.

## 5. Description
```
Christmas Eve, 1926: a man stumbles into Bellevue Hospital in New York, convinced Santa Claus is chasing him with a baseball bat. By Christmas night, eight people are dead from what they drank. America had banned alcohol, and Washington had ordered industrial alcohol made more poisonous to scare people off it. People drank it anyway.

Banned & Backfired, episode 3: US Prohibition (1920–1933). The loophole in the law, 32,000 speakeasies in one city, how Al Capone got rich and how taxes finally took him down, the government's "chemist's war", the $11 billion bill, and the one word in the 1933 beer law that says the quiet part out loud. Then the honest numbers (did it actually cut drinking?) and the psychology: reactance, and a 1970s ban on laundry detergent.

Episode 1: Christmas Was Banned. Here's Why It Backfired. Episode 2: Coffee Was Banned. Here's Why It Backfired.

Chapters
00:00 Cold open: Bellevue, Christmas Eve 1926
00:47 The noble experiment (1920)
02:08 Speakeasy nation
03:23 The boss: Al Capone
04:42 The chemist's war
06:08 The bill: how Prohibition ended
07:39 Why bans backfire
09:41 Banned & Backfired

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits
(paste the credit block from img/LICENSES.md, "Credit block for the description")

#History #Prohibition #Psychology
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 6. Tags
prohibition, prohibition history, alcohol was banned, US prohibition 1920, 18th amendment, 21st amendment, repeal of prohibition 1933, speakeasy history, Al Capone, Al Capone tax evasion, chemist's war prohibition, poisoned alcohol prohibition, Cullen-Harrison Act, Volstead Act, did prohibition work, why prohibition failed, reactance theory, psychology of bans, banned and backfired, history explainer

## 7. Pinned comment
> The law that brought beer back in 1933 was officially titled "An Act To provide revenue…" 🍺 What's something you wanted MORE the moment someone banned it? Best answer gets a heart. Episodes 1 (Christmas) and 2 (coffee) are in the Banned & Backfired playlist.

## 8. Shorts (9:16, `python3 -m khordegir reel videos/banned-alcohol-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 1–5 (+ end card "full story on the channel") | 38 s | "Santa Claus with a baseball bat?" | The Christmas Prohibition Turned Deadly 🎄☠️ |
| 2 | 32–35 | 32 s | "How do you catch Al Capone?" | They Couldn't Get Capone for Murder. So… 🧾 |
(Short 2 keeps the "blamed on" wording; don't cut beat 33.)

## 9. Publish time
**Saturday 16 January 2027, 19:00 GMT** = 14:00 ET · 11:00 PT · 20:00 CET · 22:30 Tehran.
Why: Prohibition took effect on **17 January 1920**, so the video is fresh for the **107th anniversary** on Sunday 17 Jan (and the 108th of ratification on the 16th) — a built-in hook for a community post ("107 years ago tomorrow, America went dry") and for search. It also lands mid-Dry January, when "alcohol" searches are up. 19:00 GMT = UK/EU evening and US early afternoon on a weekend. Short 1 on Thu 14 Jan (teaser), Short 2 on Mon 18 Jan, both pointing to the full video.
Alternative (keeps the weekly Tuesday slot pencilled in the coffee plan): **Tuesday 5 January 2027, 19:00 GMT**, framed as "Dry January".

## 10. Retention map (lint clock)
```
00:00 · 1     · hook-consequence · Bellevue, Christmas Eve 1926 (Santa + baseball bat)
00:10 · 2     · stat             · 8 dead by Christmas night
00:24 · 4     · silence          · "People drank it anyway." (pause)
00:28 · 5     · payoff-promise   · "the one word that says the quiet part out loud" (paid off 53–54)
01:00 · 9     · myth-bust        · TRUE OR FALSE: drinking was a crime → FALSE
01:07 · 10    · open loop        · "Keep that loophole in mind"
01:22 · 12    · stat (planted)   · alcohol = 30 % of federal tax revenue (paid off 48)
02:01 · 17    · open loop        · "Somewhere you had to whisper."
02:23 · 20    · stat             · 32,000 speakeasies (1930 police estimate)
03:16 · 26    · open loop        · a 6th-grade dropout runs Chicago
03:23 · 27    · subscribe        · cine_subscribe (34 %)
04:17 · 34    · guess            · what took Capone down? → Taxes (35)
04:35 · 36    · open loop        · "It was a chemist."
04:42 · 37    · callback         · the man at Bellevue
05:12 · 41    · freeze           · up to 10 % methyl alcohol
06:00 · 46    · but_wait         · did it at least stop the drinking? (answered 60–62)
06:15 · 48    · callback/payoff  · "Remember that thirty percent?" → $11 B
06:52 · 53–54 · PAYOFF           · "To provide revenue" — "Not morals. Revenue."
07:32 · 59    · question         · did it reduce drinking?
07:47 · 61–62 · honest payoff    · ~30 % → 60–70 %
08:15 · 64–65 · callback         · Brehm (eps. 1–2) → reactance
08:32 · 67–70 · study            · Miami detergent ban
09:02 · 71    · you-moment       · "illegal from tomorrow — want one tonight?"
09:23 · 74    · honest re-hook   · "does every ban fail? No…"
09:52 · 77    · series callback  · coffee → Lloyd's vs alcohol → a tax bill
10:03 · 78    · hook payoff      · the man at Bellevue
10:14 · 79    · comment question
10:22 · 80    · tease            · ep. 4
```
