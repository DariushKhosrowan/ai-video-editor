# اصول و خط قرمزهای خرده‌گیر استودیو / Principles & Red Lines

> هر PR، هر قالب و هر پیشنهاد AI باید با این سند بخواند. اگر نخواند، رد می‌شود.

## اصل محوری محصول (درخواست صاحب پروژه، ۲۰۲۶-۱۱-۲۵) / Core product principle

**فارسی:** همه‌چیز باید برای یک کاربر کاملاً تازه‌کار، در یک محیط بسیار ساده، قابل ساخت و بازنویسی باشد؛ چیزی شبیه پاورپوینت اما با انیمیشن‌های کاملاً آماده.
- کاربر برنامه را باز می‌کند، اسلاید اول را «عنوان ویدیو» انتخاب می‌کند و فقط عنوان را تایپ می‌کند.
- «قالب کلی ویدیو» (تم/استایل) را از میان تعداد زیادی تم انتخاب می‌کند یا «تصادفی» می‌گذارد.
- برای هر اسلاید متن را وارد می‌کند و می‌تواند با کشیدن، متن را جابه‌جا کند و اندازه‌اش را تغییر دهد (و موارد ساده‌ی مشابه: رنگ تأکیدی، عکس، چیدمان دوربین).
- انیمیشن‌ها آماده‌اند و کاربر هرگز کد یا تایم‌لاین نمی‌نویسد؛ فقط نوع اسلاید و در صورت تمایل «یک انیمیشن دیگر» (reroll).
- چسباندن یک اسکریپت کامل ← تبدیل خودکار به پیش‌نویس اسلایدها با پیشنهاد قالب برای هر بند ← کاربر فقط اصلاح می‌کند.
- هدف: کمترین زمان و کمترین تغییر؛ از اسکریپت تا اسلایدهای زنده و حرفه‌ای یوتیوبی در چند دقیقه. خروجی: MP4 هر اسلاید، PNG، PDF، تله‌پرامپتر، فایل OBS.

**English (for contributors / Gemini):** The product is "PowerPoint for animated YouTube explainers" for absolute beginners. Requirements:
1. Open app → slide 1 defaults to "Video title" type → user only types the title.
2. Pick a global video theme from a large theme library, or "Random".
3. Per slide: pick a slide type (or accept the suggested one), type text; text boxes can be dragged and resized directly on the canvas (WYSIWYG), stored as optional per-field overrides (x, y, scale) in video.yaml so templates stay intact.
4. Zero animation authoring: every type ships with ready, professional, seeded random animation variants; a single "shuffle animation" button rerolls the seed.
5. Script-to-slides: paste a whole script → auto-split into slides with a suggested template per paragraph (numbers → big_number, lists → bullet_list, quotes → quote, etc.) → user just tweaks.
6. One-click export (MP4 per slide, PNG, PDF, teleprompter, OBS step file). Persian UI, RTL, no terminal needed (desktop launcher), works offline.
7. Every edit must round-trip to plain video.yaml so videos can be rebuilt later without the editor or any AI.

## اصول مهندسی
1. **پیش‌نمایش = خروجی.** یک stage واحد (`stage/stage.html`) هم برای ویرایشگر و هم برای رندر. هیچ مسیر رندر دومی ساخته نمی‌شود.
2. **قطعیت (determinism).** هر فریم = `Stage.seek(i/30)` + اسکرین‌شات. تصادفی فقط با seed. یک ورودی ← همیشه یک خروجی.
3. **`video.yaml` تنها منبع حقیقت.** ساده، خوانا، قابل ویرایش دستی، بدون شناسهٔ پنهان. ویرایشگر فقط آن را می‌خواند و می‌نویسد.
4. **قالب = داده + schema.** هر قالب یک پوشه با `schema.json` + `template.js`؛ فیلدهای قابل‌ویرایش روی بوم با `editable: true` و `A.field()` معرفی می‌شوند.
5. **پوسته جدا از انیمیشن.** موقعیت/اندازهٔ کاربر (x, y, scale) روی پوستهٔ بیرونی، انیمیشن GSAP روی هستهٔ درونی. هرگز روی یک عنصر.
6. **تم = توکن معنایی.** قالب‌ها رنگ hex مستقیم ندارند؛ فقط `bg, surface, text, muted, accent, danger`.
7. **فارسی‌اول.** RTL، Vazirmatn، اعداد فارسی، اتصال درست حروف در DOM (نه Canvas 2D).
8. **آفلاین و محلی.** سرور فقط روی `127.0.0.1`؛ بدون ابر، بدون حساب، بدون تله‌متری.
9. **یک پیاده‌سازی برای هر منطق.** تجزیهٔ اسکریپت فقط در Python؛ ویرایشگر از API می‌پرسد.
10. **هر تغییر، تست.** هر PR حداقل یک تست خودکار یا یک رندر نمونه.

## خط قرمزها (غیرقابل مذاکره)
- ⛔ قالب، تم یا افکت تازه **قبل از کار کردن حلقهٔ MVP** اضافه نمی‌شود.
- ⛔ کاربر هرگز مجبور به ترمینال، نوشتن کد، کی‌فریم یا تایم‌لاین نمی‌شود.
- ⛔ هیچ قابلیتی که `video.yaml` را بدون ویرایشگر غیرقابل ساخت کند.
- ⛔ پیش‌نمایشی که با MP4 نهایی فرق کند.
- ⛔ متن یا عنصری که در چیدمان SCAM روی ناحیهٔ دوربین `[24, 740, 584, 1055]` بیفتد.
- ⛔ وابستگی ابری، کلید API پولی یا ارسال داده به بیرون در مسیر اصلی.
- ⛔ بیش از ~۳۰ پوشهٔ قالب؛ گونه‌ها پارامتر می‌شوند، نه پوشهٔ جدا.
- ⛔ ادغام در `master`، force-push یا حذف تاریخچه بدون تأیید صاحب پروژه.
- ⛔ کتابخانه‌ای با مجوز ناسازگار. **هشدار باز:** مجوز استاندارد GSAP استفاده در ابزارهای ساخت انیمیشن بی‌کد که با Webflow رقابت کنند را منع می‌کند (به نقل Gemini، هنوز تأیید حقوقی نشده). پیش از انتشار عمومی/تجاری باید بررسی و در صورت لزوم جایگزین MIT (مثلاً anime.js یا Motion One) سنجیده شود.

## تم کانال English Convey (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۱۴) / English Convey channel theme

> خلاصه: کانال انگلیسی English Convey درباره‌ی **تاریخ و حقایق شگفت‌انگیز** است، نه خودسازی.

**What the channel is:** English-language, curiosity-driven **history and surprising-facts** storytelling, ~9–10 minute videos that make a viewer say "wait, that really happened?"

**What we make**
- The real story behind everyday things, holidays and habits (origins, "it wasn't always like this").
- Things that were banned, feared or fought over, and how it backfired (series **Banned & Backfired**: ep 1 Christmas, ep 2 Coffee, ep 3 Alcohol/Prohibition).
- Forgotten events, odd laws, myths vs what the sources actually say.
- Topics timed to what people are searching now: seasons, anniversaries, news hooks.

**What we don't make**
- Self-help, self-improvement or "invest in yourself" videos as the main topic. A short psychology angle *inside* a history story is fine; it never leads.
- Opinion, politics-as-argument, or anything we can't source.

**Fact rules (non-negotiable)**
- Every claim is checked against reliable sources and logged with URLs in the video's `FACT-AUDIT.md`.
- Legends are labelled as legends; disputed numbers are given as ranges or with "about". No overclaiming in titles or thumbnails.
- Images are public domain / CC with credits in `img/LICENSES.md`.

**Story craft**
- Hook ≤40 s that opens with a concrete date, place or person and makes a promise the video pays off later.
- Chapters end on an open loop; a re-hook at least every 90 s.
- Native, plain spoken English (viewers include English learners): short sentences, vivid detail.

**How a video is delivered:** one folder `khordegir-studio/videos/<slug>-en/` on branch `video/<slug>-en`, built like `banned-coffee-en` (PLAN, script, `video.yaml` linting 0/0, prompter, contact sheet + slides PDF, 3 thumbnails, FACT-AUDIT, RECORDING-CHECKLIST), ready to record before the owner sits down.

## اصل ۲۰ · تراکم تصویری (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۱۵) / #20 Visual density

> خلاصه: هر ویدیو از نظر تصویری پُر است؛ تقریباً روی هر بیت یک تصویر تازه و مرتبط، و شروع ویدیو پُرتصویرترین بخش آن است.

**Every video is visually dense, to hold the audience.**
- **A fresh, relevant picture on nearly every beat.** No photo on 2 consecutive beats, no photo used on more than 2 beats in a video.
- **The screen changes every few seconds.** Mix the Studio's visual templates: zoom_to_detail (a different focus point each time), big_number, timelines / chapter_map, kinetic_text over a picture, checklist_reveal, split_compare / myth_vs_fact, and a camera move (`shot`) on every photo beat. Never 3 photo beats of one template in a row.
- **The opening is the most visual part.** In the first 30–60 s (hook through the title card / chapter map) the picture changes every 2–4 s: a new image on every beat, no reused photo, fast cuts / camera moves / zooms; long hook sentences are split into short beats (≤ ~5 s each).
- **Pictures are AI illustrations of symbolic or reconstructed scenes**: no real people's likenesses, no logos or brand marks, no copyrighted artwork; every prompt is kept in the video's `image-prompts.txt` and listed in `img/LICENSES.md`.

**Enforced, not optional**
- `tools/import_deck_package.py` applies it by default (`tools/visual_density.py`: splits the opening into short beats, gives each beat its own picture, varies the compositions) and writes `image-needs.txt` — the beats that still need their own picture, with a prompt seed — until every beat has one. Existing projects: `python3 tools/visual_density.py videos/<slug>`.
- `khordegir lint` WARNs (`khordegir/density.py`) when a photo sits on 2 beats in a row, is used more than twice, repeats in the first 60 s, or when a single shot in the first 60 s lasts longer than ~5 s. A video ships with 0 errors and 0 of these warnings.

## English (for contributors / AI)
Preview == output · deterministic seek rendering · video.yaml is the only source of truth · templates are data + schema · user transforms on an outer wrapper, GSAP on the inner node · themes are semantic tokens · Persian/RTL first, DOM text · offline, 127.0.0.1 only · one implementation per logic (Python) · every PR ships a test.
Red lines: no new templates/themes/FX before the MVP loop works; no terminal/code/keyframes for users; nothing that breaks editor-free rebuilds; no preview/output divergence; nothing in the SCAM webcam zone; no cloud/paid dependency in the core path; ≤30 template folders; no merge/force-push without owner approval; license-compatible deps only (GSAP no-code clause flagged, unverified).
Channel: English Convey = history & surprising facts, not self-help; every fact sourced in FACT-AUDIT.md (see section above).
#20 Visual density: a fresh relevant AI picture on nearly every beat (never 2 beats in a row, max 2 uses), varied templates + camera moves so the screen changes every few seconds, a fast-cut opening (new picture every 2–4 s in the first 60 s); enforced by the importer default and lint.
