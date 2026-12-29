# Alcohol Was Banned. Here's Why It Backfired. — ENGLISH channel publish plan

**Series: Banned & Backfired, episode 3** (after "Christmas Was Banned…" and "Coffee Was Banned…"; next: "Blue Monday Was Invented by a Travel Agency").

Status (2026-12-14): native English script (Gemini call 01 beat draft + hooks → my fact-checked v1 → Gemini call 02 critique/titles/thumbnails → fixes; see `gemini/applied.md`, `FACT-AUDIT.md`), 84-beat viral-v2 deck on theme `english-convey` (English, LTR; lint: 0 errors / 0 warnings), prompter bundle, stills + contact sheet + slides PDF, 3 thumbnails, licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (84 beats, 1,480 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/banned-alcohol-en-slides.pdf` | Stills review |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 19 Wikimedia images (public domain / CC0) with credits |
| `gemini/` | Prompts, raw outputs, verified facts, v1, what was applied/rejected |

Length: 1,480 words ≈ **10:15 at 145 wpm** (10:31 on the 150-wpm lint clock incl. the pause). Hook (beats 1–5) ≈ 37 s; the series name lands in beat 6 (ends 0:47).

## 1. Title
**Pick: Alcohol Was Banned. Here's Why It Backfired.** (44 chars; series pattern).

A/B (YouTube Test & compare):
1. Alcohol Was Banned. Here's Why It Backfired. ← launch
2. The $40 Million Prescription Loophole (Prohibition)
3. The US Made Alcohol More Poisonous. It Didn't Stop Drinking.
4. Why You Can't Ban What People Love: Prohibition
5. Drinking Was Never Illegal in Prohibition. Here's What Was.

(#2 and #4 adapted from Gemini call 02; #3 replaces Gemini's "…Poisoned the Alcohol Supply" (it was industrial alcohol); #5 mine.)

## 2. The hook (beats 1–5, ≈ 37 s)
> America, the nineteen twenties. The federal government wants people to stop drinking. So it makes the alcohol more poisonous. / By one estimate, at least ten thousand people died from drinking poisoned industrial alcohol before the ban ended. / New York's medical examiner said the government must be charged with the moral responsibility for those deaths. / And here's the strangest part. Drinking alcohol was never a federal crime. *(pause)* / So who actually won? One profession made a fortune out of this ban, completely legally. Stay for that one.

Promise ("one profession made a fortune") is paid off at beats 25–30 (doctors, $40 million). Base: Gemini call 01 hook "The Poison Twist", with the motive claim removed and Norris's own words added.

## 3. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "THEY POISONED IT"** (`thumbnails/thumb-A-they-poisoned-it.png`) ← **RECOMMENDED**. The 1921 B&W photo of NYC agents pouring liquor into a sewer, red "POISONED", badge "10,000+ DEAD · EST.". Shock + the cold open in one frame; doesn't repeat the title. (The photo shows a raid, not poisoning: it illustrates the war on alcohol; the badge keeps the estimate wording.)
- B: "$40M LOOPHOLE" (`thumb-B-40m-loophole.png`): the 1924 whiskey prescription with a red ring. Best second test (curiosity + money).
- C: "DRY FOR 13 YEARS" (`thumb-C-dry-13-years.png`): NYT 17 Jan 1919 front page vs the 21st Amendment, 1919 / 1933 pills. Clean, test last.

## 4. Description
```
In the 1920s, the US government tried to stop Americans drinking — and the Treasury ended up requiring deadlier poisons in industrial alcohol. By one estimate, at least 10,000 people died from drinking denatured alcohol before Prohibition ended. And yet drinking itself was never a federal crime.

Banned & Backfired, episode 3: the day America went dry (17 January 1920), the loopholes (stockpiles, sacramental wine, 200 gallons of home-made wine, grape juice that quadrupled), the doctors who earned about $40 million from whiskey prescriptions, the poison, New York's 30,000–100,000 speakeasies, the part most videos skip (cirrhosis fell), and the only amendment ever passed to repeal another (5 December 1933).

Then the psychology: reactance (Brehm, 1966), and why choosing Dry January feels nothing like a ban.

Episode 1: Christmas Was Banned. Episode 2: Coffee Was Banned. Next: Blue Monday Was Invented by a Travel Agency.

Chapters
00:00 Cold open: the poison
00:47 The day America went dry
01:40 The loopholes
02:57 The doctor will see you now
03:49 The poison
05:16 The speakeasy city
06:40 The part nobody tells you
07:33 Repeal
08:28 Why bans go underground
09:50 Banned & Backfired

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits
All images via Wikimedia Commons, public domain unless noted: The New York Times, 17 Jan 1919 front page; NARA, Detroit police at a clandestine brewery; Library of Congress, NYC agents pouring liquor into a sewer (1921) and Dr Charles Norris (1920); US Treasury, whiskey prescription (1924) and Prescriptions for Medicinal Spirits (1922); Guy Pène du Bois, Speakeasy (1925); policeman and moonshine (1922); National Photo Company, liquor raid (1922) and Anti-Saloon League at the White House (1924); NYT, end of Prohibition (1933); N. Currier, The Drunkard's Progress (c. 1846); Currier & Ives, Woman's Holy War (1874); 21st Amendment (US Government); sheet music "Every Day Will Be Sunday When the Town Goes Dry" (1918); rum-runner cargo (1924); anonymous, Interior of a London Coffee-house (17th c.). CC0: Umberto Cofini, vintage vinyl records; MarkBuckawicki, Keep Out sign. Full list: img/LICENSES.md.

This video is history and psychology, not advice. If you're cutting back on alcohol, Alcohol Change UK and your doctor can help.

#History #Prohibition #DryJanuary #Psychology
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 5. Tags
prohibition, prohibition history, alcohol was banned, US prohibition explained, 18th amendment, 21st amendment, Volstead Act, government poisoned alcohol, denatured alcohol prohibition, Charles Norris, whiskey prescriptions prohibition, speakeasy history, Al Capone, Wickersham Commission, dry January, reactance theory, psychology of bans, banned and backfired, history explainer

## 6. Pinned comment
> Drinking was never a federal crime during Prohibition — but the poisoned industrial alcohol killed an estimated 10,000+ people. 🍸 Doing Dry January? Does choosing it feel different from being banned? Tell me below. Coffee (ep. 2) is in the Banned & Backfired playlist; Blue Monday is next.

## 7. Shorts (9:16, `python3 -m khordegir reel videos/banned-alcohol-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 25–31 | 43 s | "How doctors made $40 million legally" | The $40 Million Prohibition Loophole 💊 |
| 2 | 37–43 | 52 s | "The government made it deadlier" | The Darkest Part of Prohibition ☠️ |

Both from Gemini call 02, re-numbered to the final deck. Add an end card "full story on the channel".

## 8. Publish time
**Tuesday 5 January 2027, 19:00 GMT** = 14:00 ET · 11:00 PT · 20:00 CET · 22:30 Tehran.
Why: week one of Dry January (searches for alcohol/Dry January peak in the first days of the month), three days before Quitter's Day (Fri 8 Jan) and twelve days before the 107th anniversary of the dry day (17 Jan). 19:00 GMT = UK/EU evening + US early afternoon. Post Short 1 on Mon 4 Jan (teaser) and Short 2 on Fri 8 Jan. Episode 4 (Blue Monday) is pencilled for Thu 14 Jan 2027, so the end screen and pinned comment already point there. Alcohol topics can get limited ads: keep it educational (as written), no glamorised drinking in thumbnails.

## 9. Retention map (lint clock)
```
00:00 · 1–3   · hook-evidence   · poison → ≥10,000 (est.) → Norris "moral responsibility"
00:22 · 4     · twist/silence   · "Drinking was never a federal crime." (pause)
00:29 · 5     · payoff-promise  · "one profession made a fortune, legally" (paid off 25–30)
00:37 · 6     · series name     · Banned and Backfired, episode three
02:28 · 21–22 · myth-bust       · TRUE OR FALSE: grape juice banned → FALSE
02:49 · 24    · callback        · "Remember that profession I promised you?"
03:21 · 29–30 · PAYOFF          · $40 million (not prescriptions)
03:40 · 32    · subscribe       · cine_subscribe + "the next chapter is the dark one"
04:10 · 36    · re-hook         · "Make it deadlier."
05:05 · 44    · open loop       · "where did all those drinkers go?"
05:22 · 46–47 · guess → payoff  · speakeasies 30K–100K
05:57 · 51–52 · myth-bust       · homicide record: peak real, cause disputed
06:29 · 55    · open loop       · "why do the health records tell a different story?"
06:40 · 56–61 · twist           · the part nobody tells you (cirrhosis fell; 30% → 60–70%)
07:24 · 62    · open loop       · "it took an economic collapse"
08:03 · 67    · payoff          · the only amendment ever repealed
08:19 · 69    · open loop       · "why did a landslide collapse?"
08:28 · 70–80 · psychology      · Brehm callback → reactance → Dry January you-moment
09:57 · 82    · series callback · football / Lloyd's / an amendment
10:19 · 84    · tease           · ep. 4: the saddest day was a marketing stunt
```
