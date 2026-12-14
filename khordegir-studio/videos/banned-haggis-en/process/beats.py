# -*- coding: utf-8 -*-
"""Banned & Backfired: Haggis. Why America Banned Scotland's National Dish (English Convey) — SOURCE OF THE NARRATION.

Native English script. Facts: only the claims logged in ../FACT-AUDIT.md (every one opened and checked on 2026-12-14).
One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · BOSTON, 2026", "short": "Cold open", "image": "img/statehouse.jpg"},
    {"title": "WHAT IS HAGGIS?", "short": "The dish", "image": "img/haggis-content.jpg"},
    {"title": "WHO INVENTED IT?", "short": "Origins", "image": "img/longship.jpg"},
    {"title": "THE POET", "short": "1786", "image": "img/burns.jpg"},
    {"title": "HAGGIS IS ENGLISH?", "short": "2009 row", "image": "img/markham.jpg"},
    {"title": "THE BAN", "short": "1969-71", "image": "img/sheep.jpg"},
    {"title": "MAKE HAGGIS LEGAL AGAIN", "short": "2026", "image": "img/tartan-army.jpg"},
    {"title": "BURNS NIGHT", "short": "Today", "image": "img/address.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


WHG = "Wikipedia: Haggis (history, etymology, folklore, legality)"
WWH = "Wikipedia: Wild haggis"
WHH = "Wikipedia: Haggis hurling"
WBS = "Wikipedia: Burns supper"
WAH = "Wikipedia: Address to a Haggis"
WSP = "Wikisource: Address to a Haggis (annotated text)"
BBC26 = "BBC News (7 Jun 2026): Why the Tartan Army in the US can't buy haggis during World Cup"
BBC09 = "BBC News (3 Aug 2009): Haggis is English, historian says"
CFR = "eCFR: 9 CFR 310.16 Disposition of lungs [36 FR 11639, June 17, 1971]"
FSIS = "USDA FSIS (8 May 2026): Final response to petition 23-01 (livestock lungs)"
BCOM = "Boston.com (19 Jun 2026): Why is haggis illegal?"
CBS = "CBS Boston (18 Jun 2026): Did Massachusetts legalize haggis?"
EUR = "Euronews (18 Jun 2026): Massachusetts becomes first US state to 'legalise' haggis"
SHP = "Simon Howie press release (6 Aug 2026): Make Haggis Legal Again wrap-up"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "Boston, June 2026. On camera, the governor of Massachusetts signs an order making one food legal again.",
     photo="img/statehouse.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Boston · *June 2026*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.45}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "Boston,", "text": "BOSTON.", "size": 150, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=f"{EUR}; {CBS}")
beat(1, "kinetic_words",
     "The food is haggis, Scotland's national dish. In America, the real thing has been banned since 1971.",
     text="Banned since / *1971*", image="img/haggis-cooked.jpg", cine_transition="punch",
     retention="hook-evidence", source=f"{BBC26}; {CFR}")
beat(1, "viral_podcast",
     "The next day, she admits the order was, in fact, a joke.",
     photo="img/healey.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="It was *a joke*", text_position="lower", retention="hook-evidence",
     sfx=[{"type": "vinyl-stop", "word": "joke."}], source=BCOM)
beat(1, "viral_podcast",
     "Stay to the end: the reason for the ban is a 1969 study, and the US government defended it again in 2026. (pause)",
     photo="img/sheep.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="A *1969* study", text_position="upper-side", retention="payoff-promise",
     cine_tease="defended it again", source=FSIS)
beat(1, "question_hook",
     "So how did a pudding made of sheep's insides become a national symbol, and an American crime?",
     question="How did a pudding become *banned*?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/haggis-content.jpg", retention="question")
beat(1, "chapter_overview",
     "Here's the route: the dish, its origins, a poet, an English claim, a ban, and a joke.",
     mode="overview", title="The *route*", eyebrow="ENGLISH CONVEY · BANNED & BACKFIRED",
     reveal_words=["dish,", "origins,", "poet,", "claim,", "ban,", "joke."])

# =============================================================== 2 · WHAT IS HAGGIS? ===========================
beat(2, "chapter_title",
     "First, what are we actually talking about?",
     number=2, total=8, title="What *is* haggis?", kicker="THE DISH", image="img/haggis-content.jpg",
     cine_subscribe={"word": "about?", "text": "SUBSCRIBE"})
beat(2, "define_term",
     "Haggis is a savoury pudding made from a sheep's pluck: the heart, the liver, and the lungs.",
     term="Pluck", phonetic="/plʌk/", pos="noun",
     definition="the *heart, liver and lungs* of a slaughtered animal",
     example="Haggis: sheep's pluck, oatmeal, onion, suet, spices.", eyebrow="THE KEY WORD", highlight_at="lungs.",
     image="img/haggis-raw.jpg", source=WHG)
beat(2, "viral_podcast",
     "That's minced with onion, oatmeal, suet and spices, then traditionally cooked inside the sheep's stomach.",
     photo="img/haggis-raw.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Cooked in *the stomach*", text_position="lower", source=WHG)
beat(2, "viral_podcast",
     "The classic plate is haggis with neeps and tatties: mashed turnip and mashed potato, and often a dram of whisky.",
     photo="img/haggis-neeps.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Neeps *&* tatties", text_position="upper-side", source=WHG)
beat(2, "annotate_text",
     "Even the great French food encyclopedia, the Larousse Gastronomique, admits it: not immediately appealing, but an excellent nutty texture.",
     eyebrow="LAROUSSE GASTRONOMIQUE · 2001 ENGLISH EDITION", paper="light",
     text="\"Although its description is not immediately appealing, haggis has an excellent nutty texture and delicious savoury flavour.\"",
     marks=[{"phrase": "not immediately appealing", "kind": "highlight", "at": "appealing,"},
            {"phrase": "excellent nutty texture", "kind": "underline", "at": "texture."}],
     image="img/haggis-content.jpg", source=WHG)
beat(2, "viral_podcast",
     "But for many tourists, the bigger question isn't the taste. It's whether haggis is an animal.",
     photo="img/wild-haggis.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Is it *an animal*?", text_position="lower", source=WWH)
beat(2, "viral_podcast",
     "Scots love to tell visitors about the wild haggis, a small Highland creature with legs longer on one side.",
     photo="img/haggis-scoticus.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="*Haggis scoticus*", text_position="upper-side", source=WWH)
beat(2, "kinetic_words",
     "Why? So it can run around steep hills without falling over. But only in one direction.",
     text="Only one / *direction*", image="img/highlands.jpg", style="replace",
     sfx=[{"type": "vine-boom", "word": "direction."}], source=WWH)
beat(2, "true_false",
     "True or false: a third of American visitors to Scotland believed the wild haggis was real. Three, two, one... True, according to one survey.",
     statement="A third of US visitors believed the *wild haggis* was real", verdict="true", verdict_at="True,",
     guess_seconds=3, explanation="An online survey for a *haggis maker*, Nov 2003.", image="img/wild-haggis.jpg",
     retention="payoff", source=WWH)
beat(2, "but_wait",
     "But here's the awkward part. Nobody can say for sure who invented this dish, and the oldest recipes aren't even Scottish.",
     sub="Next: *who invented it?*", at="Scottish.", image="img/longship.jpg", retention="open-loop", source=WHG)

# =============================================================== 3 · WHO INVENTED IT? ==========================
beat(3, "chapter_title",
     "So who invented haggis? There are at least three theories.",
     number=3, total=8, title="Who *invented* it?", kicker="THREE THEORIES", image="img/longship.jpg", source=WHG)
beat(3, "viral_podcast",
     "Theory one is simple necessity. Offal spoils fast. After a hunt, you'd chop it, stuff it in the stomach, and boil it on the spot.",
     photo="img/highlands.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Born of *necessity*", text_position="upper-side", source=WHG)
beat(3, "kinetic_words",
     "No pot needed. The animal was the pot.",
     text="The animal was / *the pot*", image="img/haggis-raw.jpg", cine_transition="punch", source=WHG)
beat(3, "viral_podcast",
     "Theory two: the Romans. Food writer Alan Davidson suggested they were the first known to make products of the haggis type.",
     photo="img/haggis-cooked.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="The *Romans*?", text_position="lower", source=WHG)
beat(3, "viral_podcast",
     "Theory three: the Vikings. The late TV cook Clarissa Dickson Wright said haggis came to Scotland in a longship.",
     photo="img/longship.jpg", visual_look="noir-doc", motion="pan-left", font_style="cinema-impact",
     text="Came in *a longship*", text_position="upper-side", source=WHG)
beat(3, "define_term",
     "She leaned on an old etymology: the hag in haggis may come from Old Norse, meaning to hew or chop.",
     term="Hag-", phonetic="/hæɡ/", pos="root, Old Norse (proposed)",
     definition="'to *hew*, chop, hack': the chopped-up filling",
     example="Swedish 'hackmat', Danish 'hakkemad': chop-food.", eyebrow="THE NAME", highlight_at="chop.",
     image="img/longship.jpg", source=WHG)
beat(3, "stat_counter",
     "The first known recipes by that name date from around 1430, and they come from England.",
     value="1430", label="first written haggis recipes, c. 1430, in English cookbooks", eyebrow="THE OLDEST RECIPE",
     count_at="1430,", color="danger", image="img/haggis-content.jpg", source=WHG)
beat(3, "annotate_text",
     "One is a verse cookbook from Lancashire, in north-west England. Its recipe is called simply: For hagese.",
     eyebrow="LIBER CURE COCORUM · LANCASHIRE, c. 1430", paper="light",
     text="\"For hagese. Þe hert of schepe, þe nere þou take, Þo bowel noght þou shalle forsake...\"",
     marks=[{"phrase": "For hagese", "kind": "highlight", "at": "hagese."},
            {"phrase": "hert of schepe", "kind": "underline", "at": "hagese."}],
     image="img/haggis-raw.jpg", source=WHG)
beat(3, "viral_podcast",
     "Scotland's first written haggis comes later, in the early 1500s, as an insult in a poem by William Dunbar.",
     photo="img/highlands.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Early *1500s*", text_position="upper-side", source=WHG)
beat(3, "chapter_progress",
     "So how did a dish with English paperwork become the symbol of Scotland? That took a poet.",
     current=3, title="Next: the poet", label="ENGLISH CONVEY", image="img/burns.jpg",
     retention="open-loop", source=WHG)

# =============================================================== 4 · THE POET ==================================
beat(4, "chapter_title",
     "Scotland, 1786. A farmer's son becomes a literary sensation.",
     number=4, total=8, title="The *poet*", kicker="1786", image="img/burns.jpg", source=f"{WBS}; {WAH}")
beat(4, "name_tag",
     "His name is Robert Burns, and his first collection of poems makes him famous.",
     name="Robert Burns", role="Poet · 1759-1796", badge="KILMARNOCK EDITION 1786",
     image="img/burns.jpg", at="Burns,", source=WBS)
beat(4, "viral_podcast",
     "In his time, haggis was a dish of the poor: cheap, filling, and made from the parts of a sheep others threw away.",
     photo="img/sheep.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="A dish *of the poor*", text_position="lower", source=WHG)
beat(4, "viral_podcast",
     "On December 19th, 1786, an Edinburgh newspaper, the Caledonian Mercury, prints his tribute to it.",
     photo="img/burns-raeburn.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="*19 Dec* 1786", text_position="upper-side", source=WAH)
beat(4, "annotate_text",
     "It opens like a toast to a king: Fair fa' your honest, sonsie face, great chieftain o' the puddin-race!",
     eyebrow="ROBERT BURNS · ADDRESS TO A HAGGIS", paper="light",
     text="\"Fair fa' your honest, sonsie face, / Great chieftain o' the puddin'-race!\"",
     marks=[{"phrase": "Great chieftain", "kind": "highlight", "at": "chieftain"},
            {"phrase": "puddin'-race", "kind": "underline", "at": "puddin-race!"}],
     image="img/burns.jpg", source=f"{WAH}; {WSP}")
beat(4, "viral_podcast",
     "Then he takes a swipe at fashionable French food: the ragout, the fricassee, fit to make a pig sick.",
     photo="img/haggis-neeps.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Take that, *French ragout*", text_position="lower", source=f"{WAH}; {WSP}")
beat(4, "annotate_text",
     "And he ends with a demand: if you want Scotland's grateful prayer, gie her a haggis!",
     eyebrow="THE LAST LINE", paper="light",
     text="\"...if ye wish her gratefu' prayer, / Gie her a Haggis!\"",
     marks=[{"phrase": "Gie her a Haggis!", "kind": "highlight", "at": "haggis!"}],
     image="img/burns-raeburn.jpg", source=WSP)
beat(4, "viral_podcast",
     "Burns died in 1796, aged just thirty-seven. Five years later, his friends held the first Burns supper at his birthplace.",
     photo="img/burns-cottage.jpg", visual_look="noir-doc", motion="pan-left", font_style="cinema-impact",
     text="Burns Cottage · *1801*", text_position="upper-side", source=WBS)
beat(4, "kinetic_words",
     "A Burns club in Greenock then held its supper on his birthday, January 29th. Except that wasn't his birthday.",
     text="January 29th? / *Wrong day.*", image="img/burns-mausoleum.jpg", cine_transition="punch", sfx=[{"type": "vinyl-stop", "word": "birthday."}], source=WBS)
beat(4, "viral_podcast",
     "In 1803 they found the parish record. He was born on January 25th, 1759. The date moved, and it's been Burns Night ever since.",
     photo="img/burns.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="*25 January*", text_position="upper-side", source=WBS)
beat(4, "but_wait",
     "But two centuries later, a historian made a claim that had Scotland choking on its haggis.",
     sub="Next: *haggis is English?*", at="haggis.", image="img/markham.jpg", retention="open-loop", source=BBC09)

# =============================================================== 5 · HAGGIS IS ENGLISH? ========================
beat(5, "chapter_title",
     "August 2009. The headline: Haggis is English.",
     number=5, total=8, title="Haggis is *English*?", kicker="AUG 2009", image="img/markham.jpg", source=BBC09)
beat(5, "name_tag",
     "Food historian Catherine Brown pointed to a 1615 book by Gervase Markham, called The English Huswife.",
     name="Gervase Markham", role="Author · The English Huswife (1615)", badge="1615",
     image="img/markham.jpg", at="Markham,", source=f"{BBC09}; {WHG}")
beat(5, "annotate_text",
     "Markham describes a pudding called the haggas, and says hardly a man can be found who doesn't like it.",
     eyebrow="THE ENGLISH HUSWIFE · 1615", paper="light",
     text="\"...that pudding which is called the Haggas or Haggus, of whose goodnesse it is in vaine to boast, because there is hardly to be found a man that doth not affect them.\"",
     marks=[{"phrase": "Haggas or Haggus", "kind": "highlight", "at": "haggas,"},
            {"phrase": "hardly to be found a man", "kind": "underline", "at": "like"}],
     image="img/markham.jpg", source=WHG)
beat(5, "stat_counter",
     "Brown said the first Scottish mention she could find came in 1747.",
     value="1747", label="first Scottish mention Catherine Brown found (her claim, 2009)", eyebrow="HER CLAIM",
     count_at="1747.", color="danger", image="img/highlands.jpg", source=BBC09)
beat(5, "viral_podcast",
     "Her version: the English loved it until the mid-1700s. Then the English went off it, and the Scots made it their own.",
     photo="img/haggis-neeps.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="England *went off it*", text_position="lower", source=BBC09)
beat(5, "viral_podcast",
     "Scotland was not amused. A former world champion haggis maker told the BBC: Nobody's going to believe it.",
     photo="img/haggis-cooked.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="\"Nobody's going to *believe it*\"", text_position="upper-side",
     sfx=[{"type": "vine-boom", "word": "it."}], source=BBC09)
beat(5, "annotate_text",
     "And haggis maker James Macsween had the best reply of all: I didn't hear of Shakespeare writing a poem about it.",
     eyebrow="JAMES MACSWEEN · BBC, 2009", paper="light",
     text="\"I didn't hear of Shakespeare writing a poem about it.\"",
     marks=[{"phrase": "Shakespeare", "kind": "highlight", "at": "Shakespeare"}],
     image="img/burns.jpg", sfx=[{"type": "vinyl-stop", "word": "it."}], source=BBC09)
beat(5, "kinetic_words",
     "That's the real answer. England may have the oldest recipe. Scotland has the poem.",
     text="England: the recipe. / *Scotland: the poem.*", image="img/burns-raeburn.jpg", size=100,
     retention="callback", source=f"{WHG}; {BBC09}")
beat(5, "chapter_progress",
     "But one country slammed the door on it. Not because of the taste. Because of one organ.",
     current=5, title="Next: the ban", label="ENGLISH CONVEY", image="img/sheep.jpg",
     retention="open-loop", source=WHG)

# =============================================================== 6 · THE BAN ===================================
beat(6, "chapter_title",
     "Washington, December 1969. The US Department of Agriculture publishes a proposal about lungs.",
     number=6, total=8, title="The *ban*", kicker="1969-1971", image="img/sheep.jpg", source=FSIS)
beat(6, "viral_podcast",
     "Inspectors had examined several hundred random samples of beef lungs, from several slaughterhouses.",
     photo="img/sheep.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Several hundred *lungs*", text_position="upper-side", source=f"{FSIS}; {BBC26}")
beat(6, "stat_counter",
     "Their finding: ninety-three point five percent had various abnormal conditions.",
     value="93.5", label="% of sampled beef lungs with 'abnormal conditions' (USDA study, 1969)", eyebrow="THE 1969 STUDY",
     count_at="percent", color="danger", image="img/sheep.jpg", source=f"{FSIS}; {BBC26}")
beat(6, "viral_podcast",
     "Most were contaminated with things like dust, mould, and stomach contents that get into the lungs during slaughter.",
     photo="img/highlands.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Dust. Mould. *Stomach contents.*", text_position="lower", source=FSIS)
beat(6, "annotate_text",
     "So on June 17th, 1971, the final rule appeared: Livestock lungs shall not be saved for use as human food.",
     eyebrow="9 CFR 310.16(a) · JUNE 17, 1971", paper="light",
     text="\"Livestock lungs shall not be saved for use as human food.\"",
     marks=[{"phrase": "shall not", "kind": "highlight", "at": "not"},
            {"phrase": "human food", "kind": "underline", "at": "food."}],
     image="img/sheep.jpg", sfx=[{"type": "vine-boom", "word": "food."}], source=f"{CFR}; {BBC26}")
beat(6, "kinetic_words",
     "The rule never mentions haggis. It didn't have to.",
     text="Never mentions / *haggis*", image="img/haggis-content.jpg", cine_transition="punch", source=CFR)
beat(6, "stat_counter",
     "Sheep lung makes up roughly ten to fifteen percent of a traditional haggis. Without it, the real thing is illegal.",
     value="15", label="% of a traditional haggis can be sheep lung (10-15%)", eyebrow="THE MISSING INGREDIENT",
     count_at="fifteen", color="danger", image="img/haggis-raw.jpg", source=WHG)
beat(6, "viral_podcast",
     "Then, in 1989, the mad cow crisis made it worse. The US banned all British beef and lamb.",
     photo="img/sheep.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="*1989*: all UK lamb banned", text_position="upper-side", source=WHG)
beat(6, "kinetic_words",
     "That lamb ban was lifted in 2022. The lung ban stayed.",
     text="Lamb: 2022. / *Lungs: still banned.*", image="img/haggis-cooked.jpg", style="replace", sfx=[{"type": "vinyl-stop", "word": "stayed."}], source=WHG)
beat(6, "viral_podcast",
     "So American haggis today is made without lungs. One US shop uses beef liver to copy the crumbly texture.",
     photo="img/haggis-content.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="No lungs. *Beef liver.*", text_position="upper-side", source=BBC26)
beat(6, "but_wait",
     "But in 2026, the biggest sporting event on Earth came to America, and tens of thousands of hungry Scots came with it.",
     sub="Next: *Make Haggis Legal Again*", at="it.", image="img/tartan-army.jpg", retention="open-loop", source=EUR)

# =============================================================== 7 · MAKE HAGGIS LEGAL AGAIN ===================
beat(7, "chapter_title",
     "Summer 2026. Scotland is at its first World Cup since 1998.",
     number=7, total=8, title="Make haggis *legal again*", kicker="WORLD CUP 2026", image="img/tartan-army.jpg", source=EUR)
beat(7, "viral_podcast",
     "More than twenty thousand Scotland fans travel to Massachusetts for the first match, at Boston Stadium.",
     photo="img/tartan-army.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="*20,000+* fans", text_position="upper-side", source=EUR)
beat(7, "viral_podcast",
     "A Perthshire butcher, Simon Howie, launches a tongue-in-cheek campaign: Make Haggis Legal Again.",
     photo="img/piper.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Make Haggis *Legal Again*", text_position="lower", source=f"{BBC26}; {SHP}")
beat(7, "kinetic_words",
     "Fans wave flags that say: No haggis. No party.",
     text="No haggis. / *No party.*", image="img/tartan-army.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "party."}], source=SHP)
beat(7, "name_tag",
     "Then a Scottish podcaster, David McIntosh Junior, gets a meeting with Governor Maura Healey.",
     name="Maura Healey", role="Governor of Massachusetts", badge="JUNE 17, 2026",
     image="img/healey.jpg", at="Healey.", source=f"{EUR}; {WHG}")
beat(7, "viral_podcast",
     "At the State House, she signs a paper on camera. Governor, he asks, what have we just signed? We've made haggis legal in Massachusetts.",
     photo="img/statehouse.jpg", visual_look="noir-doc", motion="pan-left", font_style="cinema-impact",
     text="\"We've made haggis *legal*\"", text_position="upper-side", retention="payoff", source=CBS)
beat(7, "viral_podcast",
     "The next day she posts that she's heard from residents, legal experts, and at least one very concerned sheep.",
     photo="img/sheep.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="One very *concerned sheep*", text_position="lower", sfx=[{"type": "vine-boom", "word": "sheep."}], source=BCOM)
beat(7, "kinetic_words",
     "Because the order was, in fact, a joke. A state can't override federal food rules.",
     text="A state / *can't override it*", image="img/statehouse.jpg", style="replace", retention="callback",
     source=f"{BCOM}; {CBS}")
beat(7, "stat_counter",
     "The butcher's marketing agency later claimed the campaign reached three hundred and fifty-seven million people.",
     value="357", label="million: claimed audience reach (the campaign's own press release)", eyebrow="THEIR CLAIM",
     count_at="fifty-seven", color="danger", image="img/tartan-army.jpg", source=SHP)
beat(7, "viral_podcast",
     "Now, the promise from the start. Three years earlier, in 2023, a doctor had petitioned the USDA to allow lungs as food.",
     photo="img/sheep.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="The *2023* petition", text_position="upper-side", retention="payoff", source=FSIS)
beat(7, "annotate_text",
     "In May 2026 the USDA said no. Its key line: the 1969 study has not been proven to be out of date.",
     eyebrow="USDA FSIS · MAY 8, 2026", paper="light",
     text="\"The 1969 study has also not been proven to be out of date because there are no more recent studies or data specifically proving that lungs are safe to eat.\"",
     marks=[{"phrase": "not been proven to be out of date", "kind": "highlight", "at": "date."}],
     image="img/statehouse.jpg", sfx=[{"type": "vinyl-stop", "word": "date."}], source=f"{FSIS}; {BBC26}")
beat(7, "kinetic_words",
     "The petition was denied without prejudice. So the door isn't locked forever. But it's shut.",
     text="Denied. / *For now.*", image="img/haggis-cooked.jpg", cine_transition="punch", source=FSIS)
beat(7, "chapter_progress",
     "Which leaves one question for Burns Night: what will Americans actually eat on Burns Night?",
     current=7, title="Next: Burns Night", label="ENGLISH CONVEY", image="img/address.jpg",
     retention="open-loop", source=WBS)

# =============================================================== 8 · BURNS NIGHT ===============================
beat(8, "chapter_title",
     "January 25th, 2027. Burns Night again, two hundred and sixty-eight years after the poet's birth.",
     number=8, total=8, title="Burns *Night*", kicker="JAN 25, 2027", image="img/address.jpg", source=WBS)
beat(8, "viral_podcast",
     "At a formal supper, the guests stand. A piper leads the haggis in on a silver platter.",
     photo="img/piper.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Piped *in*", text_position="upper-side", source=WAH)
beat(8, "kinetic_words",
     "Someone recites the Address, and at the right moment, slices the haggis open with a ceremonial knife.",
     text="The Address. / *The knife.*", image="img/address.jpg", cine_transition="punch", source=WAH)
beat(8, "viral_podcast",
     "And if the evening gets lively, someone might suggest haggis hurling: throwing a haggis as far as possible without bursting it.",
     photo="img/haggis-happy.jpg", visual_look="vibrant-hook", motion="pan-left", font_style="cinema-impact",
     text="Haggis *hurling*", text_position="upper-side", source=WHH)
beat(8, "true_false",
     "True or false: haggis hurling is an ancient Highland sport. Three, two, one... False.",
     statement="Haggis hurling is an *ancient* Highland sport", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="Invented as a *practical joke* in 1977.", image="img/haggis-cooked.jpg",
     retention="payoff", source=WHH)
beat(8, "viral_podcast",
     "Its inventor, Robin Dunseath, said he made it up as a practical joke for the 1977 Gathering of the Clans in Edinburgh.",
     photo="img/piper.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="A *1977* hoax", text_position="lower", source=WHH)
beat(8, "viral_podcast",
     "Meanwhile, vegetarian haggis, first sold in 1984, now makes up between a quarter and forty percent of sales.",
     photo="img/haggis-neeps.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Veggie haggis: *since 1984*", text_position="upper-side", source=WHG)
beat(8, "kinetic_words",
     "Which means the only haggis that's fully legal everywhere might be the one with no sheep in it at all.",
     text="No sheep. / *No problem.*", image="img/haggis-happy.jpg", style="replace", retention="callback", source=WHG)
beat(8, "viral_podcast",
     "An English recipe, a Scottish poem, an American ban, and a governor's joke. Haggis has survived all of them.",
     photo="img/burns.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="It *survived*", text_position="lower", source=f"{WHG}; {BCOM}")
beat(8, "chapter_overview",
     "So: the dish, its origins, a poet, an English claim, a ban, and a joke. That's the story.",
     mode="complete", title="The *whole* story", eyebrow="ENGLISH CONVEY · BANNED & BACKFIRED",
     reveal_words=["dish,", "origins,", "poet,", "claim,", "ban,", "joke."])
beat(8, "question_hook",
     "Tell me in the comments: should America lift the haggis ban? And would you actually eat it?",
     question="Should the US *lift the ban*?", options=["Lift it", "Keep it", "I'd never eat it"],
     guess_seconds=0, image="img/haggis-content.jpg", retention="comment-question")
beat(8, "end_screen",
     "And for another food that got banned and backfired, watch the story of when coffee was outlawed.",
     question="Next: *when coffee was banned*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "Banned & Backfired: Coffee", "image": "img/haggis-neeps.jpg"}],
     image="img/haggis-cooked.jpg", retention="tease")
