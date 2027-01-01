"""CLI entrypoint for Khordegir Studio (offline 127.0.0.1 & render-farm batch CLI)."""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import List, Optional

from .index import rebuild_index
from .mascot_lipsync import (
    analyze_audio,
    analyze_prosody,
    derive_prosody_path,
    write_calibration,
    write_prosody_track,
    write_viseme_track,
)
from .lint import format_issue, lint_video
from .presenter import PRESENTER_VALUES
from .puppet_schema import normalize_puppet_config
from .render import SUPPORTED_OUTPUT_FORMATS, render_project
from .rig_importer import import_svg_rig_file


def run_benchmark(duration_sec: float = 4.0, fps: int = 60) -> dict:
    """Run a reproducible offline benchmark of lipsync, prosody, and puppet schema normalization."""
    sr = 16000
    n_samples = int(sr * max(1.0, float(duration_sec)))
    with tempfile.TemporaryDirectory() as td:
        wav_path = Path(td) / "bench.wav"
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            frames = bytearray()
            for i in range(n_samples):
                t = i / sr
                env = 0.55 if (int(t * 2.5) % 2 == 0) else 0.02
                f0 = 155.0 + 45.0 * math.sin(2.0 * math.pi * 0.7 * t)
                s = env * (0.7 * math.sin(2.0 * math.pi * f0 * t) + 0.3 * math.sin(2.0 * math.pi * f0 * 2.0 * t))
                frames += struct.pack("<h", max(-32767, min(32767, int(s * 28000))))
            wf.writeframes(bytes(frames))

        t0 = time.perf_counter()
        v_track = analyze_audio(wav_path, text="سلام به همه! امروز درباره طراحی کاراکتر حرف می‌زنیم.", fps=fps)
        t_lip_ms = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        p_track = analyze_prosody(wav_path, fps=fps)
        t_pro_ms = (time.perf_counter() - t1) * 1000.0

        t2 = time.perf_counter()
        for _ in range(100):
            normalize_puppet_config({"preset": "dramatic", "scene": {"shot": "close-up", "lighting": "rim-light"}})
        t_schema_ms = (time.perf_counter() - t2) * 1000.0

    n_frames = len(v_track.get("frames") or [])
    return {
        "durationSec": round(float(duration_sec), 2),
        "fps": int(fps),
        "frames": n_frames,
        "lipsyncMs": round(t_lip_ms, 2),
        "prosodyMs": round(t_pro_ms, 2),
        "schema100xMs": round(t_schema_ms, 2),
        "msPerFrameTotal": round((t_lip_ms + t_pro_ms) / max(1, n_frames), 4),
        "prosodyFrames": len(p_track.get("frames") or []),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="khordegir", description="Khordegir Studio offline motion graphics CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_lip = sub.add_parser("lipsync", help="Analyze narration WAV/MP3 into deterministic viseme & prosody JSON tracks")
    p_lip.add_argument("audio", help="Input audio file (.wav, .mp3, .m4a, .ogg)")
    p_lip.add_argument("-o", "--out", help="Output viseme JSON path (default: <audio>.visemes.json)")
    p_lip.add_argument("--prosody-out", help="Optional prosody JSON path (default: sibling *.prosody.json)")
    p_lip.add_argument("-t", "--transcript", help="Optional transcript/phoneme timing JSON file")
    p_lip.add_argument("--text", help="Optional Persian/English narration text for offline Viterbi phoneme alignment")
    p_lip.add_argument("--calibration", help="Optional speaker calibration JSON file")
    p_lip.add_argument("--no-coarticulation", action="store_true", help="Disable coarticulation smoothing pass")
    p_lip.add_argument("--fps", type=int, default=30, help="Target frame rate (default: 30)")
    p_lip.add_argument("--min-hold", type=int, default=2, help="Minimum hold frames per viseme (default: 2)")

    p_pro = sub.add_parser("prosody", help="Analyze narration WAV/MP3 into deterministic prosody JSON (RMS, dB, F0, peaks)")
    p_pro.add_argument("audio", help="Input audio file (.wav, .mp3, .m4a, .ogg)")
    p_pro.add_argument("-o", "--out", help="Output prosody JSON path (default: <audio>.prosody.json)")
    p_pro.add_argument("--calibration", help="Optional speaker calibration JSON file")
    p_pro.add_argument("--fps", type=int, default=30, help="Target frame rate (default: 30)")

    p_cal = sub.add_parser("calibrate", help="Calibrate speaker vocal profile (median F0, loudness range, noise gate) from WAV/MP3")
    p_cal.add_argument("audio", help="Input ~10s calibration audio file (.wav, .mp3)")
    p_cal.add_argument("-o", "--out", help="Output calibration JSON path (default: <audio>.calibration.json)")
    p_cal.add_argument("--fps", type=int, default=30, help="Analysis frame rate (default: 30)")

    p_imp = sub.add_parser("import-rig", help="Import an SVG file and map named <g> layers to 18 puppet parts with auto-pivots")
    p_imp.add_argument("svg", help="Input SVG file path")
    p_imp.add_argument("-o", "--out", help="Optional output JSON path")
    p_imp.add_argument("--character", default="red_eagle", help="Base character ID (default: red_eagle)")

    p_idx = sub.add_parser("index", help="Regenerate templates/_index.js and themes/_list.js")
    p_idx.add_argument("--json", action="store_true", help="Print JSON summary")

    p_bench = sub.add_parser("benchmark", help="Run deterministic offline performance benchmark (60 fps lipsync + prosody + schema)")
    p_bench.add_argument("--duration", type=float, default=4.0, help="Synthetic audio length in seconds (default: 4.0)")
    p_bench.add_argument("--fps", type=int, default=60, help="Target FPS (default: 60)")

    p_scr = sub.add_parser("script", help="Write <project>/script.md: the whole narration as clean Markdown, easy to copy into an AI tool")
    p_scr.add_argument("project", nargs="?", default=".")
    p_hist = sub.add_parser("history", help="Historical scene system: validate a project's history: block + scenes and print its reproducibility fingerprint")
    p_hist.add_argument("project", nargs="?", default=".", help="Project directory containing video.yaml")
    p_hist.add_argument("--json", action="store_true", help="Print the full report as JSON")
    p_hist.add_argument("--expect", metavar="SHA256", help="Fail unless the fingerprint equals this value (reproducibility check)")
    p_lint = sub.add_parser("lint", help="Check a video.yaml project (templates, fields, images, markup, layouts) before building")
    p_lint.add_argument("folder", help="Project directory containing video.yaml")
    p_lint.add_argument("--strict", action="store_true", help="Treat WARN as failure too")
    p_lint.add_argument("--fit", action="store_true", help="Measure every slide on the stage first and warn where auto-fit had to shrink/cut text a lot")

    p_st = sub.add_parser("stills", help="Fast review: one settled PNG/JPEG per slide + contact-sheet.png + slides.pdf + layout QA report")
    p_st.add_argument("project", help="Project directory containing video.yaml")
    p_st.add_argument("-o", "--out", help="Output directory (default: <project>/out/stills)")
    p_st.add_argument("--presenter", choices=PRESENTER_VALUES, default=None, help="Override video.yaml presenter: visible | hidden (hide me: no camera box anywhere)")
    p_st.add_argument("--slide", default="", help="Comma-separated 1-based slide indices")
    p_st.add_argument("--png", action="store_true", help="Save PNG stills instead of JPEG")
    p_st.add_argument("--no-pdf", action="store_true", help="Skip slides.pdf")
    p_st.add_argument("--columns", type=int, default=6, help="Contact sheet columns (default 6)")
    _job_flags(p_st)
    p_sh = sub.add_parser("shorts", help="Vertical Shorts (9:16) from metadata.json's shorts beat ranges → out/shorts/short-N.mp4 (resumable per clip)")
    p_sh.add_argument("project", help="Project directory containing video.yaml + metadata.json")
    p_sh.add_argument("--short", default="", help="Comma-separated short numbers (default: all)")
    p_sh.add_argument("--format", dest="fmt", default="9:16", help="Format (default 9:16)")
    p_sh.add_argument("--fps", type=int, default=30)
    p_sh.add_argument("--end-frame", type=int, default=None, help="Render only the first N frames of each clip (quick check)")
    _job_flags(p_sh)
    p_gen = sub.add_parser("generate", help="Generate a project's pictures (Commons / URL / local / AI), licences, voice guide, lint and build from generate.yaml — resumable per beat")
    p_gen.add_argument("project", help="Project directory containing video.yaml (+ generate.yaml)")
    p_gen.add_argument("--build", choices=("stills", "render", "none"), default=None, help="What to build after lint (default: generate.yaml's build, else stills)")
    p_gen.add_argument("--tts", dest="tts", action="store_true", default=None, help="Also make the spoken guide track (offline voice)")
    p_gen.add_argument("--no-tts", dest="tts", action="store_false")
    p_gen.add_argument("--no-lint", dest="lint", action="store_false", default=None)
    p_gen.add_argument("--plan", action="store_true", help="Only show the steps and which of them would run")
    _job_flags(p_gen)
    p_ab = sub.add_parser("autobuild", help="Scheduled builds: claim a video branch, record its build state, and resume an interrupted build instead of starting over")
    p_ab.add_argument("action", choices=("status", "claim", "resume", "checkpoint", "release"), help="status: interrupted builds (local + claim branches) · claim SLUG · resume [SLUG] · checkpoint SLUG · release SLUG")
    p_ab.add_argument("slug", nargs="?", default=None)
    p_ab.add_argument("--repo", default=None, help="Git checkout (default: this repo)")
    p_ab.add_argument("--push", action="store_true", help="Push the claim branch after claim/checkpoint")
    p_ab.add_argument("--build", choices=("stills", "render", "none"), default=None)
    p_ab.add_argument("--json", action="store_true")

    p_reel = sub.add_parser("reel", help="Continuous cinematic edit: render a beat range back-to-back on one stage (real cross-transitions) + reel cue sheet")
    p_reel.add_argument("project", help="Project directory containing video.yaml")
    p_reel.add_argument("--from", dest="start", type=int, default=1, help="First beat (1-based)")
    p_reel.add_argument("--to", dest="end", type=int, default=0, help="Last beat (default: last)")
    p_reel.add_argument("-o", "--out", help="Output MP4 (default: <project>/out/reel-AA-BB.mp4)")
    p_reel.add_argument("--segments", help="Render per-beat segments into this folder (resumable / render-farm)")
    p_reel.add_argument("--beat", type=int, default=None, help="With --segments: render only this beat")
    p_reel.add_argument("--concat", action="store_true", help="With --segments: join existing segments into --out")
    p_reel.add_argument("--crf", type=int, default=21, help="x264 CRF of the final reel (default 21)")
    p_reel.add_argument("--cues-only", action="store_true", help="No frames: write the reel cue sheet (<out>.cues.txt) + edit list (<out>.edl.json)")

    p_img = sub.add_parser("images", help="List the image files a deck expects, which are missing, and place drop-ins (validated, cropped to 1920x1080)")
    p_img.add_argument("project", help="Project directory containing video.yaml")
    p_img.add_argument("--drop", default=None, help="Folder with new images saved under the expected names (default <project>/drop)")
    p_img.add_argument("--fit-existing", action="store_true", help="Also crop/resize files already in img/ to 1920x1080")
    p_img.add_argument("--json", action="store_true", help="Print the report as JSON")
    p_new = sub.add_parser("new", help="Create videos/<name>/ from a Master-Prompt package (Gemini answer to MASTER-PROMPT.md)")
    p_new.add_argument("name", nargs="?", default="", help="Folder name for the new video (slug); default: the next planned playlist episode")
    p_new.add_argument("--from", dest="src", default=None, help="package.md (Gemini's whole answer) or a bare video.yaml; "
                       "without it, writes videos/<slug>/PROMPT.md for the next planned playlist episode")
    p_new.add_argument("--playlist", default="", help="Take the next planned episode of this playlist (default: any)")
    p_new.add_argument("--videos", default="videos", help="Parent folder for projects (default ./videos)")
    p_new.add_argument("--force", action="store_true", help="Overwrite an existing video.yaml")
    p_cat = sub.add_parser("catalog", help="Write the style kit's catalog.json + video.schema.json (single source of truth); --freeze / --check the version lock")
    p_cat.add_argument("--style", default="viral-v2", help="Style kit name (default viral-v2; viral-v1 stays frozen)")
    p_cat.add_argument("--freeze", action="store_true", help="Record the current engine/template hashes as the style's lock")
    p_cat.add_argument("--check", action="store_true", help="Fail if an engine file changed since the style was frozen")
    p_cat.add_argument("--json", action="store_true", help="Print the catalog JSON")
    p_pr = sub.add_parser("prompt", help="Generate MASTER-PROMPT.md (and Creator Quest's copy) from the style catalog; --repair <folder> prints the lint-fix prompt")
    p_pr.add_argument("--style", default="viral-v2", help="Style kit name (default viral-v2 → MASTER-PROMPT.md; --style viral-v1 → MASTER-PROMPT-viral-v1.md)")
    p_pr.add_argument("-o", "--out", default=None, help="Output path (default khordegir-studio/MASTER-PROMPT.md + live_ui/quest.html)")
    p_pr.add_argument("--repair", default=None, metavar="FOLDER", help="Print the repair prompt with this project's lint errors")
    p_pr.add_argument("--context", action="store_true", help="Print the prompt with channel.yaml + playlists/ + the next planned episode filled in")
    p_pr.add_argument("--episode", default="", help="With --context: the episode slug to fill in (default: the next planned one)")
    p_raea = sub.add_parser("raea", help="Optional GPU backend: export the deck as a RAEA React/TypeScript composition (edit.tsx + public/); --render runs your own `raea` if installed")
    p_raea.add_argument("project", help="Project directory containing video.yaml")
    p_raea.add_argument("-o", "--out", default=None, help="Output folder (default <project>/out/raea)")
    p_raea.add_argument("--from", dest="start", type=int, default=1, help="First beat (1-based)")
    p_raea.add_argument("--to", dest="end", type=int, default=None, help="Last beat")
    p_raea.add_argument("--render", action="store_true", help="Also run `raea render edit.tsx` (needs RAEA installed; nothing else depends on it)")
    p_raea.add_argument("--frame", type=int, default=None, help="With --render: render only this frame to frame.png")
    p_gold = sub.add_parser("golden", help="Reproducibility check: rebuild the deck from video.yaml and compare with <project>/golden (steps, edit list, cues, frames)")
    p_gold.add_argument("project", help="Project directory containing video.yaml")
    p_gold.add_argument("--golden", default=None, help="Snapshot folder (default <project>/golden)")
    p_gold.add_argument("--update", action="store_true", help="Write the snapshot instead of comparing")
    p_gold.add_argument("--no-browser", action="store_true", help="Only compare steps.json (no Chromium)")
    p_live = sub.add_parser("live", help="Record live: studio stage (OBS) + your own teleprompter, synced by one keypress (Right/Space/PageDown)")
    p_live.add_argument("project", nargs="?", default=None, help="Project directory containing video.yaml (default: the project you had open last)")
    p_live.add_argument("--host", default="0.0.0.0", help="Bind address (default 0.0.0.0 so a phone on the same Wi-Fi can open the prompter)")
    p_live.add_argument("--port", type=int, default=8765, help="Port (default 8765)")
    p_live.add_argument("--open", action="store_true", help="Open the Studio in its own window on the high-performance (NVIDIA) GPU")
    p_live.add_argument("--no-setup", dest="auto_setup", action="store_false", help="Do not install missing parts in the background on start")
    p_live.add_argument("--strict-port", action="store_true", help="Fail instead of picking the next free port when --port is taken")
    p_stu = sub.add_parser("studio", help="Start the live server AND open the Studio in its own window on the NVIDIA GPU (same as live --open)")
    p_stu.add_argument("project", nargs="?", default=None, help="Project directory containing video.yaml (default: the project you had open last)")
    p_stu.add_argument("--host", default="0.0.0.0", help="Bind address (default 0.0.0.0)")
    p_stu.add_argument("--port", type=int, default=8765, help="Port (default 8765)")
    p_stu.add_argument("--no-setup", dest="auto_setup", action="store_false", help="Do not install missing parts in the background on start")
    p_stu.add_argument("--strict-port", action="store_true", help="Fail instead of picking the next free port when --port is taken")
    p_up = sub.add_parser("update", help="Update this copy from GitHub: stash your changes, fast-forward, reinstall what changed (--check / --rollback)")
    p_up.add_argument("--check", action="store_true", help="Only check for new commits (fetches) and list them")
    p_up.add_argument("--no-stash", action="store_true", help="Stop instead of putting uncommitted changes aside")
    p_up.add_argument("--branch", default=None, help="Update to origin/<branch> (default: the current branch's, else master)")
    p_up.add_argument("--rollback", action="store_true", help="Go back to the commit before the last update")
    p_up.add_argument("--download-only", action="store_true", help="Only download + verify the new version (install later)")
    p_up.add_argument("--gentle", action="store_true", help="Low priority, one connection (e.g. while a video uploads)")
    p_set = sub.add_parser("setup", help="Set everything up (idempotent): .venv, Python packages, Chromium for Finish, offline dictionary + voice; --check only reports")
    p_set.add_argument("--check", action="store_true", help="Only show the ✓/✗ checklist with a fix per item")
    p_set.add_argument("--no-voice", dest="voice", action="store_false", help="Skip the offline read-aloud voice (63 MB)")
    p_set.add_argument("--no-browser", dest="browser", action="store_false", help="Skip Chromium for Playwright (Finish → MP4)")
    p_set.add_argument("--progress", action="store_true", help="Print machine-readable progress lines (@@kh {json}) for the Studio")
    p_set.add_argument("--resume", action="store_true", help=argparse.SUPPRESS)  # setup always checks first: resume = run again
    p_set.add_argument("--restart", action="store_true", help=argparse.SUPPRESS)
    p_voi = sub.add_parser("voices", help="Offline read-aloud voice for the Studio's 🔊 Read: show status; --install downloads (or --from copies) the Piper English voice and test-speaks it")
    p_voi.add_argument("--install", action="store_true", help="Download en_US-lessac-medium (~63 MB) into ~/.cache/khordegir/piper once, then verify it")
    p_voi.add_argument("--from", dest="source", default=None, help="Copy the model from a folder or .onnx file instead of downloading (when Hugging Face is blocked)")
    p_voi.add_argument("--url", default=None, help="Download from this mirror base URL instead of Hugging Face")
    p_voi.add_argument("--say", default=None, help="Speak this text into a WAV file (voices-test.wav) to hear the voice")
    p_pm = sub.add_parser("prompter-model", help="Offline speech model for the camera-close prompter's voice follow (Vosk small model): show status; --install downloads it once (English 41 MB, Persian 53 MB)")
    p_pm.add_argument("--install", action="store_true", help="Download + unpack the small Vosk model into ~/.khordegir/models/vosk (md5 checked); runs offline afterwards")
    p_pm.add_argument("--lang", choices=["en", "fa"], default="en", help="Script language (default en)")
    p_pm.add_argument("--remove", action="store_true", help="Delete the downloaded model")
    p_dic = sub.add_parser("dictionary", help="Offline English dictionary for the Studio prompter (simple + WordNet definitions, pictures, synonyms, antonyms, IPA): show status; --install downloads the data once and verifies it")
    p_dic.add_argument("--install", action="store_true", help="Download WordNet + CMUdict + simple definitions + the picture index (English only) into ~/.cache/khordegir/dictionary, then verify")
    g_dic = p_dic.add_mutually_exclusive_group()
    g_dic.add_argument("--english-only", dest="with_persian", action="store_false", help="(default) Skip the Persian dictionaries and the translation model")
    g_dic.add_argument("--with-persian", dest="with_persian", action="store_true", help="Also install the English–Persian dictionaries and the Argos en→fa translator (~143 MB more)")
    p_dic.set_defaults(with_persian=False)
    p_dic.add_argument("--lookup", default=None, help="Look a word up (JSON)")
    p_dic.add_argument("--levels", action="store_true", help="Build (or rebuild) the Word Levels worlds from the installed dictionary now (the Studio otherwise builds them the first time Word Levels opens)")
    p_dic.add_argument("--translate", default=None, help="Translate this English text to Persian")
    p_gpu = sub.add_parser("gpu", help="Show the NVIDIA GPU, NVENC and power state; --prefer-nvidia makes Chrome/Edge use the NVIDIA GPU (Windows)")
    p_gpu.add_argument("--prefer-nvidia", action="store_true", help="Windows: set Chrome and Edge to 'High performance' in Settings → Display → Graphics")
    p_gpu.add_argument("--check", action="store_true", help="Detect the GPU encoders again (a real test encode each) and say what an export would use now and why")
    p_fin = sub.add_parser("finish", help="Studio recording (.webm from /studio Record) -> MP4; --rerender re-renders the slides crisp on the take's beat timings + your recorded audio")
    p_fin.add_argument("recording", help="recordings/<take>.webm (its <take>.beats.json sidecar sits next to it), or recordings/<session>.session.json to stitch a flagged session")
    p_fin.add_argument("-o", "--out", default=None, help="Output MP4 (default: next to the recording)")
    p_fin.add_argument("--rerender", action="store_true", help="Re-render visuals crisp from the beat sidecar and lay the recorded audio under them")
    p_fin.add_argument("--project", default=None, help="The project you expect: the take's OWN project (from its sidecar) is always used, and the export is refused when it differs; only a take that names no project at all uses this folder")
    p_fin.add_argument("--auto-crisp", action="store_true", help="As recorded, but when the recorded picture shows another project's slides, re-render the slides crisp from the take's project instead of refusing")
    p_fin.add_argument("--quality", default=None, choices=("best", "high", "upload", "smallest", "small"),
                       help="Export quality: smallest (default — Smallest upload: AV1 (SVT-AV1) or HEVC (x265) when this "
                            "ffmpeg has a working encoder, else the H.264 upload level; the smallest file that looks the same, "
                            "slowest export; AAC 128k), upload (H.264, smaller file, same look: CRF 21 + x264 aq-mode 3 + a peak "
                            "bitrate cap near YouTube's recommended upload rate; about a third smaller than high), high (CRF 18), "
                            "best (CRF 15, biggest), small (CRF 23). See docs/export-quality.md")
    p_fin.add_argument("--crf", type=int, default=None, help="x264 CRF by hand (plain constant quality, no Upload tuning); "
                                                            "with --quality upload: the Upload level's CRF")
    p_fin.add_argument("--logo", default=None, help="Burn a logo watermark into a corner (--logo-position, default bottom-right): 'default' (bundled Asho History logo) or an image file (PNG with transparency works best)")
    p_fin.add_argument("--logo-opacity", type=float, default=0.35, help="Logo opacity 0-1 (default 0.35)")
    p_fin.add_argument("--logo-size", type=float, default=12.0, help="Logo width in %% of the video width (default 12)")
    p_fin.add_argument("--logo-margin", type=float, default=2.5, help="Gap to the edges in %% of the video width (default 2.5)")
    p_fin.add_argument("--logo-position", default="br", choices=("br", "bl", "tr", "tl"), help="Logo corner: br (bottom-right, default), bl, tr, tl")
    p_fin.add_argument("--room-clean", default=None, choices=("gentle", "more", "off"), help="Gentle room & echo reduction on the finished audio (natural_look.py): gentle (default when on) or more; off = none")
    p_fin.add_argument("--no-picks", action="store_true", help="Sessions: stitch the parts at their flags even when Best takes are switched on (best_take.py)")
    p_fin.add_argument("--brand", default=None, help="Channel branding on the finished MP4 (branding.py): any of intro,lower,end — a short animated crest intro, a name/title lower-third and an end screen (subscribe + next video); name and handle from channel.yaml / video.yaml branding:, English or Persian (RTL) from the video's language; off = none")
    p_fin.add_argument("--brand-intro-sec", type=float, default=2.5, help="Crest intro length, 1.5-4 s (default 2.5)")
    p_fin.add_argument("--brand-end-sec", type=float, default=10.0, help="End screen length, 5-20 s (default 10)")
    p_fin.add_argument("--brand-lower-at", type=float, default=3.0, help="Lower-third start, seconds into the video (default 3)")
    p_fin.add_argument("--brand-lower-sec", type=float, default=6.0, help="Lower-third length, 2-20 s (default 6)")
    p_fin.add_argument("--brand-crest", default=None, help="Crest image for the intro / end screen (default: the bundled channel crest, assets/logos/mazda-media-512.png)")
    p_fin.add_argument("--voice", default=None, choices=("podcast", "light", "max", "normalize", "off"), help="Podcast voice: enhance the recorded voice before the video is finished (podcast = smart, recommended; normalize = loudness only, the sound itself unchanged: one gain to --voice-lufs + a true-peak safety limiter ≤ -1.5 dBTP)")
    p_fin.add_argument("--voice-strength", default="auto", help="AI clean-up blended with the original: auto (from the analysis) or 0-1")
    p_fin.add_argument("--voice-lufs", type=float, default=-16.0, help="Target loudness in LUFS (default -16; YouTube plays -14 at full level)")
    p_fin.add_argument("--voice-backend", default="auto", choices=("auto", "isolator", "mossformer2", "dsp"), help="ML backend (auto = best installed; dsp = no AI)")
    from .voice_enhance import add_cli_args as _voice_flags
    _voice_flags(p_fin, "voice-")
    p_fin.add_argument("--voice-file", default=None, help="Your own enhanced voice (Adobe Podcast Enhance …, WAV/MP3): replaces the take's sound — aligned, trimmed to the take — instead of the built-in clean-up; picture copied")
    p_fin.add_argument("--voice-file-lufs", default="-16", help="Loudness for --voice-file: LUFS (default -16) or off to keep it as delivered")
    _job_flags(p_fin)
    p_fin.add_argument("--profile", default="auto", help="Export profile (brand preset): auto (from the video's language: Persian → Khordegir, English → Asho History), a profile id, or none. Its logo is used when --logo is not given")
    p_prof = sub.add_parser("profiles", help="Export profiles (brand presets): list; --detect PROJECT; --use ID --project P; --map fa=khordegir; --set-logo ID FILE; --export ID; --import FILE")
    p_prof.add_argument("--detect", metavar="PROJECT", help="Which profile a project gets (and why)")
    p_prof.add_argument("--use", metavar="ID", help="Remember this profile for --project (auto = detect)")
    p_prof.add_argument("--project", help="Project folder for --use")
    p_prof.add_argument("--map", metavar="LANG=ID", help="Language → profile (e.g. fa=khordegir)")
    p_prof.add_argument("--set-logo", nargs=2, metavar=("ID", "FILE"), help="Give a profile its logo (PNG with transparency works best)")
    p_prof.add_argument("--duplicate", nargs=2, metavar=("ID", "NAME"))
    p_prof.add_argument("--rename", nargs=2, metavar=("ID", "NAME"))
    p_prof.add_argument("--delete", metavar="ID")
    p_prof.add_argument("--export", metavar="ID", help="Print a profile as JSON")
    p_prof.add_argument("--import", dest="import_file", metavar="FILE", help="Add a profile from a JSON file")
    p_bt = sub.add_parser("best-take", help="Best takes of a flagged session: score every take of every beat (level, clipping, silence, restarts against the script, face, sharpness), save <session>.picks.json; Finish session then stitches the picks")
    p_bt.add_argument("session", help="recordings/<name>.session.json")
    p_bt.add_argument("--asr", action="store_true", help="Transcribe the parts with faster-whisper (when installed) to check restarts against the script; cached as <part>.words.json")
    p_bt.add_argument("--pick", action="append", default=[], metavar="BEAT=TAKE", help="Your pick for a beat (a take id from the list, or its number 1, 2 …); repeatable")
    p_bt.add_argument("--auto", action="append", default=[], type=int, metavar="BEAT", help="Back to the automatic pick for a beat")
    p_bt.add_argument("--on", action="store_true", help="Use the picks when finishing the session (default after an analysis)")
    p_bt.add_argument("--off", action="store_true", help="Do not use the picks (Finish session stitches at the flags again)")
    p_bt.add_argument("--show", action="store_true", help="Only show the saved picks (no new analysis)")
    p_bt.add_argument("--json", action="store_true", help="Machine-readable output")
    p_jobs = sub.add_parser("jobs", help="List unfinished / failed jobs that can be resumed (--all: finished ones too)")
    p_jobs.add_argument("--all", action="store_true", help="Also list finished jobs")
    p_jobs.add_argument("--json", action="store_true", help="Machine-readable output")
    p_uw = sub.add_parser("upload-worker", help="The background uploader: YouTube uploads that survive closing, restarting or updating the Studio (status · ensure · pause ID · resume ID · pause-all · resume-all · cancel ID · retry ID · dismiss ID · run)")
    p_uw.add_argument("action", nargs="?", default="status", choices=("status", "ensure", "pause", "resume", "pause-all", "resume-all", "cancel", "retry", "dismiss", "run"))
    p_uw.add_argument("id", nargs="?", default=None, help="Upload job id (from `khordegir upload-worker status`)")
    p_uw.add_argument("--json", action="store_true", help="Machine-readable status")
    p_uw.add_argument("--idle", type=float, default=None, help="run: exit after this many idle seconds (default 90)")
    p_ew = sub.add_parser("export-worker", help="The background exporter: Export… chains that survive closing, restarting or updating the Studio (status · ensure · pause ID · resume ID · pause-all · resume-all · cancel ID · retry ID · dismiss ID · start-now ID · run)")
    p_ew.add_argument("action", nargs="?", default="status", choices=("status", "ensure", "pause", "resume", "pause-all", "resume-all", "cancel", "retry", "dismiss", "start-now", "run"))
    p_ew.add_argument("id", nargs="?", default=None, help="Export job id (from `khordegir export-worker status`)")
    p_ew.add_argument("--json", action="store_true", help="Machine-readable status")
    p_ew.add_argument("--idle", type=float, default=None, help="run: exit after this many idle seconds (default 90)")
    p_res = sub.add_parser("resume", help="Resume a job by id (from `khordegir jobs`): finished steps are kept, it continues at the failed step")
    p_res.add_argument("job_id", help="Job id (a unique prefix is enough)")
    p_res.add_argument("--only", default=None, help="Retry only this step")
    p_res.add_argument("--restart", action="store_true", help="Start the job over")
    p_xv = sub.add_parser("extract-voice", help="A take's (or flagged session's) voice as a 48 kHz WAV, FLAC or MP3 for an external enhancer such as Adobe Podcast Enhance")
    p_xv.add_argument("recording", help="recordings/<take>.webm|.mp4 or recordings/<session>.session.json")
    p_xv.add_argument("-o", "--out", default=None, help="Output file (default <take>-voice-for-enhance.wav|.mp3 next to it)")
    p_xv.add_argument("--bits", type=int, default=24, choices=(16, 24), help="Bit depth for wav/flac (default 24)")
    p_xv.add_argument("--mono", action="store_true", help="Down-mix to mono (default: channels as recorded)")
    p_xv.add_argument("--format", choices=("wav", "flac", "mp3"), default=None, help="wav (default), flac (lossless, about half the size) or mp3 (smallest, lossy); -o *.flac/*.mp3 implies it")
    p_xv.add_argument("--bitrate", type=int, default=192, help="MP3 bitrate in kbps, 64-320 (default 192)")
    p_fin.add_argument("--music", default=None, help="Background music under the voice: a track id (see `khordegir music --list`), a playlist 'strain,dark-secret,moon', project:<file>, an audio file, or off")
    from .music import add_cli_args as _music_flags
    _music_flags(p_fin, "music-")
    p_mus = sub.add_parser("music", help="Background music: list the library, or lay music under the voice of a finished video (ducked while you speak, picture copied)")
    p_mus.add_argument("video", nargs="?", help="A finished video (or take / audio file) whose sound is your voice")
    p_mus.add_argument("--list", action="store_true", help="List the music library (bundled + <project>/music/)")
    p_mus.add_argument("-t", "--track", default="dark-secret", help="Track id, playlist 'strain,dark-secret,moon', project:<file> or an audio file (default dark-secret)")
    p_mus.add_argument("-o", "--out", default=None, help="Output (default <video>-music.mp4 next to the input)")
    _music_flags(p_mus, "")
    p_ev = sub.add_parser("enhance-voice", help="Podcast voice: smart AI + DSP enhancement of an already-recorded take or video (video copied, not re-encoded)")
    p_ev.add_argument("input", nargs="?", help="A take or video (.webm/.mp4/.mov/.mkv) or audio file (.wav/.m4a/.mp3/.flac …)")
    p_ev.add_argument("-o", "--out", default=None, help="Output file (default: <name>-voice.<ext> next to the input; .wav/.m4a/.mp3/.flac for audio only)")
    p_ev.add_argument("--preset", default="podcast", choices=("podcast", "light", "max", "normalize"), help="podcast = smart, recommended · light = gentle clean · max = studio max (+ super-resolution when installed) · normalize = loudness only (one gain + true-peak safety ≤ -1.5 dBTP, no EQ/denoise/compression)")
    p_ev.add_argument("--strength", default="auto", help="AI clean-up blended with the original: auto (from the analysis) or 0-1 (lower = more natural, more room tone)")
    p_ev.add_argument("--target-lufs", type=float, default=-16.0, help="Integrated loudness target (default -16 LUFS podcast/YouTube; -14 for YouTube's reference level)")
    p_ev.add_argument("--backend", default="auto", choices=("auto", "isolator", "mossformer2", "dsp"), help="ML backend (auto = best installed; dsp = no AI, ffmpeg chain + WPE dereverb when installed)")
    p_ev.add_argument("--device", default="auto", help="auto (CUDA when available) | cuda | cuda:1 | cpu")
    p_ev.add_argument("--preview", type=float, nargs="?", const=15.0, default=None, metavar="SECONDS",
                      help="Only an A/B preview of the SECONDS (default 15) with the most speech: <name>.voice-before/-after.wav, .voice-ab.mp3, .voice-ab.png")
    p_ev.add_argument("--analyze", action="store_true", help="Only analyse and print the report (noise, echo, clipping, tone, loudness)")
    p_ev.add_argument("--check", action="store_true", help="Show what is installed: ML backends, GPU, ffmpeg filters")
    p_ev.add_argument("--download", action="store_true", help="Download the voice models now (the installer does this)")
    p_ev.add_argument("--json", action="store_true", help="Print the full report as JSON at the end")
    p_ev.add_argument("--room-tone", default=None, metavar="WAV|off",
                      help="Noise profile for the FFT denoiser when no AI runs: a room-tone WAV (Studio → Sound check saves room-tone.wav next to the takes; "
                           "found automatically), or off. Default: that room tone, else the take's own longest pause")
    _voice_flags(p_ev)
    _job_flags(p_ev)
    from .publish_cli import add_parsers as _publish_parsers
    _publish_parsers(sub)
    from .cloud_sync import add_parser as _sync_parser
    _sync_parser(sub)
    from .audio_out import add_parser as _audio_parser
    _audio_parser(sub)  # `audio speakers --on|--next|--off|--status`, `audio diagnose` (vibe music → laptop speakers)

    p_sc = sub.add_parser("sound-check", help="Before recording: 5 s of silence (room tone) + 10 s of speech → noise floor, peak/headroom, clipping, hum, room echo, loudness + plain advice")
    p_sc.add_argument("input", nargs="?", help="A sound-check recording whose first --silence seconds are silent (any file ffmpeg reads); with --record: where to save it (default soundcheck.wav)")
    p_sc.add_argument("--record", action="store_true", help="Record the sound check now from the microphone (Linux: PipeWire / PulseAudio)")
    p_sc.add_argument("--device", default="default", help="Pulse source for --record (pactl list short sources; default: the system default)")
    p_sc.add_argument("--silence", type=float, default=5.0, help="Seconds of silence at the start (default 5)")
    p_sc.add_argument("--channel", default="auto", choices=("auto", "left", "right"), help="Channel the recording uses (auto = mono mix of a stereo input)")
    p_sc.add_argument("--room-tone", default=None, metavar="WAV|off", help="Where to save the silent part as room tone (default room-tone.wav next to the input; off = do not save)")
    p_sc.add_argument("--json", action="store_true", help="Print the full report as JSON at the end")

    for cmd_name in ("build", "render"):
        p_r = sub.add_parser(cmd_name, help="Build/render a video.yaml project across 16:9, 9:16, and/or 1:1 (render-farm ready)")
        p_r.add_argument("project", help="Path to project directory containing video.yaml")
        p_r.add_argument("-f", "--formats", default="", help="Comma-separated formats (e.g. 16:9,9:16,1:1)")
        p_r.add_argument("--fps", type=int, default=30, help="Frame rate: 30 or 60 (default: 30)")
        p_r.add_argument("-o", "--out", help="Output directory (default: <project>/out)")
        p_r.add_argument("--format-type", choices=SUPPORTED_OUTPUT_FORMATS, default="mp4", help="Output container/sequence: mp4, webm, prores, png-seq")
        p_r.add_argument("--transparent", action="store_true", help="Render with transparent alpha channel (for WebM VP9 / ProRes 4444 / PNG sequence)")
        p_r.add_argument("--srt", help="Optional SRT subtitle file to overlay or burn into rendered video")
        p_r.add_argument("--captions-mode", choices=("stage", "ffmpeg"), default="stage", help="Caption rendering mode: stage (RTL HTML overlay) or ffmpeg (subtitles filter)")
        p_r.add_argument("--slide", default="", help="Comma-separated 1-based slide indices to render (e.g. 1,3)")
        p_r.add_argument("--start-frame", type=int, default=None, help="Inclusive start frame index for render-farm slicing")
        p_r.add_argument("--end-frame", type=int, default=None, help="Exclusive end frame index for render-farm slicing")
        p_r.add_argument("--shard", default=None, help="Render-farm worker shard K/N (1-based, e.g. 1/4)")
        p_r.add_argument("--no-frame-cache", action="store_true", help="Disable static-frame render cache")
        p_r.add_argument("--manifest", help="Optional path to write deterministic JSON render-farm manifest")
        _job_flags(p_r)
        p_r.add_argument("--dry-run", action="store_true", help="Plan outputs and OBS bundle without launching Chromium")
        p_r.add_argument("--presenter", choices=PRESENTER_VALUES, default=None, help="Override video.yaml presenter: visible (default) | hidden = hide me: no PiP/split/webcam layer, full-frame visuals")
        p_r.add_argument("--skip-lint", action="store_true", help="Do not run lint before building")
        p_r.add_argument("--force", action="store_true", help="Build even when lint reports errors")

    return parser


def _load_optional_json(path_str: Optional[str]) -> Optional[dict]:
    if not path_str:
        return None
    p = Path(path_str)
    if not p.is_file():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None


def _lint_gate(args: argparse.Namespace) -> bool:
    """Run lint before build/render. Returns True when the build may continue."""
    if getattr(args, "skip_lint", False):
        return True
    folder = getattr(args, "folder", None) or getattr(args, "project", None)
    issues = lint_video(folder)
    errors = [i for i in issues if i[1] == "ERROR"]
    for n, lvl, msg in issues:
        if lvl == "ERROR":
            print(format_issue(n, lvl, msg), file=sys.stderr)
    if errors and not getattr(args, "force", False):
        print(f"lint: {len(errors)} error(s) — fix them or pass --force", file=sys.stderr)
        return False
    return True


def _print_music(m: dict) -> None:
    print(f"  music: {', '.join(m['tracks'])} · {m['level']:g} dB · ducking {m['duck']:g} dB")
    if m.get("credits"):
        print(f"  credits for the YouTube description: {m['credits']}")
        print("    " + m["credits_text"].strip().replace("\n", "\n    "))


def _music_cmd(args: argparse.Namespace) -> int:
    from . import music as mu
    if args.list or not args.video:
        for t in mu.library(args.project):
            print(f"{t['id']:<20} {t['title']:<20} {t.get('mood', ''):<36} {t.get('use', '')}")
        if not args.video:
            print("\nAdd music: python -m khordegir music <video.mp4> --track dark-secret   (playlist: strain,dark-secret,moon)")
        return 0
    spec = mu.make(args.track, args.level, args.duck, args.fade_in, args.fade_out, args.project, auto=args.mix, strength=args.strength)
    if not spec:
        print("music: no track given")
        return 2
    res = mu.mix(args.video, args.out, spec, log=lambda m: print(m, flush=True))
    print(f"✓ {res['out']}")
    _print_music(res)
    return 0


def _enhance_voice(args: argparse.Namespace, argv: Optional[List[str]] = None) -> int:
    from . import voice_enhance as ve
    say = lambda m: print(m, flush=True)  # noqa: E731 — progress lines for the Studio job window
    if args.check or args.download:
        st = ve.status()
        print("Podcast voice — what is installed")
        print(f"  ML python : {st['ml_python'] or '— none (ffmpeg DSP fallback only)'}")
        print(f"  backends  : {', '.join(st['backends']) or '—'}" + ("  (+ super-resolution)" if st["restore"] else ""))
        gpu = f"{st['gpu']} ({st['gpu_mem_gb']} GB)" if st["cuda"] else "none — runs on the CPU"
        print(f"  GPU       : {gpu}")
        print(f"  models in : {st['model_cache']}")
        if st["ffmpeg_missing_filters"]:
            print("  ffmpeg is missing filters:", ", ".join(st["ffmpeg_missing_filters"]))
        if args.download:
            if not st["ml_python"]:
                print("✗ no ML backend installed — run: bash khordegir-studio/install-voice.sh")
                return 1
            import subprocess
            r = subprocess.run([st["ml_python"], "-m", "khordegir.voice_ml", "--download"], cwd=str(Path(ve.__file__).resolve().parents[1]))
            return r.returncode
        return 0
    if not args.input:
        print("enhance-voice: give a take/video/audio file (or --check)")
        return 2
    if args.analyze and args.preset == ve.NORMALIZE:
        m = ve.measure_loudness(args.input)
        np_ = ve.normalize_plan(m, args.target_lufs, args.true_peak)
        print(f"Loudness of {Path(args.input).name}: {m['lufs']:g} LUFS · true peak {m['true_peak']:g} dBTP · range {m['lra']:g} LU")
        print("Plan:")
        for line in ve.describe_normalize(np_):
            print("  " + line)
        if args.json:
            print(json.dumps({"analysis": m, "plan": np_}, ensure_ascii=False))
        return 0
    if args.analyze:
        a = ve.analyze(args.input)
        print(f"Voice analysis of {Path(args.input).name} ({a['duration']:g} s):")
        for n in a["notes"]:
            print("  " + n)
        ml = ve.find_ml()
        p = ve.plan(a, args.preset, args.strength, args.target_lufs, ml=bool(ml.get("backends")) and args.backend != "dsp",
                    controls=ve.controls_from_args(args), true_peak=args.true_peak,
                    tools={"dereverb": bool(ml.get("dereverb")), "breath": bool(ml.get("breath"))})
        print("Plan:")
        for line in ve.describe_plan(p):
            print("  " + line)
        if args.json:
            print(json.dumps({"analysis": a, "plan": p}, ensure_ascii=False))
        return 0
    kw = dict(preset=args.preset, strength=args.strength, target_lufs=args.target_lufs, backend=args.backend, device=args.device, log=say,
              controls=ve.controls_from_args(args), true_peak=args.true_peak,
              room_tone=False if str(args.room_tone or "").lower() in ("off", "none", "no") else (args.room_tone or None))
    if args.preview:
        rep = ve.preview(args.input, Path(args.out).parent if args.out else None, args.preview, **kw)
    else:  # resumable: the enhanced voice is checkpointed (and cached by content) before the mux
        from .steps import StepFailed as _SF
        try:
            rep = ve.enhance_job(args.input, args.out, resume=args.resume, only=args.only, progress=_progress_sink(args),
                                 argv=_argv_for_resume(argv), **kw)
        except _SF as e:
            print(f"✗ stopped at step '{e.step}': {e.reason}\n  fix: {e.hint}\n  resume: run the same command again", flush=True)
            return 4
    if rep.get("fallback"):
        print("  note:", rep["fallback"])
    if args.json:
        print(json.dumps(rep, ensure_ascii=False))
    return 0


def _dictionary_cmd(args) -> int:
    from . import dictionary as dic
    persian = bool(getattr(args, "with_persian", False))
    if args.install:
        try:
            sizes = dic.install(parts=dic.ALL_PARTS if persian else dic.ENGLISH_PARTS)
        except ImportError as e:
            print(f"✗ {e} — pip install wn{' ctranslate2 sentencepiece' if persian else ''}   (then run this again)")
            return 1
        except Exception as e:
            print(f"✗ Install failed: {e}")
            return 1
        mb = lambda b: f"{b / 1e6:.1f} MB"
        extra = f", Persian dictionary {mb(sizes.get('persian_dictionary', 0))}, translator {mb(sizes.get('translator', 0))}" if persian else ""
        print(f"Sizes: downloaded {mb(sizes['downloads'])} · on disk {mb(sizes['total_on_disk'])} "
              f"(WordNet {mb(sizes.get('wordnet', 0))}, IPA {mb(sizes.get('ipa', 0))}, simple definitions {mb(sizes.get('simple', 0))}, "
              f"picture index {mb(sizes.get('pictures', 0))}{extra})")
        args.levels = True  # the Word Levels worlds are built from the new packs right away
    if getattr(args, "levels", False):
        from . import word_levels
        try:
            word_levels.main_build()
        except Exception as e:
            print(f"✗ Word Levels: {e}")
    st = dic.status()
    print(f"Folder: {st['dir']}")
    print(f"English: WordNet {'ready' if st['wordnet'] else 'missing'} · IPA {'ready' if st['ipa'] else 'missing'}"
          f" · simple definitions {'ready' if st['simple'] else 'missing'} · pictures {'ready' if st['pictures'] else 'missing'}"
          f"   |   Persian (optional, --with-persian): dictionary {'ready' if st['persian_dictionary'] else 'not installed'}"
          f" · translator {'ready' if st['translator'] else 'not installed'}")
    if args.lookup:
        try:
            print(json.dumps(dic.lookup(args.lookup), ensure_ascii=False, indent=1))
        except (dic.NotInstalled, ValueError) as e:
            print(f"✗ {e}"); return 1
    if args.translate:
        try:
            print(json.dumps(dic.translate(args.translate), ensure_ascii=False, indent=1))
        except (dic.NotInstalled, ValueError) as e:
            print(f"✗ {e}"); return 1
    if not st["complete"]:
        print(f"✗ Not installed — {st['hint']}")
        return 1
    if persian and not st["persian"]:
        print(f"✗ Persian extras not installed — {dic.INSTALL_CMD} --with-persian")
        return 1
    if args.install:
        try:
            v = dic.verify(persian=persian)
        except Exception as e:
            print(f"✗ Verification failed: {e}"); return 1
        for w in ("remarkable", "running", "happy", "increase"):
            r = v[w]
            simple = ((r.get("simple") or [{}])[0].get("senses") or [{}])[0].get("definition", "")
            print(f"✓ {w} → {r['lemma']} {r['ipa']} · {r['senses'][0]['definition'] if r['senses'] else ''}"
                  f" · ≠ {', '.join(r['antonyms'][:4]) or '—'}{' · simple: ' + simple if simple else ''} ({r['wall_ms']} ms)")
        if "apple" in v:
            pic = v["apple"]["pictures"][0]
            print(f"✓ apple → picture for “{pic['definition'][:50]}”: {(pic.get('picture') or {}).get('file') or (pic.get('emoji') or {}).get('name')} ({v['apple']['wall_ms']} ms)")
        if persian:
            s = v["sentence"]
            print(f"✓ {s['text']} → {s['translation']} ({s['wall_ms']} ms, cached {v['sentence_cached_ms']} ms)")
        print("Restart `khordegir live` and reload the Studio: tap a word in the prompter"
              + (" (Persian: Preferences → Prompter → Show Persian translations)" if persian else ""))
    return 0


def _prompter_model_cmd(args) -> int:
    """Camera-close prompter → voice follow: the offline Vosk model (prompter_asr.py)."""
    from . import prompter_asr as pa
    if args.remove:
        print("removed" if pa.remove(args.lang) else "nothing to remove")
        return 0
    if args.install:
        if not pa._have("vosk"):
            print("Installing the recogniser first: pip install vosk")
            import subprocess
            import sys as _sys
            r = subprocess.run([_sys.executable, "-m", "pip", "install", "--user", "vosk"])
            if r.returncode != 0:
                print("pip install vosk failed — install it yourself, then run this again")
                return 1
        try:
            pa.install(args.lang)
        except Exception as e:  # noqa: BLE001
            print(f"install failed: {e}")
            return 1
    st = pa.status(args.lang)
    if st["engine"]:
        print(f"voice follow: {st['engine']} · {st['model']}")
        return 0
    print(f"voice follow: not available — {st['reason']}. The prompter follows your voice level instead. Install: {st['install']}")
    return 0 if not args.install else 1


def _voices_cmd(args) -> int:
    from . import offline_tts as tts
    if args.install or args.source:
        if not tts.piper_installed() and not tts.kokoro_installed():
            print("✗ No voice engine installed: pip install piper-tts kokoro-onnx   (then run this again)")
            return 1
        if tts.kokoro_installed() and (args.source or not tts.kokoro_ready()):
            try:
                src = args.source if args.source and all((Path(args.source).expanduser() / f).is_file() for f in tts.KOKORO_FILES) else None
                if src or not args.source:  # --from with only the Piper files: leave Kokoro for later
                    tts.install_kokoro(src)
                    print(f"✓ Natural reader (Kokoro) in {tts.kokoro_dir()}")
            except Exception as e:
                print(f"✗ Could not get the natural reader (Kokoro): {e}")
                print(f"  Download {' and '.join(tts.KOKORO_FILES)} from {tts.KOKORO_BASE}/ on another network,")
                print(f"  then: python3 -m khordegir voices --from <folder>   (or copy both into {tts.kokoro_dir()})")
        if tts.piper_installed() and (args.source or not tts.model_ready()):
            try:
                if not args.source or (Path(args.source).expanduser() / f"{tts.VOICE}.onnx").is_file() or str(args.source).endswith(".onnx"):
                    tts.install(args.source, args.url)
            except Exception as e:
                print(f"✗ Could not get the Piper voice model: {e}")
                print(f"  Download {tts.VOICE}.onnx and {tts.VOICE}.onnx.json from {tts.HF_BASE}/ on another network,")
                print(f"  then: python3 -m khordegir voices --from <folder>   (or copy both into {tts.model_dir()})")
                if not tts.kokoro_ready():
                    return 1
        if tts.model_ready():
            m = tts.model_path()
            print(f"✓ Model {m} ({m.stat().st_size / 1e6:.0f} MB)")
    st = tts.status()
    print(f"Kokoro (natural): {'ready' if st['kokoro_ready'] else 'installed, model missing' if st['kokoro'] else 'not installed'}"
          f" · Piper: {'installed' if st['piper'] else 'not installed'} · model: {'ready' if st['model_ready'] else 'missing'} ({st['model']})"
          f" · espeak-ng: {st['espeak'] or 'not found'}")
    if not st["engine"] or (st["engine"] == "piper" and not st["model_ready"]) or (st["engine"] == "kokoro" and not st["kokoro_ready"]):
        print(f"✗ No offline voice yet — {st['hint']}")
        return 1
    try:
        v = tts.verify(args.say or "This is how your slides will sound.")
    except Exception as e:
        print(f"✗ Test synthesis failed: {e}")
        return 1
    print(f"✓ Offline voice works ({v['engine']}): {v['audio_seconds']} s of speech in {v['seconds']} s")
    if args.say:
        wav, _ = tts.synth(args.say, 1.0, use_cache=False)
        Path("voices-test.wav").write_bytes(wav)
        print("✓ Wrote voices-test.wav")
    print("Restart `khordegir live` and hard-reload the Studio (Ctrl+Shift+R): Preferences → Prompter → Voice → Offline — Studio voice (English)")
    return 0


def _job_flags(p) -> None:
    """--resume (default when the job's manifest exists) / --restart / --only STEP / --progress on every resumable command."""
    g = p.add_mutually_exclusive_group()
    g.add_argument("--resume", dest="resume", action="store_true", default=True, help="Continue an earlier run of this job from its failed step (default)")
    g.add_argument("--restart", dest="resume", action="store_false", help="Start over: forget the finished steps of this job")
    p.add_argument("--only", default=None, metavar="STEP", help="Rerun only this step (its inputs must exist)")
    p.add_argument("--progress", action="store_true", help="Print machine-readable progress lines (@@kh {json}) for the Studio")


def _progress_sink(args):
    import os as _os
    if getattr(args, "progress", False) or _os.environ.get("KHORDEGIR_PROGRESS") == "1":
        from .steps import emit_lines
        return emit_lines()
    return None


def _argv_for_resume(argv: Optional[List[str]]) -> List[str]:
    """The command line that resumes this job (absolute paths, no --restart/--only)."""
    import sys as _sys
    raw = list(argv if argv is not None else _sys.argv[1:])
    out: List[str] = []
    skip = False
    for i, a in enumerate(raw):
        if skip:
            skip = False
            continue
        if a in ("--restart", "--resume", "--progress"):
            continue
        if a == "--only":
            skip = True
            continue
        p = Path(a)
        out.append(str(p.resolve()) if not a.startswith("-") and i > 0 and p.exists() else a)
    return out


def _profiles_cmd(args) -> int:
    from . import profiles as pf
    if args.map:
        lang, _, pid = args.map.partition("=")
        pf.set_language(lang, pid)
    if args.set_logo:
        pf.set_logo(args.set_logo[0], Path(args.set_logo[1]).read_bytes(), Path(args.set_logo[1]).suffix)
    if args.duplicate:
        print("created", pf.duplicate(args.duplicate[0], args.duplicate[1]))
    if args.rename:
        pf.rename(*args.rename)
    if args.delete:
        pf.delete(args.delete)
    if args.import_file:
        print("imported", pf.import_json(Path(args.import_file).read_text(encoding="utf-8")))
    if args.use:
        if not args.project:
            print("--use needs --project")
            return 2
        pf.set_project_override(Path(args.project), args.use)
    if args.export:
        print(json.dumps(pf.export_json(args.export), ensure_ascii=False, indent=1))
        return 0
    if args.detect:
        r = pf.resolve(Path(args.detect), "auto")
        print(r["badge"])
        return 0
    doc = pf.load()
    for pid, p in doc["profiles"].items():
        print(f"{pid:16} {p['name']}{' (built-in)' if p.get('builtin') else ''} · languages {', '.join(p.get('languages') or []) or '—'}"
              f" · theme {p.get('theme') or '—'} · logo {p.get('logoFile') or ('off' if not p.get('logo') else 'default')}")
        if p.get("note"):
            print(f"{'':16} {p['note']}")
    print("language → profile: " + ", ".join(f"{k}={v}" for k, v in sorted(doc["map"].items())))
    return 0


def _jobs_cmd(args) -> int:
    from . import steps as _st
    jobs = _st.list_jobs(include_done=args.all)
    if args.json:
        print(json.dumps(jobs, ensure_ascii=False, indent=1, default=str))
        return 0
    if not jobs:
        print("no unfinished jobs" + ("" if args.all else " (khordegir jobs --all lists finished ones)"))
        return 0
    for j in jobs:
        mark = {"failed": "✗", "interrupted": "⏸", "running": "…", "done": "✓"}.get(j["status"], "•")
        print(f"{mark} {j['id']}  {j['title']}  — {j['summary']}")
        for i, s in enumerate(j["steps"], 1):
            sm = {"done": "✓", "failed": "✗", "running": "…", "blocked": "•"}.get(s.get("status") or "", "•")
            print(f"     {sm} {i}. {s['label']}" + (f"  ({s['seconds']:.1f}s)" if s.get("seconds") else "")
                  + (f"  — {s['error']}" if s.get("error") else ""))
        print(f"     resume: python3 -m khordegir resume {j['id']}")
    return 0


def _resume_cmd(args) -> int:
    from . import steps as _st
    j = _st.find_job(args.job_id)
    if not j:
        print(f"no job {args.job_id!r} — see `khordegir jobs`")
        return 2
    argv = [a for a in (j.get("argv") or []) if a not in ("--resume", "--restart")]
    if not argv:
        print(f"job {j['id']} cannot be resumed from the command line (it was not started by a khordegir command)")
        return 2
    i = 0
    while i < len(argv):  # drop an earlier --only STEP
        if argv[i] == "--only":
            del argv[i:i + 2]
            continue
        i += 1
    argv += ["--restart"] if args.restart else ["--resume"]
    if args.only:
        argv += ["--only", args.only]
    print(f"resuming {j['id']}: {j['title']} ({j['summary']})", flush=True)
    return main(argv)


def _room_spec(args: argparse.Namespace) -> Optional[dict]:
    from . import natural_look
    return natural_look.make(getattr(args, "room_clean", None) or "off")


def _best_take_cmd(args: argparse.Namespace) -> int:
    from . import best_take as bt
    sf = Path(args.session).expanduser().resolve()
    if not sf.is_file():
        print(f"✗ session not found: {sf}", flush=True)
        return 2
    try:
        picks = bt.load(sf) if (args.show or args.pick or args.auto or args.on or args.off) else None
        if picks is None and not args.show:
            picks = bt.analyze(sf, asr=args.asr, log=lambda m: print(m, flush=True))
        if picks is None:
            print("no best-take analysis yet — run without --show", flush=True)
            return 1
        for spec in args.pick:
            beat, _, take = spec.partition("=")
            b = next((x for x in picks["beats"] if str(x["beat"]) == beat.strip()), None)
            if b and take.strip().isdigit() and 1 <= int(take) <= len(b["takes"]):
                take = b["takes"][int(take) - 1]["id"]
            picks = bt.set_pick(sf, int(beat), take.strip())
        for beat in args.auto:
            picks = bt.set_pick(sf, beat, None)
        if args.on or args.off:
            picks = bt.set_use(sf, bool(args.on and not args.off))
    except (ValueError, FileNotFoundError, RuntimeError) as e:
        print(f"✗ {e}", flush=True)
        return 1
    if args.json:
        print(json.dumps(picks, ensure_ascii=False, indent=1))
        return 0
    for b in picks["beats"]:
        for i, t in enumerate(b["takes"], start=1):
            mark = "▶" if t["id"] == b["pick"] else " "
            print(f" {mark} beat {b['beat']:>3} take {i} {t['id']:<32} {t['score']:5.1f}  " + "; ".join(t.get("reasons") or ["good"]))
    st = bt.summary(picks)
    print(f"best takes: {st['beats']} beats · {st['multi']} with several takes · {st['overrides']} your picks · "
          + ("used by Finish session" if st["use"] else "off (Finish session stitches at the flags)")
          + (" · OUT OF DATE: run again" if bt.is_stale(sf, picks) else ""))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "lipsync":
        audio_p = Path(args.audio)
        out_p = Path(args.out) if args.out else audio_p.with_suffix(".visemes.json")
        pro_p = Path(args.prosody_out) if args.prosody_out else derive_prosody_path(out_p)
        cal = _load_optional_json(args.calibration)
        track = write_viseme_track(
            audio_p,
            out_p,
            transcript_path=args.transcript,
            text=args.text,
            fps=args.fps,
            min_hold_frames=args.min_hold,
            write_prosody=True,
            prosody_output_path=pro_p,
            coarticulation=not args.no_coarticulation,
            calibration=cal,
        )
        print(f"Wrote {len(track['frames'])} viseme frames ({track['duration']}s @ {track['fps']}fps, {track['source']}) -> {out_p} + {pro_p}")
        return 0

    if args.command == "prosody":
        audio_p = Path(args.audio)
        out_p = Path(args.out) if args.out else audio_p.with_suffix(".prosody.json")
        cal = _load_optional_json(args.calibration)
        pro = write_prosody_track(audio_p, out_p, fps=args.fps, calibration=cal)
        print(f"Wrote {len(pro['frames'])} prosody frames (median F0={pro['median_f0_hz']}Hz) -> {out_p}")
        return 0

    if args.command == "calibrate":
        audio_p = Path(args.audio)
        out_p = Path(args.out) if args.out else audio_p.with_suffix(".calibration.json")
        cal = write_calibration(audio_p, out_p, fps=args.fps)
        print(json.dumps(cal, ensure_ascii=False, indent=2))
        return 0

    if args.command == "import-rig":
        res = import_svg_rig_file(args.svg, output_path=args.out, character=args.character)
        print(json.dumps({
            "sourceFile": res.get("sourceFile"),
            "matchedCount": res["matchedCount"],
            "totalCanonicalParts": res["totalCanonicalParts"],
            "layers": res["layers"],
            "missingParts": res["missingParts"],
            "unmatchedLayers": res["unmatchedLayers"],
        }, ensure_ascii=False, indent=2))
        return 0

    if args.command == "index":
        res = rebuild_index()
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"Indexed {len(res['templates'])} templates and {len(res['themes'])} themes.")
        return 0

    if args.command == "history":
        from .history import project_report
        rep = project_report(args.project)
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            th = rep["theme"]
            print(f"history: contract {rep['contract']} (project declares {rep['declared_contract'] or '—'}) · engine {rep['engine']}")
            print(f"  theme {th['name']} {th['version'] or ''} sha256 {str(th['sha256'])[:12] if th['sha256'] else 'UNREGISTERED'}")
            for a in rep["assets"]:
                print(f"  asset {a['id']} sha256 {a['sha256'][:12]}")
            for a in rep["unresolved_assets"]:
                print(f"  asset {a} UNRESOLVED")
            print(f"  sources {len(rep['sources'])}")
            cov = rep["source_coverage"]["summary"]
            print(f"  claims {cov['claims']} · sourced {cov['sourced']} · uncertain {cov['uncertain']} · "
                  f"unsupported {cov['unsupported']} · unresolved {cov['unresolved']} · invalid {cov['invalid']}"
                  + (f" · unused sources {', '.join(cov['unused_sources'])}" if cov["unused_sources"] else ""))
            for n, lvl, msg in rep["history_issues"]:
                print("  " + format_issue(n, lvl, msg))
            print(f"  fingerprint {rep['fingerprint']}")
            print(f"history: {len(rep['errors'])} lint error(s)")
        if args.expect and args.expect != rep["fingerprint"]:
            print(f"history: fingerprint mismatch (expected {args.expect})", file=sys.stderr)
            return 2
        return 1 if rep["errors"] else 0

    if args.command == "benchmark":
        res = run_benchmark(duration_sec=args.duration, fps=args.fps)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.command == "script":
        from .script_md import write_script
        return 0 if write_script(args.project, quiet=False) else 1

    _proj = getattr(args, "folder", None) or getattr(args, "project", None)
    if args.command in ("lint", "stills", "build", "render", "finish", "reel", "images", "live", "studio") and isinstance(_proj, (str, Path)):
        from .script_md import write_script
        write_script(_proj)

    if args.command == "lint":
        if getattr(args, "fit", False):
            from .stills import measure_fit
            print(f"auto-fit report: {measure_fit(args.folder)}")
        issues = lint_video(args.folder)
        for n, lvl, msg in issues:
            print(format_issue(n, lvl, msg))
        n_err = sum(1 for i in issues if i[1] == "ERROR")
        n_warn = sum(1 for i in issues if i[1] == "WARN")
        print(f"lint: {n_err} error(s), {n_warn} warning(s), {len(issues) - n_err - n_warn} info")
        return 1 if n_err or (args.strict and n_warn) else 0

    if args.command == "reel":
        from .reel import render_reel
        res = render_reel(args.project, start=args.start, end=args.end or None, out=args.out, segments=args.segments,
                          beat=args.beat, concat=args.concat, crf=args.crf, cues_only=args.cues_only)
        total = sum(b["duration"] for b in res["plan"])
        print(f"reel: beats {res['plan'][0]['index']}–{res['plan'][-1]['index']} · {total:.1f}s -> {res['out']}" + (f" · cues {res['cues']}" if res.get("cues") else ""))
        return 0

    if args.command == "images":
        from .images import place_images, print_report
        res = place_images(args.project, drop=args.drop, fit_existing=args.fit_existing)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=1))
        else:
            print_report(res)
        return 1 if res["missing"] else 0

    if args.command == "new":
        from .images import new_project
        from .publish_cli import new_from_plan
        rc = new_from_plan(args)
        if rc is not None:
            return rc
        if not args.name:
            from . import playlists as _pls
            nxt = _pls.next_planned(playlist=args.playlist)
            if not nxt:
                print("new: give a folder name (no planned playlist episode left)")
                return 2
            args.name = nxt["slug"]
        res = new_project(args.name, Path(args.src).read_text(encoding="utf-8"), args.videos, overwrite=args.force)
        from . import playlists as _pls
        from . import youtube as _yt
        from .channel import load as _load_ch, find_root as _fr
        from .project import load_yaml as _ly
        _doc = _ly((Path(res["dir"]) / "video.yaml").read_text(encoding="utf-8"))
        from .channel import for_episode as _for_ep
        _chk = _yt.validate_block(_doc.get("youtube"), _for_ep(_load_ch(_fr(Path(res["dir"]))), Path(res["dir"])))
        for _m in _chk["errors"]:
            print("  ✗ youtube:", _m)
        for _m in _chk["warnings"]:
            print("  ⚠ youtube:", _m)
        moved = _pls.auto_status(res["dir"], "scripted")
        if moved:
            print(f"  playlist: {', '.join(moved)} → scripted")
        print(f"new: {res['dir']} · {res['beats']} beats · {len(res['images'])} images expected · {res['prompts']} image prompts")
        if res["images_without_prompt"]:
            print("  no prompt for: " + ", ".join(res["images_without_prompt"][:10]))
        print(f"  next: save the images into {res['dir']}/drop/ then  python3 -m khordegir images {res['dir']}")
        return 0

    if args.command == "catalog":
        from . import catalog as _cat
        if args.freeze:
            lock = _cat.freeze(args.style)
            print(f"froze {args.style}: {len(lock)} files locked")
        if args.check:
            bad = _cat.check_lock(args.style)
            for b in bad:
                print("LOCK", b)
            if bad:
                print(f"{args.style} output may differ: revert these files or freeze a new style version")
                return 1
            print(f"{args.style}: lock OK")
            return 0
        out = _cat.write_artifacts(args.style)
        if args.json:
            print(json.dumps(_cat.build_catalog(args.style), ensure_ascii=False, indent=1))
        else:
            print(json.dumps(out, indent=1))
        return 0
    if args.command == "raea":
        from .raea_export import export_raea, render_with_raea
        info = export_raea(args.project, args.out, start=args.start, end=args.end)
        print(json.dumps(info, ensure_ascii=False, indent=1))
        if args.render:
            r = render_with_raea(info["out"], frame=args.frame)
            print(json.dumps(r, ensure_ascii=False, indent=1))
            return 0 if r["ok"] else 1
        print(f"next: cd {info['out']} && raea render edit.tsx -o frame.png --frame 45   (then: raea render edit.tsx -o deck.mp4)")
        return 0
    if args.command == "prompt":
        from . import catalog as _cat
        if args.repair:
            print(_cat.repair_prompt(args.repair))
            return 0
        if args.context:
            from . import playlists as _pls
            ep = None
            if args.episode:
                hit = _pls.find_episode(args.episode)
                ep = {"playlist": hit[0]["playlist"], "position": hit[0]["index"] + 1, **hit[0]["episode"]} if hit else None
            txt = _cat.prompt_with_context(episode=ep)
            if args.out:
                Path(args.out).write_text(txt, encoding="utf-8")
                print(args.out)
            else:
                print(txt)
            return 0
        print(_cat.write_prompt(args.style, args.out))
        return 0
    if args.command == "golden":
        from . import golden as _g
        if args.update:
            print("golden snapshot written:", _g.write(args.project, args.golden))
            return 0
        errs = _g.compare(args.project, args.golden, browser=not args.no_browser)
        for e in errs:
            print("DIFF", e)
        print("golden: REPRODUCED" if not errs else f"golden: {len(errs)} difference(s)")
        return 0 if not errs else 1
    if args.command == "profiles":
        return _profiles_cmd(args)
    if args.command == "audio":  # laptop speakers for the vibe music while a mic is in the combo jack (audio_out.py)
        from .audio_out import cli as audio_cli
        return audio_cli(args)

    if args.command == "sync":  # cloud sync of My words + Word Play progress (cloud_sync.py)
        from .cloud_sync import cli as sync_cli
        return sync_cli(args)

    if args.command == "jobs":
        return _jobs_cmd(args)
    if args.command == "best-take":
        return _best_take_cmd(args)
    if args.command == "resume":
        return _resume_cmd(args)
    if args.command == "finish":
        from .steps import StepFailed as _StepFailed
        from .finish import finish
        from .watermark import make as make_watermark, POSITIONS
        from .voice_enhance import make as make_voice
        wm = make_watermark(args.logo, args.logo_opacity, args.logo_size, args.logo_margin, args.logo_position) if args.logo else None
        if not args.logo and args.profile != "none":  # the export profile's logo (auto: from the video's language)
            from . import profiles as _pf
            from . import provenance as _prov
            try:
                _pdir = _prov.take_project(Path(args.recording).resolve(), args.project)
            except Exception:
                _pdir = Path(args.project).resolve() if args.project else None
            _r = _pf.resolve(_pdir, args.profile)
            wm = _pf.watermark_for(_r["profile"], _pdir)
            print(f"profile: {_r['badge']}" + ("" if wm else " · no logo"), flush=True)
        from .voice_enhance import controls_from_args as _vc
        voice = make_voice(args.voice, args.voice_strength, args.voice_lufs, args.voice_backend, controls=_vc(args, "voice-"),
                           true_peak=args.voice_true_peak) if args.voice and args.voice != "off" else None
        from .music import make as make_music
        mus = make_music(args.music, args.music_level, args.music_duck, args.music_fade_in, args.music_fade_out,
                         args.music_project or args.project, auto=args.music_mix, strength=args.music_strength) if args.music and args.music != "off" else None
        brand = None
        if args.brand and args.brand != "off":
            from . import branding as _brand
            from . import provenance as _prov
            try:
                _bdir = _prov.take_project(Path(args.recording).resolve(), args.project)
            except Exception:
                _bdir = Path(args.project).resolve() if args.project else None
            brand = _brand.make(args.brand, _bdir, intro_sec=args.brand_intro_sec, end_sec=args.brand_end_sec,
                                lower_at=args.brand_lower_at, lower_sec=args.brand_lower_sec, crest=args.brand_crest)
        from .voice_file import parse_lufs
        from .provenance import ProvenanceError
        try:
            from .perf import QUALITY, DEFAULT_QUALITY, level_of, smallest_encoder
            _q = args.quality or (None if args.crf is not None else DEFAULT_QUALITY)
            _crf = args.crf if args.crf is not None else QUALITY[_q]
            _enc = smallest_encoder() if _q == "smallest" else ""
            print(f"quality: {_q or 'custom'} " + (f"({_enc}{' — no AV1/HEVC encoder works here: H.264 Upload level' if _enc == 'libx264' else ''})"
                                                    if _q == "smallest" else f"(CRF {_crf}{', Upload tuning' if _q == 'upload' else ''})"), flush=True)
            res = finish(args.recording, out=args.out, rerender_slides=args.rerender, project=args.project, crf=_crf, upload=level_of(_q), watermark=wm,
                         voice=voice, log=lambda m: print(m, flush=True), music=mus,
                         voice_file=args.voice_file, voice_file_lufs=parse_lufs(args.voice_file_lufs), auto_crisp=args.auto_crisp,
                         resume=args.resume, only=args.only, progress=_progress_sink(args), argv=_argv_for_resume(argv), branding=brand,
                         picks=None if getattr(args, "no_picks", False) else "auto",
                         room=_room_spec(args))
        except ProvenanceError as e:
            print(f"✗ {e}", flush=True)
            return 3
        except _StepFailed as e:
            print(f"✗ stopped at step '{e.step}': {e.reason}", flush=True)
            print(f"  fix: {e.hint}", flush=True)
            print("  resume: run the same command again (finished steps are kept), or `khordegir jobs`", flush=True)
            return 4
        print(f"✓ {res['out']}" + (f"  (beats {res['beats']})" if res.get("beats") else ""))
        if voice and res.get("voice"):
            v = res["voice"]
            print(f"  voice: {v['plan']['label']} · {(v.get('ml') or {}).get('license') or ('gain only' if v['plan'].get('preset') == 'normalize' else 'ffmpeg DSP')} · {v['after']['lufs']:.1f} LUFS · true peak {v['after']['true_peak']:.1f} dBTP")
        if res.get("voice_file"):
            vr = res["voice_file"]
            print(f"  voice file: {Path(vr['source']).name}" + (f" · aligned {vr['offset'] * 1000:+.0f} ms" if vr.get("aligned") else "")
                  + (f" · {vr['lufs']:g} LUFS" if vr.get("lufs") is not None else ""))
            if vr.get("warning"):
                print("  ⚠", vr["warning"])
        if wm:
            print(f"  logo: {Path(wm['file']).name} · opacity {round(wm['opacity'] * 100)}% · {wm['size']:g}% wide · {POSITIONS[wm['position']]}")
        if res.get("music"):
            _print_music(res["music"])
        if res.get("room"):
            print(f"  room & echo: {res['room']} reduction on the audio")
        if res.get("best_takes"):
            print(f"  best takes: {res['best_takes']} beats, each from its best take (Export → Best takes… to change)")
        if res.get("branding"):
            _b = res["branding"]
            print(f"  branding: {' + '.join(_b.get('parts') or [])} · {_b.get('name', '')} {_b.get('handle', '')}".rstrip()
                  + (" · Persian (RTL)" if _b.get("lang") == "fa" else ""))
        if res.get("note"):
            print("  note:", res["note"])
        try:  # a finished take of a playlist episode: planned/scripted → recorded
            from . import playlists as _pls
            from . import provenance as _prov
            _ep = _prov.take_project(Path(args.recording).resolve(), args.project)
            _moved = _pls.auto_status(_ep, "recorded") if _ep else []
            if _moved:
                print(f"  playlist: {', '.join(_moved)} → recorded")
        except Exception:  # noqa: BLE001 — bookkeeping never fails a finished video
            pass
        return 0
    if args.command == "playlist":
        from .publish_cli import playlist_cmd
        return playlist_cmd(args)
    if args.command == "export-worker":
        from .export_worker import cli as export_worker_cli
        return export_worker_cli(args)
    if args.command == "upload-worker":
        from .upload_worker import cli as upload_worker_cli
        return upload_worker_cli(args)
    if args.command == "publish":
        from .publish_cli import publish_cmd
        return publish_cmd(args)
    if args.command == "youtube":
        from .publish_cli import youtube_cmd
        return youtube_cmd(args)
    if args.command == "extract-voice":
        from .voice_file import main_extract
        return main_extract(args)
    if args.command == "enhance-voice":
        return _enhance_voice(args, argv)
    if args.command == "sound-check":
        from .soundcheck import main_cli as _sound_check
        return _sound_check(args)
    if args.command == "music":
        return _music_cmd(args)
    if args.command == "prompter-model":
        return _prompter_model_cmd(args)
    if args.command == "voices":
        return _voices_cmd(args)
    if args.command == "dictionary":
        return _dictionary_cmd(args)
    if args.command == "update":
        from . import selfupdate as su
        try:
            if args.check:
                st = su.status(fetch=True)
                print(su.format_status(st))
                return 0 if not st.get("error") else 1
            if args.rollback:
                su.rollback()
                return 0
            shown = {"t": 0.0}

            def _step(ph: str) -> None:
                print(f"▶ {su.PHASE_NAMES.get(ph, ph)}…", flush=True)

            def _prog(d: dict) -> None:  # one download line per second: "12.3 MB of ≈48.0 MB · 25% · 2.10 MB/s · 0:17 left"
                if time.time() - shown["t"] < 1 and d.get("stage") != "done":
                    return
                shown["t"] = time.time()
                print("  " + su.transfer_line(d), flush=True)
            res = su.update(stash=not args.no_stash, branch=args.branch, log=lambda m: print(m, flush=True),
                            step=_step, on_progress=_prog, download_only=bool(getattr(args, "download_only", False)),
                            gentle=True if getattr(args, "gentle", False) else None,
                            on_status=lambda d: d.get("note") and print("  " + d["note"], flush=True))
        except su.UpdateError as e:
            print(f"update: {e}")
            return 1
        if res.get("ready"):
            print("✓ downloaded and verified — run `khordegir update` to install it (no download needed then)")
            return 0
        if not res.get("updated"):
            print("✓ already up to date" + (f"\n⚠ {res['stash_note']}" if res.get("stash_note") else ""))
            return 0
        print(f"✓ updated {res['from'][:7]} → {res['to'][:7]} in {res.get('duration', 0):.0f} s"
              + (f", {res['downloaded_bytes'] / 1048576:.1f} MB downloaded" if res.get("downloaded_bytes") else "") + ":")
        for c in res["commits"]:
            print(f"  {c['short']} {c['subject']}")
        if res.get("installed"):
            print("  reinstalled: " + ", ".join(res["installed"]))
        if res.get("stash_note"):
            print("⚠ " + res["stash_note"])
        print("Restart the Studio (or the desktop app) to use the new version.")
        return 0
    if args.command == "setup":
        from .autosetup import setup_cmd
        return setup_cmd(check_only=args.check, voice=args.voice, browsers=args.browser, progress=_progress_sink(args),
                         argv=_argv_for_resume(argv))
    if args.command in ("live", "studio"):
        from .live import serve
        project = args.project
        if not project:
            from .prefs_store import PrefsStore
            last = PrefsStore().last_project()
            if not last:
                print(f"{args.command}: give a project folder (none opened before — the last one is remembered)")
                return 2
            project = str(last)
            print(f"Reopening your last project: {project}")
        return serve(project, host=args.host, port=args.port, open_app=args.command == "studio" or bool(getattr(args, "open", False)),
                     auto_setup=getattr(args, "auto_setup", True), strict_port=getattr(args, "strict_port", False)) or 0
    if args.command == "gpu":
        from . import gpu
        if getattr(args, "check", False):
            from . import perf
            sm = perf.summary(force=True)
            print(f"Performance mode: {perf.MODE_LABELS.get(sm['mode'], sm['mode'])}")
            pw = sm.get("power") or {}
            print("Power: " + ("AC" if pw.get("on_ac") else "battery" if pw.get("on_ac") is False else "unknown")
                  + (f" · battery {pw['battery']}%" if pw.get("battery") is not None else "")
                  + (f" · battery {pw['battery_temp']:.0f} °C" if pw.get("battery_temp") is not None else ""))
            for b in sm["probe"].get("backends") or []:
                print(f"  {'✓' if b.get('ok') else '✗'} {b['api']:<12} {b['encoder']:<18} {b.get('gpu', '')} "
                      f"[{b.get('kind')}]{' ' + b['device'] if b.get('device') else ''}{'' if b.get('ok') else ' — ' + str(b.get('error', ''))}")
            if not sm["probe"].get("backends"):
                print("  (this ffmpeg lists no GPU encoder)")
            for k, v in (sm.get("failed") or {}).items():
                print(f"  ⚠ {k} failed during an export earlier — skipped until ffmpeg/driver changes (Preferences → Performance → Try the GPU again)")
            print("Hardware decoders: " + (", ".join(sm["probe"].get("hwaccels") or []) or "none"))
            print("An export now: " + sm["decision"]["label"])
            return 0
        print(json.dumps(gpu.status(), indent=2))
        if args.prefer_nvidia:
            done = [exe for exe in gpu._browser_candidates() if gpu.prefer_high_performance(exe)]
            print("High performance GPU set for: " + (", ".join(done) if done else "nothing (Windows only, or Chrome/Edge not found)"))
            if done:
                print("Close every Chrome/Edge window and open them again for it to take effect.")
        return 0

    if args.command in ("shorts", "generate", "autobuild"):
        from .steps import StepFailed as _SF, JobLocked as _JL
        try:
            if args.command == "shorts":
                from .shorts import make_shorts
                which = [int(x) for x in args.short.split(",") if x.strip()] if args.short else None
                res = make_shorts(args.project, which=which, fmt=args.fmt, fps=args.fps, end_frame=args.end_frame,
                                  resume=args.resume, only=args.only, progress=_progress_sink(args),
                                  log=lambda m: print(m, flush=True), argv=_argv_for_resume(argv))
                for f in res["shorts"]:
                    print(f"✓ {f}")
                return 0
            if args.command == "generate":
                from . import generate as _gen
                kw = dict(build=args.build, tts=args.tts, lint=args.lint)
                if args.plan:
                    job = _gen.build_job(args.project, **kw)
                    todo = job.plan()
                    for n in job._topo():
                        print(f"{'run ' if n in todo else 'keep'}  {job.steps[n].label}" + (f"  ({job.why_stale(job.steps[n])})" if n in todo else ""))
                    return 0
                res = _gen.generate(args.project, resume=args.resume, only=args.only, progress=_progress_sink(args),
                                    log=lambda m: print(m, flush=True), argv=_argv_for_resume(argv), **kw)
                print(f"✓ generate: {res['steps']} step(s), {res['kept']} kept from before · manifest {res['manifest']}")
                return 0
            from .autobuild import main as _ab
            return _ab(args)
        except _SF as e:
            print(f"✗ stopped at step '{e.step}': {e.reason}", flush=True)
            print(f"  fix: {e.hint}", flush=True)
            print("  resume: run the same command again (finished steps are kept), or `khordegir jobs`", flush=True)
            return 4
        except _JL as e:
            print(f"✗ {e}", flush=True)
            return 5

    if args.command == "stills":
        from .stills import render_stills
        slide_filter = [int(x.strip()) for x in args.slide.split(",") if x.strip()] if args.slide else None
        res = render_stills(
            args.project, out_dir=args.out, presenter=args.presenter, slide_filter=slide_filter,
            image_format="png" if args.png else "jpg", pdf=not args.no_pdf, columns=args.columns,
            resume=args.resume, only=args.only, progress=_progress_sink(args), log=lambda m: print(m, flush=True),
            argv=_argv_for_resume(argv),
        )
        flagged = [r for r in res["report"] if r["overflow"] or r["offstage"] or r["brokenImages"] or r["cam"]]
        print(json.dumps({k: res.get(k) for k in ("project", "presenter", "out_dir", "contact_sheet", "pdf")}, ensure_ascii=False, indent=2))
        print(f"stills: {len(res['stills'])} slide(s), {len(flagged)} flagged by QA (see stills_report.json)")
        for r in flagged:
            print(f"  slide {r['slide']:02d} {r['template']}: overflow={r['overflow'][:2]} offstage={r['offstage'][:2]} broken={r['brokenImages'][:1]} cam={r['cam'][:1]}")
        return 0

    if args.command in ("build", "render"):
        if not args.dry_run and not _lint_gate(args):
            return 1
        fmts = [x.strip() for x in args.formats.split(",") if x.strip()] if args.formats else None
        slide_filter = [int(x.strip()) for x in args.slide.split(",") if x.strip()] if args.slide else None
        res = render_project(
            args.project,
            formats=fmts,
            fps=args.fps,
            out_dir=args.out,
            dry_run=args.dry_run,
            output_format=args.format_type,
            transparent=args.transparent,
            srt_path=args.srt,
            captions_mode=args.captions_mode,
            slide_filter=slide_filter,
            start_frame=args.start_frame,
            end_frame=args.end_frame,
            shard=args.shard,
            frame_cache=not args.no_frame_cache,
            manifest_path=args.manifest,
            presenter=args.presenter,
            resume=getattr(args, "resume", True),
            only=getattr(args, "only", None),
            progress=_progress_sink(args),
            progress_log=lambda m: print(m, flush=True),
            argv=_argv_for_resume(argv),
        )
        print(json.dumps({
            "project": res["project"],
            "presenter": res.get("presenter"),
            "jobs": len(res["jobs"]),
            "output_format": args.format_type,
            "transparent": args.transparent,
            "shard": args.shard,
            "rendered": res["rendered"],
            "obs": res["obs"],
        }, ensure_ascii=False, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
