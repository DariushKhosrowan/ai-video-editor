# Blue Monday Was Invented by a Travel Agency — ENGLISH channel publish plan

**Series: Banned & Backfired, episode 4** (after Christmas, Coffee and Alcohol). It breaks the "Banned" title pattern on purpose: this time nothing is banned, a feeling is invented. The end screen loops back to episode 1 (Christmas), closing the series circle.

Status (2026-12-14): native English script (Gemini call 01 beat draft + hooks → my fact-checked v1 → Gemini call 02 critique/titles/thumbnails → fixes; see `gemini/applied.md`, `FACT-AUDIT.md`), 78-beat viral-v2 deck on theme `english-convey` (English, LTR; lint: 0 errors / 0 warnings), prompter bundle, stills + contact sheet + slides PDF, 3 thumbnails, licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (78 beats, 1,492 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/blue-monday-en-slides.pdf` | Stills review |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 14 Wikimedia images (PD / CC0 / CC BY / CC BY-SA) with credits |
| `gemini/` | Prompts, raw outputs, verified facts, v1, what was applied/rejected |

Length: 1,492 words ≈ **10:17 at 145 wpm** (10:33 on the 150-wpm lint clock incl. the pause). Hook (beats 1–4) ≈ 32 s; the series name lands in beat 5 (ends 0:46).

## 1. Title
**Pick: Blue Monday Was Invented by a Travel Agency** (43 chars).

A/B (YouTube Test & compare):
1. Blue Monday Was Invented by a Travel Agency ← launch
2. The Fake Formula Behind "the Saddest Day of the Year"
3. The "Saddest Day of the Year" Was a Holiday Ad
4. How to Sell a Feeling: The Blue Monday Story
5. Blue Monday Is Not What You Think

(#2 reworded from Gemini's "The Fake Math That Fooled the World"; #4 from Gemini's "How to Sell a Feeling"; #3, #5 mine. Gemini's "…(Is a Lie)" and "PR Scam" titles rejected, see `gemini/applied.md`.)

## 2. The hook (beats 1–4, ≈ 32 s)
> Monday, January 18th. You'll hear it on the radio and read it online. It's the saddest day of the year, they'll say. / There's even a formula for it. Weather, debt, time since Christmas. / But that formula wasn't born in a lab. It was born in a press release, for a company that sold holidays. / And the same psychologist later found the happiest day of the year, too. Guess who that one was for. *(pause)*

Promise ("guess who the happiest day was for") is paid off at beats 38–44 (Wall's ice cream, the cheque email). Base: Gemini call 01 hooks "The PR Calculation" + "The Mathematical Sadness".

## 3. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "IT'S A HOLIDAY AD"** (`thumbnails/thumb-A-holiday-ad.png`) ← **RECOMMENDED**. Grey rain on a window vs the sunny Puerto de la Cruz (Tenerife) seafront, blue pill "SADDEST DAY?", red "BOOK NOW" stamp. The whole twist in one frame; complements the title.
- B: "FAKE MATHS" (`thumb-B-fake-maths.png`): blackboard of formulas, red ring on "÷0=∞". Best second test (the infinite-weekend gag).
- C: "SADDEST DAY?" (`thumb-C-saddest-day.png`): a JAN 18 calendar card over rain, pill "IT'S A PR STUNT". Test last (closest to the title).

## 4. Description
```
Next Monday, 18 January 2027, you'll be told it's "Blue Monday", the saddest day of the year — and there's even a formula. But the first Blue Monday (24 January 2005) came from a press release for Sky Travel, a UK holiday company, via the PR agency Porter Novelli.

Banned & Backfired, episode 4: the formula (weather, debt, time since Christmas…), the PR machine (Ben Goldacre's Bad Science column, 2006), whether the maths even works (spoiler: an infinitely good weekend), Cardiff University's correction, the "happiest day of the year" for Wall's ice cream, and how even debunking Blue Monday became a holiday campaign.

Then the psychology: the "nonsense math effect" (Eriksson, 2012) — why one meaningless equation makes research look better. And the kind part: seasonal low mood is real, a single "saddest day" isn't. Samaritans turn it into Brew Monday.

If January feels heavy: Samaritans 116 123 (UK & ROI, free, 24/7) · 988 Suicide & Crisis Lifeline (US, call or text).

Episodes 1–3: Christmas Was Banned · Coffee Was Banned · Alcohol Was Banned. Start the loop again at episode 1.

Chapters
00:00 Cold open: the saddest day
00:46 The formula
01:35 The PR machine
02:59 Does the maths work?
04:08 The university
04:50 The happiest day
05:53 The day that wouldn't die
07:15 Why we fall for formulas
08:33 The real January
09:51 Banned & Backfired

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits (Wikimedia Commons)
W.carter, Rain on a window (CC BY-SA 4.0); Wallpoper, Pure mathematics formulæ blackboard (PD); Darakshanehaluddin, Cup of tea (CC0); Shocksingularity, clouds over an airplane wing (CC0); Foxbasealpha, Puerto de la Cruz (PD); Stan Zurek, Cardiff University main building (PD); Gaius Cornelius, Ben Goldacre at TAM London 2009 (CC BY-SA 3.0); Jon S, Three sheets of newspaper (CC BY 2.0); Lou Sander, Light therapy for SAD (CC BY-SA 4.0); Postcard "Monday Morning in New York City" (1907, PD); OathOn, Samaritans plaque on Rochester Bridge (CC BY-SA 4.0); Library of Congress, NYC agents pouring liquor into a sewer (PD); Laura Perlick / USFWS, Holly berries in snow (PD); John Taylor, The Vindication of Christmas (1652, PD). Full list: img/LICENSES.md.

#BlueMonday #Psychology #History
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 5. Tags
blue monday, blue monday 2027, saddest day of the year, most depressing day of the year, blue monday formula, blue monday myth, cliff arnall, sky travel, porter novelli, ben goldacre bad science, nonsense math effect, pseudoscience, PR stunts, brew monday, samaritans, january blues, seasonal affective disorder, banned and backfired, psychology explainer

## 6. Pinned comment
> Blue Monday isn't a scientific fact — it began as a 2005 press release for a holiday company. ☕ This Monday, skip the formula and have a Brew Monday: text someone. What "science" did you find out was actually an ad? If January is heavy: Samaritans 116 123 (UK & ROI) · 988 (US).

## 7. Shorts (9:16, `python3 -m khordegir reel videos/blue-monday-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 24–28 | 36 s | "How to have an infinitely good weekend" | The Formula That Divides by Zero ♾️ |
| 2 | 38–44 | 53 s | "The 'happiest day' was an ad too" | Blue Monday's Ice-Cream Sequel 🍦 |

Both from Gemini call 02, re-numbered to the final deck. Add an end card "full story on the channel".

## 8. Publish time
**Thursday 14 January 2027, 19:00 GMT** = 14:00 ET · 11:00 PT · 20:00 CET · 22:30 Tehran.
Why: four days before Blue Monday (Mon 18 Jan 2027), so YouTube indexes it while searches climb through the weekend; 19:00 GMT = UK evening (the UK is the core Blue Monday audience) + US afternoon. Short 1 on Sat 16 Jan, Short 2 on Mon 18 Jan (Blue Monday itself; in the US also MLK Day, so lean on UK timing). The planned sliced-bread Short (18 Jan) can point to this video. A community post on Mon 18 Jan: "Today is 'Blue Monday'. Here's where it came from" + Brew Monday.

## 9. Retention map (lint clock)
```
00:00 · 1–3   · hook            · Mon 18 Jan → a formula → "born in a press release"
00:22 · 4     · payoff-promise  · "the happiest day… guess who" (pause) (paid off 38–44)
00:32 · 5     · series name     · Banned and Backfired, episode four; nothing banned this time
01:23 · 11–12 · open loop       · "one line… gives the whole game away"
01:54 · 16–17 · payoff          · "a ticket to paradise when they feel like hell"
02:52 · 23    · but_wait        · "could the maths still be right?"
03:18 · 27–28 · true/false      · infinitely good weekend → TRUE (÷0)
04:01 · 32    · open loop       · "what did his university make of it?"
04:20 · 35    · reveal          · "former part-time tutor… left in February"
04:50 · 38–40 · guess → PAYOFF  · charity / bank / ice cream → Wall's
05:33 · 44    · payoff          · "I just received a cheque from them"
05:43 · 45    · subscribe       · cine_subscribe + "what happened next"
06:41 · 52–53 · backfire        · the myth sold holidays; busting it sold holidays
07:07 · 55    · open loop       · "why does it work on us?"
07:39 · 59–60 · guess → payoff  · nonsense maths = higher quality
08:12 · 64    · you-moment      · "did the brackets make it feel real?"
08:33 · 66–73 · kind part       · real low mood, Mind, Brew Monday, helplines
09:39 · 74    · open loop       · "your mood runs on a calendar?"
10:00 · 76    · series callback · banned ×3 vs invented
10:21 · 78    · loop            · back to episode 1 (Christmas)
```
