#!/usr/bin/env bash
# ==============================================================================
# Khordegir Studio — Universal 1-Command Installer & Updater
# استودیو خردگیر — اسکریپت نصب و بروزرسانی یک‌دستوری خودکار
#
# Usage:
#   bash install.sh           # Fresh installation / نصب اولیه
#   bash install.sh --update  # Update code & dependencies / بروزرسانی
#   bash install.sh --start   # Install and run immediately / نصب و اجرای فوری
#   bash install.sh --voice   # + Podcast voice AI models (NVIDIA GPU auto-detected) / مدل‌های صدای پادکست
#   npm run setup             # via npm / اجرا از طریق npm
#   npm run update            # via npm / بروزرسانی از طریق npm
# ==============================================================================

set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
AMBER='\033[0;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color
BOLD='\033[1m'

echo -e "${CYAN}${BOLD}"
echo "=========================================================="
echo "    استودیو خردگیر | Khordegir Studio Installer & Updater"
echo "=========================================================="
echo -e "${NC}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

IS_UPDATE=false
AUTO_START=false
WITH_VOICE=false

for arg in "$@"; do
  case "$arg" in
    --update|-u)
      IS_UPDATE=true
      ;;
    --start|-s)
      AUTO_START=true
      ;;
    --voice)
      WITH_VOICE=true
      ;;
  esac
done

if [ "$IS_UPDATE" = true ]; then
  echo -e "${AMBER}🔄 در حال بررسی و دریافت آخرین بروزرسانی‌ها...${NC}"
  if [ -d ".git" ]; then
    echo "• Git repository detected: pulling latest changes..."
    # weak / filtered line: only the current branch, no tags; curl gives up only on real silence (1 B/s for 120 s);
    # retried with growing waits, the later tries over HTTP/1.1 (docs: khordegir-studio/docs/weak-internet.md)
    pulled=false
    for try_n in 1 2 3 4 5 6; do
      extra=""
      [ "$try_n" -gt 2 ] && extra="-c http.version=HTTP/1.1"
      if git -c http.lowSpeedLimit=1 -c http.lowSpeedTime=120 $extra pull --rebase --no-tags; then pulled=true; break; fi
      wait_s=$(( (2 ** try_n) + (RANDOM % 3) )); [ "$wait_s" -gt 60 ] && wait_s=60
      echo "  ⟳ weak connection — retrying (attempt $((try_n + 1))/6) in ${wait_s} s…"
      sleep "$wait_s"
    done
    $pulled || echo -e "${AMBER}⚠️ هشدار: دریافت خودکار از گیت انجام نشد، ادامه با فایل‌های موجود.${NC}"
  fi
fi

# 1. Check Node.js
echo -e "${CYAN}▶ ۱. بررسی پیش‌نیاز Node.js...${NC}"
if ! command -v node >/dev/null 2>&1; then
  echo -e "${RED}❌ خطا: Node.js روی این سیستم نصب نیست.${NC}"
  echo "لطفاً ابتدا Node.js نسخه ۲۰ یا بالاتر را نصب کنید: https://nodejs.org/"
  exit 1
fi

NODE_VER=$(node -v | sed 's/v//')
NODE_MAJOR=$(echo "$NODE_VER" | cut -d'.' -f1)
echo -e "   ✓ نسخه Node.js موجود: ${GREEN}v$NODE_VER${NC}"

if [ "$NODE_MAJOR" -lt 20 ]; then
  echo -e "${AMBER}⚠️ پیشنهاد: برای عملکرد بهینه، Node.js نسخه ۲۰ یا بالاتر توصیه می‌شود.${NC}"
fi

# 2. Check npm
if ! command -v npm >/dev/null 2>&1; then
  echo -e "${RED}❌ خطا: npm پیدا نشد.${NC}"
  exit 1
fi

# 3. Install npm dependencies
echo -e "${CYAN}▶ ۲. نصب و همگام‌سازی وابستگی‌های برنامه (npm dependencies)...${NC}"
npm install --no-audit --prefer-offline || npm install

# 4. Optional Python environment check (if python tooling present)
echo -e "${CYAN}▶ ۳. بررسی ابزارهای اختیاری...${NC}"
if command -v python3 >/dev/null 2>&1; then
  echo -e "   ✓ پایتون موجود است: $(python3 --version)"
  echo "   • راه‌اندازی خودکار استودیو (.venv، بسته‌ها، Chromium، دیکشنری و صدای آفلاین)..."
  (cd khordegir-studio && python3 -m khordegir setup) || echo "   ! بخشی نصب نشد — استودیو هر بار هنگام اجرا دوباره تلاش می‌کند"
else
  echo "   • پایتون نصب نیست (محیط وب Node.js کاملاً مستقل و خودکفا است)."
fi

# 4b. Optional: Podcast voice AI models (khordegir enhance-voice / finish --voice)
if [ "$WITH_VOICE" = true ]; then
  echo -e "${CYAN}▶ نصب مدل‌های هوش مصنوعی صدای پادکست (Podcast voice)...${NC}"
  bash khordegir-studio/install-voice.sh || echo -e "${AMBER}⚠️ نصب مدل‌های صدا کامل نشد؛ صدای پادکست با فیلترهای ffmpeg کار می‌کند.${NC}"
else
  echo "   • صدای پادکست با هوش مصنوعی: bash khordegir-studio/install-voice.sh  (یا bash install.sh --voice)"
fi

# 5. Run Verification Tests
echo -e "${CYAN}▶ ۴. بررسی صحت کارکرد و اجرای تست‌های داخلی...${NC}"
npm test

echo -e "\n${GREEN}${BOLD}=========================================================="
echo "  ✅ نصب و پیکربندی استودیو با موفقیت کامل شد!"
echo "==========================================================${NC}"
echo -e "${BOLD}راه‌های اجرای استودیو:${NC}"
echo -e "  • اجرای سرور:       ${CYAN}npm start${NC}  (یا ${CYAN}npm run dev${NC})"
echo -e "  • بروزرسانی در آینده: ${CYAN}npm run update${NC}  (یا ${CYAN}bash install.sh --update${NC})"
echo ""
echo -e "${BOLD}آدرس‌های کلیدی در مرورگر:${NC}"
echo -e "  • پنل تدوین و اسلایدها:   ${GREEN}http://localhost:3000/editor${NC}"
echo -e "  • کنسول پخش زنده پادکست:  ${GREEN}http://localhost:3000/obs${NC}"
echo -e "  • سورس بروزر برای OBS:     ${GREEN}http://localhost:3000/obs-stage${NC}"
echo -e "${GREEN}==========================================================${NC}\n"

if [ "$AUTO_START" = true ]; then
  echo -e "${CYAN}🚀 در حال راه‌اندازی استودیو...${NC}"
  npm start
fi
