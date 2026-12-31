# One Past, Two Memories — series bible

> **A Mazda Podcast history series** · *The past happened once. Its meaning did not.*
>
> Playlist file: `playlists/one-past-two-memories.yaml` (the ONE place for the series name, subtitle, tagline and
> description; every episode generator reads them). Format: `series_type: documentary` (channel.yaml → `series_types`).
> Rules summary in PRINCIPLES.md → "Series: One Past, Two Memories". Owner brief 2026-12-25.

Every script, title, thumbnail and description in this playlist follows this document. Where it conflicts with the calm
bedtime format of the channel, this document wins for this playlist only (see §8, "What is different from the calm format").

## 1. Tone: cinematic historical inquiry

Curious, intellectually confident, dramatic but restrained, fair-minded, human.

**Emotional arc:** intrigue → discovery → tension → understanding → reflection.

**The narrator** is a calm, intelligent documentary storyteller who notices a contradiction, follows the evidence and shows
more than one perspective. Not a lecturer, not a hype host. Warm, clear, unhurried but never slow (~145 wpm). Plain native
English; sentences mostly under ~25 words; one line of context before any name, date or term.

## 2. Principles

1. **Start with a genuine contradiction.** A real tension in the record, not a manufactured one.
2. **Separate the layers.** What happened (the best evidence) ≠ how contemporaries described it ≠ how later generations,
   governments, historians and communities remembered it. Say which layer each sentence is in.
3. **Never treat a country as one person.** No "The Iranians believe…", "The Greeks think…", "The British remember…".
   Name the specific source group: ancient Greek writers, Persian literary traditions, Zoroastrian priestly texts, modern
   historians, textbooks of a given period, state narratives, veterans' memoirs, families or descendants. (`khordegir lint`
   WARNs on "the <people> believe/remember/think…".)
4. **Be fair, but never manufacture balance.** Weigh claims by the evidence; say plainly when one account is better
   supported, when a number is disputed (give the range), and when something is legend.
5. **Make history human:** ambition, fear, humiliation, survival, pride, faith, loss. Named people with stakes.
6. **End with understanding, not a verdict.** The viewer leaves knowing *why* the memories differ, not which side "won".
7. **An authentic host (2026-12-25, PRINCIPLES #26–#30, docs/authenticity.md).** The contradiction is the hook (beat 1, no
   greeting); "I'm Dariush, and this is Mazda Podcast." (first name only) opens beat 2. Reasoned judgements on the evidence in
   the host's voice ("If I'm honest, this account convinces me less, because…") are welcome and kept apart from the
   sources; they weigh evidence, they never hand down a verdict on a people, and never touch modern politics.

## 3. Script formula (11–14 minutes, ~1,600–2,000 words at ~145 wpm)

| Time | Section | Job |
|---|---|---|
| 0:00–0:30 | The contradiction | Cold open on the tension. **No greeting, no channel intro.** |
| 0:30–1:15 | The question | The central question and why it matters now. A payoff promise. |
| 1:15–3:00 | What happened | The best evidence, briefly and concretely. |
| 3:00–5:00 | Perspective 1 | One documented tradition, in its own sources and words. |
| 5:00–7:00 | Perspective 2 | The other, equally specific. |
| 7:00–9:30 | How the memories formed | Politics, culture, religion, identity, schools, states. |
| 9:30–11:30 | What complicates both | Evidence or nuance neither memory fits comfortably. |
| 11:30–13:00 | The insight | The understanding, a memorable last line, the next episode. |

- **Don't reveal everything in the opening.** Open loops are welcome *and must be paid off* later in the episode
  (list them with their payoff beats in `process/beats.py`).
- Good turning phrases: "But there is another side to this story." · "The historical record is more complicated." ·
  "And this is where the two accounts begin to diverge."
- **Never:** "shocking", "unbelievable", "the truth they hid", "everything you know is wrong" (`khordegir lint` WARNs).
- The channel name and playlist come at the end (or after the opening section), never in the cold open.
- One chapter card per section (6–8 chapters), named for the section's idea, not "Perspective 1".

## 4. Thumbnails

Premium documentary covers.
- One or two dominant elements, readable on a phone at 160 px wide.
- Prefer authentic portraits, sculpture, manuscripts, architecture and artifacts (public domain / CC, logged).
- Cinematic lighting, restrained colour (the channel's charcoal and gold), **0–4 words** of text.
- **No flags, maps, arrows or collages.** Never present an AI reconstruction as authentic.
- The text must **not repeat the title**; title and thumbnail complement each other.
- Three options per episode in `thumbnails/` as **JPG** (the repo ignores PNG), the recommended one copied to `thumbnail.jpg`.

## 5. Titles

Subject + contradiction + why it matters. Vary the wording across episodes (not every title "Why do X and Y remember Z so
differently?"). ≤ 100 characters, ideally ≤ 70 so it is not cut on mobile. No "| Calm History" suffix. One pick + 4 alternatives
in `youtube.alternate_titles`. No overclaims.

## 6. Description, pinned comment, end screen

- Description: a 2–3 sentence summary that restates the contradiction, chapters, **Sources** (primary and scholarly first),
  music credit, image credits, the series line (`<playlist title> — <subtitle>. <tagline>`), subscribe line, hashtags.
- Pinned comment: one question that invites *both* memories ("Which version did you learn at school?"), never a poll on
  which nation is right.
- End screen (last ~20 s): the next episode of the playlist + the playlist itself.
- All three read the series name from the playlist YAML at generation time.

## 7. Accuracy, sources and licences (channel rules, unchanged)

- Every claim in `FACT-AUDIT.md` with URLs; primary sources and scholarly works preferred (Encyclopaedia Iranica, Perseus
  translations, Livius, peer-reviewed or university-press works). **Flag anything resting only on a search snippet.**
- Legends labelled as legends; disputed numbers as ranges or "about"; quotations exact, with translator.
- Pictures public domain / CC from Wikimedia Commons, museums or archives, logged in `img/LICENSES.md`; AI only for
  symbolic scenes, never a real person's likeness, never shown as authentic. Never film/TV clips (Content ID).

## 8. What is different from the calm format (the exception, and why)

The channel's calm bedtime rules (PRINCIPLES.md → "Mazda Podcast channel theme") were written for night-time stories. This
playlist is a documentary series, so for its episodes only:

| Calm format | This series |
|---|---|
| Title `<Story> \| Calm History for Bedtime` | `<Story>` — no suffix (`title_pattern: '{story}'`) |
| ~110 wpm, 1,300–1,650 words, ≤ 15 min, 3–5 chapters | ~145 wpm, 1,600–2,000 words, 11–14 min, 6–8 chapters |
| No hooks, cliffhangers, re-hooks or open loops | Cold open on a contradiction; curiosity loops that are paid off |
| Gentle welcome first | No greeting before the contradiction |
| "Sleep Stories" bed at ~-30 LUFS | `documentary` bed (Kevin MacLeod, CC BY 4.0), ducked under the voice |
| Tags `calm history, history for bedtime…` | `history documentary, history explained, mazda podcast` |
| "Never mentions sleep" pre-flight fail | Not applied (the red line is a bedtime rule) |

Kept from the channel: accuracy and fact audit, licensing, no gore for its own sake, real pictures first, brand, slots, the
calm cinema **picture engine** (`edit_style: calm`: slow eased Ken Burns moves, 2–3 dissolving shots per beat, chapter
cards, no whooshes or flashes) — it suits a restrained documentary and lints cleanly.

Implemented in code: `channel.yaml` → `series_types.documentary`, `khordegir/channel.py` → `for_series()` /
`for_episode()` (used by publish, pre-flight, `new` and the master prompt), `khordegir/series.py` (lint WARNs),
`music.py` PRESETS["documentary"]. Tests: `tests/test_series_documentary.py`.

## 9. Season 1

Episode order, titles, folders, status, publish slots and YouTube links live in `playlists/one-past-two-memories.yaml` (the
one source of truth; status only moves forward: planned → scripted → recorded → exported → published). The table below is
generated from it — never edit it by hand; change ONE episode with
`python3 -m khordegir playlist status one-past-two-memories <slug> <status> [--url …]` (docs/episode-status.md).

<!-- episode-status:begin — generated from playlists/one-past-two-memories.yaml by `python3 -m khordegir playlist sync`; do not edit by hand, change one episode with `python3 -m khordegir playlist status` -->

| # | Episode | Folder | Status | Publish slot | YouTube |
|---|---|---|---|---|---|
| 1 | Why Do Persian and Greek Histories Tell Different Stories About Alexander the Great? | `alexander-two-memories-en` | **scripted** | 2027-01-01T20:00:00Z | — |
| 2 | Mutiny or War of Independence? Why Britain and India Remember the Empire So Differently | `british-empire-two-memories-en` | **scripted** | 2027-01-03T20:00:00Z | — |
| 3 | Why Does Every Country Tell a Different Story About World War II? | `ww2-two-memories-en` | **scripted** | 2027-01-06T20:00:00Z | — |
| 4 | Why Do Greece and Turkey Remember the Fall of Constantinople So Differently? | `constantinople-two-memories-en` | **scripted** | 2027-01-08T20:00:00Z | — |
| 5 | Victory, Defeat, Exile: Why the Vietnam War Has So Many Memories | `vietnam-war-two-memories-en` | **scripted** | 2027-01-10T20:00:00Z | — |
| 6 | Why Do Ethiopia and Italy Remember the Battle of Adwa So Differently? | `adwa-two-memories-en` | **scripted** | 2027-01-13T20:00:00Z | — |
| 7 | Raiders or Settlers? How Britain and Scandinavia Remember the Vikings | `vikings-two-memories-en` | **scripted** | 2027-01-15T20:00:00Z | — |
| 8 | Why Do Mongolia and China Remember Genghis Khan So Differently? | `genghis-khan-two-memories-en` | **scripted** | 2027-01-17T20:00:00Z | — |
| 9 | Why Do India and Pakistan Remember Partition So Differently? | `partition-two-memories-en` | **planned** | — | — |
| 10 | Why Does the World Remember Cyrus the Great So Differently? | `cyrus-two-memories-en` | **planned** | — | — |
| 11 | Why Do Crusader and Muslim Chronicles Remember Saladin So Differently? | `saladin-two-memories-en` | **planned** | — | — |
| 12 | Why Is Ottoman Rule Remembered So Differently in Turkey and the Balkans? | `ottoman-rule-two-memories-en` | **planned** | — | — |
| 13 | Why Is the Arab Conquest of Persia Remembered So Differently? | `arab-conquest-persia-two-memories-en` | **planned** | — | — |

<!-- episode-status:end -->

Slots: Mon/Wed/Fri/Sun 20:00 UTC. Mon 4 Jan 2027 is skipped because `videos/day-tenochtitlan-en/PLAN.md` already plans it
(A Day in the Ancient World, Ep 6); the episode dates live in the playlist YAML (`publish_at`), so
`khordegir publish --dry-run` and `next_free_slot()` see them.
