# -*- coding: utf-8 -*-
"""Blue Monday Was Invented by a Travel Agency (English channel, Banned & Backfired ep. 4) — SOURCE OF THE NARRATION.

Native English script. Facts: only M1–M13 of ../gemini/verified-facts.md (see ../FACT-AUDIT.md).
Narration: Gemini call 01 (beat draft + hooks) → fact-checked v1 by hand → Gemini call 02 (critique) → fixes
(see ../gemini/applied.md).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · THE SADDEST DAY", "short": "Cold open", "image": "img/wm-rain-window.jpg"},
    {"title": "THE FORMULA", "short": "The formula", "image": "img/wm-blackboard.jpg"},
    {"title": "THE PR MACHINE", "short": "The PR machine", "image": "img/wm-newspapers.jpg"},
    {"title": "DOES THE MATHS WORK?", "short": "The maths", "image": "img/wm-blackboard.jpg"},
    {"title": "THE UNIVERSITY", "short": "Cardiff", "image": "img/wm-cardiff-main.jpg"},
    {"title": "THE HAPPIEST DAY", "short": "Happiest day", "image": "img/wm-puerto-cruz.jpg"},
    {"title": "THE DAY THAT WOULDN'T DIE", "short": "Recycled", "image": "img/wm-plane-wing.jpg"},
    {"title": "WHY WE FALL FOR FORMULAS", "short": "Your brain", "image": "img/wm-blackboard.jpg"},
    {"title": "THE REAL JANUARY", "short": "Real low mood", "image": "img/wm-tea.jpg"},
    {"title": "BANNED & BACKFIRED", "short": "The pattern", "image": "img/wm-holly-snow.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


NBC = "NBC News / MSNBC, 'Jan. 24 called worst day of the year', 21 Jan 2005"
GOL = "Ben Goldacre, 'MS = media slut, but CW = corporate whore', Bad Science, The Guardian, 16 Dec 2006"
GOL11 = "The Guardian, correction (25 Nov 2006) on Ben Goldacre, Bad Science, 18 Nov 2006"
WIKI = "Wikipedia, 'Blue Monday (date)' (opened 2026-12-14) and its cited sources"
IND = "The Independent, 5 Jan 2018 (Jack Peat)"
RCP = "Royal College of Psychiatrists, 'The Blue Monday myth' (Dr Kate Lovett), 15 Jan 2018"
ERI = "Eriksson, K. (2012). The nonsense math effect. Judgment and Decision Making, 7(6), 746–749"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "Monday, January 18th. You'll hear it on the radio and read it online. It's the saddest day of the year, they'll say.",
     photo="img/wm-rain-window.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Mon 18 January: *the saddest day*?", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.8}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "saddest", "text": "SADDEST.", "size": 160, "hold": 0.6}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source="awarenessdays.com; datescal.com")
beat(1, "kinetic_words",
     "There's even a formula for it. Weather, debt, time since Christmas.",
     text="~Weather~ ~Debt~ / ~Time since Christmas~", image="img/wm-blackboard.jpg", cine_transition="punch", source=NBC)
beat(1, "kinetic_words",
     "But that formula wasn't born in a lab. It was born in a press release, for a company that sold holidays.",
     text="Not a lab. / *A press release.*", image="img/wm-plane-wing.jpg", style="replace", cine_transition="flash",
     retention="hook-evidence", source=f"{NBC}; {WIKI}")
beat(1, "question_hook",
     "And the same psychologist later found the happiest day of the year, too. Guess who that one was for. (pause)",
     question="The *happiest* day was for…?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-puerto-cruz.jpg", retention="payoff-promise", cine_tease="the happiest day", source=WIKI)
beat(1, "chapter_overview",
     "This is Banned and Backfired, episode four. Christmas, coffee, alcohol: all banned. This time, nobody bans anything. Someone invents a feeling. The route: the formula, the PR machine, the maths, and your own brain.",
     mode="overview", title="The *route*", eyebrow="BANNED & BACKFIRED · EP. 4",
     reveal_words=["formula", "machine", "maths", "brain"])

# =============================================================== 2 · THE FORMULA ===============================
beat(2, "chapter_title",
     "Let's go back to the very first Blue Monday. Monday, January 24th, 2005.",
     number=2, total=10, title="The *formula*", kicker="UK · 24 JANUARY 2005", image="img/wm-monday-1907.jpg", source=WIKI)
beat(2, "quote_cinematic",
     "NBC News ran the story. The most depressing day of the year, according to a U.K. psychologist.",
     quote="the *most depressing day* of the year, according to a U.K. psychologist", author="NBC News / MSNBC",
     role="21 January 2005", year="2005", image="img/wm-newspapers.jpg", source=NBC)
beat(2, "name_tag",
     "The psychologist was Dr Cliff Arnall, described in that report as a specialist in seasonal disorders.",
     name="Dr Cliff Arnall", role="as described by NBC, 2005", badge="2005",
     image="img/wm-newspapers.jpg", at="Arnall", source=NBC)
beat(2, "annotate_text",
     "And here's the model. W is weather. Big D is debt. Little d is your monthly salary.",
     eyebrow="THE BLUE MONDAY FORMULA · 2005", paper="light",
     text="[W + (D − d)] × TQ ÷ (M × NA)   ·   W weather · D debt · d monthly salary",
     marks=[{"phrase": "W weather", "kind": "circle", "at": "weather"},
            {"phrase": "D debt", "kind": "underline", "at": "debt"},
            {"phrase": "d monthly salary", "kind": "highlight", "at": "salary"}],
     source=NBC)
beat(2, "annotate_text",
     "T is time since Christmas. Q is time since you failed your resolutions. M is low motivation. And NA is the need to take action.",
     eyebrow="THE BLUE MONDAY FORMULA · 2005", paper="light",
     text="T time since Christmas · Q time since failed quit attempt · M low motivational levels · NA the need to take action",
     marks=[{"phrase": "T time since Christmas", "kind": "underline", "at": "Christmas"},
            {"phrase": "Q time since failed quit attempt", "kind": "highlight", "at": "resolutions"},
            {"phrase": "NA the need to take action", "kind": "circle", "at": "action"}],
     source=NBC)
beat(2, "kinetic_words",
     "Looks scientific. Letters, brackets, a division line. It feels like it was measured.",
     text="Letters. Brackets. / It *feels* measured.", image="img/wm-blackboard.jpg", style="replace", retention="open-loop")
beat(2, "question_hook",
     "But one line, buried further down that same article, gives the whole game away.",
     question="What gave the game away?", cta="Keep reading ↓", guess_seconds=0,
     image="img/wm-newspapers.jpg", retention="open-loop")

# =============================================================== 3 · THE PR MACHINE ============================
beat(3, "chapter_title",
     "The formula, it said, was devised to help a travel company.",
     number=3, total=10, title="The PR *machine*", kicker="SKY TRAVEL · PORTER NOVELLI", image="img/wm-newspapers.jpg",
     source=NBC)
beat(3, "annotate_text",
     "A spokesperson for Porter Novelli, a London PR agency, said it was made to analyse when people book holidays.",
     eyebrow="NBC NEWS · 21 JAN 2005", paper="light",
     text="The formula was devised to help a travel company \"analyze when people book holidays and holiday trends,\" said… Porter Novelli, a London-based PR agency.",
     marks=[{"phrase": "book holidays", "kind": "highlight", "at": "holidays"},
            {"phrase": "Porter Novelli, a London-based PR agency", "kind": "underline", "at": "Porter"}],
     source=NBC)
beat(3, "name_tag",
     "The client was Sky Travel, a British travel company. Its press release launched the date.",
     name="Sky Travel", role="UK travel company · the client", badge="2005", image="img/wm-plane-wing.jpg",
     at="Sky", source=WIKI)
beat(3, "quote_cinematic",
     "NBC summed it up in one line. People are most likely to buy a ticket to paradise when they feel like hell.",
     quote="people are most likely to buy a ticket to *paradise* when they feel like *hell*", author="NBC News / MSNBC",
     role="21 January 2005", year="2005", image="img/wm-puerto-cruz.jpg", source=NBC)
beat(3, "kinetic_words",
     "So the saddest day of the year was also, conveniently, the perfect day to book a holiday.",
     text="Saddest day = / *book-a-holiday day*", image="img/wm-plane-wing.jpg", style="replace",
     cine_transition="punch", retention="payoff")
beat(3, "viral_podcast",
     "Almost two years later, the Guardian's Bad Science columnist, Ben Goldacre, got a pile of insider stories about these equations.",
     photo="img/wm-goldacre.jpg", visual_look="warm-essay", motion="zoom-in", font_style="documentary-clean",
     text="Ben Goldacre · *Bad Science*", text_position="lower", source=GOL)
beat(3, "annotate_text",
     "His conclusion: these equations come from the PR companies almost fully formed, and ready to have your name attached to them.",
     eyebrow="THE GUARDIAN · 16 DEC 2006", paper="light",
     text="they come from the PR companies almost fully-formed and ready to have your name attached to them",
     marks=[{"phrase": "almost fully-formed", "kind": "highlight", "at": "fully"},
            {"phrase": "ready to have your name attached", "kind": "underline", "at": "name"}],
     source=GOL)
beat(3, "viral_podcast",
     "One psychology academic told him Porter Novelli had offered him money to put his name to the very same Sky Travel story.",
     photo="img/wm-newspapers.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Offered money to *sign the same story*", text_position="upper-side",
     cine_slam=[{"word": "money", "text": "MONEY.", "size": 150, "hold": 0.5}], source=GOL)
beat(3, "annotate_text",
     "Goldacre printed the pitch. A simple mathematical formula developed on behalf of Sky Travel, to use as a focus for, quote, booking your holiday, etc.",
     eyebrow="THE PITCH · AS PRINTED BY GOLDACRE", paper="light",
     text="a simple mathematical formula developed on behalf of Sky Travel… which you can then use as a focus for making things better, booking your holiday etc",
     marks=[{"phrase": "developed on behalf of Sky Travel", "kind": "underline", "at": "behalf"},
            {"phrase": "booking your holiday etc", "kind": "circle", "at": "booking"}],
     source=GOL)
beat(3, "kinetic_words",
     "The answer came first. The science came second.",
     text="Answer *first*. / Science *second*.", image="img/wm-blackboard.jpg", style="replace", size=130,
     cine_transition="ink", retention="payoff")
beat(3, "but_wait",
     "But wait. Even if a PR agency wrote it, could the maths still be right? Let's check.",
     sub="Could the maths *still be right*?", at="maths", image="img/wm-blackboard.jpg", retention="open-loop")

# =============================================================== 4 · THE MATHS =================================
beat(4, "chapter_title",
     "Goldacre's verdict on Arnall's equations was blunt.",
     number=4, total=10, title="Does the *maths* work?", kicker="THE GUARDIAN · 2006", image="img/wm-blackboard.jpg",
     source=GOL)
beat(4, "quote_cinematic",
     "Some, he wrote, fail even to make mathematical sense on their own terms.",
     quote="some fail even to make *mathematical sense* on their own terms", author="Ben Goldacre",
     role="Bad Science, The Guardian", year="2006", image="img/wm-goldacre.jpg", source=GOL)
beat(4, "viral_podcast",
     "His example was another Arnall equation, the formula for the perfect long weekend. Travel time and delays sit on the bottom of a fraction.",
     photo="img/wm-blackboard.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Travel time on the *bottom*", text_position="lower", source=GOL)
beat(4, "true_false",
     "So, true or false? By that formula, you can have an infinitely good weekend without leaving the house. Three, two, one...",
     statement="Stay home = an *infinitely good* weekend", verdict="true", verdict_at="one",
     guess_seconds=3, explanation="Travel time zero → divide by *zero*.", image="img/wm-tea.jpg",
     retention="re-hook", source=GOL)
beat(4, "kinetic_words",
     "True. Cut your travel time to zero, and you're dividing by zero. As Goldacre put it, that makes infinity.",
     text="Travel time = 0 / Weekend = *∞*", image="img/wm-blackboard.jpg", style="replace",
     cine_freeze={"word": "infinity", "text": "∞", "hold": 1.0}, source=GOL)
beat(4, "viral_podcast",
     "He also called it dimensionally half-cocked. It adds a quantity of time to a quantity of time squared. Like adding metres to square metres.",
     photo="img/wm-blackboard.jpg", visual_look="noir-doc", motion="zoom-in", font_style="documentary-clean",
     text="Time + time² = *nonsense*", text_position="upper-side", source=GOL)
beat(4, "kinetic_words",
     "And the Blue Monday formula itself? Ask yourself how you'd measure motivation, or the need to take action, in units.",
     text="Motivation in… *what units*?", image="img/wm-blackboard.jpg", style="replace",
     retention="question", source=NBC)
beat(4, "viral_podcast",
     "Neuroscientist Dean Burnett, who has worked in Cardiff University's psychology department, later called it farcical, with nonsensical measurements.",
     photo="img/wm-cardiff-main.jpg", visual_look="warm-essay", motion="pan-left", font_style="editorial-essay",
     text="'*Farcical*' · Dean Burnett, 2013", text_position="lower", source=WIKI)
beat(4, "question_hook",
     "Which raises a question. Who exactly was this psychologist, and what did his university make of it?",
     question="What did *his university* say?", cta="Next ↓", guess_seconds=0,
     image="img/wm-cardiff-main.jpg", retention="open-loop")

# =============================================================== 5 · THE UNIVERSITY ============================
beat(5, "chapter_title",
     "In 2005, news reports linked Arnall to Cardiff University.",
     number=5, total=10, title="The *university*", kicker="CARDIFF · 2006", image="img/wm-cardiff-main.jpg", source=NBC)
beat(5, "viral_podcast",
     "He'd been a psychology tutor at its Centre for Lifelong Learning, a further-education centre attached to the university.",
     photo="img/wm-cardiff-main.jpg", visual_look="warm-essay", motion="zoom-out", font_style="documentary-clean",
     text="Centre for *Lifelong Learning*", text_position="lower", source=WIKI)
beat(5, "annotate_text",
     "Then, in November 2006, the Guardian printed this. Cardiff University has asked us to point out that Dr Cliff Arnall was a former part-time tutor, but left in February.",
     eyebrow="THE GUARDIAN · CORRECTION · NOV 2006", paper="light",
     text="Cardiff University has asked us to point out that Dr Cliff Arnall… was a former part-time tutor at the university but left in February.",
     marks=[{"phrase": "former part-time tutor", "kind": "highlight", "at": "former"},
            {"phrase": "left in February", "kind": "circle", "at": "February"}],
     cine_slam=[{"word": "left", "text": "FORMER.", "size": 140, "hold": 0.5}], source=GOL11)
beat(5, "kinetic_words",
     "When a university asks a newspaper to clarify that you used to work there, part-time, it's not a ringing endorsement.",
     text="'*Former* part-time tutor'", image="img/wm-cardiff-main.jpg", style="replace", retention="honesty")
beat(5, "kinetic_words",
     "To be fair to him, Arnall argued the day got people talking about depression. Hold on to that idea. It comes back.",
     text="'Gets people *talking*'", image="img/wm-rain-window.jpg", style="replace", retention="open-loop", source=GOL)

# =============================================================== 6 · THE HAPPIEST DAY ==========================
beat(6, "chapter_title",
     "Now, remember the promise from the start? The happiest day of the year.",
     number=6, total=10, title="The *happiest* day", kicker="WALL'S · 2005", image="img/wm-puerto-cruz.jpg",
     retention="callback")
beat(6, "question_hook",
     "Who do you think commissioned that one? A charity, a bank, or an ice-cream brand?",
     question="Who paid for *the happiest day*?", options=["A charity", "A bank", "Ice cream"], guess_seconds=3,
     image="img/wm-puerto-cruz.jpg", retention="you-moment")
beat(6, "name_tag",
     "Ice cream. A press release commissioned by Wall's named June 24th, 2005, as the happiest day of the year.",
     name="Wall's ice cream", role="commissioned the 'happiest day' release", badge="24 Jun 2005",
     image="img/wm-puerto-cruz.jpg", at="Wall's", retention="payoff", source=WIKI)
beat(6, "timeline_track",
     "Then June 23rd in 2006, June 20th in 2008, June 18th in 2010. Always early summer. Always ice-cream weather.",
     eyebrow="THE HAPPIEST DAY", title="Always *June*", current=3,
     events=[{"date": "2005", "title": "24 June", "text": "first release", "at": "June"},
             {"date": "2006", "title": "23 June", "text": "again", "at": "2006"},
             {"date": "2008", "title": "20 June", "text": "again", "at": "2008"},
             {"date": "2010", "title": "18 June", "text": "and again", "at": "2010"}],
     source=WIKI)
beat(6, "kinetic_words",
     "Sad in January, buy a holiday. Happy in June, buy an ice cream.",
     text="January → *holiday* / June → *ice cream*", image="img/wm-puerto-cruz.jpg", style="replace",
     cine_transition="punch", retention="payoff")
beat(6, "kinetic_words",
     "Not the darkest and brightest days of science. The best day to sell a holiday, and the best day to sell an ice cream.",
     text="Best day to sell *a holiday* / Best day to sell *an ice cream*", image="img/wm-blackboard.jpg", style="replace",
     retention="payoff")
beat(6, "annotate_text",
     "And when Goldacre mentioned Wall's in his column, Arnall emailed him: I just received a cheque from them. Cheers and season's greetings.",
     eyebrow="ARNALL'S EMAIL, AS QUOTED BY GOLDACRE · 2006", paper="light",
     text="Further to your mentioning my name in conjunction with 'Walls' I just received a cheque from them. Cheers and season's greetings",
     marks=[{"phrase": "I just received a cheque from them", "kind": "highlight", "at": "cheque"}],
     source=GOL)
beat(6, "viral_podcast",
     "If this series is changing how you read the news, now's a great moment to subscribe. Because the strangest part is what happened next.",
     photo="img/wm-newspapers.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="viral-sans",
     text="The strangest part: *what happened next*", text_position="lower", retention="open-loop",
     cine_subscribe={"word": "subscribe", "text": "SUBSCRIBE"})

# =============================================================== 7 · RECYCLED ==================================
beat(7, "chapter_title",
     "You'd think a formula this shaky would fade away. It did the opposite.",
     number=7, total=10, title="The day that *wouldn't die*", kicker="2014 TO 2018", image="img/wm-plane-wing.jpg")
beat(7, "kinetic_words",
     "By 2014, Blue Monday was being used in press releases by law firms, and by sellers of bottled water and alcoholic drinks.",
     text="Law firms. *Bottled water.* / Alcoholic drinks.", image="img/wm-newspapers.jpg", style="replace", source=WIKI)
beat(7, "map_pin",
     "In 2016, the Canary Islands Tourism Board publicised Arnall visiting the islands to, in its words, overturn his own theory.",
     place="Canary Islands", region="Spain · Atlantic", lat=28.2916, lon=-16.6291, zoom=3.0,
     fact="2016: '*Stop Blue Monday*'", pin_at="Canary", eyebrow="2016", image="img/wm-puerto-cruz.jpg", source=WIKI)
beat(7, "stat_counter",
     "That Stop Blue Monday campaign won a gold award in London, for the best international campaign of the year.",
     value="1", label="gold award: Best International Campaign 2016 (presented 2017)", eyebrow="STOP BLUE MONDAY",
     count_at="gold", color="accent", image="img/wm-puerto-cruz.jpg", source=WIKI)
beat(7, "quote_cinematic",
     "Then in 2018, Arnall told the Independent it was never his intention to make the day sound negative.",
     quote="never his intention to make the day *sound negative*", author="Cliff Arnall, as reported",
     role="The Independent", year="2018", image="img/wm-newspapers.jpg", source=IND)
beat(7, "viral_podcast",
     "That January, he teamed up with Virgin Atlantic and Virgin Holidays to debunk Blue Monday. The campaign came with flight and holiday deals.",
     photo="img/wm-plane-wing.jpg", visual_look="vibrant-hook", motion="pan-right", font_style="viral-sans",
     text="Debunking it… *with holiday deals*", text_position="lower",
     cine_slam=[{"word": "deals", "text": "DEALS.", "size": 150, "hold": 0.5}], source=IND)
beat(7, "bad_vs_good",
     "So here's the backfire. The myth sold holidays. Then busting the myth sold holidays too.",
     bad="The myth → *holidays*", good="Busting the myth → *holidays*",
     bad_label="2005", good_label="2016 AND 2018", bad_at="myth", good_at="busting",
     title="Either way, *you book*", retention="payoff")
beat(7, "kinetic_words",
     "First, the problem gets a name. Years later, the cure for the problem gets a campaign. And both times, the answer is the same: book a trip.",
     text="Name the problem. / Sell *the cure*.", image="img/wm-plane-wing.jpg", style="replace", cine_transition="punch")
beat(7, "kinetic_words",
     "Once a day has a name, everyone can use it. Even the campaigns that claim to fight it.",
     text="A named day / is *free advertising*", image="img/wm-newspapers.jpg", style="replace",
     retention="open-loop")
beat(7, "question_hook",
     "But here's what really bugs me. Why does a formula this flimsy work on so many of us, every single year?",
     question="Why does it *work on us*?", cta="The psychology ↓", guess_seconds=0,
     image="img/wm-blackboard.jpg", retention="open-loop")

# =============================================================== 8 · PSYCHOLOGY ================================
beat(8, "chapter_title",
     "Part of the answer was tested in 2012, with a single fake equation.",
     number=8, total=10, title="Why we fall for *formulas*", kicker="THE PSYCHOLOGY", image="img/wm-blackboard.jpg")
beat(8, "study_card",
     "Kimmo Eriksson gave two hundred people with postgraduate degrees two real research abstracts, and asked them to judge the quality.",
     eyebrow="THE NONSENSE MATH EFFECT", authors="Kimmo Eriksson", journal="Judgment and Decision Making, 2012",
     sample="200 people with postgraduate degrees", finding="Two real abstracts. Rate the *quality*.",
     image="img/wm-blackboard.jpg", source=ERI)
beat(8, "viral_podcast",
     "To one of them, he added a single sentence with an equation taken from a completely unrelated paper. It meant nothing.",
     photo="img/wm-blackboard.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="+1 sentence of *meaningless maths*", text_position="upper-side", source=ERI)
beat(8, "question_hook",
     "Guess. Did the meaningless maths make the research look better, or worse?",
     question="Meaningless maths: better or worse?", options=["Better", "Worse", "No change"], guess_seconds=3,
     image="img/wm-blackboard.jpg", retention="you-moment")
beat(8, "kinetic_words",
     "Better. The abstract with the nonsense equation tended to be judged higher quality.",
     text="Nonsense maths = / *higher quality*", image="img/wm-blackboard.jpg",
     cine_freeze={"word": "Better", "text": "BETTER.", "hold": 1.1}, retention="payoff", source=ERI)
beat(8, "bad_vs_good",
     "But not for everyone. People with degrees in maths, science, technology or medicine weren't fooled.",
     bad="Humanities, social science, other", good="Maths, science, tech, medicine: *not fooled*",
     bad_label="IMPRESSED", good_label="NOT IMPRESSED", bad_at="everyone", good_at="fooled",
     title="Who *falls for it*?", source=ERI)
beat(8, "viral_podcast",
     "Eriksson's paper points to a cousin effect from 2008. Add irrelevant neuroscience to an explanation, and non-experts find it more satisfying.",
     photo="img/wm-light-therapy.jpg", visual_look="warm-essay", motion="zoom-in", font_style="editorial-essay",
     text="Irrelevant brain science = *more convincing*", text_position="lower",
     source="Weisberg et al. (2008), as summarised in " + ERI)
beat(8, "kinetic_words",
     "When something looks like science, and we can't check it ourselves, we tend to trust the costume.",
     text="We trust *the costume*", image="img/wm-blackboard.jpg", style="replace", size=130, retention="payoff")
beat(8, "question_hook",
     "Be honest. When I showed you those brackets at the start, did Blue Monday feel a little more real?",
     question="Did the brackets make it *feel real*?", options=["Yes", "A bit", "Not at all"], guess_seconds=3,
     image="img/wm-rain-window.jpg", retention="you-moment")
beat(8, "kinetic_words",
     "That's the trick. A formula doesn't have to be right. It just has to look like someone measured something. But if the formula is fake, are the January blues fake too?",
     text="Not right. / Just *looks measured*.", image="img/wm-blackboard.jpg", style="replace", retention="callback")

# =============================================================== 9 · THE KIND PART =============================
beat(9, "chapter_title",
     "Now, one thing matters more than the maths. January really can feel hard.",
     number=9, total=10, title="The *real* January", kicker="THE KIND PART", image="img/wm-tea.jpg")
beat(9, "viral_podcast",
     "Seasonal low mood is real. Seasonal affective disorder is real. That's not the myth.",
     photo="img/wm-light-therapy.jpg", visual_look="warm-essay", motion="drift-up", font_style="documentary-clean",
     text="Seasonal low mood: *real*", text_position="lower", retention="honesty", source=NBC)
beat(9, "kinetic_words",
     "The myth is that one Monday, picked by a formula, is the worst day for everyone.",
     text="The myth: *one day*, for *everyone*", image="img/wm-rain-window.jpg", style="replace")
beat(9, "quote_cinematic",
     "The mental health charity Mind called the idea dangerously misleading. Those feelings, it said, aren't dictated by the date.",
     quote="dangerously misleading… those feelings *aren't dictated by the date*", author="Mind",
     role="as quoted by the Royal College of Psychiatrists", year="2018", image="img/wm-rain-window.jpg", source=RCP)
beat(9, "viral_podcast",
     "The Royal College of Psychiatrists put it simply. Depression is a serious but treatable illness, and a holiday in the sun doesn't fix it.",
     photo="img/wm-rain-window.jpg", visual_look="warm-essay", motion="zoom-out", font_style="editorial-essay",
     text="Serious, but *treatable*", text_position="lower", source=RCP)
beat(9, "name_tag",
     "So the Samaritans flipped it. Blue Monday became Brew Monday. Make a cup of tea, and have a chat with someone.",
     name="Brew Monday", role="Samaritans · tea and a chat", badge="Samaritans",
     image="img/wm-tea.jpg", at="Brew", source=RCP)
beat(9, "kinetic_words",
     "Remember Arnall said the day gets people talking? This is the version of that idea that actually helps.",
     text="Talking, *for real*", image="img/wm-tea.jpg", style="replace", retention="callback")
beat(9, "viral_podcast",
     "If this January feels heavy, you don't need a formula to reach out. In the UK and Ireland, Samaritans are on 116 123. In the US, call or text 988.",
     photo="img/wm-samaritans-plaque.jpg", visual_look="warm-essay", motion="drift-up", font_style="documentary-clean",
     text="UK & ROI: *116 123* · US: *988*", text_position="lower",
     source="Samaritans (samaritans.org); 988 Suicide & Crisis Lifeline (988lifeline.org)")

beat(9, "question_hook",
     "The real problem with Blue Monday isn't the adverts. It's the idea that your mood runs on a calendar. So before we close, let's put this episode next to the other three.",
     question="Does your mood run *on a calendar*?", cta="The series, side by side ↓", guess_seconds=0,
     image="img/wm-tea.jpg", retention="open-loop", source=RCP)
# =============================================================== 10 · ENDING ===================================
beat(10, "chapter_overview",
     "A press release, a PR agency, a broken equation, an ice-cream cheque, and a day that refused to die.",
     mode="complete", title="Journey *complete*", eyebrow="BANNED & BACKFIRED · EP. 4",
     reveal_words=["release", "agency", "equation", "cheque", "die"])
beat(10, "versus_split",
     "In this series, Christmas, coffee and alcohol were all banned, and each ban backfired. Blue Monday is the mirror image. Nothing was banned. A feeling was invented, and sold.",
     a_title="EP. 1–3: BANNED", a_sub="and it backfired", b_title="EP. 4: INVENTED", b_sub="and it sold",
     a_image="img/wm-sewer-pour.jpg", b_image="img/wm-plane-wing.jpg", winner="b", winner_at="sold",
     winner_label="THE MIRROR", retention="callback")
beat(10, "question_hook",
     "Your turn. What's a scientific-sounding fact you believed, until you found out who was selling it? Tell me in the comments.",
     question="What 'science' turned out to be *marketing*?", cta="Tell me in the comments", guess_seconds=0,
     image="img/wm-newspapers.jpg", retention="comment-question")
beat(10, "end_screen",
     "And remember, that formula counts the time since Christmas. So if you want to know why Christmas itself was once banned, go back to where this series began. Episode one.",
     question="Back to the start: *Christmas* was banned", eyebrow="BANNED & BACKFIRED · EP. 1", subscribe="SUBSCRIBE",
     videos=[{"title": "Christmas Was Banned. Here's Why It Backfired", "image": "img/wm-holly-snow.jpg"},
             {"title": "Alcohol Was Banned. Here's Why It Backfired", "image": "img/wm-sewer-pour.jpg"}],
     image="img/wm-vindication-father-christmas.jpg", retention="tease")
