# Weak, filtered internet (Iran, VPN, a saturated uplink)

Every network operation in Khordegir Studio goes through one resilient layer: `khordegir/net.py` (Python) and
`lib/resilientNet.js` (Node). It is designed for the worst common case: the line is filtered and goes through a VPN,
and the same line is busy **uploading a video**, so the uplink is saturated, ACKs and requests are delayed by seconds,
and downloads trickle at a few KB/s with pauses of a minute or more and dropped connections.

## The rules

| Rule | How |
|---|---|
| **Slow is not dead** | A transfer is only "stalled" when *no byte at all* arrived for the stall limit: 120 s at first, then adaptive — 4 × the longest pause that was later followed by data (up to 15 min). git's `http.lowSpeedLimit` is 1 byte/s, so curl never aborts a trickle. There is no total-time limit on a moving transfer. |
| **Retry, don't report** | Drops, stalls, timeouts, 408/429/5xx: exponential backoff with jitter (2, 4, 8 … s, max 60 s), 6 tries per step; the count starts over whenever a try made progress. `Retry-After` is honoured. Only idempotent requests are retried (GET, PUT of an upload chunk, git fetch/push); a POST is retried only when it never reached the server. |
| **Keep what arrived** | Downloads continue from `<file>.part` with HTTP Range (across Retry and app restarts) and are verified (size, SHA-256, git blob id) before they are moved into place atomically. Uploads use resumable sessions. |
| **Small and few** | 1 connection by default (2 only while the line is healthy), adaptive chunk sizes (YouTube upload chunks follow the measured rate: 256 KiB … 8 MiB, aiming at ~30 s per chunk), so a drop costs little and the updater does not fight an upload. |
| **Gentle mode** | Low CPU / disk priority for child processes (git), one connection, an optional rate cap; pause and resume at any time. |
| **Proxies** | `HTTPS_PROXY` / `HTTP_PROXY` / `ALL_PROXY` / `NO_PROXY` and git's `http.proxy` are honoured (SOCKS proxies are used by git/curl; plain Python HTTP then goes direct). Loopback is never proxied. |

Settings live in `~/.khordegir/net.json` (or environment variables): `stall_secs` (`KHORDEGIR_NET_STALL`),
`attempts` (`KHORDEGIR_NET_ATTEMPTS`), `gentle` (`KHORDEGIR_NET_GENTLE`), `gentle_rate` (bytes/s), `max_conns`,
`mirror` (`KHORDEGIR_UPDATE_MIRROR`: a git URL to update from instead of GitHub), `api_base` / `raw_base`
(a GitHub API / raw mirror), `archive_fallback`. `POST /live/update/net` changes them from the Studio.

## The updater (Help → Update…)

1. **Already here?** If the announced commit is already on this computer (`git cat-file -e <sha>^{commit}`), nothing is
   downloaded: the pointers move locally. (Before: the dialog said “everything is already downloaded — only refreshing
   the branch pointers” and then ran a full `git fetch origin` of *every* branch, which died with `fatal: early EOF`.)
2. **git, only what is needed**: `git fetch --no-tags origin +refs/heads/master:refs/remotes/origin/master`
   (protocol v2), then over HTTP/1.1, then by commit id. Never other branches, never tags.
3. **Small steps**: the new commits a few at a time (oldest first); each finished step is kept, so a drop costs one
   step — git throws a cut-off pack away, small steps make that cheap.
4. **File by file** over HTTPS: the GitHub compare API lists the changed files (the trees API when there are more than
   300 or the history is not linear); each file is downloaded on its own from raw.githubusercontent.com (Range-resumable,
   checked against its git blob id) and stored as a git object. The new tree is assembled in a private index and must
   be *exactly* the tree of the announced commit — a complete cryptographic check — before anything changes. The commit
   is recreated locally (same files, same message) as a stand-in; when the real commit later arrives by git, the branch
   switches to it (same files, nothing changes on disk).
5. **Archive** (optional, `archive_fallback`): one resumable tarball, checked the same way.

The error appears only after every method failed, and says that what arrived is kept. Nothing in the working tree or on
a branch changes before Installing: downloads land in `.git/khordegir-update/` and in git's object store (invisible).
Your uncommitted changes are put aside and back as before.

**Pause / Resume** (while downloading) and **Download in background** (gentle: low priority, one connection, pausable;
you keep working and press **Install now** — and later Restart — when you choose). The dialog shows the method and the
attempt: “Weak connection, retrying (attempt 3/6) in 8 s…”, “Switching to file-by-file download…”, “File by file: 7 of
12 files · 40 KB · 3.2 KB/s”.

## Tests

`tests/flaky_net.py` is a TCP proxy that drops, stalls, truncates and throttles connections from a seeded RNG, plus a
git smart-HTTP server (`git http-backend`) and a fake GitHub (API + raw files) built from a bare repository.
`tests/test_net.py` covers the shared layer; `tests/test_update_resilient.py` runs real updates through the proxy,
including the **throttled** profile (2–5 KB/s, 2–5 s latency, pauses of 60–75 s, drops). The suite runs that profile
time-scaled (×0.1); `KHORDEGIR_SLOW_NET_TESTS=1 python3 -m pytest tests/test_update_resilient.py -k throttled` runs it in
real time.
