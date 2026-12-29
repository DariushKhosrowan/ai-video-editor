# Vibe music → an output device of your choice (incl. laptop speakers behind a jack mic)

The Studio's 🎧 vibe music (footer 🎧 ▶ · ⏭ · ▾, see `REPRODUCE.md` → *Vibe music while recording*) can play on any
output you pick, while the **recording stays your microphone alone**.

## What you see

▾ (vibe options) → **Output device**:

| Entry | What it is |
|---|---|
| System default | Whatever the computer plays to (the old behaviour; the default) |
| Same as Studio sound | Follows Preferences → Recording → **Sound output device** (every other Studio sound, [dictionary.md](dictionary.md#sound-output-device-every-studio-sound)) |
| 🔈 Laptop speakers | The built-in speakers — listed **even while a plug in the jack hides them** ("hidden by the jack — choosing it makes them available") |
| 🎧 Built-in Audio Analog Stereo — Headphones | The 3.5 mm jack |
| 🖥 HDMI / DisplayPort, 🔌 USB, 📶 Bluetooth | Monitors, USB and Bluetooth speakers show up by themselves |

* Only the vibe music moves there (the player's own `AudioContext.setSinkId`, or its `<audio>` elements without Web Audio).
  The mic, the take, previews and every other sound stay where they were.
* Your pick is **remembered** (by device id and name, autosaved with the other settings, global) and wins over any
  suggestion. If that device is unplugged the music quietly plays on System default and the list says
  *"… isn't connected — playing on System default (it comes back by itself)"*; it returns when the device does
  (`devicechange`). **↺ Reset to defaults** resets the output too.
* **Suggestion**: if you never picked an output and a plug in the combo jack is hiding the laptop speakers, pressing 🎧 ▶
  (or Record with vibe music on) picks *Laptop speakers* for you.
* **🔈 Make laptop speakers available** (Linux) runs the helper below; **Still silent? Try the next way** tries the next
  method; **↩ Undo** puts everything back; **Copy audio diagnostics** copies a report for a bug report.
* When the chosen output is a speaker: *"Speakers near the mic: the mic will hear the music in the take — keep it low
  (it still ducks while you speak), or use headphones."*
* Names need the microphone permission (already given for recording). Chrome, Edge and the desktop app can choose
  outputs; **Firefox can't** (no `AudioContext.setSinkId`) — there the Studio server plays it instead (below), or the
  panel says to use Chrome / the desktop app. The desktop app allows `speaker-selection` for its own pages.

## The server-side fallback

When the page can't reach the chosen output (Firefox; a sink the browser doesn't list yet; `setSinkId` refused it),
the **Studio server** plays the vibe music straight into that PipeWire / PulseAudio sink (`vibe_server.py`:
`ffmpeg -stream_loop -1` → fade × duck × volume in Python → `pacat --device=<sink>` or `pw-cat --target <sink>`).
Same controls: ▶/❚❚ with fades, ⏭ crossfade, volume, ducking while you speak, pause with the recording. The page pings
it while it plays; with no ping for 30 s (page closed) it fades out by itself, and closing the Studio stops it.
It only writes to a playback sink — never a monitor or a recording source.

## Laptop speakers while a mic is in the combo jack (Linux)

**Why they disappear**: the speakers and the jack are two *ports* of one sink. Any plug — even a mic-only TRRS like the
BOYA — trips jack detection, so PipeWire / PulseAudio switch the sink to *Headphones* and flag *Speakers* "not
available" (greyed out in pavucontrol). Browsers list sinks, not ports, so they can't pick the speakers. Usually the
hardware path still works — only the flag hides it.

`python3 -m khordegir audio speakers --on` (= the 🔈 button) tries, in order, and stops at the first that works:

1. **port** — `pactl set-sink-port <analog sink> analog-output-speaker` despite the flag, plus a user-level WirePlumber
   rule so jack events don't flip it back (`~/.config/wireplumber/wireplumber.conf.d/51-khordegir-speakers.conf` on
   WirePlumber 0.5, `~/.config/wireplumber/main.lua.d/51-khordegir-speakers.lua` on 0.4; `api.acp.auto-port = false`,
   `api.acp.auto-profile = false` for that card). WirePlumber is restarted (`systemctl --user restart wireplumber`, no
   sudo) only when the port did not stay. Then a sink **"Laptop speakers"** (`module-remap-sink`, `khordegir_speakers`)
   is added on top so it has its own entry in the list. Because speakers and jack share one sink, that sink now plays to
   the speakers — the jack only has your mic, so nothing is lost, and the mic still records from the jack input.
   The system's default output is not changed (if the new sink grabbed it, the old default is put back).
2. **automute** — `amixer -c N sset 'Auto-Mute Mode' Disabled`, Speaker unmuted / ≥ 80 %, Master ≥ 60 % (codecs that
   silence the speakers themselves while the jack is in).
3. **pro-audio** — `pactl set-card-profile <card> pro-audio` (raw outputs/inputs, no jack logic) + "Laptop speakers" on
   its output. The mic input gets a new name: the default input is moved to the card's pro input so recording follows;
   a microphone you picked by name in Preferences falls back to System default (the status bar says so).
4. **alsa-sink** — last resort: `pactl load-module module-alsa-sink device=hw:N,0 sink_name=khordegir_speakers`, only if
   that PCM is free.

`--next` tries the way after the last one used, `--method port|automute|pro-audio|alsa-sink` starts at one,
`--status` reports, `--off` **undoes everything** (modules unloaded, profile, default input, port, rule file removed,
WirePlumber restarted if it was, mixer levels, auto-mute). The originals are kept in `~/.khordegir/audio-speakers.json`.
Nothing runs sudo; if a step needs root the exact command is printed. `python3 -m khordegir audio diagnose` prints
`/proc/asound` cards and codec pins, `amixer` controls, `pactl` cards / sinks / ports with availability and the
PipeWire / WirePlumber versions — paste it when asking for help.

**Limit**: if the codec cuts the speakers in hardware while the jack is used, no software step helps. Then:
`sudo apt install alsa-tools-gui` → `hdajackretask` → your codec → the pin whose connection is *Headphone* (often
0x21) → *Override* → *Advanced override* → *Jack detection: Not present* (leave the mic pin) → *Apply now* → test →
*Install boot override* (undo: *Remove boot override*). Or keep the jack free: a USB / Bluetooth speaker, or a small USB
sound card / USB-C adapter for the BOYA.

### The BOYA case, step by step

1. Plug the BOYA into the combo jack and open the Studio (Chrome, or the desktop app).
2. ▾ → **Output device** → **🔈 Laptop speakers (hidden by the jack …)**. (Or just press 🎧 ▶ — if you never chose an
   output, it picks this for you.) The Studio forces the Speakers port, adds "Laptop speakers" and plays there.
3. Hear nothing? **Still silent? Try the next way** (repeat if needed). Still nothing → **Copy audio diagnostics**.
4. Keep the volume low or the mic will hear it; ducking dips it while you speak. **↩ Undo** when done (optional).

Code: `khordegir/audio_out.py`, `khordegir/vibe_server.py`, `live_ui/vibe-music.js` (`setSink`, `createServer`,
`createRouted`, `mergeOutputs`, `resolveOutput`, `planOutput`), endpoints `GET /live/audio/outputs`,
`GET|POST /live/audio/speakers`, `GET /live/audio/diagnose`, `GET|POST /live/vibe/server`.
Tests: `tests/test_vibe_output.py`.
