# -*- coding: utf-8 -*-
"""The 4,000-Year-Old Promise You'll Break in January (English Convey, history) — SOURCE OF THE NARRATION.

Native English script. A HISTORY video: the story of the New Year's resolution through time, with one short
closing chapter of verified numbers. Every factual beat is mapped to a source in ../FACT-AUDIT.md (R1–R24).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · THE SLAP", "short": "Cold open", "image": "img/wm-babylon-street.jpg"},
    {"title": "BABYLON · PROMISES TO THE GODS", "short": "Babylon", "image": "img/wm-cuneiform-tablets.jpg"},
    {"title": "ROME · THE TWO-FACED GOD", "short": "Rome", "image": "img/wm-caesar-tusculum.jpg"},
    {"title": "KNIGHTS AND A PHEASANT", "short": "Lille 1454", "image": "img/wm-voeu-du-faisan.jpg"},
    {"title": "THE YEAR THAT STARTED IN MARCH", "short": "1582–1752", "image": "img/wm-hogarth-election.jpg"},
    {"title": "FROM CHAPELS TO NEWSPAPERS", "short": "1671–1813", "image": "img/wm-wesley-romney.jpg"},
    {"title": "THE NUMBER THAT ISN'T REAL", "short": "The numbers", "image": "img/wm-snow-joggers.jpg"},
    {"title": "4,000 YEARS OF PROMISES", "short": "The pattern", "image": "img/wm-fireworks.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


AKITU = "ANE Today (Mirelman 2022) / Brill JANER 21 (2021): Akitu ritual humiliation"
HIST = "HISTORY.com + Sky HISTORY: The history of New Year's resolutions"
ROMA = "UChicago Encyclopaedia Romana: consular year (153 BC)"
CAL = "Calendar (New Style) Act 1750; Univ. of Nottingham; National Records of Scotland"
MW = "Merriam-Webster: New Year's resolutions, a pretty old practice"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "Babylon, New Year's festival. The king enters the temple of Marduk.",
     photo="img/wm-babylon-street.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Babylon · *New Year*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.8}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "temple", "text": "THE TEMPLE.", "size": 130, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=AKITU)
beat(1, "kinetic_words",
     "A priest takes away his crown. And slaps him across the face.",
     text="Crown: *removed* / Face: *slapped*", image="img/wm-marduk-seal.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "slaps"}], source=AKITU)
beat(1, "viral_podcast",
     "Then he's made to kneel and swear to the god that he has done no wrong.",
     photo="img/wm-cuneiform-tablets.jpg", visual_look="noir-doc", motion="zoom-in", font_style="documentary-clean",
     text="'I did not sin, *Lord of the Lands*'", text_position="lower", source=AKITU)
beat(1, "annotate_text",
     "Then a second slap. The tablet says: if his tears flow, the god is pleased. If not, an enemy will rise. (pause)",
     eyebrow="THE NEW YEAR RITUAL · BABYLON", paper="light",
     text="He strikes the king's cheek. If his tears flow, Marduk is content. If tears do not flow, Marduk is angry; an enemy will arise and bring about his downfall.",
     marks=[{"phrase": "If his tears flow", "kind": "highlight", "at": "tears"},
            {"phrase": "an enemy will arise", "kind": "underline", "at": "enemy"}],
     retention="silence", sfx=[{"type": "vinyl-stop", "word": "rise"}], source=AKITU)
beat(1, "question_hook",
     "It's one of the most dramatic New Year's vows on record. And your New Year has a secret too: for centuries, England didn't start the year on January first.",
     question="When did *January 1st* become New Year?", cta="The answer is stranger than you think ↓",
     guess_seconds=0, image="img/wm-fireworks.jpg", retention="payoff-promise",
     cine_tease="England didn't start the year on January first")
beat(1, "chapter_overview",
     "This is the four-thousand-year story of the New Year's resolution: Babylon, Rome, a pheasant, a lost New Year, and a newspaper that roasted us all.",
     mode="overview", title="The *route*", eyebrow="ENGLISH CONVEY · HISTORY",
     reveal_words=["Babylon", "Rome", "pheasant", "lost", "newspaper"])

# =============================================================== 2 · BABYLON ===================================
beat(2, "chapter_title",
     "Let's rewind to Babylon, in what is now Iraq.",
     number=2, total=8, title="Promises to *the gods*", kicker="BABYLON · MESOPOTAMIA",
     subtitle="The Akitu festival", image="img/wm-cuneiform-tablets.jpg", source=AKITU)
beat(2, "define_term",
     "The festival was called Akitu. In Babylon, the big one came in spring, in the first month of the year.",
     term="Akitu", phonetic="/ˈɑːkiːtuː/", pos="noun",
     definition="a Mesopotamian *New Year festival*; in Babylon, held in spring, in the month of Nisannu",
     example="Recited: the creation epic, Enuma Elish", eyebrow="THE KEY WORD", highlight_at="Akitu",
     image="img/wm-cuneiform-tablets.jpg", source="ANE Today (Mirelman 2022); Database of Religious History")
beat(2, "kinetic_words",
     "On day four, priests recited the whole Babylonian creation epic, the Enuma Elish, in front of Marduk's statue.",
     text="Day 4: the *creation epic* / read to the god", image="img/wm-cuneiform-tablets.jpg", style="replace",
     source="ANE Today (Mirelman 2022)")
beat(2, "viral_podcast",
     "It lasted around twelve days, with processions of the gods' statues through the city.",
     photo="img/wm-babylon-street.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="About *12 days* of festival", text_position="lower",
     source="Database of Religious History: The Akitu festival; ANE Today")
beat(2, "stat_counter",
     "Popular histories say that around four thousand years ago, Babylonians used it to make promises to the gods: pay your debts, return what you borrowed.",
     value="4000", label="years: the usual popular dating of Babylonian New Year promises", eyebrow="THE CLAIM",
     count_at="thousand", color="accent", image="img/wm-babylon-street.jpg", source=HIST)
beat(2, "kinetic_words",
     "Keep your word, and the gods favor you for the year. Break it, and you lose that favor.",
     text="Keep it: *favor* / Break it: *trouble*", image="img/wm-marduk-seal.jpg", style="replace",
     cine_transition="flash", source=HIST)
beat(2, "myth_vs_fact",
     "But hold that loosely. A Yale expert on Mesopotamia, Eckart Frahm, says these festivals centered on thanking the gods, not on resolution-making.",
     title="Did Babylon *invent* resolutions?", myth_label="THE POPULAR VERSION",
     myth_text="Babylonians made New Year's resolutions: repay debts, return borrowed tools.",
     fact_label="THE CAREFUL VERSION",
     fact_text="Akitu centered on thanking the gods and renewing the king. The debt promises come from popular retellings.",
     highlight_phrase="thanking the gods", verdict="PARTLY", a_image="img/wm-babylon-street.jpg",
     b_image="img/wm-cuneiform-tablets.jpg", retention="honesty",
     source="National Geographic (2024), quoting Eckart Frahm, Yale")
beat(2, "viral_podcast",
     "And that royal slap? The tablets that describe it are late, written when Babylon was ruled by Persian and then Greek kings.",
     photo="img/wm-marduk-seal.jpg", visual_look="noir-doc", motion="drift-up", font_style="editorial-essay",
     text="Late tablets, *foreign kings*", text_position="lower", source=AKITU)
beat(2, "kinetic_words",
     "Some scholars think the priests wrote it partly to remind foreign kings who was really in charge.",
     text="A ritual… / or a *power play*?", image="img/wm-cuneiform-tablets.jpg", style="replace",
     cine_transition="ink", source=AKITU)
beat(2, "viral_podcast",
     "But the date we use, January first? For that, we need a god with two faces.",
     photo="img/wm-janus-as.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Next: a god with *two faces*", text_position="upper-side", retention="open-loop",
     cine_tease="a god with two faces")

# =============================================================== 3 · ROME ======================================
beat(3, "chapter_title",
     "Welcome to Rome.",
     number=3, total=8, title="The *two-faced* god", kicker="ROME · 153 TO 45 B.C.", image="img/wm-janus-as.jpg")
beat(3, "name_tag",
     "Meet Janus, god of doorways and beginnings. One face looks back at the old year, one looks forward to the new.",
     name="Janus", role="Roman god of doorways and beginnings", badge="two faces",
     image="img/wm-janus-as.jpg", at="Janus", source="HISTORY.com: New Year's; Sky HISTORY")
beat(3, "kinetic_words",
     "His month? January.",
     text="Janus → / *January*", image="img/wm-janus-as.jpg", size=140, cine_transition="cut", source=HIST)
beat(3, "but_wait",
     "But here's the twist. The early Roman year didn't start in January. It started in March.",
     sub="The year started in *March*", at="twist", image="img/wm-janus-as.jpg", retention="twist",
     source="AAS (US Naval Observatory), Calendar reform; Encyclopaedia Romana")
beat(3, "timeline_track",
     "In 153 B.C., a rebellion in Spain changed that. Rome wanted its new consuls in office sooner, so they started on January first.",
     eyebrow="HOW JANUARY WON", title="A war *moves* New Year", current=2,
     events=[{"date": "Before", "title": "March", "text": "consuls start mid-March", "at": "rebellion"},
             {"date": "153 B.C.", "title": "1 January", "text": "consuls start early for a war in Spain", "at": "consuls"},
             {"date": "45 B.C.", "title": "Julian calendar", "text": "1 January fixed", "at": "January"}],
     source=ROMA)
beat(3, "viral_podcast",
     "Then Julius Caesar inherited a calendar that had drifted about three months out of step with the seasons.",
     photo="img/wm-caesar-tusculum.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Calendar: *3 months* off", text_position="upper-side", source="Britannica: Julian calendar")
beat(3, "kinetic_words",
     "His adviser was an astronomer from Alexandria, Sosigenes, who based the new year on the sun: three hundred and sixty-five and a quarter days.",
     text="Sosigenes: / *365¼ days*", image="img/wm-caesar-tusculum.jpg", style="replace",
     source="Britannica: Julian calendar")
beat(3, "stat_counter",
     "To fix it, he made 46 B.C. four hundred and forty-five days long. It's been called the year of confusion.",
     value="445", label="days in 46 B.C., the 'year of confusion'", eyebrow="THE LONGEST YEAR",
     count_at="forty-five", color="danger", image="img/wm-caesar-tusculum.jpg",
     source="Britannica; BBC Future (2024); Royal Observatory of Belgium")
beat(3, "kinetic_words",
     "On January first, 45 B.C., his new Julian calendar began.",
     text="1 January *45 B.C.* / the Julian calendar", image="img/wm-caesar-tusculum.jpg", style="replace",
     source="Wikipedia/Encyclopaedia Romana: Julian calendar took effect 1 Jan 45 BC")
beat(3, "viral_podcast",
     "And on that day, Romans offered sacrifices to Janus and made promises for the year ahead.",
     photo="img/wm-janus-as.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Offerings + *promises*", text_position="lower",
     source="Sky HISTORY; NPR (2025), quoting Alexis McCrossen, SMU")
beat(3, "quote_cinematic",
     "The poet Ovid asks Janus why people give each other dates, figs and honey. The answer: so the whole year may be sweet, like its beginning.",
     quote="…that the whole course of the year may be *sweet, like its beginning*.", author="Ovid, Fasti I",
     role="Janus answers the poet", year="c. A.D. 8", image="img/wm-janus-as.jpg",
     source="Ovid, Fasti 1.185–188 (trans. J. G. Frazer), theoi.com")
beat(3, "kinetic_words",
     "Then Janus jokes that people like gifts of cash even more than honey.",
     text="Honey is sweet. / *Cash is sweeter.*", image="img/wm-janus-as.jpg", style="replace",
     cine_transition="punch", source="Ovid, Fasti 1.189–194")
beat(3, "question_hook",
     "So Rome gave us January first. Then, for over a thousand years, much of Europe let it go. Why?",
     question="Why did Europe *drop* January 1st?", cta="Keep watching ↓", guess_seconds=0,
     image="img/wm-berry-janvier.jpg", retention="open-loop")

# =============================================================== 4 · KNIGHTS ===================================
beat(4, "chapter_title",
     "We'll get there. First, the Middle Ages, and a story you've probably read. And if you're enjoying this, now's a great moment to subscribe.",
     number=4, total=8, title="Knights and *a pheasant*", kicker="MEDIEVAL EUROPE", image="img/wm-voeu-du-faisan.jpg",
     cine_subscribe={"word": "subscribe", "text": "SUBSCRIBE"})
beat(4, "viral_podcast",
     "Supposedly, every New Year, medieval knights laid their hands on a roasted peacock and renewed their vows of chivalry.",
     photo="img/wm-berry-janvier.jpg", visual_look="warm-essay", motion="zoom-in", font_style="editorial-essay",
     text="The 'peacock vow'", text_position="lower",
     source="Old Farmer's Almanac (popular claim); Slate (2014); History Hit (2023)")
beat(4, "true_false",
     "True or false? Knights took a peacock vow every New Year. Three, two, one... False, or at least unproven.",
     statement="Knights took a *peacock vow* every New Year", verdict="false", verdict_at="False,",
     guess_seconds=3, explanation="The sources for a *yearly New Year* vow are thin.", image="img/wm-voeu-du-faisan.jpg",
     retention="re-hook", source="Slate (2014): sourcing dubious; History Hit (2023): tricky to pin down")
beat(4, "kinetic_words",
     "What is real is a famous poem from around 1312, the Vows of the Peacock, where knights and ladies swear boastful vows over a peacock at a feast.",
     text="1312: *Vows of the Peacock* / a poem, not a calendar", image="img/wm-voeu-du-faisan.jpg", style="replace",
     source="Fordham French of Italy; English Heritage; Arlima")
beat(4, "viral_podcast",
     "And one real bird-vow party. Lille, February 17th, 1454. Philip the Good, Duke of Burgundy, throws a feast.",
     photo="img/wm-voeu-du-faisan.jpg", visual_look="vibrant-hook", motion="pan-right", font_style="cinema-impact",
     text="Lille · *17 February 1454*", text_position="upper-side",
     source="Wikipedia: Feast of the Pheasant; BnF Essentiels")
beat(4, "kinetic_words",
     "The year before, Constantinople had fallen to the Ottomans. Philip wants a crusade.",
     text="1453: Constantinople *falls* / 1454: a crusade?", image="img/wm-voeu-du-faisan.jpg", style="replace",
     source="Wikipedia: Feast of the Pheasant")
beat(4, "viral_podcast",
     "According to the chroniclers, there's an actor riding an elephant, and musicians playing inside a giant pie.",
     photo="img/wm-voeu-du-faisan.jpg", visual_look="warm-essay", motion="zoom-out", font_style="viral-sans",
     text="An elephant. *A pie band.*", text_position="lower",
     cine_slam=[{"word": "pie", "text": "A GIANT PIE.", "size": 130, "hold": 0.5}],
     source="Wikipedia: Feast of the Pheasant (Olivier de la Marche, Mathieu d'Escouchy)")
beat(4, "viral_podcast",
     "Then a live pheasant in a golden collar is brought in, and nearly two hundred knights swear to go on crusade.",
     photo="img/wm-voeu-du-faisan.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Nearly 200 knights *swear*", text_position="upper-side",
     source="BnF Essentiels: Vœux du Faisan, Lille 1454")
beat(4, "stat_counter",
     "How many of them actually went on that crusade? None. It never took place.",
     value="0", label="crusades launched after the Oath of the Pheasant", eyebrow="THE RESULT",
     count_at="None.", color="danger", image="img/wm-voeu-du-faisan.jpg",
     sfx=[{"type": "vinyl-stop", "word": "place"}], source="Wikipedia: Feast of the Pheasant")
beat(4, "kinetic_words",
     "Two hundred knights, one bird, and a promise broken by all of them. Very relatable.",
     text="200 knights. 1 bird. / *0 crusades.*", image="img/wm-voeu-du-faisan.jpg", style="replace",
     cine_transition="flash", retention="payoff")
beat(4, "question_hook",
     "Now, remember that secret I promised you about January first?",
     question="Remember the *January 1st* secret?", cta="Here it comes ↓", guess_seconds=0,
     image="img/wm-berry-janvier.jpg", retention="callback")

# =============================================================== 5 · THE YEAR THAT STARTED IN MARCH ============
beat(5, "chapter_title",
     "Here it is.",
     number=5, total=8, title="The year that started *in March*", kicker="1582 TO 1752",
     image="img/wm-hogarth-election.jpg", retention="callback")
beat(5, "viral_podcast",
     "In medieval Europe, church leaders replaced January first with days that carried more religious meaning, like Christmas or March twenty-fifth.",
     photo="img/wm-berry-janvier.jpg", visual_look="warm-essay", motion="pan-left", font_style="editorial-essay",
     text="New Year: *25 Dec* or *25 March*", text_position="lower", source="HISTORY.com: New Year's")
beat(5, "define_term",
     "In England, the official year began on March twenty-fifth: Lady Day, the Feast of the Annunciation.",
     term="Lady Day", phonetic="/ˈleɪdi deɪ/", pos="noun",
     definition="25 March, the Feast of the Annunciation: England's *legal New Year* until 1752",
     example="the day after 24 March 1642 was 25 March 1643", eyebrow="THE KEY WORD", highlight_at="Lady",
     image="img/wm-berry-janvier.jpg", source=CAL)
beat(5, "kinetic_words",
     "So in England, the day after March twenty-fourth, 1642, was March twenty-fifth, 1643.",
     text="24 March *1642* → / 25 March *1643*", image="img/wm-hogarth-election.jpg", style="replace",
     cine_transition="flash", source="adsb.co.uk: Calendar reform in England, 1752; Nottingham")
beat(5, "name_tag",
     "In 1582, Pope Gregory the Thirteenth reformed the calendar, and January first became New Year's Day again across much of Catholic Europe.",
     name="Gregory XIII", role="Pope · Gregorian calendar", badge="1582",
     image="img/wm-gregory-xiii.jpg", at="Gregory", source="HISTORY.com: New Year's; Encyclopedia Virginia")
beat(5, "kinetic_words",
     "Scotland switched to January first in 1600.",
     text="Scotland: *1 January 1600*", image="img/wm-hogarth-election.jpg", style="replace",
     source="National Records of Scotland; ScotlandsPeople")
beat(5, "stat_counter",
     "England, Wales and the American colonies? Not until 1752. That made 1751 a short year: just two hundred and eighty-two days.",
     value="282", label="days in England's legal year 1751 (25 March to 31 December)", eyebrow="THE SHORTEST YEAR",
     count_at="eighty-two", color="danger", image="img/wm-hogarth-election.jpg",
     source="Calendar (New Style) Act 1750; Mass.gov Trial Court Law Libraries; Wikipedia")
beat(5, "name_tag",
     "It even changed George Washington's birthday. He was born on February 11th, 1731, by the old calendar. After 1752, that became February 22nd, 1732.",
     name="George Washington", role="born 11 Feb 1731 (Old Style)", badge="now 22 Feb 1732",
     image="img/wm-hogarth-election.jpg", at="Washington", retention="re-hook",
     source="US National Archives: George Washington's Birthday; Mount Vernon")
beat(5, "viral_podcast",
     "Then, in September 1752, Britain skipped eleven days. The second of September was followed by the fourteenth.",
     photo="img/wm-hogarth-election.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="2 Sept → *14 Sept* 1752", text_position="upper-side",
     cine_slam=[{"word": "eleven", "text": "11 DAYS GONE.", "size": 120, "hold": 0.6}],
     source="Calendar (New Style) Act 1750, s.1 (legislation.gov.uk)")
beat(5, "bad_vs_good",
     "Here's the strange part. People in England already celebrated New Year on January first. But on paper, the year number didn't change until March.",
     bad="Party: *1 January*", good="Year number: *25 March*",
     bad_label="WHAT PEOPLE CELEBRATED", good_label="WHAT THE LAW SAID", bad_at="celebrated", good_at="paper",
     title="Two New Years *at once*", retention="re-hook",
     source="ProQuest/Cecil Papers dating guide; ScotlandsPeople")
beat(5, "kinetic_words",
     "That's why old documents have double dates, like 1699 slash 1700.",
     text="1 February / *1699/1700*", image="img/wm-hogarth-election.jpg", style="replace",
     source="National Records of Scotland (double-dating)")
beat(5, "question_hook",
     "So January first finally won. But when did people start writing down promises to themselves, the way we do?",
     question="Who wrote the *first* resolution list?", cta="Next ↓", guess_seconds=0,
     image="img/wm-lady-writing.jpg", retention="open-loop")

# =============================================================== 6 · CHAPELS TO NEWSPAPERS =====================
beat(6, "chapter_title",
     "From chapels to newspapers.",
     number=6, total=8, title="From chapels *to newspapers*", kicker="1671 TO 1813", image="img/wm-lady-writing.jpg")
beat(6, "viral_podcast",
     "Scotland, January 2nd, 1671. The writer Anne Halkett heads a page in her diary with one word: Resolutions.",
     photo="img/wm-lady-writing.jpg", visual_look="warm-essay", motion="push-drift", font_style="editorial-essay",
     text="2 January 1671: *'Resolutions'*", text_position="lower",
     cine_slam=[{"word": "Resolutions", "text": "RESOLUTIONS.", "size": 120, "hold": 0.5}], source=MW)
beat(6, "quote_cinematic",
     "Most are religious pledges, drawn from the Bible. One reads: I will not offend any more.",
     quote="I will not offend *any more*.", author="Anne Halkett", role="diary, headed 'Resolutions'",
     year="1671", image="img/wm-lady-writing.jpg", source=MW)
beat(6, "viral_podcast",
     "In New England, the young theologian Jonathan Edwards wrote seventy resolutions, including one never to speak evil of anyone without good reason.",
     photo="img/wm-lady-writing.jpg", visual_look="noir-doc", motion="pan-left", font_style="documentary-clean",
     text="Jonathan Edwards: *70 resolutions*", text_position="lower",
     source="National Geographic (2024), quoting Candida Moss")
beat(6, "name_tag",
     "Then came John Wesley, the founder of Methodism, and his Covenant Service: a whole congregation renewing its promises to God.",
     name="John Wesley", role="Founder of Methodism", badge="Covenant Service",
     image="img/wm-wesley-romney.jpg", at="Wesley", source="Dictionary of Methodism in Britain and Ireland")
beat(6, "true_false",
     "Quick one. True or false? Wesley's first Covenant Service was held on New Year's Day. Three, two, one... False.",
     statement="The first Covenant Service was held on *New Year's Day*", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="It was *11 August 1755*, in Spitalfields, London.", image="img/wm-wesley-romney.jpg",
     retention="re-hook", source="DMBI; UMC Discipleship Ministries")
beat(6, "viral_podcast",
     "It was August 11th, 1755, at the French church in Spitalfields, London. Wesley wrote that about eighteen hundred people stood up in assent.",
     photo="img/wm-wesley-romney.jpg", visual_look="noir-doc", motion="zoom-out", font_style="documentary-clean",
     text="11 Aug 1755 · *about 1,800 people*", text_position="upper-side",
     source="Wesley's Journal, via Wikipedia: Covenant Renewal Service; Buckeystown UMC")
beat(6, "kinetic_words",
     "Only later did it move to New Year's Day, and then to the first Sunday of January, where many Methodists still hold it.",
     text="Later: *New Year's Day* / then the first Sunday", image="img/wm-wesley-romney.jpg", style="replace",
     source="Hahn, Hardy & Lewis, Didache 10:2 (2011); DMBI")
beat(6, "viral_podcast",
     "By 1802, resolutions were familiar enough to mock. Walker's Hibernian Magazine printed a list of obviously fake ones.",
     photo="img/wm-newyear-card.jpg", visual_look="vibrant-hook", motion="pan-right", font_style="viral-sans",
     text="1802: *fake* resolutions", text_position="lower", source=MW)
beat(6, "quote_cinematic",
     "My favorite: the physicians have resolved to prescribe no more than is necessary, and to be very moderate in their fees.",
     quote="…to prescribe no more than is necessary, and to be *very moderate in their fees*.",
     author="Walker's Hibernian Magazine", role="satire", year="1802", image="img/wm-newyear-card.jpg", source=MW)
beat(6, "annotate_text",
     "And on January 1st, 1813, a Boston newspaper used the phrase New Year resolutions, one of its earliest known appearances. Listen to this.",
     eyebrow="BOSTON · 1 JANUARY 1813", paper="light",
     text="multitudes of people… who will sin all the month of December, with a serious determination of beginning the new year with new resolutions and new behaviour",
     marks=[{"phrase": "sin all the month of December", "kind": "highlight", "at": "Listen"},
            {"phrase": "new resolutions and new behaviour", "kind": "underline", "at": "resolutions"}],
     source=MW)
beat(6, "kinetic_words",
     "Sin all December, start fresh in January. Two hundred years later, sound familiar?",
     text="Sin all December. / *Start fresh in January.*", image="img/wm-newyear-card.jpg", size=120,
     cine_transition="cut", cine_freeze={"word": "familiar", "text": "FAMILIAR?", "hold": 1.2}, retention="you-moment")
beat(6, "viral_podcast",
     "Even the skeptics are old. In 1937, a Florida newspaper ran psychologists saying New Year's resolutions don't work.",
     photo="img/wm-newyear-card.jpg", visual_look="warm-essay", motion="drift-up", font_style="documentary-clean",
     text="1937: 'resolutions *don't work*'", text_position="lower",
     source="National Geographic (2024): Fort Myers News-Press, 30 Dec 1937")
beat(6, "question_hook",
     "So after all this practice, how many of us really break them? You've probably heard a number.",
     question="What share of resolutions *fail*?", options=["50%", "80%", "92%"], guess_seconds=3,
     image="img/wm-snow-joggers.jpg", retention="open-loop")

# =============================================================== 7 · THE NUMBERS (short) =======================
beat(7, "chapter_title",
     "The famous one is ninety-two percent.",
     number=7, total=8, title="The number *that isn't real*", kicker="THE NUMBERS", image="img/wm-snow-joggers.jpg")
beat(7, "true_false",
     "True or false? Science shows ninety-two percent of resolutions fail. Three, two, one... False. Nobody can find that study.",
     statement="Science shows *92%* of resolutions fail", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="Traced to a stats website, *not* a published study.", image="img/wm-snow-joggers.jpg",
     retention="re-hook", source="Skeptics Stack Exchange (2017); New Scientist (2025)")
beat(7, "kinetic_words",
     "It traces back to a statistics website that credited a university, and an informal survey about people who always succeed.",
     text="'8% succeed'? / *8% always* succeed", image="img/wm-snow-joggers.jpg", style="replace",
     source="Skeptics Stack Exchange (2017)")
beat(7, "study_card",
     "A real study from 1988 followed two hundred resolvers. Seventy-seven percent kept going for a week. Nineteen percent, for two years.",
     eyebrow="A REAL STUDY · 1988", authors="Norcross & Vangarelli", journal="Journal of Substance Abuse",
     sample="200 New Year's resolvers, followed 2 years",
     finding="Most resolutions fade, but *slowly*, not on one day.",
     stats="1 week: 77% | accent\n2 years: 19% | danger", image="img/wm-snow-joggers.jpg",
     source="PubMed 2980864")
beat(7, "bad_vs_good",
     "And a 2002 study found that after six months, forty-six percent of resolvers were still on track, against four percent of similar people who never made a resolution.",
     bad="No resolution: *4%*", good="Made a resolution: *46%*",
     bad_label="WANTED TO CHANGE, NO RESOLUTION", good_label="NEW YEAR'S RESOLVERS", bad_at="four", good_at="forty-six",
     title="After *six months*", source="Norcross, Mrykalo & Blagys (2002), J Clin Psychol, PubMed 11920693")
beat(7, "kinetic_words",
     "Small, self-reported, probably optimistic. But nothing like ninety-two percent failure.",
     text="Self-reported. *Optimistic.* / Not 92%.", image="img/wm-snow-joggers.jpg", style="replace",
     retention="honesty")
beat(7, "viral_podcast",
     "And Quitter's Day? In 2018, the fitness app Strava saw its biggest dip in workouts on the second Friday of January. In 2027, that's January 8th.",
     photo="img/wm-snow-joggers.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="'Quitter's Day': *8 Jan 2027*", text_position="upper-side",
     source="Cycling Weekly (12 Jan 2018), Strava methodology")
beat(7, "kinetic_words",
     "One app, one dip, and its later dates moved around. Not a law of nature.",
     text="One app. One dip. / *Not a law.*", image="img/wm-snow-joggers.jpg", style="replace",
     source="endurance.biz (2020); Women's Running (2019)")
beat(7, "viral_podcast",
     "Psychologists even have a name for why January first still works: the fresh start effect. In one study, Google searches for diet jumped about eighty-two percent at the start of a new year.",
     photo="img/wm-winter-sunrise.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="'Diet' searches: *+82%* in January", text_position="lower",
     source="Dai, Milkman & Riis (2014), Management Science 60(10)")
beat(7, "kinetic_words",
     "Which means Caesar's calendar is still nudging us, two thousand years later. But what does that make your resolution?",
     text="Caesar's calendar, / *still nudging you*", image="img/wm-caesar-tusculum.jpg", style="replace",
     cine_transition="ink", retention="callback")

# =============================================================== 8 · ENDING ====================================
beat(8, "chapter_overview",
     "Babylon, Rome, Lille, London, Boston. Four thousand years of New Year promises, made and broken.",
     mode="complete", title="Journey *complete*", eyebrow="ENGLISH CONVEY · HISTORY",
     reveal_words=["Babylon", "Rome", "Lille", "London", "Boston"])
beat(8, "versus_split",
     "So if your resolution wobbles this January, remember: a Babylonian king got slapped for his. You just have to start again on Monday.",
     a_title="BABYLON", a_sub="a slap and a vow", b_title="YOU", b_sub="a fresh Monday",
     a_image="img/wm-marduk-seal.jpg", b_image="img/wm-winter-sunrise.jpg", winner="b", winner_at="Monday",
     winner_label="EASIER", retention="callback")
beat(8, "question_hook",
     "Your turn. What's the longest you've ever kept a New Year's resolution? Tell me in the comments.",
     question="Your *longest-kept* resolution?", cta="Tell me in the comments", guess_seconds=0,
     image="img/wm-fireworks.jpg", retention="comment-question")
beat(8, "end_screen",
     "And for another promise that history didn't keep, watch what happened when Christmas itself was banned.",
     question="Next: *Christmas* was banned", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "Christmas Was Banned. Here's Why It Backfired", "image": "img/wm-holly-snow.jpg"}],
     image="img/wm-fireworks.jpg", retention="tease")
