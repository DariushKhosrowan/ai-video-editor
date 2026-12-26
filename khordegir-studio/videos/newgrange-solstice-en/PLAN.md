# PLAN: Newgrange and the Winter Sun (Mazda Podcast, calm history)

Status 2026-12-21: package complete except the recording. 35 beats, **1,450 words, est. 14:20** at 110 wpm incl. pauses (limit 15:00).
Lint: **0 errors**; WARNs intended by the calm style (opening shots of 17-22 s; some pictures reused 3-4 times because the
Newgrange picture set on Commons is small). Never mentions sleep. Legends labelled; see FACT-AUDIT.md.

## 1. Title
**Newgrange and the Winter Sun | Calm History for Bedtime**

Alternatives (all accurate to the video):
1. The Ancient Tomb That Fills With Sunlight on the Shortest Day | Calm History for Bedtime
2. Inside Newgrange: A 5,000-Year-Old Winter Solstice Story | Calm History for Bedtime
3. Ireland's Palace of the Boyne: Newgrange, the Sun and the Old Stories | Calm History for Bedtime
4. The Winter Solstice at Newgrange: A Quiet History | Relaxing History Story

Accuracy note: "5,000-year-old" = "about five thousand years", c. 3200 BC (some say a little later). Do not write "the oldest" anything.

## 2. Why now
Winter solstice 21 Dec 2026; the Newgrange sunrise is broadcast live 18-22 Dec and the story trends every December (OPW press release 14 Dec 2026: 34,263 lottery entries, 38 winners). Evergreen every December after.

## 3. Chapters (from script.md times; re-time after recording)
00:00 The sun stands still · 02:44 The great mound · 05:43 The passage and the light · 09:20 The palace of the Boyne · 11:34 The light returns

## 4. Calm-edit settings
One full-bleed picture per beat (hold 19-31 s), slow Ken Burns drift, soft fades only, no kinetic text/sound cues, warm dim grade, film grain,
text = chapter titles only. Intended lint WARNs: opening holds > 5 s; picture reuse (max 2 -> 3-4 on a few).

## 5. Thumbnails (1280x720, `thumbnails/`)
- **B `thumb-B-oldest-sunrise.png` (recommended)**: the white-fronted mound under a winter sky, "A 5,000-Year Sunrise"; legible at 320x180.
- A `thumb-A-the-winter-sun.png`: lit passage + "The Winter Sun" (darker, the photo is noisy; backup).
- C `thumb-C-palace-of-light.png`: Duncan's Riders of the Sidhe + dawn, "Palace of Light".
`thumbnails/preview-320.png` shows all three at phone size. Regenerate: `python3 thumbnails/make_thumbs.py`.

## 6. Music (Sleep Stories profile)
Bed: "Too Brief A Time To Be Anything" by HoliznaCC0 (CC0), bundled as `sleep-ambient-drift-cc0` on master.
After recording: `python3 -m khordegir finish <take> --music sleep-ambient-drift-cc0 --music-level -14 --music-duck 0 --music-fade-in 5 --music-fade-out 10`
(or `--music sleep`). Settings are in `video.yaml` -> `music:`.

## 7. Description (paste; fix timestamps after the take)
Newgrange, in Ireland's Boyne Valley, is a passage tomb built about five thousand years ago. Each December, around the winter solstice, the rising sun sends a narrow beam of light through a small opening above its entrance and along a nineteen-metre passage, for about seventeen minutes. Tonight, a quiet story of the hill, the builders, the old legends, and the morning the light was seen again.

Chapters
00:00 The sun stands still
02:44 The great mound
05:43 The passage and the light
09:20 The palace of the Boyne
11:34 The light returns

Where the records are thin, I say so; legends are told as legends. Sources: Heritage Ireland (F. Prendergast), National Museum of Ireland (S. Weadick), Newgrange.com, Office of Public Works (gov.ie), Wikipedia. Full list and audit: in the project's FACT-AUDIT.md.

Music: "Too Brief A Time To Be Anything" by HoliznaCC0 (Free Music Archive), CC0 1.0 public domain.
Images: Wikimedia Commons (CC BY / CC BY-SA / public domain), including works by Jean Housen, Rob Hurson, O'Dea, Knocko, Stanley Howe, Chad K, Thomas Nugent, John37309, Dentp, Maoileann, Conall (Downpatrick), Barbara y Eugenio, and John Duncan (Riders of the Sidhe, 1911). Details in img/LICENSES.md.

If you enjoy quiet history stories, you're welcome to subscribe.

## 8. Tags
calm history, history for bedtime, history stories, relaxing history, Newgrange, winter solstice, Ireland history, Neolithic, passage tomb, Brú na Bóinne, Irish mythology, ancient Ireland, solstice 2026, history documentary

## 9. Pinned comment
"Thank you for spending the evening at Newgrange. Where do you watch the winter sunrise from? If you have visited the Boyne Valley, I would love to hear what it was like. Next quiet story soon."

## 10. Publish
**Tue 22 Dec 2026, 20:00 GMT** (the last of the five solstice mornings is 22 Dec; if the recording slips, Wed 23 Dec 20:00-21:00 GMT is still seasonal; weekday checked). Needs the narration recorded and the music finish first.

## 11. Retention map
Calm style: no re-hooks by design. Chapter changes (02:44, 05:43, 09:20, 11:34) carry a chapter title card; the light beam (beats 17-19, 06:59-08:07) is the emotional centre.
Shorts idea (optional): "The 17-minute sunbeam" using beats 16-19 audio over the passage picture.
