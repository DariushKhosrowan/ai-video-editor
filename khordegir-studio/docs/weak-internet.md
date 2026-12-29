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

## Every network operation, and how it is protected

| Operation | Code | Protection |
|---|---|---|
| Update: newest commit id | `selfupdate.remote_head` (`git ls-remote`) | watched process (stall = silence only), 4 tries, HTTP/1.1 on later tries |
| Update: download | `update_fetch.obtain` | git (only that branch) → small steps → file-by-file (Range, blob + tree verified) → archive; every step retried; resumable across restarts |
| Update: list of changes | `selfupdate._gh_json` / `github_compare` | idempotent GET, retried; mirror via `api_base` |
| YouTube video upload | `youtube.upload_video` | resumable session (URI saved to `~/.khordegir/uploads/` before the first byte, so it survives an app / PC restart); after a drop it asks YouTube for the confirmed offset and continues from that byte; chunk size adapts to the uplink (256 KiB … 4 MiB, ~30 s per chunk); backoff + jitter; keeps trying while any byte is confirmed (45 min of no progress → stops, resumable); Pause / Resume between chunks |
| YouTube / Drive / OAuth API calls | `youtube.http` (`api`, `cloud_sync`, `youtube_setup`) | via `net.request`: GET / DELETE and token refreshes retried on drops / 429 / 5xx (`Retry-After` honoured); other POSTs sent once (never twice); stall limit, no total limit |
| YouTube statistics / analytics | `youtube_stats.urllib_transport` | `net.request`, GET + token retried |
| Wikimedia Commons API (licences) | `generate.commons_info` | `net.get_json`, retried |
| Picture downloads for a video | `generate` (`img-*` steps) → `steps.download` | Range resume (`.part`), size / SHA-256 checked, retried (count reset by progress) |
| AI pictures (Gemini) | `generate.ai_generate`; Node `lib/aiImageGenerator.js` | POST marked idempotent (no side effect): retried with backoff + jitter (`net.request` / `lib/resilientNet.js withRetry`) |
| Offline voice model (Piper), dictionary packs | `offline_tts`, `dictionary._fetch` → `steps.download` | Range resume, SHA-256 / size verified, retried |
| Dictionary pictures, Wiktionary recordings | `dictionary.cached_image`, `dictionary.pronunciation` | short retried GETs (popups never wait long), cached on disk; offline → the offline result |
| git push of build checkpoints | `autobuild._push` → `net.git_push` | retries with backoff + jitter, then HTTP/1.1, then a small `http.postBuffer` |
| `install.sh --update` | `git pull --rebase --no-tags` | 6 tries with growing waits, HTTP/1.1 after two, `lowSpeedLimit=1` |
| Python packages / Chromium | `autosetup` (`pip install`, `playwright install`) | pip `--retries 10 --timeout 120` (pip honours the proxy variables); the setup step is resumable and retried |
| Studio page ↔ local server, desktop app ↔ server | `fetch('/live/…')`, `desktop/lib/servers.js` | loopback only (never proxied) |
| Dictionary build tool | `tools/build_dictionary_v2.py` | maintainer-only offline build; its own retries — not used by the app |
