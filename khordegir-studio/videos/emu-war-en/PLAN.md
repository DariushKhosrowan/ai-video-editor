# Australia Went to War With Emus. Here's Who Really Won. — ENGLISH channel publish plan

**English Convey · history & surprising facts** (theme: animals in history). Publish **Sun 24 Jan 2027, 17:00 GMT** (Australia Day week).

Status (2026-12-14): native English script, fact-checked (`FACT-AUDIT.md`); 81-beat viral-v2 deck on theme `english-convey` (English, LTR, presenter hidden; **lint: 0 errors / 0 warnings**); prompter bundle; stills contact sheet + slides PDF (81 slides, 0 QA flags); 3 thumbnails; image licences; recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (81 beats, 1,339 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py |
| `process/fetch_images.py` | Downloads the Commons images + `img/licenses.json` |
| `process/make_previews.py` | Contact sheet + slides PDF from batch-rendered stills |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/emu-war-en-slides.pdf` | Stills review |
| `thumbnails/` | 3 drafts (1280×720) + `make_thumbs.py` + 320×180 check sheet |
| `img/` + `img/LICENSES.md` | 11 Wikimedia images (PD / CC BY-SA 4.0) with credits |

Length: 1,339 words ≈ **9:15 at 145 wpm** (9:36 on the 150-wpm lint clock). Hook (beats 1–5) ≈ 37 s; roadmap beat 6 ends at 0:44.

## Why this topic, why now
- Heavy fresh coverage in Nov–Dec 2026 around the 94th anniversary (2 Nov – 10 Dec 1932): National Interest (2 Nov), Daily Galaxy (15 Nov), GunsAmerica (29 Nov), Half-Arsed History podcast (8 Dec), Instagram history reels (9 Dec), a new novel (*The Emus of Campion Valley*, Nov 2026).
- Topical hooks: Reuters column (17 Jul 2026) using the Emu War as a lesson for the 2026 Iran war; the Cleese/Schneider *Great Emu War* film reported as "filming in Australia in 2027".
- Publish date sits in **Australia Day week** (26 Jan), when "Australia history" searches peak. Evergreen meme topic with proven high CTR.
- Not a repeat: no other branch/folder covers animals, Australia, or the 1930s; not winter, WWII, space, Greece, medicine or a food ban.

## 1. Title
**Pick: Australia Went to War With Emus. Here's Who Really Won.** (55 chars). Curiosity gap on a famous meme + promises the twist (the "emus won" punchline is only half true).

A/B (YouTube Test & compare) — all accurate:
1. Australia Went to War With Emus. Here's Who Really Won. ← launch
2. The Emu War: How 20,000 Birds Beat the Australian Army
3. Australia Sent Machine Guns to Fight Emus. It Didn't Go Well.
4. The Emu War's Numbers Don't Add Up (Australia, 1932)

(Avoid "Australia declared war": it was never formally declared. #2 "beat" is defensible on the army's own goals — the population was barely dented — and the video gives the counter-view.)

## 2. The hook (beats 1–5, ≈ 37 s)
> Western Australia, November 2nd, 1932. Three soldiers step off a train at a tiny wheat town called Campion. / They carry two machine guns and ten thousand rounds of ammunition. / Their enemy can't fly, doesn't know it's at war, and outnumbers them by about twenty thousand to three. / The newspapers call it the Emu War. And stay to the end, because the army's final numbers are a little too perfect. *(pause)* / So how does a modern army end up fighting birds, and did the birds really win?

Promise 1 ("numbers a little too perfect") is paid off at beats 52–57 (986 kills, 9,860 rounds = exactly 10 per bird; exactly 2,500 wounded). Promise 2 ("did the birds really win?") is paid off in chapter 7 (Coolgardie Miner 1935 counter-view, bounties, fences). Re-hooks: open loop at every chapter end (but_wait ×3, chapter_progress ×3), true/false quizzes at beats 24 and 46, stat counters, 3 cliff lines — no gap over 90 s.

## 3. Thumbnails (1280×720, checked at 320×180: `thumbnails/check-320.png`)
- **A: "THE EMUS WON?"** (`thumbnails/thumb-A-emus-won.png`) ← **RECOMMENDED**. Running emu (big, colour) vs the 1932 Lewis-gun photo, red pill AUSTRALIA · 1932. Animal face + absurd conflict + question that matches the title's promise.
- B: "10 BULLETS PER BIRD" (`thumb-B-10-bullets.png`): the 1932 Lewis gun photo with a red number. Best second test (the "numbers don't add up" angle, pairs with title #4).
- C: "ARMY vs EMUS" (`thumb-C-army-vs-emus.png`): the two 1932 gunners + emu. Clear but less curiosity; test last.

## 4. Description
```
In November 1932, the Australian Army sent three soldiers, two Lewis machine guns and 10,000 rounds of ammunition to Western Australia's Wheatbelt. Their enemy: about 20,000 emus eating and trampling the wheat of struggling WWI veterans.

The guns jammed. The birds split into small groups. Parliament laughed. And the army's final report claimed exactly 10 bullets per dead emu. So who really won the Great Emu War?

We look at the soldier settlers and the Depression, the 1,000-emu ambush that went wrong, the "Minister of the Emu War", round two, the suspiciously tidy numbers, the 1935 newspaper that said it saved the wheat, and how the story became a global meme.

Chapters
00:00 Campion, 2 November 1932
00:44 The soldier settlers
01:38 The enemy: 20,000 emus
03:03 The first battle
04:32 Parliament laughs
05:32 Round two (and the numbers)
06:42 Who really won?
08:13 The legend

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits
(paste the credit block from img/LICENSES.md)

#History #EmuWar #Australia
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing.

## 5. Tags
emu war, great emu war, emu war 1932, australia emu war, australian army vs emus, emus won, lewis gun emus, major meredith emu, george pearce minister of the emu war, western australia wheatbelt history, campion 1932, soldier settlers, australia history, animals in history, weird history, history explainer, australia day history

## 6. Pinned comment
> The army's report claimed 986 emus with 9,860 rounds: exactly 10 bullets each. 🤨 So who really won: the emus, the farmers, or nobody? Vote below. And for another "this backfired" story, watch Coffee Was Banned in the playlist. ☕

## 7. Publish
- **Sun 24 Jan 2027, 17:00 GMT** (Mon 25 Jan 04:00 AEDT / 01:00 AWST; Sun 12:00 EST). Australia Day: Tue 26 Jan. Not used by any other English Convey episode.
- Record by Mon 18 Jan; upload/schedule by Wed 20 Jan.
