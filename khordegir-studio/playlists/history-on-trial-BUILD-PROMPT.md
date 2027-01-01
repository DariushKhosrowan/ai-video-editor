# History on Trial — episode build prompt (Asho History)

Paste this into a fresh agent session, replacing <EPISODE> with one `planned` row from `playlists/history-on-trial.yaml` (note: `oswald-act-alone-en` is already being built — pick another).

---

Build the Asho History debate episode **<EPISODE>** (slug and title from `khordegir-studio/playlists/history-on-trial.yaml`) in Khordegir Studio, then merge it to master.

Repo: github.com/DariushKhosrowan/ai-video-editor. Work in `khordegir-studio/` with `KHORDEGIR_NO_VENV=1`. First `git pull origin master`. Read PRINCIPLES.md (debate format, #26 face on camera, #35 Iran stance — Iran-related episodes only, #36 viral packaging gate, #37 perfect hook checklist, git rule), channel.yaml, MASTER-PROMPT.md (`python3 -m khordegir prompt --context`), docs/host-cam.md, docs/resumable-jobs.md. Use the finished `videos/shroud-of-turin-en` as the model.

1. Duplicate check: confirm no folder, branch or published video covers the same topic. Claim: `python3 -m khordegir autobuild claim <slug> --push`.
2. Script (12–20 min): hook = the contested claim in the first 3 s on camera, triggering an emotion and passing all 12 items of #37; "I'm Dariush, and this is Asho History." right after; both sides by 30–45 s; re-hook per chapter; subscribe nudge at 30–60%; verdict near the end on camera (historical question only); either/or closing question = pinned comment.
3. Package: packaging gate in package.md (evergreen demand proof citing ≥ 2 `research:<key>` small-channel cases — read research/patterns.md and research/history-on-trial-scoring.md first, PRINCIPLES #39, ≥10 scored titles → top 3 ≤60 chars, 3 thumbnail concepts 2–4 words with the host's real photo, 3 hook variants scored), FACT-AUDIT with sources, metadata.json, ≥3 Shorts, end screen with 2 videos, host_cam beats + filming list in HANDOFF.md.
4. Visuals: generate.yaml with real public-domain/CC pictures first; AI only for symbolic scenes; never an AI likeness of a real person. `python3 -m khordegir generate videos/<slug>`.
5. QA: `lint` and `lint --fit` 0/0, stills + contact sheet reviewed, `playlist check`, relevant tests.
6. Git: commit and push after EVERY step (`autobuild checkpoint <slug> --push`). Author "Dariush Khosrowan" <dariushkhosrowan@gmail.com>. Never commit node_modules/, package-lock.json, out/, image-needs.txt, .venv, __pycache__. No PRs. Finish: `autobuild release <slug>`, merge to master, `git push origin master`, set the playlist row to `scripted` with `python3 -m khordegir playlist status history-on-trial <slug> scripted`.
Guardrails: strongest sourced case for each side; no opinions on current politics or living leaders; never insult a nation, ethnicity or faith; advertiser-friendly.
