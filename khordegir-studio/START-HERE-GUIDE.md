# راهنمای کامل شروع کار با خرده‌گیر استودیو (Complete User Guide)

خرده‌گیر استودیو یک استودیوی **۱۰۰٪ آفلاین** برای ساخت اسلایدهای متحرک یوتیوبری، انیمیشن‌های آرام و گام‌به‌گام، عروسک سخنگو (عقاب قرمز و ۴ شخصیت دیگر) و پخش زنده روی **OBS Studio** است.

---

> **Recording with your own teleprompter?** `python3 -m khordegir live videos/<name>` — stage for OBS + prompter on a 2nd screen/phone, one key (Right/PageDown) advances both. Steps: [README-fa.md](README-fa.md#record-live-with-your-own-teleprompter-khordegir-live--ضبط-زنده-با-تله‌پرامپتر-شخصی).


## ۱. نصب و باز کردن آسان با یک کلیک (Easy Install & 1-Click Open)

### نصب اولیه (فقط یک‌بار):
```bash
bash install.sh
# یا:
npm run setup
```

### باز کردن استودیو در هر زمان (خیلی آسان!):
- **ویندوز (Windows):** در پوشهٔ `khordegir-studio` روی **`Open-Khordegir-Studio.bat`** دوبار کلیک کنید. سرور خودکار اجرا می‌شود و مرورگر روی ویرایشگر باز می‌شود.
- **مک (macOS):** روی **`Open-Khordegir-Studio.command`** دوبار کلیک کنید.
- **لینوکس (Linux):** در ترمینال بزنید:
  ```bash
  bash khordegir-studio/open-studio.sh
  ```
- **روش دستی:** دستور `npm start` را بزنید و در مرورگر باز کنید:
  - **ویرایشگر اصلی:** `http://127.0.0.1:3000/editor/`
  - **کنسول پخش زنده OBS و تله‌پرامپتر:** `http://127.0.0.1:3000/obs/`
  - **خروجی زنده برای OBS Browser Source:** `http://127.0.0.1:3000/obs-stage/`

> **نکتهٔ مهم:** همیشه از `http://127.0.0.1:3000` یا `http://localhost:3000` استفاده کنید (نه آی‌پی شبکه) تا مرورگر اجازهٔ دسترسی به **میکروفن** را بدهد. داخل خود ویرایشگر و کنسول OBS هم هر زمان دکمهٔ **📖 راهنما** را بزنید، کل این راهنما در دسترس است.

---

## ۲. ساخت اسلایدها و انیمیشن‌های آرام و گام‌به‌گام (Slow Real-Edit Pacing)

1. از نوار بالا پروژه را انتخاب کنید یا **+ پروژه جدید** بزنید.
2. با **+ گالری قالب‌ها** از میان **۶۶ قالب آماده** (نمودارها، فلوچارت، قیف، نقشه ذهنی، مقایسه، متن و هایلایت، آموزش انگلیسی `convey_english`، گالری تصویر، عروسک سخنگو و...) انتخاب کنید؛ یا با **📄 متن به اسلاید** کل اسکریپت خود را یک‌جا به اسلاید تبدیل کنید.
3. از منوی بالا یکی از **۱۴ تم** (مثل `vox-documentary`، `kurzgesagt-cosmos`، `magnates-noir`، `persian-turquoise` و...) را انتخاب کنید.
4. **برای انیمیشن آرام و نمایش یکی‌یکی آیتم‌ها هنگام توضیح دادن:**
   - تب **منحنی و حرکت (Curves & Motion)** را باز کنید.
   - سرعت را روی **آرامِ گام‌به‌گام (Slow Step-by-Step)** یا **خیلی آرام (Ultra-Slow)** بگذارید.
   - حالت نمایش آیتم‌ها را روی **گام‌به‌گام (Step-by-Step)** یا **تمرکز روی آیتم فعلی (Dim Previous)** انتخاب کنید تا هر آیتم یکی‌یکی ظاهر شود و قبلی‌ها نرم کم‌رنگ شوند.
   - برای اعمال روی کل ویدیو، دکمهٔ **اعمال ریتم آرام به کل پروژه** را بزنید.
5. **نشانه‌گذاری رنگی داخل متن‌ها:**
   - `*کلمه طلایی*` · `~کلمه قرمز~` · `==هایلایت ماژیکی==` · `__زیرخط__` · `~~خط‌خورده~~`

---

## ۳. میکروفن زنده و عروسک سخنگو (Live Mic & Red Eagle Puppet)

### چطور صدای میکروفن را وصل کنم تا بلندی صدا (Loudness) و عروسک حرکت کنند؟
1. در ستون تنظیمات سمت چپ، تب **عروسک (Puppet)** را باز کنید (اگر روی این اسلاید عروسک ندارید، تیک **نمایش عروسک روی این اسلاید** را بزنید یا اسلاید `mascot_talk` اضافه کنید).
2. در بالای نوار **بلندی صدا (Loudness)** روی دکمهٔ **🎙️ روشن کردن میکروفن زنده (Live Mic)** کلیک کنید و در پنجرهٔ مرورگر گزینهٔ **Allow** را بزنید.
3. شروع به صحبت کنید — نوار **بلندی صدا (Loudness % و dB)**، نشانگر **زیر و بمی (Pitch Hz)** و منقار/ابرو/سر عقاب قرمز بلافاصله با صدای شما حرکت می‌کنند!

### اگر بلندی صدا همچنان تغییر نمی‌کند:
- مطمئن شوید آدرس مرورگر **`http://127.0.0.1:3000`** یا **`http://localhost:3000`** است.
- از منوی **انتخاب دستگاه میکروفن** زیر دکمهٔ میکروفن زنده، میکروفن واقعی (USB / هدست / لپ‌تاپ) را انتخاب کنید.
- اگر میکروفنتان کم‌صدا است، اسلایدر **تقویت صدا (Gain)** را روی `2.5×` تا `5.0×` ببرید، تیک **Auto Gain (AGC)** را روشن بگذارید و **نویز گیت** را روی `-62 dB` پایین بیاورید.
- برای تنظیم دقیق صدای خودتان، بخش **کالیبراسیون ۱۰ ثانیه‌ای گوینده** را باز کنید و ۱۰ ثانیه عادی صحبت کنید.

---

## ۴. ارسال اسلایدها و عروسک به OBS Studio (گام‌به‌گام)

### روش ۱ — اتصال مستقیم و زنده با OBS Browser Source (پیشنهادی، بدون Screen Capture)
1. در برنامهٔ **OBS Studio** در بخش **Sources** روی **+** بزنید و **Browser** را انتخاب کنید.
2. یکی از لینک‌های زیر را (با نام پروژهٔ خودتان) در فیلد **URL** قرار دهید:
   - **حالت کامل اسلاید + جای دوربین (SCAM):**
     `http://127.0.0.1:3000/obs-stage/?project=YOUR_PROJECT`
   - **حالت لایهٔ شفاف روی وب‌کم:**
     `http://127.0.0.1:3000/obs-stage/?project=YOUR_PROJECT&transparent=1`
   - **حالت عروسک سخنگو + میکروفن + HUD کنترل:**
     `http://127.0.0.1:3000/obs-stage/?project=YOUR_PROJECT&mic=1&hud=1`
3. عرض (**Width**) را **`1920`** و ارتفاع (**Height**) را **`1080`** بگذارید و **OK** بزنید.
4. اگر می‌خواهید صدای افکت‌های انیمیشن (SFX) در ضبط OBS بیاید، تیک **Control audio via OBS** را بزنید.
5. لایهٔ وب‌کم خود را در فهرست Sources **زیر** این Browser Source قرار دهید.

### چطور هنگام ضبط اسلایدها را عوض کنم؟
- **از داخل ویرایشگر (`/editor/`):** روی هر اسلاید کلیک کنید و دکمهٔ **📡 ارسال زنده OBS** را بزنید.
- **از داخل کنسول OBS و تله‌پرامپتر (`/obs/`):** کلید **PageDown** (یا دکمهٔ «مرحله بعد») را بزنید تا پرامپتر، اسلاید زنده، زیرنویس معرفی (Lower-Third)، نوار فصل و افکت‌های صوتی هم‌زمان روی OBS اجرا شوند!
- **نکته درباره میکروفن داخل OBS Browser Source:** مرورگر داخلی OBS به‌طور پیش‌فرض دسترسی میکروفن را می‌بندد. برای فعال‌سازی میکروفن داخل خود OBS، برنامهٔ OBS را با پارامتر `--enable-media-stream` اجرا کنید؛ یا میکروفن زنده را در مرورگر (ویرایشگر یا کنسول OBS) روشن نگه دارید.

### روش ۲ — خروجی فایل‌های ویدیویی MP4 / PNG / WebM شفاف و بستهٔ آفلاین OBS
- از کنسول OBS روی **خروجی بستهٔ آفلاین OBS** کلیک کنید تا فایل‌های `steps_data.lua` و `prompter.html` ساخته شوند.
- یا از ترمینال برای رندر تمام اسلایدها در ۳ فرمت (`16:9` یوتیوب، `9:16` شورتس، `1:1` مربع):
  ```bash
  python3 -m khordegir render videos/YOUR_PROJECT --formats 16:9,9:16,1:1
  # خروجی عروسک با پس‌زمینه شفاف (WebM):
  python3 -m khordegir render videos/YOUR_PROJECT --output-format webm --transparent
  ```

---

## ۵. ویرایش روی تایم‌لاین — بریدن، تکه‌کردن، حذف و کراپ (Editing on the timeline)

پس از ضبط، کلید **T** (یا ⏱ Timeline) تایم‌لاین را باز می‌کند. هیچ فایلی پاک نمی‌شود؛ هر ویرایش با **Ctrl+Z** برمی‌گردد و
**Export → Finish** دقیقاً همان چیزی را می‌سازد که تایم‌لاین پخش می‌کند.

After recording, **T** (or ⏱ Timeline) opens the timeline. Nothing is deleted; every edit undoes with **Ctrl+Z**, and
**Export → Finish** writes exactly what the timeline plays.

- **بریدن انتهای ویدیو / Cut off the end:** playhead where the video should end → **W** (Trim end). Or drag the last clip's right edge left.
- **بریدن ابتدای کلیپ / Cut the start:** playhead → **Q** (Trim start), or drag a clip's left edge.
- **تکه‌کردن و حذف / Split & delete:** **S** splits at the playhead (the piece after it is selected) → **Delete** removes it; the rest moves up.
- **حذف یک بازه / Cut a range:** **I** at its start, **O** at its end, **X** (or Delete) cuts it; **Shift+X** clears the marks.
- **کراپ / Crop:** **C** — drag the frame or type Left/Top/Right/Bottom; presets 16:9 · 9:16 (Shorts) · 1:1 · 4:5. The MP4 is exactly the crop's size.
- **برگشت / Undo:** **Ctrl+Z** (⌘Z) · redo **Ctrl+Shift+Z** or **Ctrl+Y** · **Reset edits** starts over.
- **Zoom** `+ / −` or Ctrl+wheel · **0** fit · **N** snapping on/off (Shift while dragging = free).

Full guide and step-by-step "cut the last part of a video": [docs/timeline-editing.md](docs/timeline-editing.md).

---

## ۶. کلیدهای میانبر سریع (Quick Shortcuts)
- **تایم‌لاین استودیو (Timeline):** `S` تکه · `Delete` حذف · `Q` / `W` بریدن ابتدا/انتها تا playhead · `I` / `O` / `X` بازه · `C` کراپ · `Ctrl+Z` / `Ctrl+Shift+Z` · `N` چسبندگی
- **ویرایشگر:** `Ctrl+S` ذخیره · `Ctrl+Z` / `Ctrl+Shift+Z` برگشت/بازگشت · `Space` پخش/مکث
- **کنسول OBS:** `PageDown` / `←` مرحله بعد · `PageUp` / `→` مرحله قبل · `Space` اسکرول پرامپتر · `F` تمرکز · `M` آینه · `F9` اول پرده
- **عروسک زنده در OBS Stage:** `1`–`0` تغییر احساس · `Q`–`O` اجرای ژست · `Space` نگه داشتن برای صحبت (PTT) · `H` نمایش HUD و نوار بلندی صدا · `D` دیباگ فنرها
