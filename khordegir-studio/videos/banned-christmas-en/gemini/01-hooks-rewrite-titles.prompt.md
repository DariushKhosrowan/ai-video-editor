You are a senior YouTube documentary writer and retention editor (think: the best history explainer channels — fast, vivid, honest, conversational, no fluff).

# Job
We already made a PERSIAN video (narration below, 86 beats) for a Persian channel that teaches English. Now we need a separate, NATIVE ENGLISH version for an English-language YouTube channel with a general international audience (US, UK, EU, India, etc.). It is NOT a translation and NOT an English lesson. It is a story-driven history + psychology explainer:

"Why governments banned Christmas — and why it (often) backfired."

Voice-only narration (no on-camera presenter), a fast motion-graphics deck plays over it. Target 10–12 minutes = 1,500–1,700 spoken words at ~145 wpm, delivered as 72–84 beats of 8–30 words each (one beat = one screen; most 14–24 words).

# Hard rules
1. FACTS: You may ONLY state facts on the VERIFIED FACTS list below. No new numbers, dates, quotes, names, studies, anecdotes or "fun facts" from your own memory. If you want a fact that isn't on the list, don't use it. F6 (mince-pie soldiers) must be framed as "a story" / "one account". Don't say Cromwell banned Christmas (he didn't, F9b). Somalia: say a ministry official announced a ban in 2015 and the minister denied it the next day — never "Somalia bans Christmas". North Korea: "no written law", de facto. China: no national ban, local campaigns. Fulidhoo (Maldives) on 7 Dec 2026: public celebrations not permitted by the island council (one island, not the country).
2. IRAN segment: keep it short, NEUTRAL and factual exactly as F23 (Armenian and Assyrian Christians celebrate in their own churches; Armenian Christmas on 6 January; every December Mirza-ye Shirazi Street in Tehran near St Sarkis Cathedral fills with trees and Santas — a local news site calls it a Christmas market). Nothing political, no arrests, no "leaked directive", no converts, no irony.
3. Never claim bans "always" fail. Brunei's ban still stands. The honest thesis: bans often change what the thing *means* and can make it more wanted; reactance helps explain why.
4. No English-learning content (no "phrase of the day", no pronunciation, no quizzes about idioms). Idioms may appear naturally in narration.
5. Spoken English: short sentences, contractions, second person ("you"), concrete images, no academic hedging, no clichés like "buckle up", "let's dive in", "in today's video". British vs American neutral spelling is fine (use "neighbours"? — prefer US spelling: "neighbors", "favorite").
6. Keep the same story arc and order:
   1) COLD OPEN (≤ 35 s): Christmas 1647 — London/Canterbury riot, the football. Must contain a truthful payoff promise ("by the end…": a 1966 experiment explains why).
   2) PURITAN ENGLAND: Scotland 1640, 1645 Directory, June 1647 ordinance; Scotland holiday only 1958; Cromwell true/false myth-bust; mince-pie story; Norwich mayor looking away; Fairfax five-shilling fine (open loop "guess how much"); 1656 MPs kept awake; Kent rising/Second Civil War callback to the football; Restoration 1660 (13 years). Chapter ends with an open loop toward America.
   3) MASSACHUSETTS: 11 May 1659 "Penalty for Keeping Christmas", five shillings per offence (same as Fairfax!), ≈ $48 (2014 estimate), repealed 1681 under London pressure; jump to Dec 2026 Harwich Elementary "holiday-free" classrooms, parents sing carols in protest; district says the policy dates from 2013. Ends with an open loop toward "a superpower vs a tree".
   4) USSR: mid-1920s anti-religious campaign; 1928–29 tree & Ded Moroz denounced; 1929 Christmas a working day; 1930 six-day week; activists checking apartments; 28 Dec 1935 Postyshev's 8-sentence Pravda piece page 3; trees return as NEW YEAR trees; that's why New Year is the big winter holiday there. Ends with open loop "think this is history? This month an island…".
   5) TODAY'S MAP: riddle "a ban that lasted one day in the news" → Somalia true/false; Brunei (since 2014, up to 5 years for Muslims joining other religions' ceremonies; true/false: 25 Dec is still a public holiday → TRUE); North Korea; China (Langfang 2018, Guardian headline "China cracks down on Christmas", malls still lit); Tajikistan schools 2015/2017 (callback: the Soviet New Year tree); Saudi Arabia (back rooms → open mall sales ~2020); Fulidhoo 7 Dec 2026; Iran (neutral, F23); recap "four bans, one pattern" + open loop to the experiment.
   6) THE PSYCHOLOGY: Brehm 1966, Duke, reactance; the record experiment with a guess beat (up or down?) and a payoff; Bushman & Stack 1996 warning labels = forbidden fruit; Streisand effect (6 downloads → 420,000+ visitors); honest nuance ("so does every ban fail? No — Brunei's still stands. But…").
   7) NEW ENDING (replaces the Persian version's English-lesson chapter): "What this tells us about banning anything today" — apply the pattern briefly and generally to modern bans and takedowns (books pulled from shelves, songs, apps, a post that gets deleted) WITHOUT inventing facts or numbers (frame as questions/observations, not claims of fact: e.g. "next time you see something banned, ask: what will this ban make it mean?"). Then the payoff: the 1652 Vindication of Christmas woodcut ("Keep out, you come not here" / "O Sir, I bring good cheere"), a callback to the Canterbury football, final line, and a CTA (comment question: "What's something you wanted more *because* someone banned it?" + subscribe + point to a related video on the channel: "Why a calm 'No' makes a room freeze").
7. Retention devices every 60–90 s: questions, true/false, "but here's the twist", callbacks, open loops at every chapter end. Each chapter's last beat must contain a question or an open loop.

# Templates you may use per beat (same deck engine as the Persian version)
viral_podcast (photo + caption, the workhorse), kinetic_words (big words, punch), question_hook (question + optional options/guess countdown), true_false, chapter_title (chapter opener), chapter_overview (roadmap / final recap), timeline_track (3 dated events), stat_counter (one big number), map_pin (a place on a map), parallax_photo, name_tag (a person), quote_cinematic, versus_split (A vs B), split_screen (two panels), annotate_text (a document excerpt with marks), evidence_doc (a paper), bad_vs_good, zoom_to_detail (zoom into a part of an image), but_wait (max 2 in the whole video), checklist_reveal (3 items), chapter_progress, end_screen (last beat).

# Tasks (answer all, in ONE JSON object)
(a) "hooks": write 3 genuinely different English cold opens (each = the first ~30 s, as 4–6 beat lines, total 60–80 words), each with a "style" label and why it would hold an English-speaking viewer. Then "hook_pick": which one, and a 1-sentence reason. Use only verified facts.
(b) "beats": the FULL English narration using the picked hook, as an array of objects {"n", "act" (1–7), "template", "say", "onscreen" (≤ 8 words of on-screen text for that beat; for true_false the statement; for stat_counter the number + label; for map_pin the place + fact), "facts" (list of fact ids used, or "framing")}. 72–84 beats, total 1,500–1,700 words. Use "(pause)" at most twice for deliberate silences.
(c) "titles": 5 English YouTube titles (≤ 60 chars, curiosity + clarity, no clickbait lies; "Christmas" near the front), and "title_pick".
(d) "thumbnails": 3 thumbnail concepts for an English audience (image from our asset list, ≤ 4 words of big text, emotion, composition), and "thumbnail_pick".
Also "word_count" (your count of all "say" words).

# Images available (Wikimedia, already downloaded)
holly in snow; Canterbury Westgate towers; mob football (Shrovetide); mince pies; Puritans "Between Two Fires" painting; Oliver Cromwell portrait (Samuel Cooper); "Puritans going to church" painting; New England snow (Vermont); Bezbozhnik 1931 anti-religious magazine cover; Radakov 1929 Christmas caricature; Postyshev 1935 photo; a big lit Christmas tree in a German square; Brunei mosque; Tehran Christmas shop (Mirza-ye Shirazi); Vank Cathedral (Armenian, Isfahan); vinyl records; Streisand estate aerial photo; The Vindication of Christmas 1652 woodcut. Studio stock: world map (dark), lecture seats, archive newspaper, psychology lab, cafe friends, vintage manuscript desk.

# VERIFIED FACTS (the only facts allowed)
# VERIFIED FACTS — the ONLY facts the script may state (each was opened and checked on 2026-12-14)

England / Scotland
- F1. Scotland outlawed Christmas ("Yule vacance") in 1640; the legal ban stayed until 1712; Christmas Day became a public holiday in Scotland only in 1958 (Boxing Day 1974). [Historia Magazine 2021; Wikipedia Christmas in Scotland]
- F2. 1645 Directory of Public Worship: Christmas, Easter etc. no longer observed with special services. June 1647: Parliament's ordinance abolished Christmas, Easter and Whitsun festivities and services, with fines. [Historia 2021; British History Online]
- F3. Christmas Day 1647, London: streets decked with holly and ivy, shops closed; the Lord Mayor was verbally abused as he tried to rip down the decorations with the help of the city's veteran regiments. [The Conversation, M. Bennett, 2020]
- F4. Canterbury: on 22 Dec 1647 the town crier proclaimed a market on Christmas Day (shops to open). Crowds threw shopkeepers' wares "up and down" until shops shut, knocked down the mayor (who had a cudgel); the traditional Christmas football game was played; holly bushes were set at doors; the partying spread over Kent and armed force was used. [Univ. of Portsmouth, F. McCall 2023; The Conversation 2020]
- F5. The Kent Christmas rioting fed the Kent rising of 1648 / Second Civil War. [The Conversation 2020]
- F6. A story (recalled by a royalist's son) of parliamentary soldiers attacking a chest of mince pies with swords, crying "monstrous superstition". [McCall 2023] — present as "a story / روایت".
- F7. Norwich mayor 1647 could not allow celebration publicly but ignored the illegal celebrations. [The Conversation 2020]
- F8. 1655: General Sir Thomas Fairfax was fined five shillings for allowing interludes (plays) in his Yorkshire house at Christmas. [McCall 2023]
- F9. 1652 Parliament reinforced the ban, shops to stay open on Christmas Day; pamphlet *The Vindication of Christmas* (John Taylor, 1652) with an early Father Christmas woodcut — the woodcut's speech bubbles: "Keep out, you come not here" / "O Sir, I bring good cheere" / "Old Christmas welcome; Do not fear". [Historia 2021; the image itself]
- F10. 1656: Parliament complained many ignored the ban; even in London shops shut and festivities continued; MPs kept awake by Christmas parties next to their lodgings. [Historia 2021]
- F11. Christmas returned with the Restoration in 1660. [Historia 2021]

Massachusetts
- F12. Massachusetts Bay Colony, 11 May 1659, "Penalty for Keeping Christmas": anyone observing Christmas "by forbearing of labor, feasting, or any other way" pays five shillings per offence; ≈ $48 in 2014 money (Mass. Trial Court Law Libraries); repealed 1681 under pressure from London. [Mass.gov 2014; Mass Moments]
- F13. Dec 2026: Harwich Elementary (Cape Cod, Monomoy district) told teachers to keep classrooms "holiday-free" (no trees, wreaths, Elf on the Shelf, Santa, menorahs, dreidels); parents protested by singing carols outside the school-committee meeting; district says policy dates from 2013. [KVAL/TNND 10 Dec 2026]

USSR / Central Asia
- F14. Anti-religious campaign from mid-1920s; 1928–29 tree and Ded Moroz denounced as religious/bourgeois relics; Christmas a normal working day (Sovnarkom resolution 24 Sep 1929, TASS). 1930: six-day week, religious holidays eliminated; on some former religious holidays activists were sent to apartments to check nobody celebrated. [TASS 2026; Library of Congress 2016]
- F15. 28 Dec 1935: Pavel Postyshev (second in command in Ukraine) published a short eight-sentence piece on page 3 of Pravda, "Let's organize a New Year's party under a fir tree for our children"; trees returned as New Year trees, decorations as "fir-tree decorations", parties in kindergartens, schools, children's clubs. 1 Jan made a day off by a 1947 decree (from 1948). New Year became the big winter holiday. [LOC 2016]
- F16. Tajikistan: Dec 2015 and again 2017 the education ministry banned trees, fireworks, festive meals and gifts in schools and universities (a Soviet-legacy New Year tree). [Asia-Plus 2015; Terrible Maps 2026]

Today
- F17. Somalia: 23 Dec 2015 a religious-affairs ministry director-general announced a ban on Christmas/New Year events; next day the minister told VOA there was no ban. "Banned since 2009" is a myth. [VOA; Terrible Maps]
- F18. Brunei: public Christmas celebrations banned since Dec 2014 (Syariah Penal Code Order 2013); Muslims taking part in other religions' ceremonies can get up to 5 years' prison; Christians (~9%) celebrate in church and at home; 25 Dec is still a public holiday. [Terrible Maps 2026; ICJ copy of the Order]
- F19. North Korea: no written Christmas law; religion effectively banned; 24 Dec is the birthday of Kim Jong-suk (born 24 Dec 1917), Kim Jong-un's grandmother. [Yonhap 2022]
- F20. China: no national ban; local campaigns: 2017 Hengyang told Party members not to celebrate ("spiritual opium"); Dec 2018 Langfang ordered trees, Santa figures, decorations cleared from streets (Guardian headline: "China cracks down on Christmas celebrations"); schools issue "reject foreign festivals" pledges (Dec 2025); big-city malls fully decorated. [RFA 2017; Guardian 2018; RFI 2025]
- F21. Saudi Arabia: Christmas goods long sold secretly from back rooms; since about 2020 trees and decorations sold openly in Riyadh malls; public religious displays still restricted. [Guardian 2022]
- F22. Maldives: 6–7 Dec 2026, Fulidhoo island council said it will not permit any Christmas celebrations in public places (Protection of Religious Unity Act). [Byline.mv, Edition.mv 7 Dec 2026]
- F23. Iran (ONLY these, neutral): recognised Armenian and Assyrian Christians worship and celebrate in their own churches; Iranian Armenians celebrate the birth of Christ on 6 January; each December Mirza-ye Shirazi Street in Tehran, near St Sarkis Cathedral, fills with Christmas trees, Santa figures and baubles for sale (Hamshahri Online calls it a Christmas market). [Hamshahri Online 27 Dec 2024; IFP News 27 Dec 2025]
  FORBIDDEN: the Nov-2026 "leaked Intelligence Ministry directive" (unverified), arrests, converts, house churches, any political claim about Iran.

Psychology
- F24. Reactance theory, Jack W. Brehm, 1966: when a freedom is threatened or lost, people feel motivated to restore it, often showing increased preference for the restrained behaviour. [APA Dictionary]
- F25. Brehm, Stires, Sensenig & Shaban (1966, Duke University): college students rated four music records to choose one as a gift; the third-ranked record became MORE attractive when told it was unavailable (only when they expected free choice). [J Exp Soc Psych 2:301–313]
- F26. Bushman & Stack (1996): three experiments; warning labels increased interest in violent TV programmes, especially when the label source was authoritative; high-reactance people most; warning labels raised interest more than information labels — "forbidden fruit" vs "tainted fruit". [JEP: Applied 2(3)]
- F27. Streisand effect: 2003 Barbra Streisand sued to remove an aerial photo (Image 3850) of her Malibu home from the California Coastal Records Project; it had been downloaded only 6 times before (2 by her lawyers); more than 420,000 people visited the site the following month; term coined by Mike Masnick (Techdirt) 2005. [Wikipedia]

NOT allowed: anything not above (no invented quotes, numbers, studies, Stalin anecdotes, "every ban fails").

Added in the final self-check (opened 2026-12-14):
- F9b. Cromwell had little or no part in the initial legislation; crucially he was absent from Parliament when the ban was passed in 1647; as Lord Protector (1653–58) he took no action to repeal it. [Historia Magazine, S. Orme, curator of the Cromwell Museum, 23 Dec 2021]


# The Persian version (structure reference only — DO NOT translate literally; drop the English-lesson beats)
1 [1·viral_podcast] لندن، کریسمس ۱۶۴۷. شهردار با سربازهای کهنه‌کار آمده تا هالی و پیچک را از خیابان‌ها پایین بکشد.
2 [1·kinetic_words] کریسمس رسماً جرم است. نه جشن، نه کلیسا، نه حتی یک شاخهٔ سبز روی در.
3 [1·viral_podcast] در کانتربری، جارچی شهر اعلام کرده: روز کریسمس بازار برقرار است و مغازه‌ها باید باز بمانند.
4 [1·viral_podcast] مردم جنس مغازه‌ها را وسط خیابان ریختند، شهردار را زمین زدند، و بعد… یک توپ فوتبال آوردند.
5 [1·kinetic_words] و آن ممنوعیت… It backfired. (pause)
6 [1·question_hook] چرا جشنی که ممنوع می‌شود، قوی‌تر برمی‌گردد؟ تا آخر ویدیو، یک آزمایش ساده از ۱۹۶۶ جوابش را نشانت می‌دهد.
7 [1·chapter_overview] بعد از این قلاب: انگلستان، ماساچوست، مسکو، نقشهٔ امروز، و مغز خودت. و در راه، ده اصطلاح انگلیسی.
8 [1·viral_podcast] تو هم این حس را می‌شناسی. همین که کسی بگوید «نکن»، یک صدایی درونت می‌گوید: «حالا حتماً باید انجامش بدهم.»
9 [2·chapter_title] انگلستان، دههٔ ۱۶۴۰. کشوری وسط جنگ داخلی، با پارلمانی که افتاده دست پیوریتن‌ها.
10 [2·parallax_photo] آن‌ها پروتستان‌های خیلی سخت‌گیری بودند و می‌گفتند کریسمس در کتاب مقدس نیامده و فقط بوی مستی و ولخرجی می‌دهد.
11 [2·timeline_track] اسکاتلند در ۱۶۴۰ جشن یول را لغو کرد. انگلستان در ۱۶۴۵ مراسم کلیسا را برداشت. و ژوئن ۱۶۴۷ قانون کامل آمد: کریسمس، عید پاک، پنطیکاست، همه ممنوع.
12 [2·stat_counter] و یک جزئیات عجیب: در اسکاتلند، کریسمس تا سال ۱۹۵۸ تعطیل رسمی نبود. یعنی سیصد و هجده سال بعد از آن قانون.
13 [2·true_false] درست یا غلط؟ الیور کرامول کریسمس را ممنوع کرد. سه، دو، یک… غلط! وقتی قانون ۱۶۴۷ تصویب شد، کرامول اصلاً در پارلمان نبود.
14 [2·define_term] اولین اصطلاح: to crack down on. یعنی با شدت و سخت‌گیری جلوی چیزی را گرفتن. پارلمان انگلستان cracked down on Christmas.
15 [2·kinetic_words] تلفظش: کرَک داون آن. crack با «اَ» کوتاه، مثل cat. یعنی برخورد ضربتی.
16 [2·viral_podcast] اما قانون یک مشکل داشت: مردم. طبق یک روایت قدیمی، سربازها با شمشیر به صندوقی پر از پای کریسمس حمله کردند و فریاد زدند: «خرافهٔ هیولایی!»
17 [2·map_pin] اما در شهر نورویچ، شهردار با اینکه قانون را می‌دانست، جشن‌های غیرقانونی مردم را دید و واکنشی نشان نداد.
18 [2·define_term] به این رفتار می‌گویند to turn a blind eye. یعنی عمداً خودت را به ندیدن بزنی و چشم‌پوشی کنی. کلمهٔ بلایند یعنی کور.
19 [2·viral_podcast] تلفظش: تِرن اِ بلایند آی. حالا یک سؤال: حتی ژنرالِ معروف خودِ پارلمان هم جریمه شد. حدس می‌زنی چقدر؟
20 [2·stat_counter] سر توماس فرفکس، ژنرال معروف پارلمان، در ۱۶۵۵ به خاطر اجرای نمایش کریسمس در خانه‌اش جریمه شد. مبلغش؟ فقط پنج شیلینگ.
21 [2·define_term] برای ژنرال معروف پارلمان، این فقط a slap on the wrist بود؛ یعنی تنبیهی سبک و نمادین. در wrist حرف w خوانده نمی‌شود: ریست.
22 [2·viral_podcast] تا ۱۶۵۶ حتی نماینده‌های پارلمان شاکی بودند: صدای جشن‌های کریسمسِ همسایه‌ها نمی‌گذاشت شب‌ها بخوابند. خواب نداشتند!
23 [2·define_term] مردم جشن‌هایشان را بردند پشت درهای بسته یا behind closed doors. کلمهٔ closed را با صدای «ز» در آخر تلفظ کن.
24 [2·viral_podcast] یادت هست کانتربری؟ بعد از آن فوتبال، آشوب به کل منطقهٔ کنت رسید، و یک سال بعد به جنگ داخلی دوم گره خورد.
25 [2·define_term] این یعنی to backfire: یعنی نقشه‌ات دقیقاً نتیجهٔ برعکس بدهد و به ضرر خودت تمام شود. تلفظ: بَک‌فایر.
26 [2·stat_counter] در نهایت با بازگشت پادشاهی در سال ۱۶۶۰، کریسمس هم برگشت. کل آن ممنوعیت سخت‌گیرانه فقط سیزده سال دوام آورد.
27 [2·but_wait] اما صبر کن. پیوریتن‌ها فقط در انگلستان نبودند. آن‌طرف اقیانوس، یک مستعمره قانون خودش را نوشت، با قیمتی دقیق.
28 [3·chapter_title] مستعمرهٔ خلیج ماساچوست، یازدهم مهِ ۱۶۵۹. قانونی با اسمی بی‌پرده: «مجازات نگه‌داشتن کریسمس».
29 [3·annotate_text] هر کس کریسمس را با کار نکردن، با ضیافت، یا هر شکل دیگری نگه می‌داشت، برای هر بار باید پنج شیلینگ می‌پرداخت.
30 [3·stat_counter] همان پنج شیلینگِ فرفکس! کتابخانه‌های حقوقی دادگاه ماساچوست ارزشش را حدود چهل و هشت دلار تخمین زده‌اند.
31 [3·map_pin] این قانون بیست‌ودو سال ماند. در ۱۶۸۱، زیر فشار لندن، لغو شد.
32 [3·viral_podcast] حالا بپر به همین ماه: دسامبر ۲۰۲۶. باز هم ماساچوست.
33 [3·viral_podcast] یک مدرسهٔ ابتدایی در هاریچ، کیپ‌کاد، به معلم‌ها گفته کلاس‌ها «بدون تعطیلات» باشند: نه درخت، نه بابانوئل، نه منورا.
34 [3·define_term] برای والدین، این قانونِ مدرسه put a damper on the holidays بود؛ یعنی شور و حال جشن را خواباند. تلفظ: دَمپِر.
35 [3·kinetic_words] واکنش والدین چه بود؟ بیرون جلسهٔ مدرسه جمع شدند و سرودهای کریسمس خواندند تا اعتراض کنند.
36 [3·viral_podcast] ببین چطور بعد از قرن‌ها، واکنش مردم به ممنوعیت تغییر نکرده. اما حالا نوبت یک نبرد بزرگ علیه یک درخت است.
37 [4·chapter_title] در اتحاد جماهیر شوروی، دولت می‌خواست هر ردپایی از دین را از زندگی مردم پاک کند.
38 [4·parallax_photo] از نیمهٔ دههٔ ۱۹۲۰ کارزار ضدمذهبی شروع شد. درخت کریسمس و «پدربزرگ سرما» یادگارهای بورژوایی اعلام شدند.
39 [4·timeline_track] در سال ۱۹۲۹ کریسمس روز کاری شد. در ۱۹۳۰ تعطیلات مذهبی حذف شدند. اما در سال ۱۹۳۵ ناگهان همه چیز تغییر کرد.
40 [4·viral_podcast] در بعضی روزها که قبلاً عید مذهبی بود، فعال‌های حزبی را به خانه‌ها می‌فرستادند تا مطمئن شوند کسی جشن نمی‌گیرد.
41 [4·define_term] وقتی مأمور به در خانه سر می‌زند، هر جشنی که بماند باید go underground کند: مخفی شود. تلفظ: آندِرگراوند، تأکید روی «آن».
42 [4·name_tag] و بعد، بیست‌وهشتم دسامبر ۱۹۳۵. پاول پوستیشف، از رهبران حزب در اوکراین، نامه‌ای کوتاه در روزنامهٔ پراودا چاپ کرد.
43 [4·quote_cinematic] تیترش این بود: «بیایید برای بچه‌ها جشن سال نو زیر درخت کاج برپا کنیم!» فقط هشت جمله، در صفحهٔ سوم.
44 [4·kinetic_words] درخت‌ها برگشتند، اما با یک تفاوت: دیگر درختِ کریسمس نبودند، بلکه به آن‌ها «درخت سال نو» می‌گفتند.
45 [4·define_term] درخت made a comeback: یعنی بعد از سال‌ها غیبت، با قدرت برگشت. comeback یک کلمه است: کام‌بَک.
46 [4·versus_split] ممنوعیت ۱۹۲۹ در برابر درخت ۱۹۳۵. و برنده؟ همان درخت.
47 [4·viral_podcast] برای همین در روسیه و آسیای مرکزی، شب بزرگ زمستان سال نو است، نه کریسمس. فکر می‌کنی این‌ها مال گذشته است؟ همین ماه، یک جزیره جشن عمومی کریسمس را ممنوع کرد.
48 [5·chapter_title] خب، امروز چه؟ و یک معما: در یک کشور، یک «ممنوعیت» کریسمس فقط یک روز در خبرها دوام آورد. حدس می‌زنی کجا؟
49 [5·true_false] درست یا غلط؟ کریسمس در سومالی از سال ۲۰۰۹ ممنوع بوده است. سه، دو، یک... پاسخ غلط است.
50 [5·kinetic_words] در ۲۰۱۵ یک مقام وزارت امور دینی ممنوعیت را اعلام کرد؛ فردایش خود وزیر گفت چنین ممنوعیتی وجود ندارد. ممنوعیتی که فقط یک روز در خبرها دوام آورد.
51 [5·map_pin] برونئی: از ۲۰۱۴ جشن عمومی کریسمس ممنوع است، و مسلمانی که در مراسم دینی دیگری شرکت کند ممکن است تا پنج سال زندان شود.
52 [5·true_false] درست یا غلط؟ در همین برونئی، بیست‌وپنجم دسامبر تعطیل رسمی است. درست! مسیحی‌ها در کلیسا و خانه جشن می‌گیرند، behind closed doors.
53 [5·map_pin] کرهٔ شمالی قانون نوشته‌ای علیه کریسمس ندارد؛ آزادی دینی عملاً وجود ندارد. و شب کریسمس؟ سالروز تولد کیم جونگ سوک، مادربزرگ رهبر فعلی است.
54 [5·split_screen] چین ممنوعیت سراسری ندارد، اما کمپین‌های محلی دارد. در ۲۰۱۸ شهر لانگ‌فانگ دستور داد بابانوئل‌ها از خیابان جمع شوند. همان موقع، مراکز خرید شانگهای غرق چراغ بودند.
55 [5·define_term] رسانه‌ها نوشتند China cracks down on Christmas. همان اصطلاح اول. هر سال، مدرسه‌هایی هم هستند که شاگردها را به «نه به جشن‌های خارجی» تشویق می‌کنند.
56 [5·map_pin] تاجیکستان: در ۲۰۱۵ و دوباره ۲۰۱۷، وزارت آموزش درخت، آتش‌بازی، شام جشن و هدیه را در مدرسه‌ها و دانشگاه‌ها ممنوع کرد. کدام درخت؟ همان درخت سال نوی شوروی.
57 [5·viral_podcast] عربستان: سال‌ها وسایل کریسمس در اتاق‌های پشتی مغازه‌ها فروخته می‌شد. از حدود ۲۰۲۰، درخت‌ها آشکارا در مراکز خرید ریاض فروخته می‌شوند.
58 [5·map_pin] و تازه‌ترین خبر: هفتم دسامبر ۲۰۲۶، شورای جزیرهٔ فولیدهو در مالدیو اعلام کرد هیچ جشن کریسمسی در اماکن عمومی اجازه ندارد.
59 [5·viral_podcast] در کشور خودمان، هموطنان ارمنی و آشوری در کلیساهایشان جشن می‌گیرند. ارمنی‌ها میلاد مسیح را ششم ژانویه برگزار می‌کنند.
60 [5·viral_podcast] هر سال دی‌ماه، خیابان میرزای شیرازی تهران، نزدیک کلیسای سرکیس مقدس، پر از کاج و بابانوئل می‌شود؛ همشهری آنلاین اسمش را گذاشته «بازار کریسمس».
61 [5·chapter_progress] تا اینجا: ۱۶۴۷، ۱۶۵۹، ۱۹۲۹، و ۲۰۲۶. چهار ممنوعیت، یک الگو.
62 [5·question_hook] چرا وقتی چیزی را منع می‌کنیم، ولع مردم برایش بیشتر می‌شود؟ جوابش در یک آزمایش است.
63 [6·chapter_title] برویم به ۱۹۶۶، دانشگاه دوک، سراغ ریشهٔ این لجبازی مغز.
64 [6·name_tag] یک روان‌شناس به اسم جک بِرِم نظریهٔ جالبی داشت: وقتی آزادی‌ات تهدید شود، مغزت فوراً گارد می‌گیرد تا آن را پس بگیرد.
65 [6·viral_podcast] آزمایش ساده بود. دانشجوها به چهار صفحهٔ موسیقی امتیاز دادند، و قرار بود یکی را هدیه بگیرند.
66 [6·question_hook] بعد به آن‌ها گفتند صفحه‌ای که سوم شده بود، نمی‌رسد. حدس بزن: امتیاز آن صفحه بالا رفت یا پایین آمد؟
67 [6·kinetic_words] بالا رفت! آن صفحه ناگهان جذاب‌تر شد، فقط چون دیگر نمی‌توانستند داشته باشندش. (pause)
68 [6·define_term] بِرِم اسمش را گذاشت reactance؛ یک‌جور لجبازی روانی: وقتی حس کنی آزادی انتخابت دارد از دستت می‌رود، ولعت برای همان کار بیشتر می‌شود.
69 [6·evidence_doc] سی سال بعد، در ۱۹۹۶، بوشمن و استک به معرفی برنامه‌های خشن تلویزیون برچسب هشدار اضافه کردند. نتیجه؟ هشدار، علاقه به تماشا را بیشتر کرد.
70 [6·define_term] اسم این اثر forbidden fruit است، میوهٔ ممنوعه: چیزی که فقط چون ممنوع است، خواستنی‌تر می‌شود. تلفظ: فِربیدِن فروت.
71 [6·viral_podcast] و نسخهٔ اینترنتی‌اش: سال ۲۰۰۳، باربارا استرایسند شکایت کرد تا عکس هوایی خانه‌اش از یک سایت عکاسی ساحل برداشته شود.
72 [6·stat_counter] قبل از شکایت، آن عکس فقط شش بار دانلود شده بود؛ دو بارش هم وکلای خودش. ماه بعد؟ بیش از چهارصد و بیست هزار نفر سایت را دیدند.
73 [6·bad_vs_good] پس هر ممنوعیتی شکست می‌خورد؟ نه. ممنوعیت برونئی هنوز سر جایش است. اما ممنوعیت معمولاً یک چیز را عوض می‌کند: معنای آن کار.
74 [6·define_term] یک جملهٔ رایج انگلیسی همین را می‌گوید: The more you push, the more they pull. هر چه بیشتر فشار بیاوری، بیشتر مقاومت می‌کنند.
75 [6·kinetic_words] و ساختارش طلاست: The more…, the more. مثلاً: The more you practice, the more you remember. ‌push و pull را کوتاه بگو: پُش، پُل.
76 [6·checklist_reveal] پس سه اصل را یاد گرفتیم: میل به آزادی، میوهٔ ممنوعه و اثر استرایسند. حالا نوبت توست که خودت را امتحان کنی.
77 [7·chapter_title] بیایید با هم تمرین کنیم. ده اصطلاحی که امروز یاد گرفتیم چقدر در ذهنت مانده است؟
78 [7·top_countdown] همه را یک‌جا ببین، از to backfire تا the more you push. اگر لازم است، ویدیو را نگه دار و یادداشت کن.
79 [7·question_hook] اگر کسی اشتباه تو را ببیند ولی عمداً خودش را به آن راه بزند، چه کرده؟ جواب: He turned a blind eye.
80 [7·true_false] سؤال دوم، درست یا غلط؟ a slap on the wrist یعنی یک تنبیه سنگین. سه، دو، یک… غلط. یعنی تنبیهی خیلی سبک.
81 [7·question_hook] وقتی یک قانون جدید باعث می‌شود دقیقاً همان اتفاقی که نمی‌خواستیم بیفتد، چه می‌گوییم؟ جواب: It backfired.
82 [7·zoom_to_detail] یادت هست ۱۶۴۷؟ پنج سال بعد، یک جزوه چاپ شد. روی جلدش، مردی جلوی پدر کریسمس را گرفته: «برو بیرون، اینجا راه نداری.»
83 [7·zoom_to_detail] و پدر کریسمس جواب می‌دهد: «آقا، من شادی آورده‌ام.»
84 [7·kinetic_words] یادت هست کانتربری؟ ممنوعیت فقط توپ فوتبال را بیرون آورد. می‌شود در را بست، اما شادی راهش را پیدا می‌کند. The more you push, the more they pull.
85 [7·chapter_overview] از لندن تا مسکو، از بوستون تا مالدیو. هفت ایستگاه، ده اصطلاح، یک الگو: لجبازی روانی ما به زنده ماندن سنت‌ها کمک می‌کند.
86 [7·end_screen] حالا تو بگو: تا حالا چیزی را فقط چون ممنوع بود، بیشتر خواستی؟ با یکی از اصطلاح‌های امروز کامنت بگذار. و قسمت قبل: چرا یک «نه» آرام، جمع را ساکت می‌کند.

Return ONLY the JSON object.
