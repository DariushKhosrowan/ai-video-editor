# HANDOFF · trojan-war-real-en — "Was the Trojan War Real, or Just Homer?"

Status: **scripted** (package complete, lint 0/0). Not publishable until Dariush records his own voice and the on-camera lines
below. The thumbnail is face-free and final (concept 1); the A/B host-as-judge version needs your own real photo.
Playlist: Truth or Legend (#2). Slot: Fri 2027-01-22 20:00 UTC (23:30 Tehran).

## 1. What to film (on camera, eye contact, landscape, light at 45°)

The files in `cam/` are PLACEHOLDERS (a gold card that says "FILM: …"; `*.webm` is git-ignored, so regenerate or film them on
your machine). Replace each with your own take, same file name (`.webm`, `.mp4` or `.mov`; if the extension changes, update
`clip:` in video.yaml). Read each clip's lines in one take, in order, at your normal pace; then adjust each beat's `start:`.

| Clip | Beat | Mode | Line (exactly as in the prompter) | start |
|---|---|---|---|---|
| cam/hook.webm | 2 | corner (pip) over the silver vessels | "Schliemann's name for the gold he dug from a hill in Turkey." | 0 |
| cam/hook.webm | 4 | full frame | "[pause] One problem: it was a thousand years too old for Helen." — *full pause first; hit "a thousand years"* | 6 |
| cam/hook.webm | 6 | full frame | "I'm Dariush, and this is Asho History." | 12 |
| cam/verdict.webm | 109 | full frame | "Here's my verdict, and it's my judgment, not a fact. Troy was real. A war at Troy was probably real. Homer's Trojan War was not." — *pause after "verdict"; three short beats* | 0 |
| cam/verdict.webm | 114 | split (host vs the Priam vase) | "But a ten-year siege, a thousand ships, Achilles, Helen and the horse? That's poetry. Nothing in the ground shows it." | 12 |
| cam/verdict.webm | 116 | corner (pip) over the Luwian seal | "What would change my mind? A tablet from Troy itself, or a text from the time, that names a Greek siege. So far, nobody has found one." | 20 |
| cam/closing.webm | 121 | full frame | "Now it's your turn." — *slight smile, hold eye contact* | 0 |

Delivery for the hook (beats 1–6): slow and low; let "1873" land; lean on *jewels*; full pause before "One problem"; hit
*a thousand years*. Placeholders were made with: `ffmpeg -f lavfi -i "color=c=0x0A0E15:s=1280x720:d=40,drawtext=text='FILM…'" -c:v libvpx cam/<name>.webm`.

## 2. Record and build

1. `python3 -m khordegir live videos/trojan-war-real-en` (or Studio → Record) — your voice for every beat.
2. Replace the three `cam/` clips; `python3 -m khordegir lint videos/trojan-war-real-en` (a missing clip is an ERROR).
3. `python3 -m khordegir stills videos/trojan-war-real-en` → check `out/stills/contact-sheet.png`.
4. Export → Shorts (metadata.json `shorts`: beats 1–4, 61–65, 91–92, 109–114) → Upload + schedule.
5. After upload: pin the comment "The Trojan War: a real war Homer remembered, or a legend he invented? Pick a side in the comments."
6. `python3 -m khordegir playlist status truth-or-legend trojan-war-real-en recorded` (then exported / published — forward only).

## 3. Numbers

122 beats · 1,835 words · ~12:14 at 150 wpm (your pace may land 12–14 min) · 7 chapters (hook + 6 parts) · 88 pictures
(78 real PD/CC, 2 own thumbnails, 8 AI symbolic, no people) · 70 audited claims · 4 Shorts · end screen: "Shroud of Turin:
Jesus's Burial Cloth or a Medieval Fake?" + "Alexander the Great or Accursed Alexander?".

## 4. Inspiration (PRINCIPLES #38/#39)

Fact vs Film, "What Happens BEFORE The Odyssey? (Troy Explained)", https://www.youtube.com/watch?v=lSve_UKaLms — 1.13M views,
12.3K subs, 1,821× median. Research cited in package.md: research:accurate-history-spartans-look, research:history-snob-sea-peoples.

## 5. Review

Contact sheet: `out/stills/contact-sheet.png` (not committed; regenerate with `khordegir stills`). Reviewed copy on the build
machine: `/workspace/work/troy/contact-sheet.png`. Build script (not in the repo; video.yaml is the source of truth):
`/workspace/work/troy/{beats.py,build.py,pack.json}`.
