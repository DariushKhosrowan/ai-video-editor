# -*- coding: utf-8 -*-
"""The Winter London Partied on a Frozen River (English Convey) — SOURCE OF THE NARRATION.

Native English script. Facts: only F1–F40 of ../FACT-AUDIT.md (every one opened and checked on 2026-12-14).
One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · LONDON 1684", "short": "Cold open", "image": "img/ff-hondius-1684.jpg"},
    {"title": "WHEN RIVERS FROZE", "short": "The cold", "image": "img/lia-avercamp.jpg"},
    {"title": "THE GREAT FROST", "short": "1683–84", "image": "img/ff-bridge-1684.jpg"},
    {"title": "PRINTED ON THE ICE", "short": "The king's card", "image": "img/ff-card-1684.jpg"},
    {"title": "THIN ICE", "short": "The dark side", "image": "img/ff-rotherhithe-1789.jpg"},
    {"title": "THE LAST FAIR", "short": "1814", "image": "img/ff-clennell-1814.jpg"},
    {"title": "THE REAL CULPRIT", "short": "The bridge", "image": "img/lb-dejongh.jpg"},
    {"title": "COULD IT HAPPEN AGAIN?", "short": "Today", "image": "img/lb-havasu.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


WIKI = "Wikipedia: River Thames frost fairs (rev. 1377661786)"
LMU = "London Museum: Frost fairs, festivities on a frozen River Thames"
LMC = "London Museum: Frost-fair keepsake by G. Croom, 1684 (NN18211)"
EVE = "The Diary of John Evelyn (ed. Bray), 6-24 Jan & 4-5 Feb 1684"
BBC = "BBC News Magazine (de Castella, 28 Jan 2014): When an elephant walked on the frozen Thames"
THP = "The History Press: The last Thames frost fair"
HUK = "Historic UK: The Thames Frost Fairs"
LOC = "Lockwood et al. (2017), Frost fairs, sunspots and the Little Ice Age, Astronomy & Geophysics 58(2)"
OLD = "Old and New London vol. 3 (1878) / Bodleian John Johnson Collection: the royal keepsake"
LB = "Wikipedia: London Bridge (medieval bridge; 1831 bridge)"
HAV = "Wikipedia: London Bridge (Lake Havasu City)"
EMB = "Wikipedia: Victoria Embankment"
ANNE = "Wikipedia: Anne, Queen of Great Britain"
CHIP = "Wikipedia: Chipperfield's Circus (family history)"
HOP = "History of Parliament (Rogers, 8 Dec 2026): the Frost Fair of 1739-40"
MET = "Met Office blog (30 Nov 2026): winter outlook; London Now (28 Nov 2026)"
GF = "Wikipedia: Great Frost of 1683-84; Manley (2011), Weather 66(5)"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "London, the ninth of January, 1684. A man named John Evelyn walks across the River Thames.",
     photo="img/ff-hondius-1684.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="9 January *1684*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.5}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "London,", "text": "LONDON.", "size": 150, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=EVE)
beat(1, "kinetic_words",
     "Not over a bridge. On the water itself, frozen so hard that people have built a street on it.",
     text="Not over a bridge. / *On* the river", image="img/ff-wyke-1684.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "street"}], source=EVE)
beat(1, "viral_podcast",
     "Shops, pubs, coaches, a bull fight, and a printing press that sells you your own name.",
     photo="img/ff-bridge-1684.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="A city *on the ice*", text_position="lower", retention="hook-evidence", source=f"{EVE}; {WIKI}")
beat(1, "kinetic_words",
     "London did this for two hundred years. Then, after 1814, never again.",
     text="After 1814: / *never again*", image="img/ff-clennell-1814.jpg", style="replace",
     sfx=[{"type": "vinyl-stop", "word": "again."}], source=f"{WIKI}; {LMU}")
beat(1, "viral_podcast",
     "Most people blame the weather. But stay to the end, and you'll meet the real culprit. (pause)",
     photo="img/lb-havasu.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="The real *culprit*?", text_position="upper-side", retention="payoff-promise", cine_tease="real culprit",
     source=f"{BBC}; {THP}")
beat(1, "question_hook",
     "So why did it freeze, and why can't it now?",
     question="Why did the Thames *stop freezing*?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/ff-hondius-1677.jpg", retention="question")
beat(1, "chapter_overview",
     "Here's the route: the cold, the great frost, the king's souvenir, the danger, the last fair, and the culprit.",
     mode="overview", title="The *route*", eyebrow="ENGLISH CONVEY · THE FROST FAIRS",
     reveal_words=["cold,", "frost,", "souvenir,", "danger,", "fair,", "culprit."])

# =============================================================== 2 · WHEN RIVERS FROZE ==========================
beat(2, "chapter_title",
     "First, a quick question: how cold was it back then?",
     number=2, total=8, title="When rivers *froze*", kicker="1300s – 1800s", subtitle="Europe's long cold spell",
     image="img/lia-avercamp.jpg")
beat(2, "define_term",
     "Historians call this period the Little Ice Age: centuries when winters in Europe were often harsher than today.",
     term="Little Ice Age", phonetic="/ˌlɪtl ˈaɪs eɪdʒ/", pos="noun",
     definition="a long period of *cooler climate*, roughly the 1300s to the mid-1800s",
     example="not a real ice age: a few tenths of a degree, but bitter winters",
     eyebrow="THE KEY WORD", highlight_at="Age:", image="img/lia-bruegel.jpg", source=f"{LMU}; {LOC}")
beat(2, "viral_podcast",
     "In the Netherlands, frozen canals turned into skating parties. In London, the big prize was the Thames.",
     photo="img/lia-avercamp.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Dutch canals → *the Thames*", text_position="lower", source=f"{WIKI}; {LOC}")
beat(2, "viral_podcast",
     "Royals joined in. In the 1530s, Henry the Eighth rode a sleigh along the frozen river to Greenwich.",
     photo="img/lb-visscher.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Henry VIII, *by sleigh*", text_position="upper-side", source=f"{WIKI}; {LOC}")
beat(2, "stat_counter",
     "Between 1400 and 1831, records show the Thames froze over at London in twenty-four winters.",
     value="24", label="winters the Thames froze over at London, 1400–1831", eyebrow="THE RECORD",
     count_at="twenty-four", color="accent", image="img/ff-hondius-1677.jpg", source=f"{WIKI}; {LMU}")
beat(2, "kinetic_words",
     "That's rare: on average, once every eighteen years. Not every winter, like the legend says.",
     text="Once every *18 years*", image="img/ff-hondius-1677.jpg", style="replace", source=WIKI)
beat(2, "viral_podcast",
     "And here's a clue. Look closely at almost any painting of a frost fair. There's always the same thing in the background.",
     photo="img/ff-bridge-1684.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="A clue *in the background*", text_position="upper-side", retention="open-loop",
     shot={"from": {"x": 50, "y": 50, "z": 1.0}, "to": {"x": 50, "y": 30, "z": 1.45}}, source=LOC)
beat(2, "but_wait",
     "Keep that in mind. Because first, we need to talk about the coldest winter England has ever measured.",
     sub="The *coldest* winter", at="coldest", image="img/ff-wyke-1684.jpg", retention="open-loop")

# =============================================================== 3 · THE GREAT FROST ============================
beat(3, "chapter_title",
     "The winter of 1683 into 1684. They called it the Great Frost.",
     number=3, total=8, title="The great *frost*", kicker="LONDON · 1683–84", subtitle="The most famous frost fair",
     image="img/ff-bridge-1684.jpg", source=GF)
beat(3, "viral_podcast",
     "The river froze for about two months. In London, the ice was reported to be about eleven inches thick.",
     photo="img/ff-hondius-1684.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="≈ 2 months · *11 inches* of ice", text_position="upper-side", source=f"{WIKI}; {GF}")
beat(3, "stat_counter",
     "England's temperature record goes back to 1659. And this is still the coldest winter in it.",
     value="1659", label="start of the Central England Temperature record", eyebrow="THE COLDEST WINTER",
     count_at="1659.", color="accent", image="img/ff-wyke-1684.jpg", source=f"{GF}; {THP}")
beat(3, "name_tag",
     "Our guide is John Evelyn, a gardener, writer and diarist, who wrote down almost everything he saw.",
     name="John Evelyn", role="Diarist and writer · 1620–1706", badge="1684",
     image="img/p-evelyn.jpg", at="Evelyn,", source=EVE)
beat(3, "viral_podcast",
     "On the sixth of January, he writes: the river quite frozen. Three days later, he walks across it.",
     photo="img/ff-hondius-1684.jpg", visual_look="warm-essay", motion="pan-right", font_style="editorial-essay",
     text="'The river *quite frozen*'", text_position="upper-side", source=EVE)
beat(3, "annotate_text",
     "He sees streets of booths, where they roast meat and sell goods, quite across as in a town. Coaches, carts and horses pass over.",
     eyebrow="JOHN EVELYN'S DIARY · 9 JAN 1684", paper="light",
     text="…streets of booths, in which they roasted meat… quite across as in a town, but coaches, carts, and horses passed over.",
     marks=[{"phrase": "streets of booths", "kind": "highlight", "at": "streets"},
            {"phrase": "as in a town", "kind": "underline", "at": "town."}],
     image="img/ff-print-1683.jpg", source=EVE)
beat(3, "viral_podcast",
     "By late January, there's horse racing, puppet shows, sledges, skating, and bull-baiting, all on the ice.",
     photo="img/ff-print-1683.jpg", visual_look="noir-doc", motion="pan-left", font_style="viral-sans",
     text="Races · puppets · *bull-baiting*", text_position="lower", source=f"{EVE}; {LMU}")
beat(3, "kinetic_words",
     "Evelyn called it a carnival on the water.",
     text="'A carnival / on the *water*'", image="img/ff-bridge-1684.jpg", size=140, cine_transition="flash",
     sfx=[{"type": "vine-boom", "word": "carnival"}], source=f"{EVE}; {LMU}")
beat(3, "viral_podcast",
     "And near Whitehall, an ox was roasted whole on the ice. One eyewitness wrote that the King and Queen ate part of it.",
     photo="img/ff-charles-iln.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="A whole ox, *roasted on ice*", text_position="upper-side", source=WIKI)
beat(3, "viral_podcast",
     "But on land, it was a disaster: trees split in the cold, deer died in the parks, and fuel cost so much the poor needed charity.",
     photo="img/ff-hondius-1677.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="On land: *a disaster*", text_position="upper-side", retention="evidence", source=EVE)
beat(3, "but_wait",
     "And yet the most famous thing from this fair isn't a painting or a diary. It's a little slip of paper, made for a king.",
     sub="A slip of paper, *for a king*", at="king.", image="img/ff-card-1684.jpg", retention="open-loop")

# =============================================================== 4 · PRINTED ON THE ICE =========================
beat(4, "chapter_title",
     "Among the booths, someone has set up a printing press. On the ice.",
     number=4, total=8, title="Printed *on the ice*", kicker="THE THAMES · JANUARY 1684", image="img/ff-card-1684.jpg")
beat(4, "viral_podcast",
     "Evelyn writes that people, and especially ladies, loved having their names printed, with the date, and the words: printed on the Thames.",
     photo="img/ff-print-1684.jpg", visual_look="warm-essay", motion="pan-left", font_style="editorial-essay",
     text="Your name, *printed on the Thames*", text_position="upper-side", source=f"{EVE}; {LMC}")
beat(4, "stat_counter",
     "It cost sixpence a name. And the printer was said to be making five pounds a day.",
     value="5", prefix="£", label="a day: the printer's estimated takings, at sixpence a name", eyebrow="THE FIRST SOUVENIR",
     count_at="five", color="accent", image="img/ff-print-1684.jpg", source=f"{EVE}; {WIKI}")
beat(4, "kinetic_words",
     "Basically, a selfie from 1684: proof that you were there.",
     text="A *selfie* / from 1684", image="img/ff-card-1684.jpg", style="replace", cine_transition="punch",
     source="The Conversation / Open University (22 Dec 2022): frost-fair cards 'before the selfie'")
beat(4, "name_tag",
     "Then a royal party arrives: King Charles the Second, with his family.",
     name="Charles II", role="King of England, Scotland and Ireland · 1660–1685", badge="1684",
     image="img/p-charles2.jpg", at="Charles", source=f"{LMU}; {OLD}")
beat(4, "viral_podcast",
     "A card printed for them on the thirty-first of January, 1684, still survives. It's in the London Museum today.",
     photo="img/ff-card-1684.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="31 January 1684 · *it survives*", text_position="upper-side", source=f"{LMC}; {LMU}")
beat(4, "viral_podcast",
     "It lists Charles, King. James, Duke. Katharine, Queen. Mary, Duchess. Ann, Princess. George, Prince. And one more name.",
     photo="img/ff-card-1684.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Six royals… and *one more*", text_position="lower",
     shot={"from": {"x": 40, "y": 30, "z": 1.3}, "to": {"x": 40, "y": 55, "z": 1.3}}, source=OLD)
beat(4, "question_hook",
     "The seventh name is Hans in Kelder. Who do you think that was? Take a guess.",
     question="Who was *Hans in Kelder*?", options=["A servant", "A dog", "A baby"],
     guess_seconds=3, image="img/ff-card-1684.jpg", retention="question")
beat(4, "define_term",
     "Hans in Kelder is Dutch. It means Jack in the cellar: an old joke for a baby that isn't born yet.",
     term="Hans in Kelder", phonetic="/ˌhɑːns ɪn ˈkɛldər/", pos="Dutch phrase",
     definition="'Jack in the cellar': a joke for *an unborn baby*", example="Princess Anne was pregnant in January 1684",
     eyebrow="THE SEVENTH NAME", highlight_at="cellar:", image="img/ff-card-1684.jpg", retention="payoff", source=OLD)
beat(4, "viral_podcast",
     "Princess Anne, the future queen, was pregnant. Sadly, the baby was stillborn that May. Its only name is on a souvenir printed on a frozen river.",
     photo="img/ff-card-1684.jpg", visual_look="noir-doc", motion="zoom-in", font_style="editorial-essay",
     text="Its only name, *printed on ice*", text_position="upper-side", cine_transition="ink", source=ANNE)
beat(4, "viral_podcast",
     "One more story: the Chipperfield circus family says it began at this fair, with James Chipperfield's performing animals. It's a family legend.",
     photo="img/ff-print-1683.jpg", visual_look="vibrant-hook", motion="pan-left", font_style="viral-sans",
     text="A circus born on ice? *Legend*", text_position="lower", source=CHIP)
beat(4, "kinetic_words",
     "On the fourth of February, the thaw began, and the booths came down. But ice doesn't always melt politely.",
     text="The thaw / is *not polite*", image="img/ff-rotherhithe-1789.jpg", style="replace", retention="open-loop",
     source=EVE)

# =============================================================== 5 · THIN ICE ===================================
beat(5, "chapter_title",
     "Because a frozen river isn't only a party. It can kill. And if you're enjoying this story, now's a great moment to subscribe.",
     number=5, total=8, title="Thin *ice*", kicker="1739 · 1789", image="img/ff-rotherhithe-1789.jpg",
     cine_subscribe={"word": "subscribe.", "text": "SUBSCRIBE"})
beat(5, "viral_podcast",
     "Think about who lost out. Watermen rowed Londoners across the river for a living. When it froze, they had no work at all.",
     photo="img/lb-scott.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="No river = *no wages*", text_position="lower", source=f"{BBC}; {THP}")
beat(5, "define_term",
     "That's what a waterman was: a London boatman, the taxi driver of the river.",
     term="waterman", phonetic="/ˈwɔːtəmən/", pos="noun",
     definition="a boatman who *rowed passengers* across and along the Thames", example="the river's taxi drivers",
     eyebrow="THE KEY WORD", highlight_at="waterman", image="img/lb-scott.jpg", source=f"{BBC}; {THP}")
beat(5, "viral_podcast",
     "In the winter of 1739 into 1740, the river froze for about eight weeks. Fuel ran short, and Parliament asked the king to enforce the price laws on coal.",
     photo="img/ff-hondius-1677.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="1740: *8 weeks* frozen", text_position="upper-side", source=f"{LOC}; {HOP}")
beat(5, "viral_podcast",
     "Then there's 1789, downriver at Rotherhithe. A captain tied his ship to a riverside pub, with a cable around a beam of the house.",
     photo="img/ff-rotherhithe-1789.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Rotherhithe · *1789*", text_position="upper-side", source=f"{HUK}; {WIKI}")
beat(5, "kinetic_words",
     "In the night, the ice moved the ship. The cable held. The house didn't.",
     text="The cable held. / The house *didn't*", image="img/ff-rotherhithe-1789.jpg", style="replace", cine_transition="cut",
     sfx=[{"type": "vine-boom", "word": "didn't."}], source=HUK)
beat(5, "stat_counter",
     "The pub was pulled to the ground. Five people asleep in their beds were killed.",
     value="5", label="people killed when a ship pulled down a Rotherhithe pub, 1789", eyebrow="GENTLEMAN'S MAGAZINE",
     count_at="Five", color="danger", image="img/ff-rotherhithe-1789.jpg", source=f"{HUK}; {WIKI}")
beat(5, "chapter_progress",
     "So that's the danger. Now, the most famous fair of all, and the one with an elephant.",
     current=5, title="Next: the last fair", label="ENGLISH CONVEY", image="img/ff-clennell-1814.jpg",
     retention="open-loop")

# =============================================================== 6 · THE LAST FAIR =============================
beat(6, "chapter_title",
     "February 1814. George the Third is king, and Napoleon is losing his war.",
     number=6, total=8, title="The *last* fair", kicker="LONDON · 1 FEB 1814", image="img/ff-clennell-1814.jpg",
     source=f"{BBC}; {THP}")
beat(6, "stat_counter",
     "That January averaged minus two point nine degrees, one of the coldest Januaries on record.",
     value="-2.9", suffix="°C", label="average temperature, January 1814 (Central England)", eyebrow="THE BIG CHILL",
     count_at="nine", color="accent", image="img/ff-clennell-1814.jpg", source=f"{BBC}; {THP}")
beat(6, "viral_podcast",
     "On the first of February, the fair opens between Blackfriars Bridge and London Bridge. The watermen charge two or three pence just to step onto the ice.",
     photo="img/ff-clennell-1814.jpg", visual_look="vibrant-hook", motion="pan-right", font_style="viral-sans",
     text="Blackfriars → *London Bridge*", text_position="lower", source=f"{WIKI}; {BBC}")
beat(6, "viral_podcast",
     "The main path gets a street sign, the City Road. There's gin, hot spiced beer, and a pop-up pub called the City of Moscow.",
     photo="img/ff-clennell-1814.jpg", visual_look="noir-doc", motion="pan-left", font_style="viral-sans",
     text="Welcome to *City Road*", text_position="lower", source=f"{THP}; {HUK}")
beat(6, "question_hook",
     "And then comes the strangest visitor of all. What do you think walked across the ice? Take a guess.",
     question="What *walked across* the ice?", options=["A bear", "A camel", "An elephant"],
     guess_seconds=3, image="img/ff-clennell-1814.jpg", retention="question")
beat(6, "kinetic_words",
     "According to reports, someone led an elephant across the river, below Blackfriars Bridge.",
     text="An *elephant* / on the Thames", image="img/ff-clennell-1814.jpg", size=140, cine_transition="flash",
     sfx=[{"type": "vine-boom", "word": "elephant"}], retention="payoff", source=f"{BBC}; {THP}; {WIKI}")
beat(6, "viral_podcast",
     "The printers are back too, around ten presses. One printer, George Davis, prints a whole book on the ice: a hundred and twenty-four pages, called Frostiana.",
     photo="img/ff-print-1684.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="A book printed *on ice*", text_position="upper-side", source=f"{WIKI}; {LMC}; {THP}")
beat(6, "kinetic_words",
     "But the party lasts just four days.",
     text="Just *4 days*", image="img/ff-clennell-1814.jpg", size=150, cine_transition="cut", source=f"{WIKI}; {BBC}")
beat(6, "viral_podcast",
     "On the fifth of February, snow turns to rain and the ice cracks. Accounts say some people drowned. Nobody knew it was the very last frost fair.",
     photo="img/ff-hondius-1677.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="5 Feb: *the last* frost fair", text_position="upper-side", source=f"{THP}; {WIKI}")
beat(6, "but_wait",
     "Winters stayed cold for decades after that. So why did the fairs simply stop?",
     sub="Why did they *stop*?", at="stop?", image="img/lb-dejongh.jpg", retention="open-loop")

# =============================================================== 7 · THE REAL CULPRIT ===========================
beat(7, "chapter_title",
     "Remember the clue in the background of every painting? Here it is: Old London Bridge.",
     number=7, total=8, title="The real *culprit*", kicker="OLD LONDON BRIDGE", image="img/lb-dejongh.jpg",
     retention="callback", source=f"{LOC}; {LB}")
beat(7, "viral_podcast",
     "Finished in 1209, it was more like a street than a bridge, lined with houses and shops.",
     photo="img/lb-visscher.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Houses *on the bridge*", text_position="lower", source=f"{LB}; {LMU}")
beat(7, "stat_counter",
     "And it stood on nineteen narrow arches, each pier wrapped in a huge wooden platform called a starling.",
     value="19", label="narrow arches on Old London Bridge", eyebrow="THE BOTTLENECK",
     count_at="nineteen", color="accent", image="img/lb-dejongh.jpg", source=f"{LB}; {LMU}")
beat(7, "viral_podcast",
     "They blocked so much water that one side could be six feet higher than the other. For wise men to pass over, people said, and fools to pass under.",
     photo="img/lb-scott.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Up to *6 feet* of drop", text_position="upper-side", source=LB)
beat(7, "viral_podcast",
     "In winter, chunks of ice got stuck between those piers. The bridge became a dam. Upstream, the river slowed down, and a slow river freezes.",
     photo="img/ff-bridge-1684.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Ice + piers = *a dam*", text_position="upper-side", source=f"{WIKI}; {LMU}; {THP}")
beat(7, "kinetic_words",
     "Back then, the Thames was also wider and shallower, with no stone walls along its banks. Slower again.",
     text="Wider · shallower · / *slower*", image="img/ff-hondius-1684.jpg", style="replace", source=f"{WIKI}; {LMU}")
beat(7, "true_false",
     "You'll often hear the frost fairs happened because the sun went quiet. True or false? Three, two, one... False.",
     statement="The fairs happened because *the sun went quiet*", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="The Thames froze *more often* after the quiet sun ended.", image="img/lia-bruegel.jpg",
     retention="payoff", source=LOC)
beat(7, "viral_podcast",
     "A 2017 study checked: freezes were more common in the late 1700s, after the sun's quiet spell ended. Cold mattered, but so did the bridge.",
     photo="img/lia-bruegel.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Cold *plus* a bridge", text_position="upper-side", source=LOC)
beat(7, "kinetic_words",
     "So what changed? On the first of August, 1831, a new London Bridge opened, with just five wide arches.",
     text="1 August 1831: / *5 arches*", image="img/lb-opening-1831.jpg", cine_transition="flash", source=f"{LB}; {LMU}")
beat(7, "viral_podcast",
     "The old bridge was pulled down. Now the tide could rush in freely, bringing salty sea water, and salty water needs more cold to freeze.",
     photo="img/lb-demolition-1832.jpg", visual_look="noir-doc", motion="pan-left", font_style="viral-sans",
     text="More *salt* = harder to freeze", text_position="lower", source=f"{LB}; {BBC}; {THP}")
beat(7, "viral_podcast",
     "Then the Victorians built the Embankment, finished in 1870. The river became narrower, deeper and faster.",
     photo="img/emb-1865.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="1870: *the Embankment*", text_position="upper-side", source=f"{EMB}; {LMU}; {BBC}")
beat(7, "versus_split",
     "Side by side: the old river, wide, slow and dammed. The new river, narrow, fast and salty. The new one wins, and the fairs are over.",
     a_title="The old Thames", b_title="The new Thames", a_sub="wide · slow · dammed", b_sub="narrow · fast · salty",
     a_image="img/lb-dejongh.jpg", b_image="img/lon-today.jpg", winner="b", winner_at="wins,", winner_label="Won't freeze",
     source=f"{LMU}; {BBC}")
beat(7, "kinetic_words",
     "So the real culprit wasn't just the weather. It was a bridge. And that bridge's replacement has a strange story of its own.",
     text="The culprit: / *a bridge*", image="img/lb-opening-1831.jpg", style="replace", retention="open-loop",
     source=f"{LMU}; {LOC}")

# =============================================================== 8 · COULD IT HAPPEN AGAIN? =====================
beat(8, "chapter_title",
     "So, could the Thames ever freeze again?",
     number=8, total=8, title="Could it happen *again*?", kicker="LONDON · TODAY", image="img/lon-today.jpg")
beat(8, "viral_podcast",
     "In the Big Freeze of 1963, the river froze upstream, above the tide. A man was even seen cycling on it near Windsor.",
     photo="img/ff-hondius-1677.jpg", visual_look="noir-doc", motion="pan-right", font_style="viral-sans",
     text="1963: *cycling* on the Thames", text_position="lower", source=f"{BBC}; {WIKI}")
beat(8, "viral_podcast",
     "This winter, the Met Office says a colder than average season is more likely than usual. But a frozen Thames in central London? Extremely unlikely.",
     photo="img/lon-today.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Colder winter? Frozen Thames? *Very unlikely*", text_position="upper-side", source=MET)
beat(8, "annotate_text",
     "Under Southwark Bridge, a carved wall remembers the fairs, with lines from old souvenirs: there you may print your name, though cannot write.",
     eyebrow="KINDERSLEY'S FRIEZE · SOUTHWARK", paper="light",
     text="There you may print your name, tho cannot write / Cause num'd with cold: tis done with great delight",
     marks=[{"phrase": "print your name", "kind": "highlight", "at": "print"},
            {"phrase": "tho cannot write", "kind": "underline", "at": "write."}],
     image="img/ff-frieze.jpg", source=WIKI)
beat(8, "viral_podcast",
     "Now, the twist I promised. The bridge that ended the frost fairs, the 1831 London Bridge? It isn't in London anymore.",
     photo="img/lb-opening-1831.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="It isn't *in London*", text_position="upper-side", retention="payoff", source=HAV)
beat(8, "viral_podcast",
     "In 1968, it was sold to an American businessman, Robert McCulloch. Its outer granite blocks were shipped across the Atlantic.",
     photo="img/lb-havasu.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Sold: *1968*", text_position="lower", source=HAV)
beat(8, "map_pin",
     "Today it crosses a canal in Lake Havasu City, Arizona, in the middle of the desert.",
     place="Lake Havasu City", region="Arizona, USA", lat=34.4839, lon=-114.3225, zoom=3.4,
     fact="London Bridge, *in the desert*", pin_at="Havasu", eyebrow="SINCE 1971", image="img/lb-havasu.jpg",
     source=HAV)
beat(8, "kinetic_words",
     "The bridge that stopped London's river from freezing now stands in one of the hottest places in America.",
     text="From frost fairs / to *the desert*", image="img/lb-havasu.jpg", style="replace", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "hottest"}], source=HAV)
beat(8, "chapter_overview",
     "So, the cold, the great frost, the king's souvenir, the danger, the last fair, and the culprit. That's the story.",
     mode="complete", title="The *whole* story", eyebrow="ENGLISH CONVEY · THE FROST FAIRS",
     reveal_words=["cold,", "frost,", "souvenir,", "danger,", "fair,", "culprit."])
beat(8, "question_hook",
     "Now I want to know: if the Thames froze this winter, would you walk on it? Tell me in the comments.",
     question="Would *you* walk on it?", options=["Yes, obviously", "No way"], guess_seconds=0,
     image="img/ff-clennell-1814.jpg", retention="comment-question")
beat(8, "end_screen",
     "And for another story from the Thames, watch how a ball at Greenwich led to New York's New Year's Eve drop.",
     question="Next: *the ball drop*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "Why New York Drops a Ball at Midnight", "image": "img/lon-today.jpg"}],
     image="img/ff-hondius-1684.jpg", retention="tease")
