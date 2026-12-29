# AI Video Editor

ابزارک متن‌باز برای **ویرایش ویدیو به کمک دستیار هوش مصنوعی** (Agent-assisted video editing).
این پروژه از گردش‌کار (pipeline) کاملاً خودکار و قطعی (deterministic) استفاده می‌کند تا هر مدل زبانی
یا انسان بتواند با دستور زبان طبیعی، ویدیو را ویرایش کند: رونویسی → تحلیل → اُوِرلی → ضبط walkthrough → کامپوزیت.

این نسخه (۰.۲) فراتر از یک اسکریپتِ ترکیب، یک **ویرایشگر غیر-مخرب (non-destructive) واقعی** است:
یک مدل تایم‌لاین، شبیه NLE های حرفه‌ای، دارد و می‌تواند ویرایش را به فرمت‌های استاندارد صنعت
(OTIO / FCPXML / CMX3600 EDL) خروجی دهد.

> این پروژه در عمل برای ویرایش ویدیوی معرفی «چالش ورزش همگانی» خسروان استفاده شد
> (`khosrowan.ir/sport/`) و خروجی واقعی آن تولید شد.

---

## چرا؟

ویرایش ویدیو معمولاً به ابزارهای سنگین GUI نیاز دارد. اما بخش بزرگی از کارهای تکرارشونده
(یافتن بخش‌های کلیدی، افزودن متن/آدرس، درج ویدیوی فرعی، نرمال‌سازی صدا) **کاملاً قابل برنامه‌ریزی** است.
این مخزن آن کارها را به ماژول‌های کوچک که هر کدام یک کار را درست انجام می‌دهند، تجزیه می‌کند
و یک CLI واحد برای راندن کل زنجیره در اختیار می‌گذارد.

## گردش‌کار

```
1) transcribe   رونویسی ویدیو (faster-whisper، پشتیبانی فارسی)
2) timeline      یافتن بخش‌های کلیدی از رونویسی (مثلاً «سایت»، «ورزش»)
3) badge         ساخت برچسب آدرس فارسی (PIL + arabic_reshaper)
4) walkthrough   ضبط واقعی مرورگر از یک جریان وب (Playwright + Chrome)
5) motion        ساخت ویدیو از اسکرین‌شات‌ها (Ken Burns + crossfade)
6) compose       کامپوزیت نهایی: اُوِرلی + ویدیوی فرعی (PiP) + نرمال‌سازی صدا
```

## قابلیت‌های پیشرفته (نسخه ۰.۲)

حالت «ویرایشگر حرفه‌ای» — با یک مدل تایم‌لاین غیر-مخرب، رندر GPU (NVENC)، زیرنویس
کلمه‌به-کلمه، و یک سرور MCP تا ایجنت‌های هوش مصنوعی مستقیماً ویرایش را برانند:

| دستور | شرح |
|---|---|
| `shots <video>` | تشخیص نما/سکانس با PySceneDetect → لیست نماها |
| `jumpcut <transcript.json> <source>` | ساخت خودکار برش jump-cut (حذف سکوت/پُرکننده‌ها) |
| `subtitles <transcript.json>` | خروجی زیرنویس SRT + VTT |
| `burn <video> <transcript.json>` | سوزاندن زیرنویس کلمه‌به-کلمه (کش‌برد) روی خود ویدیو |
| `export <project.json>` | خروجی غیر-مخرب: OTIO + FCPXML + CMX3600 EDL |
| `render <project.json>` | رندر تایم‌لاین به MP4 (GPU NVENC، یا `--cpu` برای CPU) |
| `info <project.json>` | متادیتای پروژه |
| `mcp` | سرور MCP (stdio) برای ایجنت‌ها |

**مدل تایم‌لاین** (`ai_video_editor/model.py`): پروژه = لیستی از Track ها، هر Track = لیستی
از Clip ها. هر Clip رفرنسِ غیر-مخرب به منبع + نقطه‌های in/out + transition + overlay ها است.
چون منبع هرگز تغییر نمی‌کند، همان پروژه را می‌توان دوباره با انکودر متفاوت رندر کرد، یا به
DaVinci Resolve / Premiere خروجی داد.

## برنامه‌ی دسکتاپ (لینوکس) — Khordegir Studio Desktop

استودیو حالا یک برنامه‌ی مستقل است، نه یک تب مرورگر: خودش سرور استودیو را بالا می‌آورد، روی کارت NVIDIA اجرا می‌شود،
صحنه را بدون پنجره‌ی «اشتراک‌گذاری» با انکودر سخت‌افزاری NVENC ضبط می‌کند و صدای میکروفون را خام و بی‌پردازش
(۴۸ کیلوهرتز، بدون حذف نویز/اکو/AGC) مستقیم از PipeWire/PulseAudio می‌گیرد — یعنی بدون لگ و بدون خراب‌شدن صدا.

```bash
bash desktop/install-linux.sh          # نصب + افزودن «Khordegir Studio» به منوی برنامه‌ها
bash desktop/install-linux.sh --test   # نصب + یک ضبط آزمایشی ۶ ثانیه‌ای
khordegir-studio                       # اجرا از ترمینال
```

**واترمارک لوگو:** خروجی نهایی (Export → Finish → MP4) می‌تواند لوگو را در گوشهٔ پایین-راست، نیمه‌شفاف بگذارد؛
شفافیت (پیش‌فرض ۳۵٪)، اندازه (پیش‌فرض ۱۲٪ عرض ویدیو) و فاصله از لبه در *Preferences → Logo* قابل تنظیم است و لوگوی پیش‌فرض
English Convey است (`khordegir-studio/khordegir/assets/logos/`). از خط فرمان: `khordegir finish <take> --logo default --logo-opacity 0.35`.

**صدای پادکست (Podcast voice):** صدای ضبط‌شده (مثلاً با میکروفون یقه‌ای BOYA mini) را هوشمند بهتر می‌کند — اول تحلیل
(نویز، اکوی اتاق، کلیپ، «س»های تیز، رنگ صدا، بلندی)، بعد پاک‌سازی با هوش مصنوعی روی کارت NVIDIA
(ClearerVoice MossFormer2 48kHz، مجوز Apache-2.0)، اکولایزر و دی‌اسر و کمپرسور پادکستی، و در آخر ‎-16 LUFS‎ با پیک ‎≤ -1 dBTP‎.
ویدیو کپی می‌شود (بدون رمزگذاری دوباره). به‌طور پیش‌فرض خاموش است؛ برای Finish آن را در *Preferences → Voice* یا منوی Export روشن کنید. در استودیو: *Export → Enhance voice / Podcast voice A/B preview* و *Preferences → Voice*.
**نسخه ۲:** حالت **Auto** (پیش‌فرض و بهترین) هر برداشت را تحلیل می‌کند و هر مرحله را خودش تنظیم می‌کند؛ همه‌ی مراحل قابل تنظیم‌اند: کاهش نویز، میکس هوش مصنوعی (wet/dry)، کاهش اکو/اتاق (WPE)، های‌پس، گرمی، وضوح (presence)، هوا (air)، دی‌اسر، کمپرسور، نفس و کلیک دهان، بلندی هدف (‎-14/-16/-19/-23 LUFS‎) و سقف پیک واقعی. دکمه‌ی *Reset to best* همه را به Auto برمی‌گرداند.
**نسخه ۳:** پنج مرحله‌ی تازه، هر کدام با Auto و اسلایدر: **De-plosive** (پاپ «پ/ب»)، **Hum removal** (وزوز برق ۵۰/۶۰ هرتز، بعد از هوش مصنوعی)، **Clicks & crackle repair**، **Level riding** و **Tube warmth** (پیش‌فرض خاموش در Podcast). دی‌اسر دوباندی و De-plosive فقط وقتی روشن می‌شوند که «س»ها یا پاپ‌ها واقعاً زیاد باشند. بلندی دقیقاً روی هدف قفل می‌شود (‎-16.0 LUFS‎). روی برداشت سخت یقه‌ای در مقایسه با نسخه ۲: کف نویز ‎-64.6‎ به‌جای ‎-62.9 dBFS‎، «س» تیز ‎+4.3‎ به‌جای ‎+8.4 dB‎، DNSMOS OVRL ‎3.03‎ به‌جای ‎2.99‎. دستور: `khordegir enhance-voice take.mp4 --preset podcast` (و `--plosive/--hum/--repair/--level/--tube`).

```bash
bash khordegir-studio/install-voice.sh                       # یک‌بار: مدل‌های هوش مصنوعی صدا (CUDA روی NVIDIA)
cd khordegir-studio
python3 -m khordegir enhance-voice take.mp4 --preview        # پیش‌نمایش ۱۵ ثانیه‌ای قبل/بعد
python3 -m khordegir enhance-voice take.mp4                  # → take-voice.mp4   (--preset light|max  --target-lufs -14)
python3 -m khordegir finish take.webm --voice podcast        # Finish با صدای بهترشده (+ لوگو)
python3 -m khordegir enhance-voice take.mp4 --warmth -2 --deess 60 --dereverb 70 --target-lufs -14   # تنظیم دستی هر مرحله
```

جزئیات: [`desktop/README.md`](desktop/README.md)

### انتشار در یوتیوب و پلی‌لیست‌ها / YouTube publishing & playlists

پلی‌لیست‌ها (`playlists/*.yaml`)، پروفایل کانال (`channel.yaml`، زمان‌های انتشار دوشنبه/چهارشنبه/جمعه/یکشنبه ساعت ۲۰:۰۰ UTC) و آپلود با همه‌ی فیلدها پرشده؛ راه‌اندازی OAuth: [`khordegir-studio/docs/youtube-publish.md`](khordegir-studio/docs/youtube-publish.md).
`khordegir playlist new|list|show|add|remove|move|status|sync|check|export|compile` · `khordegir publish videos/<slug> [--dry-run|--kit|--when|--video]` · `khordegir youtube login|logout|whoami` · `khordegir prompt --context` · `khordegir new` (بدون `--from`: پرامپت قسمت بعدی برنامه‌ریزی‌شده) — در استودیو: منوی **Channel**.

**YouTube Pro (2026-12-21):** Channel → **Connect YouTube…** (one button: the browser opens, you press Allow — [connecting](khordegir-studio/docs/youtube-publish.md#1-connecting-your-channel)), **Publish** in one click (pre-flight on the file → chapters + captions timed from the narration → resumable upload → captions → thumbnail → playlist → next free slot checked against the channel → processing check), **Analytics…** (totals with trend, per-video retention, traffic, countries, best slot, plain-language insights), **Exports of this video…** (every finished MP4 remembered with its settings; pick one to publish).
`khordegir youtube setup|login|status|stats|retime|preflight|exports` · `khordegir publish … [--force]`

**YouTube easy login (2026-12-21):** put the app's Google sign-in setup at **`khordegir-studio/config/google_oauth_client.json`** (git-ignored; Google's Desktop-app JSON or `{"client_id", "client_secret"}`; also `KHORDEGIR_GOOGLE_CLIENT*` or Studio → *Import setup*) and connecting is one button for everyone using that copy of the app: a first-run welcome card → system browser → **Allow** → the channel's name and avatar. Without it, a guided setup (a new project → Branding: app name, support email, homepage = your channel URL, privacy policy as a Google Doc — text provided → External + **Publish app**, so Brand Account channels work) picks up the downloaded file from Downloads by itself. Every problem — an API switched off, `client_user_mismatch` on a Brand Account channel, an account with no channel, `access_denied`, `redirect_uri_mismatch`, the Testing-mode 7-day end (warned ahead) — is one plain line with one **Fix it**. CLI: `khordegir youtube connect [--other-account] [--channel ID]` · `khordegir youtube import-client <file|--id … --secret …>` · `khordegir youtube fix <code>` · `khordegir youtube privacy-policy`. Analytics now uses one labelled date range everywhere (best posting slot included), explains empty countries, and counts a playlist's real items.

**Update in one click:** Help → **Update Khordegir Studio…** (badge when GitHub is ahead; desktop: App → Update…) — keeps your changes, fast-forward only, reinstalls only what changed, rolls back on failure, restarts and shows what changed. CLI: `khordegir update [--check|--rollback]` — [docs](khordegir-studio/docs/self-update.md).

## نصب

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e .
# برای ضبط walkthrough مرورگر:
python3 -m playwright install chromium   # یا channel=chrome با Chrome نصب‌شده
```

نیازمندی سیستم: `ffmpeg` + `ffprobe` در PATH، و یک فونت فارسی (Vazirmatn توصیه می‌شود).

## استفاده

```bash
# 1) رونویسی
ai-video-editor transcribe video.mp4 small > transcript.txt

# 2) یافتن بخش «سایت»
ai-video-editor timeline transcript.txt سایت آدرس => windows.txt

# 3) ساخت برچسب آدرس
ai-video-editor badge khosrowan.ir "سایت شخصی" -o overlay_url.png

# 4) ضبط جریان وب (مراحل در JSON)
ai-video-editor walkthrough steps.json -o wt/

# 5) تبدیل اسکرین‌شات‌ها به ویدیوی متحرک
ai-video-editor motion shots.json -o walkthrough.mp4

# 6) کامپوزیت نهایی
ai-video-editor compose video.mp4 overlays.json -o edited.mp4
```

### نمونه `steps.json` (ضبط walkthrough)

```json
[
  {"url":"https://khosrowan.ir/sport/","wait":1.5,"shot":"01_hero.png"},
  {"url":"https://khosrowan.ir/sport/","scroll_to":700,"wait":0.8,"shot":"02_howto.png"},
  {"url":"https://khosrowan.ir/sport/","scroll_into":"report","wait":1.0,"shot":"03_form.png"},
  {"url":"https://khosrowan.ir/wp-login.php","wait":1.5,"shot":"04_login.png"},
  {"url":"https://khosrowan.ir/wp-login.php","fill":{"#user_login":"user","#user_pass":"secret"},"wait":0.5,"shot":"05_login_filled.png"}
]
```

### نمونه `overlays.json` (کامپوزیت)

```json
[
  {"type":"badge","file":"overlay_url.png","x":90,"y":60,"start":27,"end":46},
  {"type":"pip","file":"walkthrough.mp4","x":36,"y":1512,"w":600,"h":338,"start":27.5,"end":47.5}
]
```

> مختصات برای قاب عمودی ۱۰۸۰×۱۹۲۰ است. پروژه قاب را به‌صورت قطعی می‌سازد
> (scale+pad) تا صرف‌نظر از متادیتای چرخش سورس، اُوِرلی‌ها همیشه سر جای خود باشند.

---

## یافته‌های تحقیق (چرا این‌ها بهترین‌ها هستند)

هنگام طراحی، بستر ابزارهای متن‌باز/مرتبط بررسی شد. خلاصه ارزیابی:

| ابزار | امتیاز | ارزیابی |
|---|---|---|
| **Kinocut** (KyaniteLabs) | ★★★★★ | MCP server برای ادیت ویدیو با agent؛ تایپ‌شده، guardrailed، «Video Receipt» برای تأیید کیفیت قبل انتشار. ایده‌آل برای Claude Code / Cursor / Hermes. |
| **FireRed-OpenStoryline** (Tencent) | ★★★★ | Agent کامل برای تولید ویدیو از گفتگو؛ تولید اسکریپت، پیشنهاد موسیقی، ذخیره «Skill» مشترک. سنگین‌تر و نیازمند مدل‌های بزرگ. |
| **ViralCutter** | ★★★☆ | تولید کلیپ از YouTube؛ بهینه برای Shorts/Reels، نه بررسی کامل. |
| **ai-video-editing-skill** (znyupup) | ★★★★ | یک فایل Skill برای agent ها که گردش‌کار کامل تحلیل→برنامه‌ریزی→پیش‌نمایش→رندر را تعریف می‌کند؛ الهام‌بخش برای طراحی API ما. |
| **VidioPy** | ★★★☆ | جایگزین مدرن MoviePy؛ برای کامپوزیت برنامه‌ای عالی اما ناپخته‌تر از ffmpeg. |
| **llm_video_editor** | ★★☆ | تولید دستور ffmpeg از زبان طبیعی؛ ساده و GUIمحور. |
| **DeadAir** | ★★★☆ | pipeline رونویسی→حذف سکوت/کلمات پرکننده→EDL؛ ایده خوب، پیاده‌سازی سنگین (Redis). |
| **PostHog/AudioNormalize (loudnorm)** | ★★★★ | استاندارد صنعت: نرمال‌سازی بلندی صدا با `loudnorm` (EBU R128). |

### تصمیم‌های معماری

- **ffmpeg به‌عنوان موتور رندر** — با وجود کتابخانه‌هایی مثل MoviePy/VidioPy، کل ffmpeg
  برای کنترل دقیق فیلترها (zoompan, xfade, overlay, loudnorm) و سرعت، بهترین انتخاب است.
- **faster-whisper** برای رونویسی — سریع، آفلاین، و با `language="fa"` خروجی فارسی قابل قبولی می‌دهد.
- **Playwright + سیستم Chrome** برای ضبط walkthrough — به‌جای ضبط فریم‌به‌فریم نمایشگر
  (که نیازمند X11 زنده است)، اسکرین‌شات‌های مرحله‌ای می‌گیریم و با zoompan متحرک می‌کنیم؛
  خروجی تمیزتر و قابل‌کنترل‌تر است.
- **PIL + arabic_reshaper + python-bidi** برای متن فارسی — بدون این‌ها حروف فارسی
  جدا و جهت‌دار درست رندر نمی‌شوند.
- **قاب عمودی قطعی (scale+pad)** — چرخش متادیتای گوشی‌ها می‌تواند مختصات را به‌هم بریزد؛
  پروژه قاب را اجباری می‌کند.

## ساختار

```
ai_video_editor/
  __init__.py
  transcribe.py   # faster-whisper
  timeline.py      # یافتن/ادغام بازه‌های زمانی
  overlay.py       # برچسب فارسی
  walkthrough.py   # ضبط مرورگر
  motion.py        # Ken Burns + crossfade
  compose.py       # کامپوزیت نهایی
  intro.py         # اینتروی پایین-سوم
  model.py         # مدل تایم‌لاین غیر-مخرب (Clip / Track / Project)
  scenes.py        # تشخیص نما (PySceneDetect)
  jumpcut.py       # ویرایش خودکار jump-cut از رونویسی
  captions.py      # زیرنویس کلمه‌به-کلمه + SRT/VTT
  export_timeline.py # خروجی OTIO / FCPXML / CMX3600 EDL
  render.py        # رندر تایم‌لاین (GPU NVENC)
  mcp_server.py    # سرور MCP برای ایجنت‌ها
  cli.py           # CLI
pyproject.toml
examples/
  steps.json
  shots.json
  overlays.json
  transcript.json
tests/
```

## مجوز

MIT

## Mazda Podcast editorial standard

The channel-specific guidance for topic selection, historical sourcing, scripts, cold opens, titles, thumbnails, calm editing, Shorts and analytics lives in [the Mazda Podcast Editorial & Growth Playbook](khordegir-studio/docs/MAZDA-PODCAST-EDITORIAL-PLAYBOOK.md). Per-episode independence is reviewed with the [Originality Audit Template](khordegir-studio/docs/ORIGINALITY-AUDIT-TEMPLATE.md). The concise rules are also included in `khordegir-studio/channel.yaml` so new creator packages inherit the channel's positioning and packaging standards. The playbook supplements — it does not replace — the calm-history and series-specific rules in `khordegir-studio/PRINCIPLES.md`.
