# research/ HANDOFF — small-channel breakout research

Last run: 2027-01-01, branch `research/small-channel-breakouts` (merged to master). Start with [`README.md`](README.md).

## Done
- 36 verified breakout cases from channels < 50K subs (33 from 2025–2026) → `breakouts.yaml`, `small-channel-breakouts.md`.
- 57 entries in `channels.yaml`: 34 included (two channels have 2 cases each), 21 rejected with reasons (a few are grouped search-noise entries), 2 watchlist.
- 12 hook transcripts (`notes/transcripts/`), 4 thumbnail contact sheets (`notes/thumbnails/`), per-channel upload stats (`notes/channel-stats.md`).
- Patterns (`patterns.md`), episode scoring + recommended order + 5 new ideas (`history-on-trial-scoring.md`). Playlist order NOT changed.
- PRINCIPLES.md #39 (package.md cites ≥ 2 `research:` entries) + pointers in MASTER-PROMPT.md (viral packaging gate), top-level AGENTS.md and khordegir-studio/HANDOFF.md.

## Next (in priority order)
0. **Reconcile with the parallel research merged on master the same day** (`research/small-channel-breakouts/`: 129 debate outliers at ≥ 5× median, `truth-or-legend.md`, the new *Truth or Legend* playlist, PRINCIPLES #38). Dedupe channels that appear in both, and add its small channels to `channels.yaml` (included/rejected) so there is one list of channels.
1. **Lint check for #39** (not built): in `khordegir/debate.py` → `packaging_issues`, WARN when a debate-format package.md has fewer than 2
   `research:<key>` references or cites a key not in `research/breakouts.yaml`. Update `tests/test_debate.py` → `GOOD_PACKAGE` to include two keys.
2. Hooks for the 6 cases whose transcript fetch was blocked (kiqiQzn12rc, BXyq_5Tx80A, RZ_0uI3DGB0, TfEYb9B4ovc, aFq2rs_CJdw, 3iKmAeo5OcU) — retry the
   transcript tool or watch the first 15 s in a browser.
3. Verify the watchlist: "What IRAN Looked Like 2,500 Years Ago Before It Burned" (-tvrr0dbBeA, collaboration channel — read both channels' subs);
   Cultures Decoded (re-check after 30 days).
4. Leads not yet verified on YouTube: Agent Flappy "Every US President's Death Explained" (reported 7.1M), Bedtime Republic, Historia Militum's
   earlier 2.5M video, Masticka long-form, the Reddit "one niche gets 50x" channel.
5. Before each History on Trial episode: re-run `tools/compete.py` for its topic and add the date to the scoring table.
6. After each episode is published: record our own 7/28-day views and subs (add an `our_results:` list to `breakouts.yaml`) so we learn
   which patterns work for *this* channel with an on-camera host.

## How to continue
- Tools: `research/tools/` (run from that folder; they read/write JSON next to them — copy outputs into `notes/raw/`).
  `yt.py video2 <id>` / `channel @handle` / `search "<q>"`. The YouTube player response is bot-walled from the sandbox; `video2` works.
- Adding a case or a reject: edit `CASES` / `REJECTED` in `tools/build_research.py`, run it from `khordegir-studio/`. Keep the criteria in README.md.
- Keep every number traceable to a YouTube page pulled on a stated date.

## Open questions (for the owner)
- Host face in thumbnails: none of the 36 thumbnails shows the channel's creator. Do we A/B test host-as-judge vs evidence-only thumbnails (YouTube "Test & compare")?
- Should the recommended order be adopted (300 next, then a Persians follow-up) — and should ideas A–E become planned episodes?
- Oswald: reframe as "The Magic Bullet on Trial" for November 2027, or drop?
- Exodus: comfortable with the comment heat of a faith topic before the channel has an audience?
