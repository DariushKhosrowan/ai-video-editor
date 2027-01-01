/* خودکار ساخته می‌شود — دستی ویرایش نکن (python3 -m khordegir index) */
window.TEMPLATE_INDEX = [
 {
  "name": "title_card",
  "js": "../templates/title_card/template.js",
  "schema": {
   "name": "title_card",
   "label": "کارت عنوان",
   "description": "یک عنوان بزرگ با تیتر کوچک و زیرعنوان؛ می‌تواند روی یک عکس تمام‌صفحه‌ی تیره باشد. برای شروع ویدیو یا شروع هر بخش.",
   "aliases": [
    "title-card",
    "عنوان"
   ],
   "category": "متن",
   "fields": [
    {
     "key": "eyebrow",
     "label": "تیتر کوچک بالا",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان اصلی (*زرد* ، ~قرمز~)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "subtitle",
     "label": "زیرعنوان",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "image",
     "label": "عکس پس‌زمینه (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "dim",
     "label": "تیرگی عکس (۰ تا ۱)",
     "type": "number",
     "default": 0.55,
     "editable": false
    },
    {
     "key": "align",
     "label": "جای متن",
     "type": "select",
     "options": [
      [
       "bottom",
       "پایین"
      ],
      [
       "center",
       "وسط"
      ]
     ],
     "default": "bottom",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری از پروژه"
      ],
      [
       "random",
       "🎲 تصادفی (با بذر قطعی)"
      ],
      [
       "kinetic-hero",
       "تایپ کینتیک سینمایی"
      ],
      [
       "spotlight",
       "نورپردازی متمرکز"
      ],
      [
       "curtain-editorial",
       "پرده سردبیری"
      ],
      [
       "split-contrast",
       "کنتراست دوگانه"
      ],
      [
       "minimal-type",
       "تایپوگرافی مینیمال"
      ],
      [
       "glitch-pop",
       "پرش مدرن"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "پیش‌فرض / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم (کلاسیک)"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "یک سؤال ساده",
    "title": "پول می‌دی یا به *پلیس* زنگ می‌زنی؟",
    "subtitle": "قانونی که پشت همه‌ی باج‌گیری‌ها هست",
    "image": "",
    "layout": "SLIDE"
   },
   "order": 0,
   "version": 1
  },
  "css": "../templates/title_card/template.css"
 },
 {
  "name": "viral_podcast",
  "js": "../templates/viral_podcast/template.js",
  "schema": {
   "name": "viral_podcast",
   "label": "پادکست وایرال یوتیوب — تک‌تصویر ۵ ثانیه‌ای (Viral Podcast Beat)",
   "description": "قالب اختصاصی یوتیوبرهای وایرال: هر اسلاید دقیقاً یک عکس تمام‌صفحه متناسب با تله‌پرامپتر (~۵ ثانیه)، حرکت دوربین پیوسته، بدون هیچ قاب پاورپوینتی، و متن کوتاه انتخابی با فونت‌های وایرال.",
   "aliases": [
    "viral-podcast",
    "youtuber-beat",
    "youtube-viral",
    "پادکست وایرال",
    "ویدیوی وایرال"
   ],
   "category": "پادکست",
   "order": 1,
   "version": 1,
   "fields": [
    {
     "key": "photo",
     "label": "تصویر تمام‌صفحه این صحنه (Single Teleprompter Photo)",
     "type": "image",
     "required": true,
     "editable": true
    },
    {
     "key": "visual_look",
     "label": "سبک جلوه وایرال (Viral Visual Look)",
     "type": "select",
     "options": [
      [
       "pure-cinema",
       "سینمایی تمیز و زنده (Pure Animated Photo)"
      ],
      [
       "warm-essay",
       "گرمای مستند یوتیوب (Warm Essay Grade)"
      ],
      [
       "noir-doc",
       "کنتراست عمیق کارآگاهی (Dark Docu Contrast)"
      ],
      [
       "vibrant-hook",
       "رنگ زنده قلاب وایرال (Crisp Viral Color)"
      ]
     ],
     "default": "pure-cinema",
     "editable": false
    },
    {
     "key": "motion",
     "label": "حرکت پیوسته دوربین (Continuous Camera Motion)",
     "type": "select",
     "options": [
      [
       "zoom-in",
       "زوم نرم به داخل (Slow Zoom In)"
      ],
      [
       "zoom-out",
       "زوم نرم به بیرون (Slow Zoom Out)"
      ],
      [
       "pan-right",
       "لغزش آرام به راست (Pan Right)"
      ],
      [
       "pan-left",
       "لغزش آرام به چپ (Pan Left)"
      ],
      [
       "drift-up",
       "صعود نرم سینمایی (Crane Drift Up)"
      ],
      [
       "push-drift",
       "زوم و لغزش مورب (Diagonal Push)"
      ],
      [
       "static",
       "ثابت (Static)"
      ]
     ],
     "default": "zoom-in",
     "editable": false
    },
    {
     "key": "font_style",
     "label": "فونت یوتیوبرهای وایرال (Viral Font)",
     "type": "select",
     "options": [
      [
       "viral-sans",
       "Montserrat Black (Ali Abdaal / MrBeast)"
      ],
      [
       "cinema-impact",
       "Anton / Bebas Neue (MagnatesMedia / Fern)"
      ],
      [
       "editorial-essay",
       "Jakarta + Instrument Serif (Johnny Harris / Vox)"
      ],
      [
       "documentary-clean",
       "Plus Jakarta Sans (Cleo / Modern Essay)"
      ]
     ],
     "default": "viral-sans",
     "editable": false
    },
    {
     "key": "text",
     "label": "متن کوتاه ۲ تا ۵ کلمه‌ای (خالی = تصویر کاملاً تمیز بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "text_position",
     "label": "موقعیت متن انتخابی",
     "type": "select",
     "options": [
      [
       "lower",
       "پایین سینمایی (Lower Punch)"
      ],
      [
       "center",
       "مرکز تصویر (Center Viral Hook)"
      ],
      [
       "upper-side",
       "بالا کنار دوربین (Upper Focal)"
      ]
     ],
     "default": "lower",
     "editable": false
    },
    {
     "key": "stat_value",
     "label": "عدد آماری شمارشی (اختیاری، مثل 77%)",
     "type": "text",
     "editable": true
    },
    {
     "key": "stat_label",
     "label": "توضیح خیلی کوتاه کنار عدد (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "prompt",
     "label": "پرامپت AI ساخت تصویر بر پایه تله‌پرامپتر (AI Photo Prompt)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "search",
     "label": "کلیدواژه جستجوی عکس استاک (Stock Search Keywords)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "viral_podcast",
    "layout": "SCAM",
    "duration": 5,
    "photo": "/assets/cafe-friends.jpg",
    "visual_look": "warm-essay",
    "motion": "zoom-in",
    "font_style": "viral-sans",
    "text_position": "lower",
    "text": "\"I'm Good, *Thanks.*\"",
    "prompt": "Four friends laughing at a warm sunlit café table while someone holds up a smartphone to record, 35mm documentary still, zero text",
    "search": "friends cafe table laughing smartphone",
    "say": "Picture four friends at a café table when someone lifts a phone to film."
   }
  },
  "css": "../templates/viral_podcast/style.css"
 },
 {
  "name": "photo_beat",
  "js": "../templates/photo_beat/template.js",
  "schema": {
   "name": "photo_beat",
   "label": "تک‌تصویر سینمایی ۵ ثانیه‌ای (1 Photo Beat · بدون شلوغی اسلاید)",
   "description": "یک تصویر تمام‌صفحه سینمایی با حرکت زنده (زوم / پن) و بدون هیچ قاب یا عنصر پاورپوینتی؛ متن کوتاه و خاص با فونت یوتیوبرهای وایرال فقط روی صحنه‌های انتخابی.",
   "aliases": [
    "photo-beat",
    "beat",
    "cinema-beat",
    "تک‌تصویر",
    "شات سینمایی"
   ],
   "category": "پادکست",
   "order": 2,
   "version": 1,
   "fields": [
    {
     "key": "photo",
     "label": "تصویر تمام‌صفحه (Single Photo)",
     "type": "image",
     "required": true,
     "editable": true
    },
    {
     "key": "motion",
     "label": "حرکت سینمایی دوربین (Camera Motion)",
     "type": "select",
     "options": [
      [
       "zoom-in",
       "زوم نرم به داخل (Slow Zoom In)"
      ],
      [
       "zoom-out",
       "زوم نرم به بیرون (Slow Zoom Out)"
      ],
      [
       "pan-right",
       "لغزش آرام به راست (Pan Right)"
      ],
      [
       "pan-left",
       "لغزش آرام به چپ (Pan Left)"
      ],
      [
       "drift-up",
       "حرکت آرام رو به بالا (Crane Drift)"
      ],
      [
       "static",
       "ثابت (Static)"
      ]
     ],
     "default": "zoom-in",
     "editable": false
    },
    {
     "key": "text",
     "label": "متن کوتاه و خاص روی تصویر (خالی = تصویر خالص بدون متن · ۲ تا ۵ کلمه)",
     "type": "text",
     "editable": true
    },
    {
     "key": "font_style",
     "label": "فونت وایرال یوتیوب (Viral YouTuber Font)",
     "type": "select",
     "options": [
      [
       "viral-sans",
       "وایرال بولد (Montserrat Black · مثل Ali Abdaal / MrBeast)"
      ],
      [
       "cinema-impact",
       "کوبنده سینمایی (Anton / Bebas · مثل MagnatesMedia / Fern)"
      ],
      [
       "editorial-essay",
       "ادیتوریال مستند (Jakarta + Instrument Serif · مثل Johnny Harris)"
      ]
     ],
     "default": "viral-sans",
     "editable": false
    },
    {
     "key": "text_position",
     "label": "جایگاه متن کوتاه",
     "type": "select",
     "options": [
      [
       "lower",
       "پایین سینمایی (Lower Cinema)"
      ],
      [
       "center",
       "وسط تصویر (Center Viral Punch)"
      ]
     ],
     "default": "lower",
     "editable": false
    },
    {
     "key": "stat_value",
     "label": "عدد آماری شمارشی (اختیاری، مثلاً 77%)",
     "type": "text",
     "editable": true
    },
    {
     "key": "stat_label",
     "label": "برچسب کوتاه کنار عدد (اختیاری)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "photo_beat",
    "layout": "SCAM",
    "duration": 5,
    "photo": "/assets/cafe-friends.jpg",
    "motion": "zoom-in",
    "font_style": "viral-sans",
    "text_position": "lower",
    "text": "\"I'm Good, *Thanks.*\"",
    "say": "Picture four friends at a café table. Someone lifts a phone to film for social media."
   }
  },
  "css": "../templates/photo_beat/style.css"
 },
 {
  "name": "podcast_topic",
  "js": "../templates/podcast_topic/template.js",
  "schema": {
   "name": "podcast_topic",
   "label": "اسلاید گفتگویی پادکست یوتیوب (Podcast Topic)",
   "description": "قالب استاندارد کانال‌های پادکست انگلیسی یوتیوب با کادر عکس مستند، تیتر تحریریه، نکات شماره‌گذاری‌شده، آمار شمارشی از صفر و نوار صوتی پایین صحنه.",
   "aliases": [
    "podcast-topic",
    "podcast_segment",
    "podcast-segment",
    "topic-card",
    "موضوع پادکست",
    "اسلاید پادکست"
   ],
   "category": "پادکست",
   "order": 4,
   "fields": [
    {
     "key": "podcast_style",
     "label": "چیدمان اسلاید پادکست",
     "type": "select",
     "options": [
      [
       "split-frame",
       "نمای دو ستونه استودیو (Split Frame)"
      ],
      [
       "backdrop-quote",
       "نقل‌قول و ایده محوری با پس‌زمینه (Backdrop Quote)"
      ],
      [
       "chapter-beat",
       "شروع فصل / بخش پادکست (Chapter Beat)"
      ]
     ],
     "default": "split-frame",
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "episode",
     "label": "شماره اپیزود / برچسب کناری (Episode)",
     "type": "text",
     "editable": true
    },
    {
     "key": "prefix",
     "label": "پیشوند شماره بخش (در حالت Chapter Beat)",
     "type": "text",
     "editable": true
    },
    {
     "key": "number",
     "label": "شماره بخش (در حالت Chapter Beat)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر اصلی موضوع (Title)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "subtitle",
     "label": "زیرتیتر توضیحی (Subtitle)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "quote",
     "label": "جمله یا نقل‌قول کلیدی (اختیاری)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "points",
     "label": "نکات گفتگو (هر خط یک مورد)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "stat_value",
     "label": "عدد شاخص (شمارش از صفر، اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "stat_label",
     "label": "توضیح عدد شاخص (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "تصویر صحنه ۱ (Image / Scene 01)",
     "type": "image",
     "editable": true
    },
    {
     "key": "image_caption",
     "label": "توضیح صحنه ۱ (Caption 01)",
     "type": "text",
     "editable": true
    },
    {
     "key": "secondary_photo",
     "label": "تصویر صحنه ۲ (Scene 02 Photo)",
     "type": "image",
     "editable": true
    },
    {
     "key": "caption2",
     "label": "توضیح صحنه ۲ (Caption 02)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo3",
     "label": "تصویر صحنه ۳ (Scene 03 Photo)",
     "type": "image",
     "editable": true
    },
    {
     "key": "caption3",
     "label": "توضیح صحنه ۳ (Caption 03)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo4",
     "label": "تصویر صحنه ۴ (Scene 04 Photo)",
     "type": "image",
     "editable": true
    },
    {
     "key": "caption4",
     "label": "توضیح صحنه ۴ (Caption 04)",
     "type": "text",
     "editable": true
    },
    {
     "key": "show",
     "label": "نام پادکست (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "host",
     "label": "نام میزبان (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "source",
     "label": "منبع / رفرنس (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "text_motion",
     "label": "انیمیشن متن تیتر",
     "type": "select",
     "options": [
      [
       "auto",
       "پیش‌فرض هوشمند"
      ],
      [
       "editorial-blur",
       "ظهور فوکوس نرم (Editorial Blur)"
      ],
      [
       "rise-mask",
       "بالا آمدن ماسک‌شده (Rise Mask)"
      ],
      [
       "glide-rtl",
       "ورود لغزشی نرم (Glide)"
      ],
      [
       "pop-clean",
       "تأکید تمیز (Pop Clean)"
      ],
      [
       "typewriter",
       "تایپ زنده (Typewriter)"
      ]
     ],
     "default": "auto",
     "editable": false
    }
   ],
   "example": {
    "template": "podcast_topic",
    "podcast_style": "split-frame",
    "eyebrow": "EPISODE 01 · TOPIC BREAKDOWN",
    "episode": "EP 01",
    "title": "Two Sides of a *Quiet No*",
    "subtitle": "Askers undercount how awkward refusing feels — decliners brace for fallout that rarely arrives.",
    "stat_value": "77%",
    "stat_label": "Said yes to an unwanted invite just to avoid refusing",
    "points": "Flynn & Lake (2008): Askers underestimate refusal pressure\nGivi & Kirk (2024): 5 studies across 2,000+ participants\nInviters think about intentions, not just the bare word no",
    "image": "/assets/couple-dinner.jpg",
    "image_caption": "Everyday dinner invitations — expected hurt vs. actual reaction",
    "show": "Asho History",
    "host": "Dariush Khosrowan",
    "layout": "SCAM",
    "duration": 20
   },
   "version": 1
  }
 },
 {
  "name": "chapter_overview",
  "js": "../templates/chapter_overview/template.js",
  "schema": {
   "name": "chapter_overview",
   "label": "Chapter overview / table of contents (active-chapter highlight)",
   "aliases": [
    "toc",
    "table_of_contents",
    "chapters_overview",
    "فهرست_فصل‌ها"
   ],
   "category": "structure",
   "order": 5,
   "version": 2,
   "description": "فهرست فصل‌ها با هایلایت فصل فعال · Table of contents: rows land on the words that name them (overview), a highlight bar travels to the current chapter with ✓ on finished ones (active), or every row ticks (complete). Side photo card cross-fades to the active chapter's image.",
   "fields": [
    {
     "key": "mode",
     "label": "mode",
     "type": "select",
     "options": [
      [
       "overview",
       "overview"
      ],
      [
       "active",
       "active"
      ],
      [
       "complete",
       "complete"
      ]
     ],
     "default": "overview"
    },
    {
     "key": "current",
     "label": "current chapter (1-based)",
     "type": "number",
     "min": 0,
     "max": 8
    },
    {
     "key": "chapters",
     "label": "chapters [{title, short, image}] (default: the deck's chapters)",
     "type": "list",
     "max_items": 8
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true,
     "max_len": 40
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "side photo (when chapters have no image)",
     "type": "image",
     "editable": true
    },
    {
     "key": "reveal_words",
     "label": "words of say that reveal each row",
     "type": "list"
    },
    {
     "key": "current_at",
     "label": "word of say that moves the highlight",
     "type": "text"
    }
   ],
   "example": {
    "template": "chapter_overview",
    "say": "در این ویدیو چهار فصل داریم. الان می‌رویم سراغ فصل دوم: مغز شما.",
    "mode": "active",
    "current": 2,
    "current_at": "فصل",
    "title": "نقشهٔ *راه* این ویدیو",
    "chapters": [
     {
      "title": "قلاب: چرا حرف «نه» سخت است",
      "short": "یک صحنه در کافه",
      "image": "../assets/cafe-friends.jpg"
     },
     {
      "title": "ترس در ذهن خودت",
      "short": "پژوهش فلین و لیک",
      "image": "../assets/psychology-lab.jpg"
     },
     {
      "title": "قضاوت خاموش دیگران",
      "short": "نظریهٔ گافمن",
      "image": "../assets/theater-stage.jpg"
     },
     {
      "title": "فشار گروه",
      "short": "آزمایش اَش",
      "image": "../assets/asch-conformity.jpg"
     }
    ]
   }
  }
 },
 {
  "name": "chapter_title",
  "js": "../templates/chapter_title/template.js",
  "schema": {
   "name": "chapter_title",
   "label": "Chapter title card (letterbox, giant numeral, masked words, progress)",
   "aliases": [
    "chapter-title",
    "chapter_opener",
    "عنوان_فصل"
   ],
   "category": "structure",
   "order": 6,
   "version": 2,
   "description": "کارت شروع فصل · Chapter opener: letterbox bars, a giant outlined numeral, the kicker wipes in, the title rises word by word out of a mask, the subtitle settles and a segmented progress bar shows chapter n of N.",
   "fields": [
    {
     "key": "number",
     "label": "chapter number",
     "type": "number",
     "required": true,
     "min": 1,
     "max": 20
    },
    {
     "key": "title",
     "label": "chapter title",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 48
    },
    {
     "key": "kicker",
     "label": "kicker (default: فصل / Chapter)",
     "type": "text",
     "editable": true
    },
    {
     "key": "subtitle",
     "label": "subtitle",
     "type": "textarea",
     "editable": true,
     "max_len": 90
    },
    {
     "key": "image",
     "label": "background photo",
     "type": "image",
     "editable": true
    },
    {
     "key": "total",
     "label": "number of chapters (default: deck)",
     "type": "number",
     "min": 1,
     "max": 20
    }
   ],
   "example": {
    "template": "chapter_title",
    "say": "فصل دوم. ترسی که قبل از هر «نه» در ذهن خودمان می‌سازیم.",
    "number": 2,
    "total": 5,
    "title": "ترسی که در *ذهن خودت* است",
    "subtitle": "قبل از اینکه کسی واکنش نشان بدهد، تو آن را حس کرده‌ای.",
    "image": "../assets/rainy-window-cafe.jpg"
   }
  }
 },
 {
  "name": "chapter_progress",
  "js": "../templates/chapter_progress/template.js",
  "schema": {
   "name": "chapter_progress",
   "label": "Chapter progress bar ('you are here')",
   "aliases": [
    "progress",
    "you_are_here",
    "progress_bar",
    "پیشرفت"
   ],
   "category": "structure",
   "order": 7,
   "version": 2,
   "description": "نوار پیشرفت فصل‌ها · A 2–4 s pattern interrupt: finished chapters fill, the playhead travels into the current chapter with a 'you are here' chip, the percentage counts up and the next chapter's name glows (open loop).",
   "fields": [
    {
     "key": "current",
     "label": "current chapter (1-based)",
     "type": "number",
     "required": true,
     "min": 1,
     "max": 8
    },
    {
     "key": "chapters",
     "label": "chapters (default: the deck's chapters)",
     "type": "list",
     "max_items": 8
    },
    {
     "key": "progress",
     "label": "progress % (default: middle of the current chapter)",
     "type": "number",
     "min": 0,
     "max": 100
    },
    {
     "key": "title",
     "label": "title (default: current chapter title)",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "label",
     "label": "label (default: بخش n از N / Part n of N)",
     "type": "text"
    },
    {
     "key": "image",
     "label": "blurred background photo",
     "type": "image"
    }
   ],
   "example": {
    "template": "chapter_progress",
    "say": "تا اینجا نصف راه را آمده‌ایم. اما بخش بعدی همان جایی است که همه چیز عوض می‌شود.",
    "current": 3,
    "chapters": [
     {
      "title": "قلاب",
      "short": "قلاب"
     },
     {
      "title": "ترس در ذهن",
      "short": "ترس"
     },
     {
      "title": "قضاوت خاموش",
      "short": "قضاوت"
     },
     {
      "title": "فشار گروه",
      "short": "گروه"
     },
     {
      "title": "راه‌حل",
      "short": "راه‌حل"
     }
    ],
    "image": "../assets/theater-stage.jpg"
   }
  }
 },
 {
  "name": "but_wait",
  "js": "../templates/but_wait/template.js",
  "schema": {
   "name": "but_wait",
   "label": "But wait… (freeze, glitch, slam, twist question)",
   "aliases": [
    "but-wait",
    "cliffhanger",
    "pattern_interrupt",
    "صبر_کن"
   ],
   "category": "retention",
   "order": 8,
   "version": 2,
   "description": "«صبر کن…» قطع الگو · The picture freezes and drains of colour, an RGB glitch tears through it, the screen jolts, a huge «صبر کن…» slams in with a record-scratch, then the twist question lands under it — the open loop. Use 1–3 per video.",
   "fields": [
    {
     "key": "sub",
     "label": "the twist / question",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 90
    },
    {
     "key": "text",
     "label": "slam text (default: صبر کن… / BUT WAIT…)",
     "type": "text",
     "editable": true,
     "max_len": 18
    },
    {
     "key": "image",
     "label": "frozen frame (reuse the previous beat's photo)",
     "type": "image"
    },
    {
     "key": "at",
     "label": "word of say for the slam",
     "type": "text"
    },
    {
     "key": "style",
     "label": "style",
     "type": "select",
     "options": [
      [
       "glitch",
       "glitch"
      ],
      [
       "scratch",
       "record scratch"
      ]
     ],
     "default": "glitch"
    }
   ],
   "example": {
    "template": "but_wait",
    "say": "اما صبر کن. اگر این‌قدر ساده است، چرا بعضی جمع‌ها هنوز یخ می‌زنند؟",
    "text": "صبر کن…",
    "sub": "پس چرا بعضی جمع‌ها هنوز *یخ می‌زنند*؟",
    "at": "صبر",
    "image": "../assets/cafe-friends.jpg"
   }
  }
 },
 {
  "name": "big_number",
  "js": "../templates/big_number/template.js",
  "schema": {
   "name": "big_number",
   "label": "عدد بزرگ",
   "description": "یک عدد خیلی بزرگ که از صفر می‌شمارد (مثل ۸۰٪) با یک جمله زیرش؛ اختیاری با عکس کنارش.",
   "aliases": [
    "big-number",
    "counter",
    "عدد"
   ],
   "category": "عدد",
   "fields": [
    {
     "key": "number",
     "label": "عدد",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "prefix",
     "label": "قبل از عدد (مثل + یا حدود)",
     "type": "text",
     "editable": false
    },
    {
     "key": "suffix",
     "label": "بعد از عدد (مثل ٪ یا نفر)",
     "type": "text",
     "editable": false
    },
    {
     "key": "from",
     "label": "شروع شمارش از",
     "type": "number",
     "default": 0,
     "editable": false
    },
    {
     "key": "color",
     "label": "رنگ عدد",
     "type": "select",
     "options": [
      [
       "accent",
       "زرد (مثبت/کلیدی)"
      ],
      [
       "danger",
       "قرمز (بد)"
      ],
      [
       "text",
       "سفید"
      ]
     ],
     "default": "accent",
     "editable": false
    },
    {
     "key": "eyebrow",
     "label": "تیتر کوچک بالای عدد",
     "type": "text",
     "editable": true
    },
    {
     "key": "caption",
     "label": "جمله‌ی زیر عدد",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "detail",
     "label": "توضیح کوچک",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "عکس کنار (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "motion",
     "label": "حرکت عکس",
     "type": "select",
     "options": [
      [
       "breathe",
       "نفس‌کشیدن"
      ],
      [
       "zoom-out",
       "زوم به بیرون"
      ],
      [
       "pan-left",
       "حرکت به چپ"
      ],
      [
       "pan-right",
       "حرکت به راست"
      ],
      [
       "none",
       "ثابت"
      ]
     ],
     "default": "breathe",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری از پروژه"
      ],
      [
       "random",
       "🎲 تصادفی (با بذر قطعی)"
      ],
      [
       "slam-count",
       "شمارش کوبنده"
      ],
      [
       "halo-pulse",
       "هالهٔ نور و شمارش"
      ],
      [
       "bar-meter",
       "نوار سنجش پویا"
      ],
      [
       "dual-split",
       "چیدمان دوتایی"
      ],
      [
       "kinetic-stat",
       "آمار کینتیک"
      ],
      [
       "minimal-count",
       "شمارش تمیز"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "پیش‌فرض / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم (کلاسیک)"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "number": "80",
    "suffix": "٪",
    "color": "danger",
    "caption": "شرکت‌هایی که باج دادند، دوباره هدف حمله قرار گرفتند",
    "detail": "نظرسنجی از نزدیک به ۱٬۵۰۰ مدیر امنیت",
    "source": "Cybereason, 2022",
    "layout": "SCAM"
   },
   "order": 10,
   "version": 1
  },
  "css": "../templates/big_number/template.css"
 },
 {
  "name": "kinetic_words",
  "js": "../templates/kinetic_words/template.js",
  "schema": {
   "name": "kinetic_words",
   "label": "Kinetic words (word-by-word on the narration, emphasis pops)",
   "aliases": [
    "kinetic_typography",
    "word_by_word",
    "captions_big",
    "تایپوگرافی_متحرک"
   ],
   "category": "text",
   "order": 10,
   "version": 2,
   "description": "تایپوگرافی متحرک کلمه‌به‌کلمه · Each word lands when it is spoken; *emphasis* words land bigger in the accent with a sweeping highlight box and a micro shake; new lines push earlier ones up and dim them (stack) or replace them (replace).",
   "fields": [
    {
     "key": "text",
     "label": "the line(s) — split lines with ' / '; mark emphasis with *stars*",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 120
    },
    {
     "key": "image",
     "label": "background photo",
     "type": "image"
    },
    {
     "key": "style",
     "label": "style",
     "type": "select",
     "options": [
      [
       "stack",
       "stack (dim earlier lines)"
      ],
      [
       "replace",
       "replace line by line"
      ]
     ],
     "default": "stack"
    },
    {
     "key": "size",
     "label": "font size px (60–170)",
     "type": "number",
     "min": 60,
     "max": 170
    },
    {
     "key": "color",
     "label": "text color",
     "type": "select",
     "options": [
      [
       "text",
       "white"
      ],
      [
       "accent",
       "accent"
      ]
     ]
    }
   ],
   "example": {
    "template": "kinetic_words",
    "say": "نه توضیح دادی، نه عذرخواهی کردی، نه عصبانی شدی. فقط یک نه آرام.",
    "text": "نه توضیح، نه عذرخواهی / فقط یک *«نه»* آرام",
    "image": "../assets/calm-coffee.jpg"
   }
  }
 },
 {
  "name": "annotate_text",
  "js": "../templates/annotate_text/template.js",
  "schema": {
   "name": "annotate_text",
   "label": "Annotated text (hand-drawn circle, highlight, underline, strike, arrow + note)",
   "aliases": [
    "annotate",
    "markup_text",
    "circle_highlight",
    "حاشیه_نویسی"
   ],
   "category": "text",
   "order": 12,
   "version": 2,
   "description": "حاشیه‌نویسی دستی روی متن · The editor marks up the sentence as it is spoken: circle, marker highlight, underline, strike-through, box, or an arrow with a hand-written note, each drawing on its `at` word (seeded wobble, deterministic).",
   "fields": [
    {
     "key": "text",
     "label": "the sentence / quote",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 180
    },
    {
     "key": "marks",
     "label": "marks [{phrase, kind: circle|highlight|underline|strike|box|arrow, at, note}]",
     "type": "list",
     "required": true,
     "max_items": 6
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text"
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "max_len": 60
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image"
    },
    {
     "key": "paper",
     "label": "paper",
     "type": "select",
     "options": [
      [
       "dark",
       "dark"
      ],
      [
       "light",
       "light paper"
      ]
     ],
     "default": "dark"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text"
    }
   ],
   "example": {
    "template": "annotate_text",
    "say": "به این جمله دقت کن: سی و شش درصد پاسخ‌ها اشتباه بود، نه سی و شش درصد آدم‌ها. این تفاوت مهم است.",
    "eyebrow": "دقیق بخوان",
    "text": "در آزمایش اَش، ۳۶٫۸٪ از پاسخ‌ها اشتباه بود — نه ۳۶٫۸٪ از آدم‌ها.",
    "marks": [
     {
      "phrase": "۳۶٫۸٪ از پاسخ‌ها",
      "kind": "circle",
      "at": "پاسخ‌ها"
     },
     {
      "phrase": "۳۶٫۸٪ از آدم‌ها",
      "kind": "strike",
      "at": "آدم‌ها"
     },
     {
      "phrase": "اشتباه بود",
      "kind": "highlight",
      "at": "اشتباه"
     },
     {
      "phrase": "آزمایش اَش",
      "kind": "arrow",
      "at": "تفاوت",
      "note": "۱۹۵۱"
     }
    ],
    "source": "Asch (1956)"
   }
  }
 },
 {
  "name": "guest_intro",
  "js": "../templates/guest_intro/template.js",
  "schema": {
   "name": "guest_intro",
   "label": "معرفی مهمان / میزبان پادکست",
   "description": "کارت معرفی مهمان یا میزبان پادکست با تصویر قاب‌دار، سمت/نقش، توضیح کوتاه و شبکه اجتماعی.",
   "aliases": [
    "guest-intro",
    "guest",
    "معرفی مهمان",
    "مهمان"
   ],
   "category": "پادکست",
   "fields": [
    {
     "key": "badge",
     "label": "نشان نقش (مثل: مهمان ویژه / میزبان)",
     "type": "text",
     "editable": false
    },
    {
     "key": "title",
     "label": "نام و نام خانوادگی",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "subtitle",
     "label": "عنوان شغلی یا تخصص",
     "type": "text",
     "editable": true
    },
    {
     "key": "text",
     "label": "معرفی کوتاه یا نکتهٔ کلیدی",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "handle",
     "label": "آیدی شبکه‌ها (مثل @dariush)",
     "type": "text",
     "editable": false
    },
    {
     "key": "image",
     "label": "تصویر مهمان",
     "type": "image",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "editorial-split",
       "قاب دو تکه سردبیری"
      ],
      [
       "card-float",
       "کارت شناور"
      ],
      [
       "spotlight",
       "نورپردازی متمرکز"
      ]
     ],
     "default": "auto",
     "editable": false
    }
   ],
   "example": {
    "badge": "مهمان ویژهٔ قسمت ۱۲",
    "title": "دکتر سارا *رادمنش*",
    "subtitle": "پژوهشگر علوم اعصاب و تصمیم‌گیری",
    "text": "بررسی علمی این‌که چرا پاداش‌های نامطمئن مغز ما را درگیرتر نگه می‌دارند.",
    "handle": "@sarah.radmanesh",
    "layout": "SCAM"
   },
   "order": 15,
   "version": 1
  }
 },
 {
  "name": "parallax_photo",
  "js": "../templates/parallax_photo/template.js",
  "schema": {
   "name": "parallax_photo",
   "label": "Parallax photo (2.5D Ken Burns with depth planes)",
   "aliases": [
    "parallax",
    "ken_burns",
    "photo_2_5d",
    "عکس_پارالاکس"
   ],
   "category": "photo",
   "order": 15,
   "version": 2,
   "description": "عکس با عمق ۲٫۵ بعدی · Ken Burns with real depth: the far plane (blurred photo), the subject plane (a cut-out PNG or a feathered crop around `focus`) and a near plane of dust move at different speeds; the title sits between them.",
   "fields": [
    {
     "key": "image",
     "label": "photo",
     "type": "image",
     "required": true
    },
    {
     "key": "fg_image",
     "label": "subject cut-out PNG (optional)",
     "type": "image"
    },
    {
     "key": "focus",
     "label": "subject centre {x, y} in % of the photo",
     "type": "text"
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "subtitle",
     "label": "subtitle",
     "type": "textarea",
     "editable": true,
     "max_len": 100
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text"
    },
    {
     "key": "move",
     "label": "camera move",
     "type": "select",
     "options": [
      [
       "push",
       "push in"
      ],
      [
       "pull",
       "pull back"
      ],
      [
       "pan",
       "pan"
      ],
      [
       "rise",
       "rise"
      ]
     ],
     "default": "push"
    },
    {
     "key": "depth",
     "label": "depth strength 0–1",
     "type": "number",
     "min": 0,
     "max": 1,
     "default": 0.6
    },
    {
     "key": "text_position",
     "label": "text position",
     "type": "select",
     "options": [
      [
       "lower",
       "lower"
      ],
      [
       "upper",
       "upper"
      ]
     ],
     "default": "lower"
    }
   ],
   "example": {
    "template": "parallax_photo",
    "say": "شب بود. تنها روی نیمکت پارک نشسته بود و به حرفی فکر می‌کرد که نزده بود.",
    "image": "../assets/solitary-park-bench.jpg",
    "focus": {
     "x": 50,
     "y": 55
    },
    "eyebrow": "شبِ همان روز",
    "title": "حرفی که *نزد*",
    "move": "push"
   }
  }
 },
 {
  "name": "podcast_question",
  "js": "../templates/podcast_question/template.js",
  "schema": {
   "name": "podcast_question",
   "label": "کارت سؤال / موضوع داغ پادکست",
   "description": "نمایش پرسش مخاطب، موضوع بحث یا چالش اصلی اپیزود با هایلایت وکتور و نکات پاسخ.",
   "aliases": [
    "podcast-question",
    "qa",
    "سؤال مخاطب",
    "پرسش"
   ],
   "category": "پادکست",
   "fields": [
    {
     "key": "badge",
     "label": "برچسب بالا (مثل: سؤال مخاطب / موضوع داغ)",
     "type": "text",
     "editable": false
    },
    {
     "key": "author",
     "label": "نام پرسش‌گر (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "متن پرسش (*زرد* ، ==هایلایت==)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "items",
     "label": "نکته‌های پاسخ (هر خط یکی، اختیاری)",
     "type": "list",
     "editable": true
    },
    {
     "key": "image",
     "label": "تصویر مکمّل (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "image_caption",
     "label": "توضیح تصویر (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "kinetic-words",
       "کلمه‌به‌کلمه زنده"
      ],
      [
       "spotlight",
       "نورپردازی متمرکز"
      ],
      [
       "glitch-pop",
       "پرش مدرن"
      ]
     ],
     "default": "auto",
     "editable": false
    }
   ],
   "example": {
    "badge": "پرسش کلیدی اپیزود",
    "author": "ارسالی از شنوندگان پادکست",
    "title": "چرا با وجود ==هوشمندتر شدن==، هنوز در دام باج‌گیری عاطفی می‌افتیم؟",
    "items": [
     "واکنش فوری مغز به تهدید کوتاه‌مدت",
     "خطای هزینهٔ غرق‌شده در روابط کاری"
    ],
    "layout": "SCAM"
   },
   "order": 16,
   "version": 1
  }
 },
 {
  "name": "split_screen",
  "js": "../templates/split_screen/template.js",
  "schema": {
   "name": "split_screen",
   "label": "Split screen (2–4 photo panels, sequential wipes)",
   "aliases": [
    "split-screen",
    "panels",
    "meanwhile",
    "صفحه_دوتایی"
   ],
   "category": "photo",
   "order": 16,
   "version": 2,
   "description": "صفحهٔ چندتکه · 2–4 photo panels wipe in one by one in reading order (on their words), each with its own Ken Burns; accent dividers draw between them; labels on a bottom gradient; `focus` dims all but one panel.",
   "fields": [
    {
     "key": "panels",
     "label": "panels [{image, label, sub, at}]",
     "type": "list",
     "required": true,
     "max_items": 4
    },
    {
     "key": "title",
     "label": "title chip",
     "type": "text",
     "max_len": 40
    },
    {
     "key": "focus",
     "label": "panel to keep bright at the end (1-based)",
     "type": "number",
     "min": 0,
     "max": 4
    }
   ],
   "example": {
    "template": "split_screen",
    "say": "در خانه، در محل کار، و در جمع دوستان؛ همان مکث آشنا تکرار می‌شود.",
    "title": "همان مکث، سه جای مختلف",
    "panels": [
     {
      "image": "../assets/couple-dinner.jpg",
      "label": "در خانه",
      "at": "خانه"
     },
     {
      "image": "../assets/office-desk-boundary.jpg",
      "label": "سر کار",
      "at": "کار"
     },
     {
      "image": "../assets/cafe-friends.jpg",
      "label": "با دوستان",
      "sub": "سخت‌ترین «نه»",
      "at": "دوستان"
     }
    ],
    "focus": 3
   }
  }
 },
 {
  "name": "podcast_end",
  "js": "../templates/podcast_end/template.js",
  "schema": {
   "name": "podcast_end",
   "label": "صفحهٔ پایان پادکست و سابسکرایب",
   "description": "کارت پایانی یوتیوب با جایگاه دو ویدیوی پیشنهادی، دکمهٔ انیمیشنی سابسکرایب و آیدی کانال.",
   "aliases": [
    "podcast-end",
    "outro",
    "پایان پادکست",
    "پایان"
   ],
   "category": "پادکست",
   "fields": [
    {
     "key": "eyebrow",
     "label": "تیتر کوچک بالا",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "جملهٔ خداحافظی / دعوت",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "subtitle",
     "label": "لینک یا آیدی کانال",
     "type": "text",
     "editable": true
    },
    {
     "key": "cta",
     "label": "متن دکمهٔ سابسکرایب",
     "type": "text",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "spotlight",
       "نورپردازی متمرکز"
      ],
      [
       "kinetic-hero",
       "تایپ کینتیک سینمایی"
      ]
     ],
     "default": "auto",
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "ممنون که تا اینجا همراه بودید",
    "title": "اگر این بحث برایتان مفید بود، *سابسکرایب* یادتان نرود",
    "subtitle": "اپیزود بعدی هر پنج‌شنبه ساعت ۲۰ منتشر می‌شود",
    "cta": "عضویت در کانال + زنگوله 🔔",
    "layout": "SLIDE"
   },
   "order": 17,
   "version": 1
  }
 },
 {
  "name": "image_text",
  "js": "../templates/image_text/template.js",
  "schema": {
   "name": "image_text",
   "label": "عکس + متن",
   "description": "یک عکس در قاب گرد (آرام نفس می‌کشد) و کنارش تیتر کوچک، عنوان، متن و چند نکته.",
   "aliases": [
    "image-text",
    "تصویر"
   ],
   "category": "تصویر",
   "fields": [
    {
     "key": "image",
     "label": "عکس",
     "type": "image",
     "required": true,
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "تیتر کوچک (زرد)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "text",
     "label": "متن",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "points",
     "label": "نکته‌ها / کارت‌ها (هر خط یکی)",
     "type": "list",
     "editable": true
    },
    {
     "key": "motion",
     "label": "حرکت عکس",
     "type": "select",
     "options": [
      [
       "breathe",
       "نفس‌کشیدن"
      ],
      [
       "zoom-out",
       "زوم به بیرون"
      ],
      [
       "pan-left",
       "حرکت به چپ"
      ],
      [
       "pan-right",
       "حرکت به راست"
      ],
      [
       "none",
       "ثابت"
      ]
     ],
     "default": "breathe",
     "editable": false
    },
    {
     "key": "fit",
     "label": "جای‌گیری عکس",
     "type": "select",
     "options": [
      [
       "cover",
       "پر کردن قاب"
      ],
      [
       "contain",
       "کامل دیده شود"
      ]
     ],
     "default": "cover",
     "editable": false
    },
    {
     "key": "shape",
     "label": "شکل قاب",
     "type": "select",
     "options": [
      [
       "portrait",
       "عمودی"
      ],
      [
       "landscape",
       "افقی (بالا)"
      ]
     ],
     "default": "portrait",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری از پروژه"
      ],
      [
       "random",
       "🎲 تصادفی (با بذر قطعی)"
      ],
      [
       "editorial-split",
       "قاب دو تکه سردبیری"
      ],
      [
       "kenburns-drift",
       "حرکت سینمایی تصویر"
      ],
      [
       "card-float",
       "کارت شناور"
      ],
      [
       "frame-mask",
       "پردهٔ ماسک تصویر"
      ],
      [
       "accent-bar",
       "خط تأکید پویا"
      ],
      [
       "cinema-wide",
       "کادر عریض سینمایی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "پیش‌فرض / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم (کلاسیک)"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "image": "",
    "eyebrow": "بی. اف. اسکینر، ۱۹۵۷",
    "title": "پاداشِ گاه‌به‌گاه",
    "text": "سرسخت‌ترین رفتار وقتی ساخته می‌شه که *فقط گاهی* جواب بگیره",
    "source": "Ferster & Skinner, 1957",
    "layout": "SCAM"
   },
   "order": 20,
   "version": 1
  },
  "css": "../templates/image_text/template.css"
 },
 {
  "name": "stat_counter",
  "js": "../templates/stat_counter/template.js",
  "schema": {
   "name": "stat_counter",
   "label": "Stat counter (odometer digits, punch + glow, optional comparison bars)",
   "aliases": [
    "odometer",
    "stat-counter",
    "big_stat",
    "شمارنده"
   ],
   "category": "number",
   "order": 21,
   "version": 2,
   "description": "شمارندهٔ آمار · The big number rolls in like an odometer (each digit a spinning reel), punches and glows on landing; label + context settle; optional two-bar comparison grows to scale.",
   "fields": [
    {
     "key": "value",
     "label": "the number",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "label",
     "label": "what it counts (one line)",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 70
    },
    {
     "key": "prefix",
     "label": "prefix ($, +, ≈)",
     "type": "text"
    },
    {
     "key": "suffix",
     "label": "suffix (%, ×, M)",
     "type": "text"
    },
    {
     "key": "decimals",
     "label": "decimals",
     "type": "number",
     "min": 0,
     "max": 3
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true
    },
    {
     "key": "context",
     "label": "context line",
     "type": "textarea",
     "editable": true,
     "max_len": 110
    },
    {
     "key": "compare_value",
     "label": "comparison value",
     "type": "text"
    },
    {
     "key": "compare_label",
     "label": "comparison label",
     "type": "text"
    },
    {
     "key": "value_label",
     "label": "label of the main bar",
     "type": "text"
    },
    {
     "key": "color",
     "label": "color",
     "type": "select",
     "options": [
      [
       "accent",
       "accent"
      ],
      [
       "danger",
       "danger"
      ],
      [
       "good",
       "good"
      ]
     ],
     "default": "accent"
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image"
    },
    {
     "key": "count_at",
     "label": "word of say that starts the count",
     "type": "text"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text"
    }
   ],
   "example": {
    "template": "stat_counter",
    "say": "مردم فکر می‌کردند باید از هفت نفر بپرسند. در واقع فقط دو و سه دهم نفر کافی بود.",
    "eyebrow": "حدس در برابر واقعیت",
    "value": "2.3",
    "label": "نفر کافی بود تا یک «بله» بگیرند",
    "context": "شرکت‌کنندگان حدس زده بودند باید از *۷٫۲* نفر بپرسند.",
    "compare_value": "7.2",
    "value_label": "واقعیت",
    "compare_label": "حدس مردم",
    "count_at": "واقع",
    "source": "Flynn & Lake (2008), JPSP"
   }
  }
 },
 {
  "name": "article_zoom",
  "js": "../templates/article_zoom/template.js",
  "schema": {
   "name": "article_zoom",
   "label": "مقاله و زوم روی متن",
   "description": "نمایش برگهٔ مقاله، پژوهش یا تصویر سند و زوم سینمایی روی جملهٔ کلیدی همراه با هایلایت ماژیکی (سبک یوتیوبرهای مستند).",
   "aliases": [
    "article-zoom",
    "article",
    "مقاله",
    "زوم مقاله"
   ],
   "category": "مستند و پادکست",
   "order": 25,
   "version": 1,
   "fields": [
    {
     "key": "eyebrow",
     "label": "تیتر کوچک بالای صحنه (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر توضیحی کنار یا بالای مقاله (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "publication",
     "label": "نام نشریه یا منبع مقاله (مثل Nature یا روزنامه شرق)",
     "type": "text",
     "editable": false
    },
    {
     "key": "article_title",
     "label": "تیتر اصلی مقاله / پژوهش",
     "type": "text",
     "editable": true
    },
    {
     "key": "author",
     "label": "نویسنده و تاریخ انتشار",
     "type": "text",
     "editable": false
    },
    {
     "key": "article_body",
     "label": "متن زمینهٔ مقاله (پاراگراف‌ها با Enter جدا شوند؛ برای هایلایت بین ==...== بگذارید)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "focus_text",
     "label": "جملهٔ کانونی که دوربین روی آن زوم و هایلایت می‌کند",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "image",
     "label": "تصویر مقاله یا پس‌زمینهٔ سند (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "zoom_mode",
     "label": "حالت نمایش",
     "type": "select",
     "options": [
      [
       "auto",
       "خودکار (متن مقاله + پس‌زمینه محو)"
      ],
      [
       "article",
       "برگهٔ مقاله و زوم روی جمله"
      ],
      [
       "image",
       "زوم مستقیم روی تصویر مقاله / سند"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "paper_theme",
     "label": "جنس و رنگ برگهٔ مقاله",
     "type": "select",
     "options": [
      [
       "warm-paper",
       "کاغذ کرم پژوهشی (کلاسیک)"
      ],
      [
       "newsprint",
       "برش روزنامهٔ آرشیوی"
      ],
      [
       "editorial-dark",
       "کارت شیشه‌ای تیره (مدرن)"
      ]
     ],
     "default": "warm-paper",
     "editable": false
    },
    {
     "key": "zoom_scale",
     "label": "میزان بزرگنمایی زوم (مثلاً 1.38)",
     "type": "number",
     "default": 1.38,
     "editable": false
    },
    {
     "key": "zoom_x",
     "label": "موقعیت افقی زوم روی تصویر (۰ تا ۱۰۰٪)",
     "type": "number",
     "default": 50,
     "editable": false
    },
    {
     "key": "zoom_y",
     "label": "موقعیت عمودی زوم روی تصویر (۰ تا ۱۰۰٪)",
     "type": "number",
     "default": 48,
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن زوم",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری / خودکار"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "cinematic-push",
       "زوم سینمایی روی جمله"
      ],
      [
       "tilt-glide",
       "نمای سه‌بعدی مورب و زوم"
      ],
      [
       "marker-sweep",
       "ماژیک هایلایت زنده + زوم نزدیک"
      ],
      [
       "split-paper",
       "برگهٔ مقاله + متن کناری"
      ]
     ],
     "default": "auto",
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "بررسی پژوهش علمی",
    "publication": "Journal of Behavioral Economics · 2024",
    "article_title": "چرا پاداش‌های نامطمئن بیش از پاداش ثابت رفتار ما را شرطی می‌کنند؟",
    "author": "تیم پژوهشی دانشگاه زوریخ · صفحهٔ ۱۴",
    "article_body": "در آزمایش‌های متعدد طی دو دههٔ گذشته مشخص شد که وقتی سیستم تشویق کاملاً قابل پیش‌بینی است، مغز به سرعت به آن عادت می‌کند.\nاما به محض اینکه فاصلهٔ زمانی پاداش تغییر می‌کند، سطح دوپامین پیش‌بینی‌کننده جهش چشمگیری دارد.",
    "focus_text": "پاداشِ گاه‌به‌گاه و غیرقابل‌پیش‌بینی تا ۳ برابر ماندگاری رفتار را افزایش می‌دهد.",
    "image": "/assets/archive-newspaper.jpg",
    "paper_theme": "warm-paper",
    "zoom_scale": 1.36,
    "layout": "SCAM",
    "say": "اگر به متن این مقاله دقت کنید، نویسنده‌ها به یک نکتهٔ کلیدی اشاره می‌کنند: پاداشِ گاه‌به‌گاه تا سه برابر ماندگاری رفتار را بالا می‌برد."
   }
  }
 },
 {
  "name": "data_reveal",
  "js": "../templates/data_reveal/template.js",
  "schema": {
   "name": "data_reveal",
   "label": "Data reveal (bar or line chart, counting values, callout)",
   "aliases": [
    "chart_reveal",
    "bar_reveal",
    "line_reveal",
    "نمودار"
   ],
   "category": "data",
   "order": 25,
   "version": 2,
   "description": "نمودار میله‌ای یا خطی با آشکارسازی · Bars grow one by one with counting values (highlight in the accent), or the line draws with a glowing head and the area fills; a callout bubble lands on the highlighted point. Categories run in the reading direction.",
   "fields": [
    {
     "key": "kind",
     "label": "chart",
     "type": "select",
     "options": [
      [
       "bar",
       "bars"
      ],
      [
       "line",
       "line"
      ]
     ],
     "default": "bar"
    },
    {
     "key": "labels",
     "label": "category labels",
     "type": "list",
     "required": true,
     "max_items": 12
    },
    {
     "key": "values",
     "label": "values (same order)",
     "type": "list",
     "required": true,
     "max_items": 12
    },
    {
     "key": "unit",
     "label": "unit suffix (%, M, ×)",
     "type": "text"
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text"
    },
    {
     "key": "highlight",
     "label": "highlighted category (1-based)",
     "type": "number",
     "min": 0,
     "max": 12
    },
    {
     "key": "note_text",
     "label": "callout text on the highlighted point",
     "type": "text",
     "max_len": 60
    },
    {
     "key": "note_at",
     "label": "word of say for the callout",
     "type": "text"
    },
    {
     "key": "max",
     "label": "axis maximum",
     "type": "number"
    },
    {
     "key": "decimals",
     "label": "decimals",
     "type": "number",
     "min": 0,
     "max": 3
    },
    {
     "key": "source",
     "label": "source",
     "type": "text"
    }
   ],
   "example": {
    "template": "data_reveal",
    "say": "میزان همرنگی با جمع، بسته به اندازهٔ گروه. تا سه نفر بالا می‌رود و بعد تقریباً ثابت می‌ماند.",
    "kind": "line",
    "eyebrow": "اندازهٔ گروه",
    "title": "از *سه نفر* به بعد، فشار بیشتر نمی‌شود",
    "labels": [
     "۱ نفر",
     "۲ نفر",
     "۳ نفر",
     "۴ نفر",
     "۸ نفر",
     "۱۶ نفر"
    ],
    "values": [
     3,
     13,
     32,
     35,
     32,
     31
    ],
    "unit": "%",
    "highlight": 3,
    "note_text": "از *۳ نفر* به بعد ثابت",
    "note_at": "ثابت",
    "source": "Asch (1956)"
   }
  }
 },
 {
  "name": "mascot_talk",
  "js": "../templates/mascot_talk/template.js",
  "schema": {
   "name": "mascot_talk",
   "label": "عقاب سخنگو (Mascot Talk)",
   "description": "صحنهٔ گفتگو و روایت با شخصیت کارتونی عقاب قرمز همگام با صدا، حالت‌های چهره، پلک‌زدن طبیعی و کارت متن.",
   "aliases": [
    "mascot-talk",
    "mascot",
    "عقاب",
    "شخصیت",
    "مسکات"
   ],
   "category": "شخصیت و پادکست",
   "order": 28,
   "version": 1,
   "fields": [
    {
     "key": "eyebrow",
     "label": "تیتر کوچک بالا (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر اصلی کارت گفتگو (*زرد* ، ~قرمز~)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "text",
     "label": "متن توضیح یا نقل‌قول",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "image",
     "label": "تصویر کمکی یا سند در کارت (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "expression",
     "label": "حالت چهرهٔ پایه",
     "type": "select",
     "options": [
      [
       "neutral",
       "عادی / متمرکز (neutral)"
      ],
      [
       "happy",
       "خوشحال / پرانرژی (happy)"
      ],
      [
       "smug",
       "مغرور / مطمئن (smug)"
      ],
      [
       "shocked",
       "شوکه / متعجب (shocked)"
      ],
      [
       "annoyed",
       "کلافه / جدی (annoyed)"
      ],
      [
       "embarrassed",
       "معذب / خجالت‌زده (embarrassed)"
      ],
      [
       "thinking",
       "در حال فکر (thinking)"
      ],
      [
       "sad",
       "غمگین / دلسرد (sad)"
      ],
      [
       "angry",
       "عصبانی / تند (angry)"
      ],
      [
       "surprised",
       "غافلگیر / متعجب (surprised)"
      ],
      [
       "confused",
       "گیج / سردرگم (confused)"
      ],
      [
       "scared",
       "ترسیده / مضطرب (scared)"
      ],
      [
       "proud",
       "سربلند / افتخار (proud)"
      ],
      [
       "bored",
       "حوصله‌سربر / بی‌حوصله (bored)"
      ],
      [
       "sarcastic",
       "کنایه‌آمیز / طعنه (sarcastic)"
      ]
     ],
     "default": "neutral",
     "editable": false
    },
    {
     "key": "character",
     "label": "شخصیت (Character)",
     "type": "select",
     "options": [
      [
       "red_eagle",
       "عقاب قرمز (Red Eagle)"
      ],
      [
       "vesper_owl",
       "جغد وسپر (Vesper Owl)"
      ],
      [
       "pip_pigeon",
       "کبوتر پیپ (Pip Pigeon)"
      ],
      [
       "midge_hummingbird",
       "مرغ مگس‌خوار میج (Midge Hummingbird)"
      ],
      [
       "barnaby_tortoise",
       "لاک‌پشت بارنابی (Barnaby Tortoise)"
      ]
     ],
     "default": "red_eagle",
     "editable": false
    },
    {
     "key": "outfit",
     "label": "لباس و اکسسوری (Outfit)",
     "type": "select",
     "options": [
      [
       "default",
       "پیش‌فرض (Default)"
      ],
      [
       "formal",
       "رسمی (Formal)"
      ],
      [
       "podcast",
       "میز پادکست (Podcast)"
      ],
      [
       "royal",
       "سلطنتی (Royal)"
      ],
      [
       "street",
       "خیابانی (Street)"
      ],
      [
       "cozy",
       "دنج زمستانی (Cozy)"
      ]
     ],
     "default": "default",
     "editable": false
    },
    {
     "key": "skin",
     "label": "پوسته فصلی (Skin)",
     "type": "select",
     "options": [
      [
       "classic",
       "کلاسیک (Classic)"
      ],
      [
       "nowruz",
       "نوروز (Nowruz)"
      ],
      [
       "yalda",
       "شب یلدا (Yalda)"
      ],
      [
       "winter",
       "زمستانی (Winter)"
      ],
      [
       "autumn",
       "پاییزی (Autumn)"
      ],
      [
       "neon_studio",
       "نئون استودیو (Neon Studio)"
      ],
      [
       "noir",
       "فیلم نوآر (Noir)"
      ]
     ],
     "default": "classic",
     "editable": false
    },
    {
     "key": "side",
     "label": "جایگاه عقاب در صحنه",
     "type": "select",
     "options": [
      [
       "left",
       "چپ صحنه (پیشنهادی برای RTL)"
      ],
      [
       "right",
       "راست صحنه"
      ]
     ],
     "default": "left",
     "editable": false
    },
    {
     "key": "scale",
     "label": "اندازه شخصیت (مقیاس)",
     "type": "number",
     "default": 1.0,
     "editable": false
    },
    {
     "key": "position_x",
     "label": "مختصات افقی X (اختیاری)",
     "type": "number",
     "editable": false
    },
    {
     "key": "position_y",
     "label": "مختصات عمودی Y (اختیاری)",
     "type": "number",
     "editable": false
    },
    {
     "key": "look_at",
     "label": "مسیر نگاه چشم‌ها",
     "type": "select",
     "options": [
      [
       "auto",
       "خودکار (متناسب با احساس و اسلاید)"
      ],
      [
       "camera",
       "مستقیم به دوربین"
      ],
      [
       "slide",
       "به سمت کارت متن"
      ],
      [
       "other",
       "به سمت شخصیت مقابل"
      ],
      [
       "left",
       "به چپ"
      ],
      [
       "right",
       "به راست"
      ],
      [
       "up",
       "به بالا"
      ],
      [
       "down",
       "به پایین"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "enter",
     "label": "انیمیشن ورود شخصیت",
     "type": "select",
     "options": [
      [
       "slide-in",
       "ورود کشویی از لبه"
      ],
      [
       "pop",
       "جهش سریع (Pop)"
      ],
      [
       "fade",
       "محو آرام (Fade)"
      ],
      [
       "drop",
       "فرود از بالا (Drop)"
      ],
      [
       "none",
       "بدون ورود"
      ]
     ],
     "default": "slide-in",
     "editable": false
    },
    {
     "key": "exit",
     "label": "انیمیشن خروج شخصیت",
     "type": "select",
     "options": [
      [
       "none",
       "ثابت تا پایان"
      ],
      [
       "slide-out",
       "خروج کشویی به لبه"
      ],
      [
       "pop",
       "کوچک شدن (Pop Out)"
      ],
      [
       "fade",
       "محو آرام (Fade Out)"
      ]
     ],
     "default": "none",
     "editable": false
    },
    {
     "key": "audio",
     "label": "مسیر فایل صوتی (WAV/MP3)",
     "type": "text",
     "editable": false
    },
    {
     "key": "viseme_track",
     "label": "مسیر فایل ویزیم‌ها (JSON)",
     "type": "text",
     "editable": false
    },
    {
     "key": "prosody_track",
     "label": "مسیر فایل لحن صدا / پروزودی (JSON)",
     "type": "text",
     "editable": false
    },
    {
     "key": "srt",
     "label": "فایل زیرنویس (SRT Captions)",
     "type": "text",
     "editable": false
    },
    {
     "key": "shot",
     "label": "نمای دوربین (Camera Shot)",
     "type": "select",
     "options": [
      [
       "medium",
       "نمای متوسط (Medium)"
      ],
      [
       "close-up",
       "نمای نزدیک (Close-Up)"
      ],
      [
       "wide",
       "نمای باز (Wide)"
      ],
      [
       "two-shot",
       "دونفره گفتگو (Two-Shot)"
      ]
     ],
     "default": "medium",
     "editable": false
    },
    {
     "key": "background",
     "label": "پس‌زمینه پارالاکس (Parallax Scene)",
     "type": "select",
     "options": [
      [
       "none",
       "پیش‌فرض تم (Theme Default)"
      ],
      [
       "studio-desk",
       "میز استودیو پادکست (Studio Desk)"
      ],
      [
       "news-desk",
       "استودیو خبر (News Desk)"
      ],
      [
       "night-city",
       "شهر شبانه پارالاکس (Night City)"
      ],
      [
       "warm-library",
       "کتابخانه گرم (Warm Library)"
      ],
      [
       "gradient-cyclorama",
       "سیکلوراما استودیو (Cyclorama)"
      ],
      [
       "chroma-green",
       "پرده سبز کروماکی (Chroma Green)"
      ],
      [
       "transparent",
       "پس‌زمینه شفاف (Transparent Alpha)"
      ]
     ],
     "default": "none",
     "editable": false
    },
    {
     "key": "lighting",
     "label": "نورپردازی صحنه (Lighting Preset)",
     "type": "select",
     "options": [
      [
       "studio",
       "نور استاندارد استودیو (Studio)"
      ],
      [
       "rim-light",
       "نور لبه‌ای سینمایی (Rim Light)"
      ],
      [
       "warm",
       "نور گرم طلایی (Warm Key)"
      ],
      [
       "cool",
       "نور سرد تحریریه (Cool Blue)"
      ],
      [
       "dramatic-noir",
       "نور دراماتیک نوآر (Dramatic Noir)"
      ],
      [
       "sunset-gold",
       "نور غروب طلایی (Sunset Gold)"
      ]
     ],
     "default": "studio",
     "editable": false
    },
    {
     "key": "accents",
     "label": "علامت‌های کارتونی احساس (؟ / عرق / جرقه)",
     "type": "boolean",
     "default": true,
     "editable": false
    },
    {
     "key": "format",
     "label": "نسبت تصویر صحنه",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری (16:9 پیش‌فرض)"
      ],
      [
       "16:9",
       "افقی یوتیوب (16:9)"
      ],
      [
       "9:16",
       "عمودی ریلز / شورتس (9:16)"
      ],
      [
       "1:1",
       "مربعی پست (1:1)"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "editorial-host",
       "مجری تحریریه و کارت گفتگو"
      ],
      [
       "debate-card",
       "کارت مناظره و استدلال"
      ],
      [
       "reaction-pop",
       "واکنش سریع و پویا"
      ],
      [
       "podcast-desk",
       "میز پادکست تمام‌قاب"
      ]
     ],
     "default": "auto",
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "نکتهٔ کلیدی اپیزود",
    "title": "وقتی تنبیه پولی جای ==هنجار اجتماعی== را می‌گیرد",
    "text": "اینجا دقیقاً نقطه‌ای است که جریمه کردنِ دیرکرد، معامله را جایگزین تعهد اخلاقی می‌کند.",
    "expression": "smug",
    "expression_timeline": [
     {
      "t": 0.0,
      "expression": "neutral",
      "blend": 0.3
     },
     {
      "t": 1.4,
      "expression": "thinking",
      "blend": 0.35
     },
     {
      "t": 3.1,
      "expression": "smug",
      "blend": 0.35
     }
    ],
    "side": "left",
    "scale": 1.0,
    "look_at": "slide",
    "enter": "slide-in",
    "exit": "none",
    "accents": true,
    "say": "سلام! ببینید چرا جریمه‌ی دیرکرد در مهدکودک‌ها نتیجه‌ی برعکس داد و تاخیر را بیشتر کرد.",
    "layout": "SLIDE"
   }
  },
  "css": "../templates/mascot_talk/template.css"
 },
 {
  "name": "bar_chart",
  "js": "../templates/bar_chart/template.js",
  "schema": {
   "name": "bar_chart",
   "label": "نمودار میله‌ای",
   "description": "میله‌ها از پایین رشد می‌کنند و عددها روی‌شان می‌شمارند. افقی هم می‌شود (برای برچسب‌های بلند).",
   "aliases": [
    "bar-chart",
    "bar",
    "نمودار میله‌ای",
    "میله‌ای"
   ],
   "category": "نمودار",
   "fields": [
    {
     "key": "title",
     "label": "عنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "subtitle",
     "label": "زیرعنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "data",
     "label": "داده‌ها",
     "type": "table",
     "columns": [
      [
       "label",
       "برچسب"
      ],
      [
       "value",
       "عدد"
      ],
      [
       "color",
       "رنگ (accent/danger/muted)"
      ],
      [
       "display",
       "متن به‌جای عدد"
      ]
     ],
     "editable": true
    },
    {
     "key": "prefix",
     "label": "قبل از عدد (مثل +)",
     "type": "text",
     "editable": false
    },
    {
     "key": "suffix",
     "label": "بعد از عدد (مثل ٪)",
     "type": "text",
     "editable": false
    },
    {
     "key": "highlight",
     "label": "میله‌ی برجسته (برچسب یا شماره)",
     "type": "text",
     "editable": false
    },
    {
     "key": "orientation",
     "label": "جهت",
     "type": "select",
     "options": [
      [
       "vertical",
       "عمودی"
      ],
      [
       "horizontal",
       "افقی"
      ]
     ],
     "default": "vertical",
     "editable": false
    },
    {
     "key": "ymax",
     "label": "سقف محور (اختیاری)",
     "type": "number",
     "editable": false
    },
    {
     "key": "axis",
     "label": "محور و خطوط راهنما",
     "type": "select",
     "options": [
      [
       "true",
       "نمایش"
      ],
      [
       "false",
       "پنهان"
      ]
     ],
     "default": "true",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "surge-bars",
       "جهش میله‌ها"
      ],
      [
       "editorial-bars",
       "میله‌های تحریریه"
      ],
      [
       "pulse-highlight",
       "درخشش میلهٔ برجسته"
      ],
      [
       "elastic-rise",
       "رشد فنری"
      ],
      [
       "cascade-grid",
       "آبشاری شبکه"
      ],
      [
       "minimal-bars",
       "میله‌های تمیز"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "title": "آدم‌ربایی‌های ثبت‌شده در ایتالیا",
    "data": [
     {
      "label": "۱۹۶۹ تا ۱۹۹۱",
      "value": 630,
      "color": "danger"
     },
     {
      "label": "۷ سال بعد از قانون ۱۹۹۱",
      "value": 38,
      "color": "accent"
     }
    ],
    "source": "Bohlen / NYT, 1998; Avraham & Porat, 2023",
    "layout": "SLIDE"
   },
   "order": 30,
   "version": 1
  }
 },
 {
  "name": "true_false",
  "js": "../templates/true_false/template.js",
  "schema": {
   "name": "true_false",
   "label": "True or false? (guess countdown + verdict stamp)",
   "aliases": [
    "true-false",
    "truefalse",
    "myth_or_fact",
    "درست_یا_غلط"
   ],
   "category": "quiz",
   "order": 30,
   "version": 2,
   "description": "درست یا غلط؟ · The statement lands on a glass card, TRUE / FALSE buttons slide up, a countdown ring lets the viewer guess (open loop), then the verdict slams: the right button fills, a stamp hits the card with a shake, the explanation settles.",
   "fields": [
    {
     "key": "statement",
     "label": "the claim",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 110
    },
    {
     "key": "verdict",
     "label": "verdict",
     "type": "select",
     "required": true,
     "options": [
      [
       "true",
       "true"
      ],
      [
       "false",
       "false"
      ]
     ]
    },
    {
     "key": "prompt",
     "label": "prompt chip (default: درست یا غلط؟ / TRUE OR FALSE?)",
     "type": "text",
     "editable": true
    },
    {
     "key": "explanation",
     "label": "why (one sentence)",
     "type": "textarea",
     "editable": true,
     "max_len": 120
    },
    {
     "key": "guess_seconds",
     "label": "guess countdown seconds",
     "type": "number",
     "min": 0,
     "max": 5,
     "default": 3
    },
    {
     "key": "verdict_at",
     "label": "word of say that reveals the verdict",
     "type": "text"
    },
    {
     "key": "true_label",
     "label": "true button label",
     "type": "text",
     "editable": true
    },
    {
     "key": "false_label",
     "label": "false button label",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    },
    {
     "key": "source",
     "label": "source",
     "type": "text"
    }
   ],
   "example": {
    "template": "true_false",
    "say": "درست یا غلط؟ ما فقط ده درصد مغزمان را استفاده می‌کنیم. سه، دو، یک… غلط است!",
    "statement": "ما فقط *۱۰٪* مغزمان را استفاده می‌کنیم",
    "verdict": "false",
    "explanation": "تصویربرداری مغز نشان می‌دهد تقریباً *همهٔ* نواحی مغز در طول یک روز فعال می‌شوند.",
    "verdict_at": "غلط",
    "image": "../assets/psychology-lab.jpg"
   }
  }
 },
 {
  "name": "vote_tally",
  "js": "../templates/vote_tally/template.js",
  "schema": {
   "name": "vote_tally",
   "label": "Vote tally board (YES vs NO counters, split bar, margin, result stamp)",
   "aliases": [
    "vote-tally",
    "vote_board",
    "roll_call"
   ],
   "category": "data",
   "order": 30,
   "version": 1,
   "description": "A legislature's vote board: YES and NO counters roll up side by side, a split bar fills to the real share (optional `needed` threshold, e.g. 0.667 for a two-thirds veto override), the margin chip lands, then a result stamp slams on `result_at`. Use for any real vote: a bill, an override, a referendum. Always say WHO voted on screen: `body` (chamber banner, never hidden by clean-screen) + `unit` (e.g. lawmakers), so a legislature's vote never reads like a public poll.",
   "fields": [
    {
     "key": "yeas",
     "label": "YES votes (yeas)",
     "type": "number",
     "required": true,
     "editable": true
    },
    {
     "key": "nays",
     "label": "NO votes (nays)",
     "type": "number",
     "required": true,
     "editable": true
    },
    {
     "key": "yes_label",
     "label": "YES label (default YES)",
     "type": "text",
     "editable": true,
     "max_len": 14
    },
    {
     "key": "no_label",
     "label": "NO label (default NO)",
     "type": "text",
     "editable": true,
     "max_len": 14
    },
    {
     "key": "unit",
     "label": "who the numbers count (e.g. lawmakers → '213 / lawmakers YES')",
     "type": "text",
     "editable": true,
     "max_len": 14
    },
    {
     "key": "body",
     "label": "who voted — chamber banner (e.g. US HOUSE OF REPRESENTATIVES · DEC 10, 2026); always say who voted",
     "type": "text",
     "editable": true,
     "max_len": 48
    },
    {
     "key": "title",
     "label": "title (what was voted on)",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "subtitle",
     "label": "subtitle (the question put to them, e.g. Lawmakers vote: …?)",
     "type": "text",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "eyebrow",
     "label": "eyebrow (date / chamber)",
     "type": "text",
     "editable": true
    },
    {
     "key": "result",
     "label": "result stamp (PASSED, FAILED, OVERRIDDEN…)",
     "type": "text",
     "editable": true,
     "max_len": 14
    },
    {
     "key": "result_color",
     "label": "stamp colour",
     "type": "select",
     "options": [
      [
       "good",
       "good (green)"
      ],
      [
       "danger",
       "danger (red)"
      ],
      [
       "accent",
       "accent"
      ]
     ],
     "default": "good"
    },
    {
     "key": "needed",
     "label": "threshold share 0–1 (0.667 = two-thirds)",
     "type": "number",
     "min": 0,
     "max": 1
    },
    {
     "key": "needed_label",
     "label": "threshold label (default 2/3 needed)",
     "type": "text",
     "editable": true
    },
    {
     "key": "count_at",
     "label": "word of say that starts the count (the count always starts within 0.3 s of the beat; a number is a WORD of say, seconds only as '1.5s')",
     "type": "text"
    },
    {
     "key": "result_at",
     "label": "word of say that slams the result",
     "type": "text"
    },
    {
     "key": "image",
     "label": "background photo (dimmed)",
     "type": "image"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "vote_tally",
    "say": "213 to 208. On December 10, members of the US House voted",
    "body": "US House of Representatives · Dec 10, 2026",
    "subtitle": "Lawmakers vote: bring US forces *home* from the Iran war?",
    "yeas": 213,
    "nays": 208,
    "unit": "lawmakers",
    "result": "PASSED",
    "result_at": "voted",
    "count_at": "213",
    "source": "Clerk of the House, Roll Call 354"
   }
  }
 },
 {
  "name": "question_hook",
  "js": "../templates/question_hook/template.js",
  "schema": {
   "name": "question_hook",
   "label": "Question / poll hook (pause-and-guess, reveal or comment CTA)",
   "aliases": [
    "poll",
    "question",
    "quiz_hook",
    "سؤال"
   ],
   "category": "quiz",
   "order": 31,
   "version": 2,
   "description": "سؤال قلاب / نظرسنجی · The question builds word by word, options pop in (الف ب ج د), a timer drains while the viewer guesses, then the right answer fills green (answer), poll results fill as bars (results) or a comment-your-answer chip pulses (open loop).",
   "fields": [
    {
     "key": "question",
     "label": "the question",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 90
    },
    {
     "key": "options",
     "label": "answer options (≤4)",
     "type": "list",
     "max_items": 4
    },
    {
     "key": "answer",
     "label": "right option (1-based; empty = poll / open question)",
     "type": "number",
     "min": 0,
     "max": 4
    },
    {
     "key": "results",
     "label": "poll percentages, one per option",
     "type": "list",
     "max_items": 4
    },
    {
     "key": "eyebrow",
     "label": "chip text (default: یک سؤال / QUICK QUESTION)",
     "type": "text"
    },
    {
     "key": "guess_seconds",
     "label": "thinking time (s)",
     "type": "number",
     "min": 0,
     "max": 6,
     "default": 3
    },
    {
     "key": "reveal_at",
     "label": "word of say that reveals the answer",
     "type": "text"
    },
    {
     "key": "cta",
     "label": "call to action chip",
     "type": "text"
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image"
    }
   ],
   "example": {
    "template": "question_hook",
    "say": "یک سؤال: به نظرت برای گرفتن یک «بله» باید از چند نفر بپرسی؟ فکر کن… جواب: فقط دو یا سه نفر.",
    "question": "برای گرفتن *یک بله* باید از چند نفر بپرسی؟",
    "options": [
     "۲ تا ۳ نفر",
     "۵ نفر",
     "۷ نفر",
     "بیش از ۱۰ نفر"
    ],
    "answer": 1,
    "results": [
     18,
     27,
     41,
     14
    ],
    "reveal_at": "جواب",
    "image": "../assets/cafe-friends.jpg"
   }
  }
 },
 {
  "name": "stamp_sequence",
  "js": "../templates/stamp_sequence/template.js",
  "schema": {
   "name": "stamp_sequence",
   "label": "Stamp sequence (VETO → OVERRIDE: stamps slam in turn, the old one is struck out)",
   "aliases": [
    "stamp-sequence",
    "veto_override",
    "stamps"
   ],
   "category": "retention",
   "order": 31,
   "version": 1,
   "description": "Rubber stamps slam onto a paper document one after another on their spoken words; each new stamp strikes out and dims the one before (VETO → OVERRIDE, PROPOSED → LAW, DENIED → APPROVED). 2–4 stamps.",
   "fields": [
    {
     "key": "stamps",
     "label": "stamps [{text, at, color: danger|good|accent}] (2–4)",
     "type": "list",
     "required": true,
     "editable": true,
     "max_items": 4
    },
    {
     "key": "title",
     "label": "document title (what the paper is)",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "eyebrow",
     "label": "eyebrow (date)",
     "type": "text",
     "editable": true
    },
    {
     "key": "caption",
     "label": "caption under the paper",
     "type": "text",
     "editable": true,
     "max_len": 90
    },
    {
     "key": "caption_at",
     "label": "word of say for the caption",
     "type": "text"
    },
    {
     "key": "image",
     "label": "background photo",
     "type": "image"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "stamp_sequence",
    "say": "President Nixon vetoed it. Congress overrode him.",
    "eyebrow": "October – November 1973",
    "title": "The War Powers Resolution",
    "stamps": [
     {
      "text": "VETOED",
      "at": "vetoed",
      "color": "danger"
     },
     {
      "text": "OVERRIDDEN",
      "at": "overrode",
      "color": "good"
     }
    ],
    "source": "history.house.gov — The War Powers Resolution"
   }
  }
 },
 {
  "name": "map_dots",
  "js": "../templates/map_dots/template.js",
  "schema": {
   "name": "map_dots",
   "label": "Map with lighting dots (places light up on their words + counter)",
   "aliases": [
    "map-dots",
    "map_lights",
    "dot_map"
   ],
   "category": "map",
   "order": 32,
   "version": 1,
   "description": "A world map whose places light up one by one on their spoken words: glow ring, label chip (place + year) and a corner counter of lit dots, with a slow camera drift. Use for 'all the places where…' lists (wars, outbreaks, expeditions). Up to 12 dots; lat/lon on the bundled map (same calibration as map_pin) or exact x/y in % of your own map.",
   "fields": [
    {
     "key": "dots",
     "label": "dots [{label, year, lat, lon, x, y, at, side: up|down|left|right}] (≤12; neighbours: give them different sides)",
     "type": "list",
     "required": true,
     "editable": true,
     "max_items": 12
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true
    },
    {
     "key": "caption",
     "label": "caption (lands after the last dot)",
     "type": "text",
     "editable": true,
     "max_len": 90
    },
    {
     "key": "caption_at",
     "label": "word of say for the caption",
     "type": "text"
    },
    {
     "key": "counter_label",
     "label": "counter label (default places)",
     "type": "text",
     "editable": true
    },
    {
     "key": "color",
     "label": "dot colour",
     "type": "select",
     "options": [
      [
       "accent",
       "accent"
      ],
      [
       "danger",
       "danger"
      ],
      [
       "good",
       "good"
      ]
     ],
     "default": "accent"
    },
    {
     "key": "map",
     "label": "map image (default: bundled dark world map)",
     "type": "image"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "map_dots",
    "say": "Since then, America has fought in Korea, Vietnam, the Gulf, Iraq and Afghanistan.",
    "title": "Wars *without* a declaration",
    "counter_label": "conflicts",
    "dots": [
     {
      "label": "Korea",
      "year": 1950,
      "lat": 38,
      "lon": 127,
      "at": "Korea"
     },
     {
      "label": "Vietnam",
      "year": 1964,
      "lat": 16,
      "lon": 107,
      "at": "Vietnam"
     },
     {
      "label": "Persian Gulf",
      "year": 1991,
      "lat": 29,
      "lon": 48,
      "at": "Gulf",
      "side": "left"
     },
     {
      "label": "Iraq",
      "year": 2003,
      "lat": 33,
      "lon": 44,
      "at": "Iraq"
     },
     {
      "label": "Afghanistan",
      "year": 2001,
      "lat": 34,
      "lon": 66,
      "at": "Afghanistan",
      "side": "right"
     }
    ]
   }
  }
 },
 {
  "name": "subscribe_nudge",
  "js": "../templates/subscribe_nudge/template.js",
  "schema": {
   "name": "subscribe_nudge",
   "label": "Subscribe nudge (channel card, cursor clicks SUBSCRIBE, bell rings)",
   "aliases": [
    "subscribe-nudge",
    "mid_subscribe",
    "subscribe_reminder"
   ],
   "category": "retention",
   "order": 33,
   "version": 1,
   "description": "The mid-video subscribe moment (once, at ~40–50% of the video): the picture blurs back, a channel card rises with the spoken line, a cursor clicks the red SUBSCRIBE button on `at` — it flips to SUBSCRIBED, the bell rings, sparks burst. Keep the line short and honest ('it helps a small channel').",
   "fields": [
    {
     "key": "text",
     "label": "the line on the card",
     "type": "text",
     "editable": true,
     "max_len": 90
    },
    {
     "key": "channel",
     "label": "channel name (default: the brand — Asho History)",
     "type": "text",
     "editable": true,
     "max_len": 30
    },
    {
     "key": "handle",
     "label": "@handle (optional; default: the brand's, @MazdaPodcast for Asho History)",
     "type": "text",
     "editable": true
    },
    {
     "key": "button",
     "label": "button text (default SUBSCRIBE)",
     "type": "text",
     "editable": true,
     "max_len": 16
    },
    {
     "key": "done",
     "label": "button text after the click (default SUBSCRIBED ✓)",
     "type": "text",
     "editable": true,
     "max_len": 16
    },
    {
     "key": "at",
     "label": "word of say for the click",
     "type": "text"
    },
    {
     "key": "image",
     "label": "background photo (blurred; reuse the previous beat's)",
     "type": "image"
    },
    {
     "key": "avatar",
     "label": "channel avatar image (default: the brand logo, else initials)",
     "type": "image"
    },
    {
     "key": "dim",
     "label": "backdrop dim (0–1, capped at 0.55)",
     "type": "number",
     "min": 0,
     "max": 0.55,
     "step": 0.05,
     "default": 0.55
    }
   ],
   "example": {
    "template": "subscribe_nudge",
    "say": "If you're enjoying this, subscribe. It really helps a small channel.",
    "text": "If you're enjoying this, *subscribe*. It helps a small channel.",
    "channel": "Asho History",
    "at": "subscribe"
   }
  }
 },
 {
  "name": "rehook_card",
  "js": "../templates/rehook_card/template.js",
  "schema": {
   "name": "rehook_card",
   "label": "Re-hook card (\"But here's the twist\" tape + open-loop question + next chip)",
   "aliases": [
    "rehook-card",
    "twist_card",
    "chapter_rehook"
   ],
   "category": "retention",
   "order": 34,
   "version": 1,
   "description": "The re-hook at the END of a chapter, right before the next chapter_title: the photo pushes in under a light leak, a yellow tape strip with the kicker tears across, the open-loop question lands word by word, and a 'next' chip promises where the answer is. Calmer than but_wait (no glitch); one per chapter change.",
   "fields": [
    {
     "key": "question",
     "label": "the open-loop question",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 90
    },
    {
     "key": "kicker",
     "label": "tape text (default BUT HERE'S THE TWIST)",
     "type": "text",
     "editable": true,
     "max_len": 28
    },
    {
     "key": "next",
     "label": "next chip (e.g. Next · Chapter 3)",
     "type": "text",
     "editable": true,
     "max_len": 48
    },
    {
     "key": "image",
     "label": "background photo",
     "type": "image"
    },
    {
     "key": "at",
     "label": "word of say for the tape",
     "type": "text"
    }
   ],
   "example": {
    "template": "rehook_card",
    "say": "But here's the twist. Congress has only used that power eleven times. So who decided all the other wars?",
    "kicker": "But here's the twist",
    "question": "So who decided all the *other* wars?",
    "next": "Next · Chapter 3: Eleven times",
    "at": "twist"
   }
  }
 },
 {
  "name": "by_the_numbers",
  "js": "../templates/by_the_numbers/template.js",
  "schema": {
   "name": "by_the_numbers",
   "aliases": [
    "by-the-numbers",
    "به-زبان-آمار",
    "آمار-سه-گانه"
   ],
   "order": 35,
   "category": "خبری و تحلیلی (News & Explainer)",
   "label": "به زبان آمار (By the Numbers)",
   "description": "نمایش سه‌تایی آمارهای کلیدی خبری با شمارشگر عدد و جداکنندهٔ خطی رسم‌شونده در سه فرمت",
   "fields": [
    {
     "key": "eyebrow",
     "label": "روتیتر (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر اصلی (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "summary",
     "label": "جمع‌بندی کوتاه (Summary)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "items",
     "label": "آمارها (عدد، پسوند، توضیح)",
     "type": "table",
     "columns": [
      [
       "value",
       "عدد"
      ],
      [
       "suffix",
       "پسوند"
      ],
      [
       "label",
       "عنوان"
      ],
      [
       "color",
       "رنگ"
      ]
     ]
    },
    {
     "key": "source",
     "label": "منبع (Source)",
     "type": "text"
    }
   ],
   "example": {
    "eyebrow": "گزارش به زبان آمار",
    "title": "سه عدد که *کل ماجرا* را توضیح می‌دهد",
    "summary": "داده‌های رسمی سال گذشته نشان می‌دهد تغییر رفتار مخاطبان بسیار سریع‌تر از پیش‌بینی‌ها بوده است.",
    "items": [
     {
      "value": 74,
      "suffix": "٪",
      "label": "رشد تماشای ویدیوهای کوتاه عمودی",
      "color": "accent"
     },
     {
      "value": 3.4,
      "suffix": " برابر",
      "label": "افزایش ماندگاری با موشن‌گرافیک دقیق",
      "color": "good"
     },
     {
      "value": 18,
      "suffix": " ثانیه",
      "label": "میانگین زمان تصمیم مخاطب در شروع ویدیو",
      "color": "danger"
     }
    ],
    "source": "مرکز پژوهش رسانه‌های دیجیتال · ۱۴۰۴"
   }
  }
 },
 {
  "name": "define_term",
  "js": "../templates/define_term/template.js",
  "schema": {
   "name": "define_term",
   "label": "Define a term (dictionary page, marker highlight)",
   "aliases": [
    "definition",
    "dictionary",
    "glossary",
    "تعریف_واژه"
   ],
   "category": "explain",
   "order": 35,
   "version": 2,
   "description": "تعریف واژه به سبک دیکشنری · A paper page (light = a change of pace between dark beats): the term wipes in large, pronunciation + part-of-speech chips land, a rule draws, the definition settles and a marker sweeps over its *starred* words; example under an accent bar; optional polaroid photo.",
   "fields": [
    {
     "key": "term",
     "label": "the term",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 26
    },
    {
     "key": "definition",
     "label": "definition (mark the key words with *stars*)",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 160
    },
    {
     "key": "phonetic",
     "label": "pronunciation (/ˈfɒnɪk/)",
     "type": "text"
    },
    {
     "key": "pos",
     "label": "part of speech chip",
     "type": "text"
    },
    {
     "key": "example",
     "label": "example sentence",
     "type": "textarea",
     "editable": true,
     "max_len": 110
    },
    {
     "key": "paper",
     "label": "paper",
     "type": "select",
     "options": [
      [
       "light",
       "light paper"
      ],
      [
       "dark",
       "dark"
      ]
     ],
     "default": "light"
    },
    {
     "key": "image",
     "label": "polaroid photo",
     "type": "image"
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text"
    },
    {
     "key": "highlight_at",
     "label": "word of say that starts the marker",
     "type": "text"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text"
    }
   ],
   "example": {
    "template": "define_term",
    "say": "اثر نورافکن یعنی ما فکر می‌کنیم دیگران خیلی بیشتر از واقعیت به ما توجه می‌کنند.",
    "term": "اثر نورافکن",
    "phonetic": "spotlight effect",
    "pos": "روان‌شناسی اجتماعی",
    "definition": "باور به اینکه دیگران *خیلی بیشتر از واقعیت* متوجه ظاهر و اشتباه‌های ما می‌شوند.",
    "example": "«همه دیدند که سر کلاس جواب غلط دادم!» — احتمالاً هیچ‌کس یادش نیست.",
    "highlight_at": "بیشتر",
    "source": "Gilovich et al. (2000)"
   }
  }
 },
 {
  "name": "number_grid",
  "js": "../templates/number_grid/template.js",
  "schema": {
   "name": "number_grid",
   "label": "Number grid (1…N; primes or chosen numbers light up on their words, a counter counts them)",
   "aliases": [
    "number-grid",
    "prime_grid",
    "sieve_grid"
   ],
   "category": "data",
   "order": 35,
   "version": 1,
   "description": "A grid of the whole numbers 1…N (10–100) over a dimmed photo. On `highlight_at` the chosen numbers light up one after another (default: the primes; or your own `numbers` list), the rest fade back, and a corner counter counts the lit cells (it never stalls: it lands with the last cell). `strike_at` crosses out the unlit numbers like the sieve of Eratosthenes. For primes, even/odd, multiples, 'which numbers…' beats.",
   "fields": [
    {
     "key": "count",
     "label": "how many numbers (10–100, default 60)",
     "type": "number",
     "min": 10,
     "max": 100
    },
    {
     "key": "highlight",
     "label": "what lights up: primes | list",
     "type": "text",
     "options": [
      "primes",
      "list"
     ]
    },
    {
     "key": "numbers",
     "label": "numbers to light up (when highlight: list)",
     "type": "list"
    },
    {
     "key": "highlight_at",
     "label": "word of say when the numbers light up",
     "type": "text"
    },
    {
     "key": "strike_at",
     "label": "word of say when the other numbers are crossed out (optional)",
     "type": "text"
    },
    {
     "key": "title",
     "label": "title (*star* one word)",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "eyebrow",
     "label": "small label above the title",
     "type": "text",
     "editable": true
    },
    {
     "key": "caption",
     "label": "caption under the grid",
     "type": "text",
     "editable": true,
     "max_len": 90
    },
    {
     "key": "caption_at",
     "label": "word of say for the caption",
     "type": "text"
    },
    {
     "key": "counter_label",
     "label": "counter label (default PRIMES)",
     "type": "text",
     "max_len": 20
    },
    {
     "key": "color",
     "label": "highlight colour: accent | danger | good",
     "type": "text",
     "options": [
      "accent",
      "danger",
      "good"
     ]
    },
    {
     "key": "image",
     "label": "background photo (dimmed ≤ 0.55)",
     "type": "image"
    }
   ],
   "example": {
    "template": "number_grid",
    "say": "Prime numbers. Two, three, five, seven, eleven. Numbers that cannot be split into smaller equal groups.",
    "title": "The *prime* numbers",
    "count": 60,
    "highlight": "primes",
    "highlight_at": "Two",
    "strike_at": "split",
    "counter_label": "primes",
    "caption": "Only 1 and itself divide a *prime*",
    "caption_at": "groups",
    "source": "Euclid, Elements IX.20; any table of primes"
   }
  }
 },
 {
  "name": "split_crack",
  "js": "../templates/split_crack/template.js",
  "schema": {
   "name": "split_crack",
   "label": "Cracked split-compare (two photos, a crack tears down the seam)",
   "aliases": [
    "split-crack",
    "cracked_split",
    "crack_compare"
   ],
   "category": "compare",
   "order": 35,
   "version": 1,
   "description": "Two photos side by side; on `crack_at` a jagged glowing crack tears down the seam, the halves jolt apart and each side's label lands. For two powers, institutions or ideas in conflict (the Capitol vs the White House, Commander vs Declarer). Use real photos of places, not faces.",
   "fields": [
    {
     "key": "a_image",
     "label": "side A photo (reading-start side)",
     "type": "image",
     "required": true
    },
    {
     "key": "b_image",
     "label": "side B photo",
     "type": "image",
     "required": true
    },
    {
     "key": "a_label",
     "label": "side A label",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 24
    },
    {
     "key": "b_label",
     "label": "side B label",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 24
    },
    {
     "key": "a_sub",
     "label": "side A sub line",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "b_sub",
     "label": "side B sub line",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "title",
     "label": "title chip (top centre)",
     "type": "text",
     "editable": true,
     "max_len": 40
    },
    {
     "key": "crack_at",
     "label": "word of say for the crack",
     "type": "text"
    },
    {
     "key": "gap",
     "label": "how far the halves move apart (px)",
     "type": "number",
     "min": 0,
     "max": 80
    },
    {
     "key": "color",
     "label": "crack glow",
     "type": "select",
     "options": [
      [
       "danger",
       "danger"
      ],
      [
       "accent",
       "accent"
      ]
     ],
     "default": "danger"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "split_crack",
    "say": "One branch holds the sword. The other decides when to draw it. And that line has been cracking for decades.",
    "title": "Who decides *war*?",
    "a_label": "Congress",
    "a_sub": "Declares war · controls the money",
    "b_label": "The President",
    "b_sub": "Commander in chief",
    "crack_at": "cracking"
   }
  }
 },
 {
  "name": "vocabulary_card",
  "js": "../templates/vocabulary_card/template.js",
  "schema": {
   "name": "vocabulary_card",
   "aliases": [
    "vocabulary",
    "واژه‌آموزی",
    "کارت-لغت"
   ],
   "order": 36,
   "category": "آموزشی و توضیحی (Education)",
   "label": "کارت واژگان و تلفظ (Vocabulary + IPA)",
   "description": "آموزش واژه با تلفظ آوانگاری IPA، نقش دستوری، معنای فارسی و جملهٔ مثال در سه فرمت",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب درس (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "word",
     "label": "واژه (Word)",
     "type": "text",
     "editable": true
    },
    {
     "key": "ipa",
     "label": "تلفظ آوانگاری (IPA)",
     "type": "text",
     "editable": true
    },
    {
     "key": "pos",
     "label": "نقش دستوری (Part of Speech)",
     "type": "text",
     "editable": true
    },
    {
     "key": "meaning",
     "label": "معنی فارسی (Meaning)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "example_sentence",
     "label": "جملهٔ مثال (Example)",
     "type": "textarea",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "واژگان تخصصی رسانه",
    "word": "Heuristic",
    "ipa": "/hjʊəˈrɪs.tɪk/",
    "pos": "اسم / صفت · Noun",
    "meaning": "قاعدهٔ سرانگشتی یا میان‌بر ذهنی برای *تصمیم‌گیری سریع* در شرایط پیچیده",
    "example_sentence": "مغز انسان برای صرفه‌جویی در انرژی، اغلب از __میان‌برهای ذهنی__ استفاده می‌کند."
   }
  }
 },
 {
  "name": "flashcard_flip",
  "js": "../templates/flashcard_flip/template.js",
  "schema": {
   "name": "flashcard_flip",
   "aliases": [
    "flashcard",
    "فلش‌کارت",
    "کارت-حافظه"
   ],
   "order": 37,
   "category": "آموزشی و توضیحی (Education)",
   "label": "فلش‌کارت آموزشی (Flashcard Flip)",
   "description": "کارت پرسش و پاسخ با نوار زمان و چرخش قطعی روی زمان‌بندی برای نمایش پاسخ صحیح",
   "fields": [
    {
     "key": "eyebrow",
     "label": "موضوع درس (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "front",
     "label": "روی کارت / پرسش (Front)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "back",
     "label": "پشت کارت / پاسخ (Back)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "hint",
     "label": "نکتهٔ تکمیلی (Hint)",
     "type": "text",
     "editable": true
    },
    {
     "key": "flip_at",
     "label": "زمان چرخش به پاسخ (ثانیه)",
     "type": "number",
     "default": 2.4
    }
   ],
   "example": {
    "eyebrow": "مرور سریع · فلش‌کارت",
    "front": "تفاوت اصلی *خطای شناختی* با *اشتباه محاسباتی* چیست؟",
    "back": "خطای شناختی یک ==الگوی تکرارشونده و سیستماتیک== در قضاوت است، نه یک اشتباه تصادفی.",
    "hint": "کانمن و تورسکی، ۱۹۷۴",
    "flip_at": 2.4
   }
  }
 },
 {
  "name": "list_countdown",
  "js": "../templates/list_countdown/template.js",
  "schema": {
   "name": "list_countdown",
   "aliases": [
    "countdown-list",
    "شمارش-معکوس-فهرست",
    "فهرست-برترین"
   ],
   "order": 38,
   "category": "شبکه‌های اجتماعی و شورتس (Social & Shorts)",
   "label": "فهرست شمارش معکوس (List Countdown)",
   "description": "فهرست رتبه‌بندی پرانرژی (از ۵ تا ۱ یا ۳ تا ۱) ویژه شورتس، ریلز و معرفی نکات کلیدی",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر اصلی (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "items",
     "label": "موارد فهرست (هر خط یک مورد)",
     "type": "list"
    },
    {
     "key": "cta",
     "label": "جمع‌بندی کوتاه پایین (Footer Note)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "۳ قانون طلایی تدوین",
    "title": "چرا ویدیوهای *۳ ثانیه اول* برنده می‌شوند؟",
    "items": [
     "شروع مستقیم با پرسش یا عدد تکان‌دهنده، بدون مقدمهٔ طولانی",
     "ریتم منظم حرکت متن هم‌زمان با تاکیدهای صدای گوینده",
     "کادر تمیز با کنتراست بالا برای خوانایی روی موبایل"
    ],
    "cta": "کدام مورد را بیشتر رعایت می‌کنید؟"
   }
  }
 },
 {
  "name": "comment_reply",
  "js": "../templates/comment_reply/template.js",
  "schema": {
   "name": "comment_reply",
   "aliases": [
    "comment-reply",
    "پاسخ-کامنت",
    "دیدگاه-مخاطب"
   ],
   "order": 39,
   "category": "شبکه‌های اجتماعی و شورتس (Social & Shorts)",
   "label": "کارت پاسخ به کامنت (Comment Reply)",
   "description": "نمایش دیدگاه مخاطب و پاسخ کانال برای ویدیوهای کوتاه و شورتس با شمارشگر لایک",
   "fields": [
    {
     "key": "username",
     "label": "نام کاربر (Username)",
     "type": "text",
     "editable": true
    },
    {
     "key": "comment",
     "label": "متن دیدگاه مخاطب (Comment)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "reply_author",
     "label": "نام پاسخ‌دهنده (Channel)",
     "type": "text",
     "editable": true
    },
    {
     "key": "reply",
     "label": "پاسخ شما (Reply)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "likes",
     "label": "تعداد لایک (Likes)",
     "type": "number",
     "default": 420
    }
   ],
   "example": {
    "username": "@sara_media",
    "comment": "آیا برای ساخت انیمیشن‌های دقیق فارسی حتماً باید از افترافکت استفاده کنیم؟",
    "reply_author": "خرده‌گیر استودیو",
    "reply": "خیر! با ==موتور حرکت آفلاین== و تایپوگرافی ایمن فارسی، همه‌چیز با یک فایل `video.yaml` ساخته می‌شود.",
    "likes": 1280
   }
  }
 },
 {
  "name": "bullet_list",
  "js": "../templates/bullet_list/template.js",
  "schema": {
   "name": "bullet_list",
   "label": "فهرست / کارت‌ها",
   "description": "چند مورد که یکی‌یکی وارد می‌شوند؛ با شماره یا بدون آن، یک یا دو ستون.",
   "aliases": [
    "list",
    "bullets",
    "فهرست"
   ],
   "category": "متن",
   "fields": [
    {
     "key": "eyebrow",
     "label": "تیتر کوچک",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "items",
     "label": "موردها (هر خط یکی؛ *زرد* ~قرمز~)",
     "type": "list",
     "required": true,
     "editable": true
    },
    {
     "key": "image",
     "label": "عکس همراه (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "image_caption",
     "label": "توضیح عکس (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "numbered",
     "label": "شماره‌دار",
     "type": "select",
     "options": [
      [
       "true",
       "بله"
      ],
      [
       "false",
       "نه"
      ]
     ],
     "default": "true",
     "editable": false
    },
    {
     "key": "columns",
     "label": "تعداد ستون",
     "type": "select",
     "options": [
      [
       "1",
       "۱"
      ],
      [
       "2",
       "۲"
      ]
     ],
     "default": "1",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "stagger-cards",
       "ورود پلکانی کارت‌ها"
      ],
      [
       "cascade-rows",
       "آبشاری از راست"
      ],
      [
       "timeline-rail",
       "خط راهنمای عمودی"
      ],
      [
       "pill-grid",
       "شبکه مدرن"
      ],
      [
       "spotlight-focus",
       "تأکید نوری روی مورد"
      ],
      [
       "minimal-clean",
       "ورود نرم و تمیز"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "title": "سه سؤالِ قبل از کوتاه اومدن",
    "items": [
     "کی زیر فشاره و کی داره از بقیه خرج می‌کنه؟",
     "اولین بارشه یا تبدیل به عادت شده؟",
     "پناه و اهرم داری یا واقعاً ~گروگانِ بقایی؟~"
    ],
    "layout": "SLIDE"
   },
   "order": 40,
   "version": 1
  },
  "css": "../templates/bullet_list/template.css"
 },
 {
  "name": "guest_card",
  "js": "../templates/guest_card/template.js",
  "schema": {
   "name": "guest_card",
   "aliases": [
    "guest-card",
    "معرفی-مهمان-کارت",
    "کارت-مهمان"
   ],
   "order": 40,
   "category": "پادکست و گفتگو (Podcast & Talk)",
   "label": "کارت معرفی مهمان (Guest Card)",
   "description": "کارت معرفی مهمان پادکست یا گفتگوی زنده با عکس/آواتار، سمت، سوابق و نوار تأکید متحرک",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب قسمت (Episode Tag)",
     "type": "text",
     "editable": true
    },
    {
     "key": "name",
     "label": "نام مهمان (Guest Name)",
     "type": "text",
     "editable": true
    },
    {
     "key": "role",
     "label": "سمت / تخصص (Role)",
     "type": "text",
     "editable": true
    },
    {
     "key": "bio",
     "label": "معرفی کوتاه (Bio)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "credentials",
     "label": "سوابق کلیدی (هر خط یک مورد)",
     "type": "list"
    },
    {
     "key": "avatar",
     "label": "تصویر مهمان (اختیاری)",
     "type": "image"
    }
   ],
   "example": {
    "eyebrow": "مهمان قسمت ۴۲",
    "name": "دکتر *آرش کاظمی*",
    "role": "پژوهشگر اقتصاد رفتاری و طراحی سیاست عمومی",
    "bio": "نویسندهٔ سه کتاب دربارهٔ تصمیم‌گیری جمعی و مدرس تحلیل داده در رسانه‌های مستقل.",
    "credentials": [
     "دکتری اقتصاد رفتاری و نظریه بازی‌ها",
     "مدیر آزمایشگاه تحلیل رسانه‌های دیجیتال",
     "مشاور ارشد مستندهای داده‌محور"
    ]
   }
  }
 },
 {
  "name": "timeline_track",
  "js": "../templates/timeline_track/template.js",
  "schema": {
   "name": "timeline_track",
   "label": "Timeline track (camera dolly along the years)",
   "aliases": [
    "timeline-track",
    "timeline_v2",
    "history_track",
    "خط_زمان"
   ],
   "category": "story",
   "order": 40,
   "version": 2,
   "description": "خط زمان با حرکت دوربین · Events pop on a time track on their words; the accent line draws to the newest event and the camera dollies so it stays in frame (reading direction: right → left in Persian). Optional photos and a final pull-back overview.",
   "fields": [
    {
     "key": "events",
     "label": "events [{date, title, text, image, at}]",
     "type": "list",
     "required": true,
     "max_items": 10
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true
    },
    {
     "key": "current",
     "label": "highlighted event (1-based)",
     "type": "number",
     "min": 0,
     "max": 10
    },
    {
     "key": "overview",
     "label": "pull back to the whole track at the end",
     "type": "select",
     "options": [
      [
       "false",
       "no"
      ],
      [
       "true",
       "yes"
      ]
     ],
     "default": "false"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text"
    },
    {
     "key": "image",
     "label": "backdrop photo (dimmed ≤ 0.55; default: the chapter picture)",
     "type": "image"
    }
   ],
   "example": {
    "template": "timeline_track",
    "say": "در ۱۹۵۱ آزمایش اَش انجام شد. در ۱۹۵۹ گافمن کتابش را نوشت. و در ۲۰۰۸ فلین و لیک عدد را اندازه گرفتند. سال ۲۰۱۵ تکرار آزمایش شکست خورد.",
    "eyebrow": "۷۰ سال پژوهش",
    "title": "از *اَش* تا امروز",
    "current": 3,
    "events": [
     {
      "date": "1951",
      "title": "آزمایش خطوط اَش",
      "text": "۳۶٫۸٪ پاسخ‌ها اشتباه بود",
      "at": "۱۹۵۱"
     },
     {
      "date": "1959",
      "title": "گافمن: زندگی روی صحنه",
      "text": "ما همیشه در حال اجرا هستیم",
      "at": "۱۹۵۹"
     },
     {
      "date": "2008",
      "title": "فلین و لیک",
      "text": "حدس ۷٫۲ نفر، واقعیت ۲٫۳",
      "at": "۲۰۰۸"
     },
     {
      "date": "2015",
      "title": "تکرار آنلاین",
      "text": "نتیجه تکرار نشد",
      "at": "۲۰۱۵"
     }
    ]
   }
  }
 },
 {
  "name": "chapter_card",
  "js": "../templates/chapter_card/template.js",
  "schema": {
   "name": "chapter_card",
   "aliases": [
    "chapter-card",
    "کارت-فصل",
    "بخش-پادکست"
   ],
   "order": 41,
   "category": "پادکست و گفتگو (Podcast & Talk)",
   "label": "کارت فصل و بخش‌بندی (Chapter Card)",
   "description": "بازکنندهٔ تمیز هر فصل از پادکست یا مستند با شماره فصل بزرگ، رسم خط هندسی و زمان بخش",
   "fields": [
    {
     "key": "prefix",
     "label": "Label before the number (CHAPTER / FORCE / PART)",
     "label_fa": "برچسب قبل از شماره (فصل / بخش)",
     "type": "text"
    },
    {
     "key": "number",
     "label": "شماره فصل (Chapter #)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان فصل (Chapter Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "subtitle",
     "label": "توضیح کوتاه (Subtitle)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "timestamp",
     "label": "زمان شروع / مدت (Timestamp)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "number": "۰۳",
    "title": "چرا *انگیزه‌های پنهان* همه‌چیز را عوض می‌کنند؟",
    "subtitle": "نگاهی به سه آزمایش واقعی در اقتصاد رفتاری و سیاست‌گذاری عمومی",
    "timestamp": "۱۲:۴۰ — بخش سوم"
   }
  }
 },
 {
  "name": "bar_race",
  "js": "../templates/bar_race/template.js",
  "schema": {
   "name": "bar_race",
   "aliases": [
    "bar-race",
    "مسابقه-میله",
    "نمودار-مسابقه‌ای"
   ],
   "order": 42,
   "category": "داده و نمودار (Data & Charts)",
   "label": "نمودار مسابقه میله‌ای (Bar Race)",
   "description": "رقابت پویا و کاملاً قطعی میله‌ها در طول زمان با جابه‌جایی روان رتبه و شمارشگر دوره",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان نمودار (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "suffix",
     "label": "واحد / پسوند (Unit)",
     "type": "text",
     "editable": true
    },
    {
     "key": "frames",
     "label": "دوره‌های زمانی (JSON)",
     "type": "series"
    },
    {
     "key": "source",
     "label": "منبع (Source)",
     "type": "text"
    }
   ],
   "example": {
    "eyebrow": "روند پنج‌ساله",
    "title": "مسابقه رشد *سهم پلتفرم‌های ویدیویی*",
    "suffix": " میلیون",
    "frames": [
     {
      "period": "۱۳۹۹",
      "values": {
       "یوتیوب": 48,
       "اینستاگرام": 42,
       "آپارات": 28,
       "تیک‌تاک": 18,
       "تلگرام": 34
      }
     },
     {
      "period": "۱۴۰۱",
      "values": {
       "یوتیوب": 68,
       "اینستاگرام": 64,
       "آپارات": 39,
       "تیک‌تاک": 54,
       "تلگرام": 45
      }
     },
     {
      "period": "۱۴۰۳",
      "values": {
       "یوتیوب": 92,
       "اینستاگرام": 81,
       "آپارات": 48,
       "تیک‌تاک": 88,
       "تلگرام": 58
      }
     }
    ],
    "source": "گزارش تحلیلی استودیو · ۱۴۰۴"
   }
  }
 },
 {
  "name": "donut_chart",
  "js": "../templates/donut_chart/template.js",
  "schema": {
   "name": "donut_chart",
   "aliases": [
    "donut",
    "pie-chart",
    "نمودار-دونات",
    "نمودار-دایره‌ای"
   ],
   "order": 43,
   "category": "داده و نمودار (Data & Charts)",
   "label": "نمودار دونات و دایره‌ای (Donut / Pie)",
   "description": "نمایش سهم‌بندی درصدی با رسم حلقه‌های SVG، شمارشگر عدد میانی و کارت‌های راهنما در سه فرمت",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان نمودار (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "center_label",
     "label": "برچسب مرکز حلقه (Center Label)",
     "type": "text",
     "editable": true
    },
    {
     "key": "suffix",
     "label": "پسوند عدد مرکز (Suffix)",
     "type": "text",
     "editable": true
    },
    {
     "key": "data",
     "label": "بخش‌ها (برچسب، مقدار، رنگ)",
     "type": "table",
     "columns": [
      [
       "label",
       "عنوان"
      ],
      [
       "value",
       "مقدار"
      ],
      [
       "color",
       "رنگ"
      ]
     ]
    },
    {
     "key": "pie",
     "label": "حالت دایره کامل (Pie)",
     "type": "boolean"
    }
   ],
   "example": {
    "eyebrow": "ترکیب بودجه تولید",
    "title": "سهم هر بخش در *ساخت یک ویدیوی تحلیلی*",
    "center_label": "کل زمان",
    "suffix": " ساعت",
    "data": [
     {
      "label": "پژوهش و راستی‌آزمایی",
      "value": 42,
      "color": "accent"
     },
     {
      "label": "نگارش فیلمنامه",
      "value": 24,
      "color": "#38BDF8"
     },
     {
      "label": "موشن‌گرافیک و تدوین",
      "value": 22,
      "color": "good"
     },
     {
      "label": "صداگذاری و میکس",
      "value": 12,
      "color": "danger"
     }
    ],
    "pie": false
   }
  }
 },
 {
  "name": "map_choropleth",
  "js": "../templates/map_choropleth/template.js",
  "schema": {
   "name": "map_choropleth",
   "aliases": [
    "choropleth",
    "نقشه-آماری",
    "نقشه-پراکندگی"
   ],
   "order": 44,
   "category": "داده و نمودار (Data & Charts)",
   "label": "نقشه آماری آفلاین (Map Choropleth)",
   "description": "نقشهٔ برداری کاملاً آفلاین با رنگ‌بندی شدت داده‌ها بر اساس مناطق، پین‌های متحرک و پشتیبانی از دوربین نقشه",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر نقشه (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "caption",
     "label": "توضیح پایین نقشه (Caption)",
     "type": "text",
     "editable": true
    },
    {
     "key": "suffix",
     "label": "پسوند اعداد (Suffix)",
     "type": "text",
     "editable": true
    },
    {
     "key": "regions",
     "label": "مقادیر مناطق (JSON)",
     "type": "series"
    },
    {
     "key": "color",
     "label": "رنگ شاخص",
     "type": "select",
     "options": [
      "accent",
      "danger",
      "good",
      "#38BDF8"
     ]
    }
   ],
   "example": {
    "eyebrow": "نمای جغرافیایی داده",
    "title": "شاخص *رشد تولید محتوای مستقل* در مناطق جهان",
    "caption": "مناطق پررنگ‌تر سهم رشد بالاتری در سال گذشته ثبت کرده‌اند.",
    "suffix": "٪",
    "color": "accent",
    "regions": {
     "middle_east": {
      "label": "خاورمیانه",
      "value": 84
     },
     "europe": {
      "label": "اروپا",
      "value": 68
     },
     "asia": {
      "label": "آسیا",
      "value": 92
     },
     "north_america": {
      "label": "آمریکای شمالی",
      "value": 76
     }
    }
   }
  }
 },
 {
  "name": "polaroid_wall",
  "js": "../templates/polaroid_wall/template.js",
  "schema": {
   "name": "polaroid_wall",
   "aliases": [
    "polaroid",
    "دیوار-عکس",
    "پولاروید"
   ],
   "order": 45,
   "category": "روایی و تحریریه (Story & Editorial)",
   "label": "دیوار عکس پولاروید (Polaroid Wall)",
   "description": "نمایش ۳ قاب عکس پولاروید با چسب کاغذی، زاویهٔ چرخش قطعی، زیرنویس و عمق پارالاکس",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب آرشیو (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر روایت (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "caption1",
     "label": "زیرنویس عکس ۱",
     "type": "text",
     "editable": true
    },
    {
     "key": "caption2",
     "label": "زیرنویس عکس ۲",
     "type": "text",
     "editable": true
    },
    {
     "key": "caption3",
     "label": "زیرنویس عکس ۳",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo1",
     "label": "عکس ۱",
     "type": "image"
    },
    {
     "key": "photo2",
     "label": "عکس ۲",
     "type": "image"
    },
    {
     "key": "photo3",
     "label": "عکس ۳",
     "type": "image"
    }
   ],
   "example": {
    "eyebrow": "آرشیو مستند",
    "title": "سه قاب که *روند تغییر شهر* را ثبت کرد",
    "caption1": "آزمایشگاه اقتصادی · ۱۳۷۸",
    "caption2": "استودیو ضبط مستقل · ۱۳۹۶",
    "caption3": "نقشهٔ ارتباطات امروز · ۱۴۰۴",
    "photo1": "/assets/economic-lab.jpg",
    "photo2": "/assets/podcast-studio-mic.jpg",
    "photo3": "/assets/vintage-globe.jpg"
   }
  }
 },
 {
  "name": "top_countdown",
  "js": "../templates/top_countdown/template.js",
  "schema": {
   "name": "top_countdown",
   "label": "Top-N countdown / ranked list (rank slam + hidden ladder)",
   "aliases": [
    "top_n",
    "ranking",
    "countdown_list",
    "رتبه_بندی"
   ],
   "category": "list",
   "order": 45,
   "version": 2,
   "description": "شمارش معکوس رتبه‌ها · reveal: a giant rank numeral slams in, the item's photo and title land, and the side ladder flips that rank from ? to its name (higher ranks stay hidden = open loop to #1). list: rows build from #N up to #1, #1 lands last with a glow.",
   "fields": [
    {
     "key": "items",
     "label": "items in rank order (#1 first) [{text, sub, image}]",
     "type": "list",
     "required": true,
     "max_items": 10
    },
    {
     "key": "current",
     "label": "rank revealed in this beat (reveal mode)",
     "type": "number",
     "min": 1,
     "max": 10
    },
    {
     "key": "mode",
     "label": "mode",
     "type": "select",
     "options": [
      [
       "reveal",
       "reveal one rank"
      ],
      [
       "list",
       "whole list"
      ]
     ],
     "default": "reveal"
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "image",
     "label": "background photo",
     "type": "image"
    }
   ],
   "example": {
    "template": "top_countdown",
    "say": "رتبهٔ سوم: کافئین بعد از ساعت دو بعدازظهر. بیشتر از آنچه فکر می‌کنی خوابت را می‌خورد.",
    "title": "۵ دشمن پنهان خواب",
    "current": 3,
    "items": [
     {
      "text": "گوشی در تخت"
     },
     {
      "text": "نور سفید شب"
     },
     {
      "text": "کافئین بعد از ساعت ۲",
      "sub": "نیمه‌عمر کافئین حدود ۵ ساعت است.",
      "image": "../assets/coffee-counter-pour.jpg"
     },
     {
      "text": "شام دیروقت"
     },
     {
      "text": "اتاق گرم"
     }
    ]
   }
  }
 },
 {
  "name": "mascot_pip",
  "js": "../templates/mascot_pip/template.js",
  "schema": {
   "name": "mascot_pip",
   "aliases": [
    "mascot-pip",
    "عروسک-تصویر-در-تصویر",
    "مجری-گوشه"
   ],
   "order": 46,
   "category": "عروسک و مجری (Puppet & Mascot)",
   "label": "اسلاید + عروسک تصویر در تصویر (Mascot PiP)",
   "description": "اسلاید تحلیلی کامل همراه با قاب تصویر در تصویر عروسک عقاب قرمز (یا ۵ شخصیت) همگام با صدا و لحن",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر اسلاید (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "body",
     "label": "توضیح اصلی (Body)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "bullets",
     "label": "نکات کلیدی (هر خط یک مورد)",
     "type": "list"
    },
    {
     "key": "pip_corner",
     "label": "گوشهٔ قاب عروسک",
     "type": "select",
     "options": [
      "bottom-left",
      "bottom-right",
      "top-left",
      "top-right"
     ]
    },
    {
     "key": "expression",
     "label": "حالت چهره عروسک",
     "type": "select",
     "options": [
      "neutral",
      "happy",
      "smug",
      "shocked",
      "annoyed",
      "thinking",
      "excited"
     ]
    },
    {
     "key": "say",
     "label": "متن گفتار عروسک (Say)",
     "type": "textarea",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "توضیح زنده با مجری",
    "title": "چگونه *طراحی حرکت* پیام ویدیو را شفاف می‌کند؟",
    "body": "وقتی عروسک در گوشهٔ تصویر با ریتم صدای شما واکنش نشان می‌دهد، مخاطب هم اسلاید را می‌خواند و هم ارتباط عاطفی می‌گیرد.",
    "bullets": [
     "واکنش زندهٔ ابرو، سر و منقار به لحن صدا",
     "قاب تصویر در تصویر قابل جابه‌جایی در ۴ گوشه",
     "سازگار با سه فرمت افقی، عمودی و مربعی"
    ],
    "pip_corner": "bottom-left",
    "expression": "happy",
    "say": "وقتی عروسک کنار اسلاید توضیح می‌دهد، مخاطب تا آخر ویدیو همراه می‌ماند."
   }
  }
 },
 {
  "name": "flowchart",
  "js": "../templates/flowchart/template.js",
  "schema": {
   "name": "flowchart",
   "aliases": [
    "process-flow",
    "فلوچارت",
    "دیاگرام-فرآیند"
   ],
   "order": 47,
   "category": "دیاگرام و نقشه مفهومی (Diagrams)",
   "label": "فلوچارت و دیاگرام فرآیند (Flowchart)",
   "description": "دیاگرام گام‌به‌گام با کارت‌های متصل و فلش‌های متحرک SVG که هنگام توضیح یکی‌یکی ظاهر می‌شوند",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان دیاگرام (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "nodes",
     "label": "مراحل فلوچارت (هر خط: عنوان | توضیح کوتاه)",
     "type": "list",
     "editable": true
    },
    {
     "key": "conclusion",
     "label": "نتیجه نهایی (Outcome)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "معماری تصمیم‌گیری",
    "title": "مسیر تبدیل یک ایده خام به *ویدیوی حرفه‌ای*",
    "nodes": [
     "پژوهش و یادداشت | جمع‌آوری داده‌ها و منابع معتبر",
     "ساختار روایت | چیدن قلاب، تنه اصلی و جمع‌بندی",
     "طراحی صحنه | انتخاب قالب، دیاگرام و سرعت آرام",
     "تدوین و صدا | همگام‌سازی گام‌به‌گام با لحن گوینده"
    ],
    "conclusion": "خروجی نهایی: روایت شفاف، آرام و ماندگار در ذهن مخاطب"
   }
  }
 },
 {
  "name": "funnel_diagram",
  "js": "../templates/funnel_diagram/template.js",
  "schema": {
   "name": "funnel_diagram",
   "aliases": [
    "funnel",
    "قیف-تبدیل",
    "قیف"
   ],
   "order": 48,
   "category": "دیاگرام و نقشه مفهومی (Diagrams)",
   "label": "قیف مراحل و تبدیل (Funnel Diagram)",
   "description": "قیف لایه‌لایه با درصد و توضیح که از بالا به پایین یکی‌یکی باز می‌شود",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "stages",
     "label": "لایه‌های قیف (هر خط: عنوان | مقدار | توضیح)",
     "type": "list",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "تحلیل مسیر مخاطب",
    "title": "از *بازدید اول* تا مخاطب وفادار",
    "stages": [
     "بازدیدکنندگان صفحه | ۱۰۰٪ | آشنایی اولیه با عنوان و کاور",
     "تماشای ۳۰ ثانیه اول | ۶۴٪ | عبور از قلاب ابتدایی ویدیو",
     "تماشای تا پایان | ۳۸٪ | درگیر شدن با روایت گام‌به‌گام",
     "عضویت و بازگشت | ۱۴٪ | تبدیل شدن به دنبال‌کننده دائمی"
    ]
   }
  }
 },
 {
  "name": "mind_map",
  "js": "../templates/mind_map/template.js",
  "schema": {
   "name": "mind_map",
   "aliases": [
    "mindmap",
    "نقشه-ذهنی",
    "درخت-مفهومی"
   ],
   "order": 49,
   "category": "دیاگرام و نقشه مفهومی (Diagrams)",
   "label": "نقشه ذهنی (Mind Map)",
   "description": "هسته مرکزی با شاخه‌های منحنی SVG و کارت‌های مفهومی که گام‌به‌گام اطراف موضوع اصلی باز می‌شوند",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "center",
     "label": "مفهوم مرکزی (Center Hub)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "branches",
     "label": "شاخه‌ها (هر خط: عنوان شاخه | زیرتوضیح)",
     "type": "list",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "نقشه مفهومی",
    "center": "تولید محتوای ماندگار",
    "branches": [
     "پژوهش عمیق | داده و مثال واقعی",
     "ریتم آرام | فرصت فهم برای بیننده",
     "بصری‌سازی | دیاگرام به‌جای دیوار متن",
     "صدای شفاف | لحن طبیعی و پرانرژی"
    ]
   }
  }
 },
 {
  "name": "line_chart",
  "js": "../templates/line_chart/template.js",
  "schema": {
   "name": "line_chart",
   "label": "نمودار خطی",
   "description": "یک یا چند خط که از چپ به راست کشیده می‌شوند، با برچسب در انتهای هر خط و خط‌چین‌های رویداد.",
   "aliases": [
    "line-chart",
    "line",
    "نمودار خطی",
    "خطی"
   ],
   "category": "نمودار",
   "fields": [
    {
     "key": "title",
     "label": "عنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "subtitle",
     "label": "زیرعنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "series",
     "label": "خط‌ها: «اسم: عدد، عدد، …» هر خط یک سطر",
     "type": "series",
     "editable": true
    },
    {
     "key": "x_labels",
     "label": "برچسب محور افقی (مثل: ۱=هفته ۱، ۵=هفته ۵)",
     "type": "text",
     "editable": false
    },
    {
     "key": "vlines",
     "label": "خط‌چین رویداد (مثل: ۵=شروع جریمه)",
     "type": "text",
     "editable": false
    },
    {
     "key": "suffix",
     "label": "واحد محور عمودی (مثل ٪)",
     "type": "text",
     "editable": false
    },
    {
     "key": "ymax",
     "label": "سقف محور عمودی",
     "type": "number",
     "editable": false
    },
    {
     "key": "badge",
     "label": "برچسب کوتاه کنار عنوان (مثل: نمودار مفهومی)",
     "type": "text",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "sweep-trace",
       "کشش پیوسته خط"
      ],
      [
       "editorial-curve",
       "منحنی تحریریه"
      ],
      [
       "marker-pop",
       "پرش نقطه‌ها"
      ],
      [
       "glow-path",
       "خط نورانی"
      ],
      [
       "split-axis",
       "محورهای پویا"
      ],
      [
       "minimal-trace",
       "رسم مینیمال"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "title": "سهم همکاری در هر دور بازی",
    "series": "با تنبیه: 13.5, 15.5, 16.5, 17.2, 17.6, 17.9, 18.2, 18.4, 18.5, 18.2\nبدون تنبیه: 10, 9.4, 8.9, 8.5, 8.1, 7.7, 7.2, 6.5, 5.5, 3.2",
    "ymax": 20,
    "source": "Fehr & Gächter, 2000 (AER)",
    "layout": "SLIDE"
   },
   "order": 50,
   "version": 1
  }
 },
 {
  "name": "venn_diagram",
  "js": "../templates/venn_diagram/template.js",
  "schema": {
   "name": "venn_diagram",
   "aliases": [
    "venn",
    "دیاگرام-ون",
    "نقطه-اشتراک"
   ],
   "order": 50,
   "category": "دیاگرام و نقشه مفهومی (Diagrams)",
   "label": "دیاگرام ون و نقطه اشتراک (Venn Diagram)",
   "description": "نمایش هم‌پوشانی دو یا سه مفهوم کلیدی و برجسته‌سازی نقطه اشتراک به صورت گام‌به‌گام",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "circle_a",
     "label": "دایره اول (عنوان | توضیح)",
     "type": "text",
     "editable": true
    },
    {
     "key": "circle_b",
     "label": "دایره دوم (عنوان | توضیح)",
     "type": "text",
     "editable": true
    },
    {
     "key": "circle_c",
     "label": "دایره سوم اختیاری (عنوان | توضیح)",
     "type": "text",
     "editable": true
    },
    {
     "key": "overlap",
     "label": "نقطه اشتراک مرکزی (Intersection)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "هم‌پوشانی مهارت‌ها",
    "title": "نقطه طلایی *روایت بصری موفق*",
    "circle_a": "داده و منطق | استدلال دقیق و مستند",
    "circle_b": "داستان و احساس | درگیری ذهنی مخاطب",
    "circle_c": "طراحی و ریتم | گرافیک تمیز و سرعت آرام",
    "overlap": "تأثیر ماندگار"
   }
  }
 },
 {
  "name": "versus_split",
  "js": "../templates/versus_split/template.js",
  "schema": {
   "name": "versus_split",
   "label": "Versus split (VS slam, stat rows, winner)",
   "aliases": [
    "versus",
    "vs",
    "head_to_head",
    "مقایسه_رو_در_رو"
   ],
   "category": "compare",
   "order": 50,
   "version": 2,
   "description": "مقایسهٔ رو در رو · Two angled photo panels slam in from opposite edges, a VS badge hits the seam with a flash + shake, stat rows grow bars outward from the centre, and the loser greys out when the winner is named.",
   "fields": [
    {
     "key": "a_title",
     "label": "side A title (reading-start side)",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 28
    },
    {
     "key": "b_title",
     "label": "side B title",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 28
    },
    {
     "key": "a_sub",
     "label": "side A subtitle",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "b_sub",
     "label": "side B subtitle",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "a_image",
     "label": "side A photo",
     "type": "image"
    },
    {
     "key": "b_image",
     "label": "side B photo",
     "type": "image"
    },
    {
     "key": "rows",
     "label": "stat rows [{label, a, b, better}]",
     "type": "list",
     "max_items": 4
    },
    {
     "key": "winner",
     "label": "winner",
     "type": "select",
     "options": [
      [
       "",
       "none"
      ],
      [
       "a",
       "A"
      ],
      [
       "b",
       "B"
      ]
     ]
    },
    {
     "key": "winner_at",
     "label": "word of say that names the winner",
     "type": "text"
    },
    {
     "key": "winner_label",
     "label": "winner chip text",
     "type": "text"
    },
    {
     "key": "vs_text",
     "label": "badge text (default VS)",
     "type": "text"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text"
    }
   ],
   "example": {
    "template": "versus_split",
    "say": "قهوه در برابر چای. کافئین، قیمت و خواب را مقایسه کنیم. برندهٔ این دور؟ چای.",
    "a_title": "قهوه",
    "a_sub": "انرژی سریع",
    "b_title": "چای",
    "b_sub": "آرام و طولانی",
    "a_image": "../assets/coffee-counter-pour.jpg",
    "b_image": "../assets/tea-ritual.jpg",
    "rows": [
     {
      "label": "کافئین (میلی‌گرم)",
      "a": 95,
      "b": 47
     },
     {
      "label": "اثر بر خواب",
      "a": 8,
      "b": 3,
      "better": "b"
     },
     {
      "label": "قیمت هر فنجان",
      "a": 40,
      "b": 12,
      "better": "b"
     }
    ],
    "winner": "b",
    "winner_at": "چای"
   }
  }
 },
 {
  "name": "pyramid_hierarchy",
  "js": "../templates/pyramid_hierarchy/template.js",
  "schema": {
   "name": "pyramid_hierarchy",
   "aliases": [
    "pyramid",
    "هرم",
    "هرم-اولویت"
   ],
   "order": 51,
   "category": "دیاگرام و نقشه مفهومی (Diagrams)",
   "label": "هرم سطوح و اولویت (Pyramid Hierarchy)",
   "description": "هرم طبقاتی با نمایش گام‌به‌گام از پایه به قله به همراه توضیح هر طبقه",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان هرم (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "tiers",
     "label": "طبقات هرم از قله به پایه (هر خط: عنوان | توضیح)",
     "type": "list",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "مدل اولویت‌بندی",
    "title": "هرم *تسلط عمیق* در یادگیری",
    "tiers": [
     "آموزش به دیگران | بالاترین سطح درک و تثبیت",
     "ساخت پروژه واقعی | تمرین عملی در دنیای واقعی",
     "تمرین فعال و آزمون | بازیابی اطلاعات از حافظه",
     "مطالعه و شنیدن | پایهٔ اولیه دریافت مفاهیم"
    ]
   }
  }
 },
 {
  "name": "cycle_diagram",
  "js": "../templates/cycle_diagram/template.js",
  "schema": {
   "name": "cycle_diagram",
   "aliases": [
    "cycle",
    "feedback-loop",
    "چرخه",
    "حلقه-بازخورد"
   ],
   "order": 52,
   "category": "دیاگرام و نقشه مفهومی (Diagrams)",
   "label": "چرخه و حلقه بازخورد (Cycle Diagram)",
   "description": "چرخه دایره‌ای با کمان‌های SVG و مراحل شماره‌دار که به‌نوبت یکی‌یکی روشن و توضیح داده می‌شوند",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان چرخه (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "center_label",
     "label": "برچسب مرکز حلقه (Center)",
     "type": "text",
     "editable": true
    },
    {
     "key": "steps",
     "label": "مراحل چرخه (هر خط: عنوان | توضیح کوتاه)",
     "type": "list",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "حلقه رشد مداوم",
    "title": "چرخه *عادت‌های پایدار*",
    "center_label": "چرخه عادت",
    "steps": [
     "نشانه (Cue) | محرک شروع رفتار در محیط",
     "اشتیاق (Craving) | انگیزه ذهنی برای تغییر حس",
     "پاسخ (Response) | انجام دادن عمل واقعی",
     "پاداش (Reward) | تثبیت رفتار در مغز"
    ]
   }
  }
 },
 {
  "name": "passage_highlight",
  "js": "../templates/passage_highlight/template.js",
  "schema": {
   "name": "passage_highlight",
   "aliases": [
    "passage",
    "annotated-passage",
    "متن-تحلیلی",
    "هایلایت-متن"
   ],
   "order": 53,
   "category": "متن، مقاله و آموزش (Passages & Reading)",
   "label": "متن و هایلایت جمله‌به‌جمله (Passage Highlight)",
   "description": "نمایش یک پاراگراف یا بریده مقاله که جملات کلیدی آن یکی‌یکی با ماژیک هایلایت و یادداشت حاشیه توضیح داده می‌شوند",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب منبع یا فصل (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر متن (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "sentences",
     "label": "جملات متن (هر خط یک جمله؛ برای هایلایت با ! شروع کنید)",
     "type": "list",
     "editable": true
    },
    {
     "key": "takeaway",
     "label": "یادداشت تحلیلی حاشیه (Margin Note)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "citation",
     "label": "مرجع و سال (Citation)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "تحلیل متن · مطالعه موردی",
    "title": "چرا *ریتم آرام* درک مخاطب را دو برابر می‌کند؟",
    "sentences": [
     "بسیاری از ویدیوهای امروزی تمام اطلاعات را در یک ثانیه روی صفحه می‌ریزند.",
     "!وقتی هر نکته هم‌زمان با کلام گوینده و به‌آرامی ظاهر می‌شود، مغز فرصت پردازش پیدا می‌کند.",
     "نتیجه این رویکرد، کاهش خستگی چشم و افزایش چشمگیر ماندگاری پیام است."
    ],
    "takeaway": "نکته تدوین: بین هر مورد تازه حداقل ۰.۸ تا ۱.۲ ثانیه فضای تنفس بگذارید.",
    "citation": "پژوهش شناختی رسانه · فصل ۴"
   }
  }
 },
 {
  "name": "convey_english",
  "js": "../templates/convey_english/template.js",
  "schema": {
   "name": "convey_english",
   "aliases": [
    "english-expression",
    "english-passage",
    "آموزش-انگلیسی",
    "عبارت-انگلیسی"
   ],
   "order": 54,
   "category": "متن، مقاله و آموزش (Passages & Reading)",
   "label": "آموزش عبارت و مفهوم انگلیسی (Convey English)",
   "description": "قالب تخصصی آموزش زبان و ترجمه مفهومی انگلیسی به فارسی: جمله انگلیسی + آوانگاری + ترجمه طبیعی + نکات ظریف و مثال که گام‌به‌گام یکی‌یکی باز می‌شوند",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب درس (Lesson Tag)",
     "type": "text",
     "editable": true
    },
    {
     "key": "english",
     "label": "عبارت یا جمله انگلیسی (English Phrase)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "ipa",
     "label": "تلفظ و تکیه (Pronunciation / IPA)",
     "type": "text",
     "editable": true
    },
    {
     "key": "natural_fa",
     "label": "معنای طبیعی و روان فارسی (Natural Meaning)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "literal_fa",
     "label": "ترجمه تحت‌اللفظی / ساختار (Literal Breakdown)",
     "type": "text",
     "editable": true
    },
    {
     "key": "nuances",
     "label": "نکات ظریف و کاربردی (هر خط یک نکته)",
     "type": "list",
     "editable": true
    },
    {
     "key": "example_en",
     "label": "مثال کاربردی انگلیسی (Example EN)",
     "type": "text",
     "editable": true
    },
    {
     "key": "example_fa",
     "label": "ترجمه مثال فارسی (Example FA)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "English in Context · آموزش مفهومی",
    "english": "Read between the lines",
    "ipa": "/riːd bɪˈtwiːn ðə laɪnz/ · Stress on BETWEEN & LINES",
    "natural_fa": "درک منظور پنهانِ پشت کلمات؛ فهمیدن چیزی که مستقیم گفته نشده",
    "literal_fa": "تحت‌اللفظی: خواندنِ بینِ خطوط",
    "nuances": [
     "لحن طبیعی و پرکاربرد در مکالمه، مصاحبه و مقاله",
     "معمولاً وقتی استفاده می‌شود که گوینده حرف اصلی را غیرمستقیم زده است",
     "معادل فارسی نزدیک: «از لابه‌لای حرف‌ها فهمیدن»"
    ],
    "example_en": "He said the project was fine, but reading between the lines, he wasn't happy.",
    "example_fa": "گفت پروژه خوب است، اما از لابه‌لای حرف‌هایش معلوم بود راضی نیست."
   }
  }
 },
 {
  "name": "ec_phrase_hero",
  "js": "../templates/ec_phrase_hero/template.js",
  "schema": {
   "name": "ec_phrase_hero",
   "label": "English Convey · phrase hero (IPA + stress dots + syllable bounce)",
   "aliases": [
    "phrase_hero",
    "english_phrase_hero",
    "عبارت_انگلیسی"
   ],
   "category": "english-convey",
   "order": 55,
   "version": 2,
   "description": "کارت قهرمان عبارت انگلیسی · The English phrase pops in word by word on the narration, the IPA line types in, the syllables land as chips with stress dots (big accent dot = stressed), a ball bounces across them on stress_at (the stressed syllable jumps and rings) and the natural Persian meaning wipes in right-to-left on meaning_at.",
   "fields": [
    {
     "key": "phrase",
     "label": "the English phrase (*accent* a word)",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 40
    },
    {
     "key": "ipa",
     "label": "IPA, e.g. /ˌbreɪk ðə ˈaɪs/ (ˈ = primary stress)",
     "type": "text",
     "editable": true
    },
    {
     "key": "syllables",
     "label": "syllables, stressed in CAPS: break · the · ICE",
     "type": "text",
     "editable": true
    },
    {
     "key": "meaning_fa",
     "label": "natural meaning (Persian)",
     "type": "textarea",
     "editable": true,
     "max_len": 90
    },
    {
     "key": "pos",
     "label": "part of speech chip, e.g. idiom · اصطلاح",
     "type": "text",
     "editable": true
    },
    {
     "key": "level",
     "label": "CEFR level chip (A1–C2)",
     "type": "text",
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "stress_at",
     "label": "word of say that starts the syllable bounce",
     "type": "text"
    },
    {
     "key": "meaning_at",
     "label": "word of say that reveals the meaning",
     "type": "text"
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_phrase_hero",
    "say": "عبارت امروز: break the ice. تکیه روی آخرین بخش است، ice. یعنی شکستن سکوت اول آشنایی.",
    "phrase": "break the *ice*",
    "ipa": "/ˌbreɪk ði ˈaɪs/",
    "syllables": "break · the · ICE",
    "meaning_fa": "شکستنِ سکوتِ اولِ آشنایی؛ «یخِ جمع را آب کردن»",
    "pos": "idiom · اصطلاح",
    "level": "B1",
    "stress_at": "تکیه",
    "meaning_at": "یعنی",
    "image": "../assets/cafe-friends.jpg"
   }
  }
 },
 {
  "name": "ec_say_dont_say",
  "js": "../templates/ec_say_dont_say/template.js",
  "schema": {
   "name": "ec_say_dont_say",
   "label": "English Convey · Don't say / Say (learner vs native)",
   "aliases": [
    "say_dont_say",
    "dont_say_say",
    "نگو_بگو"
   ],
   "category": "english-convey",
   "order": 56,
   "version": 2,
   "description": "نگو / بگو · The \"Don't say\" card lands first with the learner sentence, a red strike draws through it and the card sinks; on reveal_at the \"Say\" card springs in, its check draws, a sheen sweeps and the native line glows. Each card can carry a one-line Persian note.",
   "fields": [
    {
     "key": "wrong",
     "label": "what learners say (English)",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 60
    },
    {
     "key": "right",
     "label": "what natives say (English, *accent* the key words)",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 60
    },
    {
     "key": "wrong_note",
     "label": "why it sounds off (Persian, one line)",
     "type": "text",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "right_note",
     "label": "when natives use it (Persian, one line)",
     "type": "text",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "title",
     "label": "headline above the cards",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "reveal_at",
     "label": "word of say that brings in the Say card",
     "type": "text"
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_say_dont_say",
    "say": "خیلی‌ها برای سلام می‌گویند How do you do. اما امروز یک انگلیسی‌زبان معمولاً می‌گوید: How's it going?",
    "wrong": "How do you do?",
    "right": "*How's it going?*",
    "wrong_note": "خیلی رسمی و قدیمی؛ در مهمانی عجیب به نظر می‌رسد",
    "right_note": "دوستانه و طبیعی؛ جواب: Pretty good, you?",
    "reveal_at": "معمولاً"
   }
  }
 },
 {
  "name": "pull_quote",
  "js": "../templates/pull_quote/template.js",
  "schema": {
   "name": "pull_quote",
   "aliases": [
    "editorial-quote",
    "نقل-قول-مجله‌ای",
    "جمله-ماندگار"
   ],
   "order": 56,
   "category": "متن، مقاله و آموزش (Passages & Reading)",
   "label": "نقل‌قول مجله‌ای و سینمایی (Editorial Pull-Quote)",
   "description": "نقل‌قول بزرگ تایپوگرافی با گیومه گرافیکی، ورود آرام کلمه‌به‌کلمه، نام گوینده و زمینه",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بخش (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "quote",
     "label": "متن نقل‌قول (Quote)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "speaker",
     "label": "گوینده (Speaker)",
     "type": "text",
     "editable": true
    },
    {
     "key": "role",
     "label": "سمت یا منبع (Role / Source)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "جمله کلیدی این فصل",
    "quote": "طراحی خوب یعنی حذف کردن هر چیز اضافی تا *تنها پیام اصلی* در آرامش نفس بکشد.",
    "speaker": "دیتر رامس",
    "role": "طراح صنعتی و نظریه‌پرداز طراحی"
   }
  }
 },
 {
  "name": "ec_karaoke",
  "js": "../templates/ec_karaoke/template.js",
  "schema": {
   "name": "ec_karaoke",
   "label": "English Convey · karaoke example sentence + Persian translation",
   "aliases": [
    "karaoke_sentence",
    "english_karaoke",
    "جمله_کارائوکه"
   ],
   "category": "english-convey",
   "order": 57,
   "version": 2,
   "description": "جملهٔ نمونه کلمه‌به‌کلمه · Each English word lights up exactly when it is spoken in say (else at `pace` words/s), a ball rides over the active word and a progress bar fills; *accent* words keep a marker. Then the Persian translation lands word by word right-to-left on translation_at.",
   "fields": [
    {
     "key": "sentence",
     "label": "the English example sentence (*accent* the phrase) — quote it in say so it syncs",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 90
    },
    {
     "key": "translation_fa",
     "label": "natural Persian translation (*accent* the matching words)",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 90
    },
    {
     "key": "speaker",
     "label": "speaker label (default: Native speaker)",
     "type": "text",
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "translation_at",
     "label": "word of say that brings in the translation",
     "type": "text"
    },
    {
     "key": "pace",
     "label": "words per second when the sentence is not in say",
     "type": "number",
     "min": 1,
     "max": 5,
     "default": 2.6
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_karaoke",
    "say": "گوش کن: It's so nice to finally meet you in person. یعنی چه خوب که بالاخره حضوری می‌بینمت.",
    "sentence": "It's so nice to *finally meet you* in person.",
    "translation_fa": "چه خوب که *بالاخره* حضوری می‌بینمت!",
    "translation_at": "یعنی"
   }
  }
 },
 {
  "name": "image_gallery",
  "js": "../templates/image_gallery/template.js",
  "schema": {
   "name": "image_gallery",
   "aliases": [
    "gallery",
    "photo-grid",
    "گالری-تصاویر",
    "چند-تصویر"
   ],
   "order": 57,
   "category": "تصویر و داستان‌سرایی بصری (Images & Visuals)",
   "label": "گالری تصاویر گام‌به‌گام (Image Gallery)",
   "description": "نمایش ۲ تا ۴ تصویر با زیرنویس اختصاصی که به‌آرامی یکی‌یکی روی صفحه ظاهر می‌شوند",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان گالری (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo1",
     "label": "تصویر ۱",
     "type": "image",
     "editable": true
    },
    {
     "key": "caption1",
     "label": "زیرنویس ۱",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo2",
     "label": "تصویر ۲",
     "type": "image",
     "editable": true
    },
    {
     "key": "caption2",
     "label": "زیرنویس ۲",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo3",
     "label": "تصویر ۳ (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "caption3",
     "label": "زیرنویس ۳",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo4",
     "label": "تصویر ۴ (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "caption4",
     "label": "زیرنویس ۴",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "مستندات تصویری",
    "title": "سه زاویه مختلف از یک *پدیده واحد*",
    "photo1": "/assets/images/starter_article_archive_paper_1795696524701.jpg",
    "caption1": "۱. اسناد و آرشیو مطبوعاتی",
    "photo2": "/assets/images/starter_psychology_lab_desk_1795696526162.jpg",
    "caption2": "۲. مشاهدات آزمایشگاهی",
    "photo3": "/assets/images/starter_world_map_dark_1795696523627.jpg",
    "caption3": "۳. مقایسه در مقیاس جهانی"
   }
  }
 },
 {
  "name": "annotated_image",
  "js": "../templates/annotated_image/template.js",
  "schema": {
   "name": "annotated_image",
   "aliases": [
    "image-callouts",
    "تصویر-توضیحی",
    "نقاط-روی-تصویر"
   ],
   "order": 58,
   "category": "تصویر و داستان‌سرایی بصری (Images & Visuals)",
   "label": "تصویر با نقاط توضیحی (Annotated Image)",
   "description": "تصویر اصلی با پین‌های شماره‌دار و کارت‌های توضیحی که هنگام شرح دادن یکی‌یکی ظاهر و به نقطه مربوطه وصل می‌شوند",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "تصویر اصلی (Hero Image)",
     "type": "image",
     "editable": true
    },
    {
     "key": "callouts",
     "label": "نقاط توضیحی (هر خط: x% ; y% ; عنوان ; توضیح)",
     "type": "list",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "کالبدشکافی بصری",
    "title": "سه جزئیات کلیدی که نباید *از قلم بیفتد*",
    "image": "/assets/images/starter_regional_map_topo_1795696523977.jpg",
    "callouts": [
     "30 ; 35 ; مسیر شمالی ; محور اصلی انتقال و ارتباط",
     "62 ; 52 ; هسته مرکزی ; بیشترین تمرکز داده و فعالیت",
     "45 ; 76 ; نقطه خروجی ; نتیجه نهایی در پایین نقشه"
    ]
   }
  }
 },
 {
  "name": "ec_mistake_fix",
  "js": "../templates/ec_mistake_fix/template.js",
  "schema": {
   "name": "ec_mistake_fix",
   "label": "English Convey · common mistake (red ✗ → green ✓)",
   "aliases": [
    "mistake_fix",
    "common_mistake",
    "اشتباه_رایج"
   ],
   "category": "english-convey",
   "order": 58,
   "version": 2,
   "description": "اشتباه رایج → شکل درست · The wrong sentence lands with its ~wrong part~ in red and a red ✗ slams with a shake; on fix_at the wrong line lifts away struck through, the card turns green, the right sentence rises with its *fixed part* glowing, the ✗ becomes a ✓ with confetti and a Persian \"why\" settles underneath.",
   "fields": [
    {
     "key": "wrong",
     "label": "the learner sentence, ~wrong part~ in tildes",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 60
    },
    {
     "key": "right",
     "label": "the correct sentence, *fixed part* in stars",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 60
    },
    {
     "key": "explain_fa",
     "label": "why (Persian, one sentence)",
     "type": "textarea",
     "editable": true,
     "max_len": 90
    },
    {
     "key": "label",
     "label": "label chip (default: اشتباه رایج / COMMON MISTAKE)",
     "type": "text",
     "editable": true
    },
    {
     "key": "label_fixed",
     "label": "label after the fix (default: شکل درست / NATIVE VERSION)",
     "type": "text",
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "fix_at",
     "label": "word of say that triggers the fix",
     "type": "text"
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_mistake_fix",
    "say": "این جمله را زیاد می‌شنوم: I'm agree with you. اما درستش این است: I agree with you. چون agree خودش فعل است.",
    "wrong": "~I'm agree~ with you.",
    "right": "*I agree* with you.",
    "explain_fa": "agree خودش فعل است؛ am لازم ندارد.",
    "fix_at": "درستش"
   }
  }
 },
 {
  "name": "podcast_reel",
  "js": "../templates/podcast_reel/template.js",
  "schema": {
   "name": "podcast_reel",
   "aliases": [
    "podcast-reel",
    "sliding-images",
    "sliding_images",
    "broll_reel",
    "broll-reel",
    "photo_reel",
    "تصاویر لغزنده",
    "ریل پادکست"
   ],
   "order": 58,
   "category": "تصویر و داستان‌سرایی بصری (Images & Visuals)",
   "label": "تصاویر لغزنده پادکستی (Podcast Sliding Reel)",
   "description": "نمایش پیوسته و سینمایی ۲ تا ۶ تصویر با لغزش نرم و همگام با زمان گفتار پادکستر (فیلم‌استریپ، دو ستونه، دسته کارت و کراس‌فید کن‌برنز).",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان اصلی (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "reel_style",
     "label": "سبک حرکت تصاویر",
     "type": "select",
     "options": [
      "filmstrip-slide",
      "split-evidence",
      "card-deck",
      "crossfade-kenburns"
     ],
     "editable": true
    },
    {
     "key": "shot_text_mode",
     "label": "حالت نمایش متن روی تصاویر (Text Overlay Mode)",
     "type": "select",
     "options": [
      [
       "selective",
       "متن کوتاه انتخابی روی برخی تصاویر (Selective Per-Photo)"
      ],
      [
       "constant",
       "عنوان ثابت در کل اسلاید (Constant Slide Title)"
      ],
      [
       "clean",
       "فقط تصویر بدون متن (Pure Photography)"
      ]
     ]
    },
    {
     "key": "photo1",
     "label": "تصویر ۱",
     "type": "image",
     "editable": true
    },
    {
     "key": "shot_text1",
     "label": "متن کوتاه روی تصویر ۱ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo2",
     "label": "تصویر ۲",
     "type": "image",
     "editable": true
    },
    {
     "key": "shot_text2",
     "label": "متن کوتاه روی تصویر ۲ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo3",
     "label": "تصویر ۳ (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "shot_text3",
     "label": "متن کوتاه روی تصویر ۳ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo4",
     "label": "تصویر ۴ (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "shot_text4",
     "label": "متن کوتاه روی تصویر ۴ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo5",
     "label": "تصویر ۵ (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "shot_text5",
     "label": "متن کوتاه روی تصویر ۵ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo6",
     "label": "تصویر ۶ (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "shot_text6",
     "label": "متن کوتاه روی تصویر ۶ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "source",
     "label": "منبع / اعتبار (اختیاری)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "PODCAST VISUAL REEL",
    "title": "Four Friends, One *Quiet* Refusal",
    "reel_style": "filmstrip-slide",
    "photo1": "/assets/cafe-friends.jpg",
    "caption1": "Four friends gathered around a warm café table",
    "photo2": "/assets/couple-dinner.jpg",
    "caption2": "An everyday invitation we hesitate to decline",
    "photo3": "/assets/theater-stage.jpg",
    "caption3": "Stepping off the unspoken social script",
    "photo4": "/assets/calm-coffee.jpg",
    "caption4": "Holding a calm boundary without apology"
   }
  }
 },
 {
  "name": "corkboard",
  "js": "../templates/corkboard/template.js",
  "schema": {
   "name": "corkboard",
   "aliases": [
    "evidence-board",
    "تخته-شواهد",
    "تخته-تحقیق"
   ],
   "order": 59,
   "category": "تصویر و داستان‌سرایی بصری (Images & Visuals)",
   "label": "تخته شواهد و نخ قرمز (Detective Corkboard)",
   "description": "تخته تحقیق مستند با کارت‌های سنجاق‌شده و نخ قرمز SVG که شواهد را گام‌به‌گام به هم وصل می‌کند",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب پرونده (Case Tag)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان پرونده (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "clues",
     "label": "شواهد و سرنخ‌ها (هر خط: عنوان سرنخ | توضیح)",
     "type": "list",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "پرونده پژوهشی · شواهد",
    "title": "چطور *چهار سرنخ پراکنده* یک ماجرا را فاش کردند؟",
    "clues": [
     "سرنخ ۱: گزارش مالی | جهش غیرعادی هزینه‌ها در سه‌ماهه سوم",
     "سرنخ ۲: ایمیل داخلی | هشدار تیم فنی دو هفته پیش از بحران",
     "سرنخ ۳: آمار کاربران | افت ۴۰ درصدی نرخ بازگشت در ماه بعد",
     "سرنخ ۴: نتیجه نهایی | تغییر کامل راهبرد محصول در سال جدید"
    ]
   }
  }
 },
 {
  "name": "ec_idiom",
  "js": "../templates/ec_idiom/template.js",
  "schema": {
   "name": "ec_idiom",
   "label": "English Convey · idiom card (literal vs real meaning + illustration)",
   "aliases": [
    "idiom_card",
    "english_idiom",
    "اصطلاح_انگلیسی"
   ],
   "category": "english-convey",
   "order": 59,
   "version": 2,
   "description": "کارت اصطلاح · The illustration drops in as a tilted print (or a drawn placeholder), the idiom wipes in, the word-for-word Persian translation appears with a \"?\" badge — on meaning_at it is struck and dimmed and the real meaning stamps in green with a ✓. Optional example (EN + FA).",
   "fields": [
    {
     "key": "idiom",
     "label": "the idiom (English)",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 36
    },
    {
     "key": "literal_fa",
     "label": "word-for-word translation (Persian)",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 60
    },
    {
     "key": "meaning_fa",
     "label": "what it really means (Persian)",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 80
    },
    {
     "key": "image",
     "label": "illustration (photo or drawing)",
     "type": "image",
     "editable": true
    },
    {
     "key": "caption",
     "label": "caption under the illustration (default: the idiom)",
     "type": "text",
     "editable": true
    },
    {
     "key": "example_en",
     "label": "example sentence (English)",
     "type": "text",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "example_fa",
     "label": "its Persian translation",
     "type": "text",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "meaning_at",
     "label": "word of say that reveals the real meaning",
     "type": "text"
    }
   ],
   "example": {
    "template": "ec_idiom",
    "say": "اگر بگویند we hit it off، یعنی به چیزی ضربه زدیم؟ نه! یعنی از همان اول با هم جور شدیم.",
    "idiom": "hit it off",
    "literal_fa": "به آن ضربه زدن",
    "meaning_fa": "از همان اول با هم *جور شدن* و صمیمی شدن",
    "image": "../assets/couple-dinner.jpg",
    "example_en": "We met at a party and hit it off right away.",
    "example_fa": "در یک مهمانی آشنا شدیم و همان اول با هم جور شدیم.",
    "meaning_at": "نه"
   }
  }
 },
 {
  "name": "compare",
  "js": "../templates/compare/template.js",
  "schema": {
   "name": "compare",
   "label": "قبل ← بعد",
   "description": "دو یا سه عدد بزرگ با فلش بینشان (مثل ۸ ← ۱۶ ← ۱۹). از راست به چپ خوانده می‌شود.",
   "aliases": [
    "before-after",
    "مقایسه"
   ],
   "category": "عدد",
   "fields": [
    {
     "key": "title",
     "label": "عنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "steps",
     "label": "مرحله‌ها",
     "type": "table",
     "columns": [
      [
       "value",
       "عدد"
      ],
      [
       "label",
       "برچسب"
      ],
      [
       "color",
       "رنگ"
      ],
      [
       "prefix",
       "قبل"
      ],
      [
       "suffix",
       "بعد"
      ]
     ],
     "editable": true
    },
    {
     "key": "suffix",
     "label": "واحد مشترک (مثل ٪)",
     "type": "text",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "versus-clash",
       "مقایسه کوبنده"
      ],
      [
       "editorial-delta",
       "تفاوت تحریریه"
      ],
      [
       "sweep-compare",
       "فلش کشیده"
      ],
      [
       "pop-badges",
       "پرش نشان‌ها"
      ],
      [
       "mirror-flip",
       "چرخش متقارن"
      ],
      [
       "minimal-compare",
       "مقایسه تمیز"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "title": "میانگین تأخیر هفتگی در مهدکودک‌ها",
    "steps": [
     {
      "value": 8,
      "label": "قبل از جریمه",
      "color": "muted"
     },
     {
      "value": 16,
      "prefix": "+",
      "label": "با جریمه‌ی ۳ دلاری",
      "color": "accent"
     },
     {
      "value": 19,
      "prefix": "≈",
      "label": "بعد از حذف جریمه",
      "color": "danger"
     }
    ],
    "source": "Gneezy & Rustichini, 2000",
    "layout": "SLIDE"
   },
   "order": 60,
   "version": 1
  }
 },
 {
  "name": "ec_pronounce",
  "js": "../templates/ec_pronounce/template.js",
  "schema": {
   "name": "ec_pronounce",
   "label": "English Convey · pronunciation tip (waveform + mouth position)",
   "aliases": [
    "pronunciation_tip",
    "english_pronounce",
    "تلفظ_انگلیسی"
   ],
   "category": "english-convey",
   "order": 60,
   "version": 2,
   "description": "نکتهٔ تلفظ · The word lands huge with its target letters (*th*ink) in accent, the IPA sound sits in a badge, a waveform plays (playhead sweeps, bars light) on focus_at, a mouth diagram shows the position with an airflow arrow, then the Persian tip and the common wrong version (red chip) settle.",
   "fields": [
    {
     "key": "word",
     "label": "the word, target letters in stars: *th*ink",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 24
    },
    {
     "key": "ipa",
     "label": "IPA of the word, e.g. /θɪŋk/",
     "type": "text",
     "editable": true
    },
    {
     "key": "sound",
     "label": "the target sound (IPA), e.g. θ",
     "type": "text",
     "editable": true
    },
    {
     "key": "tip_fa",
     "label": "how to make the sound (Persian)",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 90
    },
    {
     "key": "wrong_fa",
     "label": "the common wrong version (Persian), e.g. نه «سینک»، نه «تینک»",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "mouth",
     "label": "mouth position",
     "type": "select",
     "options": [
      [
       "teeth",
       "tongue between teeth"
      ],
      [
       "round",
       "round lips"
      ],
      [
       "wide",
       "wide smile"
      ],
      [
       "open",
       "open jaw"
      ],
      [
       "lips",
       "lips together"
      ]
     ],
     "default": "teeth"
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "focus_at",
     "label": "word of say that plays the waveform",
     "type": "text"
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_pronounce",
    "say": "حالا تلفظ think. صدای th در فارسی نیست. نوک زبان را آرام بین دندان‌ها بگذار و فوت کن.",
    "word": "*th*ink",
    "ipa": "/θɪŋk/",
    "sound": "θ",
    "tip_fa": "نوک زبان را آرام *بین دندان‌ها* بگذار و هوا را بیرون بده.",
    "wrong_fa": "نه «سینک»، نه «تینک»",
    "mouth": "teeth",
    "focus_at": "think"
   }
  }
 },
 {
  "name": "headline_stack",
  "js": "../templates/headline_stack/template.js",
  "schema": {
   "name": "headline_stack",
   "label": "Headline stack (newspaper clippings pile up on their words, marker on the key words)",
   "aliases": [
    "headlines",
    "newspaper_stack",
    "clippings",
    "تیترها"
   ],
   "category": "document",
   "order": 60,
   "version": 1,
   "description": "تیترهای روزنامه روی هم · Newspaper clippings drop onto the desk one by one on the words that name them (seeded tilt, paper hit, the older ones sink and dim); the *starred* words of each headline get a marker sweep; an optional red banner slams in as the takeaway. Johnny Harris / Vox 'the headlines were everywhere' device.",
   "fields": [
    {
     "key": "items",
     "label": "clippings [{outlet, date, headline (*key words*), sub, image, at}]",
     "type": "list",
     "required": true,
     "max_items": 5
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "closing banner (optional)",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "title_at",
     "label": "word of say that slams the banner",
     "type": "text"
    },
    {
     "key": "image",
     "label": "desk / background photo",
     "type": "image"
    }
   ],
   "example": {
    "template": "headline_stack",
    "say": "اول یک روزنامه نوشت. بعد دومی. و تا آخر هفته، همه داشتند از تنهایی حرف می‌زدند.",
    "eyebrow": "یک هفته در سال ۲۰۲۳",
    "image": "../assets/archive-newspaper.jpg",
    "items": [
     {
      "outlet": "همشهری",
      "date": "۱۲ اردیبهشت ۱۴۰۲",
      "headline": "تنهایی، *اپیدمی خاموش* شهرهای بزرگ",
      "at": "اول"
     },
     {
      "outlet": "The Guardian",
      "date": "May 3, 2023",
      "headline": "Loneliness as deadly as *15 cigarettes a day*",
      "at": "دومی"
     },
     {
      "outlet": "شرق",
      "date": "۱۸ اردیبهشت ۱۴۰۲",
      "headline": "چرا نسل جوان *تنهاتر* از همیشه است؟",
      "sub": "گزارشی از کافه‌های پر و دل‌های خالی",
      "at": "هفته"
     }
    ],
    "title": "همه از *تنهایی* حرف می‌زدند",
    "title_at": "تنهایی"
   }
  }
 },
 {
  "name": "map_pin",
  "js": "../templates/map_pin/template.js",
  "schema": {
   "name": "map_pin",
   "label": "Map pin / location card (fly-in, pin drop, ripples, label)",
   "aliases": [
    "location",
    "map-pin",
    "place_card",
    "نقشه_پین"
   ],
   "category": "map",
   "order": 60,
   "version": 2,
   "description": "کارت مکان روی نقشه · The camera flies into the place on a dark world map, a pin drops with a bounce, ripple rings pulse and a leader line draws to a label card (place, region, coordinates, one fact, optional round photo). Use x/y (% of the map image) for exact placement; lat/lon is approximate on the bundled map.",
   "fields": [
    {
     "key": "place",
     "label": "place name",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 30
    },
    {
     "key": "region",
     "label": "country / region",
     "type": "text",
     "editable": true
    },
    {
     "key": "fact",
     "label": "one fact",
     "type": "textarea",
     "editable": true,
     "max_len": 110
    },
    {
     "key": "lat",
     "label": "latitude (approximate on the bundled map)",
     "type": "number",
     "min": -85,
     "max": 85
    },
    {
     "key": "lon",
     "label": "longitude",
     "type": "number",
     "min": -180,
     "max": 180
    },
    {
     "key": "x",
     "label": "pin x in % of the map image (exact)",
     "type": "number",
     "min": 0,
     "max": 100
    },
    {
     "key": "y",
     "label": "pin y in % of the map image (exact)",
     "type": "number",
     "min": 0,
     "max": 100
    },
    {
     "key": "zoom",
     "label": "zoom (1–4)",
     "type": "number",
     "min": 1,
     "max": 4,
     "default": 2.4
    },
    {
     "key": "image",
     "label": "round photo of the place",
     "type": "image"
    },
    {
     "key": "map",
     "label": "map image (default: bundled dark world map)",
     "type": "image"
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text"
    },
    {
     "key": "pin_at",
     "label": "word of say that drops the pin",
     "type": "text"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text"
    }
   ],
   "example": {
    "template": "map_pin",
    "say": "داستان از تهران شروع می‌شود، شهری با بیش از نه میلیون نفر جمعیت.",
    "place": "تهران",
    "region": "ایران",
    "lat": 35.69,
    "lon": 51.39,
    "fact": "بیش از *۹ میلیون* نفر در شهر تهران زندگی می‌کنند.",
    "pin_at": "تهران",
    "image": "../assets/subway-evening-window.jpg"
   }
  }
 },
 {
  "name": "phone_mockup",
  "js": "../templates/phone_mockup/template.js",
  "schema": {
   "name": "phone_mockup",
   "aliases": [
    "mobile-showcase",
    "پیش‌نمایش-گوشی",
    "موبایل"
   ],
   "order": 60,
   "category": "تصویر و داستان‌سرایی بصری (Images & Visuals)",
   "label": "پیش‌نمایش موبایل و ویژگی‌ها (Phone Mockup)",
   "description": "قاب گوشی تمیز با تصویر صفحه اپلیکیشن یا وب‌سایت در کنار فهرست ویژگی‌ها که یکی‌یکی ظاهر می‌شوند",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان معرفی (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "image",
     "label": "اسکرین‌شات گوشی (Screen Image)",
     "type": "image",
     "editable": true
    },
    {
     "key": "screen_label",
     "label": "عنوان بالای صفحه گوشی (App Header)",
     "type": "text",
     "editable": true
    },
    {
     "key": "features",
     "label": "ویژگی‌ها (هر خط: تیتر | توضیح کوتاه)",
     "type": "list",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "بررسی محصول و رابط کاربری",
    "title": "تجربه کاربری ساده در *سه قابلیت کلیدی*",
    "image": "/assets/images/starter_podcast_studio_mic_1795696526288.jpg",
    "screen_label": "اپلیکیشن استودیو",
    "features": [
     "پخش آرام و شفاف | همگام‌سازی کامل با صدای گوینده",
     "حالت شب استاندارد | خوانایی بالا در هر صفحه نمایش",
     "خروجی سه فرمت | آماده برای یوتیوب، شورتس و اینستاگرام"
    ]
   }
  }
 },
 {
  "name": "ec_collocations",
  "js": "../templates/ec_collocations/template.js",
  "schema": {
   "name": "ec_collocations",
   "label": "English Convey · collocation web (hub + partner phrases, wrong ones in red)",
   "aliases": [
    "collocation_web",
    "collocations",
    "با_هم_آیند"
   ],
   "category": "english-convey",
   "order": 61,
   "version": 2,
   "description": "شبکهٔ هم‌آیندها · The key word sits in a glowing hub, then each partner phrase pops out on an ellipse around it as its curved link draws in (on the item's `at` word, else staggered). Wrong collocations (wrong: true) land in red with a dashed link, a ✗ and a strike.",
   "fields": [
    {
     "key": "center",
     "label": "the key word (English)",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 18
    },
    {
     "key": "center_fa",
     "label": "its Persian meaning",
     "type": "text",
     "editable": true,
     "max_len": 18
    },
    {
     "key": "items",
     "label": "partner phrases [{text, fa, wrong, at}] (≤ 8)",
     "type": "list",
     "required": true,
     "max_items": 8
    },
    {
     "key": "title",
     "label": "headline",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_collocations",
    "say": "با conversation این فعل‌ها می‌آیند: start، strike up، make و keep going. ولی do a conversation غلط است.",
    "center": "conversation",
    "center_fa": "گفتگو",
    "items": [
     {
      "text": "start a conversation",
      "fa": "شروع کردن گفتگو",
      "at": "start"
     },
     {
      "text": "strike up a conversation",
      "fa": "سرِ صحبت را باز کردن",
      "at": "strike"
     },
     {
      "text": "make conversation",
      "fa": "حرف زدن برای پر کردن سکوت",
      "at": "make"
     },
     {
      "text": "keep it going",
      "fa": "ادامه دادنش",
      "at": "keep"
     },
     {
      "text": "do a conversation",
      "fa": "غلط",
      "wrong": true,
      "at": "غلط"
     }
    ]
   }
  }
 },
 {
  "name": "pros_cons",
  "js": "../templates/pros_cons/template.js",
  "schema": {
   "name": "pros_cons",
   "aliases": [
    "pros-and-cons",
    "مزایا-معایب",
    "نقاط-قوت-ضعف"
   ],
   "order": 61,
   "category": "مقایسه و فهرست (Compares & Lists)",
   "label": "مزایا در برابر معایب (Pros vs Cons)",
   "description": "مقایسه دو ستونه متعادل بین مزایا (سبز) و معایب (قرمز) که به‌نوبت یکی‌یکی ظاهر می‌شوند + جمع‌بندی نهایی",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان مقایسه (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "pros_title",
     "label": "تیتر ستون مزایا",
     "type": "text",
     "editable": true
    },
    {
     "key": "pros",
     "label": "مزایا (هر خط یک مورد)",
     "type": "list",
     "editable": true
    },
    {
     "key": "cons_title",
     "label": "تیتر ستون معایب",
     "type": "text",
     "editable": true
    },
    {
     "key": "cons",
     "label": "معایب (هر خط یک مورد)",
     "type": "list",
     "editable": true
    },
    {
     "key": "verdict",
     "label": "جمع‌بندی نهایی (Verdict)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "ارزیابی متعادل",
    "title": "مزایا و محدودیت‌های *کار از راه دور*",
    "pros_title": "نقاط قوت و مزایا",
    "pros": [
     "صرفه‌جویی در زمان رفت‌وآمد روزانه",
     "تمرکز عمیق‌تر بدون مزاحمت محیطی",
     "انعطاف‌پذیری در برنامه‌ریزی شخصی"
    ],
    "cons_title": "چالش‌ها و معایب",
    "cons": [
     "احتمال احساس انزوا در طول زمان",
     "سخت‌تر شدن مرز بین کار و استراحت",
     "نیاز به هماهنگی دقیق‌تر در تیم‌های بزرگ"
    ],
    "verdict": "جمع‌بندی: مدل ترکیبی (هیبرید) بهترین تعادل را میان آزادی و هم‌افزایی می‌سازد."
   }
  }
 },
 {
  "name": "social_post",
  "js": "../templates/social_post/template.js",
  "schema": {
   "name": "social_post",
   "label": "Social post (tweet / X card: words land on narration, metrics count up, heart pops)",
   "aliases": [
    "tweet",
    "x_post",
    "social-card",
    "توییت"
   ],
   "category": "document",
   "order": 61,
   "version": 1,
   "description": "پست شبکهٔ اجتماعی · A tweet/X/Threads post as on-screen evidence: the card rises, the post's words land as they are spoken, an optional photo wipes in, then replies / reposts / likes / views count up on `count_at` and the heart pops red. The card follows its own language (Persian post = RTL). Use when a real person's post IS the story.",
   "fields": [
    {
     "key": "name",
     "label": "display name",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "handle",
     "label": "@handle",
     "type": "text"
    },
    {
     "key": "text",
     "label": "post text (*key word*)",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 280
    },
    {
     "key": "avatar",
     "label": "avatar photo (else initials)",
     "type": "image"
    },
    {
     "key": "verified",
     "label": "verified badge",
     "type": "select",
     "options": [
      [
       "true",
       "yes"
      ],
      [
       "false",
       "no"
      ]
     ],
     "default": "true"
    },
    {
     "key": "date",
     "label": "date / time",
     "type": "text"
    },
    {
     "key": "image",
     "label": "attached photo",
     "type": "image"
    },
    {
     "key": "replies",
     "label": "replies (e.g. 1.2K)",
     "type": "text"
    },
    {
     "key": "reposts",
     "label": "reposts",
     "type": "text"
    },
    {
     "key": "likes",
     "label": "likes",
     "type": "text"
    },
    {
     "key": "views",
     "label": "views",
     "type": "text"
    },
    {
     "key": "count_at",
     "label": "word of say that starts the counters",
     "type": "text"
    },
    {
     "key": "skin",
     "label": "skin",
     "type": "select",
     "options": [
      [
       "dark",
       "dark"
      ],
      [
       "light",
       "light"
      ]
     ],
     "default": "dark"
    },
    {
     "key": "platform",
     "label": "platform mark",
     "type": "select",
     "options": [
      [
       "x",
       "X"
      ],
      [
       "threads",
       "Threads"
      ],
      [
       "generic",
       "generic"
      ]
     ],
     "default": "x"
    },
    {
     "key": "bg",
     "label": "backdrop photo",
     "type": "image"
    }
   ],
   "example": {
    "template": "social_post",
    "say": "یک نفر فقط نوشت: امروز به رئیسم گفتم نه، و هیچ اتفاقی نیفتاد. در دو روز، چهل و دو هزار نفر لایکش کردند.",
    "name": "سارا م.",
    "handle": "sara_writes",
    "date": "۲ آبان",
    "text": "امروز به رئیسم گفتم *نه*. و هیچ اتفاقی نیفتاد.",
    "replies": "1.8K",
    "reposts": "9.6K",
    "likes": "42K",
    "views": "2.1M",
    "count_at": "لایکش",
    "bg": "../assets/office-desk-boundary.jpg"
   }
  }
 },
 {
  "name": "ec_register",
  "js": "../templates/ec_register/template.js",
  "schema": {
   "name": "ec_register",
   "label": "English Convey · usage meter (formal ↔ casual)",
   "aliases": [
    "usage_meter",
    "formality_meter",
    "رسمی_خودمانی"
   ],
   "category": "english-convey",
   "order": 62,
   "version": 2,
   "description": "رسمی یا خودمانی؟ · The meter draws in (blue = formal → orange = casual → pink = slang), then each phrase lands as a numbered card while a needle glides to its spot and drops a numbered pin (on the item's `at` word, else staggered). Formal sits on the reading-start side.",
   "fields": [
    {
     "key": "items",
     "label": "phrases [{text, fa, level (0–100 | formal | neutral | casual | slang), at}] (≤ 5)",
     "type": "list",
     "required": true,
     "max_items": 5
    },
    {
     "key": "title",
     "label": "headline",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "formal_label",
     "label": "label of the formal end",
     "type": "text",
     "editable": true
    },
    {
     "key": "casual_label",
     "label": "label of the casual end",
     "type": "text",
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_register",
    "say": "یک سلام، چهار لحن. Good afternoon برای جلسهٔ کاری. Hello, how are you معمولی. Hey, how's it going دوستانه. و What's up خیلی خودمانی.",
    "items": [
     {
      "text": "Good afternoon.",
      "fa": "جلسهٔ کاری",
      "level": "formal",
      "at": "afternoon"
     },
     {
      "text": "Hello, how are you?",
      "fa": "همه‌جا",
      "level": "neutral",
      "at": "hello"
     },
     {
      "text": "Hey, how's it going?",
      "fa": "دوستانه",
      "level": "casual",
      "at": "hey"
     },
     {
      "text": "What's up?",
      "fa": "خیلی خودمانی",
      "level": "slang",
      "at": "what's"
     }
    ]
   }
  }
 },
 {
  "name": "matrix_2x2",
  "js": "../templates/matrix_2x2/template.js",
  "schema": {
   "name": "matrix_2x2",
   "aliases": [
    "quadrant",
    "eisenhower",
    "ماتریس-دو-در-دو",
    "ماتریس-تصمیم"
   ],
   "order": 62,
   "category": "مقایسه و فهرست (Compares & Lists)",
   "label": "ماتریس ۲×۲ تصمیم‌گیری (2×2 Matrix)",
   "description": "ماتریس چهارخانه با محورهای افقی و عمودی که چهار ربع آن یکی‌یکی برای تحلیل استراتژیک نمایش داده می‌شوند",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان ماتریس (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "x_axis",
     "label": "عنوان محور افقی (X Axis)",
     "type": "text",
     "editable": true
    },
    {
     "key": "y_axis",
     "label": "عنوان محور عمودی (Y Axis)",
     "type": "text",
     "editable": true
    },
    {
     "key": "q1",
     "label": "ربع ۱ — بالا راست (عنوان | توضیح)",
     "type": "text",
     "editable": true
    },
    {
     "key": "q2",
     "label": "ربع ۲ — بالا چپ (عنوان | توضیح)",
     "type": "text",
     "editable": true
    },
    {
     "key": "q3",
     "label": "ربع ۳ — پایین راست (عنوان | توضیح)",
     "type": "text",
     "editable": true
    },
    {
     "key": "q4",
     "label": "ربع ۴ — پایین چپ (عنوان | توضیح)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "ماتریس اولویت‌بندی آیزنهاور",
    "title": "تصمیم‌گیری هوشمند بر اساس *اهمیت و فوریت*",
    "x_axis": "فوریت ←",
    "y_axis": "اهمیت ↑",
    "q1": "فوراً انجام بده | مهم و فوری · اولویت مطلق امروز",
    "q2": "برنامه‌ریزی کن | مهم ولی غیرفوری · سرمایه‌گذاری بلندمدت",
    "q3": "واگذار کن | فوری ولی کم‌اهمیت · تفویض یا خودکارسازی",
    "q4": "حذف کن | نه مهم و نه فوری · حواس‌پرتی‌های روزانه"
   }
  }
 },
 {
  "name": "search_bar",
  "js": "../templates/search_bar/template.js",
  "schema": {
   "name": "search_bar",
   "label": "Search bar (query typed letter by letter, autocomplete, results page with a marked phrase)",
   "aliases": [
    "google_search",
    "search",
    "googling",
    "جستجو"
   ],
   "category": "document",
   "order": 62,
   "version": 1,
   "description": "نوار جستجو · 'Everyone was searching for it': a browser window, the query types in letter by letter with a caret, autocomplete suggestions drop (the `pick` one highlighted), then on `search_at` the page jumps to results — result count rolls, result cards rise, the `highlight` phrase gets a marker. Persian letters stay joined while typing.",
   "fields": [
    {
     "key": "query",
     "label": "query",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 60
    },
    {
     "key": "suggestions",
     "label": "autocomplete suggestions (one per line)",
     "type": "list",
     "max_items": 5
    },
    {
     "key": "pick",
     "label": "which suggestion is chosen (1-based)",
     "type": "number",
     "min": 1,
     "max": 5
    },
    {
     "key": "results",
     "label": "results [{title, url, snippet}]",
     "type": "list",
     "max_items": 3
    },
    {
     "key": "highlight",
     "label": "phrase of a snippet to mark",
     "type": "text"
    },
    {
     "key": "result_count",
     "label": "number of results",
     "type": "text"
    },
    {
     "key": "brand",
     "label": "wordmark (default Google)",
     "type": "text"
    },
    {
     "key": "type_at",
     "label": "word of say that starts the typing",
     "type": "text"
    },
    {
     "key": "search_at",
     "label": "word of say that runs the search",
     "type": "text"
    },
    {
     "key": "image",
     "label": "backdrop photo",
     "type": "image"
    }
   ],
   "example": {
    "template": "search_bar",
    "say": "هر سال میلیون‌ها نفر همین را جستجو می‌کنند: چطور نه بگویم بدون اینکه ناراحت شوند؟ و جواب اول همیشه یک چیز است.",
    "query": "چطور نه بگویم",
    "suggestions": [
     "چطور نه بگویم بدون اینکه ناراحت شوند",
     "چطور نه بگویم به رئیس",
     "چطور نه بگویم به خانواده"
    ],
    "pick": 1,
    "result_count": "48200000",
    "results": [
     {
      "title": "۵ راه برای نه گفتن، بدون احساس گناه",
      "url": "www.psychologytoday.com › nein",
      "snippet": "تحقیقات نشان می‌دهد ما واکنش منفی دیگران را بیش از واقعیت تخمین می‌زنیم؛ یک نه کوتاه و محترمانه کافی است."
     },
     {
      "title": "چرا نه گفتن این‌قدر سخت است؟",
      "url": "www.hbr.org › saying-no",
      "snippet": "ترس از قضاوت، ریشهٔ بیشتر بله‌های ناخواسته است."
     }
    ],
    "highlight": "بیش از واقعیت",
    "type_at": "جستجو",
    "search_at": "جواب",
    "image": "../assets/office-desk-boundary.jpg"
   }
  }
 },
 {
  "name": "checklist_progressive",
  "js": "../templates/checklist_progressive/template.js",
  "schema": {
   "name": "checklist_progressive",
   "aliases": [
    "checklist",
    "چک‌لیست",
    "فهرست-تیک‌دار"
   ],
   "order": 63,
   "category": "مقایسه و فهرست (Compares & Lists)",
   "label": "چک‌لیست تیک‌دار گام‌به‌گام (Progressive Checklist)",
   "description": "فهرست اجرایی که هر مورد به‌نوبت ظاهر می‌شود و بلافاصله تیک سبز آن با انیمیشن کشیده می‌شود",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان چک‌لیست (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "items",
     "label": "موارد چک‌لیست (هر خط: عنوان | توضیح کوتاه)",
     "type": "list",
     "editable": true
    },
    {
     "key": "summary",
     "label": "پیام پایانی (Summary)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "چک‌لیست پیش از انتشار",
    "title": "۵ کار ضروری قبل از *آپلود ویدیو*",
    "items": [
     "قلاب ۵ ثانیه اول | آیا سؤال اصلی همان ابتدا مطرح شده؟",
     "ریتم آرام اسلایدها | آیا هر نکته فرصت خواندن دارد؟",
     "شفافیت صدا | تعادل صدای گوینده با موسیقی پس‌زمینه",
     "زیرنویس دقیق | خوانایی در موبایل و حالت بی‌صدا",
     "پایان‌بندی هدفمند | هدایت بیننده به ویدیوی بعدی"
    ],
    "summary": "با تیک زدن همین ۵ مورد، کیفیت خروجی شما در سطح حرفه‌ای قرار می‌گیرد."
   }
  }
 },
 {
  "name": "ec_quiz",
  "js": "../templates/ec_quiz/template.js",
  "schema": {
   "name": "ec_quiz",
   "label": "English Convey · mini quiz (countdown + reveal + XP)",
   "aliases": [
    "english_quiz",
    "mini_quiz",
    "کوییز_انگلیسی"
   ],
   "category": "english-convey",
   "order": 63,
   "version": 2,
   "description": "کوییز کوتاه · The question builds word by word, English options pop in as lettered cards, a big ring counts down 3-2-1 with beeps, then the right card fills green with a ✓, the others dim with a shake, an \"+XP\" chip bursts out and a Persian explanation settles.",
   "fields": [
    {
     "key": "question",
     "label": "the question (Persian or English)",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 90
    },
    {
     "key": "options",
     "label": "2–4 English options",
     "type": "list",
     "required": true,
     "max_items": 4
    },
    {
     "key": "answer",
     "label": "right option (1-based)",
     "type": "number",
     "required": true,
     "min": 1,
     "max": 4
    },
    {
     "key": "explain_fa",
     "label": "why (one sentence)",
     "type": "textarea",
     "editable": true,
     "max_len": 100
    },
    {
     "key": "guess_seconds",
     "label": "countdown seconds",
     "type": "number",
     "min": 0,
     "max": 6,
     "default": 3
    },
    {
     "key": "reveal_at",
     "label": "word of say that reveals the answer",
     "type": "text"
    },
    {
     "key": "xp",
     "label": "XP shown on the reveal",
     "type": "number",
     "min": 0,
     "max": 999,
     "default": 10
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_quiz",
    "say": "سؤال: برای شروع صحبت با یک غریبه کدام طبیعی‌تر است؟ سه، دو، یک. جواب: B.",
    "question": "برای شروع صحبت با یک غریبه، کدام *طبیعی‌تر* است؟",
    "options": [
     "Give me your name.",
     "Hi, I don't think we've met.",
     "Who are you?",
     "Tell me about you."
    ],
    "answer": 2,
    "explain_fa": "Hi, I don't think we've met گرم و مؤدبانه است؛ بقیه دستوری یا تند به نظر می‌رسند.",
    "reveal_at": "جواب",
    "xp": 20
   }
  }
 },
 {
  "name": "notification_stack",
  "js": "../templates/notification_stack/template.js",
  "schema": {
   "name": "notification_stack",
   "label": "Notification stack (lock screen fills with banners on their words, counter climbs)",
   "aliases": [
    "notifications",
    "lock_screen",
    "phone_notifications",
    "نوتیفیکیشن"
   ],
   "category": "document",
   "order": 63,
   "version": 1,
   "description": "اعلان‌های گوشی · A phone lock screen fills with notification banners, one per narration word: each drops in with a spring and pushes the older ones down, the phone buzzes; beside it a title and a red counter climbing to `count` (e.g. 37 unanswered messages). The 'pressure / overwhelm' device.",
   "fields": [
    {
     "key": "items",
     "label": "banners [{app, icon (emoji/letter), title, text, time, color, at}]",
     "type": "list",
     "required": true,
     "max_items": 7
    },
    {
     "key": "title",
     "label": "side title",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "count",
     "label": "final counter value",
     "type": "text"
    },
    {
     "key": "count_label",
     "label": "counter label",
     "type": "text"
    },
    {
     "key": "clock",
     "label": "lock-screen time",
     "type": "text",
     "default": "9:41"
    },
    {
     "key": "date",
     "label": "lock-screen date",
     "type": "text"
    },
    {
     "key": "image",
     "label": "wallpaper",
     "type": "image"
    },
    {
     "key": "side",
     "label": "phone side",
     "type": "select",
     "options": [
      [
       "end",
       "end (left in Persian)"
      ],
      [
       "start",
       "start"
      ]
     ],
     "default": "end"
    }
   ],
   "example": {
    "template": "notification_stack",
    "say": "اول مامان پیام داد. بعد گروه دوستان. بعد رئیس. و تا ظهر، سی و هفت پیام بی‌جواب داشتی.",
    "title": "نمی‌توانی به همه *بله* بگویی",
    "count": "37",
    "count_label": "پیام بی‌جواب",
    "clock": "11:58",
    "date": "شنبه، ۲ آذر",
    "image": "../assets/phone-group-chat.jpg",
    "items": [
     {
      "app": "پیام‌ها",
      "icon": "💬",
      "title": "مامان",
      "text": "امشب شام می‌آیی؟ همه هستند",
      "time": "۹:۰۲",
      "at": "مامان"
     },
     {
      "app": "تلگرام",
      "icon": "✈️",
      "title": "گروه بچه‌ها",
      "text": "جمعه کوه؟ تو که حتماً هستی 😅",
      "time": "۹:۴۰",
      "at": "گروه"
     },
     {
      "app": "اسلک",
      "icon": "#",
      "title": "رئیس",
      "text": "می‌شود این گزارش را تا عصر تمام کنی؟",
      "time": "۱۰:۱۵",
      "at": "رئیس"
     },
     {
      "app": "واتس‌اپ",
      "icon": "📞",
      "title": "علی",
      "text": "یک لطف کوچک دارم…",
      "time": "۱۱:۳۰",
      "at": "ظهر"
     }
    ]
   }
  }
 },
 {
  "name": "comment_wall",
  "js": "../templates/comment_wall/template.js",
  "schema": {
   "name": "comment_wall",
   "label": "Comment wall (comments scroll, one lifts forward on its word, the rest blur)",
   "aliases": [
    "comments",
    "youtube_comments",
    "comment_highlight",
    "کامنت‌ها"
   ],
   "category": "document",
   "order": 64,
   "version": 1,
   "description": "دیوار کامنت‌ها · YouTube-style comments scroll up under a header whose count rolls; on `highlight_at` the scroll settles on ONE comment, which lifts forward (scale + accent outline, its like-count ticks up) while the rest dims and blurs. Use to quote the audience ('one of you wrote…') or show a crowd's reaction.",
   "fields": [
    {
     "key": "comments",
     "label": "comments [{user, text, likes, time, avatar}]",
     "type": "list",
     "required": true,
     "max_items": 9
    },
    {
     "key": "highlight",
     "label": "comment to lift (1-based, default last)",
     "type": "number",
     "min": 1,
     "max": 9
    },
    {
     "key": "highlight_at",
     "label": "word of say that lifts it",
     "type": "text"
    },
    {
     "key": "count",
     "label": "comment count in the header",
     "type": "text"
    },
    {
     "key": "title",
     "label": "header label",
     "type": "text"
    },
    {
     "key": "image",
     "label": "backdrop photo",
     "type": "image"
    }
   ],
   "example": {
    "template": "comment_wall",
    "say": "زیر ویدیوی قبلی صدها نفر نوشتند که همین تجربه را دارند. اما یک کامنت بود که همه را ساکت کرد.",
    "count": "1284",
    "title": "نظر",
    "highlight": 4,
    "highlight_at": "کامنت",
    "comments": [
     {
      "user": "@nima.k",
      "time": "۲ روز پیش",
      "text": "دقیقاً من! حتی برای یک قهوه هم نمی‌توانم نه بگویم 😅",
      "likes": "312"
     },
     {
      "user": "@leila_r",
      "time": "۳ روز پیش",
      "text": "کاش این را ده سال پیش دیده بودم.",
      "likes": "1.2K"
     },
     {
      "user": "@arash",
      "time": "۱ روز پیش",
      "text": "This is literally me at every family dinner.",
      "likes": "88"
     },
     {
      "user": "@maryam.s",
      "time": "۵ ساعت پیش",
      "text": "اولین بار که نه گفتم، فکر کردم دوستی‌مان تمام شد. فردایش خودش زنگ زد و گفت *ممنون که صادق بودی*.",
      "likes": "4.7K"
     },
     {
      "user": "@hamed",
      "time": "۱ ساعت پیش",
      "text": "قسمت بعدی را زودتر بگذارید لطفاً",
      "likes": "54"
     }
    ]
   }
  }
 },
 {
  "name": "ec_fill_blank",
  "js": "../templates/ec_fill_blank/template.js",
  "schema": {
   "name": "ec_fill_blank",
   "label": "English Convey · fill in the blank (chip flies into the gap)",
   "aliases": [
    "fill_the_gap",
    "fill_in_blank",
    "جای_خالی"
   ],
   "category": "english-convey",
   "order": 64,
   "version": 2,
   "description": "جای خالی · The sentence lands with an empty slot (dashed, blinking caret), the choice chips pop in while a timer drains; on reveal_at the right chip flies into the slot and locks in green, the wrong chips fall away struck through, then the Persian translation and a grammar hint settle.",
   "fields": [
    {
     "key": "sentence",
     "label": "the sentence, answer in [brackets]: I'm looking forward to [meeting] you.",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 80
    },
    {
     "key": "choices",
     "label": "2–4 choices (the right one included)",
     "type": "list",
     "max_items": 4
    },
    {
     "key": "translation_fa",
     "label": "Persian translation",
     "type": "text",
     "editable": true,
     "max_len": 80
    },
    {
     "key": "hint_fa",
     "label": "grammar hint (Persian, one line)",
     "type": "text",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "guess_seconds",
     "label": "think time (seconds)",
     "type": "number",
     "min": 0,
     "max": 6,
     "default": 3
    },
    {
     "key": "reveal_at",
     "label": "word of say that reveals the answer",
     "type": "text"
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_fill_blank",
    "say": "جای خالی را پر کن: I'm really looking forward to … your friends. meet، meeting یا met؟ جواب: meeting.",
    "sentence": "I'm really looking forward to [meeting] your friends.",
    "choices": [
     "meet",
     "meeting",
     "met"
    ],
    "translation_fa": "واقعاً مشتاقم دوستانت را ببینم.",
    "hint_fa": "بعد از looking forward to فعل با ing می‌آید.",
    "reveal_at": "جواب"
   }
  }
 },
 {
  "name": "ranking_podium",
  "js": "../templates/ranking_podium/template.js",
  "schema": {
   "name": "ranking_podium",
   "aliases": [
    "podium",
    "top-3",
    "سکوی-رتبه‌بندی",
    "سه-برتر"
   ],
   "order": 64,
   "category": "مقایسه و فهرست (Compares & Lists)",
   "label": "سکوی رتبه‌بندی سه برتر (Top-3 Podium)",
   "description": "معرفی سه رتبه برتر از جایگاه سوم به اول با بالا آمدن تدریجی سکوها و مدال‌ها",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان رتبه‌بندی (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "first",
     "label": "رتبه ۱ — طلایی (نام | عدد/امتیاز | توضیح)",
     "type": "text",
     "editable": true
    },
    {
     "key": "second",
     "label": "رتبه ۲ — نقره‌ای (نام | عدد/امتیاز | توضیح)",
     "type": "text",
     "editable": true
    },
    {
     "key": "third",
     "label": "رتبه ۳ — برنزی (نام | عدد/امتیاز | توضیح)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "رتبه‌بندی نهایی",
    "title": "سه عامل برتر در *نگه‌داشتن مخاطب*",
    "first": "روایت شفاف و آرام | ۹۴ امتیاز | مهم‌ترین عامل تماشای تا پایان",
    "second": "قلاب قوی ۵ ثانیه اول | ۸۶ امتیاز | تعیین‌کننده نرخ ماندن بیننده",
    "third": "صدا و موسیقی متعادل | ۷۹ امتیاز | ایجاد حس حرفه‌ای و اعتماد"
   }
  }
 },
 {
  "name": "ec_dialogue",
  "js": "../templates/ec_dialogue/template.js",
  "schema": {
   "name": "ec_dialogue",
   "label": "English Convey · dialogue scene (chat bubbles + Persian under each line)",
   "aliases": [
    "english_dialogue",
    "dialogue_bubbles",
    "مکالمه_انگلیسی"
   ],
   "category": "english-convey",
   "order": 65,
   "version": 2,
   "description": "مکالمه با حباب‌های چت · Over a dim photo of the scene, two speakers (A left, B right) exchange lines: a typing indicator, then the bubble pops with the English line and its Persian translation under a hairline; *accent* marks the phrase being taught; the column scrolls when it needs room. Each message lands on its `at` word, else on a reading rhythm.",
   "fields": [
    {
     "key": "messages",
     "label": "messages [{who: A|B, text (English), fa, at}] (≤ 6)",
     "type": "list",
     "required": true,
     "max_items": 6
    },
    {
     "key": "names",
     "label": "speaker names: Sara | Ali",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "scene chip, e.g. At a party · در مهمانی",
     "type": "text",
     "editable": true,
     "max_len": 40
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "scene photo (dimmed)",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_dialogue",
    "say": "ببین در یک مهمانی چطور شروع می‌شود. Hi, I don't think we've met. Nice to meet you. So, how do you know the host?",
    "names": "Sara | Ali",
    "title": "در یک مهمانی · At a party",
    "messages": [
     {
      "who": "A",
      "text": "Hi! *I don't think we've met.* I'm Sara.",
      "fa": "سلام! فکر نکنم همدیگر را دیده باشیم. من سارا هستم.",
      "at": "hi"
     },
     {
      "who": "B",
      "text": "*Nice to meet you*, Sara. I'm Ali.",
      "fa": "از آشنایی‌ات خوشحالم سارا. من علی هستم.",
      "at": "nice"
     },
     {
      "who": "A",
      "text": "So, *how do you know* the host?",
      "fa": "خب، میزبان را از کجا می‌شناسی؟",
      "at": "so"
     }
    ],
    "image": "../assets/dinner-party-wine.jpg"
   }
  }
 },
 {
  "name": "red_circle",
  "js": "../templates/red_circle/template.js",
  "schema": {
   "name": "red_circle",
   "label": "Red circle + arrow callout on a photo (thumbnail-style, on the narration words)",
   "aliases": [
    "mrbeast_circle",
    "circle_arrow",
    "callout_photo",
    "دایره_قرمز"
   ],
   "category": "photo",
   "order": 65,
   "version": 1,
   "description": "دایره قرمز و فلش · The MrBeast / thumbnail callout: on each callout's word the camera nudges toward the spot, a thick red hand-drawn circle draws around it, a fat red arrow slams in from the open side (shake + boom) and a white outlined label lands at its tail. 1–3 callouts; coordinates in % of the frame.",
   "fields": [
    {
     "key": "image",
     "label": "photo",
     "type": "image",
     "required": true
    },
    {
     "key": "callouts",
     "label": "callouts [{x, y, r (radius, % of height), label, at, color red|yellow|green}]",
     "type": "list",
     "required": true,
     "max_items": 3
    },
    {
     "key": "title",
     "label": "top caption (thumbnail type)",
     "type": "text",
     "editable": true,
     "max_len": 40
    },
    {
     "key": "zoom",
     "label": "camera push per callout (0–0.2)",
     "type": "number",
     "min": 0,
     "max": 0.2
    }
   ],
   "example": {
    "template": "red_circle",
    "say": "به این میز نگاه کن. همه دارند می‌خندند، جز یک نفر. و لیوان دست نخورده را ببین.",
    "image": "../assets/dinner-party-wine.jpg",
    "title": "متوجه شدی؟",
    "callouts": [
     {
      "x": 69,
      "y": 36,
      "r": 15,
      "label": "جز یک نفر",
      "at": "جز"
     },
     {
      "x": 33,
      "y": 73,
      "r": 11,
      "label": "دست نخورده!",
      "at": "لیوان",
      "color": "yellow"
     }
    ]
   }
  }
 },
 {
  "name": "stat_hero",
  "js": "../templates/stat_hero/template.js",
  "schema": {
   "name": "stat_hero",
   "aliases": [
    "hero-stat",
    "kpi-hero",
    "آمار-کلیدی",
    "عدد-روند"
   ],
   "order": 65,
   "category": "داده و آمار (Data & Metrics)",
   "label": "کارت آمار کلیدی و روند (Stat Hero + Sparkline)",
   "description": "نمایش عدد اصلی با شمارش متحرک، برچسب تغییر، خط روند SVG و نکات توضیحی گام‌به‌گام",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "value",
     "label": "عدد اصلی (Main Metric)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "suffix",
     "label": "واحد / پسوند (Suffix)",
     "type": "text",
     "editable": true
    },
    {
     "key": "delta",
     "label": "برچسب تغییر (Delta Badge)",
     "type": "text",
     "editable": true
    },
    {
     "key": "headline",
     "label": "توضیح اصلی عدد (Headline)",
     "type": "text",
     "editable": true
    },
    {
     "key": "spark",
     "label": "اعداد خط روند با کاما (Sparkline Values)",
     "type": "text",
     "editable": true
    },
    {
     "key": "points",
     "label": "نکات تکمیلی زیر آمار (هر خط یک مورد)",
     "type": "list",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "شاخص کلیدی گزارش",
    "value": "74",
    "suffix": "٪",
    "delta": "+۱۸٪ رشد نسبت به سال گذشته",
    "headline": "افزایش تماشای کامل ویدیوهای آموزشی با *گرافیک گام‌به‌گام*",
    "spark": "22, 31, 38, 46, 52, 65, 74",
    "points": [
     "کاهش چشمگیر خروج بینندگان در ۶۰ ثانیه اول",
     "افزایش ۲.۳ برابری ذخیره و اشتراک‌گذاری توسط مخاطبان"
    ]
   }
  }
 },
 {
  "name": "ec_flashcard",
  "js": "../templates/ec_flashcard/template.js",
  "schema": {
   "name": "ec_flashcard",
   "label": "English Convey · vocabulary flashcard (3D flip)",
   "aliases": [
    "vocab_flashcard",
    "vocab_flip",
    "فلش_کارت"
   ],
   "category": "english-convey",
   "order": 66,
   "version": 2,
   "description": "فلش‌کارت لغت · The card floats in with the English word, IPA and part of speech; on flip_at it flips in 3D (perspective, sheen, thud) to the back: the Persian meaning big, then an example in English with its translation.",
   "fields": [
    {
     "key": "front",
     "label": "the English word",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 22
    },
    {
     "key": "back_fa",
     "label": "Persian meaning (back of the card)",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 60
    },
    {
     "key": "ipa",
     "label": "IPA, e.g. /ˈɔːkwərd/",
     "type": "text",
     "editable": true
    },
    {
     "key": "pos",
     "label": "part of speech, e.g. adjective · صفت",
     "type": "text",
     "editable": true
    },
    {
     "key": "example_en",
     "label": "example sentence (English, *accent* the word)",
     "type": "text",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "example_fa",
     "label": "its Persian translation",
     "type": "text",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "flip_at",
     "label": "word of say that flips the card",
     "type": "text"
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_flashcard",
    "say": "لغت مهم امروز: awkward. معنی‌اش؟ معذب و ناجور. مثل وقتی یک سکوت عجیب بین آدم‌ها می‌افتد.",
    "front": "awkward",
    "ipa": "/ˈɔːkwərd/",
    "pos": "adjective · صفت",
    "back_fa": "معذب، *ناجور*",
    "example_en": "There was an *awkward* silence.",
    "example_fa": "یک سکوتِ معذب‌کننده حاکم شد.",
    "flip_at": "معنی‌اش"
   }
  }
 },
 {
  "name": "price_tag",
  "js": "../templates/price_tag/template.js",
  "schema": {
   "name": "price_tag",
   "label": "Price tag (swinging tag, price rolls up with a cash ding + coin burst, old price struck)",
   "aliases": [
    "price",
    "money_counter",
    "cost",
    "قیمت"
   ],
   "category": "number",
   "order": 66,
   "version": 1,
   "description": "برچسب قیمت · 'How much does it cost?': a price tag swings in on its string and settles (damped pendulum), the price rolls up on `count_at` and lands with a cash ding and a burst of coins; an optional old price gets struck through on `strike_at`; optional product photo beside it. Money payoffs, MrBeast-style.",
   "fields": [
    {
     "key": "value",
     "label": "price",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "prefix",
     "label": "prefix ($, €)",
     "type": "text"
    },
    {
     "key": "suffix",
     "label": "currency word (تومان, dollars)",
     "type": "text"
    },
    {
     "key": "label",
     "label": "what it is",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "old_value",
     "label": "old price (struck through)",
     "type": "text"
    },
    {
     "key": "strike_at",
     "label": "word of say that strikes the old price",
     "type": "text"
    },
    {
     "key": "caption",
     "label": "line under the tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "product photo",
     "type": "image"
    },
    {
     "key": "count_at",
     "label": "word of say that starts the roll",
     "type": "text"
    },
    {
     "key": "color",
     "label": "tag color",
     "type": "select",
     "options": [
      [
       "accent",
       "accent"
      ],
      [
       "danger",
       "danger"
      ],
      [
       "good",
       "good"
      ]
     ],
     "default": "accent"
    }
   ],
   "example": {
    "template": "price_tag",
    "say": "یک قهوه بیرون با دوستان. قیمتش؟ صد و هشتاد و پنج هزار تومان. پارسال نصف این بود.",
    "label": "یک قهوه با دوستان",
    "value": "185000",
    "suffix": "تومان",
    "old_value": "92000",
    "strike_at": "پارسال",
    "count_at": "قیمتش",
    "image": "../assets/coffee-counter-pour.jpg",
    "caption": "و هنوز سخت است بگویی *نه، امروز نمی‌آیم*."
   }
  }
 },
 {
  "name": "subscribe_cta",
  "js": "../templates/subscribe_cta/template.js",
  "schema": {
   "name": "subscribe_cta",
   "aliases": [
    "end-card",
    "youtube-cta",
    "دعوت-عضویت",
    "پایان-ویدیو"
   ],
   "order": 66,
   "category": "یوتیوب و پایان‌بندی (YouTube & Social)",
   "label": "دعوت به عضویت و پایان ویدیو (Subscribe CTA)",
   "description": "کارت پایانی یوتیوب با نام کانال، دکمه سابسکرایب و زنگوله متحرک و پیشنهاد ویدیوی بعدی",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "channel",
     "label": "نام کانال (Channel Name)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "handle",
     "label": "آیدی کانال (Handle)",
     "type": "text",
     "editable": true
    },
    {
     "key": "cta_text",
     "label": "پیام دعوت (CTA Message)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "button_label",
     "label": "متن دکمه (Button Label)",
     "type": "text",
     "editable": true
    },
    {
     "key": "next_video",
     "label": "پیشنهاد ویدیوی بعدی (Next Video Teaser)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "ممنون که تا پایان همراه بودید",
    "channel": "استودیو خرده‌گیر",
    "handle": "@KhordegirStudio",
    "cta_text": "اگر این تحلیل برایتان مفید بود، *عضو کانال شوید* و زنگوله را روشن کنید تا قسمت بعدی را از دست ندهید.",
    "button_label": "عضویت در کانال · Subscribe",
    "next_video": "ویدیوی پیشنهادی بعدی: چگونه روایت‌های پیچیده را ساده و ماندگار کنیم؟"
   }
  }
 },
 {
  "name": "ec_xp_recap",
  "js": "../templates/ec_xp_recap/template.js",
  "schema": {
   "name": "ec_xp_recap",
   "label": "English Convey · level-up XP recap",
   "aliases": [
    "xp_recap",
    "level_up",
    "جمع_بندی_درس"
   ],
   "category": "english-convey",
   "order": 67,
   "version": 2,
   "description": "جمع‌بندی و لول‌آپ · Each phrase learned ticks in on a checklist (check draws, a \"+XP\" chip pops), the XP bar fills and the counter rolls up; when it tops out the level badge bursts: LEVEL UP, the ring completes, confetti, the new level lands.",
   "fields": [
    {
     "key": "items",
     "label": "phrases learned [{text, fa, at}] or \"text | fa\" (≤ 6)",
     "type": "list",
     "required": true,
     "max_items": 6
    },
    {
     "key": "xp",
     "label": "total XP of the lesson",
     "type": "number",
     "min": 1,
     "max": 9999,
     "default": 150
    },
    {
     "key": "level",
     "label": "new level, e.g. 3 or سطح ۳",
     "type": "text",
     "editable": true
    },
    {
     "key": "level_from",
     "label": "level before (default: level − 1)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "headline (default: امروز یاد گرفتی / Today you learned)",
     "type": "text",
     "editable": true,
     "max_len": 40
    },
    {
     "key": "eyebrow",
     "label": "lesson tag",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_xp_recap",
    "say": "امروز پنج چیز یاد گرفتی: break the ice، hit it off، how's it going، strike up a conversation و looking forward to. رفتی سطح سه!",
    "items": [
     "break the ice | یخ جمع را شکستن",
     "hit it off | زود جور شدن",
     "How's it going? | سلام خودمانی",
     "strike up a conversation | سر صحبت را باز کردن",
     "looking forward to + ing | مشتاق بودن"
    ],
    "xp": 150,
    "level": "3"
   }
  }
 },
 {
  "name": "myth_vs_fact",
  "js": "../templates/myth_vs_fact/template.js",
  "schema": {
   "name": "myth_vs_fact",
   "aliases": [
    "myth-vs-fact",
    "باور-غلط-واقعیت",
    "رد-باور"
   ],
   "order": 67,
   "category": "مقایسه و فهرست (Compares & Lists)",
   "label": "باور غلط در برابر واقعیت (Myth vs Fact)",
   "description": "ابطال یک تصور رایج با خط‌زدن خودکار و نمایش واقعیت پژوهشی همراه با هایلایت کلیدی و عکس‌های مستند",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان اصلی (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "myth_label",
     "label": "تیتر کارت تصور/باور غلط",
     "type": "text",
     "editable": true
    },
    {
     "key": "myth_text",
     "label": "متن تصور/باور غلط",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "a_image",
     "label": "عکس سمت باور غلط (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "fact_label",
     "label": "تیتر کارت واقعیت پژوهشی",
     "type": "text",
     "editable": true
    },
    {
     "key": "fact_text",
     "label": "متن واقعیت",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "b_image",
     "label": "عکس سمت واقعیت (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "highlight_phrase",
     "label": "عبارت هایلایت در واقعیت",
     "type": "text",
     "editable": true
    },
    {
     "key": "verdict",
     "label": "جمع‌بندی پایین (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "source",
     "label": "منبع / پانویس",
     "type": "text"
    }
   ],
   "example": {
    "eyebrow": "THE MIND GAP",
    "title": "What decliners *expect* vs what inviters *report*",
    "myth_label": "YOU EXPECT",
    "myth_text": "They focus on the bare \"NO\" and stay upset.",
    "fact_label": "INVITERS REPORT",
    "fact_text": "They think about your intentions behind the decision.",
    "highlight_phrase": "intentions behind the decision",
    "layout": "SCAM"
   }
  }
 },
 {
  "name": "tier_list",
  "js": "../templates/tier_list/template.js",
  "schema": {
   "name": "tier_list",
   "label": "Tier list (S/A/B/C/D rows, items fly into their tier on their words)",
   "aliases": [
    "tierlist",
    "tiers",
    "ranking_tiers",
    "رده‌بندی"
   ],
   "category": "list",
   "order": 67,
   "version": 1,
   "description": "تیرلیست · The S/A/B/C/D tier list: rows build in, then every item flies from below into its tier on the word that names it (arc + spring + pop). Photo tiles with captions or text chips. Great for ranking habits, products, strategies ('this one goes straight to S').",
   "fields": [
    {
     "key": "items",
     "label": "items [{text, tier, image, at}]",
     "type": "list",
     "required": true,
     "max_items": 14
    },
    {
     "key": "tiers",
     "label": "tier letters (default S A B C D)",
     "type": "text",
     "default": "S A B C D"
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true,
     "max_len": 50
    }
   ],
   "example": {
    "template": "tier_list",
    "say": "راه‌های نه گفتن را رتبه‌بندی کنیم. بهانهٔ دروغ؟ دی. سکوت؟ سی. نه با توضیح کوتاه؟ آ. و نه با یک پیشنهاد جایگزین؟ مستقیم اس.",
    "title": "راه‌های *نه* گفتن، رتبه‌بندی‌شده",
    "items": [
     {
      "text": "بهانهٔ دروغ",
      "tier": "D",
      "at": "دروغ"
     },
     {
      "text": "سکوت",
      "tier": "C",
      "at": "سکوت"
     },
     {
      "text": "پیام نخوانده",
      "tier": "D",
      "at": "دی"
     },
     {
      "text": "نه + توضیح کوتاه",
      "tier": "A",
      "at": "توضیح"
     },
     {
      "text": "نه + پیشنهاد جایگزین",
      "tier": "S",
      "image": "../assets/calm-coffee.jpg",
      "at": "پیشنهاد"
     }
    ]
   }
  }
 },
 {
  "name": "ec_end_card",
  "js": "../templates/ec_end_card/template.js",
  "schema": {
   "name": "ec_end_card",
   "label": "English Convey · phrase-of-the-video end card (CTA + next video)",
   "aliases": [
    "phrase_end_card",
    "convey_end_card",
    "عبارت_ویدیو"
   ],
   "category": "english-convey",
   "order": 68,
   "version": 2,
   "description": "کارت پایانی عبارت ویدیو · A ribbon drops, the phrase lands huge with a glow and a light sweep, the IPA and Persian meaning settle, then the comment CTA pulses on the reading-start side and the next-video card slides in on the other side (end-screen slot).",
   "fields": [
    {
     "key": "phrase",
     "label": "the phrase of the video (English)",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 36
    },
    {
     "key": "meaning_fa",
     "label": "its meaning (Persian)",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 80
    },
    {
     "key": "ipa",
     "label": "IPA",
     "type": "text",
     "editable": true
    },
    {
     "key": "cta",
     "label": "comment call to action",
     "type": "text",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "next_title",
     "label": "next video title",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "next_image",
     "label": "next video thumbnail",
     "type": "image",
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "ribbon text (default: عبارت این ویدیو / Phrase of the video)",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "ec_end_card",
    "say": "عبارت این ویدیو: break the ice. حالا نوبت توست: با آن یک جمله بساز و کامنت کن. ویدیوی بعدی را از دست نده.",
    "phrase": "Break the ice",
    "ipa": "/ˌbreɪk ði ˈaɪs/",
    "meaning_fa": "سکوتِ اولِ آشنایی را شکستن و جمع را راحت کردن",
    "cta": "با break the ice یک جمله بساز و کامنت کن ↓",
    "next_title": "۱۰ جملهٔ طبیعی برای تمام کردن یک گفتگو",
    "next_image": "../assets/evening-sidewalk-cafe.jpg"
   }
  }
 },
 {
  "name": "percentage_ring",
  "js": "../templates/percentage_ring/template.js",
  "schema": {
   "name": "percentage_ring",
   "aliases": [
    "percent-ring",
    "حلقه-درصد",
    "درصد-دایره‌ای"
   ],
   "order": 68,
   "category": "داده و آمار (Data & Metrics)",
   "label": "حلقه درصدی تکی یا دوتایی (Percentage Ring)",
   "description": "نمایش فوری سهم درصدی با کمان انیمیشنی ساعتگرد، شمارنده ارقام هم‌عرض (tabular-nums) و کارت توضیح",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان شاخص (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "rings",
     "label": "حلقه‌ها (JSON یا هر خط: عنوان | درصد)",
     "type": "list",
     "required": true,
     "editable": true
    },
    {
     "key": "note",
     "label": "یادداشت تحلیلی پایین",
     "type": "text",
     "editable": true
    },
    {
     "key": "source",
     "label": "منبع آمار",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "رفتار مصرف‌کننده",
    "title": "سهم خریدهای *هیجانی* در فروشگاه‌های آنلاین",
    "rings": [
     {
      "label": "خرید بدون برنامه‌ریزی قبلی",
      "percent": 78,
      "color": "accent"
     },
     {
      "label": "پشیمانی پس از ۴۸ ساعت",
      "percent": 41,
      "color": "danger"
     }
    ],
    "note": "طراحی تایمرهای تخفیف ساختگی نرخ خرید هیجانی را نزدیک به دو برابر افزایش می‌دهد.",
    "source": "پیمایش رفتار خرید دیجیتال ۱۴۰۳"
   }
  }
 },
 {
  "name": "scale_balance",
  "js": "../templates/scale_balance/template.js",
  "schema": {
   "name": "scale_balance",
   "label": "Scale / balance (items drop into two pans on their words, the beam tips to the heavier side)",
   "aliases": [
    "balance",
    "weigh",
    "scales",
    "ترازو"
   ],
   "category": "compare",
   "order": 68,
   "version": 1,
   "description": "ترازو · Weigh two options: a balance scale builds, the items of each side drop into their pan on their words (each landing nudges the beam), then on `tip_at` the beam tips to the heavier side with a spring, that pan glows and the verdict lands. Side a is the start side (right in Persian). Cost vs benefit, fear vs reality.",
   "fields": [
    {
     "key": "a_label",
     "label": "side a label (start side)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "b_label",
     "label": "side b label",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "a_items",
     "label": "side a items (\"text | at\" or {text, at})",
     "type": "list",
     "max_items": 4
    },
    {
     "key": "b_items",
     "label": "side b items",
     "type": "list",
     "max_items": 4
    },
    {
     "key": "a_weight",
     "label": "side a weight (default = item count)",
     "type": "number"
    },
    {
     "key": "b_weight",
     "label": "side b weight",
     "type": "number"
    },
    {
     "key": "verdict",
     "label": "verdict line",
     "type": "text",
     "editable": true,
     "max_len": 80
    },
    {
     "key": "tip_at",
     "label": "word of say that tips the beam",
     "type": "text"
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "scale_balance",
    "say": "یک طرف، چند ثانیه معذب بودن. طرف دیگر، یک آخر هفتهٔ کامل که مال خودت نیست، و کمی حس دلخوری. حالا ببین کدام سنگین‌تر است.",
    "title": "واقعاً کدام *سنگین‌تر* است؟",
    "a_label": "گفتن «نه»",
    "b_label": "گفتن «بله»",
    "a_items": [
     {
      "text": "۵ ثانیه معذب بودن",
      "at": "معذب"
     }
    ],
    "b_items": [
     {
      "text": "یک آخر هفته از دست رفته",
      "at": "هفتهٔ"
     },
     {
      "text": "حس دلخوری",
      "at": "دلخوری"
     }
    ],
    "a_weight": 1,
    "b_weight": 4,
    "tip_at": "سنگین‌تر",
    "verdict": "هزینهٔ «بله»ی ناخواسته معمولاً *بیشتر* است."
   }
  }
 },
 {
  "name": "cause_chain",
  "js": "../templates/cause_chain/template.js",
  "schema": {
   "name": "cause_chain",
   "label": "Cause → effect chain (a spark runs along the path and lights each step on its word)",
   "aliases": [
    "chain_reaction",
    "cause_effect",
    "domino",
    "زنجیره"
   ],
   "category": "diagram",
   "order": 69,
   "version": 1,
   "description": "زنجیرهٔ علت و معلول · Steps sit on a path in reading order (one row up to 4, a two-row snake for 5–6); a glowing spark runs along the connector and ignites each step on the word that names it (pop + glow, its text rises). The last step is the consequence (danger red by default). The 'one thing led to another' explainer device.",
   "fields": [
    {
     "key": "steps",
     "label": "steps [{text, icon (emoji/short), sub, at}]",
     "type": "list",
     "required": true,
     "max_items": 6
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "final",
     "label": "colour of the last step",
     "type": "select",
     "options": [
      [
       "danger",
       "danger"
      ],
      [
       "accent",
       "accent"
      ]
     ],
     "default": "danger"
    }
   ],
   "example": {
    "template": "cause_chain",
    "say": "یک بله کوچک، فردا یک کار اضافه می‌شود. کار اضافه یعنی خستگی. خستگی یعنی دلخوری. و دلخوری، آخرش رابطه را خراب می‌کند.",
    "title": "چطور یک «بله» کوچک بزرگ می‌شود",
    "steps": [
     {
      "icon": "👍",
      "text": "یک «بله» کوچک",
      "at": "بله"
     },
     {
      "icon": "📋",
      "text": "کار اضافه",
      "at": "کار"
     },
     {
      "icon": "😮‍💨",
      "text": "خستگی",
      "at": "خستگی"
     },
     {
      "icon": "😤",
      "text": "دلخوری",
      "at": "دلخوری"
     },
     {
      "icon": "💔",
      "text": "رابطهٔ آسیب‌دیده",
      "at": "رابطه"
     }
    ]
   }
  }
 },
 {
  "name": "waffle_chart",
  "js": "../templates/waffle_chart/template.js",
  "schema": {
   "name": "waffle_chart",
   "aliases": [
    "waffle",
    "نمودار-وافلی",
    "وافل-۱۰۰"
   ],
   "order": 69,
   "category": "داده و نمودار (Data & Charts)",
   "label": "نمودار وافلی ۱۰×۱۰ (Waffle Chart)",
   "description": "شبکه ۱۰۰ خانه‌ای RTL که از بالا-راست به چپ پر می‌شود تا سهم دقیق از ۱۰۰٪ را بدون تحریف نشان دهد",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان نمودار (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "percent",
     "label": "درصد برجسته (۰ تا ۱۰۰)",
     "type": "number",
     "required": true,
     "editable": true
    },
    {
     "key": "highlight_label",
     "label": "عنوان سهم برجسته",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "rest_label",
     "label": "عنوان سهم باقی‌مانده",
     "type": "text",
     "editable": true
    },
    {
     "key": "takeaway",
     "label": "نکته کلیدی",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "سهم ۱۰۰تایی شفاف",
    "title": "چند درصد کاربران صفحه *اول* نتایج جستجو را ترک نمی‌کنند؟",
    "percent": 71,
    "highlight_label": "فقط صفحه اول را می‌بینند",
    "rest_label": "به صفحات بعدی هم می‌روند",
    "takeaway": "۷۱ خانه از ۱۰۰ خانه در همان صفحه نخست متوقف می‌شوند."
   }
  }
 },
 {
  "name": "counter_grid",
  "js": "../templates/counter_grid/template.js",
  "schema": {
   "name": "counter_grid",
   "label": "کارت‌های عددی",
   "description": "دو تا چهار کارت، هر کدام یک عدد که می‌شمارد و توضیح زیرش (مثل مقایسه‌ی دو گروه).",
   "aliases": [
    "counter-grid",
    "cards-numbers",
    "اعداد"
   ],
   "category": "عدد",
   "fields": [
    {
     "key": "title",
     "label": "عنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "cards",
     "label": "کارت‌ها",
     "type": "table",
     "columns": [
      [
       "value",
       "عدد"
      ],
      [
       "prefix",
       "قبل"
      ],
      [
       "suffix",
       "بعد"
      ],
      [
       "label",
       "توضیح"
      ],
      [
       "sub",
       "توضیح کوچک"
      ],
      [
       "color",
       "رنگ"
      ]
     ],
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "stagger-counters",
       "شمارش پلکانی"
      ],
      [
       "pulse-tiles",
       "کارت‌های نبض‌دار"
      ],
      [
       "editorial-grid",
       "شبکه تحریریه"
      ],
      [
       "spring-cards",
       "کارت‌های فنری"
      ],
      [
       "sweep-row",
       "ردیف کشیده"
      ],
      [
       "minimal-grid",
       "شبکه مینیمال"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "title": "آزمایش بیمه‌ی سلامت RAND",
    "cards": [
     {
      "value": 50,
      "prefix": "+",
      "suffix": "٪",
      "label": "مصرف بیشترِ خدمات درمانی وقتی برای افراد عادی رایگان شد",
      "sub": "خطر اخلاقی",
      "color": "accent"
     },
     {
      "value": 14,
      "prefix": "+",
      "suffix": "٪",
      "label": "احتمال پیش‌بینی‌شده‌ی مرگ در کم‌درآمدهای دارای فشار خون بالا",
      "sub": "وقتی هزینه روی دوششون گذاشتند",
      "color": "danger"
     }
    ],
    "source": "Manning et al., 1987; Newhouse, 1993",
    "layout": "SLIDE"
   },
   "order": 70,
   "version": 1
  }
 },
 {
  "name": "globe_spin",
  "js": "../templates/globe_spin/template.js",
  "schema": {
   "name": "globe_spin",
   "label": "Globe spin (dotted 3D globe rotates to a place, its dots light up, label card)",
   "aliases": [
    "globe",
    "earth_spin",
    "spin_to_country",
    "کره_زمین"
   ],
   "category": "map",
   "order": 70,
   "version": 1,
   "description": "چرخش کره زمین · A dotted 3D globe (orthographic, shaded) spins from far away to the place, tilts to its latitude and pushes in; the place's dots light up in the accent, a pin ring pulses and a label card (place, region, fact) lands on the start side. Name a known place (Tehran / تهران, Iran / ایران, Paris, Tokyo …) or give lat/lon. The 'where in the world' opener.",
   "fields": [
    {
     "key": "place",
     "label": "known place name (or use lat/lon)",
     "type": "text",
     "editable": true
    },
    {
     "key": "lat",
     "label": "latitude",
     "type": "number"
    },
    {
     "key": "lon",
     "label": "longitude",
     "type": "number"
    },
    {
     "key": "label",
     "label": "name on the card (default place)",
     "type": "text",
     "editable": true
    },
    {
     "key": "region",
     "label": "region / subtitle",
     "type": "text",
     "editable": true
    },
    {
     "key": "fact",
     "label": "one fact",
     "type": "textarea",
     "editable": true,
     "max_len": 120
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text"
    },
    {
     "key": "radius",
     "label": "lit radius in degrees (country ≈ 5–12, city ≈ 2)",
     "type": "number",
     "min": 1,
     "max": 30
    },
    {
     "key": "from_lon",
     "label": "start longitude of the spin",
     "type": "number"
    },
    {
     "key": "land_at",
     "label": "word of say on which it lands",
     "type": "text"
    }
   ],
   "example": {
    "template": "globe_spin",
    "say": "این آزمایش نه در آمریکا، بلکه در ایران تکرار شد. با هزار و دویست دانشجو.",
    "place": "ایران",
    "label": "ایران",
    "region": "تهران، شیراز و مشهد",
    "fact": "تکرار آزمایش با *۱٬۲۰۰* دانشجو در سه شهر.",
    "radius": 8,
    "land_at": "ایران"
   }
  }
 },
 {
  "name": "name_tag",
  "js": "../templates/name_tag/template.js",
  "schema": {
   "name": "name_tag",
   "label": "Name tag / lower third over a photo",
   "aliases": [
    "lower-third-v2",
    "nametag",
    "name_super",
    "زیرنویس_نام"
   ],
   "category": "people",
   "order": 70,
   "version": 2,
   "description": "زیرنویس نام (لوور تِرد) · Full-frame photo with a slow push; an accent bar wipes in at the lower corner, the name plate slides out of it, the role plate follows, an optional badge chip pops above. The centre of the frame stays clear.",
   "fields": [
    {
     "key": "name",
     "label": "name",
     "type": "text",
     "required": true,
     "editable": true,
     "max_len": 32
    },
    {
     "key": "role",
     "label": "role / affiliation",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "badge",
     "label": "badge chip (e.g. 'researcher')",
     "type": "text"
    },
    {
     "key": "image",
     "label": "full-frame photo",
     "type": "image",
     "required": true
    },
    {
     "key": "side",
     "label": "side",
     "type": "select",
     "options": [
      [
       "start",
       "reading start"
      ],
      [
       "end",
       "reading end"
      ]
     ],
     "default": "start"
    },
    {
     "key": "at",
     "label": "word of say that brings the tag in",
     "type": "text"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text"
    }
   ],
   "example": {
    "template": "name_tag",
    "say": "سولومون اَش، روان‌شناس لهستانی‌تبار آمریکایی، این آزمایش را در سال ۱۹۵۱ طراحی کرد.",
    "name": "سولومون اَش",
    "role": "روان‌شناس اجتماعی · کالج سوارتمور",
    "badge": "۱۹۵۱",
    "image": "../assets/university-lecture-seats.jpg",
    "at": "سولومون"
   }
  }
 },
 {
  "name": "slope_chart",
  "js": "../templates/slope_chart/template.js",
  "schema": {
   "name": "slope_chart",
   "aliases": [
    "slope-graph",
    "نمودار-شیب",
    "شیب-دو-نقطه"
   ],
   "order": 70,
   "category": "داده و نمودار (Data & Charts)",
   "label": "نمودار شیب دو نقطه‌ای (Slope Chart)",
   "description": "نمایش جهت و شدت تغییر بین دو مقطع زمانی (گذشته و حال) با رسم خطوط رابط، نقاط هدف و برجسته‌سازی مسیرها",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان مقایسه (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "t1_label",
     "label": "برچسب مقطع اول (مثلاً ۱۳۹۸)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "t2_label",
     "label": "برچسب مقطع دوم (مثلاً ۱۴۰۳)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "series",
     "label": "ردیف‌ها (برچسب | مقدار اول | مقدار دوم)",
     "type": "list",
     "required": true,
     "editable": true
    },
    {
     "key": "unit",
     "label": "واحد عددی",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "روند دو نقطه‌ای",
    "title": "تغییر سهم *هزینه‌های روزمره* در سبد خانوار",
    "t1_label": "۱۳۹۵",
    "t2_label": "۱۴۰۳",
    "unit": "٪",
    "series": [
     {
      "label": "مسکن و اجاره",
      "v1": 31,
      "v2": 48,
      "highlight": true
     },
     {
      "label": "خوراکی",
      "v1": 24,
      "v2": 29
     },
     {
      "label": "حمل‌ونقل",
      "v1": 14,
      "v2": 11
     },
     {
      "label": "فرهنگ و فراغت",
      "v1": 9,
      "v2": 4
     }
    ]
   }
  }
 },
 {
  "name": "dumbbell_range",
  "js": "../templates/dumbbell_range/template.js",
  "schema": {
   "name": "dumbbell_range",
   "aliases": [
    "dumbbell",
    "نمودار-دمبلی",
    "شکاف-دو-مقدار"
   ],
   "order": 71,
   "category": "داده و نمودار (Data & Charts)",
   "label": "نمودار دمبلی / شکاف دو مقدار (Dumbbell Range)",
   "description": "نمایش فاصله و شکاف عددی بین دو گروه در چند ردیف RTL با خط رابط و برچسب اختلاف (Δ)",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان شکاف (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "label_a",
     "label": "نام گروه اول (دایره پایه)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "label_b",
     "label": "نام گروه دوم (دایره هدف)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "rows",
     "label": "ردیف‌ها (برچسب | مقدار اول | مقدار دوم)",
     "type": "list",
     "required": true,
     "editable": true
    },
    {
     "key": "unit",
     "label": "واحد",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "تحلیل شکاف عملکرد",
    "title": "فاصله *توقع کاربران* تا واقعیت پشتیبانی آنلاین",
    "label_a": "وضعیت فعلی",
    "label_b": "انتظار کاربران",
    "unit": "٪",
    "rows": [
     {
      "label": "پاسخ‌گویی زیر ۵ دقیقه",
      "a": 34,
      "b": 86
     },
     {
      "label": "حل مشکل در تماس اول",
      "a": 48,
      "b": 79
     },
     {
      "label": "شفافیت پیگیری سفارش",
      "a": 52,
      "b": 91
     }
    ]
   }
  }
 },
 {
  "name": "flight_route",
  "js": "../templates/flight_route/template.js",
  "schema": {
   "name": "flight_route",
   "label": "Flight route (dotted map, plane flies the great-circle arc stop to stop, km odometer)",
   "aliases": [
    "route_map",
    "travel_route",
    "flight_path",
    "مسیر_پرواز"
   ],
   "category": "map",
   "order": 71,
   "version": 1,
   "description": "مسیر سفر · A journey on a dotted world map: the camera frames the route, a plane (or car/ship) flies the great-circle arc stop to stop — each leg starts on the word that names its destination — a dashed trail draws behind it, each stop drops a pin + label and a distance odometer counts the kilometres. Stops by known city name (Tehran / تهران, Istanbul, London …) or lat/lon.",
   "fields": [
    {
     "key": "stops",
     "label": "stops [{place, lat, lon, label, at}] (2–5)",
     "type": "list",
     "required": true,
     "max_items": 5
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true,
     "max_len": 50
    },
    {
     "key": "mode",
     "label": "vehicle",
     "type": "select",
     "options": [
      [
       "plane",
       "plane"
      ],
      [
       "car",
       "car"
      ],
      [
       "ship",
       "ship"
      ]
     ],
     "default": "plane"
    },
    {
     "key": "unit",
     "label": "unit",
     "type": "select",
     "options": [
      [
       "km",
       "km"
      ],
      [
       "mi",
       "miles"
      ]
     ],
     "default": "km"
    },
    {
     "key": "show_distance",
     "label": "distance odometer",
     "type": "select",
     "options": [
      [
       "true",
       "show"
      ],
      [
       "false",
       "hide"
      ]
     ],
     "default": "true"
    }
   ],
   "example": {
    "template": "flight_route",
    "say": "پژوهشگرها از تهران شروع کردند، به استانبول رفتند و آخر سر در لندن همان آزمایش را تکرار کردند.",
    "title": "یک آزمایش، *سه* شهر",
    "stops": [
     {
      "place": "تهران",
      "label": "تهران"
     },
     {
      "place": "استانبول",
      "label": "استانبول",
      "at": "استانبول"
     },
     {
      "place": "لندن",
      "label": "لندن",
      "at": "لندن"
     }
    ]
   }
  }
 },
 {
  "name": "history_map",
  "js": "../templates/history_map/template.js",
  "schema": {
   "name": "history_map",
   "label": "History map (projected vector layers or registry base map; places, features, labels, legend from data; deterministic camera)",
   "aliases": [
    "historical_map",
    "نقشه_تاریخی"
   ],
   "category": "map",
   "order": 72,
   "version": 2,
   "history_scene": true,
   "description": "نقشه‌ی تاریخی · Historical documentary map scene (HSD contract). Two modes. Map mode (Phase 2.1): `map: {projection, bounds, basemap}` projects lon/lat features (land, water, coastline, river, lake, mountain, forest, desert, borders, empire, province, city, capital, port, fortress, road, trade_route, military_route, battle, annotation) through equirectangular / web_mercator / natural_earth into an ordered, configurable layer stack styled from the theme's atlas tokens, with collision-free deterministic labels and an automatic legend; the basemap is a registry geojson (e.g. Natural Earth, public domain). Image mode (Phase 1.3): `map_asset` = a registry base image with normalised places. Timing from events (reveal / place); one deterministic camera move. Military units (Phase 3.1, map mode): `sides`, `units` drawn from a registry unit pack with formations, facing and honest strength labels. Camera choreography and route animation (Phase 2.2). Battle movements (Phase 3.2): move_unit / unit_state / unit_strength / engage events and named `phases`. Territory states (Phase 2.3, map mode): `polities` + empire/province features with `polity`, `valid` (date range), `status` (controlled|claimed), `boundary` (defined|approximate|conjectural), changed by reveal_territory / transition_territory events (expansion, loss, fragmentation, merge, replace; crossfade or morph), one label per polity and a date chip. Historical networks (Phase 4.2, map mode): `hubs` at sites, `links` with goods / migrating groups, direction and an ordinal volume (never an invented number), drawn growing hub to hub with moving flow marks, hub pulses, reveal by date or event and highlight_path. Map integration (Phase 2.4): vertical 9:16 layouts of the cartouche, date chip, phase card, legend and sides key; map_transition carries the base map across beats.",
   "fields": [
    {
     "key": "title",
     "label": "Scene title (optional cartouche)",
     "type": "text",
     "editable": true
    },
    {
     "key": "period_label",
     "label": "Period label shown under the title (never a machine date)",
     "type": "text",
     "editable": true
    },
    {
     "key": "map_asset",
     "label": "Image mode: base map asset id from the history asset registry (e.g. map.synthetic.open_valley); not with map",
     "type": "text"
    },
    {
     "key": "map",
     "label": "Map mode: {projection: equirectangular|web_mercator|natural_earth, bounds: [west, south, east, north], basemap: registry geojson id, center_lon, standard_parallel, graticule_step}",
     "type": "text"
    },
    {
     "key": "features",
     "label": "features [{id, kind, geometry: {type: point|line|multiline|polygon|multipolygon, coordinates, space: lonlat|normalized}, label, priority, label_at, certainty, date, date_label, source_refs, style: {color: atlas token, line, width}; territory states: polity, valid, status, boundary}] (map mode)",
     "type": "list",
     "max_items": 400
    },
    {
     "key": "layers",
     "label": "Ordered layer stack (map mode): ids or {id, visible, opacity} from water, land, terrain, desert, forest, lakes, rivers, coastline, graticule, territories, borders_modern, borders_historical, roads, routes, symbols, labels, legend",
     "type": "list"
    },
    {
     "key": "legend",
     "label": "legend {show, title, position: bottom_right|bottom_left|top_right|top_left} (map mode)",
     "type": "text"
    },
    {
     "key": "unit_pack",
     "label": "Units (map mode, Phase 3.1): registry id of the unit pack the units draw from (e.g. units.app6.neutral, units.classical.achaemenid_greek)",
     "type": "text"
    },
    {
     "key": "sides",
     "label": "sides [{id, label, color: atlas token}] — the belligerents (map mode)",
     "type": "list",
     "max_items": 8
    },
    {
     "key": "units",
     "label": "units [{id, side, type, anchor: [x, y] normalised, certainty, label, unit_pack, formation: preset|{type, blocks, frontage, depth, spacing, ranks, curve}, facing: degrees|compass, placement: schematic|approximate|attested, strength: {certainty, value|range, label, basis, source_refs, note}, source_refs}] (map mode)",
     "type": "list",
     "max_items": 60
    },
    {
     "key": "polities",
     "label": "polities [{id, label, color: atlas token, label_at: [lon, lat], priority}] — who the territory states belong to (map mode, Phase 2.3)",
     "type": "list",
     "max_items": 12
    },
    {
     "key": "phases",
     "label": "Battle phases (Phase 3.2, map mode): [{id, label, at_s, duration_s, certainty, caption, source_refs}] — named time windows shown as a phase card (top right); no overlaps",
     "type": "list",
     "max_items": 12
    },
    {
     "key": "network",
     "label": "Network (map mode, Phase 4.2): {kind: trade|migration|mixed, paths: schematic|approximate, pulse: major|all|none, flow: true|false}",
     "type": "text"
    },
    {
     "key": "hubs",
     "label": "hubs [{id, site: place / point-feature id, importance: major|secondary|minor, kind: port|market|caravan_city|capital|city|waystation|origin|destination|gateway, certainty, source_refs, note}] (map mode)",
     "type": "list",
     "max_items": 40
    },
    {
     "key": "links",
     "label": "links [{id, from: hub, to: hub, certainty, kind: trade|migration|other, direction: forward|reverse|both|unknown, goods, groups, volume: {rank: major|moderate|minor|unknown, certainty, basis, source_refs, note, label}, via: [[lon, lat]], curve, date, label, source_refs, note}] (map mode)",
     "type": "list",
     "max_items": 80
    },
    {
     "key": "places",
     "label": "places [{id, label, x, y, certainty, kind, priority, source_refs}] — x/y normalised 0..1 (up to 40)",
     "type": "list",
     "max_items": 40
    },
    {
     "key": "period",
     "label": "Machine date / range of the scene (HSD 1.1, e.g. 550 BCE/450 BCE)",
     "type": "text"
    },
    {
     "key": "events",
     "label": "events [{id, action: reveal|place|reveal_route|follow_route|reveal_territory|transition_territory|move_unit|unit_state|unit_strength|engage|reveal_network|highlight_path, target | targets, at_s | cue+fallback_s, duration_s, ease, stagger_s; transition_territory: from, to, change, mode, hold_s, date_label; reveal_network: order: listed|date; highlight_path: path: [hub ids]}] — move_unit {to | path, formation, facing}; unit_state {state: routed|withdrawing|destroyed|active, certainty, source_refs}; unit_strength {strength, casualties}; engage {against, certainty, source_refs, label}",
     "type": "list"
    },
    {
     "key": "map_transition",
     "label": "Transition between map beats (Phase 2.4, map mode): {in: reveal|carry, out: hold|clear, duration_s} — carry: open on the previous map slide's base map (same map, camera starting where it ended) and fade the data layers in; clear: fade the data layers out over the slide's last duration_s",
     "type": "text"
    },
    {
     "key": "doc_transition",
     "label": "Documentary scene transition (Phase 5.3, HSD 1.14): {in: cut|carry|push|match, out: cut|clear|push, duration_s, place, focus} — carry / push open on the previous slide's bare document paper (it ends with out: clear | push) and fade the content in (push also moves forward, scaling about focus [x, y]); match opens through an iris at the previous map slide's place (place: its id) where that map ends; clear / push fade the content out to the paper over the last duration_s",
     "type": "text"
    },
    {
     "key": "camera",
     "label": "camera {from:{x,y,zoom}, to:{x,y,zoom}, at_s, duration_s, ease} — normalised centre, zoom 1–8",
     "type": "text"
    },
    {
     "key": "camera_formats",
     "label": "Camera per export format (HSD 1.10, map mode): {\"9:16\": <camera>} replaces camera at that format only (16:9 keeps camera). A choreography may set min_zoom: contain (zoom out below the cover scale: the map becomes an inset on a paper mat) and views {fit: [ids], inset: boxes, padding} (fit inside the frame minus the cartouche, date chip, phase card, legend and sides key)",
     "type": "text"
    },
    {
     "key": "label_formats",
     "label": "Labels per export format (HSD 1.11, map mode): {\"9:16\": {<label id>: {label: <shorter text>, priority: primary | secondary | minor}}} changes a feature, place, polity or network-link label at that format only (16:9 keeps the authored labels)",
     "type": "text"
    },
    {
     "key": "id",
     "label": "Stable scene id (slug)",
     "type": "text"
    },
    {
     "key": "contract",
     "label": "HSD contract of the scene (default: the project's)",
     "type": "text"
    },
    {
     "key": "coordinate_space",
     "label": "Coordinate space (map_viewbox)",
     "type": "text"
    },
    {
     "key": "source_refs",
     "label": "Scene-level source ids",
     "type": "list"
    },
    {
     "key": "asset_refs",
     "label": "Other registry asset ids the scene uses",
     "type": "list"
    }
   ],
   "example": {
    "template": "history_map",
    "say": "A small settlement grew where the river leaves the hills.",
    "title": "Synthetic valley",
    "period_label": "Synthetic period (no real date)",
    "id": "scene.synthetic.valley",
    "seed": 3,
    "coordinate_space": "map_viewbox",
    "map_asset": "map.synthetic.open_valley",
    "places": [
     {
      "id": "place.synthetic.ford",
      "label": "Ford settlement",
      "x": 0.4,
      "y": 0.62,
      "certainty": "low",
      "kind": "settlement",
      "priority": "primary"
     }
    ],
    "events": [
     {
      "id": "ev.reveal",
      "action": "reveal",
      "at_s": 0,
      "duration_s": 0.8,
      "ease": "soft_out"
     },
     {
      "id": "ev.ford",
      "action": "place",
      "target": "place.synthetic.ford",
      "at_s": 0.9,
      "duration_s": 0.6,
      "ease": "gentle_settle"
     }
    ],
    "camera": {
     "from": {
      "x": 0.5,
      "y": 0.5,
      "zoom": 1
     },
     "to": {
      "x": 0.42,
      "y": 0.6,
      "zoom": 1.6
     },
     "at_s": 0.3,
     "duration_s": 2.2,
     "ease": "slow_in_out"
    }
   }
  }
 },
 {
  "name": "quote_cinematic",
  "js": "../templates/quote_cinematic/template.js",
  "schema": {
   "name": "quote_cinematic",
   "label": "Cinematic quote (performed words, portrait ring)",
   "aliases": [
    "quote_v2",
    "big_quote",
    "نقل_قول"
   ],
   "category": "people",
   "order": 72,
   "version": 2,
   "description": "نقل‌قول سینمایی · Giant quotation marks pop, the quote's words rise in sync with the narration (*starred* words in the accent), the author's round portrait pops with a drawing ring, name + role settle under an accent rule.",
   "fields": [
    {
     "key": "quote",
     "label": "the quote (real, attributable)",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 160
    },
    {
     "key": "author",
     "label": "author",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "role",
     "label": "role",
     "type": "text",
     "editable": true
    },
    {
     "key": "year",
     "label": "year",
     "type": "text"
    },
    {
     "key": "image",
     "label": "portrait photo",
     "type": "image"
    },
    {
     "key": "source",
     "label": "source",
     "type": "text"
    }
   ],
   "example": {
    "template": "quote_cinematic",
    "say": "گافمن نوشت: همهٔ دنیا صحنهٔ نمایش نیست، اما پیدا کردن جاهایی که نیست کار ساده‌ای نیست.",
    "quote": "همهٔ دنیا *صحنهٔ نمایش* نیست، اما پیدا کردن جاهایی که نیست کار ساده‌ای نیست.",
    "author": "اروینگ گافمن",
    "role": "جامعه‌شناس",
    "year": "1959",
    "image": "../assets/vintage-manuscript-desk.jpg",
    "source": "Goffman, The Presentation of Self in Everyday Life (1959)"
   }
  }
 },
 {
  "name": "spotlight_focus",
  "js": "../templates/spotlight_focus/template.js",
  "schema": {
   "name": "spotlight_focus",
   "label": "Spotlight focus (photo dims + blurs except a spotlight that glides between spots on their words)",
   "aliases": [
    "spotlight",
    "focus_blur",
    "look_here",
    "نورافکن"
   ],
   "category": "photo",
   "order": 72,
   "version": 1,
   "description": "نورافکن روی عکس · 'Look here': the photo dims and blurs except a sharp spotlight that glides from spot to spot on the narration words; a ring traces each spot, its label chip lands beside it and the camera leans in. Starts fully clear so the cut never opens dark. 1–4 spots, coordinates in % of the frame.",
   "fields": [
    {
     "key": "image",
     "label": "photo",
     "type": "image",
     "required": true
    },
    {
     "key": "spots",
     "label": "spots [{x, y, r (% of height), label, at}]",
     "type": "list",
     "required": true,
     "max_items": 4
    },
    {
     "key": "dim",
     "label": "darkness outside the spot (0–0.95)",
     "type": "number",
     "min": 0,
     "max": 0.95
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "spotlight_focus",
    "say": "در این آزمایش، همه جواب غلط را انتخاب می‌کنند. اما به این زن نگاه کن. و بعد به چهره‌اش.",
    "image": "../assets/asch-conformity.jpg",
    "spots": [
     {
      "x": 49,
      "y": 45,
      "r": 20,
      "label": "شرکت‌کنندهٔ واقعی",
      "at": "زن"
     },
     {
      "x": 48.5,
      "y": 32,
      "r": 9,
      "label": "تردید",
      "at": "چهره‌اش"
     }
    ]
   }
  }
 },
 {
  "name": "waterfall_chart",
  "js": "../templates/waterfall_chart/template.js",
  "schema": {
   "name": "waterfall_chart",
   "aliases": [
    "waterfall",
    "نمودار-آبشاری",
    "تغییرات-تجمعی"
   ],
   "order": 72,
   "category": "داده و نمودار (Data & Charts)",
   "label": "نمودار آبشاری تغییرات تجمعی (Waterfall Chart)",
   "description": "نمایش گام‌به‌گام افزایش و کاهش‌ها از نقطه شروع تا نتیجه نهایی با خطوط رابط نقطه‌چین و ستون کل",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان تحلیل (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "steps",
     "label": "گام‌ها (برچسب | مقدار +/-)",
     "type": "list",
     "required": true,
     "editable": true
    },
    {
     "key": "total_label",
     "label": "عنوان ستون نهایی",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "unit",
     "label": "واحد",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "تحلیل سود و هزینه",
    "title": "از *۱۰۰ واحد* درآمد ناخالص چقدر باقی می‌ماند؟",
    "total_label": "سود خالص",
    "unit": "واحد",
    "steps": [
     {
      "label": "فروش کل",
      "delta": 100,
      "isStart": true
     },
     {
      "label": "هزینه تولید",
      "delta": -42
     },
     {
      "label": "تبلیغات",
      "delta": -18
     },
     {
      "label": "درآمد جانبی",
      "delta": 12
     },
     {
      "label": "مالیات",
      "delta": -14
     }
    ]
   }
  }
 },
 {
  "name": "gauge_meter",
  "js": "../templates/gauge_meter/template.js",
  "schema": {
   "name": "gauge_meter",
   "aliases": [
    "gauge",
    "عقربه-سنج",
    "گیج-شاخص"
   ],
   "order": 73,
   "category": "داده و آمار (Data & Metrics)",
   "label": "عقربه‌سنج / گیج شاخص (Gauge Meter)",
   "description": "نمایشگر نیم‌دایره‌ای ریسک یا وضعیت با نواحی رنگی، حرکت قطعی عقربه تا امتیاز هدف و نشان وضعیت فنری",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان شاخص (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "value",
     "label": "مقدار شاخص",
     "type": "number",
     "required": true,
     "editable": true
    },
    {
     "key": "min_val",
     "label": "حداقل مقیاس",
     "type": "number",
     "editable": true
    },
    {
     "key": "max_val",
     "label": "حداکثر مقیاس",
     "type": "number",
     "editable": true
    },
    {
     "key": "status_label",
     "label": "برچسب وضعیت (مثلاً منطقه هشدار)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "note",
     "label": "توضیح پایین",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "شاخص آمادگی",
    "title": "فشار روانی تصمیم‌گیری در خریدهای *لحظه‌ای*",
    "value": 78,
    "min_val": 0,
    "max_val": 100,
    "status_label": "ناحیه پرریسک (بالا)",
    "note": "امتیاز بالای ۷۵ نشان‌دهنده غلبه هیجان کوتاه‌مدت بر ارزیابی منطقی است."
   }
  }
 },
 {
  "name": "history_timeline",
  "js": "../templates/history_timeline/template.js",
  "schema": {
   "name": "history_timeline",
   "label": "History timeline (parallel lanes, BCE/CE axis, uncertain dates drawn honestly)",
   "aliases": [
    "historical_timeline",
    "parallel_timeline",
    "گاه‌شمار_تاریخی"
   ],
   "category": "timeline",
   "order": 73,
   "version": 1,
   "history_scene": true,
   "description": "گاه‌شمار تاریخی · Historical documentary timeline scene (HSD contract). Draws the scene's `chronology` (dated claims with certainty and sources) on a proportional BCE/CE axis: one or more parallel `lanes` (civilizations, empires, dynasties, rulers, wars), period bars for date ranges and dots for single dates. Ticks never show a year 0 and adapt to the zoom. Uncertainty is drawn, never hidden: circa = feathered edge + 'c.', decade/century = an edge that fades across the stated interval, open end = chevron to the axis edge, unknown end = dashed '?' stub; certainty low/disputed/unknown get their own fill and a note under the label. Overlapping or simultaneous items stack into rows deterministically. `timeline.range` states the axis; `timeline.view` moves the camera over time (zoom/pan); `timeline.playhead` sweeps a year cursor; `events` reveal / place / highlight items at explicit times.",
   "fields": [
    {
     "key": "title",
     "label": "Scene title (optional cartouche)",
     "type": "text",
     "editable": true
    },
    {
     "key": "period_label",
     "label": "Period label shown under the title (never a machine date)",
     "type": "text",
     "editable": true
    },
    {
     "key": "lanes",
     "label": "lanes [{id, label, color (atlas token), kind}] — 1–6 parallel tracks",
     "type": "list",
     "max_items": 6
    },
    {
     "key": "chronology",
     "label": "chronology [{id, label, date, certainty, lane, date_label, source_refs}] — date: '53 BCE', 'c. 550 BCE/330 BCE', '260-06/?', '5th century BCE' (1–40)",
     "type": "list",
     "required": true,
     "max_items": 40
    },
    {
     "key": "timeline",
     "label": "timeline {range: {start, end}, view: {from: {start, end}, to: {start, end}, at_s, duration_s, ease}, playhead: {from, to, at_s, duration_s, ease}}",
     "type": "text",
     "required": true
    },
    {
     "key": "events",
     "label": "events [{id, action: reveal|place|highlight, target, at_s | cue+fallback_s, duration_s, ease}] — reveal without target = axis + lanes",
     "type": "list"
    },
    {
     "key": "id",
     "label": "Stable scene id (slug)",
     "type": "text"
    },
    {
     "key": "contract",
     "label": "HSD contract of the scene (default: the project's)",
     "type": "text"
    },
    {
     "key": "period",
     "label": "Machine date/range of the scene (optional)",
     "type": "text"
    },
    {
     "key": "chronology_order",
     "label": "chronological | editorial (optional ordering claim)",
     "type": "text"
    },
    {
     "key": "source_refs",
     "label": "Scene-level source ids",
     "type": "list"
    },
    {
     "key": "doc_transition",
     "label": "Documentary scene transition (Phase 5.3, HSD 1.14): {in: cut|carry|push|match, out: cut|clear|push, duration_s, place, focus} — carry / push open on the previous slide's bare document paper (it ends with out: clear | push) and fade the content in (push also moves forward, scaling about focus [x, y]); match opens through an iris at the previous map slide's place (place: its id) where that map ends; clear / push fade the content out to the paper over the last duration_s",
     "type": "text"
    }
   ],
   "example": {
    "template": "history_timeline",
    "say": "Two powers met at the edge of their worlds.",
    "duration": 8,
    "title": "Rome and Parthia",
    "period_label": "1st century BCE",
    "id": "scene.example.rome-parthia",
    "seed": 1,
    "lanes": [
     {
      "id": "rome",
      "label": "Rome",
      "color": "atlasRust",
      "kind": "state"
     },
     {
      "id": "iran",
      "label": "Iran",
      "color": "atlasSea",
      "kind": "empire"
     }
    ],
    "chronology": [
     {
      "id": "ev.example.carrhae",
      "label": "Battle of Carrhae",
      "date": "53 BCE",
      "certainty": "low",
      "lane": "rome"
     },
     {
      "id": "ev.example.parthia",
      "label": "Parthian Empire",
      "date": "c. 247 BCE/c. 224",
      "certainty": "low",
      "lane": "iran"
     }
    ],
    "timeline": {
     "range": {
      "start": "300 BCE",
      "end": "300"
     }
    },
    "events": [
     {
      "id": "cue.axis",
      "action": "reveal",
      "at_s": 0,
      "duration_s": 0.8,
      "ease": "soft_out"
     },
     {
      "id": "cue.parthia",
      "action": "reveal",
      "target": "ev.example.parthia",
      "at_s": 1.0,
      "duration_s": 1.2,
      "ease": "slow_in_out"
     },
     {
      "id": "cue.carrhae",
      "action": "place",
      "target": "ev.example.carrhae",
      "at_s": 2.4,
      "duration_s": 0.6,
      "ease": "gentle_settle"
     }
    ]
   }
  }
 },
 {
  "name": "magnifier_text",
  "js": "../templates/magnifier_text/template.js",
  "schema": {
   "name": "magnifier_text",
   "label": "Magnifier on text (a lens reads the page and stops on the key phrase, marker sweeps)",
   "aliases": [
    "magnifier",
    "loupe",
    "fine_print",
    "ذره‌بین"
   ],
   "category": "document",
   "order": 73,
   "version": 1,
   "description": "ذره‌بین روی متن · The fine print: a paper page holds a paragraph, a magnifying glass drifts along the lines as if reading, then on `target_at` glides onto the `target` phrase and holds while a marker sweeps it — in the page and, magnified 2.2×, inside the lens (a real copy of the page, Persian letters joined). Contracts, studies, terms and conditions.",
   "fields": [
    {
     "key": "text",
     "label": "paragraph",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 600
    },
    {
     "key": "target",
     "label": "exact phrase of the paragraph to stop on",
     "type": "text",
     "required": true
    },
    {
     "key": "target_at",
     "label": "word of say on which the lens lands",
     "type": "text"
    },
    {
     "key": "title",
     "label": "page heading",
     "type": "text",
     "editable": true
    },
    {
     "key": "citation",
     "label": "citation line on the page",
     "type": "text"
    },
    {
     "key": "zoom",
     "label": "lens zoom (1.4–3.2)",
     "type": "number",
     "min": 1.4,
     "max": 3.2
    },
    {
     "key": "image",
     "label": "desk backdrop",
     "type": "image"
    }
   ],
   "example": {
    "template": "magnifier_text",
    "say": "مقاله را خط به خط خواندیم. یک جمله در وسطش بود که همه از آن رد شده بودند: مردم تقریباً نصف واقعیت را تخمین زدند.",
    "title": "یافته‌های پژوهش",
    "text": "در این مطالعه از شرکت‌کنندگان خواسته شد پیش‌بینی کنند برای گرفتن یک پاسخ مثبت باید از چند غریبه درخواست کنند. نتایج نشان داد که شرکت‌کنندگان احتمال موافقت دیگران را تقریباً نصف مقدار واقعی تخمین زدند؛ یعنی در عمل، مردم بسیار بیشتر از آنچه فکر می‌کنیم حاضرند کمک کنند. این الگو در هر سه آزمایش تکرار شد.",
    "target": "تقریباً نصف مقدار واقعی",
    "target_at": "نصف",
    "image": "../assets/journal-writing-desk.jpg",
    "citation": "Flynn & Lake (2008), JPSP 95(1)"
   }
  }
 },
 {
  "name": "decode_fact",
  "js": "../templates/decode_fact/template.js",
  "schema": {
   "name": "decode_fact",
   "label": "Decode fact ('did you know?' glitch card: the fact decodes from scrambled glyphs)",
   "aliases": [
    "did_you_know",
    "glitch_fact",
    "brain_fact",
    "آیا_می‌دانستی"
   ],
   "category": "text",
   "order": 74,
   "version": 1,
   "description": "آیا می‌دانستی؟ · A glitchy 'did you know?' card: scanlines + flicker, the eyebrow glitches in with an RGB split, then on `decode_at` the fact decodes from scrambled glyphs into the real sentence (Persian letters stay joined), an optional big stat decodes beside it and the icon pulses. A fast pattern interrupt for a surprising fact.",
   "fields": [
    {
     "key": "fact",
     "label": "the fact (one sentence)",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 140
    },
    {
     "key": "eyebrow",
     "label": "eyebrow (default: Did you know?)",
     "type": "text"
    },
    {
     "key": "stat",
     "label": "big stat (optional)",
     "type": "text"
    },
    {
     "key": "stat_label",
     "label": "stat label",
     "type": "text"
    },
    {
     "key": "icon",
     "label": "icon (emoji, default 🧠)",
     "type": "text"
    },
    {
     "key": "decode_at",
     "label": "word of say that starts the decode",
     "type": "text"
    }
   ],
   "example": {
    "template": "decode_fact",
    "say": "آیا می‌دانستی؟ مغز تو یک طرد اجتماعی را تقریباً در همان ناحیه‌ای پردازش می‌کند که درد فیزیکی را.",
    "fact": "مغز، طرد اجتماعی را در همان ناحیه‌ای پردازش می‌کند که درد فیزیکی را.",
    "stat": "1",
    "stat_label": "ناحیهٔ مشترک: قشر کمربندی قدامی",
    "decode_at": "طرد"
   }
  }
 },
 {
  "name": "history_evidence",
  "js": "../templates/history_evidence/template.js",
  "schema": {
   "name": "history_evidence",
   "label": "History evidence still (original, replica, reconstruction or illustration — always labelled)",
   "aliases": [
    "historical_evidence",
    "evidence_still",
    "سند_تاریخی"
   ],
   "category": "history",
   "order": 74,
   "version": 1,
   "history_scene": true,
   "description": "سند تاریخی · Historical documentary evidence still (HSD 1.12, Phase 5.1). Shows ONE evidence record from the scene's `evidence` list (evidence_view.show): the registry image fitted on the atlas paper, a provenance tag in its top-left corner that says what it is — ORIGINAL / ARCHIVAL PHOTOGRAPH / RESTORED ORIGINAL / REPLICA / RECONSTRUCTION / ILLUSTRATION / SYNTHETIC FIXTURE with a plain qualifier — and a caption card (label · date of the thing, where it is held or what a reconstruction is based on, the asset credit). The tag fades in and out with the image, so a reconstruction is never on screen unlabelled; lint refuses an image shown as more authentic than its registry record, a reconstruction passed off as a photograph, an accession number without a museum / archive record, and a hidden tag on anything but an original. Phase 5.2 (HSD 1.13): `evidence_annotations` draw sourced marks in image space on the shown record — point callouts, circles, highlight boxes / polygons, underlines with a transcription / translation strip, zoom-to-detail insets — revealed by reveal_annotation / hide_annotation events; an interpretation is dashed and says so on its label; lint refuses a mark outside the image, on an image without an evidence record, an uncited claim, and a mark over the provenance tag.",
   "fields": [
    {
     "key": "evidence",
     "label": "evidence [{id, kind, status, label, asset_ref, certainty, date, date_label, holder, accession, basis, source_refs}] — what each still IS",
     "type": "list",
     "max_items": 12
    },
    {
     "key": "evidence_view",
     "label": "evidence_view {show: <evidence id>, provenance: shown | hidden (originals only), caption: shown | hidden}",
     "type": "text"
    },
    {
     "key": "evidence_annotations",
     "label": "annotations [{id, record, shape: point|circle|box|polygon|underline|detail, point / r / box / points (image fractions 0..1), label, reading: observation|interpretation, transcription, translation, credit, zoom, certainty, source_refs}] — sourced marks on the shown image (HSD 1.13)",
     "type": "list",
     "max_items": 24
    },
    {
     "key": "events",
     "label": "events [{id, action: reveal_annotation | hide_annotation, target / targets, at_s, duration_s, stagger_s}] — when each annotation appears / goes",
     "type": "list",
     "max_items": 48
    },
    {
     "key": "id",
     "label": "Scene id (stable slug)",
     "type": "text"
    },
    {
     "key": "contract",
     "label": "Scene contract (optional; else the project's history.contract)",
     "type": "text"
    },
    {
     "key": "source_refs",
     "label": "Scene sources",
     "type": "list"
    },
    {
     "key": "doc_transition",
     "label": "Documentary scene transition (Phase 5.3, HSD 1.14): {in: cut|carry|push|match, out: cut|clear|push, duration_s, place, focus} — carry / push open on the previous slide's bare document paper (it ends with out: clear | push) and fade the content in (push also moves forward, scaling about focus [x, y]); match opens through an iris at the previous map slide's place (place: its id) where that map ends; clear / push fade the content out to the paper over the last duration_s",
     "type": "text"
    }
   ],
   "example": {
    "template": "history_evidence",
    "say": "No one photographed a caravanserai in use in the 1600s; this is a drawing.",
    "duration": 6,
    "id": "scene.example.caravanserai",
    "seed": 1,
    "evidence": [
     {
      "id": "ev.example.courtyard",
      "kind": "site",
      "status": "illustrative",
      "label": "A caravanserai courtyard",
      "asset_ref": "illus.synthetic.caravanserai",
      "basis": "a generic four-iwan courtyard drawn for this example, not a specific building",
      "certainty": "low",
      "source_refs": [
       "src.editorial.evidence"
      ]
     }
    ],
    "evidence_view": {
     "show": "ev.example.courtyard"
    }
   }
  }
 },
 {
  "name": "radar_spider",
  "js": "../templates/radar_spider/template.js",
  "schema": {
   "name": "radar_spider",
   "aliases": [
    "radar",
    "spider-chart",
    "نمودار-راداری",
    "نمودار-عنکبوتی"
   ],
   "order": 74,
   "category": "داده و نمودار (Data & Charts)",
   "label": "نمودار راداری / عنکبوتی (Radar Spider)",
   "description": "مقایسه چندبعدی یک یا دو الگو روی ۵ تا ۸ محور شعاعی با رشد قطعی چندضلعی از مرکز",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان مقایسه (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "series_a_name",
     "label": "نام سری اول (طلایی)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "series_b_name",
     "label": "نام سری دوم (آبی - اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "axes",
     "label": "محورها (برچسب | مقدار اول | مقدار دوم)",
     "type": "list",
     "required": true,
     "editable": true
    },
    {
     "key": "note",
     "label": "نکته کلیدی",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "ارزیابی چندبعدی",
    "title": "تفاوت *تصمیم‌گیری شهودی* و تحلیلی در ۵ بُعد",
    "series_a_name": "سیستم سریع (شهودی)",
    "series_b_name": "سیستم کند (تحلیلی)",
    "axes": [
     {
      "label": "سرعت واکنش",
      "a": 95,
      "b": 38
     },
     {
      "label": "دقت آماری",
      "a": 42,
      "b": 92
     },
     {
      "label": "صرفه‌جویی انرژی",
      "a": 90,
      "b": 30
     },
     {
      "label": "مقاومت در برابر سوگیری",
      "a": 28,
      "b": 84
     },
     {
      "label": "پایداری در بحران",
      "a": 54,
      "b": 88
     }
    ],
    "note": "مغز برای سرعت بالا و مصرف کم انرژی به سیستم شهودی پناه می‌برد، اما هزینه آن خطای شناختی است."
   }
  }
 },
 {
  "name": "countdown_clock",
  "js": "../templates/countdown_clock/template.js",
  "schema": {
   "name": "countdown_clock",
   "label": "Countdown clock (timer drains a ring, last 3 s red + shake, 'time's up' stamp)",
   "aliases": [
    "timer",
    "countdown_timer",
    "time_pressure",
    "تایمر"
   ],
   "category": "number",
   "order": 75,
   "version": 1,
   "description": "شمارش معکوس · Time pressure: a big digital (or analog) timer counts down inside a draining ring, each second ticks with a pulse, the last 3 seconds go red and shake, and at zero the `end_text` stamp slams. Starts on `start_at`; `run` compresses the countdown into the beat (60 s shown in 5 s). 'You have 10 seconds to decide…'",
   "fields": [
    {
     "key": "seconds",
     "label": "seconds on the clock",
     "type": "number",
     "required": true,
     "min": 1
    },
    {
     "key": "label",
     "label": "line under the clock",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true
    },
    {
     "key": "start_at",
     "label": "word of say that starts the countdown",
     "type": "text"
    },
    {
     "key": "run",
     "label": "screen seconds the countdown takes (default: rest of the narration)",
     "type": "number"
    },
    {
     "key": "end_text",
     "label": "stamp at zero",
     "type": "text"
    },
    {
     "key": "style",
     "label": "style",
     "type": "select",
     "options": [
      [
       "digital",
       "digital"
      ],
      [
       "analog",
       "analog hand"
      ]
     ],
     "default": "digital"
    },
    {
     "key": "image",
     "label": "backdrop photo",
     "type": "image"
    }
   ],
   "example": {
    "template": "countdown_clock",
    "say": "دوستت می‌پرسد فردا کمکش می‌کنی؟ ده ثانیه وقت داری جواب بدهی. ده، نه، هشت… و تو باز می‌گویی باشه.",
    "title": "۱۰ ثانیه برای *نه* گفتن",
    "seconds": 10,
    "start_at": "ثانیه",
    "label": "و هنوز داری دنبال بهانه می‌گردی",
    "end_text": "گفتی «باشه»"
   }
  }
 },
 {
  "name": "unit_icon_array",
  "js": "../templates/unit_icon_array/template.js",
  "schema": {
   "name": "unit_icon_array",
   "aliases": [
    "pictogram",
    "icon-array",
    "آرایه-آیکونی",
    "پیکتوگرام"
   ],
   "order": 75,
   "category": "داده و آمار (Data & Metrics)",
   "label": "آرایه آیکونی «X از هر N نفر» (Pictogram)",
   "description": "ملموس‌سازی نسبت‌های انسانی و احتمالات با چیدمان آیکون‌های وکتور (انسان، سکه، لامپ، جعبه) با موج رنگی RTL",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان آمار (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "total_icons",
     "label": "تعداد کل آیکون‌ها (مثلاً ۲۰)",
     "type": "number",
     "required": true,
     "editable": true
    },
    {
     "key": "highlighted_count",
     "label": "تعداد برجسته",
     "type": "number",
     "required": true,
     "editable": true
    },
    {
     "key": "icon_shape",
     "label": "شکل آیکون (person | coin | bulb | box)",
     "type": "text",
     "editable": true
    },
    {
     "key": "callout",
     "label": "جمله نتیجه بزرگ",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "note",
     "label": "توضیح تکمیلی",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "مقیاس انسانی آمار",
    "title": "از هر ۲۰ کاربر، چند نفر رمز عبور *تکراری* دارند؟",
    "total_icons": 20,
    "highlighted_count": 13,
    "icon_shape": "person",
    "callout": "۱۳ نفر از هر ۲۰ نفر (۶۵٪)",
    "note": "استفاده از یک رمز مشترک در حساب‌های مختلف ریسک نفوذ زنجیره‌ای را به شدت بالا می‌برد."
   }
  }
 },
 {
  "name": "book_flip",
  "js": "../templates/book_flip/template.js",
  "schema": {
   "name": "book_flip",
   "label": "Book flip (book opens, pages riffle, the key line of the passage gets a marker)",
   "aliases": [
    "book",
    "page_flip",
    "book_quote",
    "کتاب"
   ],
   "category": "document",
   "order": 76,
   "version": 1,
   "description": "ورق خوردن کتاب · A book opens, a few pages turn in 3D around the spine (Persian books turn left → right), it settles on the passage and the `highlight` phrase gets a marker sweep on `highlight_at`; the facing page carries the book title / author or a photo, and the camera leans into the passage. For quoting a book or a classic study.",
   "fields": [
    {
     "key": "text",
     "label": "passage",
     "type": "textarea",
     "required": true,
     "editable": true,
     "max_len": 420
    },
    {
     "key": "highlight",
     "label": "exact phrase of the passage to mark",
     "type": "text"
    },
    {
     "key": "highlight_at",
     "label": "word of say for the marker",
     "type": "text"
    },
    {
     "key": "book",
     "label": "book title",
     "type": "text",
     "editable": true
    },
    {
     "key": "author",
     "label": "author",
     "type": "text",
     "editable": true
    },
    {
     "key": "page",
     "label": "page number",
     "type": "text"
    },
    {
     "key": "flips",
     "label": "pages that turn (1–6)",
     "type": "number",
     "min": 1,
     "max": 6,
     "default": 3
    },
    {
     "key": "image",
     "label": "photo on the facing page",
     "type": "image"
    }
   ],
   "example": {
    "template": "book_flip",
    "say": "سال‌ها بعد، در کتابش نوشت: هر بار که بله گفتم در حالی که منظورم نه بود، تکه‌ای از وقتم را به کسی دادم که هرگز نخواسته بودش.",
    "book": "هنر نه گفتن",
    "author": "نویسنده: نمونه",
    "page": "۱۴۷",
    "text": "هر بار که «بله» گفتم در حالی که منظورم «نه» بود، تکه‌ای از وقتم را به کسی دادم که هرگز نخواسته بودش. و هر بار، کمی کمتر از خودم باقی ماند. نه گفتن بی‌ادبی نیست؛ مرزی است که به دیگران نشان می‌دهد کجا تمام می‌شوی و کجا آن‌ها شروع می‌شوند.",
    "highlight": "تکه‌ای از وقتم را به کسی دادم",
    "highlight_at": "تکه‌ای",
    "flips": 3
   }
  }
 },
 {
  "name": "formula_equation",
  "js": "../templates/formula_equation/template.js",
  "schema": {
   "name": "formula_equation",
   "aliases": [
    "formula",
    "equation",
    "فرمول-مفهومی",
    "معادله-کلیدی"
   ],
   "order": 76,
   "category": "آموزشی و توضیحی (Education)",
   "label": "فرمول مفهومی و علمی (Formula Equation)",
   "description": "نمایش ساختارمند مدل‌ها و معادلات رفتاری/علمی با ظهور پله‌ای متغیرها، عملگرها و نتیجه درخشان نهایی",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان مدل یا معادله (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "terms",
     "label": "متغیرها (نماد | نام فارسی | عملگر بعدی)",
     "type": "list",
     "required": true,
     "editable": true
    },
    {
     "key": "result_symbol",
     "label": "نماد خروجی (مثلاً B)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "result_label",
     "label": "نام خروجی فارسی",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "takeaway",
     "label": "توضیح کاربردی پایین",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "مدل رفتاری بی.جی. فاگ",
    "title": "شکل‌گیری یک *رفتار پایدار* از چه اجزایی ساخته می‌شود؟",
    "terms": [
     {
      "symbol": "M",
      "label": "انگیزه درونی",
      "op": "×"
     },
     {
      "symbol": "A",
      "label": "توانایی انجام",
      "op": "×"
     },
     {
      "symbol": "P",
      "label": "محرک لحظه‌ای",
      "op": "="
     }
    ],
    "result_symbol": "B",
    "result_label": "وقوع رفتار",
    "takeaway": "اگر حتی یکی از این سه متغیر صفر شود، رفتار اتفاق نمی‌افتد."
   }
  }
 },
 {
  "name": "timeline_milestone",
  "js": "../templates/timeline_milestone/template.js",
  "schema": {
   "name": "timeline_milestone",
   "aliases": [
    "milestone-timeline",
    "نقاط-عطف-تاریخچه",
    "مسیر-رشد"
   ],
   "order": 77,
   "category": "مستند و پادکست",
   "label": "نقاط عطف زمانی (Timeline Milestone)",
   "description": "مسیر زمانی افقی یا عمودی با نقاط عطف، تاریخ‌های برجسته و خط رابط منحنی SVG که گام‌به‌گام روشن می‌شود",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان مسیر (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "milestones",
     "label": "نقاط عطف (تاریخ | عنوان | توضیح)",
     "type": "list",
     "required": true,
     "editable": true
    },
    {
     "key": "conclusion",
     "label": "نتیجه‌گیری پایانی",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "تاریخچه تحول استودیو",
    "title": "مسیر رشد و توسعه فناوری *خرده‌گیر*",
    "milestones": [
     {
      "date": "۱۴۰۰",
      "title": "طرح اولیه",
      "desc": "شکل‌گیری ایده اتوماسیون موشن‌گرافیک"
     },
     {
      "date": "۱۴۰۲",
      "title": "نسخه بتا",
      "desc": "پشتیبانی از رندر قطعی Playwright و GSAP"
     },
     {
      "date": "۱۴۰۳",
      "title": "استودیو هوشمند",
      "desc": "افزودن عروسک‌های سخنگو و ضبط زنده"
     }
    ],
    "conclusion": "هر گام با تمرکز بر سادگی تدوین و کیفیت حرفه‌ای برداشته شده است."
   }
  }
 },
 {
  "name": "vhs_archive",
  "js": "../templates/vhs_archive/template.js",
  "schema": {
   "name": "vhs_archive",
   "label": "Archive footage (VHS camcorder look or old film print, date stamp, tape noise)",
   "aliases": [
    "vhs",
    "archive_footage",
    "old_film",
    "found_footage",
    "آرشیو"
   ],
   "category": "photo",
   "order": 77,
   "version": 1,
   "description": "فیلم آرشیوی · Makes a photo read as archival footage. look vhs: chroma-split ghosts, scanlines, rolling tracking band, a tape-noise tear on the cut, blinking PLAY ▶ OSD and an orange camcorder date stamp with running time. look film: sepia print, gate weave, flicker, scratches and dust, sprocket strips running past both edges. Optional caption box (place + line). Documentary 'this is how it really looked' device.",
   "fields": [
    {
     "key": "image",
     "label": "photo",
     "type": "image",
     "required": true
    },
    {
     "key": "date",
     "label": "date stamp (e.g. JUN 12 1998 or ۱۳۷۷/۰۳/۲۲)",
     "type": "text"
    },
    {
     "key": "time",
     "label": "start time of the running clock (hh:mm:ss)",
     "type": "text"
    },
    {
     "key": "look",
     "label": "look",
     "type": "select",
     "options": [
      [
       "vhs",
       "VHS camcorder"
      ],
      [
       "film",
       "old film print"
      ]
     ],
     "default": "vhs"
    },
    {
     "key": "caption",
     "label": "caption line",
     "type": "text",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "place",
     "label": "place line above the caption",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "vhs_archive",
    "say": "این فیلم خانوادگی مال سال هفتاد و هفت است. همه دور سفره‌اند و هیچ‌کس جرئت نمی‌کند به عمو بگوید نه.",
    "image": "../assets/dinner-party-wine.jpg",
    "date": "JUN 12 1998",
    "time": "21:47:03",
    "place": "تهران، ۱۳۷۷",
    "caption": "مهمانی خانوادگی، ضبط‌شده با دوربین هندی‌کم"
   }
  }
 },
 {
  "name": "matrix_swot",
  "js": "../templates/matrix_swot/template.js",
  "schema": {
   "name": "matrix_swot",
   "aliases": [
    "swot",
    "تحلیل-استراتژیک-swot",
    "ماتریس-چهارگانه"
   ],
   "order": 78,
   "category": "مستند و پادکست",
   "label": "ماتریس تحلیل استراتژیک SWOT",
   "description": "چهارگانه نقاط قوت، ضعف، فرصت‌ها و تهدیدها در گرید ۲×۲ با رنگ‌بندی تفکیک‌شده و ظهور گام‌به‌گام",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان تحلیل (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "strengths",
     "label": "نقاط قوت (Strengths)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "weaknesses",
     "label": "نقاط ضعف (Weaknesses)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "opportunities",
     "label": "فرصت‌ها (Opportunities)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "threats",
     "label": "تهدیدها (Threats)",
     "type": "textarea",
     "required": true,
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "تحلیل استراتژیک",
    "title": "ارزیابی SWOT برای *شروع کسب‌وکار دیجیتال*",
    "strengths": "تمرکز روی ارزش‌آفرینی خالص و تیم چابک فنی",
    "weaknesses": "سرمایه اولیه محدود و شناخت کمتر در بازار",
    "opportunities": "رشد تقاضا برای ابزارهای هوشمند خودکار",
    "threats": "رقابت فشرده و تغییرات سریع قوانین رگولاتوری"
   }
  }
 },
 {
  "name": "pyramid_stack",
  "js": "../templates/pyramid_stack/template.js",
  "schema": {
   "name": "pyramid_stack",
   "aliases": [
    "pyramid-tiers",
    "هرم-مراحل",
    "ساختار-هرمی"
   ],
   "order": 79,
   "category": "مستند و پادکست",
   "label": "هرم طبقاتی سلسله‌مراتب (Pyramid Stack)",
   "description": "نمایش لایه‌های هرمی از پایه تا نوک با نوارهای عرضی متمرکز و انیمیشن ظهور گام‌به‌گام",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان ساختار (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "tiers",
     "label": "لایه‌ها از بالا به پایین (عنوان | توضیح)",
     "type": "list",
     "required": true,
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "سلسله‌مراتب ارزش",
    "title": "هرم نیازها و ارزش‌های *محصول دیجیتال*",
    "tiers": [
     {
      "title": "نوآوری و تمایز",
      "desc": "تجربه منحصربه‌فرد و ویژگی‌های ممتاز"
     },
     {
      "title": "کارایی و سرعت",
      "desc": "انجام سریع و بدون اصطکاک کارها"
     },
     {
      "title": "پایداری و امنیت",
      "desc": "اعتماد و نگهداری امن داده‌ها"
     },
     {
      "title": "عملکرد پایه",
      "desc": "رفع نیاز اولیه و بدون باگ"
     }
    ]
   }
  }
 },
 {
  "name": "mind_map_tree",
  "js": "../templates/mind_map_tree/template.js",
  "schema": {
   "name": "mind_map_tree",
   "aliases": [
    "mindmap-tree",
    "درخت-اندیشه",
    "شاخه‌های-فکری"
   ],
   "order": 80,
   "category": "مستند و پادکست",
   "label": "نقشه ذهنی ساختار درختی (Mind Map)",
   "description": "گره مرکزی با شاخه‌های انشعابی و کارت‌های ایده‌های فرعی مرتبط",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "center_title",
     "label": "موضوع مرکزی (Center Topic)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "branches",
     "label": "شاخه‌های فرعی (هر خط یک ایده)",
     "type": "list",
     "required": true,
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "ایده‌پردازی کلیدی",
    "title": "نقشه ذهنی ساختار *محتوای ویدیویی*",
    "center_title": "محتوای وایرال",
    "branches": [
     "قلاب ۳ ثانیه اول (Hook)",
     "روایت داستان‌محور (Storytelling)",
     "ارزش آموزشی صریح (Value)",
     "دعوت به اقدام تمیز (CTA)"
    ]
   }
  }
 },
 {
  "name": "quote",
  "js": "../templates/quote/template.js",
  "schema": {
   "name": "quote",
   "label": "جمله‌ی کلیدی",
   "description": "یک جمله‌ی بزرگ و پررنگ (با کلمه‌ی زرد/قرمز) و یک خط توضیح کوچک‌تر. برای قانون‌ها و جمع‌بندی‌ها.",
   "aliases": [
    "statement",
    "جمله",
    "نقل‌قول"
   ],
   "category": "متن",
   "fields": [
    {
     "key": "text",
     "label": "جمله (*زرد* ، ~قرمز~)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "highlight",
     "label": "خط دوم بزرگ‌تر (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "highlight_color",
     "label": "رنگ خط دوم",
     "type": "select",
     "options": [
      [
       "accent",
       "زرد"
      ],
      [
       "danger",
       "قرمز"
      ],
      [
       "text",
       "سفید"
      ]
     ],
     "default": "accent",
     "editable": false
    },
    {
     "key": "caption",
     "label": "توضیح کوچک",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "author",
     "label": "گوینده (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "editorial-mark",
       "نشان نقل‌قول تحریریه"
      ],
      [
       "kinetic-words",
       "کلمه‌به‌کلمه زنده"
      ],
      [
       "accent-brace",
       "کروشهٔ تأکید"
      ],
      [
       "glass-panel",
       "پنل شیشه‌ای"
      ],
      [
       "spotlight-serif",
       "کلاسیک برجسته"
      ],
      [
       "bold-contrast",
       "کنتراست پررنگ"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "text": "هر رفتاری که پاداشش بدی،",
    "highlight": "بیشتر می‌شه",
    "caption": "",
    "layout": "SCAM"
   },
   "order": 80,
   "version": 1
  },
  "css": "../templates/quote/template.css"
 },
 {
  "name": "chat_messenger",
  "js": "../templates/chat_messenger/template.js",
  "schema": {
   "name": "chat_messenger",
   "aliases": [
    "messenger-chat",
    "چت-دوطرفه",
    "پیام‌رسان"
   ],
   "order": 81,
   "category": "شبکه‌های اجتماعی و شورتس (Social & Shorts)",
   "label": "مکالمه پیام‌رسان دوطرفه (Messenger Chat)",
   "description": "نمایش حباب‌های چت دوطرفه با آواتار فرستنده، نشان زمان و ظهور متوالی گام‌به‌گام",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان گفتگو (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "messages",
     "label": "پیام‌ها (فرستنده: [A یا B] | متن پیام)",
     "type": "list",
     "required": true,
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "گفتگوی فرضی",
    "title": "مشاوره درباره *شروع یادگیری برنامه‌نویسی*",
    "messages": [
     "A: سلام! از کجا باید برنامه‌نویسی رو شروع کنم؟",
     "B: سلام! اول زبان پایتون رو یاد بگیر، خیلی روون و کاربردیه.",
     "A: منابع رایگان سراغ داری؟",
     "B: بله، کلی مستندات عالی و ویدیوهای آموزشی رایگان هست."
    ]
   }
  }
 },
 {
  "name": "podcast_guest_card",
  "js": "../templates/podcast_guest_card/template.js",
  "schema": {
   "name": "podcast_guest_card",
   "aliases": [
    "guest-profile",
    "پروفایل-مهمان",
    "معرفی-مهمان-ویژه"
   ],
   "order": 82,
   "category": "پادکست و گفتگو (Podcast & Talk)",
   "label": "کارت معرفی مهمان پادکست (Guest Profile)",
   "description": "کارت حرفه‌ای معرفی مهمان با آواتار دایره‌ای، عنوان شغلی، سوابق و نقل‌قول برجسته",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "guest_name",
     "label": "نام مهمان (Guest Name)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "guest_title",
     "label": "عنوان شغلی / تخصص",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "bio",
     "label": "بیوگرافی کوتاه",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "quote",
     "label": "نقل‌قول مهمان",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "مهمان ویژه این قسمت",
    "guest_name": "دکتر محسن رضوانی",
    "guest_title": "پژوهشگر اقتصاد رفتاری و علوم اعصاب",
    "bio": "نویسنده کتاب «خطاهای ذهن در تصمیم‌گیری مالی» و استاد دانشگاه.",
    "quote": "بزرگترین ریسک مالی، ناآگاهی از خطاهای پنهان مغز است."
   }
  }
 },
 {
  "name": "book_excerpt",
  "js": "../templates/book_excerpt/template.js",
  "schema": {
   "name": "book_excerpt",
   "aliases": [
    "book-quote",
    "گزیده-کتاب",
    "متن-منتخب-کتاب"
   ],
   "order": 83,
   "category": "متن، مقاله و آموزش (Passages & Reading)",
   "label": "گزیده کتاب و مقاله (Book Excerpt)",
   "description": "نمایش متن منتخب کتاب با نقل‌قول بزرگ تحریریه، نام کتاب و نویسنده",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "quote",
     "label": "متن گزیده (Quote)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "book_title",
     "label": "نام کتاب",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "author",
     "label": "نویسنده",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "گزیده کتاب",
    "quote": "بیشتر شکست‌های ما در زندگی ناشی از عمل بدون فکر نیست، بلکه نتیجه عدم تمرکز روی مهم‌ترین مسئله است.",
    "book_title": "تفکر، سریع و کند",
    "author": "دنیل کانمن"
   }
  }
 },
 {
  "name": "phone_app_mockup",
  "js": "../templates/phone_app_mockup/template.js",
  "schema": {
   "name": "phone_app_mockup",
   "aliases": [
    "mobile-app",
    "نمایش-اپلیکیشن",
    "ماک‌آپ-گوشی"
   ],
   "order": 84,
   "category": "متن، مقاله و آموزش (Passages & Reading)",
   "label": "ماک‌آپ گوشی موبایل (Phone Mockup)",
   "description": "قاب موبایل با رابط کاربری داخلی و برچسب‌های توضیحی ویژگی‌های اپلیکیشن",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان معرفی (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "app_name",
     "label": "نام اپلیکیشن",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "features",
     "label": "ویژگی‌ها (هر خط یک مورد)",
     "type": "list",
     "required": true,
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "معرفی اپلیکیشن",
    "title": "مدیریت مالی هوشمند با *کیف پول نو*",
    "app_name": "کیف پول نو",
    "features": [
     "دسته‌بندی خودکار تراکنش‌ها",
     "گزارش‌های نموداری پیشرفته",
     "پیش‌بینی هزینه‌های ماه آینده"
    ]
   }
  }
 },
 {
  "name": "corkboard_evidence",
  "js": "../templates/corkboard_evidence/template.js",
  "schema": {
   "name": "corkboard_evidence",
   "aliases": [
    "investigation-board",
    "تخته-تحقیقات",
    "مدارک-جرم"
   ],
   "order": 85,
   "category": "مستند و پادکست",
   "label": "تخته شواهد کارآگاهی (Evidence Board)",
   "description": "تخته یادداشت و مدارک با یادداشت‌های چسبان، تصاویر پلوراید و خطوط اتصال قرمز کارآگاهی",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان پرونده (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "clues",
     "label": "مدارک و سرنخ‌ها (هر خط یک مورد)",
     "type": "list",
     "required": true,
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "پرونده ویژه تحلیلی",
    "title": "ردیابی عوامل پنهان در *شکست پروژه‌ها*",
    "clues": [
     "عدم توافق دقیق روی اهداف در گام صفر",
     "تغییر مکرر نیازمندی‌ها بدون تعدیل زمان",
     "فقدان ارتباط شفاف میان تیم فنی و محصول"
    ]
   }
  }
 },
 {
  "name": "kanban_board",
  "js": "../templates/kanban_board/template.js",
  "schema": {
   "name": "kanban_board",
   "aliases": [
    "kanban-board",
    "مدیریت-وظایف",
    "بورد-کانبن-پروژه"
   ],
   "order": 86,
   "category": "مستند و پادکست",
   "label": "بورد کانبن وظایف (Kanban Board)",
   "description": "نمایش سه ستون وضعیت کارها (ایده، در حال اجرا، تکمیل) با کارت‌های تسک و نشانگر پیشرفت",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان بورد (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "todo",
     "label": "ایده‌ها و تودو (هر خط یک مورد)",
     "type": "list",
     "editable": true
    },
    {
     "key": "doing",
     "label": "در حال انجام",
     "type": "list",
     "editable": true
    },
    {
     "key": "done",
     "label": "تکمیل‌شده",
     "type": "list",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "مدیریت پروژه",
    "title": "وضعیت پیشرفت *توسعه استودیو*",
    "todo": [
     "طراحی قالب جدید",
     "بهینه‌سازی خروجی"
    ],
    "doing": [
     "ضبط مستند آموزشی"
    ],
    "done": [
     "موتور رندر Playwright",
     "تنظیمات فونت RTL"
    ]
   }
  }
 },
 {
  "name": "kinetic_text",
  "js": "../templates/kinetic_text/template.js",
  "schema": {
   "name": "kinetic_text",
   "aliases": [
    "kinetic-text",
    "kinetic",
    "متن-پویا"
   ],
   "order": 86,
   "category": "متن، مقاله و آموزش (Passages & Reading)",
   "label": "متن پویا و سینمایی (Kinetic Text)",
   "description": "نمایش سینمایی و پُرتأثیر یک جملهٔ کلیدی یا قلاب شروع/پایان ویدیو با انیمیشن کلمه‌به‌کلمه، خط تأکید و تصویر همراه اختیاری",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "text",
     "label": "متن اصلی (با *تأکید* و ==هایلایت==)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "subtext",
     "label": "زیرمتن اختیاری (Subtext)",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "عکس همراه اختیاری (Image)",
     "type": "image",
     "editable": true
    },
    {
     "key": "image_caption",
     "label": "توضیح عکس (Caption)",
     "type": "text",
     "editable": true
    },
    {
     "key": "align",
     "label": "چیدمان متن",
     "type": "select",
     "options": [
      [
       "center",
       "وسط‌چین (Center)"
      ],
      [
       "start",
       "شروع خط (Start)"
      ]
     ],
     "default": "center"
    }
   ],
   "example": {
    "eyebrow": "FOUR FRIENDS · ONE TABLE",
    "text": "Three lean into the shot.\nOne says ==\"I'm good, thanks.\"==",
    "align": "center",
    "layout": "SCAM"
   }
  }
 },
 {
  "name": "study_card",
  "js": "../templates/study_card/template.js",
  "schema": {
   "name": "study_card",
   "aliases": [
    "study-card",
    "research-card",
    "paper-card",
    "کارت-پژوهش"
   ],
   "order": 87,
   "category": "داده، نمودار و آمار (Data & Charts)",
   "label": "کارت پژوهش علمی (Study Card)",
   "description": "نمایش استودیویی یک مقاله یا پژوهش علمی شامل نام پژوهشگران، ژورنال، جامعهٔ آماری، یافتهٔ کلیدی و کارت‌های عددی شمارنده",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب سال/مطالعه (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "sample",
     "label": "جامعه آماری (Sample Badge)",
     "type": "text",
     "editable": true
    },
    {
     "key": "authors",
     "label": "پژوهشگران (Authors)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "journal",
     "label": "نام ژورنال / کتاب (Journal)",
     "type": "text",
     "editable": true
    },
    {
     "key": "finding",
     "label": "یافته یا آزمایش اصلی (Finding)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "stats",
     "label": "آمارها (هر خط: عنوان: مقدار | accent/danger/muted)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "caveat",
     "label": "توضیح یا محدودیت مطالعه (Caveat)",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "عکس همراه مطالعه (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "image_caption",
     "label": "زیرنویس عکس (اختیاری)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "STUDY · 2008",
    "sample": "Columbia students",
    "authors": "Flynn & Lake (2008)",
    "journal": "Journal of Personality and Social Psychology",
    "finding": "Find *one* stranger who will walk you to the gym. How many people will you have to ask?",
    "stats": "Predicted asks: 7.2 | danger\nActual asks: 2.3 | accent",
    "caveat": "Study 2 · averages per participant",
    "source": "Flynn & Lake (2008), JPSP 95(1), 128–143",
    "layout": "SCAM"
   }
  }
 },
 {
  "name": "split_compare",
  "js": "../templates/split_compare/template.js",
  "schema": {
   "name": "split_compare",
   "aliases": [
    "split-compare",
    "vs-card",
    "مقایسه-دوطرفه"
   ],
   "order": 88,
   "category": "مقایسه و دوگانه (Comparison)",
   "label": "مقایسه دوگانه با نشان VS (Split Compare)",
   "description": "مقایسهٔ دوطرفهٔ سینمایی با آیکون، عنوان، رنگ لحن مستقل، نشان وسط VS و خط جمع‌بندی اختیاری در پایین",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر مقایسه (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "a_icon",
     "label": "آیکون کارت اول",
     "type": "text",
     "editable": true
    },
    {
     "key": "a_image",
     "label": "عکس کارت اول (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "a_title",
     "label": "عنوان کارت اول",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "a_body",
     "label": "متن کارت اول (هر خط یک نکته)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "a_tone",
     "label": "لحن کارت اول",
     "type": "select",
     "options": [
      [
       "accent",
       "طلایی / کلیدی"
      ],
      [
       "danger",
       "قرمز / هشدار"
      ],
      [
       "muted",
       "خنثی"
      ]
     ],
     "default": "muted"
    },
    {
     "key": "b_icon",
     "label": "آیکون کارت دوم",
     "type": "text",
     "editable": true
    },
    {
     "key": "b_image",
     "label": "عکس کارت دوم (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "b_title",
     "label": "عنوان کارت دوم",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "b_body",
     "label": "متن کارت دوم (هر خط یک نکته)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "b_tone",
     "label": "لحن کارت دوم",
     "type": "select",
     "options": [
      [
       "accent",
       "طلایی / کلیدی"
      ],
      [
       "danger",
       "قرمز / هشدار"
      ],
      [
       "muted",
       "خنثی"
      ]
     ],
     "default": "accent"
    },
    {
     "key": "verdict",
     "label": "جمع‌بندی پایین (اختیاری)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "THE MIND GAP",
    "title": "What decliners *expect* vs what inviters *report*",
    "a_icon": "🔴",
    "a_title": "You expect",
    "a_body": "They focus on the bare \"NO\"\nThey'll be upset\nFewer invites later",
    "a_tone": "danger",
    "b_icon": "💭",
    "b_title": "Inviters report",
    "b_body": "They think about the thoughts behind your decision\nLess upset than you fear",
    "b_tone": "accent",
    "verdict": "Everyday invitations · scenario studies + one couples study",
    "layout": "SCAM"
   }
  }
 },
 {
  "name": "quote_card",
  "js": "../templates/quote_card/template.js",
  "schema": {
   "name": "quote_card",
   "aliases": [
    "quote-card",
    "thesis-card",
    "کارت-نقل-قول"
   ],
   "order": 89,
   "category": "متن، مقاله و آموزش (Passages & Reading)",
   "label": "کارت نقل‌قول و تز اصلی (Quote Card)",
   "description": "کارت ادیتوریال ویژه برای جملهٔ محوری ویدیو یا نقل‌قول مهم با علامت نقل‌قول گرافیکی، نام نویسنده و سمت",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "quote",
     "label": "متن نقل‌قول یا تز اصلی",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "author",
     "label": "نویسنده / منبع (Author)",
     "type": "text",
     "editable": true
    },
    {
     "key": "role",
     "label": "توضیح / نقش (Role)",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "عکس همراه (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "image_caption",
     "label": "توضیح عکس (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "tone",
     "label": "رنگ تأکید",
     "type": "select",
     "options": [
      [
       "accent",
       "طلایی / کلیدی"
      ],
      [
       "danger",
       "قرمز / هشدار"
      ],
      [
       "good",
       "سبز"
      ]
     ],
     "default": "accent"
    }
   ],
   "example": {
    "eyebrow": "THE CORE IDEA",
    "quote": "A personal boundary tells people what *you* won't do. A principled refusal can make people question what *they're* doing.",
    "author": "Asho History",
    "role": "The thesis of this video",
    "tone": "accent",
    "layout": "SCAM"
   }
  }
 },
 {
  "name": "lower_third",
  "js": "../templates/lower_third/template.js",
  "schema": {
   "name": "lower_third",
   "aliases": [
    "lower-third",
    "citation-bar",
    "زیرنویس-معرفی"
   ],
   "order": 90,
   "category": "پادکست و استودیو (Podcast & Studio)",
   "label": "کارت معرفی و استناد (Lower Third)",
   "description": "نوار معرفی و استناد پژوهشگر، مهمان یا مفهوم کلیدی با برچسب بالا، نام اصلی و توضیح تکمیلی؛ سازگار با قاب دوربین SCAM",
   "fields": [
    {
     "key": "tag",
     "label": "برچسب کوتاه (Tag)",
     "type": "text",
     "editable": true
    },
    {
     "key": "name",
     "label": "نام یا عنوان اصلی (Name)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "role",
     "label": "توضیح / سمت / منبع (Role)",
     "type": "textarea",
     "editable": true
    }
   ],
   "example": {
    "tag": "MORAL REBELS",
    "name": "Monin, Sawyer & Marquez (2008)",
    "role": "4 studies · US undergraduates · \"The Rejection of Moral Rebels\"",
    "layout": "SCAM"
   }
  }
 },
 {
  "name": "section_break",
  "js": "../templates/section_break/template.js",
  "schema": {
   "name": "section_break",
   "label": "جداکننده‌ی بخش",
   "description": "صفحه‌ی ساده بین دو بخش: شماره/اسم بخش و یک عنوان کوتاه. برای لحظه‌هایی که بیشتر خودت حرف می‌زنی.",
   "aliases": [
    "section-break",
    "section",
    "بخش"
   ],
   "category": "متن",
   "fields": [
    {
     "key": "eyebrow",
     "label": "بالای عنوان (مثل: بخش ۲)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "subtitle",
     "label": "زیرعنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "chapter-banner",
       "بنر فصل سینمایی"
      ],
      [
       "curtain-drop",
       "فرود پردهٔ فصل"
      ],
      [
       "numeral-watermark",
       "واترمارک عدد بزرگ"
      ],
      [
       "axis-sweep",
       "خط محور کشیده"
      ],
      [
       "split-headline",
       "تیتر دوپاره"
      ],
      [
       "minimal-divider",
       "جداکنندهٔ مینیمال"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "بخش سوم",
    "title": "«خودش طلبکار می‌شه!»",
    "layout": "SCAM"
   },
   "order": 90,
   "version": 1
  },
  "css": "../templates/section_break/template.css"
 },
 {
  "name": "stat_bars",
  "js": "../templates/stat_bars/template.js",
  "schema": {
   "name": "stat_bars",
   "aliases": [
    "stat-bars",
    "horizontal-bars",
    "میله-آمار"
   ],
   "order": 91,
   "category": "داده، نمودار و آمار (Data & Charts)",
   "label": "نمودار میله‌ای افقی با هایلایت (Stat Bars)",
   "description": "نمایش مقایسه‌ای داده‌ها به‌صورت میله‌های افقی متحرک با اعداد شمارنده، برجسته‌سازی ردیف برگزیده و عکس مستند همراه",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان نمودار (Title)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "items",
     "label": "ردیف‌ها (هر خط: عنوان: مقدار)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "highlight",
     "label": "عنوان ردیف برجسته (Highlight)",
     "type": "text",
     "editable": true
    },
    {
     "key": "max",
     "label": "حداکثر مقیاس (Max)",
     "type": "number",
     "editable": true
    },
    {
     "key": "suffix",
     "label": "پسوند عدد (مثل %)",
     "type": "text",
     "editable": true
    },
    {
     "key": "decimals",
     "label": "تعداد اعشار",
     "type": "number",
     "default": 0
    },
    {
     "key": "unit",
     "label": "توضیح / واحد پایین نمودار (Unit)",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "عکس مستند همراه (Image)",
     "type": "image",
     "editable": true
    },
    {
     "key": "image_caption",
     "label": "توضیح عکس (Caption)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "ASCH (1955)",
    "title": "Errors by size of the wrong *majority*",
    "items": "1 opponent: 3.6\n2 opponents: 13.6\n*3 opponents*: 31.8",
    "highlight": "3 opponents",
    "max": 40,
    "suffix": "%",
    "decimals": 1,
    "unit": "Bigger majorities added very little.",
    "layout": "SCAM"
   }
  }
 },
 {
  "name": "punch_in",
  "js": "../templates/punch_in/template.js",
  "schema": {
   "name": "punch_in",
   "aliases": [
    "punch-in",
    "impact-card",
    "تأکید-ضربه‌ای"
   ],
   "order": 92,
   "category": "متن، مقاله و آموزش (Passages & Reading)",
   "label": "کارت ضربه‌ای و تأکید لحظه‌ای (Punch In)",
   "description": "لحظهٔ ضربه‌ای پُرقدرت برای برجسته‌کردن یک حقیقت یا نکتهٔ غافلگیرکننده در ویدیو با هالهٔ نوری و زیرنویس توضیحی",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "text",
     "label": "عبارت ضربه‌ای اصلی (Text)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "caption",
     "label": "توضیح کوتاه زیر عبارت (Caption)",
     "type": "text",
     "editable": true
    },
    {
     "key": "tone",
     "label": "رنگ تأکید",
     "type": "select",
     "options": [
      [
       "accent",
       "طلایی / کلیدی"
      ],
      [
       "danger",
       "قرمز / هشدار"
      ],
      [
       "good",
       "سبز"
      ]
     ],
     "default": "accent"
    }
   ],
   "example": {
    "eyebrow": "THE ALLY EFFECT",
    "text": "*ONE* TRUTHFUL PARTNER",
    "caption": "Wrong answers only one fourth as often (Asch, 1955)",
    "tone": "accent",
    "layout": "SCAM"
   }
  }
 },
 {
  "name": "image_full",
  "js": "../templates/image_full/template.js",
  "schema": {
   "name": "image_full",
   "label": "عکس تمام‌صفحه",
   "description": "عکس بزرگ با زیرنویس پررنگ؛ در حالت SCAM عکس در قاب بزرگ بالا-راست می‌نشیند تا جای دوربین خالی بماند. می‌شود روی عکس نقطه گذاشت (مثل نقشه).",
   "aliases": [
    "image-full",
    "full-image",
    "عکس کامل"
   ],
   "category": "تصویر",
   "fields": [
    {
     "key": "image",
     "label": "عکس",
     "type": "image",
     "required": true,
     "editable": true
    },
    {
     "key": "title",
     "label": "زیرنویس / عنوان (*زرد*)",
     "type": "text",
     "editable": true
    },
    {
     "key": "text",
     "label": "متن کوچک",
     "type": "text",
     "editable": true
    },
    {
     "key": "dim",
     "label": "تیرگی عکس (۰ تا ۱)",
     "type": "number",
     "default": 0.25,
     "editable": false
    },
    {
     "key": "dots",
     "label": "نقطه‌ها روی عکس: x,y,رنگ (درصد) هر خط یکی",
     "type": "list",
     "editable": false
    },
    {
     "key": "motion",
     "label": "حرکت عکس",
     "type": "select",
     "options": [
      [
       "breathe",
       "نفس‌کشیدن"
      ],
      [
       "zoom-out",
       "زوم به بیرون"
      ],
      [
       "pan-left",
       "حرکت به چپ"
      ],
      [
       "pan-right",
       "حرکت به راست"
      ],
      [
       "none",
       "ثابت"
      ]
     ],
     "default": "breathe",
     "editable": false
    },
    {
     "key": "title_position",
     "label": "جای عنوان",
     "type": "select",
     "options": [
      [
       "bottom",
       "پایین"
      ],
      [
       "top",
       "بالا"
      ]
     ],
     "default": "bottom",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "cinema-zoom",
       "زوم سینمایی"
      ],
      [
       "curtain-reveal",
       "پرده تصویر"
      ],
      [
       "radar-dots",
       "نقاط راداری"
      ],
      [
       "parallax-caption",
       "زیرنویس پارالاکس"
      ],
      [
       "noir-vignette",
       "کنتراست تیره"
      ],
      [
       "minimal-frame",
       "قاب مینیمال"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "image": "",
    "title": "*تنبیه ضداجتماعی* در ۱۶ شهر دنیا",
    "text": "ضعیف‌تر بودن اعتماد و قانون ← حمله‌ی مفت‌خور به آدمِ درستکار",
    "dots": [
     "20,40",
     "26,36",
     "48,32,danger",
     "52,30",
     "60,45,danger"
    ],
    "layout": "SLIDE"
   },
   "order": 100,
   "version": 1
  }
 },
 {
  "name": "doc_highlight",
  "js": "../templates/doc_highlight/template.js",
  "schema": {
   "name": "doc_highlight",
   "label": "Doc Highlight",
   "label_fa": "برجسته‌سازی سند",
   "description": "Paper or abstract excerpt on a document card where ==marked phrases== sweep in with a marker highlight one after another; optional link line.",
   "category": "text",
   "order": 105,
   "version": 1,
   "aliases": [
    "doc-highlight",
    "paper-highlight",
    "abstract",
    "سند"
   ],
   "fields": [
    {
     "key": "journal",
     "label": "Journal / Publication",
     "type": "text"
    },
    {
     "key": "year",
     "label": "Year",
     "type": "text"
    },
    {
     "key": "title",
     "label": "Paper / Article Title",
     "type": "text",
     "required": true
    },
    {
     "key": "excerpt",
     "label": "Excerpt (wrap key phrases in ==like this==)",
     "type": "textarea",
     "required": true
    },
    {
     "key": "link",
     "label": "Source Link / DOI (optional)",
     "type": "text"
    },
    {
     "key": "tone",
     "label": "Marker Highlight Colour",
     "type": "select",
     "options": [
      [
       "accent",
       "Accent"
      ],
      [
       "good",
       "Good"
      ],
      [
       "danger",
       "Danger"
      ],
      [
       "info",
       "Info"
      ]
     ],
     "default": "accent"
    }
   ],
   "example": {
    "journal": "JOURNAL OF PERSONALITY AND SOCIAL PSYCHOLOGY",
    "year": "2024",
    "title": "Saying no: The negative ramifications from invitation declines are less severe than we think",
    "excerpt": "We demonstrate that ==invitees overestimate the negative ramifications== that arise in the eyes of inviters following an invitation decline.",
    "link": "doi.org/10.1037/pspi0000443",
    "tone": "accent",
    "layout": "SCAM"
   },
   "example_fa": {
    "journal": "مجله‌ی شخصیت و روان‌شناسی اجتماعی",
    "year": "۲۰۲۴",
    "title": "«نه» گفتن: پیامدهای ردِ دعوت از آن‌چه فکر می‌کنیم کمتر است",
    "excerpt": "نشان می‌دهیم که ==دعوت‌شدگان پیامدهای منفیِ ردِ دعوت را بیش از حد تخمین می‌زنند== — در نگاهِ دعوت‌کننده این پیامدها کم‌رنگ‌ترند.",
    "link": "doi.org/10.1037/pspi0000443",
    "tone": "accent",
    "layout": "SCAM"
   }
  }
 },
 {
  "name": "three_cards",
  "js": "../templates/three_cards/template.js",
  "schema": {
   "name": "three_cards",
   "label": "سه کارت",
   "description": "سه (یا دو تا پنج) کارت کنار هم، هر کدام با عکس یا نماد و یک برچسب. اختیاری: یک عکس مشترک بالای کارت‌ها.",
   "aliases": [
    "three-cards",
    "cards",
    "کارت‌ها"
   ],
   "category": "تصویر",
   "fields": [
    {
     "key": "title",
     "label": "عنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "عکس مشترک بالا (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "cards",
     "label": "کارت‌ها",
     "type": "table",
     "columns": [
      [
       "label",
       "برچسب"
      ],
      [
       "icon",
       "نماد/ایموجی"
      ],
      [
       "image",
       "عکس کارت"
      ],
      [
       "text",
       "توضیح"
      ]
     ],
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "trio-cascade",
       "سه‌تایی آبشاری"
      ],
      [
       "elastic-fan",
       "بادبزن فنری"
      ],
      [
       "spotlight-cards",
       "کارت‌های درخشان"
      ],
      [
       "floating-trio",
       "کارت‌های شناور"
      ],
      [
       "sweep-grid",
       "ورود شبکه‌ای"
      ],
      [
       "minimal-cards",
       "کارت‌های ساده"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "title": "",
    "image": "",
    "cards": [
     {
      "label": "مشتری",
      "icon": "🧾"
     },
     {
      "label": "همکار",
      "icon": "💼"
     },
     {
      "label": "کارفرما",
      "icon": "🏢"
     }
    ],
    "layout": "SCAM"
   },
   "order": 110,
   "version": 1
  }
 },
 {
  "name": "chat",
  "js": "../templates/chat/template.js",
  "schema": {
   "name": "chat",
   "label": "گفتگوی پیام‌رسان",
   "description": "حباب‌های پیام یکی‌یکی ظاهر می‌شوند. «او» سمت راست (خاکستری)، «من» سمت چپ (سبز تیره)، لحن بد = قرمز.",
   "aliases": [
    "messages",
    "گفتگو",
    "پیام"
   ],
   "category": "ماکت",
   "fields": [
    {
     "key": "title",
     "label": "عنوان بالای گفتگو",
     "type": "text",
     "editable": true
    },
    {
     "key": "messages",
     "label": "پیام‌ها",
     "type": "table",
     "columns": [
      [
       "from",
       "فرستنده (او/من)"
      ],
      [
       "text",
       "متن"
      ],
      [
       "tone",
       "لحن (bad/good)"
      ],
      [
       "tag",
       "برچسب کوچک"
      ]
     ],
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "pop-bubbles",
       "پرش حباب‌ها"
      ],
      [
       "rapid-thread",
       "رشته گفتگوی سریع"
      ],
      [
       "editorial-dialog",
       "گفتگوی تحریریه"
      ],
      [
       "slide-thread",
       "ورود از طرفین"
      ],
      [
       "focus-alert",
       "تأکید پیام مهم"
      ],
      [
       "minimal-chat",
       "گفتگوی آرام"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "title": "",
    "messages": [
     {
      "from": "او",
      "text": "این دو تا بخش جدیدم اضافه کن؛ *کار پنج دقیقه‌ست!*"
     },
     {
      "from": "من",
      "text": "توی قرارمون نبوده"
     },
     {
      "from": "من",
      "text": "باز هم نه، زمان می‌بره"
     },
     {
      "from": "او",
      "text": "ای بابا، روت حساب کرده بودیم رفیق!"
     },
     {
      "from": "من",
      "text": "باشه... می‌زنم",
      "tone": "bad"
     }
    ],
    "layout": "SCAM"
   },
   "order": 120,
   "version": 1
  }
 },
 {
  "name": "timeline",
  "js": "../templates/timeline/template.js",
  "schema": {
   "name": "timeline",
   "label": "خط زمان",
   "description": "یک خط افقی که از راست به چپ کشیده می‌شود و نقطه‌های تاریخ با توضیح، یکی‌یکی روی آن ظاهر می‌شوند.",
   "aliases": [
    "خط زمان"
   ],
   "category": "نمودار",
   "fields": [
    {
     "key": "title",
     "label": "عنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "events",
     "label": "رویدادها",
     "type": "table",
     "columns": [
      [
       "date",
       "تاریخ"
      ],
      [
       "text",
       "توضیح"
      ],
      [
       "image",
       "عکس (اختیاری)"
      ],
      [
       "tone",
       "لحن (bad/good)"
      ]
     ],
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "track-sweep",
       "کشش خط زمان"
      ],
      [
       "milestone-pop",
       "پرش رویدادها"
      ],
      [
       "editorial-arc",
       "قوس تحریریه"
      ],
      [
       "elastic-nodes",
       "نقاط فنری"
      ],
      [
       "stagger-eras",
       "دوره‌های پلکانی"
      ],
      [
       "minimal-rail",
       "ریل مینیمال"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "title": "ایتالیا و آدم‌ربایی",
    "events": [
     {
      "date": "۱۹۶۹",
      "text": "شروع موج آدم‌ربایی"
     },
     {
      "date": "۱۹۹۱",
      "text": "قانون مسدود کردن حساب خانواده",
      "tone": "good"
     },
     {
      "date": "۱۹۹۸",
      "text": "فقط ۳۸ مورد در ۷ سال"
     }
    ],
    "source": "Bohlen / NYT, 1998; Avraham & Porat, 2023",
    "layout": "SLIDE"
   },
   "order": 130,
   "version": 1
  }
 },
 {
  "name": "chart",
  "js": "../templates/chart/template.js",
  "schema": {
   "name": "chart",
   "label": "نمودار از فایل spec",
   "description": "نمودار از روی یک فایل JSON (spec) با فیلدهای type/title/data/series؛ برای نمودارهای پیچیده‌تر.",
   "aliases": [
    "spec"
   ],
   "category": "نمودار",
   "fields": [
    {
     "key": "spec",
     "label": "مسیر فایل spec (JSON)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "subtitle",
     "label": "زیرعنوان",
     "type": "text",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "sweep-chart",
       "ورود پویا"
      ],
      [
       "editorial-spec",
       "نمودار تحریریه"
      ],
      [
       "elastic-spec",
       "نمودار فنری"
      ],
      [
       "spotlight-spec",
       "تمرکز داده‌ها"
      ],
      [
       "cascade-spec",
       "رسم آبشاری"
      ],
      [
       "minimal-spec",
       "نمودار مینیمال"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "chart": {
     "type": "bar",
     "data": [
      {
       "label": "الف",
       "value": 10
      },
      {
       "label": "ب",
       "value": 25,
       "color": "accent"
      }
     ]
    },
    "title": "نمونه",
    "layout": "SLIDE"
   },
   "order": 140,
   "version": 1
  }
 },
 {
  "name": "layers",
  "js": "../templates/layers/template.js",
  "schema": {
   "name": "layers",
   "label": "لایه‌ای (JSON)",
   "description": "اسلایدی که از فایل لایه‌ای JSON می‌آید: هر المان با مختصات دقیق. برای طرح‌های خاص.",
   "aliases": [
    "layer"
   ],
   "category": "ویژه",
   "fields": [
    {
     "key": "file",
     "label": "مسیر فایل لایه‌ای JSON",
     "type": "text",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "layered-depth",
       "عمق چندلایه"
      ],
      [
       "kinetic-stage",
       "صحنه کینتیک"
      ],
      [
       "sweep-compose",
       "ترکیب کشیده"
      ],
      [
       "elastic-nodes",
       "نقاط فنری"
      ],
      [
       "cinematic-pass",
       "گذر سینمایی"
      ],
      [
       "minimal-layers",
       "لایه‌های مینیمال"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "elements": [
     {
      "type": "text",
      "text": "نمونه‌ی لایه‌ای",
      "font": "Black",
      "size": 90,
      "color": "#FFFFFF",
      "x": 1840,
      "y": 300,
      "anchor": "rs"
     },
     {
      "type": "counter",
      "from": 0,
      "to": 79,
      "suffix": "٪",
      "font": "Black",
      "size": 220,
      "color": "#FFD600",
      "x": 1840,
      "y": 640,
      "anchor": "rs",
      "delay": 0.2
     }
    ],
    "layout": "SLIDE"
   },
   "order": 150,
   "version": 1
  }
 },
 {
  "name": "cam",
  "js": "../templates/cam/template.js",
  "schema": {
   "name": "cam",
   "label": "فقط دوربین (بدون اسلاید)",
   "description": "این قدم اسلاید ندارد؛ فقط تصویر خودت تمام‌صفحه. در خروجی OBS به‌صورت CAM ثبت می‌شود و فایل ویدیویی ساخته نمی‌شود.",
   "aliases": [
    "camera",
    "دوربین"
   ],
   "category": "ویژه",
   "fields": [
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "cam-clean",
       "دوربین تمیز"
      ],
      [
       "cam-soft",
       "دوربین نرم"
      ],
      [
       "cam-pulse",
       "دوربین نبض‌دار"
      ],
      [
       "cam-editorial",
       "دوربین تحریریه"
      ],
      [
       "cam-focus",
       "تمرکز دوربین"
      ],
      [
       "cam-minimal",
       "دوربین ساده"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "iris-rise",
       "باز شدن دایره‌ای"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "diagonal-wipe",
       "پاک‌شدن مورب"
      ],
      [
       "zoom-iris",
       "گشایش زوم"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "layout": "CAM"
   },
   "order": 160,
   "version": 1
  }
 },
 {
  "name": "host_cam",
  "js": "../templates/host_cam/template.js",
  "schema": {
   "name": "host_cam",
   "label": "میزبان روی دوربین (Host cam)",
   "description": "کلیپ دوربینِ ضبط‌شدهٔ خودت (وب‌کم یا گوشی) روی این قدم: تمام‌صفحه (fullframe)، تصویر در تصویر گوشه (pip) یا دوتکه «میزبان در برابر سند» (split). صدا همان صدای میکروفون می‌ماند؛ کلیپ بی‌صداست و با شروع قدم هم‌زمان می‌شود. The host on camera: your own recorded camera clip, full-frame talking head, picture-in-picture corner or split-screen host vs evidence. Muted; the mic narration stays the audio. Never an AI likeness of the host. docs/host-cam.md",
   "aliases": [
    "host-cam",
    "facecam",
    "face-cam",
    "talking_head",
    "webcam",
    "میزبان"
   ],
   "category": "ویژه",
   "fields": [
    {
     "key": "clip",
     "label": "Camera clip (mp4 / webm / mov, relative to the video folder, e.g. cam/hook.mp4)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "mode",
     "label": "Mode",
     "type": "select",
     "options": [
      [
       "fullframe",
       "Full-frame talking head"
      ],
      [
       "pip",
       "Picture-in-picture corner"
      ],
      [
       "split",
       "Split screen: host vs evidence"
      ]
     ],
     "default": "fullframe",
     "editable": true
    },
    {
     "key": "position",
     "label": "Position (pip: bottom-right, bottom-left, top-right, top-left · split: left, right = the host's side)",
     "type": "select",
     "options": [
      [
       "auto",
       "Auto (pip bottom-right · split left)"
      ],
      [
       "bottom-right",
       "Bottom right"
      ],
      [
       "bottom-left",
       "Bottom left"
      ],
      [
       "top-right",
       "Top right"
      ],
      [
       "top-left",
       "Top left"
      ],
      [
       "left",
       "Left (split)"
      ],
      [
       "right",
       "Right (split)"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "size",
     "label": "Size (pip: width as a fraction of the frame, 0.15–0.5 · split: the host's share, 0.3–0.7)",
     "type": "number",
     "min": 0.15,
     "max": 0.7,
     "editable": false
    },
    {
     "key": "start",
     "label": "Clip start (seconds into the clip where this beat begins)",
     "type": "number",
     "default": 0,
     "min": 0,
     "editable": false
    },
    {
     "key": "end",
     "label": "Clip end (seconds; the clip holds its frame after this, 0 = play to the end)",
     "type": "number",
     "default": 0,
     "min": 0,
     "editable": false
    },
    {
     "key": "crop",
     "label": "Crop: x, y (focus in %, where the face is) and zoom (1 = none, 1.4 = tighter), e.g. {x: 50, y: 40, zoom: 1.2}",
     "type": "text",
     "editable": false
    },
    {
     "key": "mirror",
     "label": "Mirror the clip horizontally",
     "type": "boolean",
     "default": false,
     "editable": false
    },
    {
     "key": "photo",
     "label": "Evidence picture (pip: behind the host · split: the other half)",
     "type": "image",
     "editable": true
    },
    {
     "key": "caption",
     "label": "Evidence caption (split / pip, short)",
     "type": "text",
     "editable": true
    },
    {
     "key": "name_tag",
     "label": "Name tag on the host box (first name only, e.g. Dariush; empty = none)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "layout": "SLIDE",
    "clip": "",
    "mode": "split",
    "photo": "",
    "caption": "The Cyrus Cylinder, 539 BC",
    "name_tag": "Dariush",
    "say": "Liberator or conqueror? Here is the clay that started the argument."
   },
   "order": 161,
   "version": 1
  }
 },
 {
  "name": "breaking_news",
  "js": "../templates/breaking_news/template.js",
  "schema": {
   "name": "breaking_news",
   "label": "خبر فوری (Breaking News)",
   "description": "کارت خبری تلویزیونی با تیتر فوری، زیرتیتر تحلیلی، عکس اختیاری و نوار زیرنویس متحرک پایین صفحه (سازگار با ۱۶:۹، ۹:۱۶ و ۱:۱).",
   "aliases": [
    "breaking-news",
    "خبر-فوری",
    "فوری"
   ],
   "category": "خبر",
   "fields": [
    {
     "key": "badge",
     "label": "برچسب فوری (Badge)",
     "type": "text",
     "default": "خبر فوری",
     "editable": true
    },
    {
     "key": "timestamp",
     "label": "ساعت / تاریخ خبر (Timestamp)",
     "type": "text",
     "default": "تهران · ۱۴:۳۰",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر اصلی خبر (*زرد* ، ~قرمز~)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "summary",
     "label": "چکیده خبر (Summary)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "image",
     "label": "عکس خبر (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "ticker",
     "label": "نوار زیرنویس پایین (Ticker)",
     "type": "text",
     "editable": true
    },
    {
     "key": "source",
     "label": "منبع خبر (Source)",
     "type": "text",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "urgent-flash",
       "تیتر فوری خبری"
      ],
      [
       "ticker-crawl",
       "نوار زیرنویس زنده"
      ],
      [
       "desk-split",
       "میز خبر دو ستونه"
      ],
      [
       "minimal-news",
       "خبر مینیمال"
      ]
     ],
     "default": "urgent-flash",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "whip-pan-rtl",
       "چرخش سریع به چپ"
      ],
      [
       "accent-slash",
       "نوار تأکید مورب"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "soft-fade",
       "محو نرم"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "badge": "خبر فوری",
    "timestamp": "تهران · ۱۴:۳۰",
    "title": "بانک مرکزی نرخ بهره بین‌بانکی را ~۲ درصد~ افزایش داد",
    "summary": "تصمیم جدید از ابتدای هفته آینده اجرایی می‌شود و بازارهای ارزی در اولین ساعت واکنش نشان دادند.",
    "ticker": "گزارش زنده تحریریه · واکنش بازار سرمایه · تحلیل کارشناسان اقتصادی در ادامه برنامه",
    "source": "خبرگزاری رسمی · بخش اقتصاد",
    "layout": "SLIDE"
   },
   "order": 220,
   "version": 1
  }
 },
 {
  "name": "fact_check",
  "js": "../templates/fact_check/template.js",
  "schema": {
   "name": "fact_check",
   "label": "راستی‌آزمایی (Fact Check)",
   "description": "نمایش ادعا در برابر سند و شواهد به همراه مهر حکم متحرک (درست، نادرست، گمراه‌کننده، نیمه‌درست یا اثبات‌نشده).",
   "aliases": [
    "fact-check",
    "راستی-آزمایی",
    "سنجش-ادعا"
   ],
   "category": "خبر",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "default": "راستی‌آزمایی",
     "editable": true
    },
    {
     "key": "claim",
     "label": "ادعای مطرح‌شده (Claim)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "claim_label",
     "label": "Claim label",
     "type": "text"
    },
    {
     "key": "verdict",
     "label": "حکم نهایی (Verdict)",
     "type": "select",
     "options": [
      [
       "false",
       "نادرست (False)"
      ],
      [
       "true",
       "درست (True)"
      ],
      [
       "misleading",
       "گمراه‌کننده (Misleading)"
      ],
      [
       "mixed",
       "نیمه‌درست (Mixed)"
      ],
      [
       "unverified",
       "اثبات‌نشده (Unverified)"
      ]
     ],
     "default": "false",
     "editable": true
    },
    {
     "key": "verdict_label",
     "label": "متن دلخواه مهر حکم (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "evidence",
     "label": "شواهد و توضیح سند (Evidence)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "evidence_label",
     "label": "Evidence label",
     "type": "text"
    },
    {
     "key": "source",
     "label": "منبع سند (Source)",
     "type": "text",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "verdict-stamp",
       "مهر حکم راستی‌آزمایی"
      ],
      [
       "evidence-split",
       "ادعا در برابر سند"
      ],
      [
       "editorial-audit",
       "بررسی تحریریه"
      ],
      [
       "minimal-check",
       "راستی‌آزمایی تمیز"
      ]
     ],
     "default": "verdict-stamp",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "paper-tear",
       "پاره‌شدن کاغذ تحریریه"
      ],
      [
       "soft-fade",
       "محو نرم"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "بررسی ادعای پرانتشار",
    "claim": "«مصرف قهوه در شب باعث توقف کامل رشد مغز بزرگسالان می‌شود.»",
    "verdict": "false",
    "evidence": "پژوهش‌های عصب‌شناسی نشان می‌دهد کافئین فقط کیفیت خواب عمیق را کاهش می‌دهد و هیچ مدرکی مبنی بر توقف رشد مغز وجود ندارد.",
    "source": "Journal of Sleep Research · 2024",
    "layout": "SLIDE"
   },
   "order": 230,
   "version": 1
  }
 },
 {
  "name": "two_source_compare",
  "js": "../templates/two_source_compare/template.js",
  "schema": {
   "name": "two_source_compare",
   "label": "مقایسه دو پرونده / دو منبع (Two-Source Compare)",
   "description": "مقایسه رویکرد و یافته دو مطالعه یا دو روایت مختلف درباره یک موضوع واحد، همراه با عکس‌های مستند و جمع‌بندی تحریریه.",
   "aliases": [
    "two-source-compare",
    "مقایسه-منابع",
    "دو-رسانه"
   ],
   "category": "خبر",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا",
     "type": "text",
     "default": "یک موضوع، دو روایت",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان اصلی",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "left_source",
     "label": "عنوان منبع/پرونده اول",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "left_headline",
     "label": "یافته یا تیتر اول",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "left_angle",
     "label": "توضیح تکمیلی اول",
     "type": "text",
     "editable": true
    },
    {
     "key": "a_image",
     "label": "عکس پرونده اول (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "right_source",
     "label": "عنوان منبع/پرونده دوم",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "right_headline",
     "label": "یافته یا تیتر دوم",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "right_angle",
     "label": "توضیح تکمیلی دوم",
     "type": "text",
     "editable": true
    },
    {
     "key": "b_image",
     "label": "عکس پرونده دوم (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "takeaway",
     "label": "جمع‌بندی تحریریه (پایین)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "eyebrow": "TWO STUDIES",
    "title": "How *outsiders* saw the refuser",
    "left_source": "SPEECH STUDY",
    "left_headline": "Peers who went along disliked him",
    "left_angle": "Outside observers preferred the quiet refuser",
    "right_source": "BIASED SUSPECT TASK",
    "right_headline": "Compliant peers liked him less",
    "right_angle": "Observers rated him more moral, with a smaller preference gap",
    "takeaway": "Expected judgment threatens self-image — even without a single lecture",
    "layout": "SCAM"
   },
   "order": 240,
   "version": 1
  }
 },
 {
  "name": "definition_card",
  "js": "../templates/definition_card/template.js",
  "schema": {
   "name": "definition_card",
   "label": "کارت تعریف و مفهوم (Definition Card)",
   "description": "معرفی دقیق یک اصطلاح یا مفهوم علمی با تلفظ/معادل انگلیسی، تعریف روشن، مثال کاربردی و ریشه‌شناسی.",
   "aliases": [
    "definition-card",
    "تعریف",
    "واژه‌نامه"
   ],
   "category": "آموزش",
   "fields": [
    {
     "key": "eyebrow",
     "label": "دسته‌بندی / حوزه",
     "type": "text",
     "default": "واژه‌نامه مفهومی",
     "editable": true
    },
    {
     "key": "term",
     "label": "واژه یا اصطلاح اصلی",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "phonetic",
     "label": "معادل انگلیسی / تلفظ",
     "type": "text",
     "editable": true
    },
    {
     "key": "part_of_speech",
     "label": "نوع واژه (مثلاً: اصطلاح اقتصادی)",
     "type": "text",
     "editable": true
    },
    {
     "key": "definition",
     "label": "تعریف روشن و دقیق",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "example",
     "label": "مثال کاربردی در جمله",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "lexicon-reveal",
       "واژه‌نامه تحریریه"
      ],
      [
       "editorial-entry",
       "مدخل خوانا"
      ],
      [
       "etymology-focus",
       "ریشه و کاربرد"
      ],
      [
       "minimal-term",
       "تعریف مینیمال"
      ]
     ],
     "default": "lexicon-reveal",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "page-turn",
       "ورق زدن صفحه"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "soft-fade",
       "محو نرم"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "مفهوم کلیدی اقتصاد رفتاری",
    "term": "اثر لنگراندازی",
    "phonetic": "Anchoring Bias",
    "part_of_speech": "سوگیری شناختی",
    "definition": "تمایل ذهن انسان به اتکای بیش از حد بر اولین عدد یا اطلاعاتی که هنگام تصمیم‌گیری دریافت می‌کند.",
    "example": "وقتی قیمت اولیه‌ای خط خورده و تخفیف کنار آن نوشته می‌شود، قیمت اول به عنوان «لنگر» قضاوت ما را هدایت می‌کند.",
    "layout": "SLIDE"
   },
   "order": 250,
   "version": 1
  }
 },
 {
  "name": "quiz_poll",
  "js": "../templates/quiz_poll/template.js",
  "schema": {
   "name": "quiz_poll",
   "label": "کوییز و نظرسنجی (Quiz / Poll)",
   "description": "سؤال چندگزینه‌ای با نوار شمارش‌معکوس و نمایش پاسخ درست یا درصد آرای هر گزینه در لحظه مشخص.",
   "aliases": [
    "quiz-poll",
    "کوییز",
    "نظرسنجی",
    "آزمون"
   ],
   "category": "آموزش",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا",
     "type": "text",
     "default": "آزمون کوتاه",
     "editable": true
    },
    {
     "key": "question",
     "label": "متن سؤال اصلی",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "options",
     "label": "گزینه‌ها (هر خط یک گزینه یا جدول label/percent)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "correct_index",
     "label": "شماره گزینه درست (از ۱ شروع می‌شود؛ ۰ برای نظرسنجی بدون پاسخ درست)",
     "type": "number",
     "default": 2,
     "editable": false
    },
    {
     "key": "reveal_at",
     "label": "زمان نمایش پاسخ درست (ثانیه)",
     "type": "number",
     "default": 2.4,
     "editable": false
    },
    {
     "key": "explanation",
     "label": "توضیح کوتاه پاسخ (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "option-cascade",
       "ورود پلکانی گزینه‌ها"
      ],
      [
       "countdown-reveal",
       "تایمر و پاسخ درست"
      ],
      [
       "studio-quiz",
       "کوییز استودیویی"
      ],
      [
       "minimal-poll",
       "نظرسنجی ساده"
      ]
     ],
     "default": "countdown-reveal",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "push-up",
       "هل دادن به بالا"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "soft-fade",
       "محو نرم"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "حدس بزنید",
    "question": "کدام عامل بیشترین سهم را در حفظ توجه مخاطب در ۱۰ ثانیه اول دارد؟",
    "options": "۱. کیفیت میکروفون\n۲. شفافیت مسئله و کنجکاوی فوری\n۳. تعداد افکت‌های تصویری\n۴. طول ویدیو",
    "correct_index": 2,
    "reveal_at": 2.4,
    "explanation": "مخاطب در ۳ تا ۱۰ ثانیه اول تصمیم می‌گیرد آیا موضوع به مسئله او پاسخ می‌دهد یا نه.",
    "layout": "SLIDE"
   },
   "order": 260,
   "version": 1
  }
 },
 {
  "name": "mistake_vs_correct",
  "js": "../templates/mistake_vs_correct/template.js",
  "schema": {
   "name": "mistake_vs_correct",
   "label": "اشتباه رایج در برابر روش درست (Mistake vs Correct)",
   "description": "مقایسه آموزشی یک اشتباه پرتکرار (با خط‌زدن متحرک) در کنار روش صحیح و نکته اجرایی.",
   "aliases": [
    "mistake-vs-correct",
    "غلط-درست",
    "اشتباه-رایج"
   ],
   "category": "آموزش",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا",
     "type": "text",
     "default": "نکته آموزشی",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان درس",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "wrong_label",
     "label": "تیتر ستون اشتباه",
     "type": "text",
     "default": "اشتباه رایج",
     "editable": true
    },
    {
     "key": "wrong_text",
     "label": "توضیح اشتباه رایج",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "right_label",
     "label": "تیتر ستون درست",
     "type": "text",
     "default": "روش درست",
     "editable": true
    },
    {
     "key": "right_text",
     "label": "توضیح روش درست",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "tip",
     "label": "نکته کلیدی مربی (پایین)",
     "type": "text",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "cross-to-check",
       "خط زدن غلط و تأکید درست"
      ],
      [
       "split-fix",
       "اصلاح دو ستونه"
      ],
      [
       "coach-callout",
       "نکته مربی"
      ],
      [
       "minimal-fix",
       "اصلاح مینیمال"
      ]
     ],
     "default": "cross-to-check",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "push-left",
       "هل دادن به چپ"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "soft-fade",
       "محو نرم"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "اصول ارائه مؤثر",
    "title": "چطور نمودار را روی صفحه توضیح دهیم؟",
    "wrong_label": "اشتباه رایج",
    "wrong_text": "پر کردن اسلاید با ۶ نمودار هم‌زمان و خواندن تک‌تک عددهای جدول با سرعت بالا.",
    "right_label": "روش درست",
    "right_text": "نمایش یک پیام اصلی، برجسته‌کردن یک عدد کلیدی و دادن ۲ ثانیه مکث برای درک مخاطب.",
    "tip": "قاعده طلایی: هر اسلاید فقط یک ایده اصلی دارد، نه یک گزارش کامل.",
    "layout": "SLIDE"
   },
   "order": 270,
   "version": 1
  }
 },
 {
  "name": "step_by_step",
  "js": "../templates/step_by_step/template.js",
  "schema": {
   "name": "step_by_step",
   "label": "مراحل گام‌به‌گام (Step-by-Step)",
   "description": "نمایش فرآیند یا آموزش ۳ تا ۵ مرحله‌ای با خط پیشرفت متحرک؛ در حالت ۱۶:۹ افقی و در ۹:۱۶ و ۱:۱ عمودی چیده می‌شود.",
   "aliases": [
    "step-by-step",
    "گام-به-گام",
    "مراحل"
   ],
   "category": "آموزش",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا",
     "type": "text",
     "default": "راهنمای اجرایی",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان فرآیند",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "steps",
     "label": "مراحل (هر خط «عنوان: توضیح» یا جدول title/detail)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "active_step",
     "label": "شماره مرحله برجسته (اختیاری، ۰ = همه یکسان)",
     "type": "number",
     "default": 0,
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "rail-progress",
       "خط پیشرفت مرحله‌ای"
      ],
      [
       "card-ladder",
       "نردبان کارت‌ها"
      ],
      [
       "editorial-steps",
       "مراحل تحریریه"
      ],
      [
       "minimal-steps",
       "گام‌های تمیز"
      ]
     ],
     "default": "rail-progress",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "push-left",
       "هل دادن به چپ"
      ],
      [
       "soft-fade",
       "محو نرم"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "روش ۴ مرحله‌ای",
    "title": "چطور یک ویدیوی تحلیلی در ۶۰ دقیقه بسازیم؟",
    "steps": "تعیین زاویه دید: فقط یک پرسش مشخص را انتخاب کنید\nجمع‌آوری ۲ سند: آمار معتبر و منبع دست‌اول بیاورید\nتدوین اسلایدها: هر ایده را در یک قاب ساده بچینید\nضبط و انتشار: با ریتم آرام و مکث‌های حساب‌شده بخوانید",
    "active_step": 0,
    "layout": "SLIDE"
   },
   "order": 280,
   "version": 1
  }
 },
 {
  "name": "hook_title",
  "js": "../templates/hook_title/template.js",
  "schema": {
   "name": "hook_title",
   "label": "قلاب ۳ ثانیه (Hook Title)",
   "description": "تیتر آغازین پرانرژی برای شورتس، ریلز و شروع یوتیوب با تأکید دو رنگ، عدد قلاب اختیاری و حرکت کینتیک سریع.",
   "aliases": [
    "hook-title",
    "قلاب",
    "تیتر-شورتس"
   ],
   "category": "شبکه‌های اجتماعی",
   "fields": [
    {
     "key": "kicker",
     "label": "برچسب قلاب بالا (Kicker)",
     "type": "text",
     "default": "نکته‌ای که کمتر گفته می‌شود",
     "editable": true
    },
    {
     "key": "title",
     "label": "خط اول تیتر اصلی",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "accent_line",
     "label": "خط دوم برجسته (رنگ تأکید)",
     "type": "text",
     "editable": true
    },
    {
     "key": "subtext",
     "label": "زیرمتن کوتاه / دعوت به ادامه",
     "type": "text",
     "editable": true
    },
    {
     "key": "stat",
     "label": "عدد قلاب اختیاری (مثلاً ۹۲٪)",
     "type": "text",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "punch-hook",
       "قلاب ۳ ثانیه پرضربه"
      ],
      [
       "split-slam",
       "تیتر دو تکه کوبنده"
      ],
      [
       "vertical-viral",
       "ریتم شورتس و ریلز"
      ],
      [
       "minimal-hook",
       "قلاب مینیمال"
      ]
     ],
     "default": "punch-hook",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "whip-pan-up",
       "چرخش سریع عمودی"
      ],
      [
       "zoom-through-in",
       "عبور زوم به داخل"
      ],
      [
       "film-flash",
       "فلش نگاتیو فیلم"
      ],
      [
       "soft-fade",
       "محو نرم"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "kicker": "در ۳ ثانیه ببینید",
    "title": "چرا ۹۰٪ ویدیوها قبل از ثانیه پنجم",
    "accent_line": "رد می‌شوند؟",
    "subtext": "سه خطای ساده که با یک تغییر کوچک حل می‌شود",
    "stat": "۹۰٪",
    "layout": "SLIDE"
   },
   "order": 290,
   "version": 1
  }
 },
 {
  "name": "before_after",
  "js": "../templates/before_after/template.js",
  "schema": {
   "name": "before_after",
   "label": "قبل و بعد پرده‌ای (Before / After Wipe)",
   "description": "مقایسه تصویری یا متنی قبل و بعد با پرده متحرک و خط جداکننده زنده؛ سازگار با عکس یا کارت متنی در هر ۳ فرمت.",
   "aliases": [
    "before_after_wipe",
    "قبل-بعد-تصویری",
    "پرده-مقایسه"
   ],
   "category": "شبکه‌های اجتماعی",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا",
     "type": "text",
     "default": "مقایسه تغییر",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان مقایسه",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "before_label",
     "label": "برچسب قبل (Before)",
     "type": "text",
     "default": "قبل",
     "editable": true
    },
    {
     "key": "before_text",
     "label": "متن یا توضیح قبل",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "before_image",
     "label": "عکس قبل (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "after_label",
     "label": "برچسب بعد (After)",
     "type": "text",
     "default": "بعد",
     "editable": true
    },
    {
     "key": "after_text",
     "label": "متن یا توضیح بعد",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "after_image",
     "label": "عکس بعد (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "curtain-wipe",
       "پرده مقایسه قبل و بعد"
      ],
      [
       "split-delta",
       "تغییر دو نیمه"
      ],
      [
       "slider-sweep",
       "اسلایدر زنده"
      ],
      [
       "minimal-compare",
       "مقایسه تمیز"
      ]
     ],
     "default": "slider-sweep",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "split-curtain",
       "پرده دوقسمتی"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "soft-fade",
       "محو نرم"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "بازطراحی صفحه",
    "title": "تأثیر حذف شلوغی بصری بر نرخ خوانایی",
    "before_label": "قبل از بازطراحی",
    "before_text": "۱۲ ویجت هم‌زمان، ۳ رنگ هشدار متضاد و زمان پیدا کردن دکمه اصلی: ۹ ثانیه.",
    "after_label": "بعد از بازطراحی",
    "after_text": "سلسله‌مراتب تایپوگرافی شفاف، یک کنش اصلی و زمان انجام کار: ۲.۱ ثانیه.",
    "layout": "SLIDE"
   },
   "order": 300,
   "version": 1
  }
 },
 {
  "name": "audiogram",
  "js": "../templates/audiogram/template.js",
  "schema": {
   "name": "audiogram",
   "label": "آدیوگرام پادکست (Audiogram)",
   "description": "کارت صوتی پادکست و گفتگو با موج صوتی زنده و قطعی، عکس یا کاور اپیزود، نام گوینده و نقل‌قول کینتیک.",
   "aliases": [
    "podcast-audiogram",
    "آدیوگرام",
    "موج-صوت"
   ],
   "category": "پادکست",
   "fields": [
    {
     "key": "show",
     "label": "نام پادکست یا برنامه (Show)",
     "type": "text",
     "default": "پادکست خرده‌گیر",
     "editable": true
    },
    {
     "key": "speaker",
     "label": "نام گوینده / مهمان (Speaker)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "role",
     "label": "سمت یا عنوان اپیزود",
     "type": "text",
     "editable": true
    },
    {
     "key": "quote",
     "label": "جمله شاخص گفتار (Quote / Caption)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "avatar",
     "label": "تصویر گوینده یا کاور اپیزود (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "episode",
     "label": "شماره اپیزود / زمان (مثلاً EP 42 · 18:24)",
     "type": "text",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "studio-wave",
       "موج صوتی استودیو"
      ],
      [
       "podcast-quote",
       "نقل‌قول پادکست"
      ],
      [
       "caption-pulse",
       "نبض زیرنویس"
      ],
      [
       "minimal-audio",
       "آدیوگرام مینیمال"
      ]
     ],
     "default": "studio-wave",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "soft-fade",
       "محو نرم"
      ],
      [
       "zoom-iris",
       "گشایش زوم نرم"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "show": "پادکست خرده‌گیر",
    "speaker": "دکتر مریم رضایی",
    "role": "پژوهشگر اقتصاد رفتاری",
    "quote": "بخش بزرگی از تصمیم‌های مالی ما نه روی *ماشین‌حساب*، بلکه بر اساس داستانی که به خودمان می‌گوییم گرفته می‌شود.",
    "episode": "اپیزود ۴۲ · ۱۸:۲۴",
    "layout": "SLIDE"
   },
   "order": 310,
   "version": 1
  }
 },
 {
  "name": "comparison_table",
  "js": "../templates/comparison_table/template.js",
  "schema": {
   "name": "comparison_table",
   "label": "جدول مقایسه‌ای (Comparison Table)",
   "description": "جدول مقایسه‌ای تمیز و تحریریه با ستون برنده برجسته، ورود پلکانی ردیف‌ها و سازگاری کامل با ۱۶:۹، ۹:۱۶ و ۱:۱.",
   "aliases": [
    "comparison-table",
    "جدول-مقایسه",
    "ماتریس"
   ],
   "category": "داده",
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا",
     "type": "text",
     "default": "مقایسه جامع",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان جدول",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "columns",
     "label": "ستون‌ها (با ویرگول جدا کنید؛ ستون اول نام معیار است)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "rows",
     "label": "ردیف‌ها (هر خط یک ردیف؛ مقادیر با | جدا شوند)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "highlight_col",
     "label": "شماره ستون برنده برای برجسته‌سازی (مثلاً ۲ یا ۳؛ ۰ = بدون برجسته)",
     "type": "number",
     "default": 3,
     "editable": false
    },
    {
     "key": "source",
     "label": "منبع داده‌ها",
     "type": "text",
     "editable": false
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "matrix-sweep",
       "جدول مقایسه‌ای زنده"
      ],
      [
       "winner-glow",
       "تأکید برنده"
      ],
      [
       "editorial-grid",
       "شبکه تحریریه"
      ],
      [
       "minimal-table",
       "جدول ساده"
      ]
     ],
     "default": "matrix-sweep",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "shutter-bars",
       "کرکره ستونی"
      ],
      [
       "curtain-rtl",
       "پرده از راست به چپ"
      ],
      [
       "soft-fade",
       "محو نرم"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "eyebrow": "مقایسه فنی",
    "title": "روش سنتی در برابر خط تولید خودکار استودیو",
    "columns": "معیار, تدوین دستی, استودیوی خرده‌گیر",
    "rows": "زمان تولید هر اسلاید | ۴۵ دقیقه | ۳ دقیقه\nدقت تایپوگرافی فارسی | متغیر | ۱۰۰٪ استاندارد\nخروجی سه فرمت هم‌زمان | ✕ | ✓\nبازتولید قطعی (Deterministic) | ✕ | ✓",
    "highlight_col": 3,
    "source": "آزمون داخلی خط تولید · ۱۴۰۴",
    "layout": "SLIDE"
   },
   "order": 320,
   "version": 1
  }
 },
 {
  "name": "newspaper_clip",
  "js": "../templates/newspaper_clip/template.js",
  "schema": {
   "name": "newspaper_clip",
   "label": "بریده روزنامه آرشیوی (Newspaper Clip)",
   "description": "بریده روزنامه یا مجله تحریریه با بافت کاغذ، نام نشریه، تاریخ، تیتر، متن گزارش و هایلایت ماژیک متحرک روی جمله کلیدی.",
   "aliases": [
    "newspaper-clip",
    "بریده-روزنامه",
    "روزنامه"
   ],
   "category": "داستان",
   "fields": [
    {
     "key": "publication",
     "label": "نام روزنامه یا نشریه (Publication)",
     "type": "text",
     "required": true,
     "default": "روزنامه تحلیلی اقتصاد",
     "editable": true
    },
    {
     "key": "date",
     "label": "تاریخ و شماره نسخه (Date)",
     "type": "text",
     "default": "۱۴ آبان ۱۴۰۳ · شماره ۴۸۱۲",
     "editable": true
    },
    {
     "key": "headline",
     "label": "تیتر خبر در روزنامه",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "excerpt",
     "label": "پاراگراف خبر (برای هایلایت ماژیک از ==متن== استفاده کنید)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "caption",
     "label": "توضیح تحریریه پایین بریده (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "preset",
     "label": "سبک انیمیشن",
     "type": "select",
     "options": [
      [
       "auto",
       "کلاسیک / ارث‌بری"
      ],
      [
       "random",
       "🎲 تصادفی"
      ],
      [
       "press-zoom",
       "زوم روزنامه آرشیوی"
      ],
      [
       "marker-clip",
       "بریده با هایلایت ماژیک"
      ],
      [
       "archival-paper",
       "بافت کاغذ تاریخی"
      ],
      [
       "minimal-clip",
       "بریده روزنامه تمیز"
      ]
     ],
     "default": "marker-clip",
     "editable": false
    },
    {
     "key": "transition",
     "label": "ترنزیشن ورود",
     "type": "select",
     "options": [
      [
       "auto",
       "ارث‌بری"
      ],
      [
       "paper-tear",
       "پاره‌شدن کاغذ تحریریه"
      ],
      [
       "page-turn",
       "ورق زدن صفحه"
      ],
      [
       "soft-fade",
       "محو نرم"
      ]
     ],
     "default": "auto",
     "editable": false
    },
    {
     "key": "seed",
     "label": "بذر تصادفی",
     "type": "number",
     "default": 0,
     "editable": false
    }
   ],
   "example": {
    "publication": "آرشیو روزنامه اطلاعات اقتصادی",
    "date": "۲۳ مهر ۱۳۸۷ · صفحه ۴",
    "headline": "افزایش بی‌سابقه تقاضا برای انرژی‌های تجدیدپذیر در شهرهای بزرگ",
    "excerpt": "بر اساس گزارش منتشرشده، ==هزینه تولید برق خورشیدی در کمتر از یک دهه بیش از ۸۰ درصد کاهش یافته== و این روند نقشه سرمایه‌گذاری دهه آینده را تغییر خواهد داد.",
    "caption": "سندی که پیش‌بینی آن امروز به واقعیت تبدیل شده است.",
    "layout": "SLIDE"
   },
   "order": 330,
   "version": 1
  }
 },
 {
  "name": "asch_lines",
  "js": "../templates/asch_lines/template.js",
  "schema": {
   "name": "asch_lines",
   "label": "آزمایش خطوط اش (Asch Lines)",
   "description": "The Asch line test as a demonstration: test (viewer picks), baseline, group answering one by one, answers grid vs people, people figures, sequential bars.",
   "aliases": [
    "asch",
    "line-test"
   ],
   "category": "داده و پژوهش",
   "fields": [
    {
     "key": "mode",
     "label": "mode (test|baseline|group|answers|people|bars)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "title",
     "label": "title",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "question",
     "label": "question",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "value",
     "label": "number",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "label",
     "label": "label",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "caption",
     "label": "caption",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "not_label",
     "label": "what it does NOT mean",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "groups",
     "label": "people groups",
     "type": "list",
     "required": false,
     "editable": true
    },
    {
     "key": "bars",
     "label": "bars",
     "type": "list",
     "required": false,
     "editable": true
    },
    {
     "key": "show",
     "label": "bars visible at start",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "question_word",
     "label": "question_word",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "reveal_at",
     "label": "reveal_at",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "prefix",
     "label": "prefix",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "suffix",
     "label": "suffix",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "value_word",
     "label": "value_word",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "people",
     "label": "people",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "real_index",
     "label": "real_index",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "answer",
     "label": "answer",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "answers_word",
     "label": "answers_word",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "step",
     "label": "step",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "filled",
     "label": "filled",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "not_word",
     "label": "not_word",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "figures",
     "label": "figures",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "limit",
     "label": "limit",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "max",
     "label": "max",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "decimals",
     "label": "decimals",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "guess_hold",
     "label": "seconds of 'pause & guess' countdown before the reveal (test mode)",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "guess_prompt",
     "label": "on-screen guess prompt",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "guess_cta",
     "label": "comment call-to-action chip",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "plateau_label",
     "label": "plateau note over the bars (bars mode, e.g. 'After three: very little more')",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "plateau_at",
     "label": "narration word when the plateau note fades in (bars mode; default: visible from the start)",
     "type": "text",
     "required": false,
     "editable": true
    }
   ],
   "example": {
    "mode": "bars",
    "title": "Errors by size of the wrong *majority*",
    "bars": [
     {
      "label": "1 opponent",
      "value": 3.6,
      "opponents": 1
     },
     {
      "label": "2 opponents",
      "value": 13.6,
      "opponents": 2
     },
     {
      "label": "3 opponents",
      "value": 31.8,
      "opponents": 3,
      "highlight": true
     }
    ],
    "say": "With one, 3.6. With two, 13.6. With three, 31.8."
   }
  }
 },
 {
  "name": "bad_vs_good",
  "js": "../templates/bad_vs_good/template.js",
  "schema": {
   "name": "bad_vs_good",
   "label": "Bad vs good (scribble, X stamp, green check)",
   "aliases": [
    "dont_do_this",
    "bad-vs-good",
    "wrong_right"
   ],
   "category": "compare",
   "description": "The wrong idea lands as a card, gets scribbled over with an X stamp and shoved aside; the right idea slides in with a green check. Times follow bad_at / good_at words.",
   "fields": [
    {
     "key": "bad",
     "label": "the wrong idea (quote or claim)",
     "type": "textarea",
     "editable": true,
     "required": true,
     "max_len": 80
    },
    {
     "key": "good",
     "label": "the right idea",
     "type": "textarea",
     "editable": true,
     "required": true,
     "max_len": 80
    },
    {
     "key": "bad_label",
     "label": "bad_label",
     "type": "text",
     "editable": true,
     "default": "WRONG"
    },
    {
     "key": "good_label",
     "label": "good_label",
     "type": "text",
     "editable": true,
     "default": "RIGHT"
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "dim background photo",
     "type": "image",
     "editable": true
    },
    {
     "key": "bad_at",
     "label": "bad_at",
     "type": "text",
     "editable": true
    },
    {
     "key": "good_at",
     "label": "good_at",
     "type": "text",
     "editable": true
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "bad_vs_good",
    "bad": "\"36.8% of people conformed\"",
    "good": "36.8% of the *answers* were wrong",
    "bad_label": "Not this",
    "good_label": "This",
    "good_at": "answers"
   }
  }
 },
 {
  "name": "chapter_map",
  "js": "../templates/chapter_map/template.js",
  "schema": {
   "name": "chapter_map",
   "label": "Chapter map / roadmap board",
   "aliases": [
    "roadmap",
    "chapter-map",
    "big_picture",
    "big-picture"
   ],
   "category": "structure",
   "description": "The video's roadmap as one board of chapter cards on a path. mode overview: the board builds (intro). mode enter: zoom out to the board, finished chapters get a check and dim, camera flies into the current chapter which becomes the full-frame chapter title card with a CHAPTER n/N scrubber (use at every chapter start, instead of chapter_card). mode complete: pull back, every chapter ticks done, optional `next` ghost node (end of video). chapters default to the deck's chapter_title list.",
   "fields": [
    {
     "key": "mode",
     "label": "overview | enter | complete",
     "type": "select",
     "editable": true,
     "options": [
      "overview",
      "enter",
      "complete"
     ],
     "default": "enter"
    },
    {
     "key": "current",
     "label": "chapter number to enter (1-based)",
     "type": "number",
     "editable": true,
     "min": 1,
     "max": 9
    },
    {
     "key": "chapters",
     "label": "[{title, short, image, subtitle}] — default: the deck's chapter_title values in order",
     "type": "list",
     "editable": true
    },
    {
     "key": "prefix",
     "label": "label before the number (CHAPTER / FORCE / PART)",
     "type": "text",
     "editable": true,
     "default": "CHAPTER"
    },
    {
     "key": "number",
     "label": "number shown on the title card (default = current)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "entered chapter title (default chapters[current].title)",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "subtitle",
     "label": "one short line under the title",
     "type": "textarea",
     "editable": true,
     "max_len": 80
    },
    {
     "key": "image",
     "label": "background photo of the entered title card",
     "type": "image",
     "editable": true
    },
    {
     "key": "reveal_words",
     "label": "overview: one narration word per chapter that pops its node",
     "type": "list",
     "editable": true
    },
    {
     "key": "fly_at",
     "label": "word (or seconds) when the camera flies into the chapter",
     "type": "text",
     "editable": true
    },
    {
     "key": "next",
     "label": "complete: title of the next episode (ghost node)",
     "type": "text",
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true
    },
    {
     "key": "caption",
     "label": "caption",
     "type": "textarea",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "caption_at",
     "label": "caption_at",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "chapter_map",
    "mode": "enter",
    "current": 2,
    "prefix": "FORCE",
    "number": "1",
    "title": "Fear *Inside* Your Own Head",
    "subtitle": "Before anyone reacts, you feel it first.",
    "image": "wm-woman-portrait-dusk.jpg"
   }
  }
 },
 {
  "name": "checklist_reveal",
  "js": "../templates/checklist_reveal/template.js",
  "schema": {
   "name": "checklist_reveal",
   "label": "Checklist reveal / recap stack",
   "aliases": [
    "recap_stack",
    "checklist-reveal",
    "recap"
   ],
   "category": "list",
   "description": "Items tick one by one on the narration (✓ yes, ✗ no, → todo); earlier items dim. Also the recap_stack device: a quick 'so far' of previous points before the next chapter, ending on a question taken from the narration.",
   "fields": [
    {
     "key": "items",
     "label": "[{text, at, tone yes|no|todo}] or 'text|word' (2–5 items)",
     "type": "list",
     "editable": true,
     "required": true,
     "max_items": 5
    },
    {
     "key": "title",
     "label": "title",
     "type": "text",
     "editable": true,
     "max_len": 60
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "image",
     "type": "image",
     "editable": true
    },
    {
     "key": "question",
     "label": "closing line — a phrase of the narration",
     "type": "text",
     "editable": true,
     "max_len": 70
    },
    {
     "key": "question_at",
     "label": "question_at",
     "type": "text",
     "editable": true
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "recap_stack",
    "eyebrow": "So far",
    "items": [
     {
      "text": "Askers *underestimate* how hard refusing feels",
      "tone": "yes"
     },
     {
      "text": "Decliners *overestimate* the backlash",
      "tone": "yes"
     }
    ],
    "question": "So why do some rooms still *freeze*?"
   }
  }
 },
 {
  "name": "docu_evidence",
  "js": "../templates/docu_evidence/template.js",
  "schema": {
   "name": "docu_evidence",
   "label": "سند و پرونده مستند (Documentary Evidence)",
   "description": "گسترهٔ مستند سبک Vox / Johnny Harris با عکس آرشیوی، نقل‌قول هایلایت‌شده، عدد کلیدی و نکات شواهد گام‌به‌گام",
   "aliases": [
    "docu-evidence",
    "evidence-spread",
    "سند مستند",
    "پرونده مستند"
   ],
   "fields": [
    {
     "key": "eyebrow",
     "label": "برچسب بالا (Eyebrow)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "عنوان اصلی (Title)",
     "type": "text",
     "editable": true
    },
    {
     "key": "quote",
     "label": "نقل‌قول یا یافته کلیدی (Quote)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "evidence_photo",
     "label": "تصویر سند اصلی (Evidence Photo)",
     "type": "image",
     "editable": true
    },
    {
     "key": "photo_caption",
     "label": "توضیح زیر تصویر (Caption)",
     "type": "text",
     "editable": true
    },
    {
     "key": "secondary_photo",
     "label": "تصویر شواهد دوم (اختیاری)",
     "type": "image",
     "editable": true
    },
    {
     "key": "stat_value",
     "label": "عدد شاخص کلیدی (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "stat_label",
     "label": "برچسب عدد شاخص (اختیاری)",
     "type": "text",
     "editable": true
    },
    {
     "key": "finding_points",
     "label": "نکات کلیدی (هر خط یک مورد)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "source",
     "label": "منبع / استناد علمی (Source)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "docu_evidence",
    "eyebrow": "DOCUMENTARY EVIDENCE · ARCHIVE",
    "title": "Why *Expected* Judgment Feels So Heavy",
    "quote": "Those who went along expected the quiet refuser to ==look down on them== — even when the refuser never lectured anyone.",
    "evidence_photo": "/assets/documentary-film-desk.jpg",
    "photo_caption": "Archival behavioral study notes & experimental transcripts",
    "secondary_photo": "/assets/psychology-lab.jpg",
    "stat_value": "4 Studies",
    "stat_label": "Monin, Sawyer & Marquez (2008)",
    "finding_points": "Going along triggers defensive anticipation\nOutside observers rate the quiet refuser as more moral\nNo lecture is needed to create tension",
    "source": "Monin, Sawyer & Marquez (2008), JPSP 95(1), 76–93",
    "layout": "SCAM",
    "duration": 22
   }
  }
 },
 {
  "name": "end_screen",
  "js": "../templates/end_screen/template.js",
  "schema": {
   "name": "end_screen",
   "label": "End screen (question + 2 video slots + subscribe)",
   "aliases": [
    "end-screen",
    "endscreen"
   ],
   "category": "podcast",
   "description": "YouTube end-screen layout for the last 10–20 s: the closing question left, two video slots right (next episode + one more), a round subscribe slot.",
   "fields": [
    {
     "key": "question",
     "label": "question",
     "type": "textarea",
     "editable": true,
     "required": true,
     "max_len": 110
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true,
     "default": "COMMENT BELOW"
    },
    {
     "key": "videos",
     "label": "[{title, image, label}] max 2",
     "type": "list",
     "editable": true,
     "max_items": 2
    },
    {
     "key": "subscribe",
     "label": "subscribe",
     "type": "text",
     "editable": true,
     "default": "SUBSCRIBE"
    },
    {
     "key": "channel",
     "label": "channel name under the subscribe slot (default: the brand — Asho History)",
     "type": "text",
     "editable": true,
     "max_len": 30
    },
    {
     "key": "avatar",
     "label": "subscribe-slot avatar (default: the brand logo)",
     "type": "image"
    },
    {
     "key": "image",
     "label": "image",
     "type": "image",
     "editable": true
    }
   ],
   "example": {
    "template": "end_screen",
    "question": "When did you last say *\"yes\"* just to avoid five awkward seconds?",
    "videos": [
     {
      "title": "AI Confidence vs. Independent Thinking",
      "image": "ai-glass-reflection.jpg"
     }
    ]
   }
  }
 },
 {
  "name": "evidence_doc",
  "js": "../templates/evidence_doc/template.js",
  "schema": {
   "name": "evidence_doc",
   "label": "سند پژوهشی با هایلایت (Evidence Document)",
   "description": "A study sheet slides in, a highlighter sweeps a plain-language summary, the number rises from it, and the caveat (sample size, pilot) is pinned as large as the number.",
   "aliases": [
    "evidence-doc",
    "research-sheet"
   ],
   "category": "داده و پژوهش",
   "fields": [
    {
     "key": "paper_label",
     "label": "journal line",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "paper_title",
     "label": "paper title",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "paper_authors",
     "label": "authors",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "sentence",
     "label": "highlighted summary (*bold*)",
     "type": "textarea",
     "required": true,
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "stat",
     "label": "stat (e.g. 77%)",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "label",
     "label": "stat label",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "caveat_value",
     "label": "caveat number (e.g. 51)",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "caveat",
     "label": "caveat text",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "takeaway",
     "label": "takeaway",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "stat_word",
     "label": "stat_word",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "caveat_word",
     "label": "caveat_word",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "color",
     "label": "color",
     "type": "text",
     "required": false,
     "editable": false
    }
   ],
   "example": {
    "paper_label": "JPSP · 2024",
    "paper_title": "Saying no",
    "paper_authors": "Givi & Kirk",
    "sentence": "Most respondents had accepted an *unwanted* invitation",
    "stat": "77%",
    "label": "had accepted an unwanted invitation",
    "caveat_value": "51",
    "caveat": "people · a small *pilot*",
    "say": "In a small pilot survey of 51 people, 77 percent said yes."
   }
  }
 },
 {
  "name": "evidence_split",
  "js": "../templates/evidence_split/template.js",
  "schema": {
   "name": "evidence_split",
   "label": "مطالعه اصلی در برابر تکرار (Evidence Split)",
   "description": "Original study vs replication as two documents: a page edge splits the frame, verdict stamps land, then (phase why) the differences appear as labelled bridges and a caution line.",
   "aliases": [
    "evidence-split",
    "original-vs-replication"
   ],
   "category": "داده و پژوهش",
   "fields": [
    {
     "key": "phase",
     "label": "phase (verdict|why)",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "title",
     "label": "title",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "left_kicker",
     "label": "left kicker",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "left_headline",
     "label": "left headline",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "left_authors",
     "label": "left authors",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "left_finding",
     "label": "left finding",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "left_stamp",
     "label": "left stamp",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "right_kicker",
     "label": "right kicker",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "right_headline",
     "label": "right headline",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "right_authors",
     "label": "right authors",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "right_finding",
     "label": "right finding",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "right_stamp",
     "label": "right stamp",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "differences",
     "label": "differences (one per line)",
     "type": "list",
     "required": false,
     "editable": true
    },
    {
     "key": "caution",
     "label": "caution line",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "left_stamp_word",
     "label": "left_stamp_word",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "right_word",
     "label": "right_word",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "right_stamp_word",
     "label": "right_stamp_word",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "caution_word",
     "label": "caution_word",
     "type": "text",
     "required": false,
     "editable": false
    }
   ],
   "example": {
    "title": "Original vs *replication*",
    "left_kicker": "ORIGINAL · 2008",
    "left_headline": "Lab experiment",
    "left_authors": "Monin et al.",
    "left_finding": "Effect found",
    "left_stamp": "FOUND",
    "right_kicker": "REPLICATION · 2015",
    "right_headline": "Online survey",
    "right_authors": "Holubar",
    "right_finding": "Not repeated",
    "right_stamp": "NOT REPEATED",
    "say": "A later replication did not repeat it."
   }
  }
 },
 {
  "name": "group_chat",
  "js": "../templates/group_chat/template.js",
  "schema": {
   "name": "group_chat",
   "label": "گروه چت متحرک (Group Chat)",
   "description": "Full-frame messaging thread: typing indicators, bubbles on the narration, reactions, seen-by, silence; prior: N continues a thread across beats.",
   "aliases": [
    "group-chat",
    "messages-thread"
   ],
   "category": "شبکه‌های اجتماعی و شورتس (Social & Shorts)",
   "fields": [
    {
     "key": "title",
     "label": "group name",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "members",
     "label": "members line",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "messages",
     "label": "messages (Name: text | me: text)",
     "type": "list",
     "required": true,
     "editable": true
    },
    {
     "key": "prior",
     "label": "messages already shown (continuation)",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "caption",
     "label": "big side caption",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "side",
     "label": "caption side (left|right)",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "silence",
     "label": "silence marker text",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "tag",
     "label": "corner tag (e.g. ILLUSTRATION)",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "avatar",
     "label": "avatar",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "silence_at",
     "label": "silence_at",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "caption_at",
     "label": "caption_at",
     "type": "text",
     "required": false,
     "editable": false
    }
   ],
   "example": {
    "title": "Team Lunch 🍜",
    "members": "Maya, Leo, Sam, you",
    "messages": [
     "Maya: lunch at 1? 🍜",
     "Leo: in!!",
     "me: I'm good, thanks — enjoy!",
     "Sam: 👍"
    ],
    "caption": "A short, warm *no*",
    "say": "Lunch at one? Leo is in. I'm good, thanks. Sam says thumbs up."
   }
  }
 },
 {
  "name": "montage",
  "js": "../templates/montage/template.js",
  "schema": {
   "name": "montage",
   "label": "Montage sequence (full-bleed panels on the narration)",
   "description": "One beat cut as a fast documentary sequence: each panel is a full-bleed photo with a short kinetic caption; panels whip in on the narration word in `at`. kind: echo = imagined reactions multiply behind an invitation and collapse into the real reply. Replaces three-card / split / bullet layouts in cinematic decks.",
   "aliases": [
    "sequence",
    "montage-sequence"
   ],
   "category": "media",
   "fields": [
    {
     "key": "panels",
     "label": "panels [{photo, text, kicker, at, stat, kind, echoes, reply, collapse_at}]",
     "type": "list",
     "required": true,
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true
    },
    {
     "key": "source",
     "label": "source line",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "montage",
    "say": "Fear in your head, silent judgment, and group pressure.",
    "panels": [
     {
      "photo": "rainy-window-cafe.jpg",
      "text": "Fear in your *head*"
     },
     {
      "photo": "theater-stage.jpg",
      "text": "Silent *judgment*",
      "at": "silent"
     },
     {
      "photo": "wm-street-crowd.jpg",
      "text": "Group *pressure*",
      "at": "group"
     }
    ]
   }
  }
 },
 {
  "name": "number_morph",
  "js": "../templates/number_morph/template.js",
  "schema": {
   "name": "number_morph",
   "label": "عدد که به عدد دیگر تبدیل می‌شود (Number Morph)",
   "description": "Guess vs reality as ONE continuous data animation across beats: a number counts in with people figures, then collapses into the real number, then the ratio. phase: guess | reality | compare.",
   "aliases": [
    "number-morph",
    "guess-vs-reality"
   ],
   "category": "عدد",
   "fields": [
    {
     "key": "phase",
     "label": "phase (guess|reality|compare)",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "from_value",
     "label": "first number",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "to_value",
     "label": "second number",
     "type": "text",
     "required": true,
     "editable": true
    },
    {
     "key": "from_label",
     "label": "label of first",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "to_label",
     "label": "label of second",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "caption",
     "label": "caption under first",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "to_caption",
     "label": "caption under second",
     "type": "textarea",
     "required": false,
     "editable": true
    },
    {
     "key": "ratio",
     "label": "ratio hero (e.g. ≈3×)",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "ratio_label",
     "label": "ratio caption",
     "type": "text",
     "required": false,
     "editable": true
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "required": false,
     "editable": false
    },
    {
     "key": "compare_word",
     "label": "compare_word",
     "type": "text",
     "required": false,
     "editable": false
    }
   ],
   "example": {
    "phase": "reality",
    "from_value": "7.2",
    "to_value": "2.3",
    "from_label": "THEIR GUESS",
    "to_label": "REALITY",
    "caption": "people they expected to ask",
    "to_caption": "people they actually needed",
    "say": "They guessed 7.2 people. In reality they needed 2.3."
   }
  }
 },
 {
  "name": "podcast_video",
  "js": "../templates/podcast_video/template.js",
  "schema": {
   "name": "podcast_video",
   "label": "ویدیوی تمام‌صفحه پادکست وایرال (Viral Podcast Video)",
   "category": "پادکست و یوتیوب",
   "tags": [
    "podcast",
    "viral",
    "youtube",
    "video",
    "broll",
    "captions",
    "cinema"
   ],
   "aliases": [
    "youtube_podcast_video",
    "cinema_podcast"
   ],
   "fields": [
    {
     "key": "video_style",
     "label": "سبک کارگردانی ویدیو (Video Cut Style)",
     "type": "select",
     "options": [
      [
       "cinema-broll",
       "مستند تمام‌صفحه با زیرنویس زنده (Full-Bleed Documentary B-Roll)"
      ],
      [
       "stat-super",
       "نمای آمار شمارشی از صفر روی ویدیو (Viral Stat Super-Graphic)"
      ],
      [
       "split-cinema",
       "نمای دو دوربینه سینمایی (Dual-Cam Split Cinema)"
      ],
      [
       "quote-hook",
       "قلاب سینمایی و نقل‌قول وایرال (Viral Hook & Quote)"
      ]
     ]
    },
    {
     "key": "shot_text_mode",
     "label": "حالت نمایش متن روی تصاویر (Text Overlay Mode)",
     "type": "select",
     "options": [
      [
       "selective",
       "متن کوتاه انتخابی روی برخی تصاویر (Selective Per-Photo)"
      ],
      [
       "constant",
       "عنوان ثابت در کل اسلاید (Constant Slide Title)"
      ],
      [
       "clean",
       "فقط تصویر بدون متن (Pure Photography)"
      ]
     ]
    },
    {
     "key": "eyebrow",
     "label": "سرفصل / کد صحنه (Scene Tag)",
     "type": "text",
     "editable": true
    },
    {
     "key": "episode",
     "label": "شماره اپیزود / زمان (Episode / Timecode)",
     "type": "text",
     "editable": true
    },
    {
     "key": "title",
     "label": "تیتر سینمایی پایین‌صفحه (Lower-Third Headline)",
     "type": "text",
     "editable": true
    },
    {
     "key": "subtitle",
     "label": "جمله مکمل / نکته کلیدی (Key Takeaway Line)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "quote",
     "label": "نقل‌قول یا جمله طلایی (Highlight Quote)",
     "type": "textarea",
     "editable": true
    },
    {
     "key": "stat_value",
     "label": "عدد / آمار شمارشی از صفر (Count-Up Stat, e.g. 77% or 2.3x)",
     "type": "text",
     "editable": true
    },
    {
     "key": "stat_label",
     "label": "توضیح آمار (Stat Label)",
     "type": "text",
     "editable": true
    },
    {
     "key": "stat_sub",
     "label": "مقایسه فرعی آمار (Secondary Stat / vs. baseline)",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "شات ۱ تمام‌صفحه (Full-Screen Shot 1)",
     "type": "image",
     "editable": true
    },
    {
     "key": "shot_text1",
     "label": "متن کوتاه روی شات ۱ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "secondary_photo",
     "label": "شات ۲ تمام‌صفحه (Full-Screen Shot 2)",
     "type": "image"
    },
    {
     "key": "shot_text2",
     "label": "متن کوتاه روی شات ۲ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo3",
     "label": "شات ۳ تمام‌صفحه (Full-Screen Shot 3)",
     "type": "image"
    },
    {
     "key": "shot_text3",
     "label": "متن کوتاه روی شات ۳ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo4",
     "label": "شات ۴ تمام‌صفحه (Full-Screen Shot 4)",
     "type": "image"
    },
    {
     "key": "shot_text4",
     "label": "متن کوتاه روی شات ۴ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo5",
     "label": "شات ۵ تمام‌صفحه (اختیاری)",
     "type": "image"
    },
    {
     "key": "shot_text5",
     "label": "متن کوتاه روی شات ۵ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "photo6",
     "label": "شات ۶ تمام‌صفحه (اختیاری)",
     "type": "image"
    },
    {
     "key": "shot_text6",
     "label": "متن کوتاه روی شات ۶ (خالی = بدون متن)",
     "type": "text",
     "editable": true
    },
    {
     "key": "points",
     "label": "نکات گام‌به‌گام سکانس‌ها (Scene Beats — هر خط یک سکانس)",
     "type": "textarea"
    },
    {
     "key": "source",
     "label": "منبع / استناد پژوهشی (Source Credit)",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "video_style": "cinema-broll",
    "eyebrow": "00:00 COLD OPEN · THE FIVE-SECOND FREEZE",
    "episode": "EP 01",
    "title": "Why Quietly Saying *\"No\"* Freezes the Room",
    "subtitle": "Turning down a friend, coworker, or dinner invite with one calm sentence — and why those five seconds feel so heavy.",
    "stat_value": "77%",
    "stat_label": "Accepted an unwanted invite just to avoid the awkward pause",
    "image": "/assets/cafe-friends.jpg",
    "image_caption": "SHOT 01 · Turning down a friend or group invite at the table",
    "secondary_photo": "/assets/coworker-office-pause.jpg",
    "caption2": "SHOT 02 · A last-minute favor at work — holding a calm boundary",
    "photo3": "/assets/couple-dinner.jpg",
    "caption3": "SHOT 03 · Five quiet seconds where someone checks their phone",
    "photo4": "/assets/podcast-duo-table.jpg",
    "caption4": "SHOT 04 · Three hidden behavioral forces explain the tension",
    "source": "Journal of Personality and Social Psychology · 2023",
    "layout": "SCAM",
    "duration": 16,
    "say": "Think about the last time you turned someone down. A friend invites you out, or a coworker asks for a last-minute favor, and you just calmly say, I'm good, thanks. Why do the next five seconds feel so weirdly tense?"
   }
  },
  "css": "../templates/podcast_video/style.css"
 },
 {
  "name": "quote_highlight",
  "js": "../templates/quote_highlight/template.js",
  "schema": {
   "name": "quote_highlight",
   "label": "Quote with marker highlights",
   "aliases": [
    "marker_quote",
    "quote-highlight"
   ],
   "category": "text",
   "description": "A quote or document line on paper (or dark); marker-pen highlights sweep across the *starred* words exactly when the narrator says them.",
   "fields": [
    {
     "key": "quote",
     "label": "the quote; *stars* = highlighted words",
     "type": "textarea",
     "editable": true,
     "required": true,
     "max_len": 140
    },
    {
     "key": "highlights",
     "label": "extra words to highlight",
     "type": "list",
     "editable": true
    },
    {
     "key": "speaker",
     "label": "speaker",
     "type": "text",
     "editable": true
    },
    {
     "key": "role",
     "label": "role",
     "type": "text",
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true
    },
    {
     "key": "image",
     "label": "image",
     "type": "image",
     "editable": true
    },
    {
     "key": "paper",
     "label": "paper",
     "type": "boolean",
     "editable": true,
     "default": true
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "quote_highlight",
    "eyebrow": "Goffman's term",
    "quote": "“The definition of the *situation*”",
    "speaker": "Erving Goffman (1959)"
   }
  }
 },
 {
  "name": "zoom_to_detail",
  "js": "../templates/zoom_to_detail/template.js",
  "schema": {
   "name": "zoom_to_detail",
   "label": "Zoom to detail (photo/document callout)",
   "aliases": [
    "callout",
    "photo_callout",
    "zoom-to-detail"
   ],
   "category": "media",
   "description": "Full photo or document, then on the narration word the camera pushes into a detail; a hand-drawn circle (or box) draws around it, an arrow + label points at it, the rest darkens. focus: auto finds the subject in the picture; a typed focus that circles an empty area is moved to the subject or the ring is dropped (push-in only). Circles only on REAL evidence (PRINCIPLES #22): the image must be a real document / article / photo logged in img/LICENSES.md (not AI), the ring sits on the actual words or thing named, and the beat carries `source:`.",
   "fields": [
    {
     "key": "image",
     "label": "photo or document scan",
     "type": "image",
     "editable": true,
     "required": true
    },
    {
     "key": "focus",
     "label": "auto (find the subject in the picture) or {x, y} in % of the image",
     "type": "text",
     "editable": true,
     "default": "auto"
    },
    {
     "key": "focus_lock",
     "label": "keep the typed focus exactly (skip the subject check)",
     "type": "boolean",
     "default": false
    },
    {
     "key": "zoom",
     "label": "1–2.5",
     "type": "number",
     "editable": true,
     "default": 1.8,
     "min": 1,
     "max": 2.5
    },
    {
     "key": "radius",
     "label": "circle radius px",
     "type": "number",
     "editable": true,
     "default": 150,
     "min": 60,
     "max": 360
    },
    {
     "key": "ring_aspect",
     "label": "ring width ÷ height (≈3–4 hugs one line of text on a document; default circle 1.18, box 1.5)",
     "type": "number",
     "min": 0.5,
     "max": 6
    },
    {
     "key": "shape",
     "label": "circle | box",
     "type": "select",
     "editable": true,
     "options": [
      "circle",
      "box"
     ],
     "default": "circle"
    },
    {
     "key": "ring",
     "label": "draw the ring + arrow (false = plain push-in; required for any picture that is not a real, logged document/photo)",
     "type": "boolean",
     "default": true
    },
    {
     "key": "label",
     "label": "callout text next to the arrow",
     "type": "text",
     "editable": true,
     "max_len": 40
    },
    {
     "key": "label_side",
     "label": "label_side",
     "type": "select",
     "editable": true,
     "options": [
      "left",
      "right"
     ]
    },
    {
     "key": "at",
     "label": "narration word that triggers the zoom",
     "type": "text",
     "editable": true
    },
    {
     "key": "eyebrow",
     "label": "eyebrow",
     "type": "text",
     "editable": true
    },
    {
     "key": "caption",
     "label": "caption",
     "type": "textarea",
     "editable": true,
     "max_len": 90
    },
    {
     "key": "caption_at",
     "label": "caption_at",
     "type": "text",
     "editable": true
    },
    {
     "key": "source",
     "label": "source",
     "type": "text",
     "editable": true
    }
   ],
   "example": {
    "template": "zoom_to_detail",
    "image": "asch-line-cards.jpg",
    "focus": "auto",
    "zoom": 1.7,
    "label": "Which line *matches*?",
    "at": "cards"
   }
  }
 }
];
