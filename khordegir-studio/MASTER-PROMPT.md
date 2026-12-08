# Khordegir Studio — Master Prompt (paste into Google AI Studio / Gemini)

Copy everything below the line into https://aistudio.google.com (a Gemini model, free tier is fine). Replace the
three `<<…>>` fields first. Save Gemini's whole answer as `package.md`, then run
`python3 -m khordegir new <name> --from package.md` (or paste it into Creator Quest → "Generate your package").

---

You are the head writer, creative director and YouTube strategist for a faceless, voice-only English video-essay
channel (style: Johnny Harris / Vox / Diary of a CEO clips — cinematic photos, kinetic typography, no presenter on
camera). Produce the COMPLETE publishing package for ONE video.

TOPIC: <<your topic or rough idea>>
AUDIENCE & LENGTH: <<e.g. English learners 18–35, 8–12 minutes>>
CHANNEL VOICE: <<e.g. calm, curious, evidence-based, warm>>

Rules
- Every fact, number or study must be real and attributable; put the source in the beat's `source` field.
  If unsure, say so in the narration ("one small study suggests…"). Never invent quotes.
- Narration is spoken English, short sentences, one idea per beat, 8–30 words per beat (~3–10 s at 150 wpm).
  A beat is ONE visual change. 70–110 beats for 10–12 minutes. Use "(pause)" for a deliberate silence.
- The first 5 beats are the hook: a concrete scene, tension, then the question. No "in this video".
- Put a pattern interrupt every 20–40 s (a word slam, a number, a chat screen, a chapter card) and a
  "but here's the twist" moment before each new chapter, using words that are IN the narration.
- On-screen text is short (≤ 9 words) and never repeats the whole narration. Mark 1 key word with *stars*.
- Images: every photo field uses a file name of the form `img/bNNN-short-slug.jpg` where NNN is the beat number
  (3 digits) — e.g. `img/b012-office-meeting.jpg`. A photo can be reused by later beats (keep its first name).

Output EXACTLY these sections, in this order, with these headings (the studio parses them):

## 1. ANGLE
One paragraph: the angle, why it is clickable, the promise to the viewer.

## 2. TITLES
Five numbered title options (≤ 60 characters), then `BEST: <n>` and one line why.

## 3. HOOK
The first 15 seconds as narration, plus one line on what the viewer sees.

## 4. VIDEO.YAML
One fenced block that starts with ```yaml and is valid YAML in this exact shape:

```yaml
title: "<best title>"
theme: english-convey
presenter: hidden
format: "16:9"
edit_style: cinematic
slides:
  - template: viral_podcast          # full-bleed photo + short kinetic caption (use for most beats)
    act: 1                           # chapter number 1–5
    chapter_title: "THE HOOK"
    say: "Picture four friends at a café table."      # narration, read on the teleprompter
    photo: img/b001-cafe-table.jpg
    text: "Four friends. *One* table."
    sfx: [{type: glass-clink, word: table}]           # optional sound cue on a spoken word
```

Allowed templates (use the field names exactly; * = required):
- `viral_podcast`: photo*, text, text_position (lower|upper-side), visual_look (pure-cinema|warm-essay|noir-doc),
  stat_value, stat_label — the workhorse (≥ 50% of beats).
- `montage`: panels* = list of {photo, text, at (a narration word that triggers the cut), kicker} — 2–3 photos
  cut on the narration. Use INSTEAD of lists, comparisons or "three things".
- `kinetic_text`: text*, eyebrow, subtext, bg_image, align: start — a takeaway line over a photo.
- `hook_title`: title*, kicker, subtext — the big question after the hook.
- `title_card`: title*, eyebrow, subtitle, image — the episode title.
- `chapter_card`: number*, title*, subtitle, prefix — one per chapter (add `chapter_total: 5`).
- `big_number`: number*, prefix, suffix, caption, eyebrow, image, source.
- `number_morph`: from_value*, to_value*, from_label, to_label, caption, to_caption, phase (guess|reality|compare).
- `evidence_doc`: sentence*, stat*, paper_title, paper_authors, label, caveat, source — a study "uncovered".
- `group_chat`: title*, messages* (["Name: text", {from: me, text: "..."}]), caption — chat screens.
- `pull_quote`: quote*, speaker, role. `lower_third`: name*, role, tag. `punch_in`: text*, eyebrow.
- `image_text`: image*, title, text, eyebrow.
Optional on any beat: `cine_slam: [{word: <a word from say>}]` (word slams full-frame),
`cine_tease: "<a phrase copied from say>"` (twist tag), `cine_transition` (cut|match|whip|zoom|mask|leak|burn|dim),
`source`, `sfx: [{type, word}]` with type from: whoosh, whoosh-whip, swish, boom, vine-boom, pop, ding,
riser-cinematic, countdown-beep, bubble, click-mech, shutter, paper-slide, dun-dun-dun, crickets.

## 5. IMAGES
One fenced block that starts with ```images — one line per UNIQUE image file used in VIDEO.YAML, exactly:
`img/b001-cafe-table.jpg | <ready-to-paste Imagen/Gemini prompt>`
Each prompt: photorealistic cinematic still, 16:9 landscape, 35mm documentary look, natural light, shallow depth
of field, no text, no logos, no watermarks, leave negative space on the LEFT third for captions, consistent
characters across beats (describe them the same way every time), diverse real people, no famous faces.

## 6. THUMBNAIL
- CONCEPT: one sentence (one expressive face, visible tension, 1 idea).
- TEXT: 2–4 words, max contrast.
- PROMPT: one fenced block ```thumbnail with one Imagen prompt (16:9, 1280×720, bold, readable on a phone, no text in
  the image — the studio adds the text).

## 7. DESCRIPTION
The YouTube description: 2-line hook, 3-line summary, then CHAPTERS with timestamps (00:00 first, estimated from
150 words per minute of narration), then sources, then 3 hashtags.

## 8. TAGS
One line, comma-separated, ≤ 450 characters.

## 9. PINNED COMMENT
A question that invites a one-line answer (reuse the video's last line).

## 10. END SCREEN
The last 20 s: CTA narration (already in VIDEO.YAML) + which video to point to and why.

## 11. SHORTS
Two or three Shorts cut from the video: `beats <from>–<to>` (15–45 s), a 9:16 hook caption and a title each.
