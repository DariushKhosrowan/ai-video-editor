# Khordegir Studio — اسلایدهای متحرک بدون کدنویسی

برای کانال **خرده‌گیر**: یک فایل متنی ساده (`video.yaml`) می‌نویسی، برای هر اسلاید یک **قالب** انتخاب می‌کنی و چند فیلد پر می‌کنی؛
یک دستور، برای هر اسلاید یک ویدیوی متحرک `slide-NN.mp4` (۱۹۲۰×۱۰۸۰، ۳۰ فریم، H.264) + تصویر `slide-NN.png` + `slides.pdf` + فایل‌های OBS
(`steps_data.lua`، تله‌پرامپتر `prompter.html`) می‌سازد. هیچ هوش مصنوعی و هیچ کدنویسی لازم نیست.

## نصب و باز کردن آسان با یک کلیک (راهنمای کامل: [START-HERE-GUIDE.md](START-HERE-GUIDE.md))
برای نصب یا بروزرسانی استودیو، فقط کافیست دستور زیر را در ترمینال اجرا کنید:
```bash
# نصب خودکار با یک دستور:
bash install.sh
# یا از طریق npm:
npm run setup

# بروزرسانی در هر زمان با یک دستور:
bash install.sh --update
# یا از طریق npm:
npm run update
```
**باز کردن استودیو با یک کلیک (بعد از نصب):**
- **ویندوز:** روی `khordegir-studio/Open-Khordegir-Studio.bat` دوبار کلیک کنید.
- **مک:** روی `khordegir-studio/Open-Khordegir-Studio.command` دوبار کلیک کنید.
- **لینوکس / ترمینال:** `bash khordegir-studio/open-studio.sh` یا `npm start`

پس از اجرا، مرورگر خودکار باز می‌شود و آدرس‌های زیر در دسترس‌اند (داخل ویرایشگر و کنسول دکمهٔ **📖 راهنما** تمام مراحل OBS و میکروفن را نشان می‌دهد):
- **ویرایشگر اسلایدها (۶۶ قالب، ۱۴ تم، ۴۰ ترنزیشن، سرعت آرام گام‌به‌گام و تست میکروفن زنده):** `http://127.0.0.1:3000/editor/`
- **کنسول پخش زنده و پرامپتر OBS:** `http://127.0.0.1:3000/obs/`
- **سورس بروزر برای ضبط در OBS:** `http://127.0.0.1:3000/obs-stage/`

## ساختن یک ویدیو
1. پوشه‌ی جدید:  `python3 -m khordegir new videos/my-video`  (یک `video.yaml` نمونه با همه‌ی قالب‌ها می‌سازد)
2. عکس‌ها را در `videos/my-video/img/` بگذار.
3. `video.yaml` را با هر ویرایشگر متنی باز کن؛ برای هر اسلاید قالب را انتخاب کن و متن‌ها/عددها را بنویس:
```yaml
title: اسم ویدیو
slides:
  - template: big_number        # عدد بزرگ که از صفر می‌شمارد
    number: 80
    suffix: "٪"
    color: danger               # accent = زرد (مثبت/کلیدی)  ،  danger = قرمز (بد)
    caption: شرکت‌هایی که باج دادند دوباره هدف حمله قرار گرفتند
    image: ransom.jpg
    source: Cybereason, 2022
    layout: SCAM                # SLIDE = اسلاید تمام‌صفحه ، SCAM = اسلاید + من (گوشه‌ی پایین-چپ خالی) ، CAM = فقط من
    say: متن تله‌پرامپتر این اسلاید...
```
4. ساخت:  `python3 -m khordegir build videos/my-video`  (یا روی `build.sh` دوبار کلیک کن)
5. خروجی در `videos/my-video/out/` است. برای کپی مستقیم در پوشه‌ی HarkStudio:
   `python3 -m khordegir build videos/my-video --copy-to ~/HarkStudio --copy mp4,png,steps,prompter`

## ضبط داخل استودیو، بدون OBS · Record in the studio (`/studio`)

۱. `python3 -m khordegir live videos/<ویدیو>` و در **Chrome یا Edge** این آدرس را باز کنید: **http://127.0.0.1:8765/studio**
۲. نمای اصلی فقط صحنه + تله‌پرامپتر + دکمه‌های بزرگ **Record** و **Next** است؛ بقیهٔ امکانات در منوها (File · Create · Edit ·
   Record · Export · View · Help) و **Preferences** (Ctrl+,) هستند. فهرست کامل قبل/بعد: [STUDIO-FEATURES.md](STUDIO-FEATURES.md).
۳. **Record → Devices…**: میکروفن (و در صورت تمایل وب‌کم تصویر‌در‌تصویر)، شمارش معکوس و پوشهٔ ضبط. **Record → Test microphone**.
۴. کلید **R** → مرورگر می‌پرسد کدام زبانه را به اشتراک بگذارد → **همین زبانه** → Share → ۳-۲-۱ → ضبط (صحنه ۱۹۲۰×۱۰۸۰ + صدای شما).
۵. با هر **→ / Space / PageDown** یک بیت جلو بروید (صحنه و پرامپتر با هم). **K** = مکث، **12 Enter** = پرش به بیت ۱۲، **F** = فقط صحنه.
۶. دوباره **R** = توقف. فایل در `recordings/take-….webm` ذخیره می‌شود و کنارش `….beats.json` (زمان هر بیت).
۷. **Export → Finish last take → MP4** یا `python3 -m khordegir finish recordings/take-….webm` (با `--rerender` اسلایدها
   دوباره با کیفیت کامل روی زمان‌بندی ضبط ساخته می‌شوند و صدای شما زیرشان می‌نشیند).

### موسیقی حال‌وهوا هنگام ضبط (فقط در هدفون) · Vibe music while recording

برای اینکه حین ضبط در حال‌وهوای آرام و دلنشین بمانید، یک موسیقی فقط در گوش خودتان پخش می‌شود — **هرگز وارد فایل ضبط نمی‌شود**.

- در نوار پایین: **🎧 ▶** پخش/مکث، **⏭** آهنگ بعدی (با محو شدن نرم)، **▾** تنظیمات (یا **Record → Vibe music while recording…**):
  روشن/خاموش (*Vibe music while recording* = با زدن **R** خودش شروع می‌شود)، انتخاب آهنگ (کتابخانهٔ داخلی + فایل‌های پوشهٔ
  `music/` پروژه؛ پیش‌فرض ★ **Atlantis — Audionautix**)، بلندی صدا، Fade in/out، کم شدن صدای موسیقی وقتی حرف می‌زنید،
  و مکث همراه با مکث/توقف ضبط. آهنگ با محو شدن نرم تکرار می‌شود. **↺ Reset to defaults** فقط همین تنظیمات را برمی‌گرداند؛
  تنظیمات خودکار ذخیره می‌شوند.
- **با هدفون ضبط کنید تا میکروفن موسیقی را نگیرد.** ضبط فقط صدای میکروفن را می‌گیرد؛ موسیقی تنها از راه بلندگو و هوا
  می‌تواند به میکروفن برسد.
- دکمه‌هایش اسلاید را عوض نمی‌کنند و کلیدهای جهت‌نما همیشه فقط اسلاید را جابه‌جا می‌کنند. بدون اینترنت هم کار می‌کند.
- **خروجی صدا (Output device)** در **▾**: «System default»، **🔈 Laptop speakers** (بلندگوی لپ‌تاپ — حتی وقتی میکروفن
  BOYA در جک ترکیبی است و سیستم بلندگو را «unavailable» نشان می‌دهد)، جک هدفون، HDMI، بلندگوی USB یا بلوتوث. فقط
  موسیقی حال‌وهوا به آن خروجی می‌رود؛ ضبط همچنان فقط صدای میکروفن است. انتخاب شما ذخیره می‌شود و اگر دستگاه جدا شود،
  بی‌صدا روی System default پخش می‌شود تا دوباره وصل شود.
- **🔈 Make laptop speakers available** (لینوکس؛ یا در ترمینال `python3 -m khordegir audio speakers --on`): درگاه
  Speakers را با وجود پرچم «unavailable» فعال می‌کند، یک قانون WirePlumber می‌گذارد تا دوباره به هدفون برنگردد و خروجی
  جدیدی به نام «Laptop speakers» می‌سازد. اگر صدایی نیامد **Still silent? Try the next way** (به‌ترتیب: خاموش کردن
  Auto-Mute، پروفایل Pro Audio، سینک مستقیم). **↩ Undo** یا `--off` همه‌چیز را برمی‌گرداند. هیچ‌چیز با sudo اجرا
  نمی‌شود. برای گزارش مشکل: **Copy audio diagnostics** یا `python3 -m khordegir audio diagnose`.
- فایرفاکس نمی‌تواند خروجی را انتخاب کند؛ در آن صورت خود سرور استودیو موسیقی را در همان خروجی پخش می‌کند (یا از Chrome /
  اپ دسکتاپ استفاده کنید). بلندگوی نزدیک میکروفن یعنی موسیقی کمی در ضبط شنیده می‌شود — صدا را کم نگه دارید (هنگام
  حرف زدن خودش کم می‌شود). اگر سخت‌افزار بلندگو را قطع کند: `hdajackretask` یا بلندگوی USB/بلوتوث — جزئیات در
  `docs/vibe-music-output.md`.

### پرچم‌ها و ضبط دوباره از نقطهٔ درست · Flags & retakes

هر جا که تا آن لحظه همه‌چیز خوب ضبط شده، یک **پرچم** بگذارید؛ از آن به بعد ضبط از همان پرچم ادامه پیدا می‌کند.

- **A** یا دکمهٔ **⚑ Flag** (یا دکمهٔ ⚑ روی پرامپتر گوشی) = «تا اینجا خوب است». هم حین ضبط، هم بعد از توقف (پایان برداشت را علامت می‌زند).
- **R** وقتی پرچم دارید = **Record from ⚑n**: صحنه و پرامپتر به بیتِ آن پرچم برمی‌گردند، شمارش معکوس کوتاه، و ضبط از همان‌جا ادامه می‌یابد؛ هر چه بعد از پرچم بود جایگزین می‌شود.
- باز هم راضی نبودید؟ دوباره **R** = از همان پرچم. با **[** و **]** یا کلیک روی یک پرچم، پرچم قبلی را انتخاب کنید. یا **A** بزنید تا پرچم تازه بگذارید و از آن ادامه دهید. **×** روی هر پرچم آن را حذف می‌کند.
- **X** (یا ↺ روی گوشی) = **ضبط دوبارهٔ همین بیت**: ضبط می‌ایستد و بلافاصله از لحظه‌ای که این بیت روی صحنه آمد دوباره شروع می‌شود.
- **Export → Finish session** (یا Finish last take) همهٔ بخش‌ها را، هر کدام بریده‌شده سرِ پرچمش، به یک `‎<session>-final.mp4` می‌دوزد (نسخهٔ crisp هم کار می‌کند). بخش‌ها و پرچم‌ها در `recordings/<session>.session.json` می‌مانند و با رفرش صفحه از بین نمی‌روند. **Record → New session** = شروع از صفر.

تنظیمات (**File → Preferences → Flags & retakes** و **Recording**):

| گزینه | کار |
|---|---|
| Flags | روشن/خاموش کردن کل قابلیت (خاموش = هر Record یک برداشت جدا و مستقل). میان‌بر: **Record → Flags** |
| Flag every beat automatically | با هر Next خودکار پرچم می‌گذارد؛ می‌توانید از هر بیتی دوباره ضبط کنید |
| Countdown before a retake | شمارش معکوس جدا برای ادامه از پرچم (پیش‌فرض ۲ ثانیه) |
| Pre-roll before a retake | چند ثانیهٔ آخرِ قبل از پرچم را پخش می‌کند و ضبط درست وقتی تمام شد شروع می‌شود تا لحن‌تان یکی بماند (با هدفون) |
| Keep mic, camera & screen share live | بین برداشت‌ها اشتراک تب/میکروفن/وب‌کم باز می‌ماند؛ ادامه و X فوری و بدون پنجرهٔ اشتراک. **Record → Release…** آزادشان می‌کند |
| Warn when the mic clips or goes silent | اگر صدا بِبُرد (حلقهٔ قرمز دور نوار صدا) یا ۸ ثانیه سکوت باشد هشدار می‌دهد |

همهٔ کلیدها در **Preferences → Keys** قابل تغییرند (Flag، Retake، Timeline، پرچم قبلی/بعدی).

#### تایم‌لاین — انتخاب دقیق پرچم · Timeline

**⏱ Timeline** (یا **T**، یا دابل‌کلیک روی یک پرچم) جلسه را همان‌طور که در خروجی نهایی دوخته می‌شود نشان می‌دهد: پیش‌نمایش ویدیو، موج صدا، بیت‌ها با شماره و متن، و همهٔ پرچم‌ها.

| کار | کلید / ماوس |
|---|---|
| جابه‌جایی نشانگر پخش | کلیک یا درگ روی تایم‌لاین |
| پخش / توقف | Space یا K · J = دو ثانیه عقب و پخش · L = پخش |
| یک فریم عقب/جلو · یک ثانیه | ← / → · Shift+← / Shift+→ |
| شروع بیت قبلی/بعدی | ↑ / ↓ |
| مکث قبلی/بعدی صدای شما (بهترین جای برش) | , / . |
| پرچم قبلی/بعدی | [ / ] |
| گذاشتن پرچم سر نشانگر | M یا A یا Enter یا دابل‌کلیک |
| جابه‌جا کردن پرچم | سرِ پرچم را بکشید |
| حذف پرچم | Delete |
| ضبط از همین نقطه | R یا **● Record from here** |
| زوم | + / − / 0 (کل جلسه) · Ctrl+چرخ ماوس |
| چسبیدن به شروع بیت‌ها و مکث‌ها | روشن به‌طور پیش‌فرض · S خاموش/روشن · نگه‌داشتن Shift = بدون چسبیدن |

ناحیهٔ قرمز کم‌رنگ بعد از پرچم انتخاب‌شده یعنی ضبط بعدی همین بخش را جایگزین می‌کند.

## Record live with your own teleprompter (`khordegir live`) · ضبط زنده با تله‌پرامپتر شخصی

The studio stage (OBS) shows **only the visuals**; you read the narration on your **own** prompter
(second monitor, phone or tablet). One key in either window moves both together.

1. Start: `python3 -m khordegir live videos/english-convey-video1` (from `khordegir-studio/`). It prints:
   `Stage  http://127.0.0.1:8765/stage` · `Prompter http://127.0.0.1:8765/prompter` · `Phone http://<LAN-IP>:8765/prompter`
2. OBS → Sources → **+ Browser** → URL = the stage URL, 1920×1080, tick "Control audio via OBS" if you want the SFX.
3. Open the prompter URL on your second screen (or the LAN URL on a phone/tablet on the same Wi-Fi).
4. Press **Right / Space / PageDown** (or a presenter clicker) to go to the next beat; **Left / PageUp** = back,
   **B** = blank the stage, **Home/End** = first/last. Works in either window (or tap Next/Back, or the right/left half of the text on a phone).
5. Start recording in OBS and read. The prompter shows beat N/total, chapter, timer (click to reset), the next line
   dimmed, now/next thumbnails; **M** mirror (glass prompter), **+/−** font size, **T** thumbnails on/off.

Sync = Server-Sent Events from a tiny stdlib server (`khordegir/live.py`), with a BroadcastChannel relay between
pages of the same browser. Narration comes from `video.yaml` (same `say` as `steps.json`); the static `prompter.html`
from `build` still works. Port in use? `--port 9000`.

### راه‌اندازی خودکار — فقط اجرا کنید · It sets itself up
```bash
cd ~/Projects/ai-video-editor && git pull
cd khordegir-studio && python3 -m khordegir live
```
همین. خرده‌گیر خودش (۱) به محیط پایتون `<repo>/.venv` می‌رود (و اگر نبود با `--system-site-packages` می‌سازدش —
پایتون سیستمی اوبونتو «externally managed» است و `pip install` در آن کار نمی‌کند)، (۲) در پس‌زمینه بسته‌های
`wn`، `piper-tts`، `playwright` و `PyYAML`، Chromium برای «Finish → MP4»، فرهنگ لغت آفلاین و صدای آفلاین را نصب می‌کند
و در گوشهٔ استودیو نشان می‌دهد («Setting up offline English dictionary… 40%» و سپس «Ready»). تا آماده شود، فرهنگ لغت و
🔊 Read «Installing…» می‌گویند و بعد **بدون راه‌اندازی دوباره** کار می‌کنند. اگر استودیو از قبل روی همان پورت باز باشد همان
را باز می‌کند؛ اگر برنامهٔ دیگری پورت را گرفته باشد، پورت آزاد بعدی را برمی‌دارد. اگر Chromium مخصوص Playwright نباشد،
Finish خودش یک‌بار نصبش می‌کند (در لاگ همان کار دیده می‌شود) و اگر دانلود نشد از Chromium/Chrome نصب‌شده استفاده می‌کند.

- همه‌چیز را یک‌جا و با فهرست ✓/✗: `python3 -m khordegir setup` · فقط گزارش: `python3 -m khordegir setup --check`
- خاموش کردن: `KHORDEGIR_NO_VENV=1` (بدون .venv)، `khordegir live --no-setup` (بدون نصب پس‌زمینه)
- اینترنت کند/مسدود: هر مورد چند بار دوباره تلاش می‌کند؛ راه دستی هر مورد در `setup --check` چاپ می‌شود و در
  [`docs/self-setup.md`](docs/self-setup.md) آمده است (آینه‌ی PyPI با `PIP_INDEX_URL`، Chromium با `PLAYWRIGHT_DOWNLOAD_HOST`
  یا کپی `~/.cache/ms-playwright`، صدا با `voices --from <پوشه>`).

### خوانندهٔ آفلاین انگلیسی (🔊 Read بدون اینترنت)
وقتی صداهای آنلاین مرورگر کار نمی‌کنند (`synthesis-failed`)، گزینهٔ **Offline — Studio voice (English)** را خود
خرده‌گیر می‌خواند. خودکار نصب می‌شود (بالا را ببینید)؛ راه دستی: `.venv/bin/pip install piper-tts` و سپس
`python3 -m khordegir voices --install` (۶۳ مگابایت). اگر Hugging Face در دسترس نیست:
[`docs/offline-reader.md`](docs/offline-reader.md).

### فرهنگ لغت انگلیسی آفلاین روی پرامپتر
روی هر کلمهٔ پرامپتر بزنید: فقط انگلیسی — شکل پایهٔ کلمه، تلفظ (IPA و ▶)، میزان رایج بودن، **تصویر معنی‌ها** (از
Wikimedia Commons با نام سازنده و مجوز؛ بی‌اینترنت آیکون OpenMoji)، **تعریف ساده** به انگلیسی آسان (Simple English
Wiktionary، آفلاین) و سپس «More detail» از WordNet برای هر نقش دستوری: تعریف‌ها، مثال، مترادف‌ها (Synonyms) و متضادها
(Antonyms). **هر کلمهٔ داخل تعریف و مثال** قابل زدن است و همان‌جا معنی‌اش باز می‌شود (← برمی‌گردد)؛ جعبهٔ 🔍 با پیشنهاد
آفلاین هر کلمه‌ای را پیدا می‌کند (در My words هم). View → «Dictionary: read the word aloud when tapped» (پیش‌فرض خاموش؛
در Preferences → Prompter هم هست) کلمهٔ زده‌شده را بلند می‌خواند — هرگز هنگام ضبط. 📍 تعریف دلخواه را برای آن کلمه
سنجاق می‌کند و ★ در «My words» ذخیره می‌کند (خروجی CSV). هنگام ضبط هیچ‌چیز نشان داده نمی‌شود.
**تلفظ:** دکمهٔ ▶ (در پنجرهٔ فرهنگ لغت، My words، Word Play و Word Levels) به‌طور پیش‌فرض تلفظ **آفلاین** را پخش می‌کند:
صدای آفلاین خود استودیو روی همین کامپیوتر، وگرنه یکی از صداهای **روی دستگاهِ** مرورگر — هرگز صدای آنلاین گوگل یا مایکروسافت،
و هرگز منتظر اینترنت نمی‌ماند. دکمهٔ **🌐** کنار ▶ (فقط برای یک کلمه) **نمونهٔ آنلاین** را پخش می‌کند — صدای ضبط‌شدهٔ یک
گویندهٔ واقعی از Wiktionary / Wikimedia Commons — و فقط وقتی خودتان آن را بزنید. یک بار دانلود و نگه داشته می‌شود و دفعهٔ
بعد بی‌اینترنت پخش می‌شود. اگر اینترنت کند باشد یا قطع، نوار وضعیت آرام می‌گوید که نمونهٔ آنلاین نیامد و ▶ آفلاین همچنان کار
می‌کند. Preferences → Prompter → Dictionary → «Pronunciation source»: «Offline (default)» یا «Online sample when
available» (آن‌وقت ▶ اگر نمونه باشد آن را پخش می‌کند، وگرنه فوراً صدای آفلاین) — بی‌دکمهٔ Save همان لحظه ذخیره می‌شود و
«↺ Reset this section» آن را به آفلاین برمی‌گرداند. زدن ▶ / 🌐 اسلاید را عوض نمی‌کند (فقط کلیدهای ← →).
خودکار نصب می‌شود (~۳۴ مگابایت دانلود، ~۱۹۲ مگابایت روی دیسک؛ خود تصویرها هنگام نمایش از اینترنت می‌آیند)؛ راه دستی: `python3 -m khordegir setup` یا `python3 -m khordegir dictionary --install`.
فارسی به‌طور پیش‌فرض خاموش است؛ برای معنی فارسی، ترجمهٔ جمله و خط فارسی زیر پرامپتر:
`python3 -m khordegir dictionary --install --with-persian` و Preferences → Prompter → «Show Persian translations» —
[`docs/dictionary.md`](docs/dictionary.md).

**Word Play — بازی با کلمه‌های ذخیره‌شده:** View → «▶ Word Play…» (یا دکمهٔ ▶ Play در ★ My words) یک بازی کوتاه ~۱۰
مرحله‌ای فقط با کلمه‌هایی که ذخیره کرده‌اید: تصویر ← کلمه، تعریف ساده ← کلمه، کلمه ← تعریف، شنیدن ▶ (آفلاین؛ 🌐 نمونهٔ آنلاین فقط با درخواست شما) و نوشتن املا، پر کردن
جای خالی در جملهٔ مثال، مترادف/متضاد و جفت‌کردن کلمه با معنی. مرور فاصله‌دار (Leitner: ۱، ۲، ۴، ۸، ۱۶ روز) برای هر کلمه،
تعداد کلمه‌های موعد مرور، روزهای پیاپی (🔥) و XP. آفلاین کار می‌کند (تصویرها فقط با اینترنت)، کلید ۱–۴ / Enter / Esc و
لمسی؛ هنگام ضبط باز نمی‌شود — [`docs/word-game.md`](docs/word-game.md).

## ادامه از همان‌جا که ماند · Resumable jobs

هر کار چندمرحله‌ای (Finish → MP4، رندر، نصب و …) ادامه‌پذیر است: اگر وسط کار خطا داد، برنامه بسته شد یا برق رفت،
**Resume** کار را از همان مرحله‌ای که شکست ادامه می‌دهد و مرحله‌های تمام‌شده دوباره انجام نمی‌شوند.

- در استودیو، پنل کارها مرحله‌ها را با ✓ / ✗ / • نشان می‌دهد، با دلیل خطا و راه رفع آن، و سه دکمه: **Resume from failed step** (پیش‌فرض)، **Retry this step only** و **Start over**.
- بعد از بستن و باز کردن استودیو، کارهای نیمه‌تمام فهرست می‌شوند («Resume Finish → MP4 … (stopped at step 5/7: music)»).
- بعد از `git pull` و راه‌اندازی دوباره، Resume کار می‌کند؛ مرحله‌های تمام‌شده فقط وقتی دوباره ساخته می‌شوند که ورودی یا تنظیمات خودشان عوض شده باشد.
- خط فرمان: اجرای دوبارهٔ همان دستور خودش ادامه می‌دهد؛ `--restart` از اول، `--only STEP` فقط یک مرحله؛ `python3 -m khordegir jobs` فهرست و `python3 -m khordegir resume <id>` ادامه.
- **ساختن پروژه** (`python3 -m khordegir generate videos/<slug>` یا Create → Generate pictures…): تصویرها از ویکی‌مدیا کامنز / وب / فایل خودتان / هوش مصنوعی، برش و اندازه، جدول مجوزها در `img/LICENSES.md`، صدای راهنما برای هر بیت، lint و استیل‌ها — همه بر اساس `generate.yaml`. هر بیت جدا ذخیره می‌شود: اگر وسط کار قطع شد، فقط بیت‌های ناتمام یا تغییرکرده دوباره ساخته می‌شوند. تصویر هوش مصنوعی بدون کلید API؟ فایل را با همان نام در پوشهٔ `drop/` پروژه بگذارید و Resume بزنید.
- **استیل‌ها، بهبود صدا، Shorts و نصب** هم ادامه‌پذیرند: `stills` هر اسلاید را جدا نگه می‌دارد، `enhance-voice` صدای تمیزشده را قبل از ساخت فایل نهایی ذخیره می‌کند، `shorts` کلیپ‌های عمودی ۹:۱۶ را از بازه‌های `metadata.json` می‌سازد، و `setup` مرحله‌هایش را در پنل کارها نشان می‌دهد.
- **ساخت زمان‌بندی‌شده**: ساخت خودکار ویدیو روی شاخهٔ `video/<slug>` وضعیتش را (`BUILD-STATE.json` و مانیفست) ذخیره می‌کند؛ اگر قطع شود، اجرای بعدی با `python3 -m khordegir autobuild resume` از همان بیت ادامه می‌دهد، حتی روی یک کپی تازه از مخزن.
- **مکث و ادامه (Pause / Resume)**: در پنجرهٔ **Exports & Uploads** کنار هر کار دکمهٔ **Pause** و بالای فهرست **Pause all** هست (در منوی سینی/Tray و پنل کارهای استودیو هم). خروجی در یک نقطهٔ امن می‌ایستد — بعد از مرحلهٔ فعلی یا بعد از بیت فعلی رندر — و CPU/GPU آزاد می‌شود؛ آپلود یوتیوب بعد از تکهٔ فعلی (۴ مگابایت) می‌ایستد و نشانی جلسهٔ آپلود و تعداد بایت‌ها نگه داشته می‌شود. کار متوقف‌شده با برچسب **Paused** و درصد پیشرفت می‌ماند، با بستن استودیو، راه‌اندازی دوباره، به‌روزرسانی و حتی ری‌استارت کامپیوتر از بین نمی‌رود، جلوی خاموش شدن کامپیوتر را نمی‌گیرد و در هشدار بستن و «When all jobs finish» شمرده نمی‌شود. هر وقت خواستید **Resume** (یا **Resume all**) را بزنید تا از همان‌جا ادامه دهد. اگر جلسهٔ آپلود یوتیوب بیش از حدود یک هفته بماند، آپلود به‌طور تمیز از اول شروع می‌شود. خط فرمان: `python3 -m khordegir upload-worker pause|resume|pause-all|resume-all` (و `export-worker`).
- **ویرایشگر** (`/editor/`): هر تغییر ذخیره‌نشده هم در مرورگر و هم روی سرور خودکار ذخیره می‌شود. اگر تب یا مرورگر بسته شد، دفعهٔ بعد می‌پرسد «Restore unsaved changes from <ساعت>؟» — **Restore** یا **Discard**. با Save پیش‌نویس پاک می‌شود.

جزئیات: `docs/resumable-jobs.md`.

### تنظیمات به خاطر سپرده می‌شوند · Settings

- هر زبانهٔ Preferences و هر بخش Export دکمهٔ **↺ Reset … to defaults** خودش را دارد و فقط همان بخش را به پیش‌فرض برمی‌گرداند.
- **View → Remember view & prompter for this project only**: اندازه و فونت متن، سرعت خواندن، چیدمان و گزینه‌های View فقط برای این پروژه نگه داشته می‌شوند؛ پروژه‌های دیگر تنظیمات پیش‌فرض شما را دارند.
- **Preferences → Appearance → Theme**: ظاهر روشن یا تیره برای منوها، پنجره‌ها، پنل‌ها و پنجرهٔ Exports & Uploads — **System** (پیش‌فرض؛ همراه با تنظیم روشن/تیرهٔ کامپیوتر، بلافاصله و بدون بارگذاری دوباره)، **Light** یا **Dark**. **Prompter always dark** (پیش‌فرض روشن) متن پرامپتر را حتی در تم روشن تیره نگه می‌دارد تا جلوی دوربین و پشت شیشهٔ تله‌پرامپتر خوانا باشد. تم هرگز خود ویدیو را تغییر نمی‌دهد: صحنه، اسلایدها و فریم‌های خروجی دقیقاً همان می‌مانند.
- **Preferences → Profiles**: کدام زبان کدام پروفایل خروجی را بگیرد (همان نقشهٔ Export → Profile)، با افزودن زبان و Reset.

### پروفایل‌های خروجی (برند) · Export profiles

در Export… بخش **Profile**: «Mazda Podcast» برای ویدیوهای انگلیسی (لوگوی M طلایی، تم mazda-media) و «خرده‌گیر» برای ویدیوهای فارسی (زیرنویس راست‌به‌چپ، تم khordegir-dark). حالت **Auto** زبان ویدیو را از فیلد `language:` یا از متن روایت تشخیص می‌دهد و نشان می‌دهد («Auto: Khordegir (detected Persian)»). انتخاب شما برای هر پروژه به خاطر سپرده می‌شود. لوگوی خرده‌گیر هنوز در مخزن نیست: با دکمهٔ **Logo…** آن را تعیین کنید (تا آن موقع واترمارک خاموش است). جزئیات: `docs/export-profiles.md`.

## قالب‌ها (۴۶ قالب آماده)
فهرست کامل با تصویر و فیلدها: [`khordegir/gallery/GALLERY.md`](khordegir/gallery/GALLERY.md) — اسم‌ها:
- **اصلی و پایه:** `title_card` `big_number` `image_text` `bar_chart` `bullet_list` `line_chart` `compare` `counter_grid` `quote` `section_break` `image_full` `three_cards` `chat` `timeline` `chart` (از فایل JSON) `layers` (طرح لایه‌ای JSON) `cam` `article_zoom` `icon_grid` `quote_photo` `stat_split` `mascot_talk`
- **خبری و تحلیلی (B1):** `breaking_news` (خبر فوری) · `fact_check` (درستی‌سنجی) · `two_source_compare` (مقایسه دو منبع) · `by_the_numbers` (به زبان آمار)
- **آموزشی و توضیحی (B2):** `definition_card` (تعریف واژه) · `vocabulary_card` (لغت + IPA) · `quiz_poll` (کوئیز/نظرسنجی) · `flashcard_flip` (فلش‌کارت چرخشی) · `mistake_vs_correct` (غلط در برابر درست) · `step_by_step` (گام‌به‌گام)
- **شبکه‌های اجتماعی و شورتس (B3):** `hook_title` (تیتر قلاب) · `list_countdown` (فهرست شمارش معکوس) · `before_after` (پرده قبل/بعد) · `comment_reply` (پاسخ به کامنت)
- **پادکست و گفتگو (B4):** `audiogram` (آدیوگرام موج صدا) · `guest_card` (کارت مهمان) · `chapter_card` (کارت فصل)
- **داده و نمودار v2 (B5):** `comparison_table` (جدول مقایسه) · `bar_race` (مسابقه میله‌ای) · `donut_chart` (دونات/دایره‌ای) · `map_choropleth` (نقشه آماری آفلاین)
- **روایی و عروسک (B6–B7):** `newspaper_clip` (بریده روزنامه) · `polaroid_wall` (دیوار پولاروید) · `mascot_pip` (اسلاید + عروسک تصویر در تصویر)

نکته‌ها:
- رنگ و تأکید داخل متن: `*زرد*` ، `~قرمز~` ، `_خاکستری_` ، `==هایلایت==` ، `__زیرخط__` ، `~~خط‌خورده~~`
- **موتور کامل انیمیشن استودیو (بخش A کامل · A1 تا A8):** ۵ شخصیت حرکتی (`motionPersonality`: `editorial` / `calm` / `punchy` / `playful` / `news`)، ۱۴ انیمیشن متن ایمن برای فارسی (`textMotion`)، ابزار رسم و مرف مسیرهای SVG بدون پلاگین (`A.drawPath`, `A.morphPath`, `A.maskWipe`, `A.blobReveal`, `A.lineArtReveal`)، ۳۲ ترنزیشن قطعی در ۶ دسته (`transition` + `transitionTiming`)، دوربین مجازی قطعی با ۸ پریست دالی/پارالاکس/فوکوس/لرزش (`camera` با سقف زوم `1.06` به‌جز نقشه)، ۸ اتمسفر ذرات و آب‌وهوای بذردار (`ambience`: غبار، بوکه طلایی، کاغذرنگی، جرقه، باران، برف، شبکه خبری) و بسته نمودار نسخه ۲ (`barRace`, `donut`, `pie`, `area`, `scatter`, `choropleth`) — همگی کاملاً آفلاین و سه‌فرمته (`16:9`، `9:16`، `1:1`).
- برای عوض کردن سبک خودکار هر اسلاید: `seed: 2` یا `variant: mask` (rise/slide/mask/blur/scale) یا `motion: zoom-out`.
- طول کلیپ: `duration: 20` (پیش‌فرض ۶ ثانیه؛ ۲٫۵ ثانیه‌ی آخر کاملاً ثابت است چون OBS روی فریم آخر می‌ماند).
- قدم‌های بیشتر روی یک اسلاید (هر PageDown در OBS): `steps: [{say: "...", layout: SCAM}]`
- فقط چند اسلاید:  `--only 3,9-12` ؛ فقط عکس و PDF (سریع):  `--no-video`
- ساخت دوباره فقط اسلایدهای تغییرکرده را می‌سازد.
- نشانه‌های صدا (برای افکت در تدوین): `out/sound_cues.txt`

## دستورها
| دستور | کار |
|---|---|
| `python3 -m khordegir build videos/X` | ساخت همه‌چیز |
| `python3 -m khordegir new videos/X` | ویدیوی جدید از نمونه |
| `python3 -m khordegir import script.txt -o videos/X/video.yaml` | ساخت video.yaml از متن اسکریپت با نشانه‌های `[عدد ۸۰٪ \| ...]` |
| `python3 -m khordegir render spec.json -o out.mp4` | یک نمودار/طرح از فایل JSON |
| `python3 -m khordegir gallery` | ساخت تصویر پیش‌نمایش قالب‌ها |
| `python3 -m khordegir lipsync audio.wav -o track.visemes.json` | تحلیل آفلاین صدا به ویزیم‌های لب (هم‌ترازسازی آوایی فارسی/انگلیسی + Coarticulation) و فایل پروزودی `*.prosody.json` |
| `python3 -m khordegir prosody audio.wav -o track.prosody.json` | تحلیل آفلاین لحن صدا (بلندی RMS/dB، زیر و بمی F0/YIN، مکث و تاکید) |
| `python3 -m khordegir calibrate sample.wav -o profile.json` | کالیبراسیون ۱۰ ثانیه‌ای گوینده (میانهٔ F0، بازهٔ زیر و بمی، کف نویز و آستانهٔ گیت) |
| `python3 -m khordegir import-rig character.svg -o rig.json` | ورود آفلاین فایل SVG با لایه‌های نام‌گذاری‌شده (فارسی/انگلیسی) به درخت ۱۸ بخشی با پیوت خودکار |
| `python3 -m khordegir index` | بازسازی خودکار فهرست قالب‌ها و تم‌ها |
| `python3 -m khordegir render videos/X --formats 16:9,9:16,1:1` | رندر فریم‌به‌فریم چندفرمته به MP4/PNG + OBS |
| `python3 -m khordegir editor` | ویرایشگر بصری + پیش‌نمایش زنده با صدا و بازرس کامل عروسک |

## شخصیت کارتونی سخنگو، عروسک‌گردانی با لحن صدا و سیستم چندشخصیتی (`mascot_talk` / Red Eagle Mascot)
قالب **`mascot_talk`** و لایهٔ اختیاری **`mascot:`** روی هر اسلاید دیگر، شخصیت کارتونی **عقاب قرمز** (و ۴ شخصیت دیگر روی همین ریگ ۱۸ بخشی) را با ریگ لایه‌لایهٔ SVG، **لحن صدای گوینده** (پروزودی)، هم‌ترازسازی آوایی و فنرهای تحلیلی هدایت می‌کند — کاملاً **آفلاین** و قطعی:

- **تحلیل آفلاین صدا، هم‌ترازسازی آوایی و کالیبراسیون گوینده (`mascot_lipsync.py`)**:
  ```bash
  python3 -m khordegir lipsync examples/mascot-demo/narration.wav \
    -o examples/mascot-demo/narration.visemes.json \
    -t examples/mascot-demo/transcript.json   # اختیاری (هم‌ترازسازی آوایی فارسی/انگلیسی + Coarticulation)

  python3 -m khordegir calibrate sample.wav -o speaker.calibration.json
  ```
  این دستور هم‌زمان فایل **`narration.prosody.json`** را کنار فایل ویزیم می‌سازد (شامل بلندی صدا RMS/dB، زیر و بمی صدا F0 با الگوریتم YIN، تغییر زیر و بمی `pitch_delta`، فلگ‌های صحبت/مکث و قله‌های تاکید در ۳۰ فریم بر ثانیه).
- **سیستم سفارشی‌سازی کامل عروسک (Puppet Schema v2 · `puppet:` در `video.yaml`) و تب «عروسک» در ویرایشگر (`Puppet Inspector`)**:
  - **درخت ۱۸ بخشی (Parts Tree) + ورود آفلاین SVG (`import-rig`)**: `body`, `head`, `beak_upper`, `beak_lower`, `eye_l`, `eye_r`, `pupil_l`, `pupil_r`, `lid_l`, `lid_r`, `brow_l`, `brow_r`, `crest`, `wing_l`, `wing_r`, `tail`, `legs`, `accessories` (با کنترل موقعیت X/Y، چرخش، مقیاس، پیوت، `zOrder`، ضخامت خط دور و نمایش/مخفی).
  - **۵ شخصیت روی یک ریگ + حالت دیالوگ (`dialogue:`)**: عقاب قرمز (`red_eagle`)، جغد وسپر (`vesper_owl`)، کبوتر پیپ (`pip_pigeon`)، مرغ مگس میج (`midge_hummingbird`) و لاک‌پشت بارنابی (`barnaby_tortoise`) با نوبت‌دهی خودکار، نگاه متقابل (`other`) و واکنش شنونده (`nodding`, `interested`, `skeptical`, `surprised`, `laughing`, `thoughtful`).
  - **۶ لباس، ۷ پوستهٔ فصلی/استودیویی و ۱۳ اکسسوری با تعویض زمان‌بندی‌شده**: لباس‌های `default`, `formal`, `podcast`, `royal`, `street`, `cozy`؛ پوسته‌های `classic`, `nowruz`, `yalda`, `winter`, `autumn`, `neon_studio`, `noir`؛ و تعویض قطعی در زمان `t` از طریق `accessoryTimeline` یا تگ‌های متنی `[acc:top_hat,monocle]` و `[outfit:formal]`.
  - **۱۰ پریست تک‌کلیکی آماده**: `calm`، `lively`، `dramatic`، `newsreader`، `comedian`، `whisper`، `shouting`، `sleepy`، `angry`، `excited` به‌همراه ذخیره/بارگذاری پریست کاربری، خروجی/ورودی JSON، کپی/پیست، بازنشانی، قفل پالت برند (`paletteLock`) و مقایسهٔ A/B.
  - **فیزیک فنر واقعی (`stiffness`, `damping`, `mass`) و حرکت ثانویه**: حل تحلیلی فنر در حالت‌های Underdamped / Critical / Overdamped، لرزش پرها (`featherJiggle`)، دنباله‌روی تاج بال (`crestOverlap`)، تداوم حرکت بال (`wingFollowThrough`) و کشش/فشردگی با حفظ دقیق حجم (`scaleX × scaleY = 1`).
  - **تنظیمات جمله‌ای و منحنی کی‌فریم (Per-Sentence & Keyframed Tone Curves)**: تغییر پریست، احساس، ژست، نگاه و گِین‌ها در طول زمان روی هر جمله یا کی‌فریم.
  - **۱۵ احساس + تگ‌های متنی + احساس خودکار از صدا + ۹ ژست و سیستم نگاه (Gaze)**.
- **حالت زندهٔ OBS (`obs-stage`) با میکروفون اختیاری (<100ms)، حذف نویز، PTT و Web MIDI / Stream Deck**:
  با باز کردن `http://127.0.0.1:3000/obs-stage/?project=X&mic=1` (یا فعال‌کردن `micReactive` در کنسول OBS) صدای زندهٔ میکروفون از طریق Web Audio (`AnalyserNode` + فیلتر HPF 80Hz + گیت نویز + YIN F0) با کلیدهای میانبر (`1–0` احساس‌ها، `Q–O` ژست‌ها، `Space` برای Push-to-Talk، `H` برای HUD و نمایشگر تاخیر) و پشتیبانی آفلاین از Web MIDI و Stream Deck مستقیم همین ریگ را در زمان واقعی هدایت می‌کند و هنگام خاموشی میکروفون به فایل پروزودی JSON برمی‌گردد.
- **پروژهٔ نمونه و تست‌ها**:
  - پروژهٔ نمونه: `examples/mascot-demo/` (`video.yaml`, `narration.wav`, `narration.visemes.json`, `narration.prosody.json`, `transcript.json`)
  - تست‌های خودکار:
    ```bash
    PYTHONPATH=. python3 -m unittest discover -s tests -v
    node --test tests/test_stage_render.mjs
    ```

مستندات فنی: [ARCHITECTURE.md](ARCHITECTURE.md) · [HANDOFF.md](HANDOFF.md) · [ROADMAP.md](ROADMAP.md) · [LICENSES](LICENSES)


## Creator Quest — from idea to published video (5 steps)

1. **Open the quest:** `python3 -m khordegir live videos/<any-video>` → open `http://127.0.0.1:8765/quest`
   (or open `khordegir/live_ui/quest.html` directly). XP, streak, weekly goal and "next tiny step" guide you.
   Without a project: `python3 -m khordegir.creator_api` → `http://127.0.0.1:8766/quest` (streaks, quests, YouTube stats — see below).
2. **Generate the package (free):** quest step 2 → *Copy master prompt* → paste into
   [Google AI Studio](https://aistudio.google.com) → paste Gemini's answer back → *Ingest package*.
   Same from the terminal: `python3 -m khordegir new <name> --from package.md` (`MASTER-PROMPT.md` is the prompt).
3. **Make the images:** generate each prompt in `videos/<name>/image-prompts.txt` (16:9) and save it with the
   exact file name (e.g. `b012-office-meeting.jpg`, any image format) into `videos/<name>/drop/`.
4. **Place them:** `python3 -m khordegir images videos/<name>` — lists what's missing, validates size/aspect and
   crops every drop-in to 1920×1080 into `img/`. Repeat until "all placed ✓".
5. **Build → record → publish:** `khordegir lint` / `stills` → `khordegir live videos/<name>` (OBS stage + phone
   prompter) → upload with the description, chapters, tags and pinned comment from `package.md`.


## کوئست سازنده: استریک، XP و آمار واقعی یوتیوب · Creator Quest motivation layer

صفحهٔ `/quest` حالا یک «بازی سازنده» است، فارسی و راست‌به‌چپ، که با آمار واقعی کانالت زنده می‌شود:

* **استریک هفتگی** (نه روزانه): هر هفته (شنبه تا جمعه) که حداقل یک ویدیو منتشر کنی، استریک یکی بالا می‌رود.
  هفتهٔ جاری تا تمام نشده «نشکسته» حساب می‌شود و یک هفتهٔ جاافتاده را **توکن یخ ❄️** خودکار پوشش می‌دهد
  (۱ توکن در شروع، هر ۴ هفتهٔ پیاپی یک توکن تازه، حداکثر ۲). هدف هفتگی (۱ تا ۳ ویدیو) در تنظیمات.
* **کوئست روزانه و هفتگی** (نوشتن فیلم‌نامه، ضبط، تدوین، انتشار، جواب به کامنت‌ها…). بعضی خودکار تأیید
  می‌شوند (مثلاً «یک ویدیو منتشر کن» یا «ویدیوی آخرت از میانگین ۴۸ ساعته بگذرد»). وقتی کوئست‌های امروز تمام
  شد، صفحه می‌گوید «بقیهٔ روز مال خودت» — بدون اعلان، بدون سرزنش.
* **XP و سطح** با انیمیشن و صدای level-up، **دستاوردها** (اولین ویدیو، ۱۰ ویدیو، ۱٬۰۰۰ بازدید، ماندگاری بالای ۵۰٪،
  استریک ۴ هفته، رکورد شخصی…) با نوار پیشرفت، **پیشرفت تا هدف بعدی** (مشترک / بازدید / ویدیو).
* **جعبهٔ شانسی** 🎁: نکتهٔ سازنده، تم تزئینی صفحه یا XP اضافه — فقط تزئینی، بدون پول. هر کوئست هفتگی و هر انتشار
  یک جعبه باز می‌کند؛ قابل خاموش‌کردن.
* بعد از انتشار، کارت **«شتاب»**: ویدیوی بعدی را تا ۴۸ ساعت شروع کن (+۳۰ XP). **رکورد شخصی** جشن می‌گیرد و
  **مرور هفته** خلاصهٔ هفتهٔ گذشته را نشان می‌دهد.

**باز کردن:** `python3 -m khordegir.creator_api` → `http://127.0.0.1:8766/quest` (بدون پروژه)، یا
`python3 -m khordegir live videos/<name>` → `http://127.0.0.1:8765/quest`. داده‌ها فقط روی همین کامپیوتر:
پوشهٔ `khordegir-studio/.creator/` (در `.gitignore`؛ با `KHORDEGIR_CREATOR_DIR` عوضش کن). مسیرهای `/creator/*`
فقط از خود کامپیوتر (127.0.0.1) جواب می‌دهند، حتی وقتی پرامپتر روی شبکهٔ محلی باز است.

### وصل کردن یوتیوب (یک بار، ~۱۰ دقیقه)
1. به [console.cloud.google.com](https://console.cloud.google.com) برو → پروژهٔ تازه بساز.
2. **APIs & Services → Library**: هر دو را **Enable** کن: `YouTube Data API v3` و `YouTube Analytics API`.
3. **OAuth consent screen**: نوع **External** → نام برنامه و ایمیلت → در **Scopes** این دو را اضافه کن (اختیاری ولی
   تمیزتر): `.../auth/youtube.readonly` و `.../auth/yt-analytics.readonly` → در **Test users** ایمیل گوگل خودت را
   (همان حسابی که کانال دارد) اضافه کن. برنامه را در حالت *Testing* نگه دار.
4. **Credentials → Create credentials → OAuth client ID → Application type: Desktop app** → **Download JSON**.
5. فایل را در `khordegir-studio/.creator/youtube-client.json` بگذار (یا متغیرهای محیطی
   `KHORDEGIR_YT_CLIENT_ID` و `KHORDEGIR_YT_CLIENT_SECRET`، یا `KHORDEGIR_YT_CLIENT_FILE=/مسیر/فایل.json`).
6. صفحهٔ کوئست را **روی همین کامپیوتر** از `http://127.0.0.1:<port>/quest` باز کن → «▶ اتصال به یوتیوب» →
   حساب را انتخاب کن → هشدار «Google hasn't verified this app» → *Continue* (برنامهٔ خودت است) → اجازه بده.
   توکن در `.creator/youtube-token.json` (فقط‌خواندنی برای خودت، chmod 600) ذخیره می‌شود؛ «قطع اتصال» آن را
   باطل و پاک می‌کند.

دسترسی فقط **خواندنی** است (`youtube.readonly` + `yt-analytics.readonly`). آمار هر ۱۵ دقیقه (قابل تنظیم) و با
دکمهٔ «به‌روزرسانی» تازه می‌شود و در `.creator/youtube-cache.json` کش می‌شود. در حالت Testing گوگل توکن را بعد
از ۷ روز باطل می‌کند؛ صفحه این را نشان می‌دهد و فقط باید دوباره «اتصال» بزنی (یا برنامه را Publish کنی).
**بدون اتصال:** «ورود دستی» (مشترک، بازدید، آخرین ویدیو) یا «CSV از Studio»: در YouTube Studio → Analytics →
Advanced mode → Export current view → Comma-separated values → فایل `Table data.csv` را وارد کن.

**English — connecting YouTube.** (1) Google Cloud Console → new project. (2) Enable *YouTube Data API v3* and
*YouTube Analytics API*. (3) OAuth consent screen: External, add the scopes `youtube.readonly` and
`yt-analytics.readonly`, add your own Google account under **Test users**, keep it in Testing. (4) Credentials →
OAuth client ID → **Desktop app** → download the JSON. (5) Save it as `khordegir-studio/.creator/youtube-client.json`
(gitignored) or set `KHORDEGIR_YT_CLIENT_ID` / `KHORDEGIR_YT_CLIENT_SECRET` (or `KHORDEGIR_YT_CLIENT_FILE`).
(6) Open `http://127.0.0.1:<port>/quest` on the same computer → *Connect YouTube* → accept (the "unverified app"
screen is expected for your own test app). The local server handles the loopback redirect
(`http://127.0.0.1:<port>/creator/yt/callback`, PKCE) and stores the refresh token in `.creator/youtube-token.json`
(mode 600, never committed). Testing-mode tokens expire after 7 days; the page then asks you to connect again.
Offline: manual entry or a YouTube Studio *Table data.csv* export.

## ویدیوی جدید در ۵ قدم — کیت سبک `viral-v1` (بازتولیدپذیر)

هر ویدیوی جدید فقط **داده** است: یک `video.yaml` + عکس‌ها. همهٔ انیمیشن‌ها، ترنزیشن‌ها، حرکت دوربین، صداها و
چیدمان‌ها از کیت منجمد `viral-v1` می‌آیند و دیگر برای هر ویدیو دوباره ساخته نمی‌شوند. جزئیات: [REPRODUCE.md](REPRODUCE.md).

```bash
python3 -m khordegir prompt                          # ۱) پرامپت اصلی (از کاتالوگ ساخته می‌شود) → AI Studio → package.md
python3 -m khordegir new my-video --from package.md  # ۲) ساخت پروژه
python3 -m khordegir images videos/my-video          # ۳) عکس‌ها با همان نام‌ها در drop/ → img/
python3 -m khordegir lint videos/my-video            # ۴) بررسی؛ در صورت خطا:
python3 -m khordegir prompt --repair videos/my-video #    متن اصلاح را به همان چت Gemini بدهید
python3 -m khordegir live videos/my-video            # ۵) ضبط در http://127.0.0.1:8765/studio (کلید R) — بدون OBS
python3 -m khordegir finish videos/my-video/recordings/take-….webm   # ۶) خروجی MP4
```

- کاتالوگ اجزا و قواعد: `khordegir/styles/viral-v1/catalog.json` · اسکیمای JSON: `video.schema.json`
- قفل نسخه: `python3 -m khordegir catalog --style viral-v1 --check` — اگر موتور تغییر کند، `viral-v1` دست نمی‌خورد و `viral-v2` ساخته شده است (پایین‌تر).
- اثبات بازتولید: `python3 -m khordegir golden videos/english-convey-video1` → `golden: REPRODUCED`
- اجزای جدید: نقشهٔ فصل‌ها `chapter_map` (نمای کلی، ورود به هر فصل با زوم، پایان با تیک همهٔ فصل‌ها)،
  `zoom_to_detail`، `bad_vs_good`، `checklist_reveal`/`recap_stack`، `quote_highlight`، `end_screen`،
  و روی هر بیت: `cine_freeze` («صبر کن!»)، `cine_subscribe`، چیپ پیشرفت فصل.

## کیت سبک `viral-v2` — تدوین به سبک ویدیوهای وایرال (پیش‌فرض پروژه‌های جدید)

`viral-v2` همهٔ اجزای `viral-v1` را دارد، به‌اضافهٔ ۱۹ قالب تازه، ۶ ترنزیشن تازه و بررسی ریتم (pacing). کیت `viral-v1`
منجمد می‌ماند و ویدیوهای قبلی دقیقاً مثل قبل ساخته می‌شوند. کافی است در `video.yaml` بنویسید `style: viral-v2`
(دستور `khordegir new` خودش همین را می‌گذارد). نمونهٔ کامل: `examples/viral-v2-showcase/` (پیش‌نمایش:
`examples/viral-v2-showcase/preview/contact-sheet.jpg`).

### قالب‌های تازه
- **ساختار ویدیو:** `chapter_overview` فهرست فصل‌ها (حالت‌های overview / active / complete) ·
  `chapter_title` شروع هر فصل (شمارهٔ بزرگ، عنوان، نوار فصل n از N) · `chapter_progress` نوار «الان کجاییم» ۲ تا ۴ ثانیه‌ای بین فصل‌ها
- **سؤال و حلقهٔ باز:** `question_hook` سؤال از بیننده با گزینه و تایمر · `true_false` درست یا غلط؟ با مهر حکم ·
  `but_wait` کارت «صبر کن…» (حداکثر ۳ بار در هر ویدیو، درست قبل از پیچش داستان) · `top_countdown` شمارش معکوس N تایی
  (رتبه‌های بالاتر با «???» پنهان می‌مانند)
- **عدد و داده:** `stat_counter` شمارندهٔ کیلومترشماری · `data_reveal` نمودار میله‌ای/خطی با یادداشت روی نقطهٔ مهم ·
  `timeline_track` خط زمان با حرکت دوربین · `versus_split` رویارویی A و B · `map_pin` پرواز روی نقشه و سنجاق مکان
- **کلمه‌ها:** `kinetic_words` کلمه‌ها همزمان با گفتن ظاهر می‌شوند · `annotate_text` دایره، هایلایت، زیرخط، خط‌زدن و
  فلش روی جمله · `define_term` صفحهٔ دیکشنری برای یک اصطلاح · `quote_cinematic` نقل‌قول واقعی کلمه به کلمه با عکس گوینده
- **عکس:** `parallax_photo` عکس دوونیم‌بعدی با لایه‌های دور/سوژه/نزدیک · `split_screen` ۲ تا ۴ قاب کنار هم ·
  `name_tag` زیرنویس نام روی عکس تمام‌صفحه

زمان‌بندی همیشه با روایت است: هر فیلد `at` یا `*_at` یک کلمه از `say` همان بیت است (≈۱۵۰ کلمه در دقیقه).

### ترنزیشن‌ها
`flash` (فلش سفید) · `blur` (محوشدن متقاطع) · `ink` (ماسک جوهری) · `push` (هل دادن قاب) · `wipe` (پاک‌کردن با نوار
رنگی) · `punch` (ضربهٔ زوم) — به‌اضافهٔ قبلی‌ها: `cut match whip zoom mask leak burn glitch carry dim`. در `viral-v2`
خودکار و قطعی (با seed) انتخاب می‌شوند یا با `cine_transition:` روی بیت. در دک `viral-v1` این شش ترنزیشن مجاز نیستند.

### قواعد ریتم (lint بررسی می‌کند)
۱) تصویر بیت اول در ۳ ثانیهٔ اول عوض شود · ۲) هر ۲ تا ۴ ثانیه یک تغییر تصویری؛ بیتِ بالای ~۶٫۵ ثانیه بدون رویداد داخلی
(`*_at`، `cine_slam`، فهرست با `at`) هشدار می‌گیرد · ۳) هر ۲۰ تا ۴۰ ثانیه یک «قطع الگو» (صفحه‌ای از نوع دیگر) ·
۴) هر ۶۰ تا ۹۰ ثانیه یک قلاب دوباره (سؤال، `but_wait`، `true_false`، فصل تازه) · ۵) `but_wait` حداکثر ۳ بار ·
۶) دست‌کم ~۳۵٪ بیت‌ها عکس‌محور. پیام‌ها در `python3 -m khordegir lint videos/<نام>` با پیشوند `pacing:` می‌آیند.

### استفاده از پرامپت اصلی با هوش مصنوعی
1. `python3 -m khordegir prompt` → فایل `MASTER-PROMPT.md` (برای viral-v2؛ پرامپت قبلی: `MASTER-PROMPT-viral-v1.md`).
   یا در استودیو: Create → Copy master prompt.
2. متن زیر خط را در https://aistudio.google.com (Gemini) یا هر مدل توانا بچسبانید، فیلدهای `<<…>>` را پر کنید
   (متن یا موضوع، مخاطب، زبان، لحن) و کل پاسخ را در `package.md` ذخیره کنید.
3. `python3 -m khordegir new my-video --from package.md` → `python3 -m khordegir lint videos/my-video`.
4. اگر خطا بود: `python3 -m khordegir prompt --repair videos/my-video` و متن را به **همان چت** بدهید؛ YAML اصلاح‌شده را جایگزین کنید.
پرامپت از کاتالوگ ساخته می‌شود و هیچ‌وقت دستی ویرایش نمی‌شود؛ هوش مصنوعی فقط قالب و فیلد انتخاب می‌کند، نه انیمیشن.

### خروجی اختیاری RAEA (موتور رندر GPU)
`python3 -m khordegir raea videos/my-video` پوشهٔ `out/raea/` را می‌سازد: `edit.tsx` (کامپوزیشن React/TypeScript)،
`beats.json` و `public/` (عکس‌ها و فونت‌ها). اگر RAEA را خودتان نصب کرده باشید: `--render` (یا `--render --frame 45` برای یک فریم).
محدودیت‌ها:
- مجوز RAEA از نوع FSL-1.1-ALv2 است، پس **همراه استودیو عرضه نمی‌شود**؛ فقط فایل‌های منبع نوشته می‌شوند.
- **با RAEA واقعی آزمایش نشده** — فقط با یک شبیه‌ساز آزمایشی (`tests/raea_mock/`).
- **شکل‌دهی و راست‌به‌چپ فارسی در RAEA بررسی نشده**؛ اول یک فریم بگیرید و نگاه کنید.
- این خروجی نسخهٔ ساده‌شده است؛ **مرجع ظاهر همچنان صحنهٔ Chromium** است (`khordegir reel` / `build`).



#### سرعت و کیفیت ضبط · Performance

اگر لپ‌تاپ کند می‌شود یا صدا قطع‌ووصل دارد: **Preferences → Recording → Performance**

- **Quality**: 1080p 30 پیش‌فرض است؛ برای لپ‌تاپ‌های ضعیف‌تر **720p 30** را انتخاب کنید (حدود نصف بار). خروجی نهایی (Finish) همیشه 1920×1080 است.
- **Encoder → Auto**: اگر کامپیوتر انکودر سخت‌افزاری داشته باشد خودش آن را انتخاب می‌کند؛ در غیر این صورت سبک‌ترین انکودر نرم‌افزاری (H.264 یا VP8). VP9 سنگین‌ترین است.
- **Record the capture directly**: وقتی وب‌کم خاموش است، تصویر بدون بازکشی فریم‌به‌فریم مستقیم ضبط می‌شود (خیلی سبک‌تر).
- **Check this computer**: نشان می‌دهد کدام انکودرها سخت‌افزاری‌اند و استودیو کدام را استفاده می‌کند.
- میکروفون با نرخ نمونه‌برداری خودش ضبط می‌شود (بدون تبدیل نرخ که باعث تق‌تق و قطعی صدا می‌شد).
- اگر هنگام ضبط فریم یا صدا از دست برود، استودیو هشدار می‌دهد و آمار آن در فایل beats.json ذخیره می‌شود.

#### کارت گرافیک NVIDIA (لینوکس)

- `khordegir studio <project>` سرور را اجرا می‌کند و استودیو را در یک پنجرهٔ جدا (بدون تب و افزونه) روی کارت NVIDIA باز می‌کند (PRIME render offload). همین کار با `khordegir live <project> --open` هم انجام می‌شود.
- خروجی نهایی (Finish) و رندر reel وقتی لپ‌تاپ به برق وصل است با **NVENC** روی کارت NVIDIA انکود می‌شوند و CPU آزاد می‌ماند؛ روی باتری با CPU.
- `KHORDEGIR_GPU=nvidia` همیشه NVIDIA · `KHORDEGIR_GPU=cpu` هرگز · پیش‌فرض `auto` (حالا از **Preferences → Performance** هم تنظیم می‌شود؛ پایین را ببینید).
- `khordegir gpu` وضعیت کارت گرافیک، NVENC و برق را نشان می‌دهد. در استودیو: Preferences → Recording → **Check this computer**.
- نکته: Chrome در لینوکس انکود ویدیو را به NVIDIA نمی‌دهد (فقط VA-API روی Intel/AMD)؛ اگر ضبط هنوز سنگین بود، Quality را روی **720p 30** بگذارید.

### کارایی: برنامهٔ روان هنگام خروجی، کارت گرافیک روی برق، صرفه‌جویی روی باتری

**File → Preferences → Performance** (همان لحظه ذخیره می‌شود؛ ↺ برگرداندن همین بخش به پیش‌فرض):

- **Performance mode → Auto (پیش‌فرض)**: وقتی لپ‌تاپ به برق وصل است، خروجی‌ها روی کارت گرافیک انکود می‌شوند (NVIDIA **NVENC**، دیکود با **CUDA**)، بعد GPU داخلی (VAAPI / Quick Sync)، و در آخر CPU. روی **باتری**، زیر **۳۰٪** شارژ، یا وقتی باتری یا کارت گرافیک **داغ** است: هرگز کارت گرافیک RTX — GPU داخلی (یا CPU)، نصف رشته‌ها، اولویت پایین‌تر و یک خروجی در هر لحظه؛ به نفع سلامت باتری.
- حالت‌های دیگر: **Prefer GPU** (همیشه سریع‌ترین GPU، حتی روی باتری) · **CPU only** · **Keep my computer responsive** (کمترین اولویت، یک کار در هر لحظه).
- در همهٔ حالت‌ها خروجی با اولویتی **پایین‌تر از خود برنامه** اجرا می‌شود (`nice` و `ionice`) و ffmpeg دو هستهٔ CPU را برای پنجره آزاد می‌گذارد؛ پس پنجره هنگام خروجی کند نمی‌شود. اگر کل کامپیوتر بیش از ۵ ثانیه بالای ۸۵٪ مشغول باشد، مرحلهٔ بعدی به GPU می‌رود و رشته‌ها نصف می‌شوند.
- انکودر برای هر دستور ffmpeg و هر بخش (beat) جداگانه انتخاب می‌شود، نه وسط یک فایل؛ اگر GPU خطا بدهد همان مرحله بی‌درنگ با CPU دوباره اجرا می‌شود و آن GPU به خاطر سپرده می‌شود. کار تمام‌شده دوباره انجام نمی‌شود.
- در پنل کارها یک خط زنده می‌گوید با چه چیزی و چرا انکود می‌شود، مثلاً «⚡ Using GPU (NVENC · RTX …) — CPU 38% · on AC power» یا «🔋 … power-saving: on battery 64%».
- **App drawing GPU** (فقط برنامهٔ دسکتاپ، از اجرای بعدی): Auto = روی برق NVIDIA، روی باتری GPU داخلی · NVIDIA همیشه · GPU داخلی همیشه. رفع مشکل NVIDIA + Wayland (اجرا با X11) سر جایش می‌ماند.
- برای دیدن GPU و انکودرهای این کامپیوتر: `python3 -m khordegir gpu --check`
- علت کندی قبلی: خروجی‌ها با همان اولویت برنامه و با همهٔ هسته‌ها اجرا می‌شدند، و پنل کارها هر نیم ثانیه دو بار کل لاگ (تا ۶۰ کیلوبایت) را می‌خواند و دوباره می‌ساخت. هر دو درست شد. جزئیات: `docs/performance.md`.
