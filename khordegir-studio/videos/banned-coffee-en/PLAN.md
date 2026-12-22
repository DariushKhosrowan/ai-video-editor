# Coffee Was Banned. Here's Why It Backfired. — ENGLISH channel publish plan

**Series: Banned & Backfired, episode 2** (after "Christmas Was Banned. Here's Why It Backfired"; next: Alcohol / Prohibition).

Status (2026-12-14): native English script (Gemini call 01 beat draft + hooks → my fact-checked v1 → Gemini call 02 critique/titles/thumbnails → fixes; see `gemini/applied.md`, `FACT-AUDIT.md`), 80-beat viral-v2 deck on theme `english-convey` (English, LTR; lint: 0 errors / 0 warnings), prompter bundle, stills + contact sheet + slides PDF (80 slides, 0 QA flags), 3 thumbnails, licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (80 beats, 1,396 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/banned-coffee-en-slides.pdf` | Stills review |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 16 Wikimedia images (PD / CC0) with credits |
| `gemini/` | Prompts, raw outputs, verified facts, v1, what was applied/rejected |

Length: 1,396 words ≈ **9:40 at 145 wpm** (9:55 on the 150-wpm lint clock incl. the pause). Hook (beats 1–6) ≈ 38 s; roadmap beat 7 ends at 0:47.

## 1. Title
**Pick: Coffee Was Banned. Here's Why It Backfired.** (43 chars; series pattern; Gemini's #1).

A/B (YouTube Test & compare):
1. Coffee Was Banned. Here's Why It Backfired. ← launch
2. The King Who Tried to Ban Coffee (And Failed in 10 Days)
3. How a Coffee Ban Created Lloyd's of London — ⚠ test only with care: the ban didn't literally *create* Lloyd's; prefer #2/#4
4. Why 17th-Century Kings Were Terrified of Coffee
5. The Illegal Drink That Built Lloyd's of London

(2–4 from Gemini call 02; #3 flagged; #5 mine, replacing Gemini's "The Illegal Bean That Built the World Economy", an overclaim.)

## 2. The hook (beats 1–6, ≈ 38 s)
> London, December 29th, 1675. Charles the Second orders every coffee house in his kingdom shut down. / No coffee. No tea. No chocolate. Not even sherbet. / His reason? These places spread False, Malitious and Scandalous Reports, to the defamation of his government. / The ban starts January 10th. But on January 8th, the king backs down. / Ten days. That's how long England's coffee ban survived, and it never even started. *(pause)* / Kings and sultans kept trying this. It kept backfiring. And one coffee house grew into a name you still see today.

Promise ("a name you still see today") is paid off at beats 46–55 (Lloyd's of London). Base: Gemini call 01 hook "The King vs The Cup", rewritten with the proclamation's own words and shortened after call 02 ("hit the 10-day failure fast").

## 3. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "IT LASTED 10 DAYS"** (`thumbnails/thumb-A-lasted-10-days.png`) ← **RECOMMENDED**. Charles II (J. M. Wright) vs a macro of coffee beans under a red ⛔, red pill LONDON · 1675. A face + a clear conflict + a number; complements the title instead of repeating it. Based on Gemini's launch pick ("BANNED FOR 10 DAYS"), reworded so it doesn't echo "Banned" in the title.
- B: "THEY FEARED THIS" (`thumb-B-they-feared-this.png`): the 17th-c London coffee-house print with a red ring on the talking table. Best second test (the "talk, not the drink" angle).
- C: "DRINK BEER INSTEAD" (`thumb-C-drink-beer-instead.png`): Frederick the Great + NO COFFEE stamp over beans. Funny, but it's chapter 6, not the hook; test last.

## 4. Description
```
In December 1675, King Charles II ordered every coffee house in England shut down, accusing them of spreading "False, Malitious and Scandalous Reports". Ten days later, before the ban even started, he backed down.

Kings and sultans kept trying to ban coffee, and it kept backfiring. Mecca in 1511. Istanbul in 1633 (and the famous beheading stories: legend or history?). London's "penny universities", where a king tried to turn coffee-house owners into informers. Frederick the Great's "My people must drink beer". And the coffee house that grew into Lloyd's of London.

Then the psychology: reactance (Brehm, 1966), and why rulers fear places where people talk.

Banned & Backfired, episode 2. Episode 1: Christmas Was Banned. Here's Why It Backfired. Next: Alcohol.

Chapters
00:00 Cold open: London, 29 December 1675
00:47 The inspector of Mecca (1511)
01:55 The sultan and the fire (Istanbul, 1633)
03:09 The penny universities (London)
05:28 From coffee cup to Lloyd's
06:54 The beer king (Prussia, 1777)
07:44 Why rulers fear a coffee house
09:22 Banned & Backfired

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits
(paste the credit block from img/LICENSES.md, "Credit block for the description")

#History #Coffee #Psychology
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 5. Tags
coffee history, coffee was banned, when coffee was illegal, Charles II coffee house ban, 1675 coffee proclamation, coffee house history, penny universities, Lloyd's of London history, Edward Lloyd coffee house, Murad IV coffee ban, Ottoman coffee ban, Mecca 1511 coffee, Frederick the Great coffee, reactance theory, psychology of bans, banned and backfired, history explainer

## 6. Pinned comment
> Charles II's coffee ban lasted 10 days and never even started. ☕ What's something you wanted MORE the moment someone banned it? Best answer gets a heart. Episode 1 (Christmas) is in the Banned & Backfired playlist, and alcohol is next. 🍺

(Gemini's draft — "your morning latte is a threat to the government" — was rewritten: it put words in the king's mouth.)

## 7. Shorts (9:16, `python3 -m khordegir reel videos/banned-coffee-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 1–6 (+ end card "full story on the channel") | 38 s | "The shortest ban in history?" | The 10-Day Coffee Ban ☕ |
| 2 | 47–55 | 45 s | "This coffee house became Lloyd's" | The Coffee House That Became Lloyd's of London ☕ |

Short 1 from Gemini call 02. Gemini's second idea (beats on the Prussian "coffee sniffers") was **not** used: a Short built around a "reportedly" claim loses the hedge once clipped; replaced with the fully sourced Lloyd's story.

## 8. Publish time
**Tuesday 29 December 2026, 19:00 GMT** = 14:00 ET · 11:00 PT · 20:00 CET · 22:30 Tehran.
Why: the **351st anniversary of the proclamation (29 Dec 1675)** — a built-in news hook for the title/description and community post; 19:00 GMT is UK/EU evening and US early afternoon, so it gathers first-hour views in Europe and peaks again into the US evening. Post Short 1 on Mon 28 Dec (teaser), Short 2 on Thu 31 Dec, both pointing to the full video. Episode 3 (Alcohol) is pencilled for Tue 5 Jan 2027 (Dry January), so the end screen and pinned comment already point there.

## 9. Retention map (lint clock)
```
00:00 · 1–3   · hook-evidence   · 29 Dec 1675 → "False, Malitious and Scandalous Reports"
00:17 · 4–5   · twist/silence   · U-turn on 8 Jan → "Ten days" (pause)
00:30 · 6     · payoff-promise  · "a name you still see today" (paid off 46–55)
01:22 · 14    · myth-bust       · TRUE OR FALSE: Khair Beg executed → FALSE
01:47 · 17    · open loop       · "a fire, a sultan, and some very dark legends"
02:26 · 23–24 · myth-bust       · Murad beheading in disguise → LEGEND
03:00 · 27    · but_wait        · "the most revealing ban… Back to London"
03:46 · 33    · re-hook         · lord + shoemaker = "a social network, with real tables"
04:09 · 36    · question        · "why shut them all down?"
05:10 · 44    · payoff          · "turn the owner into his informer"
05:28 · 46    · callback        · "Remember that name I promised you?"
06:30 · 54    · PAYOFF          · Lloyd's of London
06:45 · 56    · guess           · which drink? → beer (59)
06:54 · 57    · subscribe       · cine_subscribe
07:44 · 65–68 · psychology      · Brehm callback → reactance
08:15 · 69    · you-moment      · "coffee is illegal from tomorrow — want one now?"
08:35 · 71    · callback        · "Now I really want to go."
09:03 · 75    · honest re-hook  · "does every ban fail? No…"
09:29 · 78    · series callback · football (ep. 1) vs insurance market (ep. 2)
09:48 · 80    · tease           · ep. 3: alcohol
```
