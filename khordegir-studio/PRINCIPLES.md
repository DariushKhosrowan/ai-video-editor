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

## تم کانال Mazda Media: تاریخ آرام شبانه (درخواست صاحب پروژه، ۲۰۲۶-۱۲-۲۱) / Mazda Media channel theme: calm night-time history

> خلاصه: از ۲۰۲۶-۱۲-۲۱ کانال (English Convey تا ۲۰۲۶-۱۲-۱۷، اکنون Mazda Media) داستان‌های تاریخی **آرام و دلنشین برای شب** می‌سازد: واقعاً جالب، روی موضوعات پرجست‌وجو، با لحنی آرام؛ نه وایرال و پرهیجان.

**Brand (since 2026-12-17):** channel name **Mazda Media** (was English Convey). Logo: the gold flame-crest "M",
`khordegir/assets/logos/mazda-media-512.png` (also `-256`, `-1024`, `-watermark.png`, `-favicon.ico`, `mazda-media.jpg`, `mazda-media-on-white.jpg`).
Colours: gold **#D4A52A** on charcoal **#0A0E15**. Themes `mazda-media` (EN) / `mazda-media-fa` (FA). Handle: **TBD**. Old videos keep the `english-convey` theme and logo.

**Goal (replaces "history & surprising facts, viral/retention", 2026-12-21):** calm, peaceful night-time history stories that are genuinely interesting and on trending / searched topics (seasons, anniversaries, things people are looking up now).

**Narration**
- Never says the aim is to make viewers sleepy or bored, and never mentions sleep. The calm tone does the work.
- Warm, slow (~110 wpm), gentle, sensory detail, even rhythm, marked pauses (`[pause]` in the script). Plain native English.
- No hype, no cliffhangers, re-hooks or open loops, no gore or anxious content, no self-help.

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

**Accuracy (non-negotiable, unchanged)**
- Every fact verified and logged with URLs in the video's `FACT-AUDIT.md`.
- Legends labelled as legends; disputed numbers as ranges or "about"; no overclaims in titles or thumbnails.
- Images public domain / CC (AI only for symbolic scenes, no real likeness, no logos), credited in `img/LICENSES.md`.

**Publishing:** every episode belongs to a playlist (`playlists/<slug>.yaml`, status planned → scripted → recorded → published, moved forward automatically); channel defaults live in `channel.yaml`; posting slots are Mon, Wed, Fri, Sun at 20:00 UTC (next free slot taken automatically); the master prompt fills the whole `youtube:` block (title, description, tags, thumbnail, playlist, publish slot); publish in one click from Studio → Channel → Publish to YouTube (pre-flight on the file, chapters + captions timed from the narration, resumable upload, duplicate and slot checks) or `khordegir publish videos/<slug>` (`--dry-run` first); Channel → Analytics for the numbers. Setup (3 minutes, once): `docs/youtube-publish.md`.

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
subtitle ("A Mazda Media history series"), tagline ("The past happened once. Its meaning did not.") and description.

**A documented exception to the calm format, for this playlist only** (`series_type: documentary` in the playlist →
channel.yaml `series_types.documentary`, merged by `khordegir/channel.py` `for_episode()` in publish, pre-flight, `new`
and the master prompt; `khordegir/series.py` lint; tests `tests/test_series_documentary.py`):
- Titles have **no** "| Calm History for Bedtime" suffix; ~145 wpm, 1,600–2,000 words, 11–14 min, 6–8 chapters.
- A cold open on a genuine contradiction (no greeting first) and curiosity loops that are paid off are **required**, not forbidden.
- Music: the `documentary` bed (Kevin MacLeod, CC BY 4.0) ducked under the voice, not "Sleep Stories". Tags: history documentary, history explained, mazda media.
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

**Scope (2026-12-21):** applies to fast explainer / legacy viral formats; Mazda Media calm episodes follow the calm cinema rules above instead (licensing and real-photos-first still apply).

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

**Scope (2026-12-21):** hook/re-hook, subscribe-nudge, density and Shorts rules apply to fast explainer / legacy viral formats, not Mazda Media calm episodes; licensing, sourcing and neutral-tone rules apply everywhere.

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

## English (for contributors / AI)
Preview == output · deterministic seek rendering · video.yaml is the only source of truth · templates are data + schema · user transforms on an outer wrapper, GSAP on the inner node · themes are semantic tokens · Persian/RTL first, DOM text · offline, 127.0.0.1 only · one implementation per logic (Python) · every PR ships a test.
Red lines: no new templates/themes/FX before the MVP loop works; no terminal/code/keyframes for users; nothing that breaks editor-free rebuilds; no preview/output divergence; nothing in the SCAM webcam zone; no cloud/paid dependency in the core path; ≤30 template folders; no merge/force-push without owner approval; license-compatible deps only (GSAP no-code clause flagged, unverified).
Channel: Mazda Media (was English Convey until 2026-12-17) = since 2026-12-21 calm, peaceful night-time history stories on searched topics: max 15 min (~1.3–1.65k words), 3–5 calm chapters, ~110 wpm warm narration that never mentions sleep, no hype/cliffhangers/re-hooks/gore/self-help; titles "<Story> | Calm History for Bedtime"; calm cinema edit (`edit_style: calm`: the picture changes every 8–14 s — 2–3 cross-dissolving shots per beat, each with one slow eased move such as a focal push-in or a full side-to-side traverse, never two identical moves in a row, no zoom past a file's resolution; gentle rotating dissolves, dip to warm black at chapters; ambient life per scene (snow, dust, embers, hearth/candle glow, mist) + breathing vignette + grain; animated chapter cards, no other text; muted PD/CC video B-roll allowed, never film/TV clips (Content ID); still no whooshes, hits, flashes, kinetic text or fast cuts; warm dim grade; "Sleep Stories" beatless bed ~-30 LUFS, credit in description); every fact in FACT-AUDIT.md with URLs. Earlier ~10-min viral packages are legacy on their branches. Brand: gold flame-crest "M" (khordegir/assets/logos/mazda-media-512.png), gold #D4A52A on charcoal #0A0E15, themes mazda-media / mazda-media-fa, handle TBD.
#20 Visual density (fast/legacy formats, not calm episodes): a fresh relevant picture (real PD/CC photo first, else AI) on nearly every beat (never 2 beats in a row, max 2 uses), varied templates + camera moves so the screen changes every few seconds, a fast-cut opening (new picture every 2–4 s in the first 60 s); enforced by the importer default and lint. Every slide shows a visible image (no empty text cards), backdrop dim ≤ 0.55, chapter_map tiles always have photos.
#21 Publish-ready (hook/re-hook/nudge/Shorts parts: fast/legacy formats only): real PD/CC photos first with img/LICENSES.md (AI only symbolic, no real likeness), hook = number/shock in 3 s + open question + stakes + promise, a re-hook ending every chapter, one subscribe nudge at 40–50 %, end_screen with 2 videos, 3 titles ≤ 60 chars, thumbnail ≤ 4 words, neutral framing on politics, sources in metadata, publish news within 24–48 h, 3 Shorts; lint WARNs on the measurable parts.
#22 Circles only on real evidence: any circle/spotlight/zoom callout sits on a real, sourced document or photo of the thing discussed (logged as real in img/LICENSES.md with a source:), never on AI, fake or unrelated imagery; otherwise ring: false.
#23 Counters never wait on the timeline: no stalls, final values visible within ~0.6 s.
#24 Every multi-step job is resumable; never redo finished work (khordegir/steps.py, docs/resumable-jobs.md).
Series One Past, Two Memories (playlists/one-past-two-memories.md): documentary exception for that playlist only (series_type documentary): no bedtime suffix, ~145 wpm 11–14 min, cold open on a contradiction, paid-off curiosity loops, documentary music bed, never a country treated as one person, end with understanding not a verdict; accuracy/licensing/brand/calm picture engine unchanged.
#25 Script file: every video folder keeps script.md (the full narration from video.yaml, by chapter), auto-regenerated by new/lint/stills/build/finish/Studio load and `khordegir script`; never hand-edited, always committed.
