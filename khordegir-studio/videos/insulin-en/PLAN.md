# Diabetes Was a Death Sentence. Then Came the $1 Patent — ENGLISH channel publish plan

**English Convey · standalone history episode** (the discovery of insulin: life before it, Banting's 2 a.m. note, the 1921 dog experiments, Leonard Thompson's first injection on 11 Jan 1922, Collip and the lab fight, the first miracle patients, the Nobel row, the $1 patent, the famous quote with no evidence, and insulin access 105 years later).

Status (2026-12-14): native English script written from fact-checked sources (`FACT-AUDIT.md`, claims F1–F60 with URLs, every main source opened), 84-beat viral-v2 deck on theme `english-convey` (English, LTR, presenter hidden), `python3 -m khordegir lint .` → **0 errors, 0 warnings**. Branch `video/insulin-en`, based on `video/banned-coffee-en`; only this folder added.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (84 beats, 1,439 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py (same tool as banned-coffee-en / alexander-tomb-en) |
| `process/fetch_images.py` | Downloads the Wikimedia Commons images, records licences (`img/licenses.json`), fits to 1920×1080 |
| `process/make_previews.py` | Builds the contact sheet + slides PDF from batch-rendered stills |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/insulin-en-slides.pdf` | Stills review (rendered in batches of 9–15; sheet + 84-page PDF assembled from the batch JPEGs) |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 30 Commons images (25 public domain, 5 CC; 3 CC used in the deck + 1 spare need credit → credit block) + `-full` crops + 3 `-orig` files for thumbnails |

Length: 1,439 words ≈ **9:58 at 145 wpm** (10:17 on the 150-wpm lint clock incl. per-beat overhead and the pause). Hook (beats 1–6) ends at **0:39** on the lint clock.

## Why this topic, why now
- **Anniversary hook:** Mon 11 Jan 2027 is exactly **105 years** since Leonard Thompson's first insulin injection at Toronto General Hospital (11 Jan 1922).
- **Live news hook:** on 14 Nov 2026 (World Diabetes Day) the WHO issued its **first-ever guidelines for type 1 diabetes in adults**, opening with "more than 100 years after the discovery of insulin, many… still cannot access" it; on 10 Nov 2026 The Guardian reported the Access to Medicine Foundation's warning that the GLP-1 weight-loss "gold rush" could put insulin supply at risk; in Dec 2026 the FDA approved Lilly's Foundayo pill and a 25 mg Ozempic pill (launch Jan 2027), keeping diabetes drugs in the headlines through the publish window.
- **Viral evergreen:** "Banting sold the insulin patent for $1 — 'insulin belongs to the world'" is one of the most-shared history memes; the episode delivers the true part ($1 each, documented) and the surprise (Snopes: no evidence for the quote).
- **Channel fit:** history + surprising facts (medicine history), no self-help; not winter, WWII, space or ancient Greece. **Not a repeat:** checked all 12 remote `video/*` branches and every folder under `khordegir-studio/videos/` on 2026-12-14 (alexander-tomb, apollo-fire, ball-drop, banned-alcohol, banned-christmas, banned-coffee, crossword, english-convey-video1/2/3, frost-fair, molasses-flood, resolutions, ensaf-mehrabani).

## 1. Title
**Pick: Diabetes Was a Death Sentence. Then Came the $1 Patent** (55 chars). Stakes + a concrete, surprising number; honest (it's the patent, not the drug, that went for $1).

A/B (YouTube Test & compare), all checked against FACT-AUDIT:
1. Diabetes Was a Death Sentence. Then Came the $1 Patent ← launch (thumbnail A) — F8, F47
2. They Sold the Insulin Patent for $1. Here's What Happened (thumbnail A) — F47, F51–F52
3. The Famous Insulin Quote Nobody Can Prove (thumbnail B) — F50
4. The Teenager Who Got the First Insulin Shot (thumbnail C) — F1, F29–F37 (no age given on purpose)

## 2. The hook (beats 1–6, ≈ 39 s)
> Toronto, January 1922. A teenage boy who weighs sixty-five pounds is dying in a hospital bed. / His disease is a death sentence. Doctors can only starve him to buy time. / On January 11th, they inject him with a pancreas extract that colleagues called thick brown muck. / Within a year it's saving lives, and its inventors sell the patent for a dollar. / Stay to the end: the most famous line in this story has no evidence behind it. / So how did a struggling young doctor beat a death sentence?

Place + date + person in the first line; promise ("the most famous line… has no evidence") paid off in chapter 7 (beats 66–69); "struggling young doctor" paid off in chapter 3; "thick brown muck" paid off at beats 39, 43–48. Re-hooks: chapter_progress / but_wait / true_false at beats 18, 29, 35, 39, 50, 62, 73 (gaps ≤ 90 s; longest chapter 84 s).

## 3. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "SOLD FOR $1 · THE INSULIN PATENT"** (`thumbnails/thumb-A-sold-for-1.png`) ← **RECOMMENDED**. Leonard Thompson's 1922 portrait (PD) left, giant gold "$1", red pill. Pair with titles #1/#2.
- B: "HE NEVER SAID IT? · THE FAMOUS QUOTE" (`thumbnails/thumb-B-never-said-it.png`): Banting 1923 portrait right. Pair with title #3.
- C: "THICK BROWN MUCK · THE FIRST INSULIN · 1921" (`thumbnails/thumb-C-brown-muck.png`): Banting & Best roof photo, 1921. Pair with title #4.

## 4. Description
```
Toronto, January 1922: a teenage boy who weighs 65 pounds is dying of diabetes. Then doctors inject him with an extract colleagues called "thick brown muck"...

This is the story of insulin: a struggling young doctor's 2 a.m. idea (he misspelled "Diabetus"), a summer of dog experiments, a fistfight-that-almost-happened in the lab, the first patients brought back from starvation, a Nobel Prize row, and a patent sold for one dollar each. Plus the famous quote, "Insulin does not belong to me, it belongs to the world" — and why fact-checkers found no evidence Banting ever said it.

105 years later, the WHO says many people with type 1 diabetes still can't get affordable insulin.

Chapters
00:00 Toronto, 1922
00:47 The death sentence
02:10 The 2 a.m. idea
03:34 The dogs
04:48 The first needle
06:03 The miracle year
07:28 The one-dollar patent
08:49 105 years later

Sources (full list with links in the pinned comment / FACT-AUDIT):
University of Toronto Libraries, The Discovery and Early Development of Insulin · Thomas Fisher Rare Book Library (Michael Bliss) · Science History Institute · NobelPrize.org · Snopes (2024) · U of T Magazine · Western News · WHO (14 Nov 2026) · The Guardian (10 Nov 2026)

Images: Wikimedia Commons, public domain except: islet of Langerhans micrograph by Polarlys (CC BY 2.5); J. B. Collip in a laboratory and Elizabeth Hughes's chart, Thomas Fisher Rare Book Library, University of Toronto (CC BY 2.0); insulin structure by AtikaAtikawa (CC BY-SA 4.0).

This video is history, not medical advice.

#History #Insulin #Diabetes
```
(Re-time the chapter stamps from the final edit; the ones above are the lint clock.)

## 5. Tags
insulin history, discovery of insulin, Frederick Banting, Charles Best, James Collip, John Macleod, Leonard Thompson, first insulin injection, insulin patent $1, insulin belongs to the world, Banting quote fact check, history of diabetes, type 1 diabetes history, Toronto 1922, Nobel Prize 1923, Elizabeth Hughes, Teddy Ryder, Marjorie the dog, medical history, history documentary, surprising history, English Convey

## 6. Pinned comment
> 105 years ago today (11 Jan 1922), Leonard Thompson got the first insulin injection. One thing that surprised me making this: the famous "insulin belongs to the world" quote has no known source before a 1959 children's book (Snopes). The $1 patent, though, is real: the signed assignment is in the U of T archive. Who do YOU think deserves the most credit: Banting, Best, Collip or Macleod? 👇 Sources: U of T insulin collection https://collections.library.utoronto.ca/explore/insulin · Snopes https://www.snopes.com/fact-check/insulin-patent-dollar/ · WHO https://www.who.int/news/item/14-11-2026-who-issues-first-guidelines-on-type-1-diabetes-for-adults

## 7. Shorts (9:16, `python3 -m khordegir reel videos/insulin-en …` or `render --formats 9:16`)
1. "He couldn't spell diabetes" (beats 23–25) — the 2 a.m. "Diabetus" note.
2. "That's not Marjorie" (beats 35–36) — the famous dog photo myth.
3. "The quote nobody can prove" (beats 66–69).
Publish Shorts on 13, 15 and 18 Jan 2027, each linking the main video.

## 8. Publish date
**Monday 11 January 2027**, 15:00 UTC (18:30 Tehran) — the 105th anniversary of the first injection. Not used by any other English Convey episode (taken: 19 Dec, 21 Dec, 30 Dec, 3 Jan, 5/16 Jan, 9 Jan, 15 Jan, 27 Jan). Upload as scheduled/private by Fri 8 Jan.

## 9. Retention map (lint clock)
- 0:00–0:39 hook → 0:39 route (chapter_overview) → open loops: "an unlikely man, in the middle of the night" (2:04), "the two of them start cutting" (3:28), "what will this muck do to a child?" (4:42), "parents everywhere want one thing" (5:57), "something stranger with the rights" (7:21), "what does it cost now?" (8:43).
- Pattern interrupts every ≤ 40 s (lint 0 warnings): define_term 1:01, true_false 4:08, annotate_text 2:50 / 6:41 / 7:40, stat counters 1:38 / 6:52 / 8:28 / 9:03.
- Payoffs: promise → 7:49–8:19; mid-roll subscribe at 2:10 (chapter 3 title).
