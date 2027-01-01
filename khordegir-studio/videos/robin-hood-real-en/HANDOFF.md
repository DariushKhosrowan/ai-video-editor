# HANDOFF · robin-hood-real-en — "Was Robin Hood a Real Man?"

Status: **scripted** (package complete, lint 0/0). Not publishable until Dariush records his own voice and the on-camera lines
below. The thumbnail is face-free and final (concept 1); the A/B host-as-judge version needs your own real photo.
Playlist: Truth or Legend (#3). Slot: Wed 2027-01-20 20:00 UTC (23:30 Tehran) — no clash with any other episode.

## 1. What to film (on camera, eye contact, landscape, light at 45°)

The files in `cam/` are PLACEHOLDERS (a dark card that says "FILM …"; `*.webm` is git-ignored, so regenerate or film them on
your machine). Replace each with your own take, same file name (`.webm`, `.mp4` or `.mov`; if the extension changes, update
`clip:` in video.yaml). Read each clip's lines in one take, in order, at your normal pace; then adjust each beat's `start:`.

| Clip | Beat | Mode | Line (exactly as in the prompter) | start |
|---|---|---|---|---|
| cam/hook.webm | 2 | corner (pip) over the clerk's desk | "A royal clerk writes a very familiar name." — *lean in, half a smile* | 0 |
| cam/hook.webm | 4 | full frame | "[pause] A suspected thief. The clerk *renamed* him." — *full pause first; hit "renamed"* | 5 |
| cam/hook.webm | 7 | full frame | "I'm Dariush, and this is Asho History." | 13 |
| cam/verdict.webm | 103 | full frame | "Here's my verdict, and it's my judgment, not a fact. The name came first. The hero came later. And the man, if there was one, is lost." — *pause after "verdict"; three short beats* | 0 |
| cam/verdict.webm | 106 | split (host vs the 1922 Fairbanks poster) | "But King Richard, Maid Marian, the Earl of Huntingdon, robbing the rich to give to the poor? That Robin was built over four centuries, by writers." | 11 |
| cam/verdict.webm | 108 | corner (pip) over a 1326 charter | "What would change my mind? One record from the time that ties one named man to the deeds in the songs. Nobody has found it yet." | 22 |
| cam/closing.webm | 112 | full frame | "Now it's your turn." — *slight smile, hold eye contact* | 0 |

Delivery for the hook (beats 1–7): read "William Robehod, fugitive" like evidence; beat; then "Easter, 1262"; full pause before
"A suspected thief"; hit *renamed*. Placeholders were made with:
`ffmpeg -f lavfi -i "color=c=0x0A0E15:s=1280x720:d=40" -vf "drawtext=text='FILM …'" -c:v libvpx cam/<name>.webm`.

## 2. Record and build

1. `python3 -m khordegir live videos/robin-hood-real-en` (or Studio → Record) — your voice for every beat.
2. Replace the three `cam/` clips; `python3 -m khordegir lint videos/robin-hood-real-en` (a missing clip is an ERROR).
3. `python3 -m khordegir stills videos/robin-hood-real-en` → check `out/stills/contact-sheet.png`.
4. Export → Shorts (metadata.json `shorts`: beats 1–6, 22–23, 79–84, 103–106) → Upload + schedule.
5. After upload: pin the comment "Robin Hood: a real outlaw who became a legend, or a legend every outlaw borrowed? Pick a side in the comments."
6. `python3 -m khordegir playlist status truth-or-legend robin-hood-real-en recorded` (then exported / published — forward only).

## 3. Numbers

113 beats · 1,811 words · ~12:04 at 150 wpm (your pace may land 11–13 min) · 7 chapters (hook + 6 parts) · 102 pictures
(88 real PD/CC, 2 own thumbnails, 12 AI symbolic, no people) · 64 audited claims · 4 Shorts · end screen: "Was the Trojan War
Real, or Just Homer?" + "Joan of Arc's Bones: Holy Relic or Egyptian Mummy?".

## 4. Inspiration (PRINCIPLES #38/#39)

Absolute Mysteries, "The Real Robin Hood - Untold Truth Behind the Legend Revealed", https://www.youtube.com/watch?v=lnw6GM2zH6Q —
363,552 views, 30.4K subs, 1,540× median. Research cited in package.md: research:tan-media-jfk-evidence, research:fabulora-historical-lies.

## 5. Review

Contact sheet: `out/stills/contact-sheet.png` (not committed; regenerate with `khordegir stills`; 113 stills, 0 flagged). Reviewed
copy on the build machine: `/workspace/work/rh/contact-sheet.png`. Build script (not in the repo; video.yaml is the source of
truth): `/workspace/work/rh/{beats.py,build.py,pack.json}`. AI scenes were made outside the engine and dropped into `drop/`.
