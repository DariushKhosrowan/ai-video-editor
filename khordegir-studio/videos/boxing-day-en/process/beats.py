# -*- coding: utf-8 -*-
"""Boxing Day: the real story (English channel, history/facts) — SOURCE OF THE NARRATION.

Native English script for 26 December 2026. Facts: only F1–F32 of ../FACT-AUDIT.md (sources opened 2026-12-16).
Contested claims and legends are said as such ("one theory", "the legend says", "the earliest we know of").

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · 26 DECEMBER", "short": "Cold open", "image": "img/wm-shoppers.jpg"},
    {"title": "THE MYTH EVERYONE REPEATS", "short": "The myth", "image": "img/wm-apprentice.jpg"},
    {"title": "THE GAMBLERS' BOX", "short": "The box", "image": "img/wm-pepys.jpg"},
    {"title": "THE CHURCH AND THE KING", "short": "Church and king", "image": "img/wm-wenceslas.jpg"},
    {"title": "THE FIRST TIME IT WAS WRITTEN", "short": "First mention", "image": "img/wm-dickens.jpg"},
    {"title": "THE LAW THAT MADE IT OFFICIAL", "short": "The law", "image": "img/wm-lubbock.jpg"},
    {"title": "THE BIRD THEY HUNTED", "short": "Wren Day", "image": "img/wm-wren.jpg"},
    {"title": "THE BOXING DAY WE KNOW", "short": "Today", "image": "img/wm-hobart.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


def vp(act, say, photo, text, look="warm-essay", motion="zoom-in", font="documentary-clean", pos="lower", **f):
    beat(act, "viral_podcast", say, photo=photo, visual_look=look, motion=motion, font_style=font,
         text=text, text_position=pos, **f)


GUA = "The Guardian (S. Moss, 26 Dec 2016)"
SNO = "Snopes: The Origins of Boxing Day"
WIL = "Wordorigins.org: Boxing Day (D. Wilton, 2023)"
WBD = "Wikipedia: Boxing Day"
PEP = "The Diary of Samuel Pepys, 19 Dec 1663"
WWD = "Wikipedia: Wren Day"
WGK = "Wikipedia: Good King Wenceslas / Wenceslaus I"
WBA = "Wikipedia: Bank Holidays Act 1871"
BRI = "Britannica: Boxing Day"

# ============================================================ 1 · COLD OPEN (hook <= 40 s) =============
vp(1, "Every year on December 26th, millions of people say the same two words: Boxing Day. And almost nobody knows why.",
   "img/wm-shoppers.jpg", "Boxing *Day*", look="vibrant-hook", motion="zoom-in", font="cinema-impact", pos="upper-side",
   cine_slam=[{"word": "nobody", "text": "WHY?", "size": 130, "color": "white", "hold": 0.5}],
   retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=GUA)
beat(1, "kinetic_words", "No, it has nothing to do with boxing. (pause)",
     text="Nothing to do with *boxing.*", image="img/wm-hunt.jpg", size=150, retention="silence",
     sfx=[{"type": "vinyl-stop", "word": "boxing."}], source=GUA)
vp(1, "The real story involves a seventeenth-century diary, a king who wasn't a king, and a bird that people hunted for luck.",
   "img/wm-pepys.jpg", "A diary. A king. *A bird.*", look="noir-doc", motion="push-drift", font="cinema-impact",
   cine_slam=[{"word": "bird", "text": "A BIRD?!", "size": 130, "hold": 0.5}], source=f"{PEP}; {WWD}; {WGK}")
beat(1, "question_hook",
     "And one popular explanation is almost certainly wrong. Stay, and I'll show you which.",
     question="Which explanation is *wrong*?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-apprentice.jpg", retention="payoff-promise", cine_tease="almost certainly wrong")
beat(1, "chapter_overview",
     "Here's the route. The myth, the box, the church, the first time it was written, the law, and the bird.",
     mode="overview", title="The *route*", eyebrow="THE REAL STORY",
     reveal_words=["myth", "box", "church", "written", "law", "bird"])

# ============================================================ 2 · THE MYTH =============================
beat(2, "chapter_title",
     "First, the explanation you've probably heard. That Boxing Day is named after boxes. Empty ones, from all the presents.",
     number=2, total=8, title="The myth *everyone repeats*", kicker="THE POPULAR EXPLANATION",
     subtitle="Boxing Day is not about boxing, or about wrapping paper", image="img/wm-shoppers.jpg", source=SNO)
beat(2, "true_false",
     "Quick one. True or false? Boxing Day is named after throwing out the empty gift boxes. Three, two, one... False. Snopes rates it false.",
     statement="Named after *tossing the empty boxes*", verdict="false", verdict_at="False.", guess_seconds=3,
     explanation="Not so. It's about *giving* boxes, not throwing them away.", image="img/wm-shoppers.jpg",
     retention="re-hook", source=f"{SNO}; {GUA}")
vp(2, "So what is it about? The box was for giving, not for throwing away.",
   "img/wm-apprentice.jpg", "A box for *giving*", look="warm-essay", motion="pan-right", source=f"{SNO}; {GUA}")
beat(2, "define_term",
     "The key phrase is Christmas box. In old English, it meant a small gift of money, given at Christmas to servants, apprentices and tradespeople.",
     term="Christmas box", phonetic="/ˈkrɪsməs bɒks/", pos="noun",
     definition="a small *gift of money* given at Christmas to servants, apprentices and tradespeople",
     example="From the 1600s, and still in use", eyebrow="THE KEY WORD", highlight_at="Christmas",
     image="img/wm-apprentice.jpg", source=f"{WBD}; {WIL}")
vp(2, "Here's the surprise. The earliest Christmas boxes we know of weren't for servants at all. They were for gamblers.",
   "img/wm-yule.jpg", "The first box? *A gambler's.*", look="noir-doc", motion="zoom-out", font="cinema-impact",
   retention="open-loop", cine_tease="for gamblers", source=WIL)
beat(2, "question_hook", "Gamblers? Let's go back to the sixteenth century.",
     question="*Gamblers?*", cta="Next ↓", guess_seconds=0, image="img/wm-yule.jpg", retention="open-loop")

# ============================================================ 3 · THE GAMBLERS' BOX ====================
beat(3, "chapter_title",
     "In 1558, a printed sermon uses the words Christmas box. It's talking about gamblers.",
     number=3, total=8, title="The gamblers' *box*", kicker="ENGLAND · 1558 TO 1663",
     image="img/wm-yule.jpg", source=WIL)
vp(3, "At Christmas, wealthy gamblers set aside part of their winnings in a box, for the butler. A butler's box.",
   "img/wm-yule.jpg", "The *butler's box*", look="noir-doc", motion="drift-up",
   cine_slam=[{"word": "butler,", "text": "THE BUTLER", "size": 120, "hold": 0.5}], source=WIL)
beat(3, "quote_cinematic",
     "In 1628, the poet John Taylor joked that Westminster Hall was like a butler's box at Christmas. Whoever loses, the box always wins.",
     quote="Whosoever loseth, the box will be sure to be *a winner*.", author="John Taylor, 'the Water Poet'",
     role="Wit and Mirth, 1628 (spelling modernised)", year="1628", image="img/wm-yule.jpg", source=WIL)
vp(3, "By 1611, it had reached working life. Randle Cotgrave's dictionary describes the box London apprentices carried, begging for coins before Christmas.",
   "img/wm-apprentice.jpg", "1611: *apprentices* beg for coins", motion="pan-left", source=WIL)
beat(3, "kinetic_words",
     "Often it was an earthenware pot with a slot in the lid. When it was full, it was smashed, and the money was shared.",
     text="A pot with a slot. / *Smashed when full.*", image="img/wm-apprentice.jpg", style="replace",
     cine_transition="punch", source=f"{WIL}; {PEP}")
vp(3, "Then comes the most famous clue of all. Samuel Pepys, the diarist. Saturday, December 19th, 1663.",
   "img/wm-pepys.jpg", "19 December *1663*", look="noir-doc", motion="zoom-in", source=PEP)
beat(3, "annotate_text",
     "At his shoemaker's, he writes: 'gave something to the boys' box against Christmas.'",
     eyebrow="PEPYS' DIARY · 19 DEC 1663", paper="light",
     text="Thence by coach to my shoemaker's and paid all there, and gave something to the boys' box against Christmas.",
     marks=[{"phrase": "boys' box against Christmas", "kind": "underline", "at": "boys'"}], source=PEP)
beat(3, "kinetic_words",
     "So Pepys tipped his shoemaker's apprentices. Before Christmas. Not the day after.",
     text="A tip *before* Christmas. / Not *after*.", image="img/wm-pepys.jpg", size=130, cine_transition="cut",
     retention="twist", source=PEP)
beat(3, "but_wait",
     "But wait. If the box came before Christmas, how did the day after end up with the name?",
     sub="Why the *day after*?", at="wait", image="img/wm-pepys.jpg", retention="open-loop", source=PEP)
vp(3, "Pepys complains five years later. December 28th, 1668: woken by drums and trumpets, he writes that 'these things and boxes' cost him much money this Christmas.",
   "img/wm-pepys.jpg", "1668: *'boxes' cost me money*", look="warm-essay", motion="pan-right", source="Oxford English Dictionary quotation, via PepysDiary.com annotation")
beat(3, "question_hook", "So when did the day itself get its name? The answer comes from a courtroom.",
     question="When did the *day* get its name?", cta="Next ↓", guess_seconds=0, image="img/wm-pepys.jpg",
     retention="open-loop")

# ============================================================ 4 · THE CHURCH AND THE KING ==============
beat(4, "chapter_title",
     "But first, the second theory. It starts in church. December 26th is the feast of Saint Stephen, the first Christian martyr.",
     number=4, total=8, title="The church and *the king*", kicker="SAINT STEPHEN'S DAY · 26 DECEMBER",
     image="img/wm-stephen.jpg", source=f"{WBD}; {GUA}")
vp(4, "The idea: boxes for the poor sat in churches, and after Christmas they were opened and the money handed out.",
   "img/wm-poorbox.jpg", "The *alms box* theory", look="warm-essay", motion="zoom-in", source=f"{GUA}; {BRI}")
vp(4, "It's a lovely story, and many explainers repeat it. But the Guardian says the evidence for the oldest versions is sketchy.",
   "img/wm-stephen.jpg", "Lovely story. *Sketchy evidence.*", look="noir-doc", motion="pan-left", retention="honesty", source=GUA)
beat(4, "kinetic_words",
     "What we can say for certain: at some point, Saint Stephen's Day became linked with charity.",
     text="St Stephen's Day *=* charity", image="img/wm-stephen.jpg", style="replace", source=GUA)
beat(4, "name_tag",
     "And that's where a very famous carol comes in. Good King Wenceslas.",
     name="Good King Wenceslas", role="Carol about the Feast of Stephen", badge="THE CAROL",
     image="img/wm-wenceslas.jpg", at="Wenceslas", source=WGK)
vp(4, "In it, he goes out on the Feast of Stephen, through deep snow, to bring a poor man food, wine and firewood.",
   "img/wm-wenceslas.jpg", "The Feast of *Stephen*", look="warm-essay", motion="zoom-out", source=f"{WGK}; {SNO}")
beat(4, "true_false",
     "True or false? Wenceslas really was a king. Three, two, one... False. He was a duke, a prince of Bohemia in the tenth century. He was only declared king after his death.",
     statement="Wenceslas was *a king*", verdict="false", verdict_at="False.", guess_seconds=3,
     explanation="A *duke* of Bohemia. Called king after his death.", image="img/wm-wenceslas.jpg",
     retention="re-hook", source=f"{WGK}; {GUA}")
beat(4, "stat_counter",
     "And the carol itself? Written in 1853, by the Victorian hymn writer John Mason Neale.",
     prefix="18", value="53", label="year Neale wrote the words of the carol", eyebrow="NOT AS OLD AS YOU THINK",
     count_at="1853,", color="accent", image="img/wm-wenceslas.jpg", source=f"{WGK}; {GUA}")
vp(4, "The tune is far older. It comes from a thirteenth-century spring carol called Tempus adest floridum.",
   "img/wm-wenceslas.jpg", "A *13th-century* tune", motion="pan-right", retention="surprise", source=WGK)
beat(4, "kinetic_words",
     "So the best-known Boxing Day song is Victorian. And the Victorians, it turns out, did a lot to shape what the day meant.",
     text="The Victorians / *shaped the day*", image="img/wm-wenceslas.jpg", style="replace", source=GUA)
beat(4, "question_hook", "But when did anyone first write the words Boxing Day?",
     question="First written *when*?", cta="Next ↓", guess_seconds=0, image="img/wm-dickens.jpg", retention="open-loop")

# ============================================================ 5 · THE FIRST TIME IT WAS WRITTEN ========
beat(5, "chapter_title",
     "Word historian David Wilton hunted for the earliest use. Not in a diary. In a court case.",
     number=5, total=8, title="The first time *it was written*", kicker="LONDON · JANUARY 1743",
     image="img/wm-apprentice.jpg", source=WIL)
vp(5, "London, January 1743. A witness at the Old Bailey is describing a mugging. He's trying to remember the date.",
   "img/wm-apprentice.jpg", "London, *1743*", look="noir-doc", motion="zoom-in", font="cinema-impact", source=WIL)
beat(5, "annotate_text",
     "He says: 'It was the Day after Boxing Day.' That's the earliest use Wilton knows of.",
     eyebrow="OLD BAILEY · JANUARY 1743", paper="light",
     text="It was the Day after Boxing Day. It was a black, well-set Man, in his own Hair, that knocked him down.",
     marks=[{"phrase": "the Day after Boxing Day", "kind": "circle", "at": "Boxing"}], source=WIL)
beat(5, "kinetic_words",
     "He doesn't explain the term. Which suggests everyone in the room already knew what it meant.",
     text="No explanation. / *Everyone knew.*", image="img/wm-apprentice.jpg", style="replace",
     cine_transition="cut", source=WIL)
vp(5, "Four years later, on Christmas Day 1747, a London newspaper advertises two engraved prints: the Humours of Christmas and Boxing Day.",
   "img/wm-yule.jpg", "1747: *'Boxing Day'* for sale", motion="pan-left", source=WIL)
beat(5, "quote_cinematic",
     "In 1837, Charles Dickens has a character say: 'No man ever talked in poetry 'cept a beadle on boxin' day.'",
     quote="No man ever talked in poetry 'cept a beadle on *boxin' day*.", author="Charles Dickens",
     role="The Pickwick Papers, 1837", year="1837", image="img/wm-dickens.jpg",
     source="Oxford English Dictionary quotation, via PepysDiary.com annotation")
beat(5, "kinetic_words",
     "The Oxford English Dictionary: the day when post-men, errand-boys and servants expect a Christmas box. Expect.",
     text="They *expect* a Christmas box", image="img/wm-dickens.jpg", size=120, style="replace",
     source=f"{WBD}; Oxford English Dictionary quotation via PepysDiary.com")
beat(5, "but_wait",
     "But wait. Where did the idea of a day off come into it?",
     sub="Where does *the day off* come in?", at="wait", image="img/wm-dickens.jpg", retention="open-loop", source=WBD)
vp(5, "Servants of wealthy families worked on Christmas Day. So, the story goes, they got the next day to visit their families, taking home a box of gifts and leftovers.",
   "img/wm-apprentice.jpg", "Next day: *home to family*", motion="drift-up", look="warm-essay", source=f"{WBD}; {GUA}")
vp(5, "A caution: the Guardian calls that a bit of Downton Abbey wishful thinking. Scrooge, remember, resented even one day off.",
   "img/wm-dickens.jpg", "Maybe a bit *Downton Abbey*", motion="pan-right", retention="honesty", source=GUA)
beat(5, "timeline_track",
     "The paper trail: 1611, apprentices' boxes. 1663, Pepys. 1743, the first Boxing Day. Then 1871.",
     eyebrow="THE PAPER TRAIL", title="*Four* clues", current=0,
     events=[{"date": "1611", "title": "Apprentices' box", "text": "Cotgrave", "at": "1611,"},
             {"date": "1663", "title": "Pepys", "text": "boys' box", "at": "1663,"},
             {"date": "1743", "title": "First 'Boxing Day'", "text": "Old Bailey", "at": "1743,"},
             {"date": "1871", "title": "The law", "text": "Parliament", "at": "1871"}],
     source=f"{WIL}; {PEP}; {WBA}")
beat(5, "question_hook", "So how did a tip in a box become the law?",
     question="A tip in a box became *the law*?", cta="Next ↓", guess_seconds=0, image="img/wm-lubbock.jpg",
     retention="open-loop")

# ============================================================ 6 · THE LAW ==============================
beat(6, "chapter_title",
     "In 1871, Parliament passes the Bank Holidays Act. In England, Wales and Ireland, it names four new days off.",
     number=6, total=8, title="The law that made it *official*", kicker="WESTMINSTER · 1871",
     image="img/wm-lubbock.jpg", source=WBA)
beat(6, "kinetic_words",
     "Easter Monday. Whit Monday. The first Monday in August. And December 26th, if it's a weekday.",
     text="Four new days off. / *One: 26 December.*", image="img/wm-lubbock.jpg", style="replace", source=WBA)
beat(6, "name_tag",
     "The man behind it was a banker and MP, Sir John Lubbock.",
     name="Sir John Lubbock", role="Banker and MP; introduced the Act", badge="1871", image="img/wm-lubbock.jpg",
     at="Lubbock.", source=WBA)
beat(6, "kinetic_words",
     "People were so struck by the new holidays that some nicknamed them St Lubbock's Days.",
     text="*'St Lubbock's Days'*", image="img/wm-lubbock.jpg", size=150, cine_transition="punch", source=WBA)
vp(6, "Even today, the law doesn't use the name. The 1971 Act just says: twenty-sixth December, if it be not a Sunday.",
   "img/wm-lubbock.jpg", "No mention of *'Boxing Day'*", look="noir-doc", motion="zoom-in", retention="twist", source=WBD)
beat(6, "map_pin",
     "In South Africa, the day was renamed in 1994. It's now called the Day of Goodwill.",
     place="South Africa", region="Day of Goodwill", lat=-30.5595, lon=22.9375, zoom=2,
     fact="Renamed *Day of Goodwill* in 1994", pin_at="South Africa", eyebrow="26 DECEMBER", image="img/wm-gombey.jpg",
     source=WBD)
vp(6, "In Bermuda, costumed Gombey dancers parade on the day, in a tradition believed to go back to the eighteenth century.",
   "img/wm-gombey.jpg", "Bermuda's *Gombey dancers*", look="vibrant-hook", motion="pan-right", source=WBD)
vp(6, "And in the United States? In 1996, Massachusetts governor William Weld declared it Boxing Day, after a campaign by British citizens. Not a day off, though.",
   "img/wm-mass.jpg", "Massachusetts, *1996*", look="warm-essay", motion="zoom-out", source=WBD)
beat(6, "question_hook",
     "But in Ireland, December 26th is something else entirely. And it involves a very small bird.",
     question="A *very small bird*?", cta="Next ↓", guess_seconds=0, image="img/wm-wren.jpg", retention="open-loop")

# ============================================================ 7 · THE BIRD THEY HUNTED =================
beat(7, "chapter_title",
     "In most of Ireland, December 26th is Saint Stephen's Day. And for centuries, it was also Wren Day.",
     number=7, total=8, title="The bird *they hunted*", kicker="IRELAND AND THE ISLE OF MAN",
     image="img/wm-wren.jpg", source=f"{WWD}; {WBD}")
vp(7, "The wren is a very small bird. And in this tradition, it was called the king of the birds.",
   "img/wm-wren.jpg", "The *king* of the birds", look="vibrant-hook", motion="zoom-in", source=WWD)
beat(7, "kinetic_words",
     "On Saint Stephen's Day, groups of men and boys would beat the hedges and try to bring one down. Whoever killed it was believed to have good luck for a year.",
     text="Kill the wren. / *A year of luck.*", image="img/wm-wren.jpg", style="replace", cine_transition="cut",
     source=WWD)
vp(7, "The wren was fixed to a pole of holly and ivy, and paraded door to door by the Wrenboys, in straw masks, singing for money, food and drink.",
   "img/wm-wrenboys.jpg", "The *Wrenboys*", look="warm-essay", motion="pan-left", source=WWD)
beat(7, "kinetic_words",
     "At the end of the day, the wren was buried. Sometimes with a funeral. (pause)",
     text="Buried. / *With a funeral.*", image="img/wm-wrenboys.jpg", size=140, retention="silence", source=WWD)
beat(7, "but_wait",
     "But why a wren? This is where the legends begin. And I'll say it plainly: they're legends.",
     sub="Why *a wren*? Legends.", at="legends.", image="img/wm-wren.jpg", retention="open-loop", source=WWD)
beat(7, "kinetic_words",
     "One says the wren woke the guards when Saint Stephen tried to escape. Another, that it betrayed an Irish ambush. A Manx tale says it was a fairy in disguise.",
     text="Woke the guards. / Betrayed an ambush. / *A fairy in disguise.*", image="img/wm-wren.jpg", style="replace",
     source=WWD)
vp(7, "Folklorist Edward Armstrong said the stories were so many and so inconsistent, the real origin had been forgotten.",
   "img/wm-wrenboys.jpg", "So many stories. *Origin forgotten.*", look="noir-doc", motion="zoom-out", retention="honesty", source=WWD)
beat(7, "kinetic_words",
     "Many scholars suspect something far older: a midwinter ritual from before Christianity. But that's an educated guess, not proof.",
     text="Older than Christianity? / *A guess.*", image="img/wm-wren.jpg", size=120, style="replace", source=WWD)
beat(7, "stat_counter",
     "Today, the wren is no longer hunted. Groups carry a fake or stuffed one. In Middleton, Suffolk, a revived wren hunt has run every Boxing Day since 1994.",
     prefix="19", value="94", label="year the wren hunt was revived in Middleton, Suffolk", eyebrow="THE REVIVAL",
     count_at="1994.", color="accent", image="img/wm-wrenboys.jpg", source=WWD)
vp(7, "In Dingle, in County Kerry, Wrenboys still parade, and the money they collect goes to charity or to a town dance.",
   "img/wm-wrenboys.jpg", "Dingle, *still going*", look="vibrant-hook", motion="pan-right", source=WWD)
beat(7, "kinetic_words",
     "Costumed groups, door to door, collecting a little something. Is it linked to the Christmas box? Nobody can prove it. But the shape is familiar.",
     text="Door to door. / *A little something.*", image="img/wm-wrenboys.jpg", size=120, style="replace",
     retention="callback", source=f"{WWD}; {WIL}")

# ============================================================ 8 · THE BOXING DAY WE KNOW ===============
beat(8, "chapter_title",
     "Now, back to the Boxing Day we know. Because over the last century, it got another job.",
     number=8, total=8, title="The Boxing Day *we know*", kicker="TODAY", image="img/wm-hobart.jpg", source=WBD)
vp(8, "In Britain, Canada, Australia and New Zealand, it's now a shopping day. In 2009, one estimate said up to twelve million shoppers hit the UK sales.",
   "img/wm-shoppers.jpg", "The *sales*", look="vibrant-hook", motion="zoom-out", source=WBD)
beat(8, "stat_counter",
     "Twelve million. For one day.",
     value="12", suffix="M", label="UK shoppers at the sales (one 2009 estimate, 'up to')", eyebrow="BOXING DAY, 2009",
     count_at="Twelve", color="accent", image="img/wm-shoppers.jpg", source=WBD)
beat(8, "kinetic_words",
     "But Black Friday has taken a bite. In 2015, UK retail sales in November beat December for the first time.",
     text="2015: *November beat December*", image="img/wm-shoppers.jpg", style="replace", cine_transition="punch",
     retention="twist", source=WBD)
vp(8, "And sport took over the rest. In Sydney, a fleet of yachts sets off for Hobart. The race has run since 1945.",
   "img/wm-hobart.jpg", "Sydney to Hobart, *since 1945*", look="vibrant-hook", motion="pan-right", source="Wikipedia: Sydney to Hobart Yacht Race")
beat(8, "stat_counter", "Since 1980, Australia has opened a Test cricket match at the Melbourne Cricket Ground on the day.",
     prefix="19", value="80", label="year the MCG Boxing Day Test became a formal tradition", eyebrow="THE BOXING DAY TEST",
     count_at="1980,", color="accent", image="img/wm-mcg.jpg", source=WBD)
vp(8, "In Britain, hunts hold meets, and football plays a full programme. Originally, local derbies, so fans didn't travel far.",
   "img/wm-hunt.jpg", "Hunts. *Football.* Derbies.", motion="pan-left", source=WBD)
beat(8, "kinetic_words",
     "And, of course, the leftovers. In the UK, it's common to eat the Christmas turkey again, in a sandwich or a curry.",
     text="The *turkey sandwich*", image="img/wm-hunt.jpg", size=140, cine_transition="cut", source=WBD)
beat(8, "bad_vs_good",
     "So here's the honest answer. Not boxes you throw away. Boxes you give: tips for the people who served you, and alms for the poor.",
     bad="Boxes you *throw away*", good="Boxes you *give*", bad_label="The myth", good_label="The history",
     bad_at="away.", good_at="give:", title="Myth vs history", retention="payoff", source=f"{SNO}; {GUA}; {BRI}")
vp(8, "Nobody can say exactly when the name was born. The earliest use we know is 1743. The best-supported idea: a tip in a box, collected the day after Christmas.",
   "img/wm-pepys.jpg", "Nobody knows *exactly*", look="noir-doc", motion="zoom-in", retention="honesty", source=f"{WIL}; {PEP}; {WBD}")
beat(8, "chapter_overview",
     "The myth, the box, the church, the courtroom, the law, and a bird. Every century gave the day a new job.",
     mode="complete", title="Day *explained*", eyebrow="THE REAL STORY",
     reveal_words=["myth", "box", "church", "courtroom", "law", "bird"], retention="callback")
beat(8, "question_hook",
     "So, your verdict. The apprentice's box, the church alms box, or something else? Tell me in the comments.",
     question="Your *verdict*?", options=["Apprentice's box", "Church alms box", "Something else"],
     cta="Tell me in the comments", guess_seconds=0, image="img/wm-pepys.jpg", retention="comment-question")
beat(8, "end_screen",
     "Next time: another thing we were told that's not quite true. Subscribe so you don't miss it.",
     question="Next: *not quite true*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "Alcohol Was Banned. Here's Why It Backfired.", "image": "img/wm-apprentice.jpg"},
             {"title": "Christmas Was Banned. Here's Why It Backfired.", "image": "img/wm-yule.jpg"}],
     image="img/wm-wren.jpg", retention="tease")
