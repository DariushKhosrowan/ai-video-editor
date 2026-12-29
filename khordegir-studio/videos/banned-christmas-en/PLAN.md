# Banned Christmas — ENGLISH channel version: publish plan

Status (2026-12-14): native English script (3 Gemini rounds + my fact-check, see `FACT-AUDIT.md`, `gemini/02-applied.md`), 82-beat viral-v2 deck on theme `english-convey` (English, LTR; lint: 0 errors / 0 warnings), prompter bundle, stills + contact sheet + slides PDF, 3 thumbnails, licences, recording checklist. **Next: record.** Separate project from the Persian Video #3 (`../english-convey-video3-banned-christmas/`, untouched); both are published.

| File | What |
|---|---|
| `process/beats.py` | Narration source of truth (82 beats, 1,571 words) |
| `process/gen_en.py` | Builds `video.yaml`, `script.md`, `prompter/` from beats.py |
| `video.yaml` | The deck (viral-v2, english-convey, presenter hidden) |
| `script.md` | Readable script with beat timestamps + sources |
| `prompter/` | prompter.txt / prompter.html (LTR) / steps.json / steps_data.lua |
| `preview/contact-sheet.jpg`, `exports/banned-christmas-en-slides.pdf` | Stills review (all 82 beats, 0 QA flags) |
| `thumbnails/` | 3 drafts + `make_thumbs.py` |
| `gemini/` | Prompts, raw outputs, v1 draft, what was applied/rejected |

Length: 1,571 words ≈ **10:50 at 145 wpm** (11:08 on the 150-wpm lint clock incl. the 2 pauses). Cold open (beats 1–7) ≈ 39 s.

## 1. Title
**Pick: Christmas Was Banned. Here's Why It Backfired** (46 chars; Gemini's #1 in the final ranking; true for 1647 England, the USSR and Streisand, and the script says "often", never "always").

A/B (YouTube Test & compare): 
1. Christmas Was Banned. Here's Why It Backfired ← launch
2. Christmas Was Illegal. So They Played Football.
3. Why Banning Christmas Made People Want It More
4. The 400-Year War on Christmas (and Why It Backfired)
5. Why Governments Banned Christmas, and What Happened Next

## 2. The hook (beats 1–7, ≈ 39 s)
> London, Christmas 1647. The Lord Mayor and veteran soldiers are tearing holly and ivy off the streets. / Christmas is now illegal. No feast, no church service, not even a green branch on your door. / In Canterbury, the town crier orders every shop open on Christmas Day. / The crowd throws the goods into the street and knocks the mayor down. / And then somebody brings out a football. / The ban? It backfired. *(pause)* / Why does a banned celebration come back stronger? By the end, a 1966 experiment will show you.

Base: Gemini call 01, hook "The Riot Focus (Action)", tightened after call 02's critique (97 → 81 words).

## 3. Thumbnails (1280×720)
- **A: "IT WAS ILLEGAL"** (`thumbnails/thumb-A-it-was-illegal.png`) ← **RECOMMENDED**. The 1652 *Vindication of Christmas* woodcut (Father Christmas, "O Sir, I bring good cheere") with a red ⛔, split against a glowing modern tree; red pill CHRISTMAS · 1647. A face, a clear conflict, 3 words, complements the title instead of repeating it. Gemini's pick (call 02). Text checked visually at full size and at 320×180.
- B: "IT BACKFIRED" (`thumb-B-it-backfired.png`): the mob-football crowd + a BANNED stamp. Strong, but the photo is a modern Shrovetide match (traffic lights visible), so no year on it; test only.
- C: "THE FORBIDDEN TREE" (`thumb-C-forbidden-tree.png`): the tree behind BANNED / DO NOT CELEBRATE tape. Good second test against A.

## 4. Description
```
In 1647, Christmas was made illegal. No feasts, no church services, not even a green branch on your door. But in Canterbury, the ban started a riot… and a football game.

Why do bans on celebrations so often backfire? From Puritan England and Massachusetts' five-shilling Christmas fine to the Soviet Union turning the Christmas tree into a "New Year tree", governments have tried to shut down Christmas for almost four centuries.

Today, Brunei bans public Christmas celebrations, one island council in the Maldives has just barred them from public places, and Saudi Arabia has gone the other way. Then we look inside your own brain: Jack Brehm's 1966 reactance experiment, the "forbidden fruit" effect, and the Streisand effect, and what all of it says about banning anything today.

Chapters
00:00 Cold open: Christmas 1647
00:54 The Puritan war on Christmas
03:04 The five-shilling fine (Massachusetts)
04:10 The tree that came back (USSR)
05:36 Today's map
08:00 The forbidden brain
09:41 Banning anything today

Sources
(paste the "sources" list from video.yaml / script.md)

Image credits (Wikimedia Commons)
- Christmas in the streets of Tehran (Dec. 2022) - 09.jpg — Tasnim News Agency (photo: Mohammadhossein Movahedinejad) — CC BY 4.0 — https://commons.wikimedia.org/wiki/File%3AChristmas_in_the_streets_of_Tehran_%28Dec._2022%29_-_09.jpg
- Westgate Towers, Canterbury - geograph.org.uk - 4804969.jpg — Julian Paren — CC BY-SA 2.0 — https://commons.wikimedia.org/wiki/File%3AWestgate_Towers%2C_Canterbury_-_geograph.org.uk_-_4804969.jpg
- Streisand Estate.jpg — Required attribution is: Copyright (C) 2002 Kenneth & Gabrielle Adelman, California Coastal Records Project, www.californiacoastline.org — CC BY-SA 3.0 — https://commons.wikimedia.org/wiki/File%3AStreisand_Estate.jpg
- Münster, Spiekerhof, Weihnachtsbaum -- 2021 -- 9089.jpg — Dietmar Rabich — CC BY-SA 4.0 — https://commons.wikimedia.org/wiki/File%3AM%C3%BCnster%2C_Spiekerhof%2C_Weihnachtsbaum_--_2021_--_9089.jpg
- Royal Shrovetide Football - geograph.org.uk - 3329775.jpg — John M — CC BY-SA 2.0 — https://commons.wikimedia.org/wiki/File%3ARoyal_Shrovetide_Football_-_geograph.org.uk_-_3329775.jpg
- Mince pies on a plate, December 2008.jpg — Kai Chan Vong — CC BY 2.0 — https://commons.wikimedia.org/wiki/File%3AMince_pies_on_a_plate%2C_December_2008.jpg
- White Christmas In Woodstock Vermont (192715377).jpeg — Jesse Collins — CC BY 3.0 — https://commons.wikimedia.org/wiki/File%3AWhite_Christmas_In_Woodstock_Vermont_%28192715377%29.jpeg
- Vank Cathedral church, Isfahan, Iran.jpg — Amirpashaei — CC BY-SA 4.0 — https://commons.wikimedia.org/wiki/File%3AVank_Cathedral_church%2C_Isfahan%2C_Iran.jpg
- Public-domain works: John Taylor, *The Vindication of Christmas* (1652) frontispiece; F. D. Millet, *Between Two Fires*; after Samuel Cooper, *Oliver Cromwell*; G. H. Boughton, *Puritans going to church*; *Bezbozhnik u stanka* no. 22 (1931); A. Radakov (1929); *Globus* (1935) photo of P. Postyshev; U.S. Fish & Wildlife Service, holly in snow. All via Wikimedia Commons.

#History #Psychology #Christmas
```
Chapters are on the 150-wpm lint clock: **re-time them from the real take** before publishing (YouTube needs 00:00 first, ≥ 3 chapters, each ≥ 10 s).

## 5. Tags
Christmas history, banned Christmas, when Christmas was illegal, Puritans Christmas ban, 1647 Christmas riot, Canterbury Christmas riot, Oliver Cromwell Christmas myth, Massachusetts Christmas ban, Soviet New Year tree, history of Christmas bans, reactance theory, psychology of bans, forbidden fruit effect, Streisand effect, history explainer

## 6. Pinned comment
> The second someone says "don't", a little voice says "now I really want to." 🧠 What's a book, song, game or snack you wanted way more just because it was off-limits? Best forbidden-fruit story gets a heart. 🎄

## 7. Shorts (9:16, cut from the deck: `python3 -m khordegir reel videos/banned-christmas-en …` or `render --formats 9:16`)
| # | Beats | ≈ length | First-frame caption | Title |
|---|---|---|---|---|
| 1 | 1–6 (+ end card "full story on the channel") | 30 s | "In 1647, Christmas was illegal" | Christmas Was Illegal, So They Played Football 🎄 |
| 2 | 62–66 | 40 s | "Why do we want what we can't have?" | The 1966 Experiment Behind "Forbidden Fruit" 🧠 |
| 3 | 69–71 | 30 s | "6 downloads → 420,000 visitors" | The Streisand Effect in 30 Seconds 📸 |

Shorts 1 and 2 from Gemini call 03 (beat ranges adjusted); 3 tightened to end on the honest "does every ban fail? No…" beat.

## 8. Publish time
**Saturday 19 December 2026, 19:00 GMT** = 20:00 CET · 14:00 ET · 11:00 PT · 22:30 Tehran.
Why: lands in the UK/EU Saturday evening and early US afternoon, so it gathers first-hour views in Europe and peaks again into the US evening (18:00–21:00 ET); the last weekend before Christmas, when "Christmas history" searches are high and before people go offline for the 24th–25th. Fallback: Friday 18 Dec, same time. Post Short #1 on 18 Dec as a teaser and Shorts #2–3 on 20–22 Dec, each pointing to the full video. Stagger from the Persian upload so the two don't compete for the same notification slot.

## 9. Retention map (lint clock)
```
00:00 · 1–5   · hook-consequence · London 1647 → Canterbury → mayor knocked down → FOOTBALL (slam)
00:28 · 6     · silence/twist    · "The ban? It backfired." (pause)
00:32 · 7     · payoff-promise   · "By the end, a 1966 experiment will show you" (paid off at 64–65)
00:46 · 9     · you-moment       · "now I really want to"
01:30 · 14    · myth-bust        · TRUE OR FALSE: Cromwell banned Christmas → FALSE
02:04 · 18    · open loop        · "Guess how much?" → 5 shillings
02:29 · 21    · callback         · Canterbury football → Second Civil War
02:55 · 24    · but_wait         · "their ban came with an exact price"
03:19 · 27    · callback         · "the same five shillings as Fairfax"
04:00 · 33    · open loop        · "a superpower versus a tree"
04:10 · 34    · subscribe        · cine_subscribe
05:14 · 42    · payoff           · "the winner? The tree."
05:29 · 44    · re-hook          · "this month, a small island…"
05:36 · 45    · riddle           · "a ban that lasted one day" → Somalia true/false
06:11 · 49    · twist            · Brunei true/false: 25 Dec is a holiday → TRUE
06:53 · 54    · callback         · Tajikistan = the Soviet New Year tree
07:51 · 60    · open loop        · "hiding in a stack of old records"
08:22 · 64–65 · guess → payoff   · up or down? → UP (cine_freeze)
09:24 · 71    · honest re-hook   · "does every ban fail? No. Brunei's still stands."
09:41 · 73–77 · reflection       · banning anything today + "do I want it, or my choice back?"
10:26 · 78–80 · callback+payoff  · the 1652 woodcut → the Canterbury football
10:56 · 82    · comment-question · "what did you want more because someone banned it?"
```
