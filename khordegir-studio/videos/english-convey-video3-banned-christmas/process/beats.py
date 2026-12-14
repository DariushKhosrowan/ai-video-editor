# -*- coding: utf-8 -*-
"""English Convey · Video #3 — «کریسمس ممنوع» — SOURCE OF THE NARRATION.

One entry per beat: (act, template, say, fields). `gen_video3.py` turns this into ../video.yaml (the deck the
studio, the live prompter and the recording studio read), ../script.md (the readable Persian script) and
../prompter/ (steps.json, prompter.txt, prompter.html, steps_data.lua).
Edit the narration HERE, then run:  python3 process/gen_video3.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "قلاب", "short": "قلاب", "image": "img/wm-holly-snow.jpg"},
    {"title": "جنگ پیوریتن‌ها با کریسمس", "short": "انگلستان", "image": "img/wm-puritans-between-two-fires.jpg"},
    {"title": "جریمهٔ پنج شیلینگی", "short": "ماساچوست", "image": "img/wm-puritans-going-to-church.jpg"},
    {"title": "درختی که برگشت", "short": "مسکو", "image": "img/wm-bezbozhnik-1931.jpg"},
    {"title": "نقشهٔ ممنوعیت امروز", "short": "امروز", "image": "assets/world-map-dark.jpg"},
    {"title": "مغزِ ممنوع", "short": "مغز", "image": "img/wm-vinyl-records.jpg"},
    {"title": "ده اصطلاح", "short": "تمرین", "image": "img/wm-vindication-father-christmas.jpg"},
]

# The ten English phrases (order of first appearance). Used by script.md, the recap and the description.
PHRASES = [
    {"en": "to backfire", "ipa": "/ˌbækˈfaɪər/", "fa": "نتیجهٔ برعکس دادن؛ نقشه‌ای که به ضرر خود آدم تمام می‌شود",
     "tip": "دو تکه: back + fire. تأکید روی fire: «بَک‌فایر».",
     "ex": "The ban backfired: people celebrated even more."},
    {"en": "to crack down on", "ipa": "/kræk daʊn ɒn/", "fa": "با شدت جلوی چیزی را گرفتن؛ سخت‌گیری ناگهانی",
     "tip": "crack با «اَ» کوتاه مثل cat؛ down با «او» کشیده: «کرَک داون آن».",
     "ex": "In 1647, Parliament cracked down on Christmas."},
    {"en": "to turn a blind eye (to)", "ipa": "/tɜːrn ə blaɪnd aɪ/", "fa": "عمداً خود را به ندیدن زدن",
     "tip": "blind را «بلایند» بگو، نه «بلیند». eye همان «آی» است.",
     "ex": "The mayor turned a blind eye to the parties."},
    {"en": "a slap on the wrist", "ipa": "/ə slæp ɒn ðə rɪst/", "fa": "تنبیهی آن‌قدر سبک که عملاً تنبیه نیست",
     "tip": "w در wrist خوانده نمی‌شود: «ریست».",
     "ex": "A five-shilling fine was a slap on the wrist for a famous general."},
    {"en": "behind closed doors", "ipa": "/bɪˈhaɪnd kloʊzd dɔːrz/", "fa": "پشت درهای بسته؛ پنهانی و دور از چشم دیگران",
     "tip": "closed را با z بگو: «کلوزد»، نه «کلوسد».",
     "ex": "Families kept Christmas behind closed doors."},
    {"en": "to put a damper on", "ipa": "/pʊt ə ˈdæmpər ɒn/", "fa": "شور و حال چیزی را خواباندن؛ مثل آب روی آتش",
     "tip": "damper با «اَ» کوتاه: «دَمپِر».",
     "ex": "The new rule put a damper on the holidays."},
    {"en": "to go underground", "ipa": "/ɡoʊ ˈʌndərɡraʊnd/", "fa": "مخفی شدن و پنهانی ادامه دادن",
     "tip": "تأکید روی اول کلمه: «آندِر»گراوند.",
     "ex": "When the tree was banned, the party went underground."},
    {"en": "to make a comeback", "ipa": "/meɪk ə ˈkʌmbæk/", "fa": "بعد از غیبت، با قدرت برگشتن",
     "tip": "comeback یک کلمه است، تأکید روی come: «کام‌بَک».",
     "ex": "In 1935, the tree made a comeback."},
    {"en": "forbidden fruit", "ipa": "/fərˈbɪdn fruːt/", "fa": "میوهٔ ممنوعه؛ چیزی که چون ممنوع است، خواستنی‌تر می‌شود",
     "tip": "تأکید روی bid: «فِر-بید-ن». fruit را «فروت» بگو، i خوانده نمی‌شود.",
     "ex": "For teenagers, a banned film is forbidden fruit."},
    {"en": "the more you push, the more they pull", "ipa": "/ðə mɔːr juː pʊʃ, ðə mɔːr ðeɪ pʊl/",
     "fa": "هر چه بیشتر فشار بیاوری، بیشتر مقاومت می‌کنند (یک جملهٔ رایج، نه idiom رسمی)",
     "tip": "push و pull هر دو با «اُ» کوتاه: «پُش»، «پُل». ساختار The more…, the more… را با هر فعلی بساز.",
     "ex": "The more you study, the more you remember."},
]

H = 1  # chapter numbers
B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


# =============================================================== 1 · HOOK (≈ 38 s) =============================
beat(1, "viral_podcast",
     "لندن، کریسمس ۱۶۴۷. شهردار با سربازهای کهنه‌کار آمده تا هالی و پیچک را از خیابان‌ها پایین بکشد.",
     photo="img/wm-holly-snow.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="لندن · کریسمس *۱۶۴۷*", text_position="upper-side",
     shot={"from": {"x": 58, "y": 40, "z": 2.0}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "پایین", "text": "ممنوع.", "size": 160, "color": "white", "hold": 0.6}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}, {"type": "paper-tear", "word": "پایین"}],
     source="The Conversation, M. Bennett, 13 Nov 2020 (London 1647: holly and ivy pulled down, veteran regiments)")
beat(1, "kinetic_words",
     "کریسمس رسماً جرم است. نه جشن، نه کلیسا، نه حتی یک شاخهٔ سبز روی در.",
     text="کریسمس = *جرم* / حتی یک *شاخهٔ سبز*", image="img/wm-holly-snow.jpg", cine_transition="punch",
     source="Ordinance of June 1647 (British History Online); Historia Magazine, 23 Dec 2021")
beat(1, "viral_podcast",
     "در کانتربری، جارچی شهر اعلام کرده: روز کریسمس بازار برقرار است و مغازه‌ها باید باز بمانند.",
     photo="img/wm-canterbury-westgate.jpg", visual_look="noir-doc", motion="pan-left", font_style="viral-sans",
     text="مغازه‌ها؟ *باید باز باشند*.", text_position="lower",
     sfx=[{"type": "bell-notify", "word": "جارچی"}],
     source="University of Portsmouth, F. McCall, 13 Dec 2023 (Canterbury, 22 Dec 1647)")
beat(1, "viral_podcast",
     "مردم جنس مغازه‌ها را وسط خیابان ریختند، شهردار را زمین زدند، و بعد… یک توپ فوتبال آوردند.",
     photo="img/wm-mob-football.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="و بعد… *فوتبال*", text_position="upper-side",
     cine_slam=[{"word": "فوتبال", "text": "فوتبال!", "size": 170, "hold": 0.5}],
     sfx=[{"type": "vine-boom", "word": "فوتبال"}],
     source="University of Portsmouth (McCall 2023); The Conversation (Bennett 2020)")
beat(1, "kinetic_words",
     "و آن ممنوعیت… It backfired. (pause)",
     text="It *backfired*.", size=150, image="img/wm-mob-football.jpg", cine_transition="cut",
     retention="silence", sfx=[{"type": "vinyl-stop", "word": "backfired"}])
beat(1, "question_hook",
     "چرا جشنی که ممنوع می‌شود، قوی‌تر برمی‌گردد؟ تا آخر ویدیو، یک آزمایش ساده از ۱۹۶۶ جوابش را نشانت می‌دهد.",
     question="چرا ممنوعیت، جشن را *قوی‌تر* می‌کند؟", cta="تا آخر ببین ↓", guess_seconds=0,
     image="img/wm-christmas-tree-square.jpg", retention="payoff-promise",
     cine_tease="تا آخر ویدیو")
# ---- after the hook: roadmap + you-moment
beat(1, "chapter_overview",
     "بعد از این قلاب: انگلستان، ماساچوست، مسکو، نقشهٔ امروز، و مغز خودت. و در راه، ده اصطلاح انگلیسی.",
     mode="overview", title="نقشهٔ *راه*", eyebrow="کریسمسِ ممنوع",
     reveal_words=["قلاب", "انگلستان", "ماساچوست", "مسکو", "امروز", "مغز", "اصطلاح"])
beat(1, "viral_podcast",
     "تو هم این حس را می‌شناسی. همین که کسی بگوید «نکن»، یک صدایی درونت می‌گوید: «حالا حتماً باید انجامش بدهم.»",
     photo="img/wm-christmas-tree-square.jpg", visual_look="warm-essay", motion="drift-up", font_style="editorial-essay",
     text="«نکن» ← «حالا *حتماً*»", text_position="lower", retention="you-moment",
     cine_slam=[{"word": "حتماً", "text": "حالا حتماً.", "size": 140, "hold": 0.6}])

# =============================================================== 2 · ENGLAND ====================================
beat(2, "chapter_title",
     "انگلستان، دههٔ ۱۶۴۰. کشوری وسط جنگ داخلی، با پارلمانی که افتاده دست پیوریتن‌ها.",
     number=2, total=7, title="جنگ پیوریتن‌ها با *کریسمس*", kicker="انگلستان · ۱۶۴۷",
     subtitle="وقتی جشن گرفتن جرم شد", image="img/wm-puritans-between-two-fires.jpg")
beat(2, "parallax_photo",
     "آن‌ها پروتستان‌های خیلی سخت‌گیری بودند و می‌گفتند کریسمس در کتاب مقدس نیامده و فقط بوی مستی و ولخرجی می‌دهد.",
     image="img/wm-puritans-between-two-fires.jpg", focus={"x": 45, "y": 45}, move="push",
     eyebrow="پیوریتن‌ها", title="«کریسمس در *کتاب مقدس* نیامده»",
     subtitle="نقاشی: «میان دو آتش»، فرانسیس دیویس میلت (عمومی)",
     source="Historia Magazine (S. Orme, 23 Dec 2021); History@Portsmouth (F. McCall, 2023)")
beat(2, "timeline_track",
     "اسکاتلند در ۱۶۴۰ جشن یول را لغو کرد. انگلستان در ۱۶۴۵ مراسم کلیسا را برداشت. و ژوئن ۱۶۴۷ قانون کامل آمد: کریسمس، عید پاک، پنطیکاست، همه ممنوع.",
     eyebrow="بیست سال بی‌کریسمس", title="از *اسکاتلند* تا لندن", current=3,
     events=[{"date": "1640", "title": "اسکاتلند", "text": "قانون Yule Vacance", "at": "اسکاتلند"},
             {"date": "1645", "title": "کلیسا", "text": "مراسم ویژه حذف شد", "at": "کلیسا"},
             {"date": "1647", "title": "ممنوعیت کامل", "text": "کریسمس، عید پاک، پنطیکاست", "at": "ژوئن"}],
     source="Christmas in Scotland (Wikipedia); Historia Magazine 2021; British History Online, ordinance June 1647")
beat(2, "stat_counter",
     "و یک جزئیات عجیب: در اسکاتلند، کریسمس تا سال ۱۹۵۸ تعطیل رسمی نبود. یعنی سیصد و هجده سال بعد از آن قانون.",
     value="318", label="سال طول کشید تا کریسمس در اسکاتلند تعطیل رسمی شود (۱۶۴۰ ← ۱۹۵۸)", eyebrow="باورت می‌شود؟",
     context="ممنوعیت قانونی تا ۱۷۱۲ ماند؛ اما تعطیلی رسمی تا ۱۹۵۸ نیامد.",
     count_at="هجده", color="accent", image="img/wm-holly-snow.jpg",
     source="Historia Magazine 2021; Wikipedia, Christmas in Scotland")
beat(2, "true_false",
     "درست یا غلط؟ الیور کرامول کریسمس را ممنوع کرد. سه، دو، یک… غلط! وقتی قانون ۱۶۴۷ تصویب شد، کرامول اصلاً در پارلمان نبود.",
     statement="الیور کرامول کریسمس را *ممنوع* کرد", verdict="false", verdict_at="غلط!", guess_seconds=3,
     explanation="هنگام تصویب قانون ۱۶۴۷ *در پارلمان نبود*؛ و بعدها هم لغوش نکرد.",
     image="img/wm-cromwell-cooper.jpg", retention="re-hook",
     source="Historia Magazine, S. Orme (Cromwell Museum), 23 Dec 2021")
beat(2, "define_term",
     "اولین اصطلاح: to crack down on. یعنی با شدت و سخت‌گیری جلوی چیزی را گرفتن. پارلمان انگلستان cracked down on Christmas.",
     term="to crack down on", phonetic="/kræk daʊn ɒn/", pos="phrasal verb",
     definition="با *شدت* جلوی چیزی را گرفتن؛ سخت‌گیری ناگهانی", example="In 1647, Parliament cracked down on Christmas.",
     eyebrow="اصطلاح ۱ از ۱۰", highlight_at="شدت", image="assets/vintage-manuscript-desk.jpg", cine_transition="flash")
beat(2, "kinetic_words",
     "تلفظش: کرَک داون آن. crack با «اَ» کوتاه، مثل cat. یعنی برخورد ضربتی.",
     text="crack · مثل *cat* / کرَک داون آن", size=110, image="assets/vintage-manuscript-desk.jpg", style="replace")
beat(2, "viral_podcast",
     "اما قانون یک مشکل داشت: مردم. طبق یک روایت قدیمی، سربازها با شمشیر به صندوقی پر از پای کریسمس حمله کردند و فریاد زدند: «خرافهٔ هیولایی!»",
     photo="img/wm-mince-pies.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="شمشیر علیه *پای کریسمس*", text_position="lower",
     cine_slam=[{"word": "هیولایی", "text": "«خرافهٔ هیولایی!»", "size": 120, "hold": 0.6}],
     source="History@Portsmouth, F. McCall (13 Dec 2023), citing Bodleian MS J. Walker C5")
beat(2, "map_pin",
     "اما در شهر نورویچ، شهردار با اینکه قانون را می‌دانست، جشن‌های غیرقانونی مردم را دید و واکنشی نشان نداد.",
     place="نورویچ", region="انگلستان", lat=52.63, lon=1.30, zoom=3,
     fact="شهردار جشن‌های غیرقانونی کریسمس را *نادیده گرفت* (۱۶۴۷).", pin_at="نورویچ",
     image="img/wm-canterbury-westgate.jpg", eyebrow="۱۶۴۷",
     source="The Conversation, M. Bennett (13 Nov 2020)")
beat(2, "define_term",
     "به این رفتار می‌گویند to turn a blind eye. یعنی عمداً خودت را به ندیدن بزنی و چشم‌پوشی کنی. کلمهٔ بلایند یعنی کور.",
     term="to turn a blind eye", phonetic="/tɜːrn ə blaɪnd aɪ/", pos="idiom",
     definition="*عمداً* خود را به ندیدن زدن", example="The mayor turned a blind eye to the parties.",
     eyebrow="اصطلاح ۲ از ۱۰", highlight_at="عمداً", image="img/wm-canterbury-westgate.jpg")
beat(2, "viral_podcast",
     "تلفظش: تِرن اِ بلایند آی. حالا یک سؤال: حتی ژنرالِ معروف خودِ پارلمان هم جریمه شد. حدس می‌زنی چقدر؟",
     photo="img/wm-puritans-between-two-fires.jpg", visual_look="noir-doc", motion="zoom-out", font_style="documentary-clean",
     text="blind = *بلایند*", text_position="upper-side", retention="open-loop", cine_tease="حدس می‌زنی چقدر؟")
beat(2, "stat_counter",
     "سر توماس فرفکس، ژنرال معروف پارلمان، در ۱۶۵۵ به خاطر اجرای نمایش کریسمس در خانه‌اش جریمه شد. مبلغش؟ فقط پنج شیلینگ.",
     value="5", label="شیلینگ: جریمهٔ سر توماس فرفکس، کریسمس ۱۶۵۵", eyebrow="جواب",
     context="برای اجازهٔ اجرای نمایش در خانه‌اش در یورکشایر، در ایام کریسمس.", count_at="پنج", color="danger",
     image="img/wm-puritans-between-two-fires.jpg", source="History@Portsmouth (McCall 2023), North Yorkshire R.O. QSM 2/10")
beat(2, "define_term",
     "برای ژنرال معروف پارلمان، این فقط a slap on the wrist بود؛ یعنی تنبیهی سبک و نمادین. در wrist حرف w خوانده نمی‌شود: ریست.",
     term="a slap on the wrist", phonetic="/ə slæp ɒn ðə rɪst/", pos="idiom",
     definition="تنبیهی آن‌قدر *سبک* که عملاً تنبیه نیست", example="Five shillings was a slap on the wrist for a famous general.",
     eyebrow="اصطلاح ۳ از ۱۰", highlight_at="سبک", image="assets/vintage-manuscript-desk.jpg")
beat(2, "viral_podcast",
     "تا ۱۶۵۶ حتی نماینده‌های پارلمان شاکی بودند: صدای جشن‌های کریسمسِ همسایه‌ها نمی‌گذاشت شب‌ها بخوابند. خواب نداشتند!",
     photo="img/wm-puritans-between-two-fires.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="نماینده‌ها *بی‌خواب* شدند", text_position="lower",
     cine_slam=[{"word": "خواب", "text": "بی‌خوابی!", "size": 130, "hold": 0.5}],
     source="Historia Magazine, S. Orme (23 Dec 2021)")
beat(2, "define_term",
     "مردم جشن‌هایشان را بردند پشت درهای بسته یا behind closed doors. کلمهٔ closed را با صدای «ز» در آخر تلفظ کن.",
     term="behind closed doors", phonetic="/bɪˈhaɪnd kloʊzd dɔːrz/", pos="idiom",
     definition="پشت درهای بسته؛ *پنهانی* و دور از چشم دیگران", example="Families kept Christmas behind closed doors.",
     eyebrow="اصطلاح ۴ از ۱۰", highlight_at="پشت", image="img/wm-holly-snow.jpg", paper="dark")
beat(2, "viral_podcast",
     "یادت هست کانتربری؟ بعد از آن فوتبال، آشوب به کل منطقهٔ کنت رسید، و یک سال بعد به جنگ داخلی دوم گره خورد.",
     photo="img/wm-canterbury-westgate.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="از یک توپ فوتبال تا *جنگ داخلی دوم*", text_position="upper-side", retention="callback",
     cine_slam=[{"word": "دوم", "text": "جنگ داخلی دوم", "size": 120, "hold": 0.6}],
     source="The Conversation, M. Bennett (13 Nov 2020)")
beat(2, "define_term",
     "این یعنی to backfire: یعنی نقشه‌ات دقیقاً نتیجهٔ برعکس بدهد و به ضرر خودت تمام شود. تلفظ: بَک‌فایر.",
     term="to backfire", phonetic="/ˌbækˈfaɪər/", pos="verb",
     definition="نتیجهٔ *برعکس* دادن؛ نقشه‌ای که به ضرر خود آدم تمام می‌شود",
     example="The ban backfired: people celebrated even more.", eyebrow="اصطلاح ۵ از ۱۰", highlight_at="برعکس",
     image="img/wm-mob-football.jpg", cine_transition="flash")
beat(2, "stat_counter",
     "در نهایت با بازگشت پادشاهی در سال ۱۶۶۰، کریسمس هم برگشت. کل آن ممنوعیت سخت‌گیرانه فقط سیزده سال دوام آورد.",
     value="13", label="سال دوام ممنوعیت در انگلستان (۱۶۴۷ تا ۱۶۶۰)", eyebrow="نتیجه", count_at="سیزده",
     color="good", image="img/wm-puritans-between-two-fires.jpg", source="Historia Magazine 2021")
beat(2, "but_wait",
     "اما صبر کن. پیوریتن‌ها فقط در انگلستان نبودند. آن‌طرف اقیانوس، یک مستعمره قانون خودش را نوشت، با قیمتی دقیق.",
     sub="آن‌طرف اقیانوس، *با قیمتی دقیق*", at="صبر", image="img/wm-new-england-snow.jpg", retention="open-loop")

# =============================================================== 3 · MASSACHUSETTS ==============================
beat(3, "chapter_title",
     "مستعمرهٔ خلیج ماساچوست، یازدهم مهِ ۱۶۵۹. قانونی با اسمی بی‌پرده: «مجازات نگه‌داشتن کریسمس».",
     number=3, total=7, title="جریمهٔ *پنج شیلینگی*", kicker="ماساچوست · ۱۶۵۹",
     subtitle="Penalty for Keeping Christmas", image="img/wm-puritans-going-to-church.jpg")
beat(3, "annotate_text",
     "هر کس کریسمس را با کار نکردن، با ضیافت، یا هر شکل دیگری نگه می‌داشت، برای هر بار باید پنج شیلینگ می‌پرداخت.",
     eyebrow="متن قانون، ۱۶۵۹", paper="light",
     text="observing any such day as Christmas… by forbearing of labor, feasting, or any other way… shall pay for every such offence five shillings",
     marks=[{"phrase": "forbearing of labor", "kind": "underline", "at": "کار"},
            {"phrase": "feasting", "kind": "circle", "at": "ضیافت"},
            {"phrase": "five shillings", "kind": "highlight", "at": "پنج"}],
     source="Mass.gov, Trial Court Law Libraries (16 Dec 2014)")
beat(3, "stat_counter",
     "همان پنج شیلینگِ فرفکس! کتابخانه‌های حقوقی دادگاه ماساچوست ارزشش را حدود چهل و هشت دلار تخمین زده‌اند.",
     value="48", prefix="$", label="ارزش تقریبی جریمه به پول امروز (برآورد ۲۰۱۴)", eyebrow="پنج شیلینگ",
     count_at="هشت", color="accent", image="img/wm-puritans-going-to-church.jpg",
     source="Mass.gov, Trial Court Law Libraries (16 Dec 2014)")
beat(3, "map_pin",
     "این قانون بیست‌ودو سال ماند. در ۱۶۸۱، زیر فشار لندن، لغو شد.",
     place="بوستون", region="مستعمرهٔ خلیج ماساچوست", lat=42.36, lon=-71.06, zoom=2.6,
     fact="قانون ۱۶۵۹ در *۱۶۸۱* زیر فشار لندن لغو شد.", pin_at="لندن", eyebrow="۱۶۵۹ تا ۱۶۸۱",
     image="img/wm-puritans-going-to-church.jpg", source="Mass Moments; Mass.gov (2014)")
beat(3, "viral_podcast",
     "حالا بپر به همین ماه: دسامبر ۲۰۲۶. باز هم ماساچوست.",
     photo="img/wm-new-england-snow.jpg", visual_look="pure-cinema", motion="pan-left", font_style="cinema-impact",
     text="دسامبر *۲۰۲۶*", text_position="center", cine_transition="push",
     sfx=[{"type": "whoosh-whip", "t": 0}])
beat(3, "viral_podcast",
     "یک مدرسهٔ ابتدایی در هاریچ، کیپ‌کاد، به معلم‌ها گفته کلاس‌ها «بدون تعطیلات» باشند: نه درخت، نه بابانوئل، نه منورا.",
     photo="assets/university-lecture-seats.jpg", visual_look="noir-doc", motion="zoom-in", font_style="viral-sans",
     text="کلاسِ *بدون تعطیلات*", text_position="lower",
     source="KVAL/TNND (10 Dec 2026); BuzzyTimes (9 Dec 2026). District says the policy dates from 2013.")
beat(3, "define_term",
     "برای والدین، این قانونِ مدرسه put a damper on the holidays بود؛ یعنی شور و حال جشن را خواباند. تلفظ: دَمپِر.",
     term="to put a damper on", phonetic="/pʊt ə ˈdæmpər ɒn/", pos="idiom",
     definition="شور و حال چیزی را *خواباندن*؛ مثل آب روی آتش", example="The new rule put a damper on the holidays.",
     eyebrow="اصطلاح ۶ از ۱۰", highlight_at="خواباند", image="img/wm-new-england-snow.jpg")
beat(3, "kinetic_words",
     "واکنش والدین چه بود؟ بیرون جلسهٔ مدرسه جمع شدند و سرودهای کریسمس خواندند تا اعتراض کنند.",
     text="اعتراض با / *سرود کریسمس*", image="img/wm-new-england-snow.jpg", retention="callback",
     sfx=[{"type": "sparkle-magic", "word": "سرود"}], source="KVAL/TNND (10 Dec 2026)")
beat(3, "viral_podcast",
     "ببین چطور بعد از قرن‌ها، واکنش مردم به ممنوعیت تغییر نکرده. اما حالا نوبت یک نبرد بزرگ علیه یک درخت است.",
     photo="img/wm-bezbozhnik-1931.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="یک ابرقدرت، علیه *یک درخت*", text_position="upper-side", retention="open-loop",
     cine_tease="علیه یک درخت")

# =============================================================== 4 · USSR =======================================
beat(4, "chapter_title",
     "در اتحاد جماهیر شوروی، دولت می‌خواست هر ردپایی از دین را از زندگی مردم پاک کند.",
     number=4, total=7, title="درختی که *برگشت*", kicker="شوروی · ۱۹۲۹ تا ۱۹۳۵",
     subtitle="بِزبوژنیک («بی‌خدا»)، شمارهٔ ۲۲، ۱۹۳۱", image="img/wm-bezbozhnik-1931.jpg",
     cine_subscribe={"word": "شوروی", "text": "SUBSCRIBE"})
beat(4, "parallax_photo",
     "از نیمهٔ دههٔ ۱۹۲۰ کارزار ضدمذهبی شروع شد. درخت کریسمس و «پدربزرگ سرما» یادگارهای بورژوایی اعلام شدند.",
     image="img/wm-radakov-christmas-1929.jpg", move="pull", eyebrow="کاریکاتور کریسمس، رداکوف، ۱۹۲۹",
     title="«یادگار *بورژوایی*»", text_position="lower",
     source="TASS (8 Dec 2026); TIME, Santa Claus in Soviet history")
beat(4, "timeline_track",
     "در سال ۱۹۲۹ کریسمس روز کاری شد. در ۱۹۳۰ تعطیلات مذهبی حذف شدند. اما در سال ۱۹۳۵ ناگهان همه چیز تغییر کرد.",
     eyebrow="شش سال بی‌درخت", title="از *ممنوعیت* تا بازگشت", current=3,
     events=[{"date": "1929", "title": "روز کاری", "text": "کریسمس دیگر تعطیل نیست", "at": "۱۹۲۹"},
             {"date": "1930", "title": "هفتهٔ شش‌روزه", "text": "تعطیلات مذهبی حذف شد", "at": "۱۹۳۰"},
             {"date": "1935", "title": "؟", "text": "…", "at": "۱۹۳۵"}],
     source="TASS (8 Dec 2026, Sovnarkom 24 Sep 1929); Library of Congress In Custodia Legis (15 Jan 2016)")
beat(4, "viral_podcast",
     "در بعضی روزها که قبلاً عید مذهبی بود، فعال‌های حزبی را به خانه‌ها می‌فرستادند تا مطمئن شوند کسی جشن نمی‌گیرد.",
     photo="img/wm-bezbozhnik-1931.jpg", visual_look="noir-doc", motion="push-drift", font_style="documentary-clean",
     text="بازرسی *در خانه‌ها*", text_position="lower",
     cine_slam=[{"word": "خانه‌ها", "text": "بازرسی.", "size": 140, "hold": 0.5}],
     source="Library of Congress, In Custodia Legis, P. Roudik (15 Jan 2016)")
beat(4, "define_term",
     "وقتی مأمور به در خانه سر می‌زند، هر جشنی که بماند باید go underground کند: مخفی شود. تلفظ: آندِرگراوند، تأکید روی «آن».",
     term="to go underground", phonetic="/ɡoʊ ˈʌndərɡraʊnd/", pos="phrasal verb",
     definition="*مخفی* شدن و پنهانی ادامه دادن", example="When the tree was banned, the party went underground.",
     eyebrow="اصطلاح ۷ از ۱۰", highlight_at="مخفی", image="img/wm-bezbozhnik-1931.jpg", paper="dark")
beat(4, "name_tag",
     "و بعد، بیست‌وهشتم دسامبر ۱۹۳۵. پاول پوستیشف، از رهبران حزب در اوکراین، نامه‌ای کوتاه در روزنامهٔ پراودا چاپ کرد.",
     name="پاول پوستیشف", role="از رهبران حزب کمونیست در اوکراین", badge="۲۸ دسامبر ۱۹۳۵",
     image="img/wm-postyshev-1935.jpg", at="پوستیشف", cine_transition="ink",
     source="Library of Congress (2016); TASS (2026)")
beat(4, "quote_cinematic",
     "تیترش این بود: «بیایید برای بچه‌ها جشن سال نو زیر درخت کاج برپا کنیم!» فقط هشت جمله، در صفحهٔ سوم.",
     quote="بیایید برای بچه‌ها *جشن سال نو* زیر درخت کاج برپا کنیم!", author="پاول پوستیشف",
     role="پراودا · صفحهٔ ۳", year="1935", image="img/wm-postyshev-1935.jpg",
     source="Library of Congress, In Custodia Legis (15 Jan 2016): 'Let's Organize a New Year's Party Under a Fir Tree for Our Children'")
beat(4, "kinetic_words",
     "درخت‌ها برگشتند، اما با یک تفاوت: دیگر درختِ کریسمس نبودند، بلکه به آن‌ها «درخت سال نو» می‌گفتند.",
     text="~درخت کریسمس~ / *درخت سال نو*", image="img/wm-christmas-tree-square.jpg", style="replace",
     cine_transition="flash")
beat(4, "define_term",
     "درخت made a comeback: یعنی بعد از سال‌ها غیبت، با قدرت برگشت. comeback یک کلمه است: کام‌بَک.",
     term="to make a comeback", phonetic="/meɪk ə ˈkʌmbæk/", pos="idiom",
     definition="بعد از غیبت، *با قدرت* برگشتن", example="In 1935, the tree made a comeback.",
     eyebrow="اصطلاح ۸ از ۱۰", highlight_at="قدرت", image="img/wm-christmas-tree-square.jpg")
beat(4, "versus_split",
     "ممنوعیت ۱۹۲۹ در برابر درخت ۱۹۳۵. و برنده؟ همان درخت.",
     a_title="۱۹۲۹: ممنوع", a_sub="کریسمس، روز کاری", b_title="۱۹۳۵: درخت سال نو", b_sub="در مدرسه‌ها و باشگاه‌های کودکان",
     a_image="img/wm-bezbozhnik-1931.jpg", b_image="img/wm-christmas-tree-square.jpg", winner="b", winner_at="برنده",
     winner_label="برگشت", source="Library of Congress (2016)")
beat(4, "viral_podcast",
     "برای همین در روسیه و آسیای مرکزی، شب بزرگ زمستان سال نو است، نه کریسمس. فکر می‌کنی این‌ها مال گذشته است؟ همین ماه، یک جزیره جشن عمومی کریسمس را ممنوع کرد.",
     photo="img/wm-christmas-tree-square.jpg", visual_look="warm-essay", motion="drift-up", font_style="editorial-essay",
     text="شب بزرگ زمستان = *سال نو*", text_position="lower", retention="open-loop",
     source="Library of Congress (2016); Terrible Maps (8 Dec 2026)")

# =============================================================== 5 · TODAY ======================================
beat(5, "chapter_title",
     "خب، امروز چه؟ و یک معما: در یک کشور، یک «ممنوعیت» کریسمس فقط یک روز در خبرها دوام آورد. حدس می‌زنی کجا؟",
     number=5, total=7, title="نقشهٔ ممنوعیت *امروز*", kicker="۲۰۲۶", image="assets/world-map-dark.jpg")
beat(5, "true_false",
     "درست یا غلط؟ کریسمس در سومالی از سال ۲۰۰۹ ممنوع بوده است. سه، دو، یک... پاسخ غلط است.",
     statement="سومالی از ۲۰۰۹ کریسمس را *ممنوع* کرده", verdict="false", verdict_at="غلط", guess_seconds=3,
     explanation="۲۳ دسامبر ۲۰۱۵ اعلام شد؛ فردایش خود وزیر گفت ممنوعیتی *در کار نیست*.",
     image="assets/world-map-dark.jpg", source="VOA (Dec 2015); Terrible Maps (8 Dec 2026)")
beat(5, "kinetic_words",
     "در ۲۰۱۵ یک مقام وزارت امور دینی ممنوعیت را اعلام کرد؛ فردایش خود وزیر گفت چنین ممنوعیتی وجود ندارد. ممنوعیتی که فقط یک روز در خبرها دوام آورد.",
     text="ممنوعیتی که فقط / *یک روز* دوام آورد", image="assets/world-map-dark.jpg",
     source="VOA, 'Somali Minister: No Ban on Christmas, New Year's Parties' (Dec 2015)")
beat(5, "map_pin",
     "برونئی: از ۲۰۱۴ جشن عمومی کریسمس ممنوع است، و مسلمانی که در مراسم دینی دیگری شرکت کند ممکن است تا پنج سال زندان شود.",
     place="برونئی", region="جنوب شرق آسیا", lat=4.9, lon=114.9, zoom=3,
     fact="جشن *عمومی* ممنوع (از ۲۰۱۴) · تا ۵ سال زندان برای مسلمانان شرکت‌کننده", pin_at="برونئی",
     image="img/wm-brunei-mosque.jpg", eyebrow="قانون مجازات شرعی ۲۰۱۳",
     source="Syariah Penal Code Order 2013 (ICJ copy); Terrible Maps (8 Dec 2026)")
beat(5, "true_false",
     "درست یا غلط؟ در همین برونئی، بیست‌وپنجم دسامبر تعطیل رسمی است. درست! مسیحی‌ها در کلیسا و خانه جشن می‌گیرند، behind closed doors.",
     statement="در برونئی، ۲۵ دسامبر *تعطیل رسمی* است", verdict="true", verdict_at="درست!", guess_seconds=3,
     explanation="مسیحیان (حدود ۹٪) در *کلیسا و خانه* جشن می‌گیرند.",
     image="img/wm-brunei-mosque.jpg", source="Terrible Maps (8 Dec 2026); Kurashi-techo (8 Dec 2026)")
beat(5, "map_pin",
     "کرهٔ شمالی قانون نوشته‌ای علیه کریسمس ندارد؛ آزادی دینی عملاً وجود ندارد. و شب کریسمس؟ سالروز تولد کیم جونگ سوک، مادربزرگ رهبر فعلی است.",
     place="پیونگ‌یانگ", region="کرهٔ شمالی", lat=39.03, lon=125.75, zoom=3,
     fact="۲۴ دسامبر: سالروز تولد *کیم جونگ سوک* (۱۹۱۷)", pin_at="شمالی", eyebrow="ممنوعیت نانوشته",
     source="Yonhap (24 Dec 2022); Wikipedia, Kim Jong-suk")
beat(5, "split_screen",
     "چین ممنوعیت سراسری ندارد، اما کمپین‌های محلی دارد. در ۲۰۱۸ شهر لانگ‌فانگ دستور داد بابانوئل‌ها از خیابان جمع شوند. همان موقع، مراکز خرید شانگهای غرق چراغ بودند.",
     title="چین: دو تصویر هم‌زمان",
     panels=[{"image": "assets/archive-newspaper.jpg", "label": "لانگ‌فانگ ۲۰۱۸", "sub": "جمع‌آوری تزئینات", "at": "لانگ‌فانگ"},
             {"image": "img/wm-christmas-tree-square.jpg", "label": "مراکز خرید شانگهای", "sub": "غرق چراغ", "at": "شانگهای"}],
     focus=2, source="Guardian (24 Dec 2018); Langfang notice of 15 Dec 2018 (Wikisource); RFA (20 Dec 2017)")
beat(5, "define_term",
     "رسانه‌ها نوشتند China cracks down on Christmas. همان اصطلاح اول. هر سال، مدرسه‌هایی هم هستند که شاگردها را به «نه به جشن‌های خارجی» تشویق می‌کنند.",
     term="to crack down on", phonetic="/kræk daʊn ɒn/", pos="مرور",
     definition="سخت‌گیری *ناگهانی*؛ این بار در تیتر خبر", example="China cracks down on Christmas celebrations. (The Guardian, 2018)",
     eyebrow="یادت هست؟", highlight_at="همان", paper="dark", image="assets/archive-newspaper.jpg",
     source="Guardian (24 Dec 2018); RFI (25 Dec 2025)")
beat(5, "map_pin",
     "تاجیکستان: در ۲۰۱۵ و دوباره ۲۰۱۷، وزارت آموزش درخت، آتش‌بازی، شام جشن و هدیه را در مدرسه‌ها و دانشگاه‌ها ممنوع کرد. کدام درخت؟ همان درخت سال نوی شوروی.",
     place="دوشنبه", region="تاجیکستان", lat=38.56, lon=68.79, zoom=3,
     fact="ممنوعیت فقط در *مدرسه‌ها و دانشگاه‌ها* (۲۰۱۵، ۲۰۱۷)", pin_at="تاجیکستان", retention="callback",
     source="Asia-Plus (24 Dec 2015); Terrible Maps (8 Dec 2026)")
beat(5, "viral_podcast",
     "عربستان: سال‌ها وسایل کریسمس در اتاق‌های پشتی مغازه‌ها فروخته می‌شد. از حدود ۲۰۲۰، درخت‌ها آشکارا در مراکز خرید ریاض فروخته می‌شوند.",
     photo="img/wm-christmas-tree-square.jpg", visual_look="warm-essay", motion="zoom-out", font_style="viral-sans",
     text="از اتاق پشتی تا *ویترین*", text_position="lower",
     source="Guardian (24 Dec 2022); Times of India (25 Dec 2025)")
beat(5, "map_pin",
     "و تازه‌ترین خبر: هفتم دسامبر ۲۰۲۶، شورای جزیرهٔ فولیدهو در مالدیو اعلام کرد هیچ جشن کریسمسی در اماکن عمومی اجازه ندارد.",
     place="فولیدهو", region="مالدیو", lat=3.68, lon=73.42, zoom=3.4,
     fact="۷ دسامبر ۲۰۲۶: هیچ جشن کریسمس در *اماکن عمومی*", pin_at="فولیدهو", eyebrow="خبر این ماه",
     source="Byline.mv (7 Dec 2026); Edition.mv (7 Dec 2026)")
beat(5, "viral_podcast",
     "در کشور خودمان، هموطنان ارمنی و آشوری در کلیساهایشان جشن می‌گیرند. ارمنی‌ها میلاد مسیح را ششم ژانویه برگزار می‌کنند.",
     photo="img/wm-vank-cathedral.jpg", visual_look="warm-essay", motion="drift-up", font_style="editorial-essay",
     text="میلاد مسیح نزد ارامنه: *۶ ژانویه*", text_position="lower",
     source="Hamshahri Online (27 Dec 2024); IFP News (27 Dec 2025)")
beat(5, "viral_podcast",
     "هر سال دی‌ماه، خیابان میرزای شیرازی تهران، نزدیک کلیسای سرکیس مقدس، پر از کاج و بابانوئل می‌شود؛ همشهری آنلاین اسمش را گذاشته «بازار کریسمس».",
     photo="img/wm-tehran-christmas-shop.jpg", visual_look="vibrant-hook", motion="pan-right", font_style="viral-sans",
     text="تهران · خیابان *میرزای شیرازی*", text_position="upper-side",
     source="Hamshahri Online (27 Dec 2024); IFP News (27 Dec 2025); photo Tasnim (CC BY 4.0)")
beat(5, "chapter_progress",
     "تا اینجا: ۱۶۴۷، ۱۶۵۹، ۱۹۲۹، و ۲۰۲۶. چهار ممنوعیت، یک الگو.",
     current=5, progress=62, title="چهار ممنوعیت، *یک الگو*", label="فصل ۵ از ۷", image="assets/world-map-dark.jpg")
beat(5, "question_hook",
     "چرا وقتی چیزی را منع می‌کنیم، ولع مردم برایش بیشتر می‌شود؟ جوابش در یک آزمایش است.",
     question="چرا ممنوعیت، همان چیز را *پررنگ‌تر* می‌کند؟", cta="جواب در فصل بعد", guess_seconds=0,
     image="img/wm-vinyl-records.jpg", retention="open-loop")

# =============================================================== 6 · PSYCHOLOGY =================================
beat(6, "chapter_title",
     "برویم به ۱۹۶۶، دانشگاه دوک، سراغ ریشهٔ این لجبازی مغز.",
     number=6, total=7, title="مغزِ *ممنوع*", kicker="روان‌شناسی · ۱۹۶۶", image="img/wm-vinyl-records.jpg")
beat(6, "name_tag",
     "یک روان‌شناس به اسم جک بِرِم نظریهٔ جالبی داشت: وقتی آزادی‌ات تهدید شود، مغزت فوراً گارد می‌گیرد تا آن را پس بگیرد.",
     name="جک بِرِم", role="روان‌شناس اجتماعی · دانشگاه دوک", badge="۱۹۶۶", image="assets/psychology-lab.jpg",
     at="بِرِم", source="APA Dictionary of Psychology, 'reactance theory'")
beat(6, "viral_podcast",
     "آزمایش ساده بود. دانشجوها به چهار صفحهٔ موسیقی امتیاز دادند، و قرار بود یکی را هدیه بگیرند.",
     photo="img/wm-vinyl-records.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="چهار صفحه، *یک هدیه*", text_position="lower",
     source="Brehm, Stires, Sensenig & Shaban (1966), J. Exp. Soc. Psychol. 2, 301–313")
beat(6, "question_hook",
     "بعد به آن‌ها گفتند صفحه‌ای که سوم شده بود، نمی‌رسد. حدس بزن: امتیاز آن صفحه بالا رفت یا پایین آمد؟",
     question="صفحه‌ای که *دیگر نمی‌رسد*: امتیازش؟", options=["بالا رفت", "پایین آمد", "فرقی نکرد"],
     guess_seconds=4, image="img/wm-vinyl-records.jpg", retention="open-loop")
beat(6, "kinetic_words",
     "بالا رفت! آن صفحه ناگهان جذاب‌تر شد، فقط چون دیگر نمی‌توانستند داشته باشندش. (pause)",
     text="دست‌نیافتنی = / *جذاب‌تر*", image="img/wm-vinyl-records.jpg", retention="payoff",
     cine_freeze={"word": "جذاب‌تر", "text": "WAIT.", "hold": 1.4},
     source="Brehm et al. (1966)")
beat(6, "define_term",
     "بِرِم اسمش را گذاشت reactance؛ یک‌جور لجبازی روانی: وقتی حس کنی آزادی انتخابت دارد از دستت می‌رود، ولعت برای همان کار بیشتر می‌شود.",
     term="reactance", phonetic="/riˈæktəns/", pos="روان‌شناسی",
     definition="واکنش به *از دست دادن آزادی*: میل بیشتر به همان کاری که منع شده", example="Brehm, A Theory of Psychological Reactance (1966)",
     eyebrow="واژهٔ کلیدی", highlight_at="آزادی", image="assets/psychology-lab.jpg",
     source="APA Dictionary of Psychology")
beat(6, "evidence_doc",
     "سی سال بعد، در ۱۹۹۶، بوشمن و استک به معرفی برنامه‌های خشن تلویزیون برچسب هشدار اضافه کردند. نتیجه؟ هشدار، علاقه به تماشا را بیشتر کرد.",
     paper_label="J. Exp. Psychol.: Applied · 1996", paper_title="Forbidden fruit versus tainted fruit",
     paper_authors="Bushman & Stack", sentence="Warning labels *increased* interest in violent programs",
     stat="3", label="آزمایش از ۳: برچسب هشدار، علاقه به تماشا را بالا برد", caveat="به‌خصوص وقتی هشدار از یک *مرجع رسمی* بود",
     stat_word="بیشتر", eyebrow="آزمایش دوم",
     cine_slam=[{"word": "بیشتر", "text": "بیشتر!", "size": 130, "hold": 0.5}], source="Bushman & Stack (1996), JEP: Applied 2(3), 207–226")
beat(6, "define_term",
     "اسم این اثر forbidden fruit است، میوهٔ ممنوعه: چیزی که فقط چون ممنوع است، خواستنی‌تر می‌شود. تلفظ: فِربیدِن فروت.",
     term="forbidden fruit", phonetic="/fərˈbɪdn fruːt/", pos="idiom",
     definition="چیزی که *چون ممنوع است*، خواستنی‌تر می‌شود", example="For teenagers, a banned film is forbidden fruit.",
     eyebrow="اصطلاح ۹ از ۱۰", highlight_at="ممنوعه", image="img/wm-holly-snow.jpg", cine_transition="flash")
beat(6, "viral_podcast",
     "و نسخهٔ اینترنتی‌اش: سال ۲۰۰۳، باربارا استرایسند شکایت کرد تا عکس هوایی خانه‌اش از یک سایت عکاسی ساحل برداشته شود.",
     photo="img/wm-streisand-estate.jpg", visual_look="pure-cinema", motion="zoom-in", font_style="documentary-clean",
     text="یک عکس هوایی، *یک شکایت*", text_position="upper-side",
     source="Wikipedia, Streisand effect; photo © 2002 Kenneth & Gabrielle Adelman, California Coastal Records Project (CC BY-SA 3.0)")
beat(6, "stat_counter",
     "قبل از شکایت، آن عکس فقط شش بار دانلود شده بود؛ دو بارش هم وکلای خودش. ماه بعد؟ بیش از چهارصد و بیست هزار نفر سایت را دیدند.",
     value="420000", prefix="+", label="بازدید از سایت در ماه بعد از شکایت", compare_value="6",
     compare_label="دانلود قبل از شکایت", value_label="بعد از شکایت", count_at="هزار", color="danger",
     eyebrow="اثر استرایسند", source="Wikipedia, Streisand effect (refs 16–17)")
beat(6, "bad_vs_good",
     "پس هر ممنوعیتی شکست می‌خورد؟ نه. ممنوعیت برونئی هنوز سر جایش است. اما ممنوعیت معمولاً یک چیز را عوض می‌کند: معنای آن کار.",
     bad="ممنوعیت = *حذف*", good="ممنوعیت = *معنای بیشتر*", bad_label="تصور رایج", good_label="واقعیت",
     bad_at="شکست", good_at="معنای", title="آیا ممنوعیت همیشه شکست می‌خورد؟", retention="re-hook")
beat(6, "define_term",
     "یک جملهٔ رایج انگلیسی همین را می‌گوید: The more you push, the more they pull. هر چه بیشتر فشار بیاوری، بیشتر مقاومت می‌کنند.",
     term="the more you push…", phonetic="/ðə mɔːr juː pʊʃ, ðə mɔːr ðeɪ pʊl/", pos="جملهٔ رایج",
     definition="هر چه بیشتر *فشار* بیاوری، بیشتر مقاومت می‌کنند", example="The more you push, the more they pull.",
     eyebrow="اصطلاح ۱۰ از ۱۰", highlight_at="فشار", image="img/wm-mob-football.jpg")
beat(6, "kinetic_words",
     "و ساختارش طلاست: The more…, the more. مثلاً: The more you practice, the more you remember. ‌push و pull را کوتاه بگو: پُش، پُل.",
     text="The more…, *the more*… / پُش · پُل", size=110, image="img/wm-mob-football.jpg", style="replace")
beat(6, "checklist_reveal",
     "پس سه اصل را یاد گرفتیم: میل به آزادی، میوهٔ ممنوعه و اثر استرایسند. حالا نوبت توست که خودت را امتحان کنی.",
     eyebrow="تا اینجا", title="سه نیرو پشت هر ممنوعیت",
     items=[{"text": "میل به پس گرفتن *آزادی*", "at": "آزادی", "tone": "yes"},
            {"text": "*میوهٔ* ممنوعه", "at": "میوهٔ", "tone": "yes"},
            {"text": "اثر *استرایسند*", "at": "استرایسند", "tone": "yes"}],
     question="چندتا از *ده اصطلاح* یادت مانده؟", question_at="نوبت", retention="open-loop")

# =============================================================== 7 · PRACTICE + PAYOFF ==========================
beat(7, "chapter_title",
     "بیایید با هم تمرین کنیم. ده اصطلاحی که امروز یاد گرفتیم چقدر در ذهنت مانده است؟",
     number=7, total=7, title="ده *اصطلاح*", kicker="تمرین", image="img/wm-vindication-father-christmas.jpg")
beat(7, "top_countdown",
     "همه را یک‌جا ببین، از to backfire تا the more you push. اگر لازم است، ویدیو را نگه دار و یادداشت کن.",
     mode="list", title="ده اصطلاحِ این قسمت",
     items=[{"text": "to backfire"}, {"text": "to crack down on"}, {"text": "to turn a blind eye"},
            {"text": "a slap on the wrist"}, {"text": "behind closed doors"}, {"text": "to put a damper on"},
            {"text": "to go underground"}, {"text": "to make a comeback"}, {"text": "forbidden fruit"},
            {"text": "the more you push…"}],
     image="img/wm-vindication-father-christmas.jpg")
beat(7, "question_hook",
     "اگر کسی اشتباه تو را ببیند ولی عمداً خودش را به آن راه بزند، چه کرده؟ جواب: He turned a blind eye.",
     question="معلم تقلب را دید و *چیزی نگفت*. یعنی…", options=["turned a blind eye", "cracked down", "backfired"],
     answer=1, guess_seconds=4, reveal_at="جواب", eyebrow="سؤال ۱", image="assets/university-lecture-seats.jpg")
beat(7, "true_false",
     "سؤال دوم، درست یا غلط؟ a slap on the wrist یعنی یک تنبیه سنگین. سه، دو، یک… غلط. یعنی تنبیهی خیلی سبک.",
     statement="یعنی یک *تنبیه سنگین*", prompt="a slap on the wrist", verdict="false", verdict_at="غلط.", guess_seconds=3,
     explanation="یعنی تنبیهی *خیلی سبک*؛ مثل جریمهٔ پنج شیلینگی فرفکس.", image="img/wm-puritans-between-two-fires.jpg")
beat(7, "question_hook",
     "وقتی یک قانون جدید باعث می‌شود دقیقاً همان اتفاقی که نمی‌خواستیم بیفتد، چه می‌گوییم؟ جواب: It backfired.",
     question="سانسور، ویدیو را *پربیننده‌تر* کرد. نقشه…", options=["backfired", "made a comeback", "went underground"],
     answer=1, guess_seconds=4, reveal_at="جواب", eyebrow="سؤال ۳", image="img/wm-streisand-estate.jpg")
beat(7, "zoom_to_detail",
     "یادت هست ۱۶۴۷؟ پنج سال بعد، یک جزوه چاپ شد. روی جلدش، مردی جلوی پدر کریسمس را گرفته: «برو بیرون، اینجا راه نداری.»",
     image="img/wm-vindication-father-christmas.jpg", focus={"x": 28, "y": 14}, zoom=2.2, radius=140, shape="box",
     label="Keep out, you come not here", label_side="right", at="برو", eyebrow="The Vindication of Christmas · 1652",
     retention="callback", source="John Taylor, The Vindication of Christmas (1652), frontispiece, public domain")
beat(7, "zoom_to_detail",
     "و پدر کریسمس جواب می‌دهد: «آقا، من شادی آورده‌ام.»",
     image="img/wm-vindication-father-christmas.jpg", focus={"x": 48, "y": 13}, zoom=2.2, radius=130, shape="circle",
     label="O Sir, I bring good cheere", label_side="left", at="شادی", continues=True, retention="payoff",
     source="John Taylor, The Vindication of Christmas (1652)")
beat(7, "kinetic_words",
     "یادت هست کانتربری؟ ممنوعیت فقط توپ فوتبال را بیرون آورد. می‌شود در را بست، اما شادی راهش را پیدا می‌کند. The more you push, the more they pull.",
     text="می‌شود در را *بست* / اما شادی *راهش را پیدا می‌کند*", image="img/wm-vindication-father-christmas.jpg",
     cine_transition="ink", retention="payoff")
beat(7, "chapter_overview",
     "از لندن تا مسکو، از بوستون تا مالدیو. هفت ایستگاه، ده اصطلاح، یک الگو: لجبازی روانی ما به زنده ماندن سنت‌ها کمک می‌کند.",
     mode="complete", title="سفر *کامل* شد", eyebrow="کریسمسِ ممنوع", reveal_words=["لندن", "مسکو", "بوستون", "مالدیو"])
beat(7, "end_screen",
     "حالا تو بگو: تا حالا چیزی را فقط چون ممنوع بود، بیشتر خواستی؟ با یکی از اصطلاح‌های امروز کامنت بگذار. و قسمت قبل: چرا یک «نه» آرام، جمع را ساکت می‌کند.",
     question="چیزی را فقط *چون ممنوع بود* بیشتر خواستی؟ با یکی از اصطلاح‌ها بنویس.",
     eyebrow="کامنت بگذار", subscribe="SUBSCRIBE",
     videos=[{"title": "Why a Calm \"No\" Makes a Room Freeze", "image": "assets/cafe-friends.jpg"}],
     image="img/wm-christmas-tree-square.jpg", retention="comment-question")
