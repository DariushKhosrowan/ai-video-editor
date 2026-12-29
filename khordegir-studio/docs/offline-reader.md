# Offline English reader (🔊 Read without the internet)

The Studio's **🔊 Read** (S) reads each slide's script aloud so you can practise the pronunciation before recording.
Browsers often only have *online* voices (Google, Microsoft "Online (Natural)"); when their servers can't be reached
every sentence fails with `synthesis-failed`. The **Offline — Studio voice (English)** is spoken by Khordegir itself
(`khordegir live`), with no internet at all once it is set up.

## One-time setup

Automatic: `python3 -m khordegir live` installs it in the background ([self-setup.md](self-setup.md)). By hand:

```bash
.venv/bin/python -m pip install piper-tts                     # the Piper engine (MIT), ~25 MB incl. onnxruntime
python3 -m khordegir voices --install     # downloads en_US-lessac-medium (~63 MB) once, then test-speaks it
```

Then restart `khordegir live` and hard-reload the Studio (Ctrl+Shift+R). Pick it in **Preferences → Prompter → Voice**,
or leave "Best for this project": the Studio switches to it by itself when the browser has no English voice, or when a
browser voice fails (`synthesis-failed`, `network`, `voice-unavailable`, …) and then stays on it for the session.

`python3 -m khordegir voices` (no flags) shows what is installed; `--say "text"` writes `voices-test.wav` to listen to.

## If Hugging Face is blocked

Get these two files on any other network (or from a friend), from
`https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/`:

* `en_US-lessac-medium.onnx` (63 MB)
* `en_US-lessac-medium.onnx.json`

and either run `python3 -m khordegir voices --from <folder-with-both-files>`, or copy both into
`~/.cache/khordegir/piper/` (Windows: `%USERPROFILE%\.cache\khordegir\piper\`). Other options:
`KHORDEGIR_PIPER_MODEL=/path/en_US-lessac-medium.onnx` (the `.onnx.json` beside it), or a mirror:
`python3 -m khordegir voices --install --url https://hf-mirror.com/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium`.

## Fallback and details

* If Piper or its model is missing but **espeak-ng** is installed (`apt install espeak-ng`), that is used (robotic, but works).
* With neither, the Studio says what to install instead of failing silently.
* Speed follows Preferences → Speed; each sentence and `(pause)` is still its own clip with the same gaps, the next
  clip is prefetched while one plays, and the highlighted word follows the audio by timing (weighted by word length).
* Audio is cached per text + voice + speed in `~/.cache/khordegir/tts/` (delete it any time).
* Server API: `GET /live/tts?text=…&rate=0.9` (or `POST /live/tts` `{"text","rate"}`) → `audio/wav`;
  `GET /live/tts/status`; 503 JSON `{"ok": false, "error", "hint"}` when no engine is available.
* English only; a Persian (RTL) deck keeps using the browser's voices.
