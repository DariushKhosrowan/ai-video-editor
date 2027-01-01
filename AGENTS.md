# Instructions for every developer and AI agent working in this repo

## 0. Work in phases, push after every phase — applies to every task

Every AI agent must split its task into small phases before starting. After each phase: run the relevant tests, commit, and push to the remote branch (open a draft PR after the first phase). Never keep more than one phase of work unpushed. Sandboxes can reset or corrupt; unpushed work is lost work.

- One phase = one feature or sub-feature. Run its tests, commit, `git push`, then start the next.
- Open the PR (draft) right after the first phase so the work is visible on GitHub.
- Same rule at the top of [khordegir-studio/PRINCIPLES.md](khordegir-studio/PRINCIPLES.md).
- **Owner rule (2027-01-01): Push after every step: commit and push each meaningful step immediately (WIP allowed) so no work is lost if a run ends; never end a run with unpushed commits.** Before reporting back, check that `git log origin/<branch>..HEAD` is empty.

## 1. Check known bugs first — before any other task

Read **[KNOWN-BUGS.md](KNOWN-BUGS.md)** at the start of every session. It lists the bugs the desktop app reported by
itself (crashes, uncaught errors, page and server error reports) that are still open, newest first, each linked to its
GitHub issue with the full stack trace.

- If your task touches code named in an open bug, fix that bug as part of the work (or say why not).
- Live view (fresher than the file): `gh issue list --label auto-crash --state open`
- When you fix one: add a test that fails without the fix, and put `Fixes #<issue>` in the commit / PR.

## 2. How the reporting works (do not bypass it)

- `desktop/lib/crashreport.js` files one GitHub issue per distinct bug (label `auto-crash`, deduplicated by
  `crash-sig`), comments on repeats, and opens a linked "regression" issue if a closed bug comes back.
- `.github/workflows/known-bugs.yml` + `scripts/known-bugs.mjs` regenerate `KNOWN-BUGS.md` whenever such an issue
  changes, and daily. Never edit `KNOWN-BUGS.md` by hand.
- On a user's machine the app sends reports with a token that has *Issues: read and write* on this repo, from
  `KHORDEGIR_GITHUB_TOKEN`, `~/.config/Khordegir Studio/github-token`, or `gh auth token`. Without one, reports wait
  in `~/.config/Khordegir Studio/crash-reports/pending/` and are sent on a later start. Opt out:
  `KHORDEGIR_CRASH_REPORT=0`.

## 3. Rules that keep known crash classes from coming back

- **Terminal output in the Electron main process goes through `desktop/lib/safeio.js`** (`safeio.out` / `safeio.err`).
  Never call `process.stdout.write`, `process.stderr.write` or `console.*` there: when the terminal that launched the
  app goes away, those fail asynchronously with `write EIO` / `EPIPE` and crash the app. `desktop/test/no-raw-stdio.test.js`
  fails the build if you do.
- Any long-lived stream you create (log files, sockets, child-process pipes) gets an `'error'` listener.
- Run `npm run desktop:test` before you push.

## 4. Video packaging research — read before planning or packaging any episode

Small-channel breakout research lives in **[khordegir-studio/research/](khordegir-studio/research/README.md)**: 36 verified cases
([breakouts.yaml](khordegir-studio/research/breakouts.yaml), [table](khordegir-studio/research/small-channel-breakouts.md)), every channel
looked at incl. rejects ([channels.yaml](khordegir-studio/research/channels.yaml)), [patterns](khordegir-studio/research/patterns.md),
the [History on Trial scoring](khordegir-studio/research/history-on-trial-scoring.md), [sources](khordegir-studio/research/sources.md),
raw notes in `research/notes/`, scripts in `research/tools/`, and its own [HANDOFF](khordegir-studio/research/HANDOFF.md) (what's next).
Rule (PRINCIPLES.md #39): every episode's `package.md` cites at least 2 `research:<key>` entries. Add new cases — and rejected channels — there.
