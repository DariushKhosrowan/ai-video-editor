# English Convey · Video #3 — «کریسمسِ ممنوع» — Plan & publish kit

Branch: `video/english-convey-video3-banned-christmas` (from `origin/master` + merge of `origin/viral-visuals-raea` for the viral-v2 kit; **not merged to master**, a critique/revision round comes first).
Folder: `khordegir-studio/videos/english-convey-video3-banned-christmas/`
Status (2026-12-14): script (2 Gemini rounds + full self fact-check, see `FACT-AUDIT.md`), 86-beat viral-v2 deck (lint: 0 errors / 0 warnings), prompter bundle, stills + contact sheet, 3 thumbnail drafts, licences, recording checklist. **Next: record.**

| File | What |
|---|---|
| `process/beats.py` | **Source of truth** for the narration (one entry per beat) + the 10 phrases |
| `process/gen_video3.py` | Builds `video.yaml`, `script.md`, `prompter/*` from `beats.py` (run after every narration edit) |
| `video.yaml` | The deck (style `viral-v2`, theme `khordegir-dark`, presenter hidden), read by studio / live prompter / recording studio |
| `script.md` | Readable Persian script with timestamps, phrase boxes, glossary, sources |
| `prompter/` | `steps.json`, `prompter.txt`, `prompter.html`, `steps_data.lua` (same export as the OBS console) |
| `img/` + `img/LICENSES.md` | 18 Wikimedia Commons images (PD / CC0 / CC BY / CC BY-SA), credit block for the description |
| `preview/contact-sheet.jpg`, `exports/english-convey-video3-slides.pdf` | Stills review (all 86 beats) |
| `thumbnails/` | `make_thumbs.py` + `thumb-A/B/C-*.png` (1280×720) |
| `gemini/` | Every Gemini prompt, request and answer + which lines were used (`02-applied.json`) |
| `RECORDING-CHECKLIST.md` | What to record, where to look, energy notes |
| `FACT-AUDIT.md` | Every beat mapped to the verified fact it states |

---

## 1. Angle (and why)

**"Governments keep trying to ban Christmas, and the ban keeps backfiring."** Not a "countries where Christmas is banned" list, because almost no country bans it outright for everyone today (the myth-bust is part of the hook value). Instead it is a 380-year story with one pattern: London and Canterbury in 1647, Massachusetts in 1659 (with an echo in a Massachusetts school this month), the Soviet tree ban and its 1935 comeback as the "New Year tree", today's map (Brunei, North Korea, Somalia's one-day "ban", China, Tajikistan, Saudi Arabia, Maldives on 7 Dec 2026, and a neutral Iran note). Then the psychology explains the pattern: reactance (Brehm 1966, the record experiment), forbidden fruit (Bushman & Stack 1996) and the Streisand effect (2003).
Why it's clickable: a seasonal search peak (22–25 Dec), fresh December 2026 news hooks, a surprising visual cold open (a Christmas football riot), and a "your brain does this too" payoff. It's also the English Convey format: story + psychology + 10 phrases.
Honest thesis (fact-safe): bans rarely erase a celebration. They usually make it louder and more meaningful. Brunei's ban still stands, and we say so.

## 2. Titles (Persian + English)

1. **چرا حکومت‌ها کریسمس را ممنوع کردند؟ (و چرا نتیجهٔ عکس داد)** · *Why Governments Banned Christmas (And Why It Backfired)* ← **PICK**
2. جرم: کریسمس! وقتی جشن گرفتن ممنوع بود · *Crime: Christmas! When Celebrating Was Illegal*
3. هرچه ممنوع‌تر، جذاب‌تر: روان‌شناسی ممنوعیت کریسمس · *The More It's Banned, the More We Want It*
4. کشوری که کریسمس را فقط یک روز ممنوع کرد! · *The Country That "Banned" Christmas for One Day*
5. ممنوعیت کریسمس + ۱۰ اصطلاح انگلیسی که باید بلد باشی · *The Christmas Ban Story + 10 English Phrases*

Why #1: it's the exact search phrase ("ban Christmas", «کریسمس ممنوع»). It carries the payoff word (backfired) that the video teaches, and it promises a "why", which suits the psychology. Gemini's best was a close variant ("چرا بعضی کشورها کریسمس را ممنوع کردند؟ (و چرا شکست خوردند)"). I kept "governments" because the story includes a parliament, a colony and an island council, not only countries. A/B test candidate: #2.

## 3. Thumbnails (3 concepts + pick)

- **A: Cromwell vs the tree** (`thumbnails/thumb-A-cromwell-vs-tree.png`). The stern 17th-century face (eye contact = emotional focal point) next to a glowing tree with a red ⛔, text **«کریسمس ممنوع!»** plus a pill `BANNED · 1647`. ← **PICK for launch** (face + conflict + 2 words, readable on a phone).
- **B: Then vs now** (`thumb-B-then-vs-now.png`). The 1652 woodcut of Father Christmas being turned away vs a 2026 glowing tree, text **«چرا برگشت؟»**. Sells the psychology and the curiosity gap.
- **C: Forbidden tree** (`thumb-C-forbidden-tree.png`). Gemini's pick: a tree behind yellow "BANNED / DO NOT CELEBRATE" tape, text **«درختِ ممنوعه!»**.
Use YouTube "Test & compare" with A / C / B. Iran imagery is deliberately **not** used on thumbnails.

## 4. Length & publish

- 86 beats, 1,708 words, **≈12:04 at 150 wpm** (≈11:30 at a natural 157 wpm). Target 10–12 min. If the take runs long, the first cuts are beats 46 (versus), 57 (Saudi) and 78 (list), about 25 s together.
- **Publish Sunday 20 Dec 2026, 20:30 Tehran time** (09:00 Los Angeles, 12:00 New York, 17:00 London). That gets it indexed before the 22–25 Dec search peak and lands at evening prime time for Iran and the morning for the US diaspora. Fallback: Mon 21 Dec, same time. Note that 21 Dec is Yalda night, so Persian feeds will be crowded that evening.
- Shorts: Short 1 on publish day, Short 2 on 22 Dec, Short 3 on 24 Dec.

## 5. Chapters (timestamps estimated at 150 wpm, re-time after the edit)

```
00:00 قلاب: کریسمس ۱۶۴۷، شورش فوتبال
00:55 جنگ پیوریتن‌ها با کریسمس
03:39 جریمهٔ پنج شیلینگی (ماساچوست)
04:43 درختی که برگشت (شوروی)
06:12 نقشهٔ ممنوعیت امروز
08:31 مغزِ ممنوع (روان‌شناسی)
10:35 ده اصطلاح + تمرین
```

## 6. Retention map

```retention
00:00 · beat 1  · hook-consequence · London 1647: the Lord Mayor and veteran soldiers tear down holly and ivy
00:13 · beat 3–4 · escalation      · Canterbury: shops ordered open → wares thrown, mayor knocked down, FOOTBALL (slam)
00:27 · beat 5  · silence / twist  · «It backfired.» (pause)
00:31 · beat 6  · payoff-promise   · "why does a banned celebration come back stronger? … a simple 1966 experiment" (cine_tease)
00:41 · beat 7  · roadmap          · chapter_overview: England → Massachusetts → Moscow → today → your brain → 10 phrases
00:47 · beat 8  · you-moment       · «نکن» → «حالا حتماً»
00:55 · beat 9  · chapter          · England
01:30 · beat 13 · re-hook / myth   · TRUE OR FALSE: "Cromwell banned Christmas" → FALSE (he wasn't even in Parliament when it passed)
02:22 · beat 19 · open-loop        · "even Parliament's famous general was fined. Guess how much?" → beat 20: five shillings
03:05 · beat 24 · callback         · back to the Canterbury football → the Second Civil War
03:31 · beat 27 · but_wait         · "across the ocean, with an exact price"
04:27 · beat 35 · callback         · 2026 Massachusetts parents answer with carols
04:34 · beat 36 · open-loop        · "now a fight against a tree" (cine_tease)
04:43 · beat 37 · subscribe        · cine_subscribe (≈39%)
05:30 · beat 42–44 · payoff         · Postyshev's 1935 Pravda piece → the tree comes back as the "New Year tree"
06:00 · beat 47 · re-hook          · "think this is the past? This month an island banned public Christmas"
06:12 · beat 48 · micro-loop       · "in one country a 'ban' lasted one day in the news. Guess where?"
06:22 · beat 49 · true/false       · Somalia since 2009? FALSE → beat 50: one day (payoff)
06:51 · beat 52 · true/false       · Brunei bans public Christmas… and 25 Dec is a public holiday: TRUE
07:32 · beat 56 · callback         · Tajikistan's school ban = the Soviet New Year tree again
08:20 · beat 61 · chapter_progress · "four bans, one pattern"
08:24 · beat 62 · open-loop        · "the answer is in an experiment"
08:52 · beat 66 · guess            · the third record becomes unavailable: up or down?
09:01 · beat 67 · payoff / freeze  · UP: "more attractive" (cine_freeze, pays off the beat-6 promise)
09:44 · beat 72 · stat-payoff      · Streisand: 6 downloads → 420,000+ visitors
09:56 · beat 73 · re-hook / nuance · "so every ban fails? No, Brunei's stands", the honest thesis
10:25 · beat 76 · open-loop        · "how many of the 10 phrases do you remember?"
10:51 · beat 79–81 · quiz           · three quick checks (blind eye / slap on the wrist / backfired)
11:16 · beat 82–83 · callback+payoff · the 1652 woodcut: "Keep out, you come not here" / "O Sir, I bring good cheere"
11:30 · beat 84 · payoff           · "remember Canterbury? the ban only brought out a football… The more you push, the more they pull."
11:51 · beat 86 · comment-question · "ever wanted something more just because it was forbidden?" + previous episode
```
Pattern interrupts: a different screen type at least every 20–40 s (lint-checked). Re-hooks: at most 90 s apart (lint-checked).

## 7. The 10 English phrases (in teaching order)

to backfire · to crack down on · to turn a blind eye · a slap on the wrist · behind closed doors · to put a damper on · to go underground · to make a comeback · forbidden fruit · the more you push, the more they pull (+ the "The more…, the more…" structure). The meanings, IPA, pronunciation tips and examples are in `script.md` (glossary) and on each `define_term` card. *reactance* is a bonus key term.

## 8. Shorts plan (9:16, cut from the deck: `python3 -m khordegir render … --formats 9:16` or reel range)

| # | Beats | ≈ length | 9:16 hook caption | Title |
|---|---|---|---|---|
| 1 | 1–5 (+ a 2 s card of beat 25 *to backfire*) | 30 s | «۱۶۴۷: کریسمس جرم بود. مردم فوتبال آوردند ⚽» | Christmas was illegal, so they played football · کریسمس ممنوع شد… |
| 2 | 64–67 + 70 | 40 s | «یک آزمایش ۱۹۶۶: چرا چیزِ ممنوع جذاب‌تر است؟» | The 1966 experiment behind "forbidden fruit" |
| 3 | 71–72 + 74 | 30 s | «۶ دانلود ← ۴۲۰ هزار بازدید. فقط چون خواست حذفش کند» | The Streisand effect in 30 seconds · the more you push… |

Each Short ends with the phrase card and "full story on the channel".

## 9. Description

**Persian**
```
۱۶۴۷، کانتربری: کریسمس جرم بود، مغازه‌ها باید باز می‌ماندند… و مردم وسط خیابان فوتبال راه انداختند.
چرا هر بار حکومتی جشنی را ممنوع می‌کند، همان جشن قوی‌تر برمی‌گردد؟

از جنگ پیوریتن‌ها با کریسمس و جریمهٔ پنج شیلینگی ماساچوست، تا درختی که شوروی ممنوع کرد و بعد با اسم «درخت سال نو» برگرداند، و نقشهٔ امروز (برونئی، کرهٔ شمالی، سومالی، چین، مالدیو…).
بعد سراغ مغز خودمان می‌رویم: آزمایش جک برم (۱۹۶۶)، «میوهٔ ممنوعه» و اثر استرایسند.
و در مسیر، ۱۰ اصطلاح انگلیسی کاربردی: to backfire, to crack down on, to turn a blind eye, a slap on the wrist, behind closed doors, to put a damper on, to go underground, to make a comeback, forbidden fruit, the more you push the more they pull.

فصل‌ها
00:00 قلاب: کریسمس ۱۶۴۷
00:55 جنگ پیوریتن‌ها با کریسمس
03:39 جریمهٔ پنج شیلینگی (ماساچوست)
04:43 درختی که برگشت (شوروی)
06:12 نقشهٔ ممنوعیت امروز
08:31 مغزِ ممنوع: روان‌شناسی ممنوعیت
10:35 ده اصطلاح + تمرین
```
**English**
```
Christmas 1647: celebrating was illegal, shops were forced open… so the people of Canterbury played football in the streets.
Why do bans on celebrations so often backfire? From the Puritans and Massachusetts' five-shilling fine to the Soviet tree that came back as a "New Year tree", today's map, and the psychology of reactance, forbidden fruit and the Streisand effect. Persian narration, 10 English phrases.

Chapters
00:00 Hook: Christmas 1647
00:55 The Puritan war on Christmas
03:39 The five-shilling fine (Massachusetts)
04:43 The tree that came back (USSR)
06:12 Today's map of bans
08:31 The forbidden brain (psychology)
10:35 10 phrases + quiz
```
**Sources** (paste under the chapters): the `sources:` list in `video.yaml` (23 items, also in `script.md` → «منابع»).
**Image credits**: section 3 of `img/LICENSES.md` (required for the CC BY / CC BY-SA images).
**Hashtags**: `#EnglishConvey #یادگیری_زبان_انگلیسی #کریسمس`

## 10. Tags

```
English Convey, یادگیری زبان انگلیسی, اصطلاحات انگلیسی, کریسمس, ممنوعیت کریسمس, تاریخ کریسمس, روانشناسی, میوه ممنوعه, اثر استرایسند, backfire, crack down on, turn a blind eye, slap on the wrist, behind closed doors, forbidden fruit, reactance, Christmas ban, banned Christmas, why Christmas was banned, Puritans Christmas, Christmas 1647, Soviet New Year tree, Streisand effect, English idioms Persian
```

## 11. Pinned comment

```
تا حالا چیزی را فقط چون ممنوع بود، بیشتر خواستی؟ 👀
جوابت را با یکی از ۱۰ اصطلاح امروز بنویس (مثلاً: "It was forbidden fruit for me…").
Have you ever wanted something MORE just because it was banned? Answer using one of today's phrases 👇
```

## 12. End screen (last ~20 s = beat 86)

- Left slot: **Video #1, "Why a Calm 'No' Makes a Room Freeze"**. The narration names it (the psychology of social pressure is the natural next watch after reactance).
- Right slot: "Best for viewer" (YouTube picks).
- Subscribe circle over the speaker area. The deck's `end_screen` already leaves the space.

## 13. Sources / fact-check table (every claim on screen; all opened 2026-12-14)

| Claim (beat) | Source | Date |
|---|---|---|
| London Christmas 1647: Lord Mayor + veteran regiments tearing down holly/ivy; Canterbury football and holly bushes; rioting spread over Kent → Second Civil War (1, 4, 24) | https://theconversation.com/when-christmas-was-cancelled-a-lesson-from-history-149310 | 13 Nov 2020 |
| Canterbury 22 Dec 1647: market proclaimed on Christmas Day, wares thrown, mayor knocked down; mince-pie story; Fairfax fined 5 shillings (1655) (3–4, 16, 20) | https://history.port.ac.uk/?p=3026 | 13 Dec 2023 |
| Scotland 1640 → public holiday 1958; June 1647 ordinance; 1652 shops open; *Vindication of Christmas* 1652; 1656 MPs kept awake; 1660 restoration (11–12, 22, 26, 82) | https://historiamag.com/oliver-cromwells-war-on-christmas | 23 Dec 2021 |
| Cromwell absent from Parliament when the 1647 ban passed; never repealed it (13) | https://historiamag.com/oliver-cromwells-war-on-christmas | 23 Dec 2021 |
| Ordinance of June 1647 | https://www.british-history.ac.uk/no-series/acts-ordinances-interregnum/p954 | 1647 (online) |
| Scotland public holiday 1958 | https://en.wikipedia.org/wiki/Christmas_in_Scotland | accessed 14 Dec 2026 |
| Massachusetts 1659 "Penalty for Keeping Christmas", five shillings ≈ $48 (2014) (28–30) | https://www.mass.gov/news/massachusetts-law-banning-christmas | 16 Dec 2014 |
| Repealed 1681 under pressure from London (31) | https://www.massmoments.org/moment-details/christmas-celebration-outlawed.html | n.d. |
| Harwich "holiday-free" classrooms, parents sing carols (33–35) | https://kval.com/news/nation-world/parents-push-back-on-massachusetts-school-districts-ban-on-classroom-holiday-decorations-christmas-rrt | 10 Dec 2026 |
| USSR: 1929 working day; 1930 six-day week; apartment checks; Postyshev's 28 Dec 1935 Pravda piece (8 sentences, p. 3); New Year tree (38–47) | https://blogs.loc.gov/law/2016/01/christmas-soviet-style ; https://tass.ru/info/28394193 | 15 Jan 2016; 8 Dec 2026 |
| Somalia: ban announced 23 Dec 2015, denied next day; "since 2009" is wrong (48–50) | https://www.voanews.com/a/somali-minister-no-ban-christmas-new-years-parties/3117617.html ; https://terriblemaps.co.uk/countries-where-christmas-is-banned/ | Dec 2015; 8 Dec 2026 |
| Brunei: public celebration banned since 2014, up to 5 years for Muslims, 25 Dec public holiday (51–52) | https://terriblemaps.co.uk/countries-where-christmas-is-banned/ ; https://www.icj.org/wp-content/uploads/2013/10/Brunei-Syariah-Penal-Code-Order-2013-eng.pdf | 8 Dec 2026; 2013 |
| North Korea: 24 Dec = Kim Jong-suk's birthday (53) | https://www.yna.co.kr/view/AKR20221223121100504 | 24 Dec 2022 |
| China: Langfang 2018, "China cracks down on Christmas" (54–55) | https://www.theguardian.com/world/2018/dec/24/china-cracks-down-on-christmas-celebrations | 24 Dec 2018 |
| Tajikistan school/university ban 2015, 2017 (56) | https://asiaplus.news/en/2015/12/24/tajikistan-uzbekistan-greet-holidays-with-bans/ | 24 Dec 2015 |
| Saudi: back rooms → trees openly in Riyadh malls since ~2020 (57) | https://www.theguardian.com/world/2022/dec/24/you-see-trees-on-sale-the-easing-of-saudi-arabia-christmas-taboo | 24 Dec 2022 |
| Maldives Fulidhoo: no public Christmas celebrations (47, 58) | https://byline.mv/19328 | 7 Dec 2026 |
| Iran: Armenian/Assyrian church celebrations, Armenian Christmas 6 Jan, Mirza-ye Shirazi "Christmas market" (59–60) | https://www.hamshahrionline.ir/news/912556/ ; https://ifpnews.com/christmas-eve-atmosphere-brings-festive-mood-to-tehran/ | 27 Dec 2024; 27 Dec 2025 |
| Reactance definition (Brehm 1966) (64, 68) | https://dictionary.apa.org/reactance-theory | 19 Apr 2018 |
| Record experiment: 3rd-ranked record became more attractive when unavailable (65–67) | https://doi.org/10.1016/0022-1031(66)90086-2 (abstract: https://www.academia.edu/12701786/) | Jul 1966 |
| Forbidden fruit: warning labels raised interest, 3 experiments (69–70) | https://psycnet.apa.org/record/1996-06304-002 ; https://websites.umich.edu/~bbushman/bs96.pdf | 1996 |
| Streisand effect: 6 downloads (2 by her lawyers) → 420,000+ visitors in a month (71–72) | https://en.wikipedia.org/wiki/Streisand_effect | accessed 14 Dec 2026 |

**Deliberately NOT used:** the Nov-2026 "leaked Iranian directive" (unverified), anything about converts, arrests or house churches; Somalia "since 2009"; the Saudi "2016 / Al-Oraifi" claim; Stalin anecdotes; "every ban fails".

## 14. Where Gemini was used (gemini-3-flash-preview, thinkingLevel high)

_Beat numbers in this section are the pre-final numbering. Add 1 for beats ≥ 13, because the Cromwell myth-bust beat was inserted later._

1. `gemini/01-hooks-critique-titles.*`: 3 alternative cold opens + pick (Option 1, "Canterbury riot"), a critique, 5 titles, 3 thumbnail concepts. **Used:** the hook pick (structure and the London→Canterbury→football→"It backfired" order, which matched the draft), the "one-day ban" micro-loop (beat 47), a plainer Scotland line, the "لجبازی روانی" wording, thumbnail concept C ("درختِ ممنوعه!"), and the title-1 direction. **Rejected:** an invented town-crier quote, "ممنوعیت همیشه بنزین روی آتش است", Option 3's London/Massachusetts mix-up, and the "From Stalin…" title.
2. `gemini/02-rewrite-script.*`: a full beat-by-beat Persian rewrite. Each line was checked against `gemini/verified-facts.md`. **Used verbatim: 25 beats; used edited: 12 beats; rest kept from the original draft** (list in `gemini/02-applied.json`). Rejected rewrites had factual errors: Brunei "fines and prison for Muslims celebrating", North Korea "they celebrate it", Streisand "seen 6 times", Father Christmas saying the third figure's line, the Soviet "Santa banned in 1928", China "plans to crack down", and others.
3. `gemini/03-final-critique.*`: the final critique round (fact-risk, retention, payoff, voice, scores: hook 9, retention 7, teaching 10, overall 8.5). **Applied:** the Somalia wording ("a 'ban' that lasted one day in the news"), the re-hook at beat 46, the Canterbury football callback in the payoff (beat 83), a tighter beat 14, and spoken-voice rewrites of beats 9, 21, 36, 63, 67. **Not applied:** merging beats (that breaks the beat/animation structure) and fully colloquial spelling («اون‌ها، بودن»), which would be inconsistent with the rest of the narration.

**Final self-check (after the Gemini rounds):** every beat was re-read against `gemini/verified-facts.md` (`FACT-AUDIT.md`). Fixes: dropped "every time" from the promise (beat 6); removed the unverified "rich general" (beat 21) and "printed in London" (beat 82); "its own law", not "the same law" (beat 27); "banned *public* Christmas" (beat 47); softened the closing thesis (beat 85). The Cromwell portrait was taken off the Parliament and Fairfax cards (it implied Cromwell was the banner or was Fairfax) and is now used only on a new myth-bust beat 13, "Cromwell banned Christmas? False" (Historia, Cromwell Museum curator). That also justifies thumbnail A: the face people blame.
