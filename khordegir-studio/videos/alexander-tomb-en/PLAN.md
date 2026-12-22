# Where Is Alexander the Great's Body? — ENGLISH channel publish plan

**English Convey · standalone history episode** (the lost tomb of Alexander the Great: the fight over his corpse in 323–321 BC, three burials, the glass coffin, Augustus and the broken nose, Caligula's breastplate, the tomb's disappearance by c. AD 400, four famous suspects — Nabi Daniel, Siwa, Amphipolis, Venice — and the November 2026 claim from Shallalat Gardens, Alexandria). Ancient world + archaeology news; not winter, not WWII, not space.

Status (2026-12-14): native English script written from fact-checked sources (`FACT-AUDIT.md`, claims F1–F64 with URLs, every main source opened), 81-beat viral-v2 deck on theme `english-convey` (English, LTR, presenter hidden; lint: **0 errors / 0 warnings**), prompter bundle, stills + contact sheet + 81-page slides PDF (0 QA flags), 3 thumbnails, image licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (81 beats, 1,433 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py (same tool as banned-coffee-en / apollo-fire-en) |
| `process/fetch_images.py` | Downloads the Wikimedia Commons images, records licences (`img/licenses.json`), fits to 1920×1080 |
| `process/make_previews.py` | Builds the contact sheet + slides PDF from batch-rendered stills |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/alexander-tomb-en-slides.pdf` | Stills review (rendered in batches of 10; sheet + PDF assembled from the batch JPEGs) |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 30 Commons images (23 public domain/CC0, 7 CC BY / BY-SA → credit block) + `-full` crops for thumbnails |

Length: 1,433 words ≈ **9:53 at 145 wpm**, ≈ 9:15 at a brisk 155 wpm (10:11 on the 150-wpm lint clock incl. per-beat overhead and the pause). Hook (beats 1–6) ends at 0:39 on the lint clock (≈ 36 s spoken); roadmap beat 7 ends at 0:47. If the take runs long, cut beats 11 ("a story, not a lab result"), 48 (Schliemann) and 76 (Chugg on the new find) first: ≈ 20 s.

## Why this topic, why now
- **Live news hook:** in November 2026 Egypt's Ministry of Tourism and Antiquities announced massive Ptolemaic foundations in Shallalat Gardens, Alexandria, and on 1–3 Dec 2026 Live Science, Greek Reporter and others ran "Alexander the Great's tomb complex found, archaeologist claims". The claim is contested (no body, no inscription), which is exactly the open question the video answers. Wikipedia's tomb article was updated within days.
- **Ancient-world momentum:** the same weeks brought Aristotle's school at Mieza (where he taught Alexander) and History.com's "7 incredible archaeological finds of 2026" round-ups; year-end and New-Year "biggest discoveries" lists keep the topic in feeds into early January.
- **Evergreen high-CTR question:** "Where is Alexander the Great buried?" is one of the classic unsolved-history searches; layered surprises keep retention: a hijacked funeral, 64 mules with golden bells, gold coffin → glass, Augustus breaking the nose, "a king, not corpses", Caligula in Alexander's breastplate, a 1,600-year-old sermon asking "where is the tomb?", a walled-up vault, a sarcophagus used as a bath, St Mark smuggled under pork, and a 2026 dig in a public park.
- **Channel fit:** history + surprising facts, no self-help; not winter, WWII or space. **Not a repeat:** checked every remote `video/*` branch and every folder under `khordegir-studio/videos/` on 2026-12-14 (Christmas, Coffee, Alcohol, Resolutions, Molasses Flood, Ball Drop, Frost Fair, Crossword/D-Day, Apollo 1, english-convey-video1/2/3, ensaf-mehrabani). Branch `video/alexander-tomb-en` claimed first (commit bdd8c28).

## 1. Title
**Pick: Where Is Alexander the Great's Body?** (36 chars). A direct question people already search; honest (the answer is "nobody knows, but here are the suspects and the new claim").

A/B (YouTube Test & compare):
1. Where Is Alexander the Great's Body? ← launch (pair with thumbnail A)
2. Is Alexander the Great Buried in Venice? (pair with thumbnail B)
3. Alexander the Great's Tomb: Found at Last? (pair with thumbnail C; news angle, first 7 days)
4. Who Stole Alexander the Great's Body? (pair with thumbnail A)

All four are supported by the audit: tomb lost (F6, F32–F37); Venice theory presented as a theory (F49, F53–F54); the 2026 claim + caveats (F7, F58–F63); Ptolemy "hijacked"/"snatched" the body (F15, F17). Avoid: "Alexander's Tomb FOUND", "Body Found", "Proof", "Alexander IS St Mark".

## 2. The hook (beats 1–6, ≈ 36–39 s)
> Babylon, June 323 BC. Alexander the Great dies at thirty-two, the most famous man on Earth. / His generals will fight over his empire. But first, they fight over his body. / His corpse is hijacked, buried three times, and visited by Caesar. One emperor breaks its nose. / Then, around 1,600 years ago, it simply vanishes. / Now an archaeologist digging under a park in Egypt says she's found his tomb. Stay to the end: one of the four suspects is a church in Venice. *(pause)* / So where is Alexander the Great?

Place + date + person in the first line; promise ("one of the four suspects is a church in Venice") paid off in chapter 7 (beats 55–65), and the "park" paid off in chapter 8 (beats 67–76). "Breaks its nose" pays off at beat 32; "vanishes" at 39–40; "buried three times" at 21–23.

## 3. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "WHERE IS HIS BODY?"** (`thumbnails/thumb-A-where-is-he.png`) ← **RECOMMENDED**. Alexander's marble face (Ny Carlsberg Glyptotek head, PD) filling the left, big white/gold question, red "?" and a "LOST 1,600 YEARS" pill. One face + one question; reads at 320 px; matches title #1 without repeating it word for word.
- B: "ALEXANDER IN VENICE?" (`thumbnails/thumb-B-venice.png`): St Mark's Basilica facade mosaic with Alexander's face in a gold ring. Pair with title #2; test second.
- C: "THE LOST TOMB" (`thumbnails/thumb-C-lost-tomb.png`): the icon of Saint Sisoes before Alexander's bones, "323 BC → 2026" pill. Pair with title #3.

## 4. Description
```
Babylon, June 323 BC: Alexander the Great dies at 32. His generals fight over his empire, but first they fight over his body.

His corpse was hijacked on its way home, buried three times, kept in a gold coffin and then a glass one, and visited by Julius Caesar, Augustus (who, Cassius Dio says, broke off a piece of its nose) and Caligula (who wore its breastplate). Then, around the year 400, a preacher asked: "Where is the tomb of Alexander?" Nobody could answer.

Today there are four famous suspects: a mosque in Alexandria, the desert oasis of Siwa, a giant tomb in northern Greece, and a church in Venice. And in November 2026 an archaeologist digging under a public park in Alexandria said she had found his mausoleum. Has she? Here's what the evidence says, and what it doesn't.

Chapters
00:00 Babylon, 323 BC
00:47 The heist
02:28 The golden coffin
03:21 The visitors
04:28 The vanishing
05:19 The suspects
06:45 The Venice theory
08:25 The park (2026)

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits
(paste the "Credit block for the description" from img/LICENSES.md)

Watch next: Banned & Backfired: Coffee

#History #AlexanderTheGreat #Archaeology
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 5. Tags
alexander the great, alexander the great tomb, where is alexander the great buried, alexander the great body, tomb of alexander, sema alexandria, soma alexandria, shallalat gardens, alexandria egypt, ptolemy, ptolemy iv, augustus, caligula, siwa oasis, nabi daniel mosque, amphipolis, st mark venice, nectanebo ii sarcophagus, andrew chugg, lost tomb, archaeology news 2026, ancient history, history explainer, english convey

## 6. Pinned comment
> 2,300+ years after he died, nobody can say for sure where Alexander the Great lies. 🏛️ My vote: still somewhere under Alexandria. Where's yours: Alexandria, Siwa, Venice, or somewhere else? And which moment surprised you most, the broken nose or the pork? 👇

## 7. Shorts (9:16, `python3 -m khordegir reel videos/alexander-tomb-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 30–33 | 35 s | "An emperor broke Alexander's nose" | The Emperor Who Broke Alexander the Great's Nose 👃 |
| 2 | 56–58 + 61–63 | 55 s | "Smuggled under pork?" | Is Alexander the Great Hiding in Venice? |
| 3 | 70–75 | 45 s | "A tomb under a park?" | Alexander's Tomb Found Under a Park? Not So Fast |

## 8. Publish date
**Sunday 3 January 2027, 17:00 GMT** = 12:00 ET · 09:00 PT · 18:00 CET · 20:30 Tehran.
Why: the Shallalat claim is still fresh (announced Nov 2026, covered 1–3 Dec) and "biggest archaeology stories of 2026" round-ups circulate in the first week of January, so the question is in people's feeds; Sunday afternoon is the strongest long-watch slot for history. No clash with the other episodes (Christmas 19 Dec, Crossword 21 Dec, Resolutions 27 Dec, Coffee 29 Dec, Ball Drop 30 Dec, Alcohol 5 or 16 Jan, Frost Fair 9 Jan, Molasses 15 Jan, Apollo 1 27 Jan); nearest neighbours are Ball Drop (4 days before) and Alcohol (2 days after, if 5 Jan — if so, move Alcohol to 16 Jan or keep 2 days apart). End screen → Coffee (live since 29 Dec).
Shorts: Short 1 on **Thu 31 Dec** (teaser), Short 2 on Tue 5 Jan, Short 3 on Fri 8 Jan, each pointing to the full video.

## 9. Retention map (lint clock)
```
00:00 · 1     · hook-consequence · Babylon, June 323 BC
00:12 · 3     · hook-evidence    · hijacked, three burials, Caesar, broken nose (paid off 21–23, 32)
00:19 · 4     · hook-evidence    · "it simply vanishes" (paid off 39–40)
00:23 · 5     · payoff-promise   · a park in Egypt; "one suspect is a church in Venice" (paid off 55–65, 67–76)
00:36 · 6     · question         · where is Alexander the Great?
00:47 · 8     · chapter          · the fight at his bedside
01:46 · 15    · open loop        · "one man is waiting"
02:20 · 19    · open loop        · "now he has to keep it"
02:28 · 20    · subscribe        · cine_subscribe
03:03 · 25    · but_wait         · the gold coffin doesn't last
03:41 · 32    · callback/payoff  · the nose
04:23 · 37    · but_wait         · the record goes quiet
04:38 · 40    · callback         · "Where is the tomb of Alexander?"
05:11 · 44    · open loop        · four suspects, one not in Egypt
06:06 · 51    · true/false       · Amphipolis built for Alexander? FALSE
06:37 · 54    · but_wait         · suspect four: not in Egypt
07:17 · 59    · PAYOFF           · Venice: "not Mark's at all?"
08:20 · 66    · open loop        · back to the park
09:07 · 73    · PAYOFF/callback  · Ptolemy IV, the king who built the Sema
09:43 · 78    · callback         · Chrysostom's question still open
09:57 · 80    · comment ask      · Alexandria, Siwa, or Venice?
```
Max gap between re-hooks: 63 s (beats 59 → 66).
