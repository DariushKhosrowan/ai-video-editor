# Authentic host & variety (PRINCIPLES.md #26–#30)

YouTube demonetizes "reused" / "inauthentic" content: AI-recited encyclopedia scripts in a passive voice, the same
template every episode, the stock voice and pictures everyone else uses. Faceless is fine; generic is not. Mazda Podcast
answers with a real host (Dariush, the owner's own recorded voice), original angles, and variety in **form** — never in
the calm delivery and never in the strength of the hook.

Where the rules live (keep them in sync; tests check it):

| What | Where |
|---|---|
| Principles with good / bad examples | `PRINCIPLES.md` #26–#30 (+ the hook line in "Mazda Podcast channel theme") |
| Machine-readable rules, host, hook types, thresholds, checklist, About-text draft | `channel.yaml` → `authenticity:` (+ the hook rule in `rules:`) |
| What the script-writing AI reads | `MASTER-PROMPT.md` → "AUTHENTIC HOST" (generated from `khordegir/catalog.py` `AUTHENTIC_HOST_PROMPT`) and the channel context (`khordegir prompt --context`, `khordegir new`, Studio → Create → Copy master prompt): host, rules, checklist, PREVIOUS EPISODE |
| Lint | `khordegir/authenticity.py` (`authenticity_issues`), called by `khordegir lint` for calm-engine episodes (`edit_style: calm`, incl. One Past, Two Memories) |
| Tests | `tests/test_authenticity.py` |

## The rules in one screen

1. **Hook first, and strong.** The first sentence (first 3 s) is a startling true fact, a primary-source quote, a mystery
   question or a vivid high-stakes moment — powerful content, calm delivery. Never a greeting, a reflection or a bland
   setup. Hook types rotate; strength never does.
2. **Sign-on right after the hook, within ~30 s**, first name only: "I'm Dariush, and this is Mazda Podcast." (variations
   allowed). Never a surname, city or other personal detail; never before the hook.
3. **Active host.** About one gentle reflection or reasoned judgement every ~5 minutes (never more than ~one a minute),
   clearly apart from sourced fact. No modern-politics opinions, no invented personal experiences.
4. **Original synthesis.** An angle per episode (`authenticity.angle`) and at least one primary-source or lesser-known
   detail in FACT-AUDIT.md.
5. **Variety in form.** Hook type, title pattern, thumbnail composition and chapter structure differ from the previous
   episode.
6. **Own voice, own look.** The host's recorded voice on every published cut (TTS only for drafts, `draft: true`); real
   PD/CC archive first; one source picture in ≤ 2 episodes, one B-roll clip in ≤ 3; AI only symbolic, in the channel's look.
7. **Fewer, better.** The checklist in `channel.yaml` → `authenticity.checklist` before every publish.

Good hook + sign-on (calm voice):

> In 1691, the ruler of Japan asked a German doctor to dance for him. [pause] So he did. [pause] I'm Dariush, and this is Mazda Podcast.

Bad: "Welcome back to Mazda Podcast. Tonight, settle in for a calm story about Edo." (greeting first) · "Long ago, Japan
was a very different place." (bland) · "I've always found Japanese history fascinating." (reflection instead of the hook)
· "You WON'T BELIEVE what this shogun did!" (hype).

For One Past, Two Memories the series lint already WARNs when beat 1 names the channel: put the hook (the contradiction)
in beat 1 and the sign-on at the start of beat 2.

## video.yaml fields

```yaml
authenticity:
  opening: startling-fact          # startling-fact · source-quote · mystery-question · vivid-moment (+ contradiction in the documentary series)
  angle: "Why a city of paper and wood still feels close tonight"
  title_pattern: question-what     # optional; detected from the title when absent
youtube:
  thumbnail: {file: thumbnail.jpg, text: "DANCE FOR THE SHOGUN", composition: document}   # portrait · object · document · landscape · architecture · scene · detail
draft: true                        # only on a TTS draft cut — never on a published one
```

## Lint checks (WARN only — never ERROR, so older episodes still lint with 0 errors)

| Check | WARN when |
|---|---|
| hook | the first sentence of beat 1 is a greeting / channel intro, a host reflection, or a bland setup ("Long ago…") |
| sign-on | no "I'm Dariush…" line in the opening (~45 s window, target ~30 s); the sign-on comes before the hook; the narration says the surname (`checks.host_private`) |
| host voice | no first-person host line outside quotes (quoted primary sources never count; the sign-on and "join me" never count); fewer than one per ~5 min; more than ~one a minute |
| angle | no `authenticity.angle` |
| hook type | `authenticity.opening` missing or not in `opening_types`; the same as the previous episode's |
| title pattern | same pattern as the previous episode (`question-what`, `question-why`, `a-day-in`, `name-colon-subtitle`, `how-statement`, `the-phrase`, `statement`) |
| thumbnail | `youtube.thumbnail.composition` not in the list, or the same as the previous episode's |
| voice | a TTS / stock voice named in `voice` / `narrator` / `tts` / `podcast.voice` without `draft: true` |
| image reuse | a Commons source in this episode's `img/LICENSES.md` already in ≥ 2 other episodes (clips: ≥ 3) — the LICENSES logs of `videos/*/` are the channel-level reuse index |

**Previous episode** = the episode with the latest `youtube.publish_at` before this one's; when either has none, the
episode before it in its playlist. Thresholds live in `channel.yaml` → `authenticity.checks`.

## Channel identity

The About text is a draft in `channel.yaml` → `authenticity.channel_description_draft` (status: draft). No tool
publishes it. Once approved, paste it yourself: YouTube Studio → Customization → Basic info → Description.
