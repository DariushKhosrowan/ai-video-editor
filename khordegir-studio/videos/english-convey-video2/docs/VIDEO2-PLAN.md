# English Convey · Video #2 — Plan & continue-from-here

Branch: `video/english-convey-video2` · Folder: `khordegir-studio/videos/english-convey-video2/`
Status (2026-12-09): **Phase 1 done** (title, thumbnail concepts + layout drafts, scaffold, this plan).
`video.yaml` is a 2-beat PLACEHOLDER made with `khordegir new … --from package.md` — it is replaced by the AI Studio package (step 1 below).

Topic: marrying someone with an **active** addiction — why it is risky and what to check before saying yes.
Same audience/tone as Video #1 ("Why a Calm "No" Makes a Room Freeze"): English learners 18–35, calm, caring,
psychology-backed, ~10–12 min, style `viral-v1`, theme `english-convey`, presenter hidden, podcast show "English Convey",
host Dariush Khosrowan.

**Tone guardrails (non-negotiable):** never "never marry an addict"; addiction is a health condition, not a character
verdict; the video is about *active, untreated* addiction and the partner's safety and choice; recovery is real and
possible; no shaming; include a help line card (SAMHSA 1-800-662-4357 in the US / Al-Anon / local equivalents) and a
safety note (if there is violence, safety first). Prefer "someone with an addiction" / "a partner who is still using"
over "an addict" on screen.

---

## 1. Title

Research (YouTube, Dec 2026): the topic's best performers are framed as *the partner's* experience and a hidden truth —
"What Addiction Really Does to a Marriage (No One Talks About This)", "When to Cut Ties with an Addict/Alcoholic"
(Put The Shovel Down, 72K), "How Addiction Actually Progresses (It's Predictable)" (157K), "Married to an Addict:
When is it Time to Go?", "Can a Marriage Survive Drug or Alcohol Addiction". Almost none target the *before the
wedding* moment → open lane. Video #1 pattern = short, calm, "Why…" + a quoted everyday line.

Candidates (≤ 60 chars):
1. **Before You Marry Someone With an Addiction, Watch This** ← BEST
2. Why Love Isn't Enough to Beat an Addiction ← backup 1
3. "I'll Quit for You" — Why That Promise Breaks ← backup 2
4. What No One Tells You About Marrying an Addict (stronger search term, more stigmatizing)
5. Why "I'll Change After the Wedding" Rarely Works (needs evidence for "rarely")
6. Should You Marry Someone Who's Still Using?
7. Why Marrying Someone With an Addiction Is So Risky
8. The Promise You Shouldn't Say "Yes" To
9. Love vs. Addiction: What to Check Before "I Do"
10. What Addiction Quietly Does to the Partner

Why #1: names the exact searcher at the exact moment (deciding), promises usefulness without stigma, strong search
phrase "marry someone with an addiction". Backup 1 mirrors Video #1's "Why…" voice; backup 2 mirrors its quoted-line hook.

## 2. Thumbnails (style = Video #1 look: dark slate #090D16 left-third gradient, Montserrat 900 caps, white + gold
#F5B700 accent, red #EF4444 tag pill, "ENGLISH CONVEY" gold footer, warm painterly café illustration on the right)

Draft layouts (backgrounds are **placeholder Video #1 illustrations** — replace with new cast art):
`thumbnails/draft-A-before-you-say-yes.jpg`, `draft-B-love-isnt-enough.jpg`, `draft-C-ill-quit-i-promise.jpg`
(regenerate: `python3 thumbnails/make_drafts.py` after converting `khordegir/fonts/Montserrat-{900,600}.woff2` to
`/tmp/f/M{900,600}.ttf` with fontTools+brotli; change the `make(...)` source image to the new art).

- **A — BEFORE YOU SAY "YES"** (pairs with title #1). Text: `BEFORE / YOU SAY / "YES"` ("YES" gold), red pill
  `ADDICTION + MARRIAGE`. Right 60%: Priya (sage cardigan) at the café table holding an open ring box, half-smiling but
  uncertain; across the table Noah (navy jacket) — his hand rests by a half-hidden glass/phone, face partly out of
  frame. Warm amber café light on her, cool blue window light on him. **Recommended.**
- **B — LOVE ISN'T ENOUGH** (pairs with backup 1). Text `LOVE / ISN'T / ENOUGH` (ENOUGH red), pill
  `THE RISK NO ONE NAMES`. Right: the four-friend café table from Video #1 (callback) — Ava, Sam, Leo glance at Priya,
  whose engagement ring catches the light; empty chair where Noah should be.
- **C — "I'LL QUIT. I PROMISE."** (pairs with backup 2). Text `"I'LL QUIT. / I PROMISE."` (PROMISE gold), pill
  `BEFORE THE WEDDING`. Right: close-up of two hands across the table — his hand on hers, wearing the ring; behind,
  out of focus, a refilled glass. Text must not cover a face (move text block up / crop art right).

Thumbnail Imagen prompt (A): "Warm painterly digital illustration, same style as an English-learning café cast series,
16:9 1280×720: a young South-Asian woman with long dark hair in a sage cardigan sits at a cosy café table at dusk
holding an open ring box, hopeful but uncertain expression; across the table a young man in a navy jacket, face half
out of frame, his hand near a half-full glass; amber lamp light on her, cool blue window light on him; empty dark
negative space on the LEFT 40% for text; no text, no logos."

## 3. Chapter outline (mirrors Video #1: hook chapter → 3 "forces" → practical moves → calm payoff; ~80–90 beats)

| # | chapter_title | short | ~beats | content | Video #1 mirror |
|---|---|---|---|---|---|
| 1 | THE PROPOSAL | The proposal | 10–12 | Cold open: Priya says yes at the café; the friends notice Noah's third drink / the missing night. Felt "you" moment: the half-second before "yes". Payoff promise: "…and a 15,000-couple study shows the one pattern that predicts divorce" (only if kept). chapter_map overview. | THE PAUSE |
| 2 | FORCE 1 · LOVE ISN'T A TREATMENT | Love isn't enough | 16–18 | Addiction as a health condition (brain reward/habit, not weakness); why love/marriage doesn't cure it; "I'll quit after the wedding" vs. how change really works (stages of change, relapse is common). number_morph: AUD lifetime marital dissolution 30.1% → 48.3%. | FORCE 1 |
| 3 | FORCE 2 · WHAT IT DOES TO THE PARTNER | What it does to you | 18–22 | The partner becomes the manager/parent: finances, excuses, checking; codependency/"enabling" (careful, non-blaming); trust erosion; children and safety (IPV link, careful wording); group_chat beat: friends' messages. | FORCE 2 |
| 4 | FORCE 3 · THE MISMATCH | The mismatch | 14–18 | Discrepant drinking: couples where only one partner drinks heavily do worst (Ostermann 2005; Homish & Leonard 2007; HUNT study); evidence_doc + bad_vs_good ("Addiction = bad person" ✗ / "Active, untreated addiction = high risk" ✓). cine_subscribe here (~40%). | FORCE 3 |
| 5 | FIVE QUESTIONS BEFORE YES | Five questions | 8–10 | checklist_reveal: 1) Is it active or in recovery, and for how long? 2) Is there treatment/support they chose themselves? 3) Do they name it honestly, or hide/minimise? 4) Who pays the cost now (money, sleep, safety)? 5) What will you do if it doesn't change? Tease the last question first. Help-line card. | THREE FAST MOVES |
| 6 | A CALM DECISION | A calm decision | 6–8 | Callback to the café: "Not yet" is a full sentence (callback to Video #1's calm "no"); recovery first, wedding later; comment question; end_screen → Video #1. | FIVE SECONDS |

Verified sources to give the script writer (open each before quoting):
- Cranford, J. A. (2014). DSM-IV alcohol dependence and marital dissolution: NESARC. *J Stud Alcohol Drugs* 75(3). https://pmc.ncbi.nlm.nih.gov/articles/PMC4002864 — lifetime marital dissolution 48.3% (lifetime AUD) vs 30.1% (none); 3-yr incidence 15.5% vs 4.8%; being married to someone with AUD also predicted dissolution.
- Ostermann, Sloan & Taylor (2005). Heavy alcohol use and marital dissolution in the USA. *Soc Sci Med*. https://pubmed.ncbi.nlm.nih.gov/16139939/ — 4,589 couples; *discrepancy* between spouses predicted divorce more than level; couples with one heavy drinker most likely to divorce.
- Homish & Leonard (2007). The drinking partnership and marital satisfaction. https://ncbi.nlm.nih.gov/pmc/articles/PMC2289776/ — discrepant heavy drinking predicts lower satisfaction in first years of marriage.
- Torvik et al. (2013), HUNT study, *Alcohol Clin Exp Res*. https://doi.org/10.1111/acer.12029 — 19,977 Norwegian couples, 15-yr follow-up; heavy drinking raised divorce hazard (men HR 1.39, women 1.41).
- Leonard & Eiden (2007) review, Marital and family processes and alcohol. https://pmc.ncbi.nlm.nih.gov/articles/PMC2667243
- NIDA (2020), Drugs, Brains, and Behavior — Treatment and Recovery. https://nida.nih.gov/publications/drugs-brains-behavior-science-addiction/treatment-recovery — addiction is treatable but not "cured"; relapse rates for substance use disorders 40–60% vs hypertension/asthma 50–70% (McLellan et al., JAMA 284:1689–1695, 2000). Verified 2026-12-09.
- Still to find (Phase 2, non-browser web_search OK): stages of change (Prochaska & DiClemente), codependency/CRAFT approach (Meyers et al.), Al-Anon, SAMHSA helpline.

## 4. Image list needed (new recurring cast; reuse Video #1 cafe style `ill-*.jpg`)

Cast (describe identically in every prompt): **Priya** (South-Asian woman, long dark hair, sage cardigan) — the one
deciding; **Noah** (new; late-20s man, short brown hair, navy jacket) — the partner who is still drinking;
**Ava** (mustard sweater, curly hair), **Sam** (coral hoodie, curly red hair), **Leo** (teal denim, films) — friends.

Illustrations (AI, painterly café style, 1920×1080, left third empty): `ill-ring-box-yes.jpg` (cold open),
`ill-third-drink.jpg` (Noah orders again, friends glance), `ill-friends-notice.jpg`, `ill-priya-manager.jpg`
(Priya paying the bill / hiding his phone calls), `ill-empty-chair.jpg` (Noah missing), `ill-two-hands-promise.jpg`,
`ill-not-yet.jpg` (calm talk, ending), `ill-priya-alone-window.jpg`, `ill-support-group.jpg` (recovery is possible).
Photos (license-free, log in `img/LICENSES.md` like Video #1: Unsplash/Pexels/Wikimedia with author + URL):
engagement ring on table, wedding invitation, half-empty wine glass at night, bar counter, bank statement/bills,
phone with missed calls, calendar, brain-scan/research lab, research paper desk, therapy session (two chairs),
support-group circle, evening walk couple, window rain, sunrise kitchen (hopeful). Reuse from Video #1 where it fits:
`calm-coffee.jpg`, `couple-dinner.jpg`, `rainy-window-cafe.jpg`, `psychology-lab.jpg`, `library-research-archive.jpg`,
`journal-writing-desk.jpg`, `podcast-studio-mic.jpg` (copy into img/ and copy their LICENSES lines).
Final names follow the package: `img/bNNN-slug.jpg` (the ```images block of the package gives exact prompts).

## 5. AI Studio prompt (aistudio.google.com, Gemini, free tier)

Open `khordegir-studio/MASTER-PROMPT.md`, copy everything below its first `---` line, and replace the three fields:

```
TOPIC: Before you marry someone with an active addiction (alcohol or drugs): why love alone does not fix it, what it
quietly does to the partner, and five calm questions to ask before saying yes. Working title: "Before You Marry
Someone With an Addiction, Watch This". Use EXACTLY these chapters (titles as given): 1 THE PROPOSAL · 2 FORCE 1 ·
LOVE ISN'T A TREATMENT · 3 FORCE 2 · WHAT IT DOES TO THE PARTNER · 4 FORCE 3 · THE MISMATCH · 5 FIVE QUESTIONS
BEFORE YES · 6 A CALM DECISION. Hook scene: Priya (sage cardigan) says yes to Noah (navy jacket) at the same café
table as Episode 1 while their friends Ava (mustard sweater), Sam (coral hoodie) and Leo (teal denim) notice Noah's
third drink; the half-second before "yes" is the felt moment; callback at the end: "Not yet" is a full sentence
(callback to Episode 1, "Why a Calm 'No' Makes a Room Freeze"). Use ONLY these real sources and numbers unless you
are certain of another: Cranford 2014 NESARC (lifetime marital dissolution 48.3% with alcohol use disorder vs 30.1%
without; 3-year 15.5% vs 4.8%); Ostermann, Sloan & Taylor 2005 (4,589 US couples; a mismatch in drinking predicted
divorce more than the amount; couples with one heavy drinker most likely to divorce); Homish & Leonard 2007 (discrepant
drinking → lower marital satisfaction in early marriage); Torvik et al. 2013 HUNT study (19,977 Norwegian couples,
15 years; heavy drinking HR 1.39 men, 1.41 women); Prochaska & DiClemente stages of change; NIDA: relapse rates
40–60%, similar to other chronic illnesses. Tone rules: no stigma, never say "never marry an addict", addiction is a
treatable health condition, recovery is real; the topic is ACTIVE, UNTREATED addiction; include one calm help card
(SAMHSA 1-800-662-4357, Al-Anon) and one safety line (if there is violence, safety first). Prefer "someone with an
addiction" on screen. Illustrations: name café-cast images img/bNNN-ill-<slug>.jpg and describe the cast identically.
AUDIENCE & LENGTH: English learners 18–35 (B1–B2), 10–12 minutes, 80–90 beats, simple spoken English.
CHANNEL VOICE: calm, caring, curious, psychology-backed, never preachy; English Convey podcast, host Dariush Khosrowan.
```
Also add to the yaml header after Gemini answers (if missing): `presenter: hidden` and
`podcast: {show: English Convey, host: Dariush Khosrowan}`, `copy: [mp4, png, prompter]`, `sources:` list.

## 6. Continue-from-here checklist (one step per commit, push the branch after each; never push to master)

- [x] Branch + scaffold (`khordegir new english-convey-video2 --from package.md`, placeholder) + plan + thumbnail layout drafts
- [ ] 1. Script/package: paste §5 into AI Studio → save whole answer as `package.md` →
      `cd khordegir-studio && python3 -m khordegir new english-convey-video2 --from videos/english-convey-video2/package.md --force`
- [ ] 2. Fact check every `source` against §3 links; fix numbers; add `sources:` to video.yaml header.
- [ ] 3. Lint: `python3 -m khordegir lint videos/english-convey-video2` → if errors: `python3 -m khordegir prompt --repair videos/english-convey-video2`, paste into the same Gemini chat, re-ingest. Repeat until 0 errors (max 2 loops, then fix by hand).
- [ ] 4. Images: generate illustrations from `image-prompts.txt` (Gemini/Imagen) + license-free photos → save into `drop/` under expected names → `python3 -m khordegir images videos/english-convey-video2` (fits to 1920×1080). Write `img/LICENSES.md` (source, author, license, URL per file; AI images: "AI-generated, Gemini/Imagen, <date>").
- [ ] 5. Stills review: `python3 -m khordegir stills videos/english-convey-video2` (contact sheet + slides PDF → exports/); fix text overlaps/faces under captions.
- [ ] 6. Thumbnails: generate new background art (prompt in §2 or the package's ```thumbnail block), re-run `thumbnails/make_drafts.py` with it, export 1280×720 A/B/C → `thumbnails/final-*.jpg`; pick A for launch, test B/C with YouTube "Test & compare".
- [ ] 7. Record: `python3 -m khordegir live videos/english-convey-video2` (studio + prompter), podcast voice on if wanted.
- [ ] 8. Exports: Export → Finish last take → MP4; `python3 -m khordegir reel --cues-only` (cues/edit list); slides PDF into `exports/`.
- [ ] 9. Golden snapshot: `python3 -m khordegir golden videos/english-convey-video2` once final (golden/ like Video #1).
- [ ] 10. Publish kit: description/tags/pinned comment/Shorts from the package (§7–11) → `docs/PUBLISH.md`.
- [ ] 11. Open PR from `video/english-convey-video2` (do not merge without the user).
