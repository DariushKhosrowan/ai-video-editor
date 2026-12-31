# Inside the Scroll: One Day in Song Dynasty Kaifeng — package (Mazda Media · A Day in the Ancient World, Ep 8)

Status 2026-12-28: script fact-checked (`FACT-AUDIT.md`, F1–F19), **28 beats / 1,526 words, est. 14:11** at 110 wpm incl. pauses,
5 chapters, 79 shots over 37 real pictures (0 AI), `lint` and `lint --fit` 0 errors / 0 warnings, 28 stills with 0 QA flags
(`preview/contact-sheet.jpg`). **Next: the owner records the narration in his own voice** (the prompter is in `prompter/`), then
`khordegir finish` with the Sleep Stories bed, and publish.

## Titles (story part ≤ 60 characters; the channel suffix " | Calm History for Bedtime" is added)
1. **Inside the Scroll: One Day in Song Dynasty Kaifeng** (50) ← pick
2. What Was a Day Like in Kaifeng, 900 Years Ago? (46)
3. 814 People on One Scroll: A Day in Song Kaifeng (47)
4. The City That Worked Through the Night: Song Kaifeng (52)

## Thumbnails (1280×720, ≤ 4 words, real picture, no AI)
- **A · ABOUT TO CRASH** (recommended, = `thumbnail.jpg`): the boat with its mast up at the Rainbow Bridge, from the scroll: the cold open's moment. Composition: scene.
- B · 814 PEOPLE: the crowded street from the scroll.
- C · STILL STANDING: the Iron Pagoda (1049).

## Hook and authenticity
- Hook (first 3 s, vivid moment): "A boat is about to hit a bridge. Its mast is still standing, the crew are shouting, and a man high on the bridge is lowering a rope to them." Sign-on in beat 2 (about 0:34): "I'm Dariush, and this is Mazda Media."
- `authenticity.opening: vivid-moment` (Ep 7 *source-quote*, Ep 6 *startling-fact*). Title pattern (colon title) and thumbnail composition (scene) differ from the previous episodes (question title / object / landscape). Chapter structure: a dawn-to-night day in five chapters (previous series episodes were rewinds or single-traveller walks).
- Host reflections (beats 9, 12, 26): "the most modern detail in the book", "I like that he left it open", "I find that reassuring… I think those are not the details a man invents". Each is labelled as opinion; no modern politics, no invented personal experience.
- Angle: Three witnesses read one lost city: a painter who drew it (the scroll), a refugee who remembered it (Meng Yuanlao, who sometimes remembered wrongly) and the archaeologists who dug eight to eleven metres down and found the bridge and stone reliefs he described. The day is told hour by hour from the dawn market to the night market, and the episode asks what a memory, a picture and a spade each preserve.

## Authenticity checklist (channel.yaml authenticity.checklist), item by item
1. Strong first-sentence hook, calm: yes (vivid moment, beat 1).
2. First-name sign-on within ~30–45 s, no surname: yes (beat 2, ~0:34).
3. At least one reflection apart from the facts: yes, three.
4. Active voice to the viewer: yes ("come with me", "look at who fills the road").
5. Unique angle + a primary-source / lesser-known detail: yes (Meng's Chinese text; the Zhouqiao relief; Meng's mistakes), FACT-AUDIT.md.
6. Hook type differs from the previous episode: yes (vivid-moment).
7. Title pattern and thumbnail composition differ: yes.
8. Recorded in the host's own voice: pending the recording; no TTS on the published cut (this package is not marked draft).
9. Image reuse (≤ 2 episodes per picture, ≤ 3 per clip), no generic stock: the scroll, Huizong, Su Song and Kaifeng artefacts are new to the channel; no clips are used. `lint` shows no reuse warnings.
10. `khordegir lint` has no authenticity warnings: 0/0. One conscious choice: the clock-tower diagram (img/clock.jpg, 908 px wide source) is flagged "low resolution" in the licence list; it is shown briefly on a blurred card and cannot look softer than a printed diagram.
11. ORIGINALITY-AUDIT.md: complete.
12. No competitor script, hook, chapter order, visual sequence or thumbnail used: none consulted.
13. Own question, synthesis and progression; not interchangeable with recent episodes: yes (see the audit §4).
14. Recurring grammar is framing only: yes.
15. Reconstructions not presented as evidence: the single museum model shot (beat 11) is a labelled modern model; Southern Song paintings are period atmosphere, dated in the licence list.
16. No claim that the checklist guarantees monetisation: none made.

## Chapters (estimated times)
0:00 The scroll
2:47 Before dawn
4:56 The Rainbow Bridge
6:45 Tea, smoke and stories
9:12 The third watch

## Shorts (test, 3)
- beats [1, 2] (40s): A 900-year-old painting froze this boat before it hit the bridge — "ABOUT TO CRASH"
- beats [21, 22] (45s): How a Song-dynasty city guarded itself against fire at night — "NIGHT WATCH"
- beats [24, 25] (45s): The bridge from a famous painting has been dug up — "BURIED 8 METRES DOWN"

## Files
`process/beats.py` narration · `process/visuals.py` camera · `process/pics.py` → `generate.yaml` pictures · `process/gen_en.py` →
`video.yaml`, `script.md`, `metadata.json`, `prompter/` · `FACT-AUDIT.md` · `ORIGINALITY-AUDIT.md` · `img/LICENSES.md` · `thumbnails/make_thumbs.py`.
Engine note: `khordegir generate` now cuts a **box crop from the original Commons file**, not the 3,840 px rendition (box crops are written in original pixels), so details of large scrolls stay sharp; test in `tests/test_generate_grade.py`.
