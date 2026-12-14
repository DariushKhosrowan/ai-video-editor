# The Fire That Got Us to the Moon — ENGLISH channel publish plan

**English Convey · standalone history episode** (Apollo 1, 27 January 1967: the crew's warnings, the pad fire, why the cabin was pure oxygen, "Tough and Competent", the redesign, and the Apollo 1 patch that reached the Moon), timed for the fire's **60th anniversary, Wed 27 Jan 2027**.

Status (2026-12-14): native English script written from fact-checked sources (see `FACT-AUDIT.md`, claims A1–A69 with URLs), 80-beat viral-v2 deck on theme `english-convey` (English, LTR, presenter hidden; lint: **0 errors / 0 warnings**), prompter bundle, stills + contact sheet + 80-page slides PDF (0 QA flags), 3 thumbnails, image licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (80 beats, 1,433 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py (same tool as banned-coffee-en / crossword-en) |
| `process/fetch_images.py` | Downloads the Wikimedia Commons images, records licences (`img/licenses.json`), fits to 1920×1080 |
| `process/make_previews.py` | Builds the contact sheet + slides PDF from batch-rendered stills |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/apollo-fire-en-slides.pdf` | Stills review (rendered in batches of 10; sheet + PDF assembled from the batch JPEGs) |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `img/` + `img/LICENSES.md` | 29 Commons images (26 NASA public domain, 3 CC BY-SA) + 13 `-full` crops for thumbnails |

Length: 1,433 words ≈ **9:53 at 145 wpm**, ≈ 9:15 at a brisk 155 wpm (10:12 on the 150-wpm lint clock incl. per-beat overhead and the pause). Hook (beats 1–6) ≈ 39.7 s on the lint clock (≈ 37 s spoken); roadmap beat 7 ends at 0:47. If the take runs long, cut beats 18 (lemon definition), 37 (smoke/masks) and 74 (backup crew/craters) first: ≈ 25 s.

## Why this topic, why now
- **A round anniversary on publish day:** 27 Jan 2027 is the **60th anniversary** of the Apollo 1 fire. Space-policy calendars already list it (SpacePolicyOnline, 11 Dec 2026), explainers are being published (nasaspacenews "Apollo 1 Fire: what happened", 10 Dec 2026), and NASA's Day of Remembrance (traditionally the 4th Thursday of January → likely **Thu 28 Jan 2027**) lands the next day, with Challenger's 41st anniversary on 28 Jan.
- **Moon news is peak mainstream:** Artemis II flew four astronauts around the Moon in April 2026; the **Artemis III SLS "short stack" rolls to Pad 39B no earlier than 28 Dec 2026** for tanking tests (NASA, 9 Dec 2026; Florida Today, FlightGlobal 14 Dec), with Artemis III in mid-2027 and a landing (Artemis IV) planned for 2028 (AP, 23 Oct 2026). "How did NASA learn to fly safely to the Moon?" is a live question.
- **Viral history question with layers:** a rocket with no fuel → the crew's prayer photo and the lemon → "sour buttermilk" → 15 seconds → why pure oxygen? → a hatch designed because of Grissom's own sinking capsule → "Tough and Competent" → no Apollo 2 or 3 → the patch on the Moon and stars named Navi, Dnoces, Regor. Several "wait, that really happened?" moments.
- **Channel fit:** history + surprising facts, no self-help; not winter, not WWII. Not a repeat: checked every remote `video/*` branch and every folder under `khordegir-studio/videos/` on 2026-12-14 (Christmas, Coffee, Alcohol/Prohibition, Resolutions, Molasses Flood, Ball Drop, Frost Fair, Crossword/D-Day, english-convey-video1/2/3, ensaf-mehrabani). Branch `video/apollo-fire-en` claimed first (commit 4a84723).

## 1. Title
**Pick: The Fire That Got Us to the Moon** (32 chars). Paradox (a disaster → a success) without naming the tragedy in a clickbait way; supported by NASA NSSDCA's own summary (FACT-AUDIT, wording decisions).

A/B (YouTube Test & compare):
1. The Fire That Got Us to the Moon ← launch (pair with thumbnail A)
2. Apollo 1: The 15 Seconds That Changed the Space Race (pair with thumbnail B)
3. They Never Flew, But Their Patch Is on the Moon (pair with thumbnail A)
4. Apollo 1: Why the Door Wouldn't Open (pair with thumbnail C)

All four are supported by the audit: redesign made later flights safer (A51–A57, NS); "15 seconds" = first shout → cabin rupture, not time of death (A32); patch left by Apollo 11, listed in NASA's catalogue (A60–A62); plug-door hatch held shut by pressure (A31, A44). Avoid: "NASA killed them", "cover-up", "burned alive", "15 seconds to die", "the crew named the stars".

## 2. The hook (beats 1–6, ≈ 37–40 s)
> Florida, January the twenty-seventh, 1967. Three astronauts are strapped into the ship built to take America to the Moon. / The rocket has no fuel. It's a rehearsal. Nothing can go wrong. / At six thirty-one p.m., a voice on the radio: We've got a fire in the cockpit. / Seconds later, the door that could save them won't open. / Yet two and a half years later, a piece of their mission reached the Moon. Stay to the end to see what. *(pause)* / So how did this fire get us to the Moon?

Date + place in the first line; promise ("a piece of their mission reached the Moon") paid off at beats 69–71 (the Apollo 1 patch) and extended at 72–74 (the stars). "Won't open" is called back at 75 (the hatch on display); "fire in the cockpit" at 30.

## 3. Thumbnails (1280×720, text checked at full size and at 320×180)
- **A: "NEVER FLEW | ON THE MOON"** (`thumbnails/thumb-A-patch-on-moon.png`) ← **RECOMMENDED**. The crew in front of Pad 34 (left) against the Apollo 1 patch lying on lunar soil (right), gold divider, APOLLO 1 pill. Faces + a paradox in four words; readable at 320 px; complements title #1 (title = the cause, thumbnail = the payoff) and matches title #3 exactly.
- B: "15 SECONDS" (`thumb-B-15-seconds.png`): the charred cabin, red 15, 27 JAN 1967 pill. Pair with title #2; test second.
- C: "THE DOOR WOULDN'T OPEN" (`thumb-C-door.png`): the real Apollo 1 hatch on display at KSC (CC BY-SA, credited). Pair with title #4; test last.

## 4. Description
```
On 27 January 1967, three astronauts sat in the spacecraft built to take America to the Moon. The rocket had no fuel. It was only a rehearsal. At 6:31 pm a voice came over the radio: "We've got a fire in the cockpit."

Why did the crew send their manager a photo of themselves praying? Why did Gus Grissom hang a lemon on the simulator? Why was the cabin full of pure oxygen, and why couldn't anyone open the door? And how did a piece of their mission end up on the Moon two and a half years later?

60 years ago today: remembering Gus Grissom, Ed White and Roger Chaffee.

Chapters
00:00 Florida, January 1967
00:47 The lemon
02:23 The rehearsal
03:36 Fifteen seconds
05:00 Why pure oxygen?
06:29 Tough and Competent
07:26 The new door
08:26 The Moon

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits
(paste the "Credit block for the description" from img/LICENSES.md)

Watch next: The Day a Wave of Molasses Hit Boston

#History #Apollo #NASA
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 5. Tags
apollo 1, apollo 1 fire, apollo 1 60th anniversary, gus grissom, ed white, roger chaffee, nasa history, space race, apollo program, pure oxygen, apollo 1 hatch, liberty bell 7, gene kranz, tough and competent, apollo 11, apollo 1 patch, navi dnoces regor, artemis, space history, history explainer, english convey

## 6. Pinned comment
> 60 years ago today: Gus Grissom, Ed White and Roger Chaffee. 🚀 Their patch went to the Moon with Apollo 11, and three navigation stars got nicknames for them: Navi, Dnoces, Regor. Did you know either of those? And which moment in the story surprised you most?

## 7. Shorts (9:16, `python3 -m khordegir reel videos/apollo-fire-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 14–18 | 55 s | "The crew didn't trust their spacecraft" | The Astronauts Who Hung a Lemon on Their Spaceship 🍋 |
| 2 | 48–51 | 40 s | "This safety fix trapped them" | Why Apollo 1's Door Wouldn't Open |
| 3 | 69–74 | 55 s | "They never flew. Their patch is on the Moon." | The Apollo 1 Patch on the Moon 🌕 |

Tone note: Shorts stay respectful; no fire footage, no "dying" captions.

## 8. Publish date
**Wednesday 27 January 2027, 17:00 GMT** = 12:00 ET · 09:00 PT · 18:00 CET · 20:30 Tehran.
Why: the exact 60th anniversary, so the title, the description line ("60 years ago today") and a community post land on the day people search "Apollo 1". 17:00 GMT keeps US-lunchtime/UK-evening reach and sits ~6.5 h before the anniversary of the fire itself (6:31 pm EST = 23:31 GMT). No clash with the other episodes (Christmas 19 Dec, Crossword 21 Dec, Resolutions 27 Dec, Coffee 29 Dec, Ball Drop 30 Dec, Alcohol 5 or 16 Jan, Frost Fair 9 Jan, Molasses 15 Jan); nearest neighbour is Molasses (12 days earlier), which the end screen points to.
Shorts: Short 1 on **Sun 24 Jan** (teaser), Short 2 on Thu 28 Jan (NASA Day of Remembrance if it keeps the 4th-Thursday pattern), Short 3 on Sat 30 Jan, each pointing to the full video. End screen → The Day a Wave of Molasses Hit Boston (live since 15 Jan).

## 9. Retention map (lint clock)
```
00:00 · 1     · hook-consequence · Florida, 27 Jan 1967
00:13 · 3     · hook-evidence    · "We've got a fire in the cockpit" (callback 30)
00:20 · 4     · hook-evidence    · the door won't open (callback 75)
00:24 · 5     · payoff-promise   · "a piece of their mission reached the Moon" (paid off 69–71)
00:35 · 6     · question         · how did this fire get us to the Moon?
00:47 · 8     · chapter          · 1966: a ship its crew didn't trust
02:15 · 19    · open loop        · "one more rehearsal to go"
02:23 · 20    · subscribe        · cine_subscribe
03:27 · 28    · but_wait         · "then something changes"
03:41 · 30    · callback         · "Fire!"
04:54 · 40    · open loop        · why pure oxygen?
05:25 · 44    · true/false       · builder suggested a nitrogen mix? TRUE
05:55 · 48    · question         · why no explosive hatch?
06:03 · 49    · callback         · Liberty Bell 7, 1961
06:20 · 51    · but_wait         · "some hard words"
06:47 · 54    · payoff           · TOUGH / COMPETENT
07:21 · 58    · open loop        · "so what changes?"
08:03 · 64    · true/false       · Apollo 2 and 3? FALSE
08:20 · 67    · but_wait         · Apollo 11 "carries something"
08:43 · 70    · PAYOFF           · the Apollo 1 patch
09:24 · 75    · callback         · the hatch, on display
10:00 · 79    · comment ask      · the patch, or the stars?
```
Max gap between re-hooks: 88 s (beats 8 → 19).
