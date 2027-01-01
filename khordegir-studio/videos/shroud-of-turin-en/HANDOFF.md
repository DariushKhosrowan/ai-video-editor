# HANDOFF · shroud-of-turin-en — "Shroud of Turin: Jesus's Burial Cloth or a Medieval Fake?"

Status: **scripted** (package complete, lint 0/0). Not publishable until Dariush records his own voice and the on-camera lines
below, and adds his real photo to the thumbnail. Playlist: History on Trial (#1). Slot: Mon 2027-01-04 20:00 UTC (23:30 Tehran).

## 1. What to film (on camera, eye contact, landscape, light at 45°)

The files in `cam/` are PLACEHOLDERS (a gold card that says "FILM: …"). Replace each with your own take, same file name
(`.webm`, `.mp4` or `.mov`; if the extension changes, update `clip:` in video.yaml). Read each clip's lines in one take, in order,
at your normal narration pace; then adjust each beat's `start:` (seconds into the clip) so the lips match.

| Clip | Beat | Mode | Line (exactly as in the prompter) | start |
|---|---|---|---|---|
| cam/hook.webm | 2 | corner (pip) over the darkroom | "A photographer develops a glass negative," | 0 |
| cam/hook.webm | 4 | full frame | "Millions believe that face is Jesus." — *emphasis: Jesus* | 3 |
| cam/hook.webm | 7 | full frame | "I'm Dariush, and this is Asho History." | 6 |
| cam/verdict.webm | 105 | full frame | "Here is my verdict, and it's my judgment, not a fact: the Shroud of Turin is almost certainly medieval." — *pause after "verdict"* | 0 |
| cam/verdict.webm | 109 | split (host vs the face) | "But I won't call it a cheap fake. Nobody has fully explained how the image was made, and nobody has copied every detail." | 8 |
| cam/verdict.webm | 111 | corner (pip) over the cupola | "What would change my mind? A new carbon test, by several labs, from several parts of the cloth, landing in the first century. Since 1989, no new samples have been released." | 18 |
| cam/closing.webm | 116 | full frame | "Now it's your turn." — *slight smile, hold eye contact* | 0 |

Delivery for the hook (beats 1–7): slow and low; let "Turin, 1898" land; a tiny pause before *face*; a full pause before
"Science says…"; hit *twelve centuries*. Thumbnail photo: a sharp, well-lit photo of you looking sceptically toward the right of
frame (the face negative goes on the right). Never an AI likeness.

## 2. Record and build

1. `python3 -m khordegir live videos/shroud-of-turin-en` (or Studio → Record) — your voice for every beat.
2. Replace the three `cam/` clips; `python3 -m khordegir lint videos/shroud-of-turin-en` (a missing clip is an ERROR).
3. `python3 -m khordegir stills videos/shroud-of-turin-en` → check `out/stills/contact-sheet.png`.
4. Export → Shorts (metadata.json `shorts`: beats 1–4, 22–24, 93–95, 105–108) → Upload + schedule.
5. After upload: pin the comment "The Shroud of Turin: Jesus's burial cloth, or a medieval masterpiece? Pick a side in the comments."
6. `python3 -m khordegir playlist status history-on-trial shroud-of-turin-en recorded` (then exported / published — forward only).

## 3. Numbers

118 beats · 1,930 words · ~12:56 at 150 wpm (your pace may land 13–14 min) · 6 chapters · 79 pictures (65 real PD/CC, 2 own
thumbnails, 12 AI symbolic, no people) · 61 audited claims · 4 Shorts · end screen: "Alexander the great or Accursed Alexander?" +
"What Actually Happened Inside a Medieval Monastery".

## 4. Topic scoring (why the Shroud)

Scored 1–5: controversy / comment potential · search demand (competing views) · evergreen timing · feasibility with real PD/CC visuals.

| Candidate | Contr. | Demand | Timing | Visuals | Total | Repeat check |
|---|---|---|---|---|---|---|
| **Shroud of Turin: burial cloth or medieval fake?** | 5 | 5 | 5 (evergreen + steady news flow) | 5 | **20** | new ✔ |
| November 1963: did Oswald act alone? | 5 | 5 | 4 | 5 | 19 | new; heavily saturated (LEMMiNO 15M, FRONTLINE 6.8M), US-centric |
| Were the pyramids built by slaves? | 4 | 5 | 5 | 5 | 19 | adjacent to the Deir el-Medina workers episode |
| Cleopatra wasn't Egyptian? | 5 | 4 | 5 | 4 | 18 | new; race-debate moderation risk |
| 300 lied: were the Persians the villains? | 4 | 4 | 4 | 4 | 16 | Iran stance; framing close to the published Alexander debate |
| Rumi: Persian, Turkish or Afghan? | 5 | 3 | 4 | 3 | 15 | new; thin PD visuals for 13 min; live national claims |
| Vikings found America first | 3 | 4 | 4 | 4 | 15 | Viking overlap (longhouse + Vikings two-memories scheduled) |
| Erik Bloodaxe: hero or monster? | 2 | 3 | 3 (trend-tied, Jan 20) | 3 | 11 | Viking overlap |
| Alexander burned Persepolis: was he great? | — | — | — | — | ✗ | REPEAT (published "Alexander the great or Accursed Alexander?", Persepolis day scheduled) |
| Did Herod kill the babies of Bethlehem? | — | — | — | — | ✗ | near-duplicate (claim branch `claim/king-herods-last-order`) |

Evergreen evidence: small-channel breakouts of 1.3–1.7M views (22–109K subscribers) — see package.md → TREND PROOF.

## 5. Evergreen-first backlog (ranked, non-repeating)

| # | Title | Thumbnail text | Timing (optional boost) | Note |
|---|---|---|---|---|
| 1 | Did Oswald Really Act Alone? The JFK Evidence on Trial | ONE GUNMAN? | evergreen · boost Nov 22; film "November 1963" digital 25 Jan 2027 | US PD visuals (Warren Commission, NARA); no Zapruder frames |
| 2 | Did the Exodus Really Happen? What Archaeology Says | NO TRACE? | evergreen · boost Passover (April) | faith vs archaeology; respectful framing |
| 3 | Were the Pyramids Built by Slaves? | SLAVES? | evergreen | workers' villages at Giza; distinct from the Deir el-Medina calm episode |
| 4 | Cleopatra: Egyptian, Greek — or Something Else? | WHAT WAS SHE? | evergreen | ancestry debate; never insult any group |
| 5 | Columbus: Hero or Villain? | HERO OR VILLAIN? | evergreen · boost Oct 12 | hero-or-villain format |
| 6 | Did the Vikings Beat Columbus to America? | WHO WAS FIRST? | evergreen · boost Oct 9 (Leif Erikson Day) | L'Anse aux Meadows; different angle from Vikings two-memories |
| 7 | Was "300" a Lie? The Persians at Thermopylae | VILLAINS? | evergreen | Iran-related → host stance (#35) with the opposing view answered |
| 8 | Rumi: Persian, Turkish or Afghan? | WHOSE POET? | evergreen · boost Sep 30 / Dec 17 | Iran-related → stance; history only, no present-day claims |
| 9 | Was Richard III a Child Killer? The Princes in the Tower | GUILTY? | evergreen | hero-or-villain; lots of PD art |
| 10 | Who Really Burned the Library of Alexandria? | WHO BURNED IT? | evergreen | Caesar vs later destructions; myth vs evidence |
| 11 | Was Nero a Monster — or Framed by His Enemies? | FRAMED? | evergreen | Roman sources vs modern historians |

## 6. Review

Contact sheet: `out/stills/contact-sheet.png` (not committed; regenerate with `khordegir stills`). Reviewed copy for the owner:
`/workspace/work/shroud/contact-sheet.png` (build machine).
