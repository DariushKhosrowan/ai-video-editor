# Sleep-story music: licences

Nine calm beds for the English **"history stories for sleep"** channel (slow narration, ~2-hour monetised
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

## More sleep beds (added 2026-12-20), in the style of KALAQ MEDIA

Reference: KALAQ MEDIA (@kalaqmedia) videos credit one track each in YouTube's Music box: "Air Prelude" (Kevin MacLeod,
CC BY, Content ID pre-registered) and "Falling Rain" (Myuu, a paid/Content-ID catalogue). Neither is reused here; these
are claim-free beds with the same feel: slow, dark-warm, no drums, no vocals. Each has a `tag` (ambient / piano /
eastern) shown in the Studio's "Sleep stories" picker. All are levelled to -18 LUFS (true peak -2 dBTP), 192 kbps.

| id | Tag | Title | Artist / performer | Length | Licence | Content ID | Source | Licence page |
|---|---|---|---|---|---|---|---|---|
| `sleep-ambient-drift-cc0` | ambient | Too Brief A Time To Be Anything | HoliznaCC0 | 15:00 (of 45:00) | CC0 1.0 | none known | https://freemusicarchive.org/music/holiznacc0/space-sleep-meditation/too-brief-a-time-to-be-anything/ | https://creativecommons.org/publicdomain/zero/1.0/ |
| `sleep-ambient-cosmic-cc0` | ambient | Cosmic Waves | HoliznaCC0 | 15:00 (of 33:04) | CC0 1.0 | none known | https://freemusicarchive.org/music/holiznacc0/space-sleep-meditation/cosmic-waves/ | https://creativecommons.org/publicdomain/zero/1.0/ |
| `sleep-piano-gymnopedie` | piano | Gymnopédie No. 1 (Satie) | Robin Alciatore (Musopen) | 3:02 | Public domain (composition and recording) | low; famous piece, a false match is possible | https://commons.wikimedia.org/wiki/File:Erik_Satie_-_gymnopedies_-_la_1_ere._lent_et_douloureux.ogg | Commons: "Public domain music from musopen.com" |
| `sleep-piano-adagio` | piano | Pathétique Sonata – II. Adagio cantabile (Beethoven) | Daniel Veesey | 6:19 | Public domain (FMA "Public Domain"; Commons CC0) | low; famous piece, a false match is possible | https://freemusicarchive.org/music/Daniel_Veesey/Beethovens_Sonata_No_in_C_Minor_Pathetique/Sonata_8_Pathetique_-_II_Adagio_cantabile/ | https://creativecommons.org/licenses/publicdomain/ |
| `sleep-eastern-temple-cc0` | eastern | Egyptian meditation music | HaelDB | 2:01 | CC0 1.0 | none known | https://opengameart.org/content/egyptian-meditation-music | https://creativecommons.org/publicdomain/zero/1.0/ |
| `sleep-eastern-ney-cc0` | eastern | Ney over drone (arrangement) | avnonsen (ney) + HoliznaCC0 (drone) | 10:00 | CC0 1.0 (both sources) | none known | https://freesound.org/people/avnonsen/sounds/440815/ and https://freemusicarchive.org/music/holiznacc0/space-sleep-meditation/20-minute-meditation-1/ | https://creativecommons.org/publicdomain/zero/1.0/ |

Edits, so loops land smoothly (the mixer crossfades loops by 8 s):
* HoliznaCC0 beds: a steady 15-minute stretch, skipping the original fade-in and closing fade; 3 s fade-in, 10 s fade-out.
  Loudness range 2.5 LU (drift) and 4.3 LU (cosmic).
* Piano recordings: lead-in/trailing silence trimmed and gentle compression (2.5:1 above -30 dB), so loudness range is
  ~6.5 LU instead of ~11-13 LU: no loud chords jolting a sleeping listener. These two are short; they loop.
* `sleep-eastern-temple-cc0`: closing fade shortened so the 2-minute piece loops cleanly.
* `sleep-eastern-ney-cc0`: a new 10-minute mix made for this library. No long CC0 Persian ney/santur bed exists, so
  the CC0 solo ney recording "ney-1.wav" (avnonsen, Freesound) is placed twice, with a light echo, over a low-passed
  stretch (1:00-11:00) of HoliznaCC0's "20 Minute Meditation 1" (also CC0, same A-minor centre). CC0 allows this.

No credit is legally needed for any of these six. `khordegir finish … --music …` still writes a courtesy line, e.g.:

```
"Gymnopédie No. 1 (Erik Satie)" performed by Robin Alciatore (Musopen) — public domain recording, credit not required
"Cosmic Waves" by HoliznaCC0 — public domain (CC0 1.0), credit not required
```

Content ID: none of the six sources registers its music with Content ID (CC0 / public domain, no distributor). The
two classical pieces are famous, so a false automatic match against some label's recording is possible though unlikely;
if one lands, dispute it as "public domain" and link the source page above.

## Mikael Hellman sleep beds (added 2026-12-24)

Four calm tracks, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), each checked against YouTube Content ID by
the composer (https://mikaelhellman.com/content-id/), so monetised use is fine with credit in the description.
Chosen by measurement for sleep: low brightness (spectral centroid 700–1,900 Hz), narrow loudness range (LRA 3–6 LU),
no swells louder than the rest of the track.

| id | Title | Artist | Length | Integrated / LRA | Source |
|---|---|---|---|---|---|
| `sleep-mh-free-skies` | Free Skies | Mikael Hellman | 2:34 | -18.0 LUFS / 5.3 LU | https://mikaelhellman.com/tracks/free-skies/ |
| `sleep-mh-evas-theme-piano` | Eva's Theme (Intimate Classical Piano) | Mikael Hellman & Lennart 3000 | 2:10 | -14.5 LUFS / 5.8 LU | https://mikaelhellman.com/tracks/evas-theme-piano/ |
| `sleep-mh-angelic` | Angelic | Mikael Hellman | 3:56 | -15.4 LUFS / 3.1 LU | https://mikaelhellman.com/tracks/angelic/ |
| `sleep-mh-frozen-space` | Frozen Space | Mikael Hellman | 3:24 | -17.7 LUFS / 3.9 LU | https://mikaelhellman.com/tracks/frozen-space/ |

Attribution line (written to `<video>.music-credits.txt` automatically):

```
"Free Skies" by Mikael Hellman (mikaelhellman.com), licensed under CC BY 4.0
https://creativecommons.org/licenses/by/4.0/
```
