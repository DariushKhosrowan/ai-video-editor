# Export profiles (brand presets)

A profile bundles a channel's export settings: logo watermark (file, position, size, opacity, margin), intro/outro,
music defaults, captions font + direction, theme, channel name/handle, end screen, quality, resolution, output folder.

| Built-in | For | Logo | Theme | Captions |
|---|---|---|---|---|
| **Mazda Podcast** | English videos | gold flame-crest M (`assets/logos/mazda-media-512.png`) | `mazda-media` | LTR, Inter |
| **Khordegir** | Persian / Farsi videos | **not set yet** — no Khordegir channel logo is in the repo; set yours with Export → Profile → Logo… (or `khordegir profiles --set-logo khordegir FILE`). Until then its watermark stays off — it never borrows the Mazda logo. | `khordegir-dark` | RTL, Vazirmatn |
| **Sleep Stories** | English "history stories for sleep" (slow, ~2 h narration). Pick it by hand; it is never chosen automatically by language. | not set yet (watermark off) | default | LTR, Inter. Background music **on** with the `sleep` preset: calm piano bed `sleep-relaxing-piano` at a constant ~-30 LUFS (level -14, no ducking), 5 s fade-in, 10 s fade-out, 8 s loop crossfades. Licences and credit lines: `khordegir/assets/music/MUSIC-LICENSES.md` |

**Which profile** — the project's choice (Export → Profile, remembered per project) → else **Auto** from the video's
language: `language:` in video.yaml if set, else detected from the narration (share of Persian/Arabic-script letters vs
Latin). The badge says why: *Auto: Khordegir (detected Persian)*. The language → profile map is editable (Export →
Profile → Language → profile, or Preferences → Profiles with add / forget / reset to defaults;
`khordegir profiles --map fa=khordegir`).

**Layers** — your global Studio settings ⊕ the profile ⊕ this project's own changes. A setting you change on the Export
page while a profile is active is remembered for this project only; **Reset to profile** forgets those. A profile value
still at its default never masks your own setting, and logo on/off stays your choice (a profile only switches it off
when it has no logo file).

**Quality** — every profile defaults to **Upload (smaller, same look)** (`exportQuality: "upload"`, see
[export-quality.md](export-quality.md)); set Best / High / Smaller on a profile to make that its choice. A profile saved
before the Upload level existed stored the old default `high` without a choice behind it: it reads as the new default
(profiles saved since carry `x-qualityV` and keep exactly what you set).

**Manage** — create (Duplicate), Rename, Delete (not the built-ins; edit or duplicate them), Export JSON / Import JSON.
Stored in `~/.khordegir/profiles.json` (schema 1; keys added later get their defaults when an older file is read).

**CLI** — `khordegir finish … --profile auto|<id>|none` (default auto: the profile's logo is used when `--logo` is not
given); `khordegir profiles` (list), `--detect PROJECT`, `--use ID --project P`, `--map LANG=ID`, `--set-logo ID FILE`,
`--duplicate ID NAME`, `--rename ID NAME`, `--delete ID`, `--export ID`, `--import FILE`.

Tests: `tests/test_export_profiles.py`.
