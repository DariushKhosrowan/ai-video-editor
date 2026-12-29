# HANDOFF — day-persepolis-en (package complete 2026-12-24; only picking the hook and the recording are left)

Series: **A Day in the Ancient World | Calm History**, Episode 3 (plan and episode list: `playlists/a-day-in-the-ancient-world.md`).

## Done
- Narration: `process/beats.py` — **32 beats, 1,507 words, est. 14:36** at 110 wpm incl. pauses. Never mentions sleep.
  Chapters: Twenty-three mothers (0:00) · The terrace at first light (2:53) · The man with the seal (5:41) · On the king's road (8:15) ·
  The women of the tablets (10:20).
- **Story craft (owner direction 2026-12-24: hooks and scripts like the history videos that broke out — Johnny Harris, Fall of
  Civilizations, Kurzgesagt, OverSimplified, top "a day in the life" videos), kept inside the calm voice of PRINCIPLES.md:**
  - Cold open (b1, ≈38 s) on one true moment from one tablet: **23 Ionian mothers at Persepolis, given extra grain after giving birth
    (PF 1224)**; the burning question "How can we possibly know that?" lands at ≈ 15 s; reveal: a clerk pressed it into clay, and it survives.
  - Payoff promise (b2): what everyone was paid, who signed for it, why a clerk would record a birth, and "we'll come back to that difference".
  - **Open loops, all paid off** (listed in the `beats.py` docstring): the boy/girl difference (b2 → b26–b28) · "Hold on to that name,
    Irdabama" (b9 → b24) · "who decided all of this?" (b12 → Parnakka, b13–b17) · "who were the women of the tablets?" (b23 → b24–b28).
  - Named people with stakes: the Ionian mothers (unnamed in the tablet), **Irdabama**, **Parnakka** (the director, his salary, his new seal),
    the scribe Shakshabanush, **Abbatema** and his guide **Ishbaramishtima** (from India), Bakabadush and 547 Egyptian workers, Zisandush and
    a woman travelling to Kandahar, **Irtashduna/Artystone**, Herzfeld, Hallock, Brosius.
  - Escalation: one ration → the monthly pay list → the man who signs for everything → the roads of the empire → the royal women →
    the meaning of the birth payments (climax) → the revolt in Ionia at about the same time → the fire that may have saved the archive.
  - Surprising verified numbers: 2,353 boxes, 509–493 BC, 30 quarts a month, 50 quarts + 30 of wine + a third of a sheep for a woman
    supervisor, 180 quarts of flour and two sheep a day for Parnakka, 300 "boys", 547 Egyptian workers, 480 workers, 200 marris of wine.
  - A gentle question or reveal every 60–90 s (b4, b6, b8, b10, b12, b15, b16, b18, b20, b21, b23, b24, b26, b28, b29, b30).
  - Resonant last line (b31): "Kings carved their names in stone, in three languages… But it is the clay that remembers the rest…" +
    one-sentence tease of Ep 4 (the Viking longhouse and the Hávamál's guest from the cold) (b32).
  - **Calm-rule tension, noted honestly:** PRINCIPLES.md forbids hype, cliffhangers and *unanswered* open loops; the loops here are asked
    softly and answered within the episode, no hype words, no shock, no gore (the burning is one sentence). For the strict calm form,
    delete b2's last sentence and "Hold on to that name, Irdabama." — nothing else depends on them.
- `FACT-AUDIT.md`: F1–F17; every tablet read in Hallock's translation (OIP 92 full text opened). **Softened**: "perhaps as a reward"
  (extra day's ration), "usually, it seems, two sheep a day", "a sign, Brosius argues", Ionian revolt "at about that time", the fire "may
  have / probably helped", Nowruz said to be a theory. Hallock's intro says "2 quarts / 1 quart" for PF 1224 but the translation says 2 BAR /
  1 BAR — the translation is followed ("about twenty quarts"). Not used: Parnakka as Darius's uncle (unverified here), the US lawsuit.
- Pictures: **35 real Wikimedia Commons pictures (no AI)**, graded by `process/images.py` (cached originals in `~/.cache/khordegir-commons`,
  `img/hd/` for traverses and push-ins): Persepolis tablets, Luigi Pesce's 1840s–50s photographs (MET CC0 / BnF), Annemarie Schwarzenbach's
  1933–34 photo (the year of the find), Flandin (1840), Pasini (1856), Chipiez reconstruction, Diego Delso and other modern site photos;
  2 PD/CC0 clips (candle, hearth) copied from Ep 2; `img/LICENSES.md` + `img/licences.json`. No nudity, no violence in focus.
- **Stand-ins (important):** none of the tablets quoted has a freely licensed photo; the deck shows real Persepolis / Achaemenid Elamite
  tablets of the same kind (Persepolis Museum, OI tray, MARQ/National Museum of Iran). The narration never says "this is the tablet"; no circles
  or callouts (#22). The description says so in one line.
- Camera: `process/visuals.py` (2–3 shots per beat, no repeated move, gentle rotating transitions, chapter cards). `video.yaml` (complete
  **`youtube:` block**: title, 4 alternates, A/B, thumbnail, hook_15s, description with chapters + sources + credits + music, tags, playlist +
  position 3, publish_at, chapters, pinned comment, 2 Shorts) / `script.md` / `prompter/` by `process/gen_en.py`; **lint 0 errors, 0 warnings**; `youtube.validate_block`: 0 errors (warnings only for the series title suffix, a series decision).
- `PLAN.md`: title + 4 alternatives, 2 thumbnails, description, tags, pinned comment, music, publish slot **Mon 11 Jan 2027 20:00 UTC**
  (weekly series slot after Ep 2 and Ep 6; Nowruz 20 Mar 2027 noted as an option), Shorts.
- `thumbnail.jpg` = thumbnails/thumb-A ("Persepolis · Twenty-three mothers"), B = "Persepolis · Paid in grain" (Pillow fallback; Chromium unavailable).
- Playlist episode status: `scripted` (yaml + plan md).

## Hook options — pick one before recording
**Hook 1 is in the deck now** (b1 + b2 as built). Options 2–4 replace **beats 1 and 2 together** in `process/beats.py` (same length within a
few seconds), then run `python3 process/gen_en.py` and the lint. All facts are already in FACT-AUDIT (F1, F7, F8, F11, F12).

**1 · The mothers (in the deck) — one tablet, one human moment.**
> b1: About two thousand five hundred years ago, in the last month of the year, twenty-three women at Persepolis had just given birth. [pause 1s] They were from Ionia, in the far west of the empire, and a clerk gave each of them an extra ration of grain. [pause 1s] How can we possibly know that? Because he pressed it into a tablet of clay. And that tablet still exists.
> b2: Nine had sons, and each was given about twenty quarts of grain. Fourteen had daughters, and each was given half as much. [pause 1s] By the end of tonight, you'll know what everyone around them was paid, who signed for it, and why a clerk would write down a birth at all. And we'll come back to that difference.

**2 · The lost seal (Johnny Harris: a tiny, oddly modern problem at the top of an empire).**
> b1: About two thousand five hundred years ago, one of the most powerful men in the Persian Empire had to send out a note. [pause 1s] The seal that formerly was mine has been replaced, he wrote. Now this seal, applied to this tablet, is mine. [pause 1s] His name was Parnakka. How can we know his words? Because the tablet still exists.
> b2: It is one of tens of thousands, found bricked up in a wall at Persepolis: the pay slips of an empire. Grain for workers, wine for priests, flour for travellers from India, and extra grain for new mothers. [pause 1s] By the end of tonight, you'll know what everyone was paid, who signed for it, and why a clerk would write down a birth at all.

**3 · The number (Kurzgesagt: one figure, then the people behind it).**
> b1: Thirty quarts. That was a working man's grain for a month at Persepolis, two and a half thousand years ago. A woman got twenty. A child, as little as five. [pause 1s] And the woman who ran the work group? Fifty quarts, thirty of wine, and a third of a sheep. [pause 1s] How do we know? Because a clerk pressed every one of them into clay.
> b2: Tens of thousands of those tablets were found in 1933, bricked up inside a wall. [pause 1s] By the end of tonight, you'll know who these workers were, who signed for their pay, who travelled the king's roads, and why twenty-three new mothers from Ionia were handed extra grain, in the last month of the year.

**4 · On the road (top "a day in the life": put the viewer on the journey).**
> b1: Imagine it is the spring of 499 BC. You are walking from India to Susa with twenty men, carrying a sealed document of the king. [pause 1s] At each way station, a storekeeper reads your seal, hands over your flour, and writes it down. [pause 1s] Your name is Abbatema. And we know about you because that clay receipt still exists.
> b2: It is one of tens of thousands from Persepolis, the pay slips of the Persian Empire. Grain for workers, wine for priests, and extra grain for new mothers. [pause 1s] By the end of tonight, you'll know what everyone was paid, who signed for it, and why a clerk would write down a birth at all.
> (Note: "you" is framing; Abbatema, the 20 men, the king's sealed document and India → Susa are PF 1318, F11; "spring of 499 BC" = year 23, month 2.)

My pick: **1** (the title, thumbnail A and the climax all point at the mothers); **2** if the owner wants the most surprising first line
(pair it with alternate title 1).

## Not done
- `preview/` stills contact sheet (`python3 -m khordegir stills videos/day-persepolis-en`) — needs Chromium (not available in this sandbox;
  same as Eps 1, 2 and 6). Thumbnails used the Pillow fallback.

## Left (owner)
1. Pick the hook (above), record the narration (`RECORDING-CHECKLIST.md`), finish with the music command in PLAN §6.
2. Re-time the chapter stamps from the real take (`youtube.chapters` + PLAN §3); decide Jan 11 vs Nowruz; upload and schedule.

## Rebuild notes
- `process/images.py` uses the channel grade reference `videos/medieval-christmas-en/img/wm-bodley-feast.jpg`. Needs `numpy` and Pillow;
  `thumbnails/make_thumbs.py`'s Pillow fallback needs `fonttools` + `brotli`.
- Commons search was "too busy" again; pictures were found through category listings (Category:Persepolis in the 19th century, Apadana stairs,
  Palace of Darius I, Gate of All Nations) and Diego Delso's DD numbering. Go slowly.

## Next episode
Ep 4 `day-viking-longhouse-en` — see the series plan §6; same pipeline (copy `process/` from this folder).
