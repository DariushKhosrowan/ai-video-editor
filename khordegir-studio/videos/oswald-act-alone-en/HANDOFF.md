# HANDOFF · oswald-act-alone-en — "Did Oswald Really Act Alone? The JFK Evidence on Trial"

Status: **scripted** (package complete, lint 0/0, lint --fit 0/0). Not publishable until Dariush records his own voice and the
on-camera lines below, and adds his real photo to the thumbnail. Playlist: History on Trial (#2). Slot: Thu 2027-01-07 20:00 UTC (23:30 Tehran).

## 1. What to film (on camera, eye contact, landscape, light at 45°)

The files in `cam/` are PLACEHOLDERS (a dark card that says "FILM – …"; `*.webm` is git-ignored, so regenerate or record on your
machine). Replace each with your own take, same file name (`.webm`, `.mp4` or `.mov`; if the extension changes, update `clip:` in
video.yaml). Read each clip's lines in one take, in order, at your normal narration pace; then adjust each beat's `start:`
(seconds into the clip) so the lips match.

| Clip | Beat | Mode | Line (exactly as in the prompter) | start |
|---|---|---|---|---|
| cam/hook.webm | 2 | corner (pip) over the 1963 arrest card | "Lee Harvey Oswald, to reporters in a Dallas police hallway." | 0 |
| cam/hook.webm | 4 | full frame | "Today, two in three Americans think he didn't act alone." — *emphasis: two in three* | 4 |
| cam/hook.webm | 7 | full frame | "I'm Dariush, and this is Asho History." | 8 |
| cam/verdict.webm | 107 | full frame | "Here's my verdict, and it's my judgment, not a fact: Lee Harvey Oswald fired the shots. And almost certainly, he fired them alone." — *pause after "verdict" and before "alone"* | 0 |
| cam/verdict.webm | 110 | split (host vs evidence) | "But the doubters are right about something big. The CIA and FBI hid what they knew. That secrecy, not a second rifle, is why so many people can't believe the story." | 9 |
| cam/verdict.webm | 112 | corner (pip) over Archives II | "What would change my mind? A real document showing someone directed Oswald, or physical evidence of a second shooter. Sixty-three years on, neither has surfaced." | 20 |
| cam/closing.webm | 115 | full frame | "Now it's your turn." — *slight smile, hold eye contact* | 0 |

Delivery for the hook (beats 1–7): beat 1 is a quote — quiet, flat, let "patsy" hang; hit "No trial"; full pause before "Even the
government's own investigators disagree." Thumbnail photo: a sharp, well-lit photo of you on the right of frame looking up and to
the left, sceptical (the window sits on the left). Never an AI likeness.

## 2. Record and build

1. `python3 -m khordegir live videos/oswald-act-alone-en` (or Studio → Record) — your voice for every beat.
2. Replace the three `cam/` clips; `python3 -m khordegir lint videos/oswald-act-alone-en` (a missing clip is an ERROR).
3. `python3 -m khordegir stills videos/oswald-act-alone-en` → check `out/stills/contact-sheet.png`.
4. Export → Shorts (metadata.json `shorts`: beats 1–4, 78–82, 86–89, 97–99, 107–110) → Upload + schedule.
5. After upload: pin the comment "Did Oswald act alone, or was there a conspiracy? Pick a side in the comments."
6. `python3 -m khordegir playlist status history-on-trial oswald-act-alone-en recorded` (then exported / published — forward only).

## 3. Numbers

116 beats · 1,967 words · ~13:08 at 150 wpm (your pace may land 13–14 min) · 6 chapters · 87 pictures (74 real PD/CC, 2 own
thumbnails, 11 AI symbolic, no people) · 77 audited claims · 5 Shorts · end screen: "Shroud of Turin: Jesus's Burial Cloth or a
Medieval Fake?" + "Alexander the Great or Accursed Alexander?".

## 4. Rebuild

Build scripts are in `process/` (beats.py = script, imgs.py = picture sources, build.py + emit.py write video.yaml,
generate.yaml and metadata.json). AI pictures were made by Hark and dropped into `drop/` (the studio has no AI key set).

## 5. Review

Contact sheet reviewed 2027-01-01: all 116 stills render, 0 flagged by QA; no graphic images (the 25 Nov 1963 front page with the
Ruby photo was swapped for a crowd photo). `out/` is not committed; regenerate with `khordegir stills`.
