# Sleep-story music: licences

Three long, calm beds for the English **"history stories for sleep"** channel (slow narration, ~2-hour monetised
episodes). They are in `library.json` (`"sleep": true`); `--music sleep` (or the **Sleep Stories** export profile)
uses the default at a constant low level. The other bundled tracks are listed in `CREDITS.md`.

| id | Title | Artist | Length | Licence | Source | Licence page |
|---|---|---|---|---|---|---|
| `sleep-relaxing-piano` (**default**) | Relaxing Piano Music | Kevin MacLeod (incompetech.com) | 19:39 (of 24:54) | CC BY 4.0 | https://incompetech.com/music/royalty-free/mp3-royaltyfree/Relaxing%20Piano%20Music.mp3 (track info: https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1500075, ISRC USUAN1500075) | https://creativecommons.org/licenses/by/4.0/ |
| `sleep-peace-of-mind` | Peace of Mind | Kevin MacLeod (incompetech.com) | 15:00 (of 35:58) | CC BY 4.0 | https://incompetech.com/music/royalty-free/mp3-royaltyfree/Peace%20of%20Mind.mp3 (track info: https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1200099, ISRC USUAN1200099) | https://creativecommons.org/licenses/by/4.0/ |
| `sleep-rain-pads-cc0` | Rain _ Sleep _ Meditation | HoliznaCC0 | 14:28 (of 14:36) | CC0 1.0 (public domain) | https://freemusicarchive.org/music/holiznacc0/space-sleep-meditation/rain-sleep-meditation/ (file mirrored from https://nullrights.com/track/yx6w8i2b8r) | https://creativecommons.org/publicdomain/zero/1.0/ |

Files were re-encoded to MP3 (`sleep-relaxing-piano` 160 kbps to stay under 25 MB; the others 192 kbps), and trimmed
so they loop cleanly. The mixer crossfades loops by 8 s, so no silence and no swell lands at a seam:
* `sleep-relaxing-piano`: kept 0:01-19:40. The original's last ~5 minutes swell ~6-15 dB louder and end in silence,
  which would jolt a sleeping listener every loop.
* `sleep-peace-of-mind`: first 15:00 with a 10 s fade-out.
* `sleep-rain-pads-cc0`: leading and trailing silence removed (2 s and 6 s).
CC BY 4.0 asks that changes be noted, so the two Kevin MacLeod credit lines below say so.

## Attribution lines (paste into the YouTube description)

`khordegir finish … --music …` writes `<video>.music-credits.txt` with these automatically.

```
"Relaxing Piano Music" Kevin MacLeod (incompetech.com)
Licensed under Creative Commons: By Attribution 4.0
https://creativecommons.org/licenses/by/4.0/
Changes: trimmed to its calm section (0:01-19:40, before the closing swell) with a 10 s fade-out
```

```
"Peace of Mind" Kevin MacLeod (incompetech.com)
Licensed under Creative Commons: By Attribution 4.0
https://creativecommons.org/licenses/by/4.0/
Changes: trimmed to the first 15:00 with a 10 s fade-out
```

```
"Rain _ Sleep _ Meditation" by HoliznaCC0 (Free Music Archive), CC0 1.0: credit not required
```

## Monetisation and Content ID

* **Kevin MacLeod (CC BY 4.0):** monetised YouTube use is allowed with credit in the description
  (https://incompetech.com/music/royalty-free/faq.html). His music is **pre-registered in Content ID** to stop false
  claims by others, so a video *can* get an automatic claim if the description credit is missing or unreadable. Put the
  credit in the description **before publishing**. If a claim still lands, dispute it with the credit: incompetech says
  claims are released within 72 hours (https://incompetech.com/music/royalty-free/youtube-contentid.html).
* **HoliznaCC0 (CC0 1.0):** public domain, so no credit is needed and the track has no Content ID registration. This is the
  zero-claim choice if a channel wants no risk at all.
