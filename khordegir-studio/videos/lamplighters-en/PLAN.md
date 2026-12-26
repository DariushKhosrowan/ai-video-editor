# PLAN: The Lamplighters (Mazda Podcast, calm history)

Status 2026-12-22: package complete except the recording. 35 beats, **1,476 words, est. 14:28** at 110 wpm incl. pauses (limit 15:00).
Lint: **0 errors**; 3 WARNs intended by the calm style (opening shots of ~19-22 s instead of <= 5 s; some pictures reused twice). Never mentions sleep. Legends and stories labelled; see FACT-AUDIT.md.

## 1. Title
**The Lamplighters: How Cities Learned to Light the Night | Calm History for Bedtime**

Alternatives (all accurate to the video):
1. A Winter Evening With the Lamplighters of Old London | Calm History for Bedtime
2. The Night London First Lit Its Streets With Gas (Pall Mall, 1807) | Calm History for Bedtime
3. Before Street Lamps: Link Boys, Lanterns and Lamplighters | Relaxing History Story
4. How Streets Were Lit Before Electricity: A Quiet History | Calm History for Bedtime

Accuracy note: never write "the first street lit by gas" (Salford's Chapel Street, 1806, is thought to be earlier); 4 June 1807 is the first *public demonstration of street lighting by gas in London* (Pall Mall/Carlton House wall).

## 2. Why now
Longest nights of the year (solstice 21 Dec 2026), when "how did people see at night before electricity" and daily-life-in-the-past stories do well on calm-history channels (daily life, Roman/medieval/Victorian nights are the staple). The Reason magazine (January 2027 issue) runs a feature on artificial light ending the terror of the dark (published 5 Dec 2026). Evergreen on any winter evening; the 1807 anniversary is in June.

## 3. Chapters (from script.md times; re-time after recording)
00:00 The dark streets · 03:36 The lamplighter's round · 05:23 A new kind of flame · 08:24 An evening in Pall Mall · 11:10 The city stays lit

## 4. Calm-edit settings
One full-bleed picture per beat (hold 16-32 s), slow Ken Burns drift, soft fades only, no kinetic text/sound cues, warm dim grade, film grain,
text = chapter titles only. Intended lint WARNs: opening holds > 5 s (beats 1-3).

## 5. Thumbnails (1280x720, `thumbnails/`)
- **A `thumb-A-the-lamplighters.png` (recommended)**: Grimshaw's moonlit Thames with its lamps, "The Lamplighters"; legible at 320x180.
- B `thumb-B-lighting-the-night.png`: wet gaslit road, "Lighting the Night" (backup; darker).
- C `thumb-C-pall-mall-1807.png`: Rowlandson's crowd round the new lamps, "Pall Mall 1807".
`thumbnails/preview-320.png` shows all three at phone size. Regenerate: `python3 thumbnails/make_thumbs.py`.

## 6. Music (Sleep Stories profile)
Bed: "Too Brief A Time To Be Anything" by HoliznaCC0 (CC0), bundled as `sleep-ambient-drift-cc0` on master.
After recording: `python3 -m khordegir finish <take> --music sleep` (settings in `video.yaml` -> `music:`; or `--music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`).

## 7. Description (paste; fix timestamps after the take)
Long before electric light, a city after dark was a place of small flames: lanterns, link boys with torches, and the lamplighters who went out each evening with a ladder and a pole. Tonight, a quiet story of how streets were lit, from the winter lanterns of medieval London to coal gas, William Murdoch, and the June evening in 1807 when a row of gas lamps glowed along a wall in Pall Mall.

Chapters
00:00 The dark streets
03:36 The lamplighter's round
05:23 A new kind of flame
08:24 An evening in Pall Mall
11:10 The city stays lit

Where records disagree, I say so; stories are told as stories. Sources: The History of London, National Gas Museum, London Museum, Survey of London, Historic England, Wikipedia. Full list and audit: in the project's FACT-AUDIT.md.

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.
Images: Wikimedia Commons (public domain / CC0, plus one CC BY 4.0 photo: "Wrocław Lamplighter" by Bernard Ladenthin), including paintings by John Atkinson Grimshaw and Henry Pether and prints by Thomas Rowlandson. Details in img/LICENSES.md.

If you enjoy quiet history stories, you're welcome to subscribe.

## 8. Tags
calm history, history for bedtime, history stories, relaxing history, lamplighters, gas lamps, Victorian London, Regency London, history of street lighting, life before electricity, daily life in the past, London history, history documentary

## 9. Pinned comment
"Thank you for spending the evening with the lamplighters. Is there a gas lamp on a street near you? If you have ever seen one lit, I would love to hear where. Next quiet story soon."

## 10. Publish
**Wed 30 Dec 2026, 20:00 GMT** (weekday checked from Tue 22 Dec; the long winter evenings, before the New Year). Any evening 20:00-22:00 GMT works; needs the narration recorded and the music finish first.

## 11. Retention map
Calm style: no re-hooks by design. Chapter changes (03:36, 05:23, 08:24, 11:10) carry a chapter title card; the Pall Mall evening (beats 21-26, ~08:24-10:50) is the emotional centre.
Shorts idea (optional): "The night Pall Mall lit up" using beats 21-24 audio over the Rowlandson print.
