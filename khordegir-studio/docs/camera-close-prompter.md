# Camera-close prompter — the script under the webcam, scrolling with your voice (offline)

**Why:** with a phone (Iriun webcam) or a webcam clipped on **top** of the laptop screen, the closer the line you read
is to the top edge, the closer your eyes are to the lens — you look at the viewer, not at the middle of the screen.

## What it does

While a take runs (on by default) — or any time you press **C** (View → Camera-close prompter):

* the Studio **hides its menu bar** and every other piece of top chrome (the normal prompter pane, the battery / upload
  offers, the Visuals-off chip); the **desktop app** also hides its native menu bar and goes **full screen**, so no title
  bar or OS panel sits between the words and the lens (Electron `setMenuBarVisibility(false)` + `setFullScreen(true)`,
  `desktop/lib/camclose.js`; leaving restores exactly the window state from before). In a plain browser it asks for
  full screen when it can;
* the script becomes a **narrow strip docked on the very top edge**: full width or a centred width, 2–3 lines, the line
  you are reading **pinned at the top**, nearest the camera; words already said are dimmed, the next word is underlined
  in the accent colour; after the last line the next beat's first line is shown dimmed. It never covers the stage (the
  stage moves down under it), so it is never in the take. The lens cue (hook lines) shows as an accent line on its top
  edge;
* the **record controls** shrink into a small pill in the **bottom-right corner** — ◀ ● ❚❚ ⚑ Next ▶ ⚙ ⤓ — that fades
  out until the mouse moves; every keyboard shortcut still works;
* **Esc** (or ⤓ in the pill) leaves the strip — the take keeps recording. Moving the mouse to the **top edge** brings
  the menu bar back for a moment.

## Scrolling: three layers, all offline

| Mode | When | How |
|---|---|---|
| 🎙 **Voice follow** | the offline recogniser and its model are installed | The mic (16 kHz PCM, tapped by an AudioWorklet) goes to the local Studio server (`POST /live/asr/feed`), the recogniser (`prompter_asr.py`) returns the words heard, and the matcher (`live_ui/prompter-align.js`) aligns them with the script in a window around where you are (local alignment, fuzzy words, numbers spelled like you say them). Ad-libs and skipped words only cost a little; **re-reading a line goes back**; a single misheard word never throws it backwards. Between recognitions the voice level keeps it moving, never more than a few words past what was heard — unless the recogniser has been quiet for 2 s while you talk (then the pace takes over). |
| 〰 **Voice pace** | no model / no recogniser (automatic fallback), or **V** | The mic level (RMS) against a **noise floor calibrated during the countdown** (and following the room slowly): while you speak it scrolls at **your measured words per minute**, in silence it stops. Each beat you finish updates the WPM (kept in your settings). |
| ⏵ **Manual** | no microphone, or **V** | A steady speed. |

Smooth scrolling (an exponential approach, no jumps) keeps the current line at the top.

The recogniser only **reads** the mic through its own audio graph (output muted): nothing it does reaches the take, and
the recorder's path (MediaRecorder / the desktop's native recorder) is untouched — **no added recording latency**.

### The model (download once, then offline)

```bash
python3 -m khordegir prompter-model --install            # English: vosk-model-small-en-us-0.15 — 41 MB download, 68 MB on disk
python3 -m khordegir prompter-model --install --lang fa  # Persian: vosk-model-small-fa-0.42 — 53 MB download
python3 -m khordegir prompter-model                      # status
python3 -m khordegir prompter-model --remove
```

It installs `vosk` (pip, Apache-2.0) if missing and puts the model in `~/.khordegir/models/vosk/` (md5 checked).
`KHORDEGIR_VOSK_MODEL=/path/to/model` uses any other Vosk model folder. The Studio picks English or Persian from the
script. Small models take a **grammar**: the recogniser is limited to the script's own words (+ `[unk]`), which makes it
far more accurate on your script and turns ad-libs into `[unk]`, which the matcher ignores.

If Vosk is missing but **faster-whisper** (already an optional dependency for best takes) has a model in its local
cache, it is used instead (the last ~4 s every ~1.2 s, `tiny.en` int8, `KHORDEGIR_PROMPTER_WHISPER` to change) — heavier,
a fallback. With neither, voice pace is used automatically and the strip's ⚙ says why. `KHORDEGIR_ASR_OFF=1` turns
voice follow off.

### CPU cost (measured)

* Vosk small English model with the script grammar (~600 words): **~1.5–2 % of one CPU core** (1.4 % on the Vosk
  digits sample, 1.8 % with a 589-word script grammar, 2.2 % for the whole Studio server process during a live
  session); without a grammar ~10 %. Model load ~0.5 s at the start of a take.
* The page: the worklet + 4 small POSTs a second + a strip that only animates while it moves — no measurable change in
  the page's main-thread time (9.9 % → 9.7 % in headless Chromium, i.e. within noise).
* faster-whisper fallback: roughly 40–80 % of one core (tiny.en int8), so Vosk is the default.

## Keys (while the strip is shown)

| Key | |
|---|---|
| **C** | show / hide the strip (also View → Camera-close prompter) |
| **Space** | pause / resume the scroll (not the take) |
| **+ / −** | scroll speed (words per minute, ±10) |
| **↑ / ↓** | one line back / on |
| **D / U** | one line on (down) / back (up) — set a foot pedal to send D |
| mouse wheel over the strip | lines |
| **V** | voice follow → voice pace → manual |
| **Esc** | close the ⚙ panel, else leave the strip (the take keeps recording) |
| mouse to the top edge | the menu bar for a moment |
| **→ / PageDown / clicker**, **←**, **R**, **K**, **A**, **X** | as always (next / previous beat, record, pause the take, flag, retake) |

A key you bound to something else in Preferences → Keys keeps that meaning (C is then not the toggle).

## Settings (⚙ in the pill; kept with your other Studio settings)

Width (30–100 %, centred), text size (20–90 px), lines (1–5), speed (80–260 wpm, also learned), scroll mode
(voice follow when a model is installed / voice follow / voice pace / manual), **on automatically while recording**
(default on), full screen (default on), next beat by itself after its last word (voice follow, default off).
Prefs keys: `ccAuto, ccWidth, ccFs, ccLines, ccMode, ccWpm, ccFullscreen, ccAutoNext` (Preferences → Prompter → Reset
resets them too).

## Files

* `khordegir/live_ui/prompter-align.js` — pure: tokeniser, matcher (`alignStep`), pacer, smoothing, line grouping, fallback (`chooseMode`)
* `khordegir/live_ui/camera-close.js` — the strip, keys, settings, mic + recogniser client
* `khordegir/live_ui/prompter-mic-worklet.js` — AudioWorklet: level + 16 kHz PCM
* `khordegir/prompter_asr.py` — Vosk / faster-whisper sessions, model install; routes `GET /live/asr/status`, `POST /live/asr/start|feed|stop` in `live.py`
* `desktop/lib/camclose.js` — native menu bar + full screen (IPC `kd:camclose`, `khordegirDesktop.camClose`)
* Tests: `lib/prompterAlign.test.js` (node --test, synthetic transcripts), `desktop/test/camclose.test.js`,
  `tests/test_camera_close_prompter.py` (backend with a fake Vosk, routes, headless-Chromium Studio tests; a real-Vosk
  test runs when `KHORDEGIR_VOSK_MODEL` is set).

Note: automated browsers (`navigator.webdriver`) keep the classic layout for takes unless the pref `ccAutoInTests` is
set, so the many existing record tests (which click the menu bar and use Space / ↓ as Next during a take) are unaffected.
