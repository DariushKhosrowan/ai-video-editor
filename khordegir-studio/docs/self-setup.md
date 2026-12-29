# Khordegir Studio sets itself up

**Just run `python3 -m khordegir live`** (from `khordegir-studio/`) — it sets itself up. After a `git pull` there is
nothing else to type.

What happens (`khordegir/autosetup.py`, `khordegir/browser.py`):

1. **Python environment.** On Ubuntu/Debian the system Python is PEP 668 "externally managed", so `pip install` fails
   there. `python3 -m khordegir …` re-runs itself in `<repo>/.venv/bin/python` when that exists. When it does not and a
   package is missing (`live`, `studio`, `setup`, `finish`, …), it is created first with `--system-site-packages`.
   `KHORDEGIR_NO_VENV=1` opts out, `KHORDEGIR_VENV=/path` picks another venv. (`KHORDEGIR_VENV_ACTIVE` guards against loops.)
2. **Background setup on start.** `khordegir live` / `studio` checks every item and installs what is missing in a
   background thread — the Studio is usable at once and shows a banner bottom-right
   ("Setting up offline English dictionary… 40%" → "Ready"; on failure: the fix per item + Retry).
   - Python packages: `wn`, `piper-tts`, `playwright`, `PyYAML` (pip with `--retries 5 --timeout 60`; one blocked
     package does not stop the others).
   - Then in parallel: Chromium for Playwright (`playwright install chromium chromium-headless-shell`), the offline
     dictionary (WordNet + CMUdict + simple definitions + picture index, ~34 MB) and the Piper voice (63 MB). Each download is retried 3× with backoff.
   - The dictionary popup and 🔊 Read say "Installing…" meanwhile, and work as soon as their item is ready — no
     restart (the dictionary and TTS caches are reset after the install).
   - `--no-setup` (or `KHORDEGIR_NO_AUTOSETUP=1`) skips this.
3. **Port in use.** If a Khordegir Studio already answers on the port, the command prints its URL (opens it with
   `--open` / `studio`) and exits 0. If another program holds the port, the next free port is used
   (`--strict-port` to fail instead).
4. **Finish → MP4 / stills / render.** If Playwright's Chromium build is missing (it changes with every Playwright
   version), it runs `<python> -m playwright install chromium chromium-headless-shell` once (shown in the job log) and
   retries; if the download fails it uses a Chromium already on the PC (another `~/.cache/ms-playwright` build, the
   system `chromium`, or Google Chrome).

## One command, with a checklist

```bash
python3 -m khordegir setup            # idempotent; ✓/✗ per item with the fix
python3 -m khordegir setup --check    # only report
python3 -m khordegir setup --no-voice --no-browser
```

`bash install.sh` and `bash desktop/install-linux.sh` run `khordegir setup` too; the desktop app's Studio server does
the background setup on every start.

## Manual fallback (slow or blocked downloads)

| Item | By hand |
|---|---|
| venv | `sudo apt install python3-venv && python3 -m venv --system-site-packages ~/Projects/ai-video-editor/.venv` |
| packages | `.venv/bin/python -m pip install wn piper-tts playwright PyYAML` — slow PyPI: `PIP_INDEX_URL=<mirror>` |
| Chromium | `.venv/bin/python -m playwright install chromium chromium-headless-shell` — blocked: `PLAYWRIGHT_DOWNLOAD_HOST=<mirror>`, or copy `~/.cache/ms-playwright` from another PC (same Playwright version) |
| dictionary | `python3 -m khordegir dictionary --install` (see [dictionary.md](dictionary.md)) |
| voice | `python3 -m khordegir voices --install`, or download `en_US-lessac-medium.onnx` + `.onnx.json` elsewhere and `python3 -m khordegir voices --from <folder>` (see [offline-reader.md](offline-reader.md)) |
