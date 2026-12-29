# HANDOFF — day-deir-el-medina-en (package complete 2026-12-24; only picking the hook and the recording are left)

Series: **A Day in the Ancient World | Calm History**, Episode 2 (plan and episode list: `playlists/a-day-in-the-ancient-world.md`).

## Done
- Narration: `process/beats.py` — **32 beats, 1,500 words, est. 14:44** at 110 wpm incl. pauses. Never mentions sleep.
  Chapters: The day Seba stayed home (0:00) · Over the hill to the king's tomb (2:26) · The scribe and his papers (5:31) ·
  Paid in bread and beer (9:19) · We are hungry (11:06).
- **Story craft (owner direction 2026-12-24: hooks and scripts like the history videos that broke out — Johnny Harris, Fall of
  Civilizations, Kurzgesagt, OverSimplified, Vox, "a day in the life").** Kept inside the calm voice of PRINCIPLES.md:
  - Cold open (b1, ≈30 s) on one true, named moment: **Seba, "the scorpion stung him"** (BM EA 5634); the burning question
    "How can we possibly know that?" lands at ≈12 s; the reveal: it is written in red ink on limestone, and the stone survives.
  - Payoff promise (b2): "By the end of tonight, you'll know how they worked in the dark, what they were paid, what they feared,
    and why, a century later, their village did something no workers had done before, as far as we know. They put down their tools."
  - **Open loops, every one paid off** (listed in the `beats.py` docstring): why keep such a list? (b1/b5 → b13–b15) · why did they
    put down their tools? (b2 → b24–b29) · "Hold on to that name" (b13 → Kenherkhepeshef, b14–b19) · what happens when the pay
    doesn't come? (b24 → b25–b29).
  - Named people with stakes: Seba, Pennub, Paherypedjet, Neferabu, **Kenherkhepeshef** (our guide: messy handwriting, accused of
    using the king's men, owner of a dream book), Sennedjem and Iineferti, the scribe Amennakht, the vizier To (unnamed on air).
  - Escalation: daily life → the scribe's world → the wage → the strain under Ramesses III → **the earliest recorded strike** as the
    climax, told in the strikers' own words ("We are hungry"; "no clothing, no ointment, no fish, no vegetables") and the vizier's
    reply ("there is nothing in the granaries, but I shall give you what I have found").
  - Concrete numbers and sensory detail: 3,200 years, 40 names, red and black ink, a stone the size of a serving tray, ~70 houses,
    a 10-day week, two 4-hour shifts, counted linen wicks and salt, ~400 litres of grain a month, 5,000 ostraca in one pit,
    18 days late, an 11-year court case.
  - A gentle question or reveal every 60–90 s (b5, b7, b10, b13, b15, b17, b20, b21, b24, b26, b28, b29).
  - Resonant last line (b31): "Kings built these tombs to be remembered forever. It is the workers who are still talking." +
    one-sentence tease of Ep 3 Persepolis (b32).
  - **Calm-rule tension, noted honestly:** PRINCIPLES.md forbids hype, cliffhangers and *unanswered* open loops; the loops here are
    asked softly and always answered within the episode, there are no hype words, no shock and no gore (the Strike Papyrus's
    tomb-robbery oath and accusations are left out). If the owner wants the strict calm form, delete b2's promise sentence and
    "Hold on to that name." — nothing else depends on them.
- `FACT-AUDIT.md`: F1–F16; every regnal year / museum number checked against the source pages (EA 5634 = year 40 of Ramesses II,
  c. 1250 BC; EA 10683 = P. Chester Beatty III, c. 1220 BC; Turin Cat. 1880 = year 29 of Ramesses III, c. 1157 BC). Softened:
  "one of the oldest dream books"; "the earliest strike we know of"; no month name for the strike (sources disagree);
  Kenherkhepeshef is **not** said to have written Seba's register (it is anonymous).
- Pictures: **29 real Wikimedia Commons pictures (no AI)**, graded by `process/images.py` (cached originals in
  `~/.cache/khordegir-commons`, `img/hd/` for traverses and push-ins), 2 PD/CC0 clips (candle, hearth) copied from Ep 6;
  `img/LICENSES.md` + `img/licences.json` with dates and origins. No nudity, no violence.
- **Stand-ins (important):** EA 5634, EA 10683 and the Strike Papyrus have no freely licensed photo (BM images are CC BY-NC-SA; the
  papyrus is not on Commons). The deck shows real documents of the same kind from the same village (Turin S 9619 absence ostracon,
  Ashmolean absence and ration ostraca, Papyrus Kiseleff 2 of c. 1160–1150 BC); the narration never says "this is the stone"; no
  circles or callouts (#22). The description says so in one line.
- Camera: `process/visuals.py` (calm cinema, 2–4 shots per beat, no repeated move, gentle rotating transitions, chapter cards).
  `video.yaml` (incl. a complete **`youtube:` block**: title, 4 alternates, A/B, thumbnail, hook_15s, description with chapters +
  sources + credits + music, tags, playlist + position, publish_at, chapters, pinned comment, 2 Shorts) / `script.md` / `prompter/` by
  `process/gen_en.py`; **lint 0 errors, 0 warnings** (`khordegir lint` rewrites `script.md` in the studio format, as for Eps 1 and 6).
  `youtube.validate_block`: 0 errors; warnings only for the series title suffix (series decision: "| Calm History", no "for Bedtime").
- `PLAN.md`: title + 4 alternatives, 2 thumbnails, description, tags, pinned comment, music, publish slot **Mon 28 Dec 2026 20:00 UTC**
  (series order; a dry-run picks the next free slot if it has passed), Shorts.
- `thumbnail.jpg` = thumbnails/thumb-A ("The scorpion · stung him"), B = "We are · hungry" (Pillow fallback; Chromium unavailable).
- Playlist episode status: `scripted` (yaml + plan md).

## Hook options — pick one before recording
**Hook 1 is in the deck now** (b1 + b2 as built). Options 2–4 replace **beats 1 and 2 together** in `process/beats.py` (same length
within a few seconds), then run `python3 process/gen_en.py` and the lint. All facts are already in FACT-AUDIT (F1, F4, F10).

**1 · The excuse (in the deck) — a named worker, a tiny mystery.**
> b1: More than three thousand two hundred years ago, a man named Seba missed a day of work, and we know exactly why. [pause 1s] The scorpion stung him. [pause 1s] How can we possibly know that? Because someone wrote it down, in red ink, on a flake of limestone. And that stone still exists.
> b2: On the same stone are forty names, and almost a year of excuses. Ill. Bad eyes. Brewing beer. [pause 1s] These men carved and painted the tombs of the pharaohs. [pause 1s] By the end of tonight, you'll know how they worked in the dark, what they were paid, what they feared, and why, a century later, their village did something no workers had done before, as far as we know. They put down their tools.

**2 · The strike first (Johnny Harris / Vox: open on the climax, then rewind).**
> b1: More than three thousand years ago, a crew of men walked past five guard-posts in the Egyptian desert, sat down behind a temple, and would not go back to work. [pause 1s] A scribe wrote down what they said. We are hungry. [pause 1s] How can we know their words? Because his papyrus still exists.
> b2: These men carved and painted the tombs of the pharaohs. And a stone from their village lists their days off: Ill. Bad eyes. Brewing beer. The scorpion stung him, it says, beside a man named Seba. [pause 1s] By the end of tonight, you'll know how they worked in the dark, what they were paid, what they feared, and why, one day in year twenty-nine of Ramesses the Third, they put down their tools.

**3 · The number (Kurzgesagt: one surprising figure, then the human behind it).**
> b1: Thirty-two. On a normal day, that's how many lamps a scribe handed out to the men cutting a pharaoh's tomb: eight for each side of the crew, morning and afternoon. [pause 1s] He counted the wicks. He counted the grain. And he counted the days the men stayed home, and why. [pause 1s] The scorpion stung him, he wrote, beside a man named Seba.
> b2: How do we know? Because the lists were written on flakes of limestone, and they survived. Ill. Bad eyes. Brewing beer. [pause 1s] By the end of tonight, you'll know how these men worked in the dark, what they were paid, what they feared, and why, a century later, their village did something no workers had done before, as far as we know. They put down their tools.
> (Note: "thirty-two" is the most common figure in the lamp accounts per Černý, F4; it varied by period — hence "on a normal day".)

**4 · Second person (top "a day in the life" videos: put the viewer in the sandals).**
> b1: Imagine it is around 1250 BC. You live in a walled village in the Egyptian desert, and you cut tombs for a living. Today, you stay home to brew beer for the festival. [pause 1s] Your neighbour Seba stays home too. The scorpion stung him. [pause 1s] How could anyone know that, three thousand years later? Because a scribe wrote it down, in red ink, on stone.
> b2: That stone still exists, with forty names and almost a year of excuses. [pause 1s] These men carved and painted the tombs of the pharaohs. By the end of tonight, you'll know how they worked in the dark, what they were paid, what they feared, and why, a century later, their village did something no workers had done before, as far as we know. They put down their tools.
> (Note: "you" and "your neighbour" are framing; the entries for brewing and Seba's scorpion are real, F1/F9.)

My pick: **1** (the thumbnail and title A promise exactly this moment); **2** if the owner wants the strongest pull for the first 30 s
(pair it with alternate title 1 and thumbnail B).

## Not done
- `preview/` stills contact sheet (`python3 -m khordegir stills videos/day-deir-el-medina-en`) — needs Chromium (not available in
  this sandbox; same as Eps 1 and 6). Thumbnails used the Pillow fallback.

## Left (owner)
1. Pick the hook (above), record the narration (`RECORDING-CHECKLIST.md`), finish with the music command in PLAN §6.
2. Re-time the chapter stamps from the real take (`youtube.chapters` + PLAN §3); upload and schedule.

## Rebuild notes
- `process/images.py` uses the channel grade reference `videos/medieval-christmas-en/img/wm-bodley-feast.jpg` (as Eps 1 and 6). It
  needs `numpy` and Pillow; `thumbnails/make_thumbs.py`'s Pillow fallback needs `fonttools` + `brotli` (for the woff2 fonts).
- Commons search (CirrusSearch) was "too busy" during the build; the pictures were found through category listings instead. Go slowly.

## Next episode
Ep 3 `day-persepolis-en` (Persia) — see the series plan §6 (consider holding for Nowruz); same pipeline (copy `process/` from this folder).
