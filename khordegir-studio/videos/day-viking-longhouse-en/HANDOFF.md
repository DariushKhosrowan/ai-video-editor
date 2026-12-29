# HANDOFF — day-viking-longhouse-en (package complete 2026-12-24; only picking the hook and the recording are left)

Series: **A Day in the Ancient World | Calm History**, Episode 4 (plan and episode list: `playlists/a-day-in-the-ancient-world.md`).

## Done
- Narration: `process/beats.py` — **33 beats, 1,483 words, est. 14:19** at 110 wpm incl. pauses. Never mentions sleep.
  Chapters: A man from the far north (0:00) · The day that never dawns (2:27) · Fire, food and the loom (4:55) · The stranger at the door (7:44) ·
  Words that never die (10:27).
- **Story craft (owner direction 2026-12-24: hooks and scripts like the history videos that broke out), kept inside the calm voice:**
  - Cold open (b1, ≈35 s) on one true, named moment: **Ohthere before King Alfred, c. 890: "further north than any other Norseman", 600
    reindeer but 20 cattle, 20 sheep, 20 pigs**; the burning question lands at ≈ 25 s: "What was a man from the edge of the world doing at an
    English king's table?"; how we know (b2): the king's scholars wrote it down, two copies survive.
  - Payoff promise (b2): winter with almost no sun, what they ate, what they owed a stranger, what Ohthere carried to the king, why six reindeer were special.
  - **Open loops, all paid off**: the decoy reindeer (b2 → b5) · what do you owe a stranger? (b18 → b19–b22) · how did the poems survive?
    (b24–b25 → b26) · why did he come? (b1 → b28–b30: honestly unknown; what he brought: walrus ivory).
  - Named people with stakes: Ohthere, King Alfred, the Sami who paid him, the bishop Brynjólfur (unnamed on air), Ibn Fadlan.
  - Escalation: the dark → the house → food and work → the knock at the door → the poem → the near-loss of the poems → Ohthere's voyage and the
    ivory in the king's hands (climax) → the light returning.
  - Surprising verified numbers: 600/20/20/20, polar night ~1 Dec–10 Jan, 83 m hall, vats over a metre across, Hekla 1104, 45 vellum leaves,
    1662 and 21 April 1971, 3+3+4+5 days of sailing, 1,100 years.
  - Gentle question or reveal every 60–90 s (b2, b5, b6, b9, b11, b13, b14, b16, b18, b21, b23, b24, b25, b28, b30).
  - Resonant last line (b32): the Hávamál's "Cattle die, and kinsmen die… But a noble name will never die" turned onto Ohthere's name; tease of Ep 5 Edo (b33).
  - **Calm-rule tension, noted honestly:** questions asked softly and always answered within the episode; no hype words, no raids, no gore. For the strict
    calm form, delete b2's last sentence and b24's "And we nearly lost them." — nothing else depends on them.
- `FACT-AUDIT.md`: F1–F14 (Ohthere via the Wikipedia article quoting Thorpe 1900; Hávamál in Bellows read in full; Borg, Stöng, natmus, Hurstwic, Swedish
  History Museum, polar night, Yule, Codex Regius, Ibn Fadlan). **Softened**: Ohthere's home ("historians think… near Tromsø"), Stöng's burial ("is believed"),
  oral transmission ("most likely"), Yule from a saga "written down centuries later", why Ohthere came ("nobody knows"). Corrected in review: Stöng vats "over 1.4 m"
  → "more than a metre across". Left out: the sixty-whales claim, Ibn Fadlan's funeral and hygiene passages.
- Pictures: **28 real Wikimedia Commons pictures (no AI)**: the real Cotton Tiberius B i page with Ohthere's account (11th-c. copy), Thorpe's edition, the Codex
  Regius, Collingwood's 1908 "Stranger at the Door", the 13th-c. Ibn Fadlan manuscript, Alfred's penny, Tromsø polar twilight, J. C. Dahl (1824/25), Sami photos
  c. 1890–1920, Borg/Lofotr, Þjóðveldisbærinn (Stöng), Hedeby loom, Birka game pieces, Gotland picture stones; 2 clips (candle, hearth). Reconstructions are labelled
  as such in `img/LICENSES.md` and the description. No nudity, no violence.
- Camera: `process/visuals.py` (2–3 shots per beat; `P()` picks `img/hd/` automatically when it exists; snow/hearth ambience). `video.yaml` with complete
  **`youtube:` block** (title, 4 alternates, A/B, thumbnail, hook_15s, description, tags, playlist position 4, publish_at, chapters, pinned comment, 2 Shorts);
  **lint 0 errors, 0 warnings**; `youtube.validate_block`: 0 errors (title-suffix warnings only, a series decision).
- `PLAN.md`: publish slot **Mon 18 Jan 2027 20:00 UTC**. `thumbnail.jpg` = A ("Viking winter · Fire for frozen knees"), B = "The far north · 600 reindeer" (Pillow fallback).
- Playlist episode status: `scripted` (yaml + plan md).

## Hook options — pick one before recording
**Hook 1 is in the deck now** (b1 + b2). Options 2–4 replace **beats 1 and 2 together** in `process/beats.py`, then `python3 process/gen_en.py` and the lint.
All facts are in FACT-AUDIT (F1–F3, F11, F14).

**1 · The reindeer (in the deck) — a named man, a funny, true inventory.**
> b1: Around the year 890, a Norwegian named Ohthere stood before Alfred, king of the English, and told him where he lived. [pause 1s] Further north than any other Norseman, he said. [pause 1s] He owned six hundred tame reindeer, but only twenty cattle, twenty sheep and twenty pigs. What was a man from the edge of the world doing at an English king's table?
> b2: We know his words because the king's scholars wrote them down, in Old English, and two copies of that book survive. [pause 1s] By the end of tonight, you'll know how his people lived through a winter with almost no sun, what they ate, what they owed a stranger at the door, and what Ohthere carried all that way to show the king. And why six of those reindeer were special.

**2 · The knock at the door (Fall of Civilizations: open on the poem, in the dark).**
> b1: It is midwinter in the far north. The sun has not risen for weeks. Someone knocks at the door of a longhouse, half frozen. [pause 1s] A thousand years ago, a Norse poem told you exactly what to do. Fire he needs, who with frozen knees has come from the cold without. [pause 1s] How do we know the poem? Because one book of it survived.
> b2: And how do we know who lived up there? Because around 890, a Norwegian named Ohthere told the king of the English that he lived further north than anyone, with six hundred reindeer and twenty pigs. [pause 1s] By the end of tonight, you'll know how his people lived through a winter with almost no sun, what they ate, what they owed a stranger, and what Ohthere carried all that way to show the king.

**3 · The number (Kurzgesagt).**
> b1: Forty days. That is roughly how long, around midwinter, the sun stays below the horizon near Tromsø, in the north of Norway. [pause 1s] A thousand years ago, a man named Ohthere lived up there, further north, he said, than any other Norseman. [pause 1s] How did anyone live through that? And how do we know he was there at all?
> b2: Because around 890, he told the king of the English all about it, and the king's scholars wrote it down. Six hundred reindeer. Twenty pigs. [pause 1s] By the end of tonight, you'll know how his people lived through the dark, what they ate, what they owed a stranger at the door, and what Ohthere carried all that way to show the king.
> (Note: "about the first of December to the tenth of January" = ~40 days, F3.)

**4 · Second person ("a day in the life").**
> b1: Imagine it is midwinter, around the year 900. You live in a longhouse on the coast of northern Norway. It is noon, and it is dark. [pause 1s] The cattle breathe at the far end of the hall. The long fire is the only light. And someone is knocking at the door. [pause 1s] How could we possibly know what that day was like? Because one man from this coast told a king.
> b2: His name was Ohthere. Around 890 he told Alfred, king of the English, that he lived further north than any other Norseman, with six hundred reindeer and twenty pigs, and the king's scholars wrote it down. [pause 1s] By the end of tonight, you'll know how his people lived through the dark, what they ate, what they owed a stranger at the door, and what Ohthere carried all that way to show the king.

My pick: **1** (thumbnail B and alternate title 1 promise exactly it); **2** with thumbnail A and the main title if the owner wants the mood-first open.

## Not done
- `preview/` stills contact sheet (`python3 -m khordegir stills videos/day-viking-longhouse-en`) — needs Chromium (not available in this sandbox). Thumbnails used the Pillow fallback.

## Left (owner)
1. Pick the hook, record (`RECORDING-CHECKLIST.md`), finish with the music command in PLAN §6.
2. Re-time the chapter stamps from the real take; upload and schedule.

## Rebuild notes
- Commons search was down ("too busy"); pictures found via Wikipedia article image lists and Commons categories (Lofotr Vikingmuseum). Many Viking
  Age object photos on Commons are small (< 2,400 px), so `visuals.py` uses `img/` for them with modest moves; `P()` switches to `img/hd/` automatically.

## Next episode
Ep 5 `day-edo-en` — see the series plan §6; same pipeline (copy `process/` from this folder).
