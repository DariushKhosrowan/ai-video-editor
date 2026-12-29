# -*- coding: utf-8 -*-
"""Banned Christmas (English channel version) — SOURCE OF THE NARRATION.

Native English script (not a translation of the Persian Video #3). Facts: only F1–F27 + F9b of
../gemini/verified-facts.md (see ../FACT-AUDIT.md). Narration drafted with Gemini (gemini/01-*, 02-*), fact-checked
and merged by hand (gemini/02-applied.md).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · CHRISTMAS 1647", "short": "Cold open", "image": "img/wm-holly-snow.jpg"},
    {"title": "THE PURITAN WAR ON CHRISTMAS", "short": "England", "image": "img/wm-puritans-between-two-fires.jpg"},
    {"title": "THE FIVE-SHILLING FINE", "short": "Massachusetts", "image": "img/wm-puritans-going-to-church.jpg"},
    {"title": "THE TREE THAT CAME BACK", "short": "Moscow", "image": "img/wm-bezbozhnik-1931.jpg"},
    {"title": "TODAY'S MAP", "short": "Today", "image": "assets/world-map-dark.jpg"},
    {"title": "THE FORBIDDEN BRAIN", "short": "Your brain", "image": "img/wm-vinyl-records.jpg"},
    {"title": "BANNING ANYTHING TODAY", "short": "Today's bans", "image": "img/wm-vindication-father-christmas.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "London, Christmas 1647. The Lord Mayor and veteran soldiers are tearing holly and ivy off the streets.",
     photo="img/wm-holly-snow.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="London · Christmas *1647*", text_position="upper-side",
     shot={"from": {"x": 58, "y": 40, "z": 2.0}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "tearing", "text": "BANNED.", "size": 160, "color": "white", "hold": 0.6}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}, {"type": "paper-tear", "word": "tearing"}],
     source="The Conversation, M. Bennett, 13 Nov 2020 (London 1647: holly and ivy pulled down, veteran regiments)")
beat(1, "kinetic_words",
     "Christmas is now illegal. No feast, no church service, not even a green branch on your door.",
     text="Christmas = *a crime* / not even a *green branch*", image="img/wm-holly-snow.jpg", cine_transition="punch",
     source="Ordinance of June 1647 (British History Online); Historia Magazine, 23 Dec 2021")
beat(1, "viral_podcast",
     "In Canterbury, the town crier orders every shop open on Christmas Day.",
     photo="img/wm-canterbury-westgate.jpg", visual_look="noir-doc", motion="pan-left", font_style="viral-sans",
     text="Shops? *Must open.*", text_position="lower",
     sfx=[{"type": "bell-notify", "word": "crier"}],
     source="University of Portsmouth, F. McCall, 13 Dec 2023 (Canterbury, 22 Dec 1647)")
beat(1, "viral_podcast",
     "The crowd throws the goods into the street and knocks the mayor down.",
     photo="img/wm-mob-football.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="The mayor? *Knocked down.*", text_position="upper-side",
     cine_slam=[{"word": "down", "text": "RIOT.", "size": 160, "hold": 0.5}],
     source="University of Portsmouth (McCall 2023); The Conversation (Bennett 2020)")
beat(1, "viral_podcast",
     "And then somebody brings out a football.",
     photo="img/wm-mob-football.jpg", visual_look="vibrant-hook", motion="zoom-out", font_style="cinema-impact",
     text="And then… *football.*", text_position="center",
     cine_slam=[{"word": "football", "text": "FOOTBALL!", "size": 170, "hold": 0.5}],
     sfx=[{"type": "vine-boom", "word": "football"}],
     source="University of Portsmouth (McCall 2023): the traditional Christmas football game was played")
beat(1, "kinetic_words",
     "The ban? It backfired. (pause)",
     text="It *backfired*.", size=150, image="img/wm-mob-football.jpg", cine_transition="cut",
     retention="silence", sfx=[{"type": "vinyl-stop", "word": "backfired"}])
beat(1, "question_hook",
     "Why does a banned celebration come back stronger? By the end, a 1966 experiment will show you.",
     question="Why does a ban make it *stronger*?", cta="Stay to the end ↓", guess_seconds=0,
     image="img/wm-christmas-tree-square.jpg", retention="payoff-promise", cine_tease="a 1966 experiment")
# ---- after the hook: roadmap + you-moment
beat(1, "chapter_overview",
     "Here's the route: Puritan England, colonial Massachusetts, Soviet Moscow, today's map, and finally, your own brain.",
     mode="overview", title="The *route*", eyebrow="BANNED CHRISTMAS",
     reveal_words=["England", "Massachusetts", "Moscow", "map", "brain"])
beat(1, "viral_podcast",
     "You know this feeling. The moment someone says don't, a little voice inside you says: now I really want to.",
     photo="img/wm-christmas-tree-square.jpg", visual_look="warm-essay", motion="drift-up", font_style="editorial-essay",
     text="\"Don't.\" → \"Now I *really* want to.\"", text_position="lower", retention="you-moment",
     cine_slam=[{"word": "really", "text": "NOW I WANT IT.", "size": 120, "hold": 0.6}])

# =============================================================== 2 · ENGLAND ====================================
beat(2, "chapter_title",
     "England in the 1640s. A country tearing itself apart in civil war, with a Parliament dominated by Puritans.",
     number=2, total=7, title="The Puritan war on *Christmas*", kicker="ENGLAND · 1647",
     subtitle="When celebrating became a crime", image="img/wm-puritans-between-two-fires.jpg")
beat(2, "parallax_photo",
     "These were strict Protestants. Christmas, they argued, wasn't in the Bible. It was just an excuse for drinking and excess.",
     image="img/wm-puritans-between-two-fires.jpg", focus={"x": 45, "y": 45}, move="push",
     eyebrow="THE PURITANS", title="\"Not in the *Bible*\"",
     subtitle="Painting: Between Two Fires, Francis Davis Millet (public domain)",
     source="Historia Magazine (S. Orme, 23 Dec 2021); History@Portsmouth (F. McCall, 2023)")
beat(2, "timeline_track",
     "Scotland scrapped Christmas in 1640. England dropped the special church services in 1645. Then, in June 1647, Parliament banned Christmas, Easter and Whitsun outright.",
     eyebrow="THE SLOW SQUEEZE", title="From *Scotland* to London", current=3,
     events=[{"date": "1640", "title": "Scotland", "text": "Yule Vacance Act", "at": "Scotland"},
             {"date": "1645", "title": "The Church", "text": "special services dropped", "at": "services"},
             {"date": "1647", "title": "Total ban", "text": "Christmas, Easter, Whitsun", "at": "June"}],
     source="Christmas in Scotland (Wikipedia); Historia Magazine 2021; British History Online, ordinance June 1647")
beat(2, "stat_counter",
     "Scotland's legal ban lasted until 1712. And Christmas Day only became a public holiday there in 1958. Three hundred and eighteen years after 1640.",
     value="318", label="years from Scotland's 1640 ban to a Christmas public holiday (1958)", eyebrow="WAIT, WHAT?",
     context="The legal ban ended in 1712, but the public holiday only came in 1958.",
     count_at="eighteen", color="accent", image="img/wm-holly-snow.jpg",
     source="Historia Magazine 2021; Wikipedia, Christmas in Scotland")
beat(2, "true_false",
     "True or false? Oliver Cromwell banned Christmas. Three, two, one... False! Cromwell was absent from Parliament when the 1647 ban passed.",
     statement="Oliver Cromwell *banned* Christmas", verdict="false", verdict_at="False!", guess_seconds=3,
     explanation="He was *absent from Parliament* when the 1647 ban passed.",
     image="img/wm-cromwell-cooper.jpg", retention="re-hook",
     source="Historia Magazine, S. Orme (Cromwell Museum), 23 Dec 2021")
beat(2, "kinetic_words",
     "As Lord Protector, he just never repealed it. So the law stood. Obedience didn't.",
     text="The law *stood*. / Obedience *didn't*.", image="img/wm-cromwell-cooper.jpg", style="replace",
     source="Historia Magazine, S. Orme, 23 Dec 2021 (took no action to repeal it)")
beat(2, "viral_podcast",
     "One story, told years later by a royalist's son, has Parliament's soldiers attacking a chest of mince pies with swords, shouting: monstrous superstition!",
     photo="img/wm-mince-pies.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Swords vs. *mince pies*", text_position="lower",
     cine_slam=[{"word": "superstition", "text": "\"MONSTROUS SUPERSTITION!\"", "size": 110, "hold": 0.6}],
     source="History@Portsmouth, F. McCall (13 Dec 2023), citing Bodleian MS J. Walker C5")
beat(2, "map_pin",
     "In Norwich, the mayor couldn't allow Christmas in public. So he did the next best thing: he looked the other way.",
     place="Norwich", region="England", lat=52.63, lon=1.30, zoom=3,
     fact="The mayor *ignored* the illegal Christmas parties (1647).", pin_at="Norwich",
     image="img/wm-canterbury-westgate.jpg", eyebrow="1647",
     source="The Conversation, M. Bennett (13 Nov 2020)")
beat(2, "viral_podcast",
     "Even Parliament's own famous general got caught. Sir Thomas Fairfax, fined for allowing Christmas plays in his house. Guess how much?",
     photo="img/wm-puritans-between-two-fires.jpg", visual_look="noir-doc", motion="zoom-out", font_style="documentary-clean",
     text="Sir Thomas Fairfax: *fined*", text_position="upper-side", retention="open-loop", cine_tease="Guess how much?",
     source="History@Portsmouth (McCall 2023)")
beat(2, "stat_counter",
     "Five shillings. That was the price of a little Christmas cheer in 1655. Keep that number in mind.",
     value="5", label="shillings: Sir Thomas Fairfax's fine, Christmas 1655", eyebrow="THE ANSWER",
     context="For allowing plays (interludes) in his Yorkshire house at Christmas.", count_at="Five", color="danger",
     image="img/wm-puritans-between-two-fires.jpg", source="History@Portsmouth (McCall 2023), North Yorkshire R.O. QSM 2/10")
beat(2, "viral_podcast",
     "By 1656, Parliament admitted many people were simply ignoring the ban. Even MPs were kept awake by the Christmas parties next door.",
     photo="img/wm-puritans-between-two-fires.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="MPs kept *awake*", text_position="lower",
     cine_slam=[{"word": "awake", "text": "NO SLEEP.", "size": 140, "hold": 0.5}],
     source="Historia Magazine, S. Orme (23 Dec 2021)")
beat(2, "viral_podcast",
     "Now remember that football in Canterbury? The rioting spread across Kent, and fed into the Kent rising of 1648 and the Second Civil War.",
     photo="img/wm-canterbury-westgate.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="From a football to *a civil war*", text_position="upper-side", retention="callback",
     cine_slam=[{"word": "Second", "text": "SECOND CIVIL WAR", "size": 110, "hold": 0.6}],
     source="The Conversation, M. Bennett (13 Nov 2020)")
beat(2, "kinetic_words",
     "A ban on a holiday helped light the fuse of a rebellion. That's what backfiring looks like.",
     text="That's what *backfiring* / looks like.", image="img/wm-mob-football.jpg", cine_transition="flash")
beat(2, "stat_counter",
     "In 1660 the monarchy was restored, and Christmas came back with it. The great English ban lasted just thirteen years.",
     value="13", label="years the English ban lasted (1647 to 1660)", eyebrow="THE RESULT", count_at="thirteen",
     color="good", image="img/wm-puritans-between-two-fires.jpg", source="Historia Magazine 2021")
beat(2, "but_wait",
     "But here's the twist. The Puritans had crossed the ocean too. And in America, their ban came with an exact price.",
     sub="Across the ocean, *with a price tag*", at="twist", image="img/wm-new-england-snow.jpg", retention="open-loop")

# =============================================================== 3 · MASSACHUSETTS ==============================
beat(3, "chapter_title",
     "Massachusetts Bay Colony, May 11th, 1659. A new law with a very blunt name: Penalty for Keeping Christmas.",
     number=3, total=7, title="The *five-shilling* fine", kicker="MASSACHUSETTS · 1659",
     subtitle="\"Penalty for Keeping Christmas\"", image="img/wm-puritans-going-to-church.jpg")
beat(3, "annotate_text",
     "Anyone keeping Christmas, by not working, by feasting, or in any other way, paid five shillings. Each time.",
     eyebrow="THE LAW, 1659", paper="light",
     text="observing any such day as Christmas… by forbearing of labor, feasting, or any other way… shall pay for every such offence five shillings",
     marks=[{"phrase": "forbearing of labor", "kind": "underline", "at": "working"},
            {"phrase": "feasting", "kind": "circle", "at": "feasting"},
            {"phrase": "five shillings", "kind": "highlight", "at": "five"}],
     source="Mass.gov, Trial Court Law Libraries (16 Dec 2014)")
beat(3, "stat_counter",
     "Yes, the same five shillings as Fairfax. The state's court law libraries put that at about forty-eight dollars in 2014 money.",
     value="48", prefix="$", label="the fine in 2014 dollars (Mass. Trial Court Law Libraries)", eyebrow="FIVE SHILLINGS",
     count_at="forty-eight", color="accent", image="img/wm-puritans-going-to-church.jpg", retention="callback",
     source="Mass.gov, Trial Court Law Libraries (16 Dec 2014)")
beat(3, "map_pin",
     "The law stayed on the books for twenty-two years, until pressure from London got it repealed in 1681.",
     place="Boston", region="Massachusetts Bay Colony", lat=42.36, lon=-71.06, zoom=2.6,
     fact="The 1659 law was repealed in *1681*, under pressure from London.", pin_at="books", eyebrow="1659 TO 1681",
     image="img/wm-puritans-going-to-church.jpg", source="Mass Moments; Mass.gov (2014)")
beat(3, "viral_podcast",
     "Now jump to this month. December 2026. Massachusetts, again.",
     photo="img/wm-new-england-snow.jpg", visual_look="pure-cinema", motion="pan-left", font_style="cinema-impact",
     text="December *2026*", text_position="center", cine_transition="push",
     sfx=[{"type": "whoosh-whip", "t": 0}])
beat(3, "map_pin",
     "Harwich Elementary, on Cape Cod, told teachers to keep classrooms holiday-free. No trees, no Santa, no menorahs.",
     place="Harwich", region="Cape Cod, Massachusetts", lat=41.69, lon=-70.08, zoom=3,
     fact="Classrooms told to stay *holiday-free*", pin_at="Harwich", eyebrow="DECEMBER 2026",
     image="assets/university-lecture-seats.jpg",
     source="KVAL/TNND (10 Dec 2026). District says the policy dates from 2013.")
beat(3, "viral_podcast",
     "The district says the policy actually dates back to 2013. But this year, parents pushed back.",
     photo="img/wm-new-england-snow.jpg", visual_look="warm-essay", motion="drift-up", font_style="documentary-clean",
     text="Policy from *2013*", text_position="upper-side",
     source="KVAL/TNND (10 Dec 2026)")
beat(3, "kinetic_words",
     "Their answer? They gathered outside the school committee meeting and sang Christmas carols in protest.",
     text="Protest by / *Christmas carol*", image="img/wm-new-england-snow.jpg", retention="callback",
     sfx=[{"type": "sparkle-magic", "word": "carols"}], source="KVAL/TNND (10 Dec 2026)")
beat(3, "viral_podcast",
     "Three and a half centuries apart, and the reaction looks familiar. But the strangest fight of all? A superpower versus a tree.",
     photo="img/wm-bezbozhnik-1931.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="A superpower vs. *a tree*", text_position="upper-side", retention="open-loop",
     cine_tease="A superpower versus a tree")

# =============================================================== 4 · USSR =======================================
beat(4, "chapter_title",
     "The Soviet Union wanted religion gone from everyday life. From the mid-1920s, it waged a campaign against it.",
     number=4, total=7, title="The tree that *came back*", kicker="USSR · 1929 TO 1935",
     subtitle="Bezbozhnik (\"The Godless\"), no. 22, 1931", image="img/wm-bezbozhnik-1931.jpg",
     cine_subscribe={"word": "Soviet", "text": "SUBSCRIBE"})
beat(4, "parallax_photo",
     "In 1928 and 1929, the Christmas tree and Grandfather Frost were denounced as religious, bourgeois relics.",
     image="img/wm-radakov-christmas-1929.jpg", move="pull", eyebrow="CHRISTMAS CARTOON, RADAKOV, 1929",
     title="\"A *bourgeois* relic\"", text_position="lower",
     source="TASS (8 Dec 2026); Library of Congress (2016)")
beat(4, "timeline_track",
     "In 1929, Christmas became an ordinary working day. In 1930 came a six-day week, and religious holidays were wiped out. Then, in 1935, everything flipped.",
     eyebrow="SIX YEARS WITHOUT A TREE", title="From *ban* to comeback", current=3,
     events=[{"date": "1929", "title": "Working day", "text": "Christmas is no longer a day off", "at": "1929"},
             {"date": "1930", "title": "Six-day week", "text": "religious holidays wiped out", "at": "1930"},
             {"date": "1935", "title": "?", "text": "…", "at": "1935"}],
     source="TASS (8 Dec 2026, Sovnarkom 24 Sep 1929); Library of Congress In Custodia Legis (15 Jan 2016)")
beat(4, "viral_podcast",
     "On some former religious holidays, activists were sent into people's apartments to check that nobody was celebrating.",
     photo="img/wm-bezbozhnik-1931.jpg", visual_look="noir-doc", motion="push-drift", font_style="documentary-clean",
     text="Checks *inside homes*", text_position="lower",
     cine_slam=[{"word": "apartments", "text": "INSPECTION.", "size": 140, "hold": 0.5}],
     source="Library of Congress, In Custodia Legis, P. Roudik (15 Jan 2016)")
beat(4, "kinetic_words",
     "Think about that. Someone at your door, just to make sure there's no party behind it.",
     text="Someone at *your door* / to check for a *party*", image="img/wm-bezbozhnik-1931.jpg", style="replace")
beat(4, "name_tag",
     "Then came December 28th, 1935. Pavel Postyshev, the party's second in command in Ukraine, published a short piece in Pravda.",
     name="Pavel Postyshev", role="Communist Party leader in Ukraine", badge="28 DECEMBER 1935",
     image="img/wm-postyshev-1935.jpg", at="Postyshev", cine_transition="ink",
     source="Library of Congress (2016); TASS (2026)")
beat(4, "quote_cinematic",
     "Just eight sentences, on page three. The headline: Let's organize a New Year's party under a fir tree for our children!",
     quote="Let's organize a *New Year's party* under a fir tree for our children!", author="Pavel Postyshev",
     role="Pravda · page 3", year="1935", image="img/wm-postyshev-1935.jpg",
     source="Library of Congress, In Custodia Legis (15 Jan 2016)")
beat(4, "kinetic_words",
     "The trees came back, with one small change. They weren't Christmas trees anymore. They were New Year trees.",
     text="~Christmas tree~ / *New Year tree*", image="img/wm-christmas-tree-square.jpg", style="replace",
     cine_transition="flash", source="Library of Congress (2016)")
beat(4, "versus_split",
     "The 1929 ban versus the 1935 tree. And the winner? The tree.",
     a_title="1929: BANNED", a_sub="Christmas, a working day", b_title="1935: NEW YEAR TREE", b_sub="in schools and children's clubs",
     a_image="img/wm-bezbozhnik-1931.jpg", b_image="img/wm-christmas-tree-square.jpg", winner="b", winner_at="winner",
     winner_label="CAME BACK", source="Library of Congress (2016)")
beat(4, "viral_podcast",
     "The state couldn't kill the tradition, so it rebranded it. That's why, across the former Soviet world, New Year became the big winter holiday.",
     photo="img/wm-christmas-tree-square.jpg", visual_look="warm-essay", motion="drift-up", font_style="editorial-essay",
     text="The big winter night = *New Year*", text_position="lower",
     source="Library of Congress (2016)")
beat(4, "viral_podcast",
     "Think that's all history? This month, a small island banned Christmas celebrations in public places.",
     photo="assets/world-map-dark.jpg", visual_look="pure-cinema", motion="zoom-in", font_style="cinema-impact",
     text="Think it's *history*?", text_position="center", retention="open-loop", cine_tease="This month",
     source="Byline.mv (7 Dec 2026)")

# =============================================================== 5 · TODAY ======================================
beat(5, "chapter_title",
     "So where does Christmas stand today? First, a riddle. In one country, a Christmas ban lasted about one day in the news. Where?",
     number=5, total=7, title="Today's *map*", kicker="2026", image="assets/world-map-dark.jpg")
beat(5, "true_false",
     "True or false? Somalia has banned Christmas since 2009. Three, two, one... False.",
     statement="Somalia has banned Christmas *since 2009*", verdict="false", verdict_at="False", guess_seconds=3,
     explanation="A 2015 announcement was *denied by the minister* the next day.",
     image="assets/world-map-dark.jpg", source="VOA (Dec 2015); Terrible Maps (8 Dec 2026)")
beat(5, "kinetic_words",
     "In 2015, a religious affairs official announced a ban. The next day, the minister himself said there was no ban at all.",
     text="A ban that lasted / *one day*", image="assets/world-map-dark.jpg",
     source="VOA, 'Somali Minister: No Ban on Christmas, New Year's Parties' (Dec 2015)")
beat(5, "map_pin",
     "Brunei is different. Public Christmas celebrations have been banned since 2014. A Muslim who joins another religion's ceremony can face up to five years in prison.",
     place="Brunei", region="Southeast Asia", lat=4.9, lon=114.9, zoom=3,
     fact="*Public* celebration banned since 2014 · up to 5 years for Muslims taking part", pin_at="Brunei",
     image="img/wm-brunei-mosque.jpg", eyebrow="SYARIAH PENAL CODE ORDER 2013",
     source="Syariah Penal Code Order 2013 (ICJ copy); Terrible Maps (8 Dec 2026)")
beat(5, "true_false",
     "But here's the twist. True or false? In Brunei, December 25th is still a public holiday. True! Christians celebrate in church and at home.",
     statement="In Brunei, 25 December is a *public holiday*", verdict="true", verdict_at="True!", guess_seconds=3,
     explanation="Christians (about 9%) celebrate *in church and at home*.",
     image="img/wm-brunei-mosque.jpg", source="Terrible Maps (8 Dec 2026)")
beat(5, "map_pin",
     "North Korea has no written law against Christmas. It doesn't need one: religion is effectively banned.",
     place="Pyongyang", region="North Korea", lat=39.03, lon=125.75, zoom=3,
     fact="No written law, but religion is *effectively banned*", pin_at="Korea", eyebrow="AN UNWRITTEN BAN",
     source="Yonhap (24 Dec 2022)")
beat(5, "kinetic_words",
     "And Christmas Eve? That's the birthday of Kim Jong-suk, Kim Jong-un's grandmother.",
     text="24 December = / *Kim Jong-suk's* birthday", image="assets/world-map-dark.jpg",
     source="Yonhap (24 Dec 2022); Kim Jong-suk born 24 Dec 1917")
beat(5, "split_screen",
     "China has no national ban, just local campaigns. In 2018, the city of Langfang ordered trees and Santas cleared from its streets. Big-city malls stayed lit.",
     title="China: two pictures at once",
     panels=[{"image": "assets/archive-newspaper.jpg", "label": "Langfang, 2018", "sub": "decorations cleared", "at": "Langfang"},
             {"image": "img/wm-christmas-tree-square.jpg", "label": "Big-city malls", "sub": "fully lit", "at": "malls"}],
     focus=2, source="Guardian (24 Dec 2018); RFA (20 Dec 2017)")
beat(5, "kinetic_words",
     "The Guardian's headline that year: China cracks down on Christmas. And some schools ask students to pledge to reject foreign festivals.",
     text="\"China *cracks down* / on Christmas\"", image="assets/archive-newspaper.jpg",
     source="Guardian (24 Dec 2018); RFI (25 Dec 2025)")
beat(5, "map_pin",
     "Tajikistan banned trees, fireworks, festive meals and gifts in schools and universities, in 2015 and again in 2017. Which tree? The old Soviet New Year tree.",
     place="Dushanbe", region="Tajikistan", lat=38.56, lon=68.79, zoom=3,
     fact="Banned in *schools and universities* only (2015, 2017)", pin_at="Tajikistan", retention="callback",
     source="Asia-Plus (24 Dec 2015); Terrible Maps (8 Dec 2026)")
beat(5, "viral_podcast",
     "Saudi Arabia went the other way. For years, decorations were sold secretly from back rooms. Since around 2020, trees are on open sale in Riyadh malls.",
     photo="img/wm-christmas-tree-square.jpg", visual_look="warm-essay", motion="zoom-out", font_style="viral-sans",
     text="From the back room to *the window*", text_position="lower",
     source="Guardian (24 Dec 2022)")
beat(5, "map_pin",
     "And the newest case: on December 7th, 2026, the council of Fulidhoo, a small island in the Maldives, said it won't permit Christmas celebrations in public places.",
     place="Fulidhoo", region="Maldives", lat=3.68, lon=73.42, zoom=3.4,
     fact="7 Dec 2026: no Christmas celebrations in *public places*", pin_at="Fulidhoo", eyebrow="THIS MONTH",
     source="Byline.mv (7 Dec 2026); Edition.mv (7 Dec 2026)")
beat(5, "viral_podcast",
     "In Iran, Armenian and Assyrian Christians celebrate in their own churches. Iranian Armenians mark the birth of Christ on January 6th.",
     photo="img/wm-vank-cathedral.jpg", visual_look="warm-essay", motion="drift-up", font_style="editorial-essay",
     text="Armenian Christmas: *6 January*", text_position="lower",
     source="Hamshahri Online (27 Dec 2024); IFP News (27 Dec 2025)")
beat(5, "viral_podcast",
     "And every December, Mirza-ye Shirazi Street in Tehran, near St. Sarkis Cathedral, fills with trees and Santas. A local news site calls it a Christmas market.",
     photo="img/wm-tehran-christmas-shop.jpg", visual_look="vibrant-hook", motion="pan-right", font_style="viral-sans",
     text="Tehran · *Mirza-ye Shirazi* Street", text_position="upper-side",
     source="Hamshahri Online (27 Dec 2024); IFP News (27 Dec 2025); photo Tasnim (CC BY 4.0)")
beat(5, "chapter_progress",
     "1647. 1659. 1929. 2026. Four bans, four very different places, one pattern.",
     current=5, progress=62, title="Four bans, *one pattern*", label="CHAPTER 5 OF 7", image="assets/world-map-dark.jpg")
beat(5, "question_hook",
     "So why does banning something so often make people want it more? The answer is hiding in a stack of old records.",
     question="Why does a ban make it *more wanted*?", cta="Answer: next chapter", guess_seconds=0,
     image="img/wm-vinyl-records.jpg", retention="open-loop")

# =============================================================== 6 · PSYCHOLOGY =================================
beat(6, "chapter_title",
     "Duke University, 1966. Let's find the root of that stubborn streak in your brain.",
     number=6, total=7, title="The forbidden *brain*", kicker="PSYCHOLOGY · 1966", image="img/wm-vinyl-records.jpg")
beat(6, "name_tag",
     "Psychologist Jack Brehm had a theory. When your freedom is threatened, you feel a push to win it back.",
     name="Jack W. Brehm", role="Social psychologist · Duke University", badge="1966", image="assets/psychology-lab.jpg",
     at="Brehm", source="APA Dictionary of Psychology, 'reactance theory'")
beat(6, "viral_podcast",
     "The experiment was simple. Students rated four music records, expecting to choose one to keep as a gift.",
     photo="img/wm-vinyl-records.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Four records, *one gift*", text_position="lower",
     source="Brehm, Stires, Sensenig & Shaban (1966), J. Exp. Soc. Psychol. 2, 301–313")
beat(6, "question_hook",
     "Then they were told the record they'd ranked third wasn't available. Guess: did its rating go up, or down?",
     question="The record they *can't have*: its rating?", options=["Went up", "Went down", "No change"],
     guess_seconds=4, image="img/wm-vinyl-records.jpg", retention="open-loop")
beat(6, "kinetic_words",
     "Up. It suddenly looked more attractive, just because they couldn't have it anymore. (pause)",
     text="Unavailable = / *more attractive*", image="img/wm-vinyl-records.jpg", retention="payoff",
     cine_freeze={"word": "attractive", "text": "WAIT.", "hold": 1.4},
     source="Brehm et al. (1966)")
beat(6, "define_term",
     "Brehm called it reactance. Feel your freedom slipping away, and the forbidden option can start to look better, not worse.",
     term="reactance", phonetic="/riˈæktəns/", pos="psychology",
     definition="the urge to *win back a lost freedom*: wanting the forbidden option more", example="Brehm, A Theory of Psychological Reactance (1966)",
     eyebrow="THE KEY WORD", highlight_at="freedom", image="assets/psychology-lab.jpg",
     source="APA Dictionary of Psychology")
beat(6, "evidence_doc",
     "Thirty years later, in 1996, Bushman and Stack added warning labels to violent TV shows. The warnings made people more interested in watching.",
     paper_label="J. Exp. Psychol.: Applied · 1996", paper_title="Forbidden fruit versus tainted fruit",
     paper_authors="Bushman & Stack", sentence="Warning labels *increased* interest in violent programs",
     stat="3", label="experiments: warning labels raised interest in watching", caveat="Strongest when the warning came from an *authority*",
     stat_word="interested", eyebrow="THIRTY YEARS LATER",
     cine_slam=[{"word": "interested", "text": "MORE INTERESTED!", "size": 110, "hold": 0.5}],
     source="Bushman & Stack (1996), JEP: Applied 2(3), 207–226")
beat(6, "viral_podcast",
     "They called it forbidden fruit, versus tainted fruit. A warning doesn't always repel. Sometimes it works like an invitation.",
     photo="img/wm-holly-snow.jpg", visual_look="warm-essay", motion="zoom-in", font_style="editorial-essay",
     text="A warning can be *an invitation*", text_position="lower",
     source="Bushman & Stack (1996)")
beat(6, "viral_podcast",
     "Then there's the internet version. In 2003, Barbra Streisand sued to get an aerial photo of her home removed from a coastline website.",
     photo="img/wm-streisand-estate.jpg", visual_look="pure-cinema", motion="zoom-in", font_style="documentary-clean",
     text="One aerial photo, *one lawsuit*", text_position="upper-side",
     source="Wikipedia, Streisand effect; photo © 2002 Kenneth & Gabrielle Adelman, California Coastal Records Project (CC BY-SA 3.0)")
beat(6, "stat_counter",
     "Before the lawsuit, that photo had been downloaded six times. Two of those were her own lawyers. The next month? More than four hundred and twenty thousand visitors.",
     value="420000", prefix="+", label="visitors to the site the month after the lawsuit", compare_value="6",
     compare_label="downloads before", value_label="after the lawsuit", count_at="thousand", color="danger",
     eyebrow="THE STREISAND EFFECT", source="Wikipedia, Streisand effect (refs 16–17)")
beat(6, "bad_vs_good",
     "So does every ban fail? No. Brunei's ban is still standing. But a ban very often changes one thing: what the forbidden thing means.",
     bad="A ban = *it disappears*", good="A ban = *it means more*", bad_label="WHAT WE ASSUME", good_label="WHAT OFTEN HAPPENS",
     bad_at="fail", good_at="means", title="Does every ban fail?", retention="re-hook")
beat(6, "question_hook",
     "And that raises a bigger question. What does all this say about banning anything today?",
     question="What does this say about *banning anything* today?", cta="Final chapter ↓", guess_seconds=0,
     image="img/wm-vindication-father-christmas.jpg", retention="open-loop")

# =============================================================== 7 · BANNING ANYTHING TODAY + PAYOFF ============
beat(7, "chapter_title",
     "Think beyond Christmas. A book pulled from a library shelf. A song kept off the radio. An app that gets blocked. A post that gets deleted.",
     number=7, total=7, title="Banning *anything* today", kicker="THE TAKEAWAY", image="img/wm-vindication-father-christmas.jpg")
beat(7, "kinetic_words",
     "Before the ban, it's just a thing. After the ban, it can become a symbol.",
     text="Before: *a thing* / After: *a symbol*", image="img/wm-christmas-tree-square.jpg", style="replace",
     cine_transition="punch")
beat(7, "viral_podcast",
     "And a symbol is much harder to remove than a thing. You can take away a tree. It's harder to take away what the tree means.",
     photo="img/wm-christmas-tree-square.jpg", visual_look="warm-essay", motion="drift-up", font_style="editorial-essay",
     text="You can take the tree. / Not *what it means*.", text_position="lower",
     cine_slam=[{"word": "means", "text": "MEANING.", "size": 130, "hold": 0.5}])
beat(7, "question_hook",
     "So next time you see something banned, ask one question: what will this ban make it mean?",
     question="What will this ban *make it mean*?", cta="Ask it every time", guess_seconds=0,
     image="assets/archive-newspaper.jpg", retention="question")
beat(7, "viral_podcast",
     "And when you feel that itch for something forbidden, ask yourself: do I want it, or do I just want my choice back?",
     photo="img/wm-vinyl-records.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Do I want it, / or *my choice back*?", text_position="lower", retention="you-moment")
beat(7, "zoom_to_detail",
     "Back in 1652, a pamphlet called The Vindication of Christmas showed a man at the door telling Father Christmas: Keep out, you come not here.",
     image="img/wm-vindication-father-christmas.jpg", focus={"x": 28, "y": 14}, zoom=2.2, radius=140, shape="box",
     label="Keep out, you come not here", label_side="right", at="Keep", eyebrow="THE VINDICATION OF CHRISTMAS · 1652",
     retention="callback", source="John Taylor, The Vindication of Christmas (1652), frontispiece, public domain")
beat(7, "zoom_to_detail",
     "And Father Christmas answers: O Sir, I bring good cheer.",
     image="img/wm-vindication-father-christmas.jpg", focus={"x": 48, "y": 13}, zoom=2.2, radius=130, shape="circle",
     label="O Sir, I bring good cheere", label_side="left", at="cheer", continues=True, retention="payoff",
     source="John Taylor, The Vindication of Christmas (1652)")
beat(7, "kinetic_words",
     "Remember Canterbury? The ban didn't stop Christmas. It just brought out a football. You can close the door. Joy tends to find another way in.",
     text="You can close *the door*. / Joy finds *another way in*.", image="img/wm-mob-football.jpg",
     cine_transition="ink", retention="payoff")
beat(7, "chapter_overview",
     "London, Boston, Moscow, the Maldives. Almost four centuries, one stubborn pattern.",
     mode="complete", title="Journey *complete*", eyebrow="BANNED CHRISTMAS", reveal_words=["London", "Boston", "Moscow", "Maldives"])
beat(7, "end_screen",
     "Your turn: what's something you wanted more just because someone banned it? Tell me in the comments. And next, watch why a calm No makes a room freeze.",
     question="What did you want more *because it was banned*?",
     eyebrow="TELL ME IN THE COMMENTS", subscribe="SUBSCRIBE",
     videos=[{"title": "Why a Calm \"No\" Makes a Room Freeze", "image": "assets/cafe-friends.jpg"}],
     image="img/wm-christmas-tree-square.jpg", retention="comment-question")
