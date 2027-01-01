# research/ — what breaks out for SMALL history channels

**Purpose.** Inspiration for Asho History packaging comes **only from small-channel breakouts**: videos on channels under ~50K
subscribers (at upload) whose views reached **≥ 10x the channel's subscribers or ≥ 10x its typical views**. A big channel's ordinary hit
tells us about its fame; a small channel's outlier tells us the *idea, title and thumbnail* did the work (1of10's outlier method,
see `sources.md`). Long-form only; Shorts are excluded. History, historical debate / myth-busting, documentary explainers and close
neighbours (geography, religion-history).

## Files

| File | What it is |
|---|---|
| [`small-channel-breakouts.md`](small-channel-breakouts.md) | The readable case table (36 cases), verbatim hooks, subs-at-upload sources, per-case source links |
| [`breakouts.yaml`](breakouts.yaml) | The same cases, machine-readable — **cite these keys** |
| [`channels.yaml`](channels.yaml) | **Every** channel looked at — `included`, `rejected` (with the reason) or `watchlist` |
| [`patterns.md`](patterns.md) | Title / hook / thumbnail / topic formulas, length, packaging-before-script, what does NOT work — top 5 first |
| [`history-on-trial-scoring.md`](history-on-trial-scoring.md) | The 10 planned History on Trial episodes scored, a recommended order (recommendation only) and 5 new ideas with titles |
| [`sources.md`](sources.md) | Every URL used, and how much to trust it |
| [`HANDOFF.md`](HANDOFF.md) | What is done, what is next, how to continue, open questions |
| `notes/` | Raw material: `search-log.md`, `channel-stats.md` (per-channel upload views), `transcripts/` (12 auto-caption transcripts), `thumbnails/` (contact sheets), `raw/` (JSON scans, verified stats, competition scans, query lists) |
| `tools/` | The scripts that produced everything (`yt.py`, `scan.py`, `verify.py`, `compete.py`, `compete_ideas.py`, `build_research.py`) |

## Rule: every package.md cites at least 2 entries (PRINCIPLES.md #38)

Every new episode's `package.md` → `### TREND PROOF` (viral packaging gate, #36.1) cites **at least two** cases as `research:<key>`
(keys from `breakouts.yaml`), each with one line on what it borrows — the title shape, the hook move, the thumbnail idea or the topic
demand — and, where the episode enters a crowded topic, the competition line from `history-on-trial-scoring.md`. Example:

```
### TREND PROOF
- Peg: Netflix ordered the 300 prequel "Sparta" on 2026-12-04 — https://deadline.com/2026/12/300-prequel-series-zack-snyder-netflix-1237240767/
- research:accurate-history-spartans-look — "What did X ACTUALLY look like" + "THE MOVIE LIED" split thumbnail (1.5K subs → 379K)
- research:pliny-dodo — hook: state the belief, then "if you believe this, you have been lied to"
```

Borrow the **shape**, never the words or the image: verbatim clones in `channels.yaml` got 25 and 1,091 views.

## How to add entries

1. Find a candidate (1of10 / vidIQ outliers, r/NewTubers, or `python3 research/tools/scan.py <queries.txt> <out.json>` run from
   `research/tools/`; it prints channels < 60K subs with views ≥ 8x subs).
2. Verify on YouTube: add the video id to a list and run `python3 verify.py ids.txt out.json` (watch-page views/date, channel subs, median of
   the last 15 uploads). Save the JSON in `notes/raw/`.
3. Keep it only if: channel < ~50K subs at upload (today's count is an upper bound; note any source that gives the count at upload),
   views ≥ 10x subs **or** ≥ 10x the recent median, long-form, not a clip/re-upload/music, no clickbait lie.
4. Add it to `CASES` in `tools/build_research.py` (hook verbatim from the transcript if you can get one → `notes/transcripts/`; thumbnail
   described from the image; why it broke out; pattern tags; relevant episodes), or add a rejected/watchlist entry to `REJECTED` with the reason.
   Then run `python3 research/tools/build_research.py` from `khordegir-studio/` — it rewrites `breakouts.yaml`, `channels.yaml` and
   `small-channel-breakouts.md`. **Rejected channels are recorded too.**
5. If a new case changes a rule, update `patterns.md` and cite the key. Update `HANDOFF.md`. Commit and push.
