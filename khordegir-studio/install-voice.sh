#!/usr/bin/env bash
# ==============================================================================
# Khordegir Studio — Podcast voice: install the AI voice models in one command
# نصب مدل‌های هوش مصنوعی «صدای پادکست» (بهبود صدای ضبط‌شده)
#
#   bash khordegir-studio/install-voice.sh              # NVIDIA GPU detected → CUDA PyTorch, else CPU
#   bash khordegir-studio/install-voice.sh --cpu        # CPU-only PyTorch (smaller download)
#   bash khordegir-studio/install-voice.sh --isolator   # + Inworld Voice Isolator (best on a big NVIDIA GPU)
#   bash khordegir-studio/install-voice.sh --check      # only show what is installed
#
# Installs into <repo>/.venv (created with --system-site-packages so the Studio keeps the packages it already
# uses). The Studio, `khordegir finish` and the desktop app find it there on their own. Models are downloaded into
# ~/.cache/khordegir/voice-models ($KHORDEGIR_VOICE_MODELS). Everything here is Apache-2.0 / MIT — fine for YouTube.
#
#   ClearerVoice-Studio MossFormer2_SE_48K   denoise / voice isolation, 48 kHz     Apache-2.0   (default)
#   ClearerVoice-Studio MossFormer2_SR_48K   speech super-resolution ("Studio max") Apache-2.0
#   Inworld Voice Isolator v1 (--isolator)   voice isolation, 48 kHz               Apache-2.0
#   nara-wpe (WPE dereverberation)           echo / room reduction (numpy)         MIT
# Without any of them Podcast voice still works with the ffmpeg denoiser (afftdn) + the podcast chain.
# ==============================================================================
set -e
C='\033[0;36m'; G='\033[0;32m'; A='\033[0;33m'; R='\033[0;31m'; N='\033[0m'
ok()   { echo -e "  ${G}✓${N} $*"; }
warn() { echo -e "  ${A}!${N} $*"; }
fail() { echo -e "  ${R}✗${N} $*"; exit 1; }

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"   # khordegir-studio/
ROOT="$(cd "$HERE/.." && pwd)"
VENV="${KHORDEGIR_VENV:-$ROOT/.venv}"
CPU=false; ISOLATOR=false; CHECK=false
for a in "$@"; do
  case "$a" in
    --cpu) CPU=true ;;
    --isolator) ISOLATOR=true ;;
    --check) CHECK=true ;;
    -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
    *) fail "unknown option $a" ;;
  esac
done

echo -e "${C}Khordegir Studio — Podcast voice (AI voice models)${N}"
if [ "$CHECK" = true ]; then
  PY="$VENV/bin/python"; [ -x "$PY" ] || PY=python3
  cd "$HERE" && exec "$PY" -m khordegir enhance-voice --check
fi

echo -e "${C}1. Checking what it needs${N}"
command -v python3 >/dev/null || fail "python3 is missing — sudo apt install python3 python3-venv"
command -v ffmpeg >/dev/null || fail "ffmpeg is missing — sudo apt install ffmpeg"
ok "$(python3 --version), ffmpeg $(ffmpeg -version | head -1 | awk '{print $3}')"
GPU=""
if [ "$CPU" = false ] && command -v nvidia-smi >/dev/null && nvidia-smi -L >/dev/null 2>&1; then
  GPU="$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1)"
  ok "NVIDIA GPU: $GPU → CUDA PyTorch"
else
  warn "no NVIDIA GPU in use → CPU PyTorch (Podcast voice still works, a few times slower)"
fi

echo -e "${C}2. Python environment: $VENV${N}"
if [ ! -x "$VENV/bin/python" ]; then
  python3 -m venv --system-site-packages "$VENV" || fail "could not create the venv — sudo apt install python3-venv"
fi
PY="$VENV/bin/python"
"$PY" -m pip install --quiet --upgrade pip wheel
ok "venv ready"

echo -e "${C}3. PyTorch${N}"
if "$PY" -c "import torch, torchaudio, torchvision" 2>/dev/null; then
  ok "already installed: $("$PY" -c 'import torch; print(torch.__version__, "CUDA" if torch.cuda.is_available() else "CPU")')"
elif [ -n "$GPU" ]; then
  "$PY" -m pip install torch torchaudio torchvision   # PyPI's Linux x86_64 wheels are the CUDA builds
else
  "$PY" -m pip install torch torchaudio torchvision --index-url https://download.pytorch.org/whl/cpu
fi

echo -e "${C}4. Voice models (requirements-voice.txt)${N}"
"$PY" -m pip install -r "$HERE/requirements-voice.txt"
if [ "$ISOLATOR" = true ]; then
  "$PY" -m pip install "inworld-voice-isolation>=1.0"
  if [ -n "$GPU" ]; then
    "$PY" -m pip install "inworld-voice-isolation[fast]" \
      && ok "Voice Isolator CUDA kernels installed (auto-picked on a GPU with ≥ 10 GB)" \
      || warn "the Voice Isolator CUDA kernels did not build (needs the CUDA toolkit) — it stays available as --backend isolator"
  fi
fi

echo -e "${C}5. Downloading the model weights${N}"
cd "$HERE"
"$PY" -m khordegir enhance-voice --download || warn "download failed — it is retried on the first Enhance voice"
"$PY" -m khordegir enhance-voice --check

echo -e "\n${G}Done.${N} Try it on any take or video:"
echo -e "  ${C}$PY -m khordegir enhance-voice path/to/take.mp4 --preview${N}   # 15 s before/after"
echo -e "  ${C}$PY -m khordegir enhance-voice path/to/take.mp4${N}             # → take-voice.mp4 (video copied)"
echo "  Studio: Export → Enhance voice / Podcast voice A/B preview; Preferences → Voice."
