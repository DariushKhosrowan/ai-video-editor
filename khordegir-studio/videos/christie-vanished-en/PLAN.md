# Agatha Christie Vanished for 11 Days. Here's What Really Happened. — ENGLISH channel publish plan

**Standalone history/mystery episode** (not part of Banned & Backfired). Built for the **100th anniversary** of Christie's disappearance (3–14 December 1926), which is in the news right now: BBC, Smithsonian, The Guardian, The Economist, the New Statesman and The National Archives all ran centenary pieces in December 2026; Harrogate's Royal Pump Room Museum runs "Agatha Christie: A Harrogate Mystery" (28 Nov 2026 – May 2027), the British Library's Christie exhibition runs to June 2027, and a film about the 11 days ("Eleven Missing Days", Felicity Jones) has finished shooting.

Status (2026-12-15): native English script (every fact sourced, see `FACT-AUDIT.md` C1–C30), 80-beat viral-v2 deck on theme `english-convey` (English, LTR; **lint: 0 errors / 0 warnings**), prompter bundle, stills + contact sheet + slides PDF (80 slides, 0 QA flags), 3 thumbnails, licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (80 beats, 1,440 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/christie-vanished-en-slides.pdf` | Stills review |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 14 Wikimedia images (PD / CC BY / CC BY-SA) with credits — **CC images need the credit block in the description** |

Length: 1,440 words ≈ **9:56 at 145 wpm** (10:13 on the 150-wpm lint clock incl. the pause). Hook (beats 1–5) ≈ 38 s; roadmap beat 6 ends at 0:47.

## 1. Title
**Pick: Agatha Christie Vanished for 11 Days. Here's What Really Happened.** (66 chars; "Agatha Christie" + "vanished/disappearance" + "11 days" are exactly what people search this month; mirrors the Smithsonian/BBC framing without copying it.)

A/B (YouTube Test & compare):
1. Agatha Christie Vanished for 11 Days. Here's What Really Happened. ← launch
2. The Queen of Crime Vanished. The Clue Was in The Times.
3. Agatha Christie Disappeared Under Her Husband's Lover's Name
4. 100 Years Ago, Agatha Christie Vanished. Here's the Real Story.
5. The 11 Days Agatha Christie Never Talked About

Accuracy notes: #2 — the Times advert is real (11 Dec 1926); that she placed it is "most accounts", and the narration says so; it was a clue to *where she was*, not proof of motive. #3 — she registered as "Teresa Neele" (C13). #4 — centenary is 3 Dec 2026, so keep #4 for December only. #5 — her autobiography never mentions it (C24). Rejected: "Agatha Christie Faked Her Own Disappearance" (one theory, presented as fact), "15,000 People Searched…" (press estimate the police chief called exaggerated), "She Framed Her Husband for Murder" (speculation).

## 2. The hook (beats 1–5, ≈ 38 s)
> December 4th, 1926, Surrey. A car is found halfway down a slope above a chalk pit, nose in the bushes, headlights still on. / Inside: a fur coat, a suitcase, and a driving licence. The driver is gone. Her name is Agatha Christie. / A mystery writer, vanished into her own mystery. Even the creator of Sherlock Holmes gets involved. / For eleven days, nobody finds her. *(pause)* / Yet while the country searched, a clue appeared in Britain's most famous newspaper. Stay, and I'll show you exactly what it said.

Promise ("a clue in Britain's most famous newspaper") is paid off at beat 48: the Times personal-column advert of 11 Dec 1926, "Friends and relatives of Teresa Neele, late of South Africa, please communicate. Write Box R 702." Called back at 62 and 77. Sherlock Holmes is paid off at 29–30 (Conan Doyle and the glove).

## 3. Chapters (lint clock; re-time from the real take)
```
00:00 Cold open: a car above a chalk pit
00:47 The worst year (1926)
01:51 The night she vanished
03:04 The hunt (legend vs the police report)
04:35 Mrs Teresa Neele
06:04 Found
07:14 What really happened? Four theories
09:01 The answer she gave
```

## 4. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "11 DAYS MISSING"** (`thumbnails/thumb-A-11-days-missing.png`) ← **RECOMMENDED**. Christie's c. 1926 photo with Rosalind (a face looking at you) vs the snowy hill at Newlands Corner, red divider, pill DECEMBER 1926. Face + place + a number; the clearest read at 320×180 and complements the title.
- B: **"SHE USED HIS LOVER'S NAME"** (`thumb-B-fake-name.png`): the 1926 "MRS. CHRISTIE FOUND AT HARROGATE" clipping. Strongest curiosity gap; best second test (accurate: C13).
- C: **"SHE WAS HERE"** (`thumb-C-she-was-here.png`): the Old Swan (then the Swan Hydro) with her photo in a gold ring. Softer; test last.

## 5. Description
```
December 4th, 1926: a car is found above a chalk pit in Surrey, headlights still on, a fur coat inside. The driver, mystery writer Agatha Christie, has vanished. For eleven days Britain searches. Even Sherlock Holmes's creator gets involved. And while everyone looks, a strange advert appears in The Times.

100 years later: the worst year of her life, the night she left, the police chief's own report on the "massive" manhunt, the spa hotel where "Mrs Teresa Neele" danced the Charleston, how she was found, and the four theories (stunt, revenge, memory loss, breakdown) about what really happened.

Chapters
00:00 Cold open: a car above a chalk pit
00:47 The worst year (1926)
01:51 The night she vanished
03:04 The hunt (legend vs the police report)
04:35 Mrs Teresa Neele
06:04 Found
07:14 What really happened? Four theories
09:01 The answer she gave

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits
(paste the credit block from img/LICENSES.md, "Credit block for the description" — required for the CC BY / CC BY-SA photos)

#AgathaChristie #History #Mystery
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 6. Tags
agatha christie, agatha christie disappearance, agatha christie 11 days, agatha christie missing 1926, agatha christie 100 years, agatha christie harrogate, old swan hotel harrogate, teresa neele, newlands corner, silent pool, arthur conan doyle agatha christie, unsolved mysteries history, real life mysteries, true story history, famous disappearances, 1920s history, queen of crime, dissociative amnesia, history explainer, english convey

## 7. Pinned comment
> While all of Britain searched, The Times printed: "Friends and relatives of Teresa Neele, late of South Africa, please communicate." 🕵️‍♀️ So, your verdict: memory loss, revenge, a breakdown, or something else? Best reasoning gets a heart.

## 8. Shorts (9:16, `python3 -m khordegir reel videos/christie-vanished-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 1–5 (+ end card "full story on the channel") | 38 s | "Headlights still on. Driver gone." | Agatha Christie Vanished for 11 Days 🕵️‍♀️ |
| 2 | 32–36 | 32 s | "15,000 searchers? Not quite." | The Police Report on the Christie Manhunt 📄 |
| 3 | 45–49 | 40 s | "The clue was in The Times." | She Put an Ad in the Paper… Under a Fake Name 📰 |

## 9. Publish time
**Saturday 19 December 2026, 19:00 GMT** = 14:00 ET · 11:00 PT · 20:00 CET · 22:30 Tehran.
Why: the centenary coverage is happening **right now** (the anniversary ran 3–14 December; the BBC, Smithsonian, Guardian and Economist pieces are all from the last two weeks), so this should go out as early as you can record it — every week later loses search heat. Saturday evening GMT = UK/EU weekend evening and US early afternoon, and it lands before the Christmas lull. Short 1 on the same day, Short 3 on Mon 21 Dec, Short 2 on Wed 23 Dec, all pointing to the full video.
If you can't record by then: **Tuesday 22 December 2026, 19:00 GMT** (still inside the centenary month). It doesn't clash with the pencilled 27 Dec (resolutions) or 29 Dec (coffee) uploads.

## 10. Retention map (lint clock)
```
00:00 · 1     · hook-consequence · car above the chalk pit, lights on
00:24 · 4     · silence          · "For eleven days, nobody finds her." (pause)
00:28 · 5     · payoff-promise   · the clue in Britain's most famous newspaper (paid off 48)
01:25 · 12    · open loop        · "Remember that name. Neele." (paid off 40)
01:36 · 14    · re-hook          · TRUE OR FALSE: already a household name? → FALSE
03:00 · 24    · open loop        · "Where did she go?"
03:04 · 25    · subscribe        · cine_subscribe
03:55 · 32–35 · twist            · 15,000 volunteers (press) → three dozen officers, £25 (police)
04:29 · 37    · open loop        · a woman at a very comfortable hotel
04:47 · 40    · callback/payoff  · NEELE = his lover's name
05:21 · 45    · but_wait         · "one more letter" → Yorkshire spa (47)
05:38 · 48    · PAYOFF           · The Times, 11 Dec 1926: "Friends and relatives of Teresa Neele…"
05:59 · 50    · open loop        · who finally spotted her?
07:00 · 57    · callback         · £25
07:05 · 58    · re-hook (poll)   · stunt / revenge / memory loss
07:36 · 62    · callback         · name, letter, advert = clues?
08:54 · 71    · open loop        · "Agatha made sure of that" → autobiography silence (72)
09:25 · 75    · callback         · Unfinished Portrait = her only answer
09:41 · 77    · recap            · the Times advert again
10:00 · 79    · comment question · your verdict
10:06 · 80    · tease
```

## 11. Self-critique (applied)
- Cut 6 beats (Bingham repetition, "Styles", newspaper-reading, Thompson's second quote, a "Relief?" bridge, superintendent recap) → 80 beats, under 1,450 words, hook under 40 s.
- Softened every contested point (search size, who placed the advert, who recognised her, the "daughter died" remark, Neele's presence that weekend). "She hated attention" overlay → "She guarded her privacy" (closer to the source).
- Timeline labels shortened to 3rd/4th/11th/14th so they don't wrap.
