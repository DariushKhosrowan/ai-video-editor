# Updating Khordegir Studio (one click)

**Help → Update Khordegir Studio…** in the Studio, **App → Update Khordegir Studio…** in the desktop app, or:

```bash
python3 -m khordegir update --check      # fetch and list the new commits
python3 -m khordegir update              # update now
python3 -m khordegir update --rollback   # back to the version before the last update
python3 -m khordegir update --no-stash   # stop instead of putting uncommitted changes aside
```

An **Update available (n)** badge appears in the Studio's menu bar when GitHub has newer commits for this copy's branch
(checked when the Studio opens, at most every 30 minutes, and whenever the dialog opens). The code is
`khordegir-studio/khordegir/selfupdate.py`; the desktop app only adds the menu item and restarts itself
(`desktop/lib/update.js`).

## What happens

1. **Your work first.** Uncommitted changes (including new files) are put aside with `git stash push -u`
   (message `khordegir-update <time>`) and put back afterwards.
2. **Fetch** `origin` (90 s timeout). Offline → "could not reach GitHub … nothing was changed".
3. **Fast-forward only**: the current branch moves to `origin/<branch>` (or `origin/master` when the branch has no
   upstream). If this copy has commits of its own that are not on GitHub, nothing is changed and the message says so.
   A detached checkout or a merge/rebase in progress is refused.
4. **Only what changed is reinstalled**: `package.json` / `package-lock.json` → `npm install` at the repo root;
   `desktop/package*.json` → `npm install` in `desktop/`; `khordegir-studio/requirements*.txt` / `pyproject.toml` →
   `python -m khordegir setup`; JavaScript changes → `npm run build` (the syntax check).
5. **Rollback**: if an install or the build fails, the checkout goes back to the previous commit
   (`git reset --keep`), the previous dependencies are reinstalled, and your stashed work is put back.
6. **Your changes back**: `git stash apply`. If they clash with the update, the updated version stays and your changes
   remain in the stash (named in the message) — nothing is lost (`git stash list`, `git stash apply`).
7. **Restart and what changed**: the desktop app relaunches itself (refused while recording); in a browser the Studio
   server restarts and the page reloads. The next start shows the list of new commits once.

The installed AppImage / .deb is not a git checkout: it says so and is updated by installing the new release.
