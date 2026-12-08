# Reproducible videos — style kit `viral-v1`

A new video is **only data**: one `video.yaml` (+ its images). Every animation, transition, camera move, sound
cue and layout comes from the frozen style kit `viral-v1`; nothing is animated by hand per video.

| What | Where |
|---|---|
| The preset (defaults, allowed components, devices, rules, **version lock**) | `khordegir/styles/viral-v1/style.json` |
| Machine-readable component catalog (params, types, defaults, limits, sounds, transitions) — generated | `khordegir/styles/viral-v1/catalog.json` |
| JSON Schema for `video.yaml` — generated | `khordegir/styles/viral-v1/video.schema.json` |
| Few-shot beats quoted in the prompt (from the English Convey deck) | `khordegir/styles/viral-v1/examples.yaml` |
| Master prompt for Gemini / AI Studio — generated, never hand-edited | `MASTER-PROMPT.md` (+ Creator Quest's *Copy* button) |
| Golden deck (rebuilt from yaml alone in the tests) | `videos/english-convey-video1/` + `golden/` |

## New video in 5 steps

```bash
cd khordegir-studio
# 1. prompt: copy MASTER-PROMPT.md (or Creator Quest → Copy master prompt) into https://aistudio.google.com,
#    fill TOPIC / AUDIENCE / VOICE, save Gemini's whole answer as package.md
python3 -m khordegir prompt                       # regenerates MASTER-PROMPT.md + quest.html from the catalog
# 2. new: create the project (video.yaml, image-prompts.txt, thumbnail prompt)
python3 -m khordegir new my-video --from package.md
# 3. images: generate each prompt in videos/my-video/image-prompts.txt, save under the exact name in drop/
python3 -m khordegir images videos/my-video        # validates + crops to 1920x1080 into img/
# 4. lint + review (fix loop: paste the repair prompt back into the same Gemini chat)
python3 -m khordegir lint videos/my-video
python3 -m khordegir prompt --repair videos/my-video
python3 -m khordegir stills videos/my-video        # contact-sheet.png + slides.pdf
# 5. record / render
python3 -m khordegir live videos/my-video          # OBS stage + teleprompter, one keypress per beat
python3 -m khordegir reel videos/my-video --from 1 --to 12   # or render the continuous edit
python3 -m khordegir golden videos/my-video --update         # snapshot = proof it rebuilds identically
```

## The kit

`style: viral-v1` sets: `edit_style: cinematic`, `presenter: hidden`, 16:9, film grain, no burned captions,
progress chip. Components (core): `viral_podcast`, `montage`, `kinetic_text`, `hook_title`, `title_card`,
**`chapter_map`** (roadmap board: `overview` in the intro, `enter` at every chapter start — zoom out, tick
finished chapters, fly into the next card which becomes the title card — `complete` at the end with a `next`
ghost node), `big_number`, `number_morph`, `evidence_doc`, `evidence_split`, `group_chat`, `asch_lines`,
`zoom_to_detail` (circle/box + arrow callout), `bad_vs_good` (scribble + ✗ stamp → ✓), `checklist_reveal` /
`recap_stack`, `quote_highlight` (marker on spoken words), `end_screen`. Any beat: `cine_slam`, `cine_tease`
(+ `cine_tease_pos`), `cine_freeze` ("but wait" record-scratch freeze-frame), `cine_subscribe` (one reminder
chip), `cine_transition`, `cine_camera`, `shot` + `continues`, `sfx`. Extra (legacy-compatible) components are
listed in `catalog.json` with `"tier": "extra"`.

Timing is always the narration: every `*_at` / `word` field names a word of that beat's `say`; the engine
schedules it at that word (≈150 wpm clock), so text never has to be timed by hand.

## Version lock

`python3 -m khordegir catalog --check` compares sha256 of the engine files and every component template with the
lock recorded at freeze time (`style.json → lock`). The test suite runs it. If you change the engine:
keep `viral-v1` files untouched and create `styles/viral-v2/` (then `catalog --freeze --style viral-v2`).
Randomness: none at render time — camera moves, grain and transition choice are seeded per beat
(`<project>:<seed>:<beat>`), so the same yaml gives the same frames.

## Golden test

`tests/test_style_kit.py` rebuilds `videos/english-convey-video1` from its `video.yaml` and compares with
`golden/`: `steps.json` byte-exact, the edit list (transition + camera of beats 1–12) and the cue sheet exact,
and 8 settled frames as 64×36 greyscale thumbnails (mean abs diff ≤ 8/255). The browser part runs when headless
Chromium is available (`KHORDEGIR_SKIP_BROWSER=1` to skip).
