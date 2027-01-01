# HANDOFF · joan-of-arc-bones-en — "Joan of Arc's Bones: Holy Relic or Egyptian Mummy?"

Status: **scripted** (package complete, lint 0/0, lint --fit 0/0). Not publishable until Dariush records his own voice and the
on-camera lines below, and adds his real photo to the thumbnail. Playlist: Truth or Legend (#1). Publish slot: not set
(owner's choice; optional boost around Joan's feast day, 30 May).

## 1. What to film (on camera, eye contact, landscape, light at 45°)

The files in `cam/` are PLACEHOLDERS (a gold card that says "FILM: …"). Replace each with your own take, same file name
(`.webm`, `.mp4` or `.mov`; if the extension changes, update `clip:` in video.yaml). Read each clip's lines in one take, in order,
at your normal narration pace; then adjust each beat's `start:` (seconds into the clip) so the lips match.

| Clip | Beat | Mode | Line (exactly as in the prompter) | start |
|---|---|---|---|---|
| cam/hook.webm | 2 | corner (pip) over the attic | "In a pharmacy attic, someone finds a dusty jar." — *quiet, lean in* | 0 |
| cam/hook.webm | 4 | full frame | "Many believed it held a saint's remains." — *emphasis: saint* | 4 |
| cam/hook.webm | 7 | full frame | "I'm Dariush, and this is Asho History." | 9 |
| cam/verdict.webm | 95 | full frame | "Here's my verdict. It's my judgment on the history, not on anyone's faith: the Chinon jar is not Joan of Arc. It's an Egyptian mummy, and a cat." — *pause after "verdict"; slight smile on "and a cat"* | 0 |
| cam/verdict.webm | 99 | split (host vs the river) | "And I find that oddly fitting. Her enemies threw her ashes in the river so nothing would be left to venerate. Six centuries later, nothing has turned up." — *slower, reflective* | 10 |
| cam/verdict.webm | 101 | corner (pip) over the Rouen plaque | "What would change my mind? A find with a clear trail back to 1431 and a fifteenth-century carbon date. No such find exists." | 20 |
| cam/closing.webm | 106 | full frame | "Now it's your turn." — *slight smile, hold eye contact* | 0 |

Delivery for the hook (beats 1–9): low and slow; let "Paris, 1867" land; tiny pause before *Joan of Arc*; a full pause before
"In 2007"; slow down and lean on *vanilla*. Prop idea for the verdict and the thumbnail: hold a small, empty glass jar.

Thumbnail photo: a sharp, well-lit photo of you (left of frame) holding a small glass jar, sceptical look toward the right
(Stilke's painting of Joan goes on the right). Never an AI likeness. Draft: `thumbnail.jpg` (framed slot on the left).

## 2. Record and build

1. `python3 -m khordegir live videos/joan-of-arc-bones-en` (or Studio → Record) — your voice for every beat.
2. Replace the three `cam/` clips; `python3 -m khordegir lint videos/joan-of-arc-bones-en` (a missing clip is an ERROR).
3. `python3 -m khordegir stills videos/joan-of-arc-bones-en` → check `out/stills/contact-sheet.png`.
4. Export → Shorts (metadata.json `shorts`: beats 1–5, 34–35, 73–76, 95–98) → Upload + schedule.
5. After upload: pin the comment "Joan of Arc's bones: holy relic, or Egyptian mummy? Pick a side in the comments."
6. `python3 -m khordegir playlist status truth-or-legend joan-of-arc-bones-en recorded` (then exported / published — forward only).

## 3. Numbers

107 beats · 1,849 words · ~12:21 at 150 wpm (your pace may land 12–13 min) · 6 chapters · 72 pictures (58 real PD/CC, 2 own
thumbnails, 12 AI symbolic, no people) · 66 audited claims · 4 Shorts · end screen: "Shroud of Turin: Jesus's Burial Cloth or a
Medieval Fake?" + "What Actually Happened Inside a Medieval Monastery".

## 4. Why this episode (#38)

Modelled on Digging Through History's breakout "The Shocking Truth Behind Joan of Arc's Remains…" (7.3K subs, 1.72M views,
3,839× median, https://youtu.be/wxe3xaEL-Po); second proof Ancient City Reconstruction (12.6K subs, 364K views, 14×). Borrowed:
topic + "tested" verdict thumbnail. Ours: ~12 min two-sided trial (the breakout runs 49 min and one-sided). Details in
package.md → INSPIRATION / TREND PROOF.

## 5. Caveats for the owner

- No free-licence photo of the actual Chinon jar exists on Commons; generic apothecary jars (MET, Wellcome) stand in, and the
  description says so. If you can photograph the jar yourself (Chinon museum) or get permission for a press photo, swap beat 1.
- The carbon-date range is reported as 7th–3rd c. BC (AP, TIME, Lefebvre) and 6th–3rd c. BC (Nature text, FSI summaries);
  the narration uses "between the seventh and the third century" to cover both (FACT-AUDIT → Conflicts).
- The FSI 2010 paper's full text is paywalled; its abstract and section snippets were read, details come from Nature/BBC/AFP.

## 6. Review

Contact sheet: `out/stills/contact-sheet.png` (not committed; regenerate with `khordegir stills`). Reviewed copy for the owner:
`/workspace/work/joan/contact-sheet.png` (build machine). Fixed during review: two unrelated real scientists' photos replaced
with AI lab scenes (no implied likeness of Charlier's team); a "1,924" counter reformatted; a repeated painting swapped.
