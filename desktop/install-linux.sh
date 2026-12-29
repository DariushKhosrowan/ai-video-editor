#!/usr/bin/env bash
# ==============================================================================
# Khordegir Studio — install the desktop app on Linux (from this git checkout)
# نصب برنامه‌ی دسکتاپ استودیو خردگیر روی لینوکس
#
#   bash desktop/install-linux.sh          # install / update, add to the app menu
#   bash desktop/install-linux.sh --test   # + record a 6-second test take and check it
#   bash desktop/install-linux.sh --voice  # + the Podcast voice AI models (CUDA on the NVIDIA GPU) into <repo>/.venv
#
# After this: open "Khordegir Studio" from the app menu, or run `khordegir-studio` in a terminal.
# ==============================================================================
set -e
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$DIR/.." && pwd)"
G='\033[0;32m'; A='\033[0;33m'; R='\033[0;31m'; C='\033[0;36m'; N='\033[0m'
ok()   { echo -e "  ${G}✓${N} $*"; }
warn() { echo -e "  ${A}!${N} $*"; }
fail() { echo -e "  ${R}✗${N} $*"; exit 1; }

echo -e "${C}Khordegir Studio — desktop app installer${N}"

echo -e "${C}1. Checking what the app needs${N}"
command -v node >/dev/null || fail "Node.js 20+ is missing — sudo apt install nodejs npm (or https://nodejs.org)"
command -v npm  >/dev/null || fail "npm is missing — sudo apt install npm"
ok "node $(node -v)"
command -v python3 >/dev/null || fail "python3 is missing — sudo apt install python3"
ok "$(python3 --version)"
command -v ffmpeg >/dev/null || fail "ffmpeg is missing — sudo apt install ffmpeg"
ok "ffmpeg $(ffmpeg -version | head -1 | awk '{print $3}')"
if command -v pactl >/dev/null; then ok "PipeWire/PulseAudio: $(pactl info 2>/dev/null | sed -n 's/^Server Name: //p')"
else warn "pactl not found — the app records the default microphone. To pick mics: sudo apt install pulseaudio-utils"; fi

if [ -e /proc/driver/nvidia/version ]; then
  ok "NVIDIA driver $(sed -n 's/.*Kernel Module  *\([0-9.]*\).*/\1/p' /proc/driver/nvidia/version | head -1)"
  if ffmpeg -hide_banner -loglevel error -f lavfi -i color=c=black:s=640x360:r=30 -frames:v 10 -c:v h264_nvenc -f null - 2>/dev/null; then
    ok "NVENC works — recording is encoded on the GPU"
  else
    warn "ffmpeg cannot use NVENC (driver/ffmpeg build). The app falls back to VAAPI or x264. Check: ffmpeg -encoders | grep nvenc"
  fi
else
  warn "No NVIDIA driver loaded — the app will use VAAPI or the CPU encoder"
fi

echo -e "${C}2. Installing packages${N}"
(cd "$ROOT" && npm install --no-audit --no-fund --loglevel=error) && ok "studio packages (slide editor)"
(cd "$DIR" && npm install --no-audit --no-fund --loglevel=error) && ok "desktop app (Electron)"

SANDBOX="$DIR/node_modules/electron/dist/chrome-sandbox"
if [ "$(cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns 2>/dev/null || echo 0)" = "1" ] && [ -f "$SANDBOX" ]; then
  if [ "$(stat -c '%u %a' "$SANDBOX")" != "0 4755" ]; then
    echo "  Ubuntu restricts sandboxes: Electron's sandbox helper needs root once (sudo)."
    if sudo chown root:root "$SANDBOX" && sudo chmod 4755 "$SANDBOX"; then ok "Electron sandbox helper set up"
    else warn "skipped — the app will start with --no-sandbox"; fi
  fi
fi

echo -e "${C}2b. Studio setup: .venv, Python packages, Chromium for Finish, offline dictionary + voice${N}"
# idempotent; re-runs on every Studio start in the background anyway, so a slow or blocked download is not fatal here
if (cd "$ROOT/khordegir-studio" && python3 -m khordegir setup); then ok "Studio set up ($ROOT/.venv)"
else warn "some parts are not set up yet — the Studio retries on every start (see the fixes above)"; fi

echo -e "${C}3. Adding Khordegir Studio to your app menu${N}"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICONS="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/512x512/apps"
mkdir -p "$APPS" "$ICONS" "$HOME/.local/bin"
cp "$DIR/build/icon.png" "$ICONS/khordegir-studio.png"
chmod +x "$DIR/bin/khordegir-studio"
ln -sf "$DIR/bin/khordegir-studio" "$HOME/.local/bin/khordegir-studio"
cat > "$APPS/khordegir-studio.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Khordegir Studio
GenericName=Video recording studio
Comment=Record the stage, teleprompter and your voice — on the NVIDIA GPU
Exec="$DIR/bin/khordegir-studio" %F
Icon=khordegir-studio
Terminal=false
Categories=AudioVideo;Video;Recorder;
Keywords=video;record;teleprompter;khordegir;
StartupWMClass=Khordegir Studio
PrefersNonDefaultGPU=true
X-KDE-RunOnDiscreteGpu=true
EOF
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" >/dev/null 2>&1 || true
ok "app menu entry + 'khordegir-studio' command"

if [[ " $* " == *" --voice "* ]]; then
  echo -e "${C}Podcast voice: AI voice models${N}"
  bash "$ROOT/khordegir-studio/install-voice.sh" && ok "Podcast voice models installed (the app uses $ROOT/.venv)" \
    || warn "Podcast voice models not installed — the app falls back to the ffmpeg voice chain"
fi

if [[ " $* " == *" --test "* ]]; then
  echo -e "${C}4. Test recording (6 s)${N}"
  PROJ="$(ls -dt "$ROOT"/khordegir-studio/videos/*/ 2>/dev/null | grep -v '/_' | head -1)"
  [ -n "$PROJ" ] || fail "no project in khordegir-studio/videos to test with"
  OUT="$(KHORDEGIR_E2E_RECORD=6 "$DIR/bin/khordegir-studio" "$PROJ" 2>/dev/null | grep '^E2E_RESULT' || true)"
  if echo "$OUT" | grep -q '"ok":true'; then ok "test take recorded: $(echo "$OUT" | sed -n 's/.*"file":"\([^"]*\)".*/\1/p')"
  else warn "test recording failed: ${OUT:-no result} — see ~/.config/Khordegir\ Studio/logs/khordegir-studio.log"; fi
fi

echo -e "\n${G}Done.${N} Open ${C}Khordegir Studio${N} from the app menu, or run ${C}khordegir-studio${N}."
