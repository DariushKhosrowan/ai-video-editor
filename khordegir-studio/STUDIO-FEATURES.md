# Studio feature inventory — before / after the menu reorganisation (2026-12-08)

`khordegir live <project>` → **http://127.0.0.1:8765/studio** is the one studio window: a minimal main view (stage + prompter +
big **Record** and **Next**) and every other feature in the menu bar (File · Create · Edit · Record · Export · View · Help) or
**Preferences** (Ctrl+,). Nothing was removed: `/stage`, `/prompter` and `/quest` still work exactly as before.
`tests/test_studio_record.py` asserts every row below is still reachable (machine copy: `khordegir/live_ui/studio-features.json`).

| ✓ | Feature | Before | After (where it lives now) |
|---|---|---|---|
| ☑ | next | prompter: Next ▶ button; keys → Space PageDown ↓ Enter n | big Next ▶ button; Edit menu; same keys |
| ☑ | prev | prompter: ◀ Back button; keys ← PageUp ↑ Backspace p | ◀ button; Edit → Previous beat; same keys |
| ☑ | first_last | keys Home / End | Edit → First / Last beat; same keys |
| ☑ | jump | (none — server action only) | Edit → Beat list / jump (L); type 12 + Enter |
| ☑ | blank | prompter: Blank (B) button; keys B . | View → Blank stage; B / . |
| ☑ | font | prompter: A− / A+ buttons; keys − + | View → text bigger / smaller; Preferences → Prompter; − + |
| ☑ | mirror | prompter: Mirror (M); ?mirror=1 | View → Mirror prompter; Preferences; M |
| ☑ | thumbs | prompter: Thumbs (T) — now + next stage thumbnails | the main view IS the live stage; View → Next-beat thumbnail; T |
| ☑ | next_line | prompter: next beat's first line (always on) | prompter panel; View → Next line preview |
| ☑ | timer | prompter: elapsed timer, click = reset | menu bar timer (click = reset); Edit → Reset timer |
| ☑ | tap | prompter: tap right/left half = next/back | same on the studio prompter panel (and /prompter) |
| ☑ | status | prompter header: beat N/total, chapter, STAGE BLANK tag, connection dot | menu bar right side |
| ☑ | stage_page | /stage (OBS Browser Source) | unchanged; View → Pop-out stage window |
| ☑ | prompter_page | /prompter (2nd screen / phone) | unchanged; View → Prompter page; View → Prompter on your phone (LAN URL) |
| ☑ | quest | /quest Creator Quest | Create → Creator Quest |
| ☑ | copy_prompt | Quest: Copy master prompt | Create → Copy master prompt |
| ☑ | ingest | Quest: Ingest package / + New video; CLI `khordegir new --from` | File → New video from package; Create → Ingest package |
| ☑ | check_images | Quest: Check images now; CLI `khordegir images` | Create → Check images now / Images report |
| ☑ | export_quest | Quest: Export quest.json | File → Export quest.json |
| ☑ | lint | CLI `khordegir lint` | Edit → Lint deck |
| ☑ | stills | CLI `khordegir stills` (contact sheet + PDF) | Export → Contact sheet + slides PDF |
| ☑ | cues | CLI `khordegir reel --cues-only` | Export → Sound-cue sheet + edit list |
| ☑ | build | CLI `khordegir build` | Export → Build slide clips + steps.json + prompter.html |
| ☑ | golden | CLI `khordegir golden` | Export → Reproducibility check |
| ☑ | export_yaml | (open the file) | File → Export video.yaml / steps.json |
| ☑ | open_project | restart `khordegir live <other project>` | File → Open project |
| ☑ | record | (OBS) | big Record button; Record menu; R |
| ☑ | pause | (OBS) | ❚❚ button while recording; Record → Pause; K |
| ☑ | flags | (new) — re-record the whole take after a mistake | ⚑ Flag button / Record → Flag (A) / phone prompter ⚑: good up to here · R records on from the latest flag (`[` `]` or a chip click picks an earlier one), replacing everything after it · Delete last flag · Record → New session · Export → Finish session stitches the parts (`<session>.session.json` → `<session>-final.mp4`) · on/off: Record → Flags, Preferences → Flags & retakes |
| ☑ | timeline | (new) — flags only where you pressed A | ⏱ Timeline / Record → Timeline (T) / double-click a flag chip: video preview + waveform + labelled beats + flags · scrub, Space/J/K/L play, ←/→ frame, Shift ±1 s, ↑/↓ beat starts, , / . pauses, [ ] flags · zoom +/−/0, Ctrl+wheel · snap to beats & voice pauses (Shift = free) · M / double-click = flag here · drag a flag's head to move it · Delete · R = record from here |
| ☑ | performance | every frame redrawn on a 1080p canvas, fixed 12 Mbps, possibly software VP9, mic forced to 48 kHz | Preferences → Recording → Performance: Quality 1080p/720p · 24/30/60 fps · Encoder Auto (hardware via Media Capabilities) / H.264 / VP8 / VP9 · bitrate Auto · direct capture without a canvas when there is no webcam PiP · mic at its native rate · 20 Hz meter · live dropped-frame and lost-audio warnings · health in the sidecar · Check this computer |
| ☑ | retake_beat | (new) — stop, delete, start over | Record → Retake this beat (X) / phone prompter ↺: stop and record again from the moment the current beat came on screen; retake countdown + optional pre-roll (hear your last seconds first) |
| ☑ | auto_flag | (new) | Preferences → Flags & retakes → Flag every beat automatically (retake from any beat) |
| ☑ | keep_live | (new) — every take re-asked to share the tab | Preferences → Recording → Keep mic, camera & screen share live between takes · Record → Release mic, camera & screen share |
| ☑ | level_warn | (new) | Preferences → Recording → warn when the mic clips (red ring on the meter) or stays silent for 8 s |
| ☑ | sources | (OBS) | Record → Source: tab / window / voice |
| ☑ | webcam | (OBS) | Record → Webcam picture-in-picture; Preferences → Recording |
| ☑ | mic | (OBS) | mic level meter; Record → Test microphone; Preferences → Recording (devices, countdown, folder) |
| ☑ | finish | (OBS file) | Export → Recordings… / Finish last take → MP4 (+ crisp re-render) |
| ☑ | logo | (new) — logo watermark on finished videos | Export → *Logo watermark on finished videos* (on/off) / *Logo watermark options…*; Preferences → **Logo**: on/off, opacity slider (live %, default 35 %), size (% of video width, default 12 %), margin (default 2.5 %), *Choose another logo…* (copied into the project as `logo.png`/`.webp`/`.jpg`) or *Use the English Convey logo* (default, `khordegir/assets/logos/english-convey-transparent.png`) · live preview on the stage (hidden while recording) · burned in bottom-right only by Finish → MP4 (`khordegir finish … --logo default\|<file> --logo-opacity 0.35 --logo-size 12 --logo-margin 2.5`), so raw takes stay clean · the slide editor's recording-studio export (*مونتاژ و ساخت فایل نهایی*) uses the same settings and has its own on/off + opacity + size controls |
| ☑ | export_dialog | (new) — export settings were spread over ~20 Export-menu items + 3 Preferences tabs | **Export → Export…** (Ctrl/Cmd+Shift+E): one page — Source (last take / any recording / flagged session; unavailable ones disabled with the reason) · Video (slides as recorded or re-rendered crisp; quality Best CRF 15 / High CRF 18 / Smaller CRF 23) · Podcast voice (on/off, preset, loudness, A/B preview, *Every stage…*) · Background music (picker sorted by neutral score, ▶ Play/■ Stop preview, playlist, your own file, level, ducking, fades) · Logo (on/off, file, corner, opacity, size) · Extras (stills, cues, build, golden) · Output (file name, folder, *Open folder*, open after export) · summary line · live progress + result links · *Save as my default* / *Use my default* / *Reset to recommended*. Edits the same prefs as Preferences; runs as one server job (`POST /live/export`: `khordegir finish` with voice → logo → music in one run, then the extras). |
| ☑ | external_voice | (new) — Adobe Podcast Enhance round-trip | Export… → **External voice enhance**: *Export voice for external enhance* (48 kHz WAV, 24- or 16-bit, mono option → `<take>-voice-for-enhance.wav` next to the take, folder opened; Adobe takes WAV/MP3, ~1 h / 1 GB on the free tier) · *Open Adobe Podcast Enhance ↗* · drop / choose the enhanced WAV/MP3 (saved as `<take>-voice-enhanced.<ext>`, its length and start checked against the take) · *Use my enhanced voice file* (remembered per recording) + *Normalise to -16 LUFS* → `khordegir finish --voice-file … [--voice-file-lufs -16\|off]`: lined up by cross-correlation, trimmed/padded to the take, built-in Podcast voice skipped, logo + music as usual · CLI `khordegir extract-voice <take\|session> [--bits 16] [--mono]` |
| ☑ | podcast_voice | (new, v2; v3 stages) — Podcast voice: smart, fully adjustable voice enhancement of recorded takes | Export → *Podcast voice on finished videos* (on/off, default **off** — opt-in) / *Enhance voice of the last take* (→ `<take>-voice.<ext>`, video stream copied) / *Podcast voice A/B preview* (15 s before/after players + spectrograms) / *options…* / *Podcast voice: reset to best (Auto, -16 LUFS)*; Recordings… → **🎙 Enhance voice** and **A/B** per take; Preferences → **Voice**: on/off, preset *Podcast (smart, recommended)* / *Light clean (most natural)* / *Studio max* as the starting point, **every stage** with an *Auto* tick or a slider — noise reduction, AI clean-up mix (wet/dry), echo / room reduction, high-pass, warmth, presence, air (dB offsets on Auto), de-esser, compression / levelling, breaths & mouth clicks, and (v3) de-plosive, hum removal (50/60 Hz), clicks & crackle repair, level riding, tube warmth — target loudness (-16 default, -14, -19, -23 LUFS), true-peak ceiling (-3…-0.5 dBTP), **↺ Reset to best (Auto)**, installed AI models + GPU + WPE · engine `khordegir/voice_enhance.py` + `voice_ml.py`: analysis (noise floor, SNR, RT60, clipping, tone per band, spectral tilt, sibilance, LUFS/LRA/true peak) → **Auto** sets each stage (tuned for a BOYA mini lav) → declip → WPE dereverb (nara-wpe, MIT) → ClearerVoice MossFormer2_SE_48K / Inworld Voice Isolator on CUDA or CPU, blended wet/dry (ffmpeg afftdn when none is installed) → breath ducking → high-pass, mouth-click repair, de-mud, chest, body, presence, air, de-harsh, expander, de-esser, leveller, compressor → two-pass loudnorm + 4× oversampled true-peak limiter → (v3) loudness lock (gain-only trim to ±0.1 LU); v3 also: mains-hum detector + notches after the AI, de-plosive dynamic low shelf and split-band dynamic de-ess that Auto engages only on takes with pops / excess sibilance (`pop_db`, `sib_peak`), tube warmth (asymmetric tanh); sample-aligned (no A/V shift) · `khordegir enhance-voice <file> [--preset] [--denoise] [--ai-mix] [--dereverb] [--highpass] [--warmth] [--presence] [--air] [--deess] [--compress] [--breath] [--plosive] [--hum] [--repair] [--level] [--tube] [--target-lufs] [--true-peak] [--preview] [--analyze] [--check]`, `khordegir finish … --voice podcast [--voice-<stage> …]` · models: `bash khordegir-studio/install-voice.sh` |
| ☑ | voice_normalize | (new) — every voice option changed the sound (EQ, denoise, compression) | Preset → *Normalize only (loudness, sound unchanged)* in Preferences → Voice and Export → Podcast voice: one measured gain to the target loudness (default -16 LUFS) + a true-peak limiter only when a peak would pass the ceiling (≤ -1.5 dBTP); **Hear it first** — 25 s of the take (from the part with the most speech, or a chosen second) rendered in a second or two, Original / Normalized toggle on one playhead, level-matched option, before/after LUFS + true peak (POST /live/voice/normalize-preview, cached) · `khordegir finish --voice normalize [--voice-lufs -16]`, `khordegir enhance-voice <file> --preset normalize [--preview]` |
| ☑ | background_music | (new) — background music under the voice | Record → *Background music for this video…* (choose before you record) · Export → *Background music on finished videos* (on/off, default off) / *Add music to the last take* (→ `<video>-music.mp4`, picture copied) / *Music options…*; Recordings… → **🎵 Music** per take or session; Preferences → **Music**: on/off, track picker with preview player, playlist (tracks play in order with 3 s crossfades, then loop — e.g. Strain under the hook → Dark Secret → Moon for the ending), level (-36…-4 dB, default -14), ducking under the voice (0…18 dB, default 9), fades, *Add your own music file…* (→ `<project>/music/`) · engine `khordegir/music.py`: each track loudness-normalised, crossfaded, faded, side-chain ducked on the voice, limiter, AAC 192k, video stream copied · bundled library `khordegir/assets/music/` (Mikael Hellman, CC BY 4.0, Content-ID checked) — `<video>.music-credits.txt` holds the attribution for the YouTube description · `khordegir music --list`, `khordegir music <video> --track strain,dark-secret`, `khordegir finish … --music dark-secret [--music-level] [--music-duck]` |
| ☑ | layouts | (fixed) | View → 4 layouts; F = stage only |
| ☑ | fullscreen | (browser F11) | View → Full screen |
| ☑ | prefs | prompter: font size + mirror + thumbs in localStorage | File → Preferences (Ctrl+,): fonts, colours, mirror, keys, mic/cam, countdown, folder — localStorage + <project>/studio-prefs.json |
| ☑ | help | prompter footer key hint | Help → Keyboard shortcuts (?) / How to record |

## viral-v2 additions (2026-12-09) — CLI only, no new studio menu items

| Feature | Where |
|---|---|
| Style kit `viral-v2` (default for new projects): 19 templates — `chapter_overview`, `chapter_title`, `chapter_progress`, `true_false`, `stat_counter`, `timeline_track`, `versus_split`, `top_countdown`, `question_hook`, `map_pin`, `define_term`, `name_tag`, `kinetic_words`, `annotate_text`, `parallax_photo`, `split_screen`, `but_wait`, `data_reveal`, `quote_cinematic` | `style: viral-v2` in video.yaml; the editor's template gallery lists them like any template |
| Transitions `flash`, `blur`, `ink`, `push`, `wipe`, `punch` (+ the v1 `cut match whip zoom mask leak burn glitch carry dim`) | `cine_transition:` on a beat, or picked automatically in a viral-v2 deck |
| Pacing lint (hook change ≤ 3 s, no static beat > 6.5 s, pattern interrupt every 20–40 s, `but_wait` ≤ 3, photo beats ≥ 35 %) | Edit → Lint deck / `khordegir lint` |
| Master prompt for viral-v2 (Persian-first; the v1 one is `MASTER-PROMPT-viral-v1.md`) | Create → Copy master prompt / `khordegir prompt` |
| RAEA export (optional GPU backend; not bundled, untested with real RAEA) | `khordegir raea <project> [--render]` |
| Showcase deck using every v2 template | `examples/viral-v2-showcase/` (preview: `preview/contact-sheet.jpg`) |

## Offline English reader (2026-12-19)

| Feature | Where |
|---|---|
| **Offline — Studio voice (English)** for 🔊 Read: Piper `en_US-lessac-medium` (or espeak-ng) spoken by `khordegir live`, used automatically when the browser has no English voice or an online voice fails (`synthesis-failed`) | Preferences → Prompter → Voice; setup: `pip install piper-tts` + `python3 -m khordegir voices --install` — see `docs/offline-reader.md` |
| **Dictionary (English)** on the prompter: tap a word → base form, IPA, 🔊, per part of speech definitions (📌 pin a favourite), examples, synonyms and antonyms (tap to look up), ★ Save; ★ My words… (CSV). Offline (WordNet + CMUdict); Persian meaning / sentence translation / Persian line only with Preferences → Prompter → Show Persian translations (`--with-persian`); hidden while recording | View menu; setup: `python3 -m khordegir dictionary --install` — see `docs/dictionary.md` |

## Channel: playlists and YouTube publishing (2026-12-21)

| Feature | Where |
|---|---|
| **Playlists & YouTube publishing**: playlists/*.yaml (order, status planned → scripted → recorded → published, moved forward automatically), Copy export text, compile; Publish with every field filled (title, description, tags, thumbnail, playlist, next free slot Mon/Wed/Fri/Sun 20:00 UTC), dry run, upload kit, upload | Channel → Playlists… / Publish to YouTube…; CLI `khordegir playlist …`, `khordegir publish`, `khordegir youtube login` — see `docs/youtube-publish.md` |

## YouTube Pro + one-click update (2026-12-21)

| Feature | Where |
|---|---|
| **Connect YouTube**: one button → Google sign-in in the browser (loopback + PKCE), channel name + avatar; guided 3-minute setup (Personal-mode Desktop client, YouTube Data API v3 + YouTube Analytics API, direct console links), drop / choose / find-in-Downloads the client JSON, checked at once; silent token refresh (also mid-upload); reconnect only when the sign-in is really revoked; Testing-mode 7-day expiry explained; one-time scope upgrade | Channel → Connect YouTube…; menu-bar chip; CLI `khordegir youtube setup / login / status` — `docs/youtube-publish.md` §1 |
| **One-click Publish**: file picker from the episode's exports (newest pre-selected), pre-flight on that file (length ≤ 15:00, picture, codecs, loudness, no sleep words, title, description, tags, thumbnail, chapters), chapters + captions timed from the narration, resumable upload that survives a crash, duplicate guard, slot collision check against the channel, captions, thumbnail, playlist, schedule, processing check, step-by-step progress | Channel → Publish to YouTube…; CLI `khordegir publish`, `youtube preflight / retime` — §5 |
| **Channel analytics**: 7/28/90-day totals with trend, per-video table + retention curves, traffic sources, countries, playlists, best posting slot, plain-language insights; cached with "last updated" + Refresh (impressions / CTR are not in the API) | Channel → Analytics…; CLI `khordegir youtube stats` — §7 |
| **Exports of this video**: every finished MP4 with date, length, resolution, size and settings; deleted files drop out; Publish this… | Channel → Exports of this video…; 🎞 in Playlists…; CLI `khordegir youtube exports` — §8 |
| **Update Khordegir Studio**: badge when GitHub is ahead; stash → fetch → fast-forward → reinstall only what changed → rollback on failure → restart → what changed | Help → Update Khordegir Studio…; desktop App → Update…; CLI `khordegir update [--check / --rollback]` — `docs/self-update.md` |

## YouTube easy login (2026-12-21)

| Feature | Where |
|---|---|
| **One-button Connect**: with the app's sign-in setup present — `config/google_oauth_client.json` (git-ignored, shipped in the desktop app), `KHORDEGIR_GOOGLE_CLIENT` / `_CLIENT_ID` + `_CLIENT_SECRET`, or one imported once — the Google Cloud wizard is skipped: the system browser opens → Allow → done; several channels → visual picker; *Use a different channel* reopens Google's account / Brand Account chooser | Channel → Connect YouTube…; CLI `khordegir youtube connect [--other-account] [--channel ID]` — `docs/youtube-publish.md` §1.1 |
| **First-run welcome card**: 1 Connect your YouTube channel → 2 the channel's name + avatar; *Later* = 3 days | at start while not connected; Help → Welcome — connect your channel… |
| **Import setup**: paste ID + secret or choose the file, checked with Google | Channel → Connect YouTube… → Import setup; CLI `khordegir youtube import-client <file\|--id --secret>` |
| **Smarter fallback wizard**: a new project → Branding (told upfront that *Publish app* needs app name, support email, homepage = your channel URL, privacy policy link; *Copy privacy policy text* + Google Doc steps) → External + *Publish app* (Brand Account channels work, no 7-day sign-out), *“Google hasn't verified this app” → Advanced → Continue* explained, links set to the project, Downloads watched and the file taken the moment it lands, one link turns on both YouTube APIs; Personal mode only as the alternative | Channel → Connect YouTube… (no setup yet) — §1.2 |
| **One line + one Fix it** for every connect problem: API switched off (that exact API's page), `client_user_mismatch` (Audience → External → Publish app → Reconnect with the chooser), no channel on the account (Google's chooser again), `access_denied`, `redirect_uri_mismatch`, deleted client, Testing-mode end; *Google showed an error page instead?* for errors Google keeps on its own page | Connect dialog, welcome card, reminder; CLI `khordegir youtube fix <code>` — §1.3 |
| **Stay connected**: silent refresh with one quiet retry (network / 5xx never count as a sign-out); a reminder pill only when you must act (signed out, no channel, or a time-limited sign-in ends within 2 days); one Reconnect that keeps the picked channel | menu bar — §1.4 |
| **Analytics fixes**: one window for every number (best posting slot uses the window's views, never lifetime), ranked only once 2+ slots have 2+ videos (else a muted "Need more data"); "Not enough views yet to show countries"; playlist counts from the playlist's real items on YouTube (matched by title while the yaml has no id), "no videos yet" when empty; the date range on every section header | Channel → Analytics…; `khordegir youtube stats` — `docs/youtube-publish.md` §7 |

## Studio fixes (2026-12-21)

| Feature | Where |
|---|---|
| **Open project with dates**: "Next to this one" newest first by last change (newest file in the folder, else the folder) as "Dec 18, 2026 · 3 days ago", templates like `_new-video` pinned at the bottom; Recent newest first with the actual date too | File → Open project… / Open recent… |
| **Visuals off notice no longer covers the script**: a small chip in the menu bar (full text ~3 s, then "Visuals off"), × hides it for the session; never over the prompter, never in the way of reading or scrolling; the phone prompter shows no such notice | View → Visuals off |
| **Low-power preview** (2026-12-21): the Studio's stage preview draws at 24 fps, 12 fps once a beat's entrances have settled and only ambient drift moves, frosted glass as a tint; *… automatically on battery* (on by default) switches it with the power source. Always: the preview draws at most 30 fps (the export's rate) and nothing while the window is hidden/minimised, in Prompter only, with Visuals off, or (desktop app) between takes on the recorder's off-screen stage; the next-beat thumbnail page is unloaded while it is off. Recordings and exports are untouched (the browser recorder's tab capture films the preview at full rate) | View → Low-power preview / … automatically on battery |
| **Upload-only mode** (2026-12-22): one click pauses everything but the jobs — stage + next-beat thumbnail unloaded, microphone / camera / screen and meters released, read-aloud / music preview / timeline / clock stopped, recording and slide keys ignored, job progress read every 3 s; a small "Uploading… N jobs" screen with **Resume app** (everything back exactly as it was) and **Jobs & queue…**. Offered by itself when only uploads run and you have been idle 3 min or are on battery (*Not now* = 30 min). Desktop app: the window may throttle, the hidden recording stage is parked and warmed again on Resume, the computer is kept awake only while jobs run; uploads run at a low CPU priority | View → Upload-only mode |
