# -*- coding: utf-8 -*-
"""The 12 Days of Christmas "secret code" myth (English channel, history/facts) — SOURCE OF THE NARRATION.

Native English script for the Christmas week 2026. Facts: only F1-F40 of ../FACT-AUDIT.md (sources opened 2026-12-17).
Contested claims and legends are said as such ("one theory", "the legend says", "a guess").

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · THE SECRET CODE", "short": "Cold open", "image": "img/wm-score.jpg"},
    {"title": "THE STORY YOU'VE HEARD", "short": "The code", "image": "img/wm-eliz.jpg"},
    {"title": "WHERE THE CODE CRACKS", "short": "The cracks", "image": "img/wm-priest.jpg"},
    {"title": "THE PARTY GAME", "short": "The game", "image": "img/wm-cake.jpg"},
    {"title": "THE FRENCH CLUE", "short": "French clue", "image": "img/wm-partridge.jpg"},
    {"title": "THE REAL NUMBER SONG", "short": "A New Dial", "image": "img/wm-puritan.jpg"},
    {"title": "THE SONG WE SING", "short": "Austin", "image": "img/wm-kidson.jpg"},
    {"title": "THE PRICE TAG", "short": "Price tag", "image": "img/wm-swan.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


def vp(act, say, photo, text, look="warm-essay", motion="zoom-in", font="documentary-clean", pos="lower", **f):
    beat(act, "viral_podcast", say, photo=photo, visual_look=look, motion=motion, font_style=font,
         text=text, text_position=pos, **f)


SNO = "Snopes: The Twelve Days of Christmas"
WSG = "Wikipedia: The Twelve Days of Christmas (song)"
NCR = "National Catholic Register (S. Mann, 2017)"
CCA = "Christmas Carols Appreciation Society: Twelve Days"
HMD = "History Myths Debunked (M. Miley), Myth 102"
PNC = "PNC Christmas Price Index 2026 (press release, 1 Dec 2026)"
PNW = "pncchristmaspriceindex.com"


# ============================================================ 1 · COLD OPEN (hook <= 40 s) =============
vp(1, "You've probably heard that The Twelve Days of Christmas was a secret code, written by persecuted Catholics. It's a beautiful story. And it has a problem.",
   "img/wm-priest.jpg", "A *secret code?*", look="vibrant-hook", motion="zoom-in", font="cinema-impact", pos="upper-side",
   cine_slam=[{"word": "problem.", "text": "PROBLEM", "size": 130, "color": "white", "hold": 0.5}],
   retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=f"{SNO}; {WSG}")
beat(1, "kinetic_words", "The earliest version anyone can trace is from the nineteen seventies. (pause)",
     text="First traced: *the 1970s.*", image="img/wm-score.jpg", size=150, retention="silence",
     sfx=[{"type": "vinyl-stop", "word": "seventies."}], source=f"{WSG}; {CCA}")
vp(1, "The real story has a party game, a very French partridge, and a price tag of over two hundred thousand dollars.",
   "img/wm-cake.jpg", "A game. A partridge. *A price tag.*", look="noir-doc", motion="push-drift", font="cinema-impact",
   cine_slam=[{"word": "price", "text": "$223,602", "size": 130, "hold": 0.5}], source=f"{WSG}; {PNC}")
beat(1, "question_hook",
     "Stay, and I'll show you what the song really is.",
     question="What is the song *really*?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-mirth.jpg", retention="payoff-promise", cine_tease="really is")
beat(1, "chapter_overview",
     "Here's the route. The code, the cracks, the game, the French clue, the song, and the price.",
     mode="overview", title="The *route*", eyebrow="THE REAL STORY",
     reveal_words=["code", "cracks", "game", "French", "song", "price"])

# ============================================================ 2 · THE STORY YOU'VE HEARD ===============
beat(2, "chapter_title",
     "First, the story itself. Because it's a good one, and it deserves a fair hearing.",
     number=2, total=8, title="The story *you've heard*", kicker="THE POPULAR CLAIM",
     subtitle="A Christmas song that hides a catechism", image="img/wm-eliz.jpg", source=SNO)
vp(2, "The setting is England after the Reformation. From the reign of Elizabeth the First until 1829, practising Catholicism was restricted by law. Catholics really were persecuted. That part is true.",
   "img/wm-eliz.jpg", "Catholics *were* persecuted", look="warm-essay", motion="pan-right", source=f"{SNO}; {NCR}")
vp(2, "The claim says Catholic parents couldn't teach their children openly. So, the story goes, they hid the faith inside a Christmas song.",
   "img/wm-priest.jpg", "Faith, *hidden in a song*", look="noir-doc", motion="zoom-in", source=f"{SNO}; {WSG}")
beat(2, "kinetic_words",
     "A partridge is Jesus. Two turtle doves, the Old and New Testaments. Four calling birds, the Gospels. Ten lords, the Ten Commandments.",
     text="Partridge = *Jesus* / Lords = *Commandments*", image="img/wm-partridge.jpg", style="replace", source=f"{SNO}")
beat(2, "true_false",
     "Quick one. True or false? A document from the 1500s or 1600s explains this code. Three, two, one... False. Nobody has ever produced one.",
     statement="A *16th-century document* explains the code", verdict="false", verdict_at="False.", guess_seconds=3,
     explanation="*No documentary evidence.* Not one.", image="img/wm-eliz.jpg", retention="re-hook", source=f"{SNO}; {WSG}; {CCA}")
beat(2, "name_tag",
     "So where did it come from? In 1979, a Canadian hymnologist named Hugh McKellar floated the idea in a short article.",
     name="Hugh D. McKellar", role="Canadian hymnologist, 1979 article", badge="1979",
     image="img/wm-score.jpg", at="McKellar", source=WSG)
beat(2, "kinetic_words",
     "He offered no evidence. By his own account, it was what the song's symbols had suggested to him.",
     text="No evidence. / *Just a feeling.*", image="img/wm-score.jpg", style="replace", source=f"{WSG}; {HMD}")
beat(2, "kinetic_words", "Nineteen seventy-nine. Not fifteen seventy-nine.", text="1979. / *Not 1579.*", image="img/wm-eliz.jpg", size=150, style="replace", cine_transition="cut", retention="twist", source=WSG)
beat(2, "question_hook",
     "Three years later, a priest picked it up. And his story has a very strange ending.",
     question="A *strange ending*?", cta="Next ↓", guess_seconds=0, image="img/wm-priest.jpg", retention="open-loop")

# ============================================================ 3 · WHERE THE CODE CRACKS ================
beat(3, "chapter_title",
     "In 1982, Father Hal Stockert wrote it up. His essay went online in 1995, and that's when the code went everywhere.",
     number=3, total=8, title="Where the code *cracks*", kicker="1982 · 1995 · 1999",
     image="img/wm-priest.jpg", source=f"{WSG}; {SNO}")
vp(3, "Stockert said he'd found the information in old Latin letters from Irish priests, mentioned only as an aside. So people asked him for the references.",
   "img/wm-priest.jpg", "Where are *the letters?*", look="noir-doc", motion="zoom-in", source=SNO)
beat(3, "quote_cinematic",
     "In 1999, he told a journalist: all of my notes were ruined when our church had a plumbing leak and the basement flooded.",
     quote="All of my notes were ruined when our church had *a plumbing leak.*", author="Fr. Hal Stockert",
     role="To columnist Terry Mattingly, 1999 (quoted by Snopes)", year="1999", image="img/wm-priest.jpg", source=SNO)
beat(3, "kinetic_words",
     "And his article? On a floppy disk so old, he said, nobody has a machine that can read it.",
     text="The article? / *An unreadable floppy disk.*", image="img/wm-priest.jpg", size=120, style="replace",
     cine_transition="punch", source=SNO)
beat(3, "kinetic_words", "No letters. No notes. No proof.", text="No letters. No notes. / *No proof.*", image="img/wm-priest.jpg", size=130, style="replace", retention="silence", source=SNO)
beat(3, "but_wait",
     "But wait. Forget the missing proof. Does the code even work?",
     sub="Does the code *even work?*", at="wait", image="img/wm-priest.jpg", retention="open-loop", source=SNO)
vp(3, "Not the Ten Commandments. Not the Gospels. Not creation. Protestants believed all of that too. None of it would tell a Catholic from an Anglican.",
   "img/wm-eliz.jpg", "Nothing *distinctly Catholic*", look="noir-doc", motion="zoom-out", font="cinema-impact", source=f"{SNO}; {NCR}")
vp(3, "The clearest difference was the sacraments. Catholics counted seven. The Church of England, two. Yet in many versions of the code, the seven swans are gifts of the Holy Spirit, with a list that isn't even the traditional Catholic one.",
   "img/wm-swan.jpg", "Seven swans. *Wrong list?*", look="warm-essay", motion="pan-left", retention="surprise", source=NCR)
beat(3, "kinetic_words",
     "And the code changes with every telling. Four calling birds are the Gospels, or four prophets, or four horsemen. Five rings are the Bible's first books, or the rosary.",
     text="Same gift. / *Different meanings.*", image="img/wm-pheasant.jpg", size=130, style="replace", source=SNO)
vp(3, "And English Catholics did have real tools. Missionary priests, and catechisms and prayer books printed and passed around in secret. They didn't need a party song.",
   "img/wm-priest.jpg", "They had *real* books", look="noir-doc", motion="pan-right", source=NCR)
beat(3, "kinetic_words",
     "So the verdict on the code: a legend. A modern one. Lovely, but unproven.",
     text="A *modern* legend", image="img/wm-score.jpg", size=150, cine_transition="cut", retention="twist", source=f"{SNO}; {NCR}; {CCA}")
beat(3, "question_hook",
     "So if it isn't a catechism, what is it? The first clue is in a children's book from the 1700s.",
     question="What is it, *then?*", cta="Next ↓", guess_seconds=0, image="img/wm-mirth.jpg", retention="open-loop")

# ============================================================ 4 · THE PARTY GAME =======================
beat(4, "chapter_title",
     "The earliest known printing is a small illustrated children's book, published in London around 1780. It's called Mirth Without Mischief.",
     number=4, total=8, title="The party *game*", kicker="LONDON · ABOUT 1780",
     image="img/wm-mirth.jpg", source=f"{WSG}; {NCR}")
vp(4, "The song is in there under a longer title: The Twelve Days of Christmas, sung at King Pepin's Ball.",
   "img/wm-mirth.jpg", "King *Pepin's* Ball", look="warm-essay", motion="drift-up", source=NCR)
beat(4, "kinetic_words",
     "And it isn't presented as a carol. It's a game. A game of memory, and forfeits.",
     text="Not a carol. / *A game.*", image="img/wm-party.jpg", style="replace", cine_transition="cut", source=f"{WSG}; {NCR}; {CCA}")
vp(4, "Here's how it worked. The leader recites the first verse. Everyone repeats it. The leader adds the second day, everyone repeats that, and on it goes.",
   "img/wm-party.jpg", "Say it. *Repeat it.* Add one.", look="warm-essay", motion="pan-right", source=f"{WSG}")
beat(4, "kinetic_words",
     "Make a mistake, and you pay a forfeit. Sometimes a small object. Sometimes a kiss, or a sweet.",
     text="Mistake *= forfeit*", image="img/wm-cake.jpg", style="replace", source=f"{WSG}; {NCR}; {HMD}")
vp(4, "The game belonged to Twelfth Night, the last big night of Christmas, played before supper, with mince pies and Twelfth cake.",
   "img/wm-cake.jpg", "Twelfth Night, *Twelfth cake*", look="vibrant-hook", motion="zoom-out", source=f"{WSG}")
vp(4, "Kisses and sweets as forfeits. Imagine that at a modern dinner party.", "img/wm-cake2.jpg", "Pay *in kisses*", look="vibrant-hook", motion="pan-left", source=f"{WSG}; {NCR}")
beat(4, "quote_cinematic",
     "A man remembering Newcastle in the 1840s described it. By the twelfth day, the whole circle joined in with stentorian noise and wonderful enjoyment.",
     quote="The whole circle were joining in with *stentorian noise* and wonderful enjoyment.", author="Scott, 1892",
     role="Remembering Christmas in Newcastle, about 1844", year="1892", image="img/wm-party.jpg", source=WSG)
vp(4, "And the gifts weren't fixed. In an 1864 short story, the fourth day brings four ducks quacking, and the fifth, five hares running.",
   "img/wm-hen.jpg", "Ducks quacking. *Hares running.*", look="warm-essay", motion="pan-left", retention="surprise", source=WSG)
beat(4, "but_wait",
     "But wait. Printed around 1780 doesn't mean invented around 1780. Where did the game come from?",
     sub="Where did *the game* come from?", at="wait", image="img/wm-mirth.jpg", retention="open-loop", source=f"{WSG}; {SNO}")
beat(4, "question_hook", "For that, we have to cross the Channel.",
     question="Cross *the Channel?*", cta="Next ↓", guess_seconds=0, image="img/wm-partridge.jpg", retention="open-loop")

# ============================================================ 5 · THE FRENCH CLUE ======================
beat(5, "chapter_title",
     "In France, folklorists recorded counting songs with a very familiar shape. One is called Les Douze Mois, the Twelve Months. Another is nicknamed La Perdriole, the partridge.",
     number=5, total=8, title="The French *clue*", kicker="FRANCE · 1856",
     image="img/wm-partridge.jpg", source=WSG)
beat(5, "map_pin",
     "One was published in 1856, from French Flanders, near the Pas de Calais.",
     place="French Flanders", region="Pas de Calais", lat=50.7, lon=2.4, zoom=4,
     fact="A *partridge* song, printed 1856", pin_at="Flanders,", eyebrow="THE FRENCH VERSIONS", image="img/wm-partridge.jpg",
     source=WSG)
vp(5, "In French, a partridge is a perdrix. And in 1867, an antiquarian suggested that the English pear tree began as a mishearing of that word.",
   "img/wm-partridge.jpg", "*Perdrix* becomes pear tree?", look="warm-essay", motion="zoom-in", source=WSG)
beat(5, "kinetic_words",
     "That's a guess. A clever one. But a guess.",
     text="A clever *guess.*", image="img/wm-partridge.jpg", size=150, cine_transition="cut", retention="honesty", source=WSG)
vp(5, "Another hint. The French red-legged partridge, the kind that perches in trees, wasn't successfully introduced into England until about 1770. Peter and Iona Opie thought that pointed to France.",
   "img/wm-partridge.jpg", "A *French* partridge", look="noir-doc", motion="pan-right", source=WSG)
vp(5, "Cousins turn up across northern Europe. Scotland has The Yule Days, with thirteen days. The Faroe Islands count sheep and cows. A Swedish one ends with twelve churches.",
   "img/wm-goose.jpg", "Cousins *across Europe*", look="warm-essay", motion="pan-left", source=f"{WSG}; {CCA}")
beat(5, "true_false",
     "True or false? The four calling birds were always calling birds. Three, two, one... False. In 1780, they were colly birds. Colly meant coal-black. So, blackbirds.",
     statement="The birds were always *calling birds*", verdict="false", verdict_at="False.", guess_seconds=3,
     explanation="*Colly* birds: coal-black. Blackbirds.", image="img/wm-blackbird.jpg", retention="re-hook", source=f"{WSG}; {SNO}")
vp(5, "And five gold rings? Some writers say they were ring-necked pheasants, so the first seven gifts are all birds. Popular idea. But the 1780 book has a picture of rings you wear.",
   "img/wm-pheasant.jpg", "Rings, or *pheasants?*", look="warm-essay", motion="zoom-out", retention="honesty", source=f"{WSG}; {SNO}")
beat(5, "kinetic_words", "Rings you wear, or birds you hunt? Nobody knows for sure.", text="Rings or birds? / *Nobody knows.*", image="img/wm-pheasant.jpg", size=130, style="replace", retention="honesty", source=f"{WSG}; {SNO}")
beat(5, "question_hook",
     "Here's the twist. There really was a religious number song from the same period. It just isn't this one.",
     question="A *real* religious number song?", cta="Next ↓", guess_seconds=0, image="img/wm-puritan.jpg", retention="open-loop")

# ============================================================ 6 · THE REAL NUMBER SONG =================
beat(6, "chapter_title",
     "It's called A New Dial. It dates to at least 1625, and it really does attach meanings to numbers.",
     number=6, total=8, title="The real *number song*", kicker="ENGLAND · BY 1625",
     image="img/wm-puritan.jpg", source=SNO)
beat(6, "quote_cinematic",
     "It's a question-and-answer song. What are they which are but two? Two testaments, the old and new.",
     quote="What are they which are but two? *Two testaments,* the old and new.", author="A New Dial",
     role="Christmas song, dated to at least 1625 (as quoted by Snopes)", year="1625", image="img/wm-puritan.jpg", source=SNO)
vp(6, "But look closer. Five is the five senses. Seven is the seven liberal arts. Nine is the nine Muses, from Greek myth. A mix of Christian and classical ideas.",
   "img/wm-puritan.jpg", "Senses. Arts. *Muses.*", look="warm-essay", motion="pan-right", source=SNO)
beat(6, "kinetic_words",
     "No gifts. No partridge. And nothing to suggest a hidden catechism.",
     text="No gifts. No partridge. / *No hidden code.*", image="img/wm-puritan.jpg", style="replace", source=SNO)
vp(6, "Meanwhile, in the mid-1600s, the Puritans banned Christmas celebrations for everyone. We covered that in Banned and Backfired.",
   "img/wm-puritan.jpg", "Christmas, *banned*", look="vibrant-hook", motion="pan-left", source=SNO)
beat(6, "timeline_track",
     "The paper trail: 1625, a question-and-answer song. About 1780, the game in a children's book. 1842, Halliwell prints it again. And 1909, the version we sing.",
     eyebrow="THE PAPER TRAIL", title="*Four* clues", current=0,
     events=[{"date": "1625", "title": "A New Dial", "text": "Q and A", "at": "1625,"},
             {"date": "1780", "title": "Mirth Without Mischief", "text": "The game", "at": "1780,"},
             {"date": "1842", "title": "Halliwell", "text": "Printed again", "at": "1842,"},
             {"date": "1909", "title": "Austin", "text": "The tune", "at": "1909,"}],
     source=f"{SNO}; {WSG}")
beat(6, "question_hook", "So who gave us the tune you're humming right now?",
     question="Who wrote *the tune?*", cta="Next ↓", guess_seconds=0, image="img/wm-kidson.jpg", retention="open-loop")

# ============================================================ 7 · THE SONG WE SING =====================
beat(7, "chapter_title",
     "The melody most of us know is surprisingly recent. It comes from an English baritone and composer, Frederic Austin.",
     number=7, total=8, title="The song *we sing*", kicker="ENGLAND · 1905 TO 1909",
     image="img/wm-kidson.jpg", source=WSG)
beat(7, "name_tag",
     "Austin sang his arrangement in concerts from 1905. The publisher Novello printed it in 1909.",
     name="Frederic Austin", role="Baritone and composer", badge="1909", image="img/wm-score.jpg", at="Austin", source=WSG)
beat(7, "quote_cinematic",
     "In a later footnote, he explained where it came from: his own childhood. I have recorded both to the best of my recollection.",
     quote="I have not met with the tune of it elsewhere... recorded both *to the best of my recollection.*",
     author="Frederic Austin", role="Footnote to the 1955 reprint of his setting", year="1955", image="img/wm-score.jpg", source=WSG)
beat(7, "kinetic_words",
     "Austin's version added the 'On' at the start of each verse. And it gave us calling birds.",
     text="'On the first day...' / *Calling birds.*", image="img/wm-blackbird.jpg", style="replace", source=WSG)
beat(7, "name_tag", "Before Austin, folk collectors had already written down other tunes. In 1905, Cecil Sharp published two different ones from Somerset.", name="Cecil Sharp", role="Folk-song collector, Somerset, 1905", badge="1905", image="img/wm-sharp.jpg", at="Sharp", source=WSG)
vp(7, "Several later song books credit him with the music for 'five gold rings'. That's the bit everyone belts out.",
   "img/wm-score.jpg", "The *five gold rings* tune", look="vibrant-hook", motion="pan-right", source=WSG)
beat(7, "stat_counter",
     "And in 1961, a recording by Mitch Miller and the Gang helped turn 'gold rings' into 'golden rings', especially in North America.",
     prefix="19", value="61", label="year of the Mitch Miller recording linked to 'golden rings'", eyebrow="GOLD BECOMES GOLDEN",
     count_at="1961,", color="accent", image="img/wm-score.jpg", source=WSG)
beat(7, "stat_counter",
     "Now count the gifts. Add up every one, every time it repeats, and by the twelfth day True Love has sent three hundred and sixty-four.",
     value="364", label="gifts by the twelfth day, if every repeat counts", eyebrow="THE MATHS",
     count_at="three", color="accent", image="img/wm-hen.jpg", source=f"{WSG}; {PNC}")
beat(7, "question_hook",
     "And someone, every year, actually prices them all.",
     question="Priced... *all of them?*", cta="Next ↓", guess_seconds=0, image="img/wm-swan.jpg", retention="open-loop")

# ============================================================ 8 · THE PRICE TAG ========================
beat(8, "chapter_title",
     "Since 1984, PNC Bank has priced the gifts every year. They call it the Christmas Price Index.",
     number=8, total=8, title="The price *tag*", kicker="PNC · 2026", image="img/wm-swan.jpg", source=f"{WSG}; {PNC}")
beat(8, "stat_counter",
     "This year, one of each gift costs fifty-two thousand, nine hundred and eighty-three dollars. Up two point seven percent.",
     prefix="$", value="53", suffix="K", label="$52,983.24 for one of each gift in 2026 (PNC, up 2.7%)", eyebrow="THE 2026 PRICE",
     count_at="fifty-two", color="accent", image="img/wm-swan.jpg", source=PNC)
vp(8, "The priciest gift? Ten lords a-leaping, at seventeen thousand dollars. Seven swans come next, at about thirteen thousand four hundred.",
   "img/wm-swan.jpg", "Lords: *$17,000*", look="vibrant-hook", motion="pan-right", source=f"{PNC}; {PNW}")
beat(8, "kinetic_words",
     "The cheapest of the twelve gifts? Eight maids a-milking, at about one hundred and fifty-six dollars.",
     text="Maids: *$156*", image="img/wm-milk.jpg", size=150, style="replace", cine_transition="cut", source=PNC)
vp(8, "And inside the very first gift, the partridge costs just over twenty dollars. It's the pear tree that costs four hundred and ten.",
   "img/wm-partridge.jpg", "Partridge *$20*. Tree *$410*.", look="warm-essay", motion="zoom-in", retention="surprise", source=f"{PNC}; {PNW}")
beat(8, "kinetic_words",
     "Five gold rings: sixteen hundred and fifty dollars, unchanged this year. The drummers got the biggest raise, eight point four percent.",
     text="Drummers: *+8.4%*", image="img/wm-pheasant.jpg", size=140, style="replace", source=PNC)
beat(8, "stat_counter",
     "And buy all three hundred and sixty-four gifts? Two hundred twenty-three thousand, six hundred and three dollars.",
     prefix="$223,", value="603", label="the 'True Cost of Christmas': every gift, every repeat (PNC, 2026)", eyebrow="ALL 364 GIFTS",
     count_at="Two", color="accent", image="img/wm-hen.jpg", source=PNC)
vp(8, "Remember, those are PNC's own figures, a tongue-in-cheek index, not an official statistic.",
   "img/wm-dove.jpg", "A *playful* index", look="warm-essay", motion="pan-left", retention="honesty", source=f"{WSG}; {PNC}")
vp(8, "One last twist. Most of us sing it before Christmas. But the twelve days start on Christmas Day, and end on January fifth, Twelfth Night.",
   "img/wm-cake2.jpg", "25 Dec to *5 Jan*", look="vibrant-hook", motion="zoom-out", retention="twist", source=f"{WSG}; {SNO}")
beat(8, "kinetic_words", "Twelve days. One legend. One real story.", text="Twelve days. / *One real story.*", image="img/wm-cake2.jpg", size=140, style="replace", cine_transition="punch", source=SNO)
beat(8, "bad_vs_good",
     "So here's the honest answer. Not a secret code. A party game, with forfeits, that people sang for fun.",
     bad="A *secret code*", good="A *party game*", bad_label="The legend", good_label="The history",
     bad_at="code.", good_at="game,", title="Legend vs history", retention="payoff", source=f"{SNO}; {WSG}; {CCA}")
beat(8, "chapter_overview",
     "The code, the cracks, the game, the French clue, the song, and the price tag. One legend, one real story.",
     mode="complete", title="Song *explained*", eyebrow="THE REAL STORY",
     reveal_words=["code", "cracks", "game", "French", "song", "price"], retention="callback")
beat(8, "question_hook",
     "So, your turn. Had you heard the secret code story? And which gift would you want? Tell me in the comments.",
     question="Which gift *would you want?*", options=["Partridge", "Five gold rings", "Twelve drummers"],
     cta="Tell me in the comments", guess_seconds=0, image="img/wm-cake.jpg", retention="comment-question")
beat(8, "end_screen",
     "Next time: another thing we were told that's not quite true. Subscribe so you don't miss it.",
     question="Next: *not quite true*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "Christmas Was Banned. Here's Why It Backfired.", "image": "img/wm-puritan.jpg"},
             {"title": "Why Is It Called Boxing Day? The Real Story", "image": "img/wm-party.jpg"}],
     image="img/wm-cake.jpg", retention="tease")
