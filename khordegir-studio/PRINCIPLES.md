# اصول و خط قرمزهای خرده‌گیر استودیو / Principles & Red Lines

> هر PR، هر قالب و هر پیشنهاد AI باید با این سند بخواند. اگر نخواند، رد می‌شود.

## پیش‌نیازها و قواعد کار برای ایجنت‌ها / Agent prerequisites & rules

### ۰. مرحله‌به‌مرحله کار کن، بعد از هر مرحله push کن / Work in phases, push after every phase

**فارسی:** هر ایجنت هوش مصنوعی باید پیش از شروع، کارش را به مرحله‌های کوچک تقسیم کند. بعد از هر مرحله: تست‌های مربوط را اجرا کند، commit کند و روی شاخهٔ ریموت push کند (بعد از مرحلهٔ اول یک PR پیش‌نویس باز کند). هرگز بیش از یک مرحله کارِ push‌نشده نگه ندارد. سندباکس‌ها ممکن است ریست یا خراب شوند؛ کارِ push‌نشده یعنی کارِ ازدست‌رفته.

**English:** Every AI agent must split its task into small phases before starting. After each phase: run the relevant tests, commit, and push to the remote branch (open a draft PR after the first phase). Never keep more than one phase of work unpushed. Sandboxes can reset or corrupt; unpushed work is lost work.

**Standing git rule (owner, 2027-01-01):** commit and push small increments immediately — every finished step (a rename, a format change, a template, a doc) is committed and pushed right away; long work on a branch is pushed after every step, and work that goes to `master` is rebased on the latest `origin/master` and pushed after every step, never saved up for one big push at the end. Before reporting back, `git log origin/<branch>..HEAD` must be empty.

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

## تم کانال Asho History: تاریخ بحث‌برانگیز (درخواست صاحب پروژه، ۲۰۲۷-۰۱-۰۱) / Asho History channel theme: controversial, debate-driven history

> خلاصه: از ۲۰۲۷-۰۱-۰۱ نام کانال **Asho History** است (قبلاً Mazda Media / Mazda Podcast و پیش از آن English Convey) و قالبِ آرامِ شبانه کنار گذاشته شد. قالب پیش‌فرض اکنون **تاریخِ بحث‌برانگیز** است: دعوای ملت‌ها بر سر قهرمان‌ها، اختراع‌ها، شاعران و غذاها؛ ایمان در برابر باستان‌شناسی؛ افسانه در برابر شواهد؛ قهرمان یا تبهکار. تدوین پرانرژی (viral-v2)، ۱۲ تا ۲۰ دقیقه، ادعای مناقشه‌برانگیز به‌عنوان قلاب در ۳ ثانیهٔ اول، بلافاصله معرفی میزبان، هر دو طرف تا ۳۰–۴۵ ثانیه، قلاب دوباره در هر فصل، حکم تا آخر نگه داشته می‌شود و سؤال «این یا آن» پایانی کامنت سنجاق‌شده می‌شود؛ دست‌کم ۳ شورت از مناقشه‌برانگیزترین ادعا. داریوش از این پس **چهره‌اش را نشان می‌دهد** (#26) و در قسمت‌های مربوط به ایران، دیدگاه اعلام‌شدهٔ او دفاع سربلندانه از تاریخ ایران است (#35). قالب آرام فقط یک گزینهٔ موتور است (`edit_style: calm`، `series_type: calm`).

**Brand (renamed 2027-01-01):** channel name **Asho History** (formerly Mazda Media / Mazda Podcast from 2026-12-17, formerly English Convey). Sign-on: "I'm Dariush, and this is Asho History." Logo (unchanged for now): the gold flame-crest "M",
`khordegir/assets/logos/mazda-media-512.png` (also `-256`, `-1024`, `-watermark.png`, `-favicon.ico`, `mazda-media.jpg`, `mazda-media-on-white.jpg`) — **note: the "M" crest no longer matches the name; a new "A" mark is an open owner decision.**
Colours: gold **#D4A52A** on charcoal **#0A0E15**. Themes `mazda-media` (EN) / `mazda-media-fa` (FA) — ids kept so existing projects and file paths keep working; the aliases **`asho-history`** / **`asho-history-fa`** resolve to them (`stage/core.js` `S.THEME_ALIASES`, `khordegir/history/themes.py` `THEME_ALIASES`). YouTube handle: **@MazdaPodcast** (the current handle, unchanged by the rename; channel.yaml `handle`). Old videos keep the `english-convey` theme and logo.

**Goal (2027-01-01, replaces calm night-time history):** controversial, debate-driven history that people argue about — disputes between nations and peoples over heroes, inventions, poets and foods; faith versus archaeology; myth versus evidence; hero-or-villain figures. Each episode puts a contested claim on trial, gives both sides fairly, weighs the evidence, holds its verdict to the end and asks the viewer to pick a side.

**Default format: debate** (`channel.yaml` → `format.type: debate`, `debate:` block; episodes set `episode_format: debate` — not `format:`, which is the aspect ratio — and `style: viral-v2`; lint: `khordegir/debate.py`; guide: `docs/debate-format.md`). Mirrored in `channel.yaml` → `rules` (a test checks it):

- Contested claim as the hook in the first 3 seconds; a real, sourced dispute stated as sharply as the evidence allows (a nation's claim, a myth, a faith-versus-archaeology question, a hero-or-villain charge), then the host's sign-on right after it.
- 12–20 minutes (~1,800–3,000 words at ~150 wpm), 4–7 chapters; energetic edit (style viral-v2), the calm engine only when an episode or playlist explicitly opts into it.
- Both sides of the dispute stated fairly and at their strongest by ~30–45 seconds; name who holds each view (which historians, which national traditions, which sources), never "some people say".
- A re-hook at the start of every chapter; a question, a twist or a new piece of evidence that moves the trial forward.
- Verdict held to the end; open loops must be paid off, and the final chapter delivers the host's reasoned verdict with the uncertainty that remains.
- Closing either/or question as the last line ("Cyrus — liberator or conqueror? Tell me which side you're on."); the same question is the pinned comment (debate.closing_question).
- At least 3 Shorts cut from the most contested claim (debate.shorts), each self-contained and linked to the full episode.
- Host on camera at least for the hook / sign-on, the key verdicts and the closing question (host_cam template or a recorded camera take); face thumbnails use his own real photo only.
- Topics are disputes between nations and peoples (heroes, inventions, poets, foods), faith versus archaeology, myth versus evidence and hero-or-villain figures; verdicts on historical questions only, never on current politics or living leaders.
- Never insult or mock a nation, ethnicity or faith; argue with evidence, not contempt, and never treat a country as one person.
- Iran-related episodes only; the host's declared proud, pro-Iran perspective (editorial_stance), with every claim sourced, the strongest opposing argument stated fairly and answered, nothing invented or exaggerated. It is not a mandate to bring Iran into other topics.
- Every fact verified and logged with URLs in the video's FACT-AUDIT.md.
- Legends labelled as legends; disputed numbers as ranges or "about"; no overclaims or clickbait lies in titles or thumbnails.
- Images public domain / CC first (AI only for symbolic scenes, no real likeness, no logos), credited in img/LICENSES.md; a fresh image every few seconds, the first 60 seconds densest (#20).
- Viral packaging gate before merge (PRINCIPLES.md, principle 36); trend proof, ≥10 scored title candidates (top 3 kept), 3 thumbnail concepts, 3 hook variants, a retention pass and a visual pass, all recorded in package.md.

**Shape of an episode:** hook = the contested claim (0–3 s, host on camera) → sign-on (by ~20 s) → both sides at their strongest (by ~30–45 s) → chapters, each opening with a re-hook (question, twist, new evidence) → the verdict in the last chapter (host on camera) → the closing either/or question (host on camera), pinned as the first comment. Titles use the story alone (`{story}`, no suffix); tags include history debate, controversial history, history explained, asho history; music profile `documentary`.

**Retired as the channel default:** calm night-time history (below, kept as an engine option for the calm playlists — Calm Medieval Life, A Day in the Ancient World — which declare `series_type: calm`). Episodes already recorded, exported or published are never rewritten; their scripts and metadata stay as they are.

### قالب آرام شبانه (گزینهٔ موتور؛ پیش‌فرض کانال تا ۲۰۲۷-۰۱-۰۱) / Calm format (engine option; the channel default until 2027-01-01)

> خلاصه: از ۲۰۲۶-۱۲-۲۱ کانال (English Convey تا ۲۰۲۶-۱۲-۱۷، اکنون Asho History) داستان‌های تاریخی **آرام و دلنشین برای شب** می‌سازد: واقعاً جالب، روی موضوعات پرجست‌وجو، با لحنی آرام؛ نه وایرال و پرهیجان.

**Goal of the calm format (2026-12-21 → channel default until 2027-01-01; now `series_types.calm`):** calm, peaceful night-time history stories that are genuinely interesting and on trending / searched topics (seasons, anniversaries, things people are looking up now).

**Narration**
- Never says the aim is to make viewers sleepy or bored, and never mentions sleep. The calm tone does the work.
- Warm, slow (~110 wpm), gentle, sensory detail, even rhythm, marked pauses (`[pause]` in the script). Plain native English.
- No hype, no cliffhangers, re-hooks or open loops, no gore or anxious content, no self-help.
- Strong hook in the first 3 seconds, delivered in the calm voice; a startling fact, a primary-source quote, a mystery question or a vivid moment (powerful content, calm delivery), then the host's sign-on and the welcome. Calm is the delivery, never a weaker hook (#27).
- An active host, Dariush, in his own voice, with sparing reflections and an original angle; variety in form from episode to episode (#26–#30).

**Shape:** 15 minutes maximum (~1,300–1,650 words at ~110 wpm; aim 12–15 min), 3–5 calm chapters, a gentle welcome and a quiet close. More frequent short episodes while the channel is new (owner decision 2026-12-21).

**Titles and tags:** `<Story title> | Calm History for Bedtime`. Tags include: calm history, history for bedtime, history stories, relaxing history.

**Calm cinema (the calm edit, since 2026-12-21)** — calm, but never still: the picture is always slowly alive and beautiful.
Engine `edit_style: calm` (`khordegir/stage/calm.js`, rules in `khordegir/calm.py`); every calm episode sets it in video.yaml.
- **Picture change every 8–14 s.** A beat longer than ~14 s carries 2–3 shots (`shots:`: another picture, a detail of the same painting, or a short PD/CC clip) that cross-dissolve slowly (~2 s) mid-beat.
- **Every shot has a visible slow move**, eased, once end-to-end over its time on screen (never a loop that never arrives): push-in onto a focal detail (`focus: [x%, y%]`), pull-out, pan, tilt, drift — about 8–15 % zoom or the equivalent travel — or a **full traverse** (`traverse-left` / `traverse-right` across a wide painting from one side of the scene to the other, `traverse-up` / `traverse-down` over a tall page). No still holds (`hold` only on a moving clip).
- **No two identical moves in a row** (inside a beat or across the cut).
- **Sharp pictures only**: no picture shown above ~1.1x its own pixels (the engine caps the zoom by the file's resolution); push-ins onto details and traverses use high-resolution originals (`img/hd/`), modest moves on small files.
- **Transitions from the gentle set, rotating**: slow cross-dissolve, warm light dissolve, soft push dissolve, blur dissolve (`transition: auto` rotates them); a dip to warm black only at chapter changes.
- **Ambient life on every scene** (`ambient:`), low-opacity and slow: drifting snow or dust motes, rising embers, mist, frost, hearth or candle glow flicker; a breathing vignette and fine film grain on every beat.
- **Chapter cards**: the first beat of every chapter opens on a gentle animated title card (`chapter_card: {number, title}`); no other on-screen text.
- **Moving footage**: short muted B-roll clips (`video:` or a clip in `shots:` — a hearth fire, candles, falling snow, frost, winter fields), slowed and graded warm to match, with the same soft transitions. **Public-domain or free-licence footage only** (Wikimedia Commons, Internet Archive / Prelinger public-domain films, Pexels / Pixabay licence stock), logged with source, author and licence in `img/LICENSES.md`. **Never clips from copyrighted films or TV, not even short "fair use" ones: YouTube's Content ID claims or blocks them automatically.**
- **Still forbidden**: whooshes, hits and riser FX, flashes, glitches, whip pans, kinetic or slammed text, fast cuts.
- Warm, dim grade on every picture and clip.
- Music profile **"Sleep Stories"**: soft beatless bed at ~-30 LUFS under the voice; the track's credit line goes in the description.
- Enforced: `khordegir lint` WARNs on a calm episode that breaks these (holds > 14 s, a still or repeated move, a transition outside the gentle set or the same one three times running, a scene without ambient life, a chapter without a card, text, unlogged pictures or clips, zoom beyond a file's resolution) and hints `edit_style: calm` on a calm-history episode without it. A calm episode ships with 0 errors and 0 of these warnings.

## Originality and YouTube monetization safeguards (2026-12-27)

**The Original Story Rule:** Asho History may learn from the success of other creators, but must never reproduce their creative work. Full operational guidance: `docs/MAZDA-PODCAST-EDITORIAL-PLAYBOOK.md` → `Originality, competitor research and monetization safety`. Per-episode record: `docs/ORIGINALITY-AUDIT-TEMPLATE.md`.

- Competitor research may reveal audience demand and unanswered questions, but it is never a blueprint for another creator's script, hook, chapter order, visual sequence, thumbnail or distinctive presentation.
- A shared historical subject is acceptable; copied creative execution is not. Build each episode independently from its own question, source base, narrative angle, interpretation and visual plan.
- Never copy, translate, closely paraphrase or lightly rewrite another YouTube script, transcript, narration, article or documentary. Research primary and scholarly sources directly and write original narration in the channel's own voice.
- Every episode needs a distinct, evidence-led story and meaningful educational or entertainment value beyond a generic summary. The recurring format may remain consistent, but the substance, evidence, narrative progression and conclusions must materially differ.
- Do not mass-produce interchangeable episodes by swapping only the city, century, people, food or objects in an identical script. Let the evidence determine each episode's structure.
- The same intro, outro, visual identity and editing grammar may frame episodes, but recurring elements must not substitute for original substance in the main body.
- AI may assist production, but the final work must demonstrate the channel's own creative vision and viewer value. AI use alone does not determine monetization eligibility.
- Never present generated reconstructions, invented documents, synthetic dialogue or speculative scenes as authentic historical evidence. Label reconstructions and document asset provenance and licences.
- Avoid low-effort slideshows, repetitive stock sequences, generic narration of web pages and readings of material the channel did not create. Narration, visuals and editing must explain the specific story.
- Complete ORIGINALITY-AUDIT.md for every episode, documenting its unique question, independent sources, original angle, distinct structure, creator contribution and asset provenance.
- Monetization eligibility is a channel-level policy review, not a checklist guarantee. Copyright clearance, permission and reused-content eligibility are separate questions.

**Policy interpretation:** YouTube permits recurring formats and AI-assisted production when the final work remains original, materially varied and valuable to viewers. A familiar intro/outro, visual identity or calm editing grammar is not the problem by itself. The risk is interchangeable episodes, generic mass production, thin readings of third-party material, or reused content without meaningful original contribution. Reused-content review and copyright are separate: permission or the absence of a copyright claim does not by itself establish monetization eligibility. No internal checklist can guarantee approval; reviewers assess the channel as a whole under the current official policy.

Official references:
- https://support.google.com/youtube/answer/1311392
- https://support.google.com/youtube/blog/356734251/response-to-creator-questions-about-ypp-policies-july-2025

**Accuracy (non-negotiable, unchanged)**
- Every fact verified and logged with URLs in the video's `FACT-AUDIT.md`.
- Legends labelled as legends; disputed numbers as ranges or "about"; no overclaims in titles or thumbnails.
- Images public domain / CC (AI only for symbolic scenes, no real likeness, no logos), credited in `img/LICENSES.md`.

**Audience, packaging and growth (review baseline 2026-12-26; written for the calm format — mirrored in `series_types.calm.rules`; the debate format's packaging rules are the viral packaging gate, #36)**

The detailed working guide is `docs/MAZDA-PODCAST-EDITORIAL-PLAYBOOK.md`. These rules are mirrored in `channel.yaml` so they travel with new AI-generated packages:

- Read `docs/MAZDA-PODCAST-EDITORIAL-PLAYBOOK.md` before packaging a new Asho History episode; it is the detailed editorial and growth guide.
- Keep every default-channel upload aligned with the same promise: calm, source-led, human-scale history about how people lived and understood their world; use declared playlist exceptions deliberately.
- Prioritise everyday life, ancient civilisations through human details, and customs or forgotten traditions; do not mix unrelated AI/mathematics explainers or contemporary political commentary into the channel by default.
- Plan coherent topic clusters for the same viewer; judge a strategic direction across at least five related long-form episodes rather than pivoting after one upload.
- Package before scripting: create three genuinely different accurate title angles and two or three materially different thumbnail concepts; align the selected title, thumbnail and cold open around one honest promise.
- Thumbnails should be simple and human-made in feel: one focal subject or visual idea, restrained composition, mobile-readable contrast, optional 1–4-word text; avoid clutter, glossy synthetic imagery and competing elements.
- The first frame and first spoken sentence deliver a strong, true calm-history hook within about three seconds; no greeting first. Sign on after the hook and bring the viewer to the story, evidence and reason to care within roughly 30–45 seconds.
- Every episode needs original synthesis and a distinct human story anchored in verifiable evidence; separate what sources say, what historians infer and what remains unknown, with claims logged in FACT-AUDIT.md.
- Start with two or three distinct, self-contained Shorts per long-form episode as a test, not seven by default; keep them on-topic, avoid duplicates and connect each to its full episode where possible.
- Evaluate long-form and Shorts separately at comparable video ages; use source-level CTR, early retention, average view duration/percentage viewed, watch time, returning viewers and subscriber conversion where available.
- Treat small samples and outlier multipliers cautiously; do not invent missing CTR or growth data, apply universal performance thresholds, or claim that Shorts automatically help or hurt long-form.

**Evidence discipline:** the 2026-12-26 audit is a small early-stage baseline, not a market verdict. It showed that a few human-scale history episodes beat the channel's own low baseline, while subscriber conversion and returning-audience growth were not yet demonstrated. The available report did not include usable thumbnail impressions/CTR or complete prior-period comparisons for each format. The Christmas episode's retention curve fell sharply in its opening section, so future openings should reach the specific source-backed story sooner while keeping the calm voice. Do not treat these observations as universal performance thresholds or claim causation from one video.

**Publishing:** every episode belongs to a playlist (`playlists/<slug>.yaml`, the one source of truth for status and links: planned → scripted → recorded → exported → published, moved forward automatically and never back, published links never removed — #31); channel defaults live in `channel.yaml`; posting slots are Mon, Wed, Fri, Sun at 20:00 UTC (next free slot taken automatically); the master prompt fills the whole `youtube:` block (title, description, tags, thumbnail, playlist, publish slot); publish in one click from Studio → Channel → Publish to YouTube (pre-flight on the file, chapters + captions timed from the narration, resumable upload, duplicate and slot checks) or `khordegir publish videos/<slug>` (`--dry-run` first); Channel → Analytics for the numbers. Setup (3 minutes, once): `docs/youtube-publish.md`.

**Delivery:** one folder `khordegir-studio/videos/<slug>-en/` on branch `video/<slug>-en` (PLAN, script, `video.yaml` linting 0 errors, prompter, thumbnails, FACT-AUDIT, LICENSES, description with sources and music credit).

**Legacy:** the earlier ~10-minute viral packages (e.g. Banned & Backfired: Christmas, Coffee, Prohibition) stay on their branches as legacy; they are not the template for new episodes.

## سری «یک روز در جهان باستان» (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۲۴) / Series: A Day in the Ancient World

> خلاصه: هر قسمت یک روز معمولی در یک مکان واقعی تاریخی است، ساعت به ساعت، بر پایهٔ یک منبع دست‌اول واقعی؛ فرهنگ (خانه، غذا، کار، باور، خانواده، قانون، سلامت، تفریح) در دل روز روایت می‌شود.

Full plan, research and episode list: `playlists/a-day-in-the-ancient-world.md` (playlist file `playlists/a-day-in-the-ancient-world.yaml`). Calm format and calm cinema rules above apply unchanged, with these series rules:
- **One real anchor source per episode** (a letter, register, tablet, inscription or eyewitness account), shown on screen as a real document and quoted accurately; what the source says, what historians infer and what is unknown are kept apart.
- **Distinct story per episode** (YouTube "inauthentic content" policy: no repeated storyline template). The day is the frame; each episode has its own big story, and the order of the day may vary (start at night, open on the story, follow two people).
- **Global rotation**: never two episodes in a row from the same region.
- **Real pictures first** (frescoes, manuscripts, museum objects, site photos, PD/CC); AI only for symbolic scenes; never film/TV clips.
- **Title**: `<question or story> | Calm History` (series decision 2026-12-24: no "for Bedtime" in this playlist's titles; bedtime/sleep wording stays in tags and description). Thumbnail ≤ 4 words on a real artwork.
- **Hooks (2026-12-24)**: beat 1 is a calm cold open on the most surprising true moment of the anchor source (scene + 2–3 delightful details + "how we know"), the welcome comes second, and every chapter carries at least one delight beat (a real quote, complaint, price or name). See the series plan §4b.
- **Owner's own voice** on every final cut.
- Every episode is merged into master when its package is done (owner request 2026-12-24) so it can be pulled and recorded.

## سری «یک گذشته، دو حافظه» (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۲۵) / Series: One Past, Two Memories

> خلاصه: مستند ۱۱ تا ۱۴ دقیقه‌ای و پرکشش (نه قالب آرام شبانه) دربارهٔ اینکه جوامع مختلف یک رویداد، فرمانروا یا جنگ را چگونه متفاوت به یاد می‌آورند.

**Series bible:** `playlists/one-past-two-memories.md` (tone, principles, script formula, thumbnails, titles, season 1).
Playlist file `playlists/one-past-two-memories.yaml` is the one place for the series name ("One Past, Two Memories"),
subtitle ("An Asho History series"), tagline ("The past happened once. Its meaning did not.") and description.

**A documented exception to the calm format, for this playlist only** (`series_type: documentary` in the playlist →
channel.yaml `series_types.documentary`, merged by `khordegir/channel.py` `for_episode()` in publish, pre-flight, `new`
and the master prompt; `khordegir/series.py` lint; tests `tests/test_series_documentary.py`):
- Titles have **no** "| Calm History for Bedtime" suffix; ~145 wpm, 1,600–2,000 words, 11–14 min, 6–8 chapters.
- A cold open on a genuine contradiction (no greeting first) and curiosity loops that are paid off are **required**, not forbidden.
- Music: the `documentary` bed (Kevin MacLeod, CC BY 4.0) ducked under the voice, not "Sleep Stories". Tags: history documentary, history explained, asho history.
- The "never mentions sleep" pre-flight check does not apply.
- Kept unchanged: accuracy, FACT-AUDIT.md, licences, real pictures first, brand, slots, and the calm cinema picture engine (`edit_style: calm`).

**Series rules** (mirrored in channel.yaml `series_types.documentary.rules`):
- Cinematic historical inquiry, 11–14 minutes (~1,600–2,000 words at ~145 wpm), 6–8 chapters following the series formula.
- Open on a genuine contradiction in the first 30 seconds; no greeting or channel intro before it.
- Separate what happened (the best evidence) from how contemporaries described it and how later generations remembered it.
- Never treat a country as one person; name the source group (ancient Greek writers, Persian literary traditions, state narratives, textbooks of a period).
- Be fair, but never manufacture balance; weigh claims by the evidence.
- End with understanding, not a verdict.
- Curiosity loops are allowed and must be paid off; no hype words (shocking, unbelievable, the truth they hid, everything you know is wrong).
- Every fact verified and logged with URLs in the video's FACT-AUDIT.md, primary and scholarly sources first.
- Images public domain / CC (AI only for symbolic scenes, never presented as authentic), credited in img/LICENSES.md.
- Thumbnails: premium documentary covers, one or two authentic elements, 0–4 words that do not repeat the title; no flags, maps, arrows or collages.

## اصل ۲۰ · تراکم تصویری (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۱۵) / #20 Visual density

> خلاصه: هر ویدیو از نظر تصویری پُر است؛ تقریباً روی هر بیت یک تصویر تازه و مرتبط، و شروع ویدیو پُرتصویرترین بخش آن است.

**Scope (2026-12-21):** applies to fast explainer / legacy viral formats; Asho History calm episodes follow the calm cinema rules above instead (licensing and real-photos-first still apply).

**Every video is visually dense, to hold the audience.**
- **A fresh, relevant picture on nearly every beat.** No photo on 2 consecutive beats, no photo used on more than 2 beats in a video.
- **The screen changes every few seconds.** Mix the Studio's visual templates: zoom_to_detail (a different focus point each time), big_number, timelines / chapter_map, kinetic_text over a picture, checklist_reveal, split_compare / myth_vs_fact, and a camera move (`shot`) on every photo beat. Never 3 photo beats of one template in a row.
- **The opening is the most visual part.** In the first 30–60 s (hook through the title card / chapter map) the picture changes every 2–4 s: a new image on every beat, no reused photo, fast cuts / camera moves / zooms; long hook sentences are split into short beats (≤ ~5 s each).
- **Pictures: real public-domain / CC photos first** (see #21), AI illustrations only for symbolic or reconstructed scenes: no real people's likenesses, no logos or brand marks, no copyrighted artwork; every file is logged in `img/LICENSES.md` (source, author, licence, or the AI prompt) and every AI prompt kept in `image-prompts.txt`.

**Enforced, not optional**
- `tools/import_deck_package.py` applies it by default (`tools/visual_density.py`: splits the opening into short beats, gives each beat its own picture, varies the compositions) and writes `image-needs.txt` — the beats that still need their own picture, with a prompt seed — until every beat has one. Existing projects: `python3 tools/visual_density.py videos/<slug>`.
- `khordegir lint` WARNs (`khordegir/density.py`) when a photo sits on 2 beats in a row, is used more than twice, repeats in the first 60 s, or when a single shot in the first 60 s lasts longer than ~5 s. A video ships with 0 errors and 0 of these warnings.

**Addendum (2026-12-17): every slide shows a visible image.**
- No empty text cards: every beat shows a real or AI picture (the template's own photo field, or `image:` as a backdrop). `khordegir/visuals.py` falls back to the nearest beat image when one is missing, and `khordegir lint` WARNs on a beat with no visible image.
- Backdrop dim ≤ 0.55: a picture behind text is darkened at most 55 % so it stays visible (lint WARNs on a too-dark backdrop; the renderer caps it).
- chapter_map tiles always have photos (the overview takes each chapter's first picture; lint WARNs on an empty tile).

## اصل ۲۱ · آمادهٔ انتشار (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۱۷) / #21 Publish-ready

> خلاصه: عکس واقعیِ آزاد اول، قلاب با عدد، یک «دنبال کن» وسط ویدیو، صفحهٔ پایانی با دو ویدیو، لحن بی‌طرف، منبع برای هر عدد، سه شورتس.

**Scope (2026-12-21):** hook/re-hook, subscribe-nudge, density and Shorts rules apply to fast explainer / legacy viral formats, not Asho History calm episodes; licensing, sourcing and neutral-tone rules apply everywhere. **Hook (2026-12-25):** calm episodes keep a strong hook in the first 3 s too (a startling fact, a source quote, a mystery or a vivid high-stakes moment), only delivered calmly with no shock words or slammed visuals; see #27.

Learned building "Can Congress Stop Trump's War?" (Dec 2026). The measurable parts are WARNs in `khordegir lint`
(style viral-v2 `publish` block → `catalog.lint_publish`, licence log → `lint.license_issues`); MASTER-PROMPT.md carries all of them.
- **Real photos first, with a licence log.** Public-domain / CC images (Wikimedia Commons, Library of Congress, National Archives, DVIDS, official government portraits) before any AI; every project picture has a line in `img/LICENSES.md` (lint WARNs on a missing log or a missing file). AI only for symbolic beats; never a real person's likeness, never a logo. Reject blurry, watermarked or low-res files (crop width < ~1100 px); portraits for split panels are cropped 3:4 so faces are not cut.
- **Hook formula.** A number or a shock in the first 3 s (lint: beat 1 says a number or opens on vote_tally / big_number / stat_counter / a cine_slam) → an open question (lint: a `?` before the first chapter) → the stakes → a truthful payoff promise (lint: within 10 beats).
- **Rhythm.** A re-hook (rehook_card / but_wait / a question) ends every chapter (lint); a pattern interrupt every 20–40 s (lint); never the same template 3 beats in a row (lint).
- **Subscribe + end screen.** Exactly one mid-video nudge (subscribe_nudge or cine_subscribe), said in the narration, at 40–50 % (lint: missing, more than one, or outside 30–60 %). The last beat is an end_screen with a comment question and 2 related videos (lint).
- **Titles and thumbnails.** 3 title options ≤ 60 characters with a curiosity gap (lint); a famous name or a trend tie-in when relevant and true; thumbnail text ≤ 4 words (lint).
- **Audience and tone.** A broad, general audience: plain words, sentences under ~34 words (lint), one line of context before a name, law or date. Political topics stay neutral — each side in its own words; mark `youtube.political: true` and the lint flags loaded words in narration, on-screen text and titles.
- **Facts and timing.** Every number, date and quote has a source (beat `source`, `sources:` and the description's Sources section; lint WARNs when there are none); verify historical dates against primary or official sources. A news-framed video goes out within 24–48 h of the news (`youtube.news_date`); write a still-open result so it works either way and leave a marked TODO in package.md.
- **Shorts.** 3 per video in `youtube.shorts` (lint).
- **Reusable, not one-off.** A new visual pattern becomes a template (schema + example + catalog entry + gallery beat + test), never a hack inside one project: vote_tally, stamp_sequence, map_dots, split_crack, subscribe_nudge, rehook_card (examples/news-history-kit). YAML keys `yes`/`no` are booleans — templates use `yeas`/`nays`.

## اصل ۲۲ · دایره فقط روی سند واقعی (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۱۷) / #22 Circles only on real evidence

> خلاصه: دایره، اسپات‌لایت یا زوم‌کال‌اوت فقط روی سند یا عکس واقعی و منبع‌دار از همان چیزی که درباره‌اش حرف می‌زنیم.

- Any circle / spotlight / zoom callout (zoom_to_detail ring, spotlight, a highlighted detail) must sit on a **real, sourced document or photo of the thing discussed** (the Constitution scan for "Congress shall have power to declare war", the public law for the War Powers Resolution, the official portrait for a quote). Never on AI, fake, symbolic or unrelated imagery.
- The picture is logged in `img/LICENSES.md` as real (not AI) with a `source:` URL. On AI or symbolic pictures use `ring: false` (a plain push-in, no ring or arrow).
- `khordegir lint` WARNs when a circle sits on a picture that is not logged as real with a source.

## اصل ۲۳ · شمارنده‌ها هرگز منتظر تایم‌لاین نمی‌مانند (۲۰۲۶-۱۲-۱۷) / #23 Counters never wait on the timeline

- Counters and animations (vote_tally, big_number, stat_counter, number_morph…) never stall waiting for the timeline: they start within ~0.3 s and the final value is visible within ~0.6 s, in preview, stills and render alike. A bare number in an `*_at` field is a word index or a time in seconds — never let it push a count off-screen (`count_at` was the "0/0" bug). A stall watchdog in `stage/core.js` settles any count that has not landed; `tests/test_no_stall_counts.py` guards it.

## اصل ۲۴ · هر کار چندمرحله‌ای ادامه‌پذیر است (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۱۹) / #24 Every multi-step job is resumable

- **Every multi-step job is resumable; never redo finished work.** A failed, killed or interrupted job continues from the failed step (Resume), never from scratch. Every pipeline is built on `khordegir/steps.py`: a manifest per job, atomic outputs (tmp + os.replace), a per-step `version` bumped only when that step's output format changes (a git pull never invalidates finished steps), a clear one-line reason + fix hint for every failure, real progress. See `docs/resumable-jobs.md`; `tests/test_resumable_*.py` guard it.
## اصل ۲۵ · متن کامل ویدیو همیشه در پوشهٔ پروژه (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۱۸) / #25 The script is always in the project folder

> خلاصه: هر ویدیو یک فایل `script.md` در پوشهٔ خودش دارد تا متن کامل برای کپی در ChatGPT/Gemini آماده باشد.

- Every video folder always has `videos/<name>/script.md`: the whole narration (every beat's `say`, dialogue turns, mascot lines) as clean Markdown, grouped by chapter, with the word count and runtime at 150 wpm. Ready to copy into ChatGPT, Gemini or any AI tool.
- It is generated from `video.yaml` (still the only source of truth) and rewritten automatically by `new`, `lint`, `stills`, `build`/`render`, `finish`, `reel`, `images` and whenever the Studio loads a project; on demand: `python3 -m khordegir script <project>`. Never edit it by hand. Commit it with the deck.
- `tests/test_script_md.py` guards it.

## اصل ۲۶ · میزبان واقعی، نه راوی دانشنامه (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۲۵) / #26 An authentic host, not an encyclopedia narrator

**Update 2027-01-01 (owner): the host shows his face — Asho History is no longer a faceless channel.** Dariush appears on camera at least for the hook / sign-on, the key verdicts and the closing question: a `host_cam` beat (his own recorded camera clip — full-frame talking head, picture-in-picture corner or split-screen "host vs evidence", `templates/host_cam`, `docs/host-cam.md`) or a take recorded with the Studio's camera (Record → Camera & cutout; `docs/on-camera-guide.md`). Thumbnails may feature **his own real face photo**; **never an AI-generated likeness of him** — not in a thumbnail, a scene or a reconstruction. The mic recording stays the audio track. Current authentic-host rules (mirrored from `channel.yaml` → `authenticity.rules`; a test checks it; the calm-era wording below is kept for the calm engine option):

- Active host, not a narrator reciting an encyclopedia; the host is Dariush, on camera and in his own recorded voice, speaking to the viewer.
- Hook first; the first sentence (the first 3 seconds) is a strong hook — in the debate format the contested claim itself, otherwise a startling true fact, a primary-source quote, a mystery question or a vivid high-stakes moment; never a greeting, a reflection or a bland setup.
- Sign-on right after the hook, within ~20–30 seconds; a short line with the first name only ("I'm Dariush, and this is Asho History.", variations allowed); never a surname, city or other personal details, never before the hook.
- Face on camera; the host appears on camera at least for the hook / sign-on, the key verdicts and the closing question (host_cam template or a recorded camera take); thumbnails may use his own real photo, never an AI-generated likeness of him.
- Reasoned first-person judgements and the final verdict are always clearly separated from sourced fact; no opinions on current politics or living leaders; never invented personal experiences.
- Original synthesis, not encyclopedia re-narration; every episode has its own angle (authenticity.angle) and at least one primary-source or lesser-known detail, logged in FACT-AUDIT.md.
- Variety in form, never in hook strength; rotate the hook type and record it (authenticity.opening), no two consecutive episodes with the same hook type, title pattern or thumbnail composition, vary the chapter structure, mix elements of several successful videos and never copy one video's structure.
- The host's own recorded voice on every published episode; no stock or default TTS voices (TTS only for drafts, marked draft - true).
- Real PD/CC archive pictures first; one source picture in at most 2 episodes and one B-roll clip in at most 3, AI images only for symbolic scenes, never a real person's likeness, no generic stock footage.
- Fewer, better episodes; every episode passes the authenticity checklist and the viral packaging gate before it is merged or published.
- After the hook and short sign-on, go straight to both sides of the dispute and the evidence; do not add an opening agenda, chapter list, lengthy disclaimer or the verdict first.
- During the first 60 seconds, do not narrate a table of contents, channel meta-commentary or a generic disclaimer such as "every fact here is sourced." Introduce source attribution naturally alongside the claim it supports and document the full audit in FACT-AUDIT.md.
- Do not stack multiple names, dates, specialist terms or abstract concepts in the first 30 seconds; introduce only what the viewer needs to understand the dispute.
- Keep the main body easy to follow with short spoken sentences and smooth transitions; structure it around the two sides and the evidence, not a forced chronology.
- End on the verdict and the either/or question: give a concise, memorable verdict, preserve any important uncertainty, and use only a brief, relevant call to action. Avoid a prolonged wind-down or repeated summary.
- Iran-related episodes only: the host openly defends Iran's history from a proud pro-Iran perspective (channel.yaml editorial_stance), states the strongest opposing argument fairly and answers it with sourced evidence, never exaggerates, never insults another nation, ethnicity or faith, and keeps the stance on history, not current politics. Other episodes get no Iran angle by default.

**Lint (2027-01-01):** `khordegir lint` WARNs when a debate episode has no on-camera segment (`host_cam` beat, a CAM/SCAM beat or `on_camera: true`), or none at the hook / closing (`khordegir/debate.py`).

> خلاصه: یوتیوب محتوای «تکراری/ساختهٔ AI» را از درآمد محروم می‌کند. Asho History یک میزبان واقعی دارد: داریوش، با صدای خودش، که بعد از قلاب با نام کوچکش خودش را معرفی می‌کند، گاهی برداشت شخصی و آرامش را می‌گوید و برای هر قسمت زاویهٔ خودش را دارد.

Why (from "YouTube's NEW Rules For Faceless Channels", 2026-12; written when the channel was faceless and calm — superseded by the face-on-camera update above): faceless is fine, but channels that re-narrate Wikipedia through AI with a passive voice are being demonetized as reused / inauthentic content. Adapted for a calm history channel:
- Active host, not a narrator reciting an encyclopedia; the host is Dariush, speaking to the viewer in his own recorded voice.
- Sign-on right after the hook, within ~30 seconds; a short calm line with the first name only ("I'm Dariush, and this is Asho History.", variations allowed); never a surname, city or other personal details, never before the hook.
- Gentle first-person reflections and reasoned historical judgements, sparingly (about one every ~5 minutes, never more than ~one a minute), always clearly separated from sourced fact; no opinions on modern politics; never invented personal experiences.
- Original synthesis, not encyclopedia re-narration; every episode has its own angle (why this story matters tonight, `authenticity.angle`) and at least one primary-source or lesser-known detail, logged in FACT-AUDIT.md.

Good (calm, active, separated from fact):
- "The register says only this: 'absent, brewing beer.' [pause] I find it oddly comforting that three thousand years ago, someone still needed a day off."
- "Herodotus says Xerxes led more than five million people into Greece. If I'm honest, the sources make me doubt it; most historians today think the army was a small fraction of that."
- "We don't know what she thought that night. What strikes me is that she kept the letter."

Bad:
- "The Persian Empire was founded in 550 BC by Cyrus the Great. It was the largest empire of its time." (encyclopedia read, no host, no angle)
- "I remember walking through these ruins myself…" (an invented personal experience)
- "Honestly, I think this is just like today's politicians." (modern political opinion)
- "I'm Dariush Khosrowan, from …" (surname and personal details on air)

## اصل ۲۷ · قلاب قوی، تنوع در فرم (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۲۵) / #27 A strong hook, variety in form

> خلاصه: قلاب همیشه قوی است (در ۳ ثانیهٔ اول)، فقط با لحن آرام. نوع قلاب، الگوی عنوان، ترکیب تامبنیل و ساختار فصل‌ها از قسمتی به قسمت بعد عوض می‌شود؛ آرامش و قدرت قلاب هرگز.

- Hook first; the first sentence (the first 3 seconds) is a strong hook — a startling true fact, a primary-source quote, a mystery question or a vivid high-stakes moment — powerful content, calm delivery; never a greeting, a reflection or a bland setup.
- Variety in form, never in calm or hook strength; rotate the hook type and record it (authenticity.opening), no two consecutive episodes with the same hook type, title pattern or thumbnail composition, vary the chapter structure, mix elements of several successful videos and never copy one video's structure.
- Hook types (`authenticity.opening`): `startling-fact`, `source-quote`, `mystery-question`, `vivid-moment` (+ `contradiction` for One Past, Two Memories). The first-person reflection never replaces or delays the hook. Thumbnail compositions (`youtube.thumbnail.composition`): portrait, object, document, landscape, architecture, scene, detail.

Good hook (calm voice, strong content, first 3 s):
- startling-fact: "In 1691, the ruler of Japan asked a German doctor to dance for him. [pause] So he did."
- source-quote: "'Absent. Brewing beer.' [pause] That is how one worker's day was recorded, three thousand years ago."
- mystery-question: "Why did the builders of Newgrange, five thousand years ago, cut a narrow window that lets in the sun on only a few mornings a year?"
- vivid-moment: "The Thames is frozen solid, and on the ice, someone is roasting an ox."
Then: "I'm Dariush, and this is Asho History. Pour yourself something warm…"

Bad hook:
- "Welcome back to Asho History. Tonight, settle in for a calm story about Edo." (greeting first, no hook)
- "Long ago, Japan was a very different place." (bland setup)
- "I've always found Japanese history fascinating." (a reflection in place of the hook)
- "You WON'T BELIEVE what this shogun did!" (hype; the content is strong, the delivery must stay calm)

## اصل ۲۸ · صدای خود، تصویرهای خود (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۲۵) / #28 Own voice, own look

- The host's own recorded voice on every published episode; no stock or default TTS voices (TTS only for drafts, marked draft - true).
- Real PD/CC archive pictures first; one source picture in at most 2 episodes and one B-roll clip in at most 3, AI images only for symbolic scenes in the channel's own warm painterly look, no generic stock footage.
- The reuse index is the channel's own LICENSES logs: `khordegir lint` compares the Commons sources in this episode's `img/LICENSES.md` with every other episode's and WARNs past the limits.

## اصل ۲۹ · هویت کانال (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۲۵) / #29 Channel identity

- The channel is a person, not a "cool history channel": host Dariush (first name only), on camera and in his own voice (since 2027-01-01), the gold flame-crest logo (the "M" no longer matches the name Asho History — a new mark is an open owner decision), and an About text written in his own words.
- The About text draft lives in `channel.yaml` → `authenticity.channel_description_draft` (status: draft). No tool publishes it: the owner approves it and pastes it himself into YouTube Studio → Customization → Basic info. Never a ChatGPT-sounding description ("Welcome to our channel, where we explore the fascinating world of…").

## اصل ۳۰ · کمتر، بهتر: چک‌لیست اصالت (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۲۵) / #30 Fewer, better: the authenticity checklist

- Fewer, better episodes; every episode passes the authenticity checklist before it is published.
- Since 2027-01-01 the checklist also covers the debate format (both sides by ~30–45 s, a re-hook per chapter, the verdict at the end, the either/or closing question pinned, ≥ 3 Shorts), the host on camera, the Iran-only editorial stance (#35) and the viral packaging gate (#36); debate-format episodes are checked by `khordegir/debate.py` whatever their edit style.
- The checklist is `channel.yaml` → `authenticity.checklist` (strong calm hook first · first-name sign-on right after it · at least one reflection apart from fact · active voice · unique angle + one primary-source or lesser-known detail · hook type, title pattern and thumbnail composition differ from the previous episode · own voice · image reuse checked · no authenticity lint warnings left unexplained).
- Enforced softly: `khordegir lint` WARNs (`khordegir/authenticity.py`, docs `docs/authenticity.md`, tests `tests/test_authenticity.py`) on calm-engine episodes — never ERRORs, so older episodes still lint with 0 errors. The master prompt carries all of it (AUTHENTIC HOST section).

## اصل ۳۱ · وضعیت قسمت فقط جلو می‌رود (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۲۵) / #31 Episode status only moves forward
وضعیت هر قسمت فقط رو به جلو می‌رود و لینک یوتیوب قسمت منتشرشده هرگز پاک نمی‌شود. نوشتن قسمت جدید هرگز وضعیت قسمت‌های دیگر را بازنویسی نمی‌کند.
- `playlists/<series>.yaml` is the one source of truth for each episode's status (planned < scripted < recorded < exported < published), `url`, `video_id`, `publish_at` and `published_at`. The status table in `playlists/<series>.md` is generated from it.
- Change ONE episode with `python3 -m khordegir playlist status <playlist> <slug> <status> [--url …]` (or `playlist add`); it merges with the file on disk, keeps every other episode byte for byte and refuses to move an episode back or replace a published link (`--force` only for a deliberate fix). Never regenerate the list or the table by hand.
- `khordegir publish` records published + link automatically; the upload receipt `videos/<slug>/youtube-upload.json` (machine-local, git-ignored) heals a stale YAML on every load and with `khordegir playlist sync`; a Studio update snapshots the statuses and puts them back forward-only.
- Before committing a playlist change: `python3 -m khordegir playlist check` (0 problems). Docs: `docs/episode-status.md`; tests: `tests/test_episode_status.py`.

## اصل ۳۵ · دیدگاه میزبان: دفاع از تاریخ ایران، فقط در قسمت‌های مربوط به ایران (درخواست صاحب پروژه، ۲۰۲۷-۰۱-۰۱) / #35 Host perspective: defending Iran's history — Iran-related episodes only

> خلاصه (به قول صاحب پروژه: «نظر من این است که همیشه از تاریخ باشکوه ایران دفاع کنم»): وقتی محتوای یک قسمت به ایران/پارس مربوط است، کانال آشکارا دیدگاهی سربلند و طرفدار ایران دربارهٔ تاریخ ایران دارد و از آن دفاع می‌کند — کوروش و هخامنشیان، اشکانیان و ساسانیان، دانش، شاعران و فرهنگ ایرانی — به‌عنوان دیدگاه اعلام‌شدهٔ میزبان. این **فقط** برای قسمت‌های مربوط به ایران است؛ مجوزی برای کشاندن ایران به هر قسمت یا ترجیح موضوعات ایرانی نیست. دفاع با مستندات قانع‌کننده می‌شود، نه با اغراق.

- **Scope:** applies ONLY when an episode's content is related to Iran / Persia (`stance.iran_related: true`, or the lint detects Iranian / Persian subjects in the title or narration). It is not a mandate to bring Iran into every episode or to favour Iranian topics; other episodes get no Iran angle unless the evidence itself makes Iran part of the story.
- **The stance:** in those episodes the host openly takes a proud, pro-Iran perspective on Iranian / Persian history and defends it (Cyrus and the Achaemenids, the Parthians and Sasanians, Persian science, poets and culture) as his declared viewpoint — `channel.yaml` → `editorial_stance`.
- **Integrity guardrails (what makes the defence persuasive):** every claim sourced and logged in FACT-AUDIT.md; state the strongest opposing argument fairly and answer it with evidence (`stance.opposing_view` + `stance.answer`); never invent, inflate or exaggerate facts, numbers or quotes; never insult or mock other nations, ethnicities or faiths; the stance is about history, not opinions on current politics, governments or living leaders.
- **Checked:** `khordegir lint` (`khordegir/debate.py`) WARNs when an Iran-related episode has no `stance.opposing_view` / `stance.answer`, no FACT-AUDIT.md or a FACT-AUDIT.md without source URLs; the authenticity checklist asks the same before publishing. Episodes that are not Iran-related are never asked for a stance.

## اصل ۳۶ · دروازهٔ بسته‌بندی وایرال (درخواست صاحب پروژه، ۲۰۲۷-۰۱-۰۱) / #36 Viral packaging gate

> خلاصه: هر ویدیو باید واقعاً ترند‌محور و آن‌قدر گیرا باشد که بتواند وایرال شود: عنوان، تامبنیل، قلاب، متن و تصویرِ بی‌نقص. هر قسمت پیش از merge از این دروازه می‌گذرد و نتیجه در package.md ثبت می‌شود.

Every episode passes this gate before it is merged (and again before publishing); the record lives in `package.md` → `## 12. VIRAL PACKAGING GATE`:

1. **Trend proof:** the topic ties to a verified trend within ~10 days (a film, a show, an anniversary, a news story, a search spike — date and link), or it is a proven evergreen with cited evidence from breakout videos (views vs subscribers on small history channels — cite at least 2 `research:<key>` entries from `research/breakouts.yaml`, #39). Heading `### TREND PROOF`.
2. **Titles:** write at least 10 title candidates and score each (clarity of the dispute, curiosity gap, trend keyword first, ≤ 60 characters, no clickbait lie); keep the top 3 with their scores. Heading `### TITLE CANDIDATES` (≥ 10 numbered lines with `score NN/25`, then `TOP 3:`).
3. **Thumbnails:** 3 concepts (2–4 words, one strong focal image, high contrast, the host's real face where suitable, readable at phone size); pick one with a reason. Title and thumbnail complement each other, never repeat the same words. Heading `### THUMBNAIL CONCEPTS` (3 numbered concepts, `PICK: <n>`).
4. **Hooks:** 3 variants for the first 3–5 seconds; pick the strongest. The first 30 seconds pay off the title's promise. Heading `### HOOK VARIANTS` (3 numbered variants, `PICK: <n>`).
5. **Script retention pass:** a re-hook before each chapter, an open loop to the verdict, no slow stretch over ~20 seconds. Heading `### RETENTION PASS`.
6. **Visual pass:** a fresh image every few seconds, the first 60 seconds densest (#20), the contact sheet (`khordegir stills`) reviewed. Heading `### VISUAL PASS`.
7. **Perfect hook checklist (#37):** the picked hook passes all 12 items of the perfect hook checklist below, each marked ✔ with a one-line justification, the target emotion named. Heading `### PERFECT HOOK CHECKLIST`.

**Checked:** `khordegir lint` (`khordegir/debate.py` → `packaging_issues`) WARNs when a debate-format episode (or one with `viral_gate: true`) has no package.md, or package.md lacks the trend proof, fewer than 10 scored title candidates or no top 3, fewer than 3 thumbnail concepts or no pick, or fewer than 3 hook variants or no pick, or no perfect hook checklist (#37). The master prompt asks for the section (MASTER-PROMPT.md → VIRAL PACKAGING GATE, output section 12) and `channel.yaml` → `authenticity.checklist` carries the six gate items.

## اصل ۳۷ · چک‌لیست قلاب بی‌نقص: قلاب باید احساس برانگیزد (درخواست صاحب پروژه، ۲۰۲۷-۰۱-۰۱) / #37 Perfect hook checklist: a perfect hook triggers an emotion

> خلاصه: قلاب بی‌نقص یک احساس را برمی‌انگیزد (خشم از بی‌عدالتی، ناباوری، شگفتی، ترس، غرور، کنجکاوی). هر قسمت سه نسخهٔ قلاب می‌نویسد، هر کدام را با این ۱۲ بند می‌سنجد، بهترین را برمی‌گزیند و برای قلاب برگزیده هر ۱۲ بند را با ✔ و یک خط توجیه در package.md ثبت می‌کند. بخشی از دروازهٔ بسته‌بندی وایرال (#36).

Part of the viral packaging gate (#36, item 7). Every episode writes 3 hook variants, scores each against the 12 items (`NN/12`), picks the best, and records the picked hook's checklist in `package.md` → `### PERFECT HOOK CHECKLIST` — all 12 items required, each marked ✔ with a one-line justification:

1. **Emotion:** name the target emotion(s) the hook triggers — outrage / injustice, disbelief, awe, fear, pride, curiosity — and the line must actually trigger it.
2. **First 1–3 s:** a concrete image, number, name or primary-source quote; no greeting, no setup, no "today we…".
3. **Challenges a belief the viewer holds** (pattern interrupt: "You were taught X. The evidence says otherwise.").
4. **Stakes:** why it matters to the viewer (identity, fairness, the truth about their own history or faith).
5. **Open loop:** a question left unanswered until the verdict.
6. **Pays off the title and thumbnail promise within ~30 s** (no bait-and-switch), complementing rather than repeating them.
7. **Specific and vivid:** dates, names, numbers, sensory detail.
8. **Tight:** the first spoken line ≤ ~20 words / ~5 s; the whole hook ≤ ~30 s before the sign-on.
9. **Tension / contrast:** two sides or two sharply opposed facts.
10. **Visual sync:** the first frame shows the hook's subject with motion; the host on camera with eye contact for the claim.
11. **True and sourced** (in FACT-AUDIT.md), no exaggeration.
12. **Delivery note:** pace, a pause before the reveal, emphasis words marked in the script (`*word*` / `[pause]`).

**Checked:** `khordegir lint` (`khordegir/debate.py` → `hook_issues`) WARNs on a debate-format episode (or `viral_gate: true`) when package.md has no PERFECT HOOK CHECKLIST, fewer than 12 ✔ items, or no target emotion named; and when the script's first spoken line runs over ~20 words or starts with a greeting. The master prompt asks for it (VIRAL PACKAGING GATE item 7, output section 12) and `channel.yaml` → `authenticity.checklist` carries it.

## اصل ۳۹ · الهام فقط از جهش‌های کانال‌های کوچک؛ package.md دست‌کم دو مورد از research/ را نقل می‌کند (درخواست صاحب پروژه، ۲۰۲۷-۰۱-۰۱) / #39 package.md cites ≥ 2 research/ small-channel breakout entries (extends #38)

> خلاصه: الگوی بسته‌بندی (عنوان، قلاب، تامبنیل، موضوع) فقط از ویدیوهای جهشیِ کانال‌های کوچک (زیر ~۵۰ هزار مشترک، بازدید ≥ ۱۰ برابر مشترک یا ≥ ۱۰ برابر بازدید معمول) گرفته می‌شود که در `research/` ثبت و تأیید شده‌اند. هر package.md دست‌کم دو مورد را با کلید `research:<key>` نقل می‌کند؛ شکل را وام بگیر، نه کلمه و تصویر را.

Inspiration for packaging comes only from the verified small-channel breakouts in [`research/`](research/README.md) (channel < ~50K subs at upload; views ≥ 10x subscribers or ≥ 10x the channel's typical views; long-form). Every new episode's `package.md` → `### TREND PROOF` (#36.1) cites **at least 2** entries as `research:<key>` (keys from `research/breakouts.yaml`), each with one line on what it borrows (title shape, hook move, thumbnail idea, topic demand). #38 sets the minimum bar for any inspiration (≥ 5× the channel's median); the verified cases in `research/breakouts.yaml` use the stricter bar above. Borrow the shape, never the words or the image. Before choosing a topic, read `research/patterns.md` and the episode's row in `research/history-on-trial-scoring.md`. New cases, and every channel looked at and rejected (with the reason), go into `research/` (README.md → "How to add entries"; `research/HANDOFF.md`).

**Checked:** by review for now (lint check planned: `research/HANDOFF.md` → Next 1). The master prompt asks for the citations (VIRAL PACKAGING GATE item 1).

## English (for contributors / AI)
Preview == output · deterministic seek rendering · video.yaml is the only source of truth · templates are data + schema · user transforms on an outer wrapper, GSAP on the inner node · themes are semantic tokens · Persian/RTL first, DOM text · offline, 127.0.0.1 only · one implementation per logic (Python) · every PR ships a test.
Red lines: no new templates/themes/FX before the MVP loop works; no terminal/code/keyframes for users; nothing that breaks editor-free rebuilds; no preview/output divergence; nothing in the SCAM webcam zone; no cloud/paid dependency in the core path; ≤30 template folders; no merge/force-push without owner approval; license-compatible deps only (GSAP no-code clause flagged, unverified).
Channel: Asho History (renamed 2027-01-01; formerly Mazda Media / Mazda Podcast, formerly English Convey) = since 2027-01-01 controversial, debate-driven history (disputes between nations and peoples over heroes, inventions, poets, foods; faith vs archaeology; myth vs evidence; hero-or-villain figures), energetic edit (style viral-v2), 12–20 min, contested claim as the hook in the first 3 s, sign-on right after, both sides by ~30–45 s, a re-hook per chapter, the verdict held to the end, a closing either/or question pinned as the first comment, ≥ 3 Shorts from the most contested claim; host Dariush on camera (host_cam) at least for the hook/sign-on, verdicts and closing question, own real photo in thumbnails, never an AI likeness; Iran-related episodes only: the host's declared proud pro-Iran perspective with sources, the strongest opposing view answered, no exaggeration, no insults, no current politics (#35); every episode passes the viral packaging gate (#36). Theme ids mazda-media / mazda-media-fa (aliases asho-history / asho-history-fa), handle @MazdaPodcast. The calm format below is the engine option for calm playlists (series_type: calm).
Calm format (engine option): since 2026-12-21 calm, peaceful night-time history stories on searched topics: max 15 min (~1.3–1.65k words), 3–5 calm chapters, ~110 wpm warm narration that never mentions sleep, no hype/cliffhangers/re-hooks/gore/self-help; titles "<Story> | Calm History for Bedtime"; calm cinema edit (`edit_style: calm`: the picture changes every 8–14 s — 2–3 cross-dissolving shots per beat, each with one slow eased move such as a focal push-in or a full side-to-side traverse, never two identical moves in a row, no zoom past a file's resolution; gentle rotating dissolves, dip to warm black at chapters; ambient life per scene (snow, dust, embers, hearth/candle glow, mist) + breathing vignette + grain; animated chapter cards, no other text; muted PD/CC video B-roll allowed, never film/TV clips (Content ID); still no whooshes, hits, flashes, kinetic text or fast cuts; warm dim grade; "Sleep Stories" beatless bed ~-30 LUFS, credit in description); every fact in FACT-AUDIT.md with URLs. Earlier ~10-min viral packages are legacy on their branches. Brand: gold flame-crest "M" (khordegir/assets/logos/mazda-media-512.png), gold #D4A52A on charcoal #0A0E15, themes mazda-media / mazda-media-fa, handle TBD.
#20 Visual density (fast/legacy formats, not calm episodes): a fresh relevant picture (real PD/CC photo first, else AI) on nearly every beat (never 2 beats in a row, max 2 uses), varied templates + camera moves so the screen changes every few seconds, a fast-cut opening (new picture every 2–4 s in the first 60 s); enforced by the importer default and lint. Every slide shows a visible image (no empty text cards), backdrop dim ≤ 0.55, chapter_map tiles always have photos.
#21 Publish-ready (hook/re-hook/nudge/Shorts parts: fast/legacy formats only): real PD/CC photos first with img/LICENSES.md (AI only symbolic, no real likeness), hook = number/shock in 3 s + open question + stakes + promise, a re-hook ending every chapter, one subscribe nudge at 40–50 %, end_screen with 2 videos, 3 titles ≤ 60 chars, thumbnail ≤ 4 words, neutral framing on politics, sources in metadata, publish news within 24–48 h, 3 Shorts; lint WARNs on the measurable parts.
#22 Circles only on real evidence: any circle/spotlight/zoom callout sits on a real, sourced document or photo of the thing discussed (logged as real in img/LICENSES.md with a source:), never on AI, fake or unrelated imagery; otherwise ring: false.
#23 Counters never wait on the timeline: no stalls, final values visible within ~0.6 s.
#24 Every multi-step job is resumable; never redo finished work (khordegir/steps.py, docs/resumable-jobs.md).
Series One Past, Two Memories (playlists/one-past-two-memories.md): documentary exception for that playlist only (series_type documentary): no bedtime suffix, ~145 wpm 11–14 min, cold open on a contradiction, paid-off curiosity loops, documentary music bed, never a country treated as one person, end with understanding not a verdict; accuracy/licensing/brand/calm picture engine unchanged.
#25 Script file: every video folder keeps script.md (the full narration from video.yaml, by chapter), auto-regenerated by new/lint/stills/build/finish/Studio load and `khordegir script`; never hand-edited, always committed.
#26 Authentic host: Dariush, the owner's own voice, an active host talking to the viewer, a first-name-only sign-on right after the hook (within ~30 s), sparing reflections and reasoned judgements kept apart from sourced fact (no modern politics, no invented experiences), an original angle + one primary-source or lesser-known detail per episode.
#27 Strong hook, variety in form: the first 3 s are always a strong hook (startling fact, source quote, mystery question, vivid moment) in the calm voice; the hook type, title pattern, thumbnail composition and chapter structure rotate between consecutive episodes, never the calm or the hook's strength.
#28 Own voice, own look: the host's recorded voice on every published cut (TTS drafts only), real PD/CC archive first, one source picture in ≤ 2 episodes and one clip in ≤ 3, AI only symbolic in the channel's look, no generic stock footage.
#29 Channel identity: a person (Dariush), a unique logo, an About text in his own words (draft in channel.yaml, pasted by the owner).
#30 Fewer, better: the authenticity checklist (channel.yaml authenticity.checklist) before every publish; lint WARNs on the checkable parts.
#31 Episode status only moves forward: playlists/<series>.yaml is the source of truth; change one episode with `khordegir playlist status` (never rewrite other episodes' rows or the generated table); published links are never removed; `khordegir playlist check` before committing.
#35 Host perspective (Iran-related episodes only): a proud, pro-Iran perspective on Iranian/Persian history as the host's declared viewpoint, with every claim sourced in FACT-AUDIT.md, the strongest opposing argument stated fairly and answered, nothing invented or exaggerated, no insults to any nation/ethnicity/faith, history only (no current politics); never a mandate to bring Iran into other topics. Lint: khordegir/debate.py.
#36 Viral packaging gate (every episode, before merge): trend proof (≤ ~10-day trend or cited evergreen breakouts), ≥ 10 scored title candidates with the top 3 kept, 3 thumbnail concepts + pick, 3 hook variants + pick (first 30 s pays off the title), retention pass, visual pass, the perfect hook checklist (#37) — all in package.md section 12; lint WARNs on missing parts.
#37 Perfect hook checklist: a perfect hook triggers a named emotion (outrage/injustice, disbelief, awe, fear, pride, curiosity); 3 variants scored /12, the pick passes all 12 items (emotion · concrete first 1–3 s, no greeting · challenges a belief · stakes · open loop to the verdict · pays off title/thumbnail in ~30 s · specific and vivid · first line ≤ ~20 words, hook ≤ ~30 s · tension/contrast · visual sync + host eye contact · true and sourced · delivery note), each ✔ with a one-line reason in package.md → PERFECT HOOK CHECKLIST; lint WARNs when it is missing, has < 12 ✔ or no emotion, or the first line is > ~20 words or a greeting.
#39 Cite the research (extends #38): packaging ideas come from the verified small-channel outliers in research/ (< ~50K subs, ≥ 10x subs or typical views); every package.md cites ≥ 2 `research:<key>` entries in TREND PROOF, borrowing the shape, never the words or the image; every channel looked at (kept or rejected) is recorded in research/channels.yaml.


## اصل ۳۲ · هویت بصری تاریخی بازتولیدپذیر / #32 Reproducible Historical Visual System (2026-12-27)

**هدف:** برای مستندهای آرام و انسان‌محور Asho History یک زبان بصری منسجم و قابل‌بازتولید بسازیم: **The Annotated Living Atlas** با سه جهان بصری:
- **The Atlas:** جغرافیا، مرزهای تاریخی، مسیرها، تجارت، مهاجرت و نقشهٔ کارزارها.
- **The Chronicle:** خط زمان، رویدادهای موازی، سلسله‌ها، علت و معلول و تغییر تاریخی.
- **The Living Archive:** زندگی روزمره، خانه‌ها، کارگاه‌ها، اشیا، اسناد، غذا و شواهد مادی.

**قواعد محصول و معماری**
- تم اختیاری Studio با نام `mazda-living-atlas` در `khordegir/themes/mazda-living-atlas.js` تعریف می‌شود و در `themes/_list.js` ثبت می‌شود. رنگ‌های اصلی Mazda (زغالی #0A0E15 و طلایی #D4A52A)، لوگو، هندل و تم پیش‌فرض حفظ می‌شوند. انتخاب تم فقط برای پروژه/ویدیوی جدید است؛ ویدیوهای قبلی تغییر نمی‌کنند.
- `video.yaml` تنها منبع حقیقت باقی می‌ماند. قالب‌ها همچنان `schema.json + template.js` و تم‌ها همچنان `Stage.defineTheme` هستند.
- ابتدا قالب‌های موجود را گسترش بده: `map_pin`, `map_dots`, `map_choropleth`, `flight_route`, `globe_spin`, `timeline`, `cycle_diagram`, `flowchart`, `mind_map`, `compare`, `docu_evidence`, `evidence_doc`, `layers`, `parallax_photo`, `image_full`, `photo_beat`.
- قالب جدید برای هر حالت، دوره، کشور، سرباز یا افکت ممنوع است. فقط پس از ممیزی reuse و عبور از دروازهٔ MVP می‌توان یک قالب تجمیعی `history_map` با حالت‌های کنترل‌شدهٔ `establish/route/territory/network/campaign/battle` را بررسی کرد. افزودن آن باید با سقف حدود ۳۰ پوشهٔ قالب سازگار باشد.
- AI فقط دادهٔ ساختاریافته و معتبر داخل اسلایدهای معمولی `video.yaml` تولید می‌کند؛ نه JavaScript/CSS/HTML/Python برای هر صحنه، نه renderer دوم، نه پروژهٔ موازی.
- پیش‌نمایش و خروجی از Stage یکسان و `seek(t)` قطعی استفاده می‌کنند. هر تغییر تصادفی فقط با seed ثابت؛ بدون `Math.random()`, ساعت واقعی، `requestAnimationFrame`, CSS animation clock یا درخواست شبکه.
- نقشه‌ها projection، coordinate system، extent، calibration و دورهٔ تاریخی مشخص دارند. مسیر نامطمئن به‌صورت corridor و مرز مورد اختلاف به‌صورت dashed/shaded نمایش داده می‌شود. مرزهای امروزی جای مرز تاریخی را نمی‌گیرند.
- دارایی‌های سرباز/کشتی/ساختمان/شیء باید محلی، نسخه‌بندی‌شده، دارای مجوز، دوره/فرهنگ/منطقه و provenance باشند. هر نماد سرباز معمولاً یک یگان/گروه را نشان می‌دهد، نه تعداد دقیق افراد.
- هر تاریخ، مسیر، مرز، تعداد، آرایش نظامی، شیء و نقل‌قول باید منبع یا وضعیت عدم‌قطعیت صریح داشته باشد. بازسازی AI هرگز به‌عنوان عکس آرشیوی معرفی نمی‌شود.
- حرکت آرام و هدفمند باقی می‌ماند: نقشه و دیاگرام برای توضیح‌اند، نه نمایش دائمی افکت؛ بدون HUD بازی، نئون، خون‌ریزی، حرکت بی‌دلیل یا شلوغی متن.
- هر قالب/قابلیت جدید به schema، fixture، تست خودکار، فریم نمونه، آزمون برابری preview/export و تأیید مالک نیاز دارد. قبل از کارکرد حلقهٔ MVP، تغییرات نمایشی تازه اضافه نمی‌شوند.
- برنامهٔ کامل و قرارداد کدنویسی AI در `docs/historical-visual-system/` نگهداری می‌شود. این بخش قانون و نقشهٔ راه است، نه ادعای پیاده‌سازی renderer نقشه/نبرد.

## اصل ۳۳ · از قلاب مستقیم وارد داستان شو / #33 Turn the hook into the story (2026-12-30; expanded 2026-12-31)

**هدف:** قلابی که بیننده را نگه می‌دارد باید بلافاصله به خود داستان وصل شود؛ بعد از آن، مقدمهٔ دوم، فهرست فصل‌ها یا اعلام موضع زودهنگام نباید مسیر روایت را قطع کند.

- After the hook and short sign-on, go straight into the first story beat or source-backed context; do not add an opening agenda, chapter list, lengthy disclaimer or personal verdict first.
- For a scene-led explanatory opening, make the first roughly **15–25 seconds** one compact movement: a specific, verifiable human-level scene, its connection to the central event/problem, and one clear story question when that question fits naturally. The first frame and sentence must still hook immediately; this is a guide, not a target to pad to.
- During the first 60 seconds, do not narrate a table of contents, personal stance, channel meta-commentary or a generic disclaimer such as "every fact here is sourced." Attribute sources naturally alongside the relevant claim; keep the complete claim audit in FACT-AUDIT.md.
- Delay any personal reflection until the viewer has received the key context and evidence; clearly separate interpretation from fact. For topics that require neutrality, do not state a personal political position; present relevant positions fairly.
- Keep the opening sequence simple: **strong scene / fact / question → one brief sign-on (and, where appropriate, a short welcome) → the story's first fact, source or causal step.** Use chapter cards later; do not narrate a list of everything the video will cover.
- Keep the main body easy to follow with short spoken sentences and smooth transitions. Prefer chronological and cause-and-effect progression when it clarifies the story, but do not force chronology onto a comparison, thematic inquiry or source-led story that needs another structure.
- End once the central question has been answered: deliver a concise, memorable takeaway, retain important uncertainty, and add only a brief, relevant call to action. Avoid a prolonged wind-down or repeating the whole video.
- The host's voice and judgement still matter. The rule is about timing, not removing personality: a brief, genuine reflection may follow the relevant evidence when the format allows it; it must never be presented as a sourced fact.
- Before approving a script, inspect its first 60 seconds separately. Confirm that the viewer is already receiving the promised story, not listening to a second introduction, a multi-item roadmap or an early personal verdict.
- Treat the Cuba crisis retention example in [the 2026-12-30 case study](docs/CUBA-CRISIS-RETENTION-CASE-STUDY-2026-12-30.md) as a useful hypothesis, not proof of causation or a universal retention formula. Its sample was small and early; confirm patterns across comparable uploads before changing channel strategy.

**Scope:** the Cuba upload was a current-affairs explainer, not a model for Asho History's default subject matter, calm style or visual grammar. Transfer the opening, sequencing and concise-ending lessons only. Preserve Asho History's strong calm hooks, originality, accuracy, first-name host sign-on, 8–14-second calm visual rhythm and editorial promise.

## اصل ۳۴ · قلاب متناسب با قالب و مخاطب / #34 Match the opening to the format and audience (2026-12-31)

**هدف:** داده‌های اولیهٔ کانال نشان می‌دهد یک نوع مقدمه برای تمام ویدیوها مناسب نیست. هویت اصلی Asho History همچنان تاریخِ آرام و انسان‌محور است؛ قالب‌های معمایی یا رویدادهای روز فقط وقتی استفاده می‌شوند که برای همان قسمت/سری صریحاً انتخاب شده باشند.

- For the default Calm History / Bedtime format, combine a warm, sensory, historically grounded scene with a clear point of intrigue; make the central question or promise legible within roughly the first 15–20 seconds.
- A warm invitation such as “Come in from the cold” may be part of the hook only when it immediately creates a specific scene; never use a generic greeting that delays the hook.
- For an explicitly selected Mystery / Current Events format, open on a concrete, verifiable human scene and state the stakes or conflict immediately; do not let atmosphere obscure what is at risk.
- Do not stack multiple names, dates, specialist terms or abstract policy concepts in the first 30 seconds; introduce only what the viewer needs to understand the opening scene and question.
- Treat Mystery / Current Events as an explicit format exception, not the default Asho History subject promise; transfer useful opening mechanics without steering the channel away from calm history.
- Keep the first 30 seconds human, visual and understandable. Introduce only the names, dates and specialist language necessary to follow the opening; explain additional context after the viewer understands the scene and why it matters.
- Never narrate a preview list such as “Part one…”, “we will cover X, Y and Z”, or “stay to see…”. Move from the hook and short sign-on into the actual story.
- The supplied channel review reports that the monastery video reached 145 views but averaged 1:10 / 6.74% viewed, while the Christmas and Yalda videos averaged 21.08% and 31.61% viewed. This suggests that reach and retention are different outcomes; the monastery's 35-second scene-setting before its question is a useful opening to inspect, not proof of a single cause.
- The same review reports stronger percentage-viewed results on several mystery/current-affairs uploads, including Cuba (35.40%) and the 1973 weapon video (33.73%). These are small samples and different audience/formats; use their opening mechanics only when the selected format calls for them, not as a reason to pivot the channel away from calm history.
- Read CTR as a packaging/discovery signal and retention/average view duration as post-click viewing signals. Keep views, impressions, traffic source, average percentage viewed, upload age and sample size distinct; do not call a video a winner from views alone.
- Treat the low-view results (including the India/Britain, AI mathematics and Ancient Rome examples) as diagnostic prompts, not proof that a whole subject category is doomed. Audience fit, title/thumbnail clarity, opening pace, distribution and the tiny sample can all contribute; compare several related uploads before making a strategy change.
- Use the full [channel performance review dated 2026-12-31](docs/CHANNEL-PERFORMANCE-REVIEW-2026-12-31.md) as a snapshot of owner-supplied data, not a statistically reliable ranking or causal experiment.

**Scope:** these are format-selection and opening lessons, not a change to the channel's promise. Unless an episode or playlist explicitly declares another format, write for Asho History's default calm-history audience. Keep the warm voice, source-led historical detail, strong first-three-second hook, first-name sign-on, originality and calm visual grammar.



## 38. Inspired by small-channel breakouts (owner rule, 1 Jan 2027)
Every new topic and title must be modelled on a documented breakout from a SMALL channel (under ~50k subscribers; outlier ratio = views ÷ that channel's recent median, ≥5×), not on big channels. Name the source video, its link and ratio, and the borrowed element (topic, title formula, thumbnail, hook) in package.md. Research lives in research/small-channel-breakouts/truth-or-legend.md (see research/README.md). Aim for 8–15 minutes for debate episodes (small-channel debate breakouts peak there, median 201×).
