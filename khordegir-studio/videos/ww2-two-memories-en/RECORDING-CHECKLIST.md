# Recording checklist — Why Does Every Country Tell a Different Story About World War II?

One Past, Two Memories · Ep 3 · 1702 words · est. 12:12 at ~145 wpm

## Voice (series bible §1)
- [ ] Documentary storyteller: curious, confident, restrained. Not the bedtime voice; not a hype voice.
- [ ] ~145 wpm. Let the turning lines land ("But there is another side to this story.").
- [ ] Names: say them once slowly the first time (see the pronunciation notes in `process/beats.py`).
- [ ] Quotes are quotes: slightly slower, a breath before and after.

## Session
- [ ] `python3 -m khordegir live .` — teleprompter from `prompter/`.
- [ ] Record in one or two takes; retakes by beat number.
- [ ] Finish: `python3 -m khordegir finish <take> --music documentary`.
- [ ] Re-time the chapter stamps in the description from the take.

## Before publishing
- [ ] `python3 -m khordegir lint .` → 0 errors.
- [ ] `python3 -m khordegir publish videos/ww2-two-memories-en --dry-run` (slot, playlist, thumbnail, description).
- [ ] Slot: 2027-01-06T20:00:00Z (UTC). Add to the playlist One Past, Two Memories.
- [ ] Pin the pinned comment; set the end screen (next episode + playlist).
