# -*- coding: utf-8 -*-
"""The $1 Patent: How Insulin Beat a Death Sentence (English Convey) — SOURCE OF THE NARRATION.

Native English script. Facts: only the claims logged in ../FACT-AUDIT.md (every one opened and checked on 2026-12-14).
One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · TORONTO, 1922", "short": "Cold open", "image": "img/thompson.jpg"},
    {"title": "THE DEATH SENTENCE", "short": "Before 1922", "image": "img/hughes-chart.jpg"},
    {"title": "THE 2 A.M. IDEA", "short": "Oct 1920", "image": "img/banting.jpg"},
    {"title": "THE DOGS", "short": "Summer 1921", "image": "img/banting-best.jpg"},
    {"title": "THE FIRST NEEDLE", "short": "Jan 1922", "image": "img/tgh.jpg"},
    {"title": "THE MIRACLE YEAR", "short": "1922-23", "image": "img/ryder.jpg"},
    {"title": "THE ONE-DOLLAR PATENT", "short": "1923", "image": "img/nobel-testamur.jpg"},
    {"title": "105 YEARS LATER", "short": "Today", "image": "img/insulin-inject.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


UTP = "U of T Libraries: Insulin collection, From a Patient's Point of View"
UTB = "U of T Libraries: Insulin collection, Biography of Banting"
FDI = "Fisher Library Digitus (M. Bliss): I. The Birth of an Idea"
FDM = "Fisher Library Digitus: The Manufacture of Insulin (letter of 12 Apr 1922; assignment for one dollar)"
SHI = "Science History Institute: Banting, Best, Collip and Macleod"
NOB = "NobelPrize.org (13 Nov 2024): The 'miracle' discovery that reversed the diabetes death sentence"
WLT = "Wikipedia: Leonard Thompson (diabetic)"
WEH = "Wikipedia: Elizabeth Hughes Gossett"
WFB = "Wikipedia: Frederick Banting"
WJC = "Wikipedia: James Collip"
WDM = "Wikipedia: Diabetes (history, etymology)"
WIM = "Wikipedia: Insulin (medication) (history; US prices)"
WEN = "Western News (29 Oct 2020): The great diabetes idea, 100 years on"
SNO = "Snopes (17 Jun 2024): Scientist sold insulin patent for $1, saying 'It belongs to the world'? (Mixture)"
UTM = "U of T Magazine (2021, corrected 2023): The Miracle of Insulin"
WHO = "WHO news release (14 Nov 2026): first guidelines on type 1 diabetes for adults"
GUA = "The Guardian (10 Nov 2026): Pharma firms' focus on weight-loss drugs could put insulin supply at risk"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "Toronto, January 1922. A teenage boy who weighs sixty-five pounds is dying in a hospital bed.",
     photo="img/thompson.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Toronto · *1922*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.45}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "Toronto,", "text": "TORONTO.", "size": 150, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=f"{UTP}; {NOB}")
beat(1, "kinetic_words",
     "His disease is a death sentence. Doctors can only starve him to buy time.",
     text="Their only treatment: / *starvation*", image="img/hughes-chart.jpg", cine_transition="punch",
     retention="hook-evidence", source=f"{SHI}; {WEH}")
beat(1, "viral_podcast",
     "On January 11th, they inject him with a pancreas extract that colleagues called thick brown muck.",
     photo="img/tgh.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="*Thick brown muck*", text_position="lower", retention="hook-evidence",
     sfx=[{"type": "vine-boom", "word": "muck."}], source=f"{WLT}; {NOB}")
beat(1, "kinetic_words",
     "Within a year it's saving lives, and its inventors sell the patent for a dollar.",
     text="The patent: / *$1*", image="img/nobel-testamur.jpg", style="replace",
     sfx=[{"type": "vinyl-stop", "word": "dollar."}], retention="hook-evidence", source=f"{UTP}; {FDM}")
beat(1, "viral_podcast",
     "Stay to the end: the most famous line in this story has no evidence behind it. (pause)",
     photo="img/banting.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="The famous quote: *real?*", text_position="upper-side", retention="payoff-promise",
     cine_tease="No evidence.", source=SNO)
beat(1, "question_hook",
     "So how did a failing country doctor beat a death sentence?",
     question="How did a *failing doctor* beat a death sentence?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/banting-best.jpg", retention="question")
beat(1, "chapter_overview",
     "Here's the route: a death sentence, a two a.m. idea, some dogs, a needle, a miracle year, and a dollar.",
     mode="overview", title="The *route*", eyebrow="ENGLISH CONVEY · INSULIN",
     reveal_words=["sentence,", "idea,", "dogs,", "needle,", "year,", "dollar."])

# =============================================================== 2 · THE DEATH SENTENCE =========================
beat(2, "chapter_title",
     "To see why that injection mattered, you need to know what diabetes meant before it.",
     number=2, total=8, title="The death *sentence*", kicker="BEFORE 1922", subtitle="Starve, or die",
     image="img/hughes-chart.jpg")
beat(2, "viral_podcast",
     "The disease is ancient. An Egyptian papyrus from around 1500 BC describes too great emptying of the urine.",
     photo="img/pancreas.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="c. *1500 BC*", text_position="lower", source=WDM)
beat(2, "define_term",
     "Its full name, diabetes mellitus, means a siphon, sweetened with honey. In 1675, the English doctor Thomas Willis added mellitus because the urine tasted sweet.",
     term="Mellitus", phonetic="/məˈlaɪtəs/", pos="adjective, Latin",
     definition="'sweetened with honey': added to *diabetes* ('a siphon') by Thomas Willis in 1675",
     example="Indian physicians called it 'honey urine': it attracted ants.", eyebrow="THE KEY WORD", highlight_at="sweet.",
     image="img/willis.jpg", source=WDM)
beat(2, "kinetic_words",
     "Yes. He tasted it.",
     text="He / *tasted it*", image="img/willis.jpg", size=130, sfx=[{"type": "vine-boom", "word": "it."}], source=WDM)
beat(2, "viral_podcast",
     "Type one diabetes, the kind that hits children, was a death sentence. Untreated, patients usually lived no more than a few months.",
     photo="img/hughes.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="A few *months*", text_position="upper-side", source=f"{WEH}; {WLT}")
beat(2, "viral_podcast",
     "The best treatment was a near-starvation diet, sometimes as low as five hundred calories a day. It bought time, at a terrible price.",
     photo="img/hughes-chart.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="500 *calories*", text_position="lower", source=SHI)
beat(2, "name_tag",
     "Take Elizabeth Hughes, daughter of the American Secretary of State.",
     name="Elizabeth Hughes", role="Daughter of US Secretary of State C. E. Hughes", badge="DIAGNOSED 1918",
     image="img/hughes.jpg", at="Hughes,", source=f"{WEH}; {UTP}")
beat(2, "stat_counter",
     "At her worst she was allowed about three hundred calories a day. By the time help came, she weighed forty-five pounds.",
     value="45", label="pounds: Elizabeth Hughes's weight when she reached Toronto (1922)", eyebrow="U OF T PATIENT RECORDS",
     count_at="forty-five", color="danger", image="img/hughes-chart.jpg", source=f"{UTP}; {WEH}")
beat(2, "viral_podcast",
     "Scientists had a clue. In 1889, two German researchers removed a dog's pancreas, and the dog developed diabetes.",
     photo="img/minkowski.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="1889: *the pancreas*", text_position="upper-side", source=SHI)
beat(2, "viral_podcast",
     "So the pancreas made something that controlled blood sugar. But every attempt to extract it failed. Somebody needed a new idea.",
     photo="img/islet.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Every attempt *failed*", text_position="lower", source=f"{NOB}; {WFB}")
beat(2, "chapter_progress",
     "It came from the least likely person in Canada. In the middle of the night.",
     current=2, title="Next: the 2 a.m. idea", label="ENGLISH CONVEY", image="img/banting.jpg",
     retention="open-loop", source=FDI)

# =============================================================== 3 · THE 2 A.M. IDEA ============================
beat(3, "chapter_title",
     "London, Ontario, October 1920. If you like stories like this, now's a great moment to subscribe.",
     number=3, total=8, title="The *2 a.m.* idea", kicker="LONDON, ONTARIO", image="img/banting.jpg",
     cine_subscribe={"word": "subscribe.", "text": "SUBSCRIBE"}, source=f"{UTB}; {SHI}")
beat(3, "name_tag",
     "Meet Frederick Banting. Twenty-nine, a war veteran, and a surgeon whose new practice has almost no patients.",
     name="Frederick Banting", role="Surgeon · London, Ontario", badge="FEW PATIENTS",
     image="img/banting.jpg", at="Banting.", source=f"{UTB}; {SHI}")
beat(3, "kinetic_words",
     "To pay the bills, he teaches part-time at the local medical school. He has a lecture on the pancreas coming up.",
     text="A lecture on / *the pancreas*", image="img/banting-polya.jpg", style="replace", source=f"{UTB}; {FDI}")
beat(3, "viral_podcast",
     "He reads a new article by Moses Barron: when the pancreas's ducts are blocked, most of it shrivels, but the tiny islet cells survive.",
     photo="img/islet.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="The islets *survive*", text_position="lower", source=FDI)
beat(3, "viral_podcast",
     "That night he can't sleep. Around two in the morning, he gets up and writes in his notebook.",
     photo="img/banting.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="*2 a.m.*", text_position="upper-side", sfx=[{"type": "vinyl-stop", "word": "notebook."}], source=f"{FDI}; {WEN}")
beat(3, "annotate_text",
     "Diabetus. Ligate pancreatic ducts of dogs. Keep dogs alive till acini degenerate leaving islets. Try to isolate the internal secretion.",
     eyebrow="BANTING'S NOTEBOOK · OCT 31, 1920", paper="light",
     text="\"Diabetus. Ligate pancreatic ducts of dogs. Keep dogs alive till acini degenerate leaving Islets. Try to isolate the internal secretion...\"",
     marks=[{"phrase": "Diabetus", "kind": "highlight", "at": "Diabetus."},
            {"phrase": "isolate the internal secretion", "kind": "underline", "at": "secretion."}],
     image="img/banting.jpg", source=FDI)
beat(3, "kinetic_words",
     "Notice the first word. The man who would conquer diabetes couldn't spell it.",
     text="Diabetus / *couldn't spell it*", image="img/banting.jpg", cine_transition="punch", source=f"{WEN}; {FDI}")
beat(3, "viral_podcast",
     "His plan: block the ducts, let the digestive part of the pancreas die, then extract whatever the islets make before it's destroyed.",
     photo="img/pancreas.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Block. Wait. *Extract.*", text_position="lower", source=f"{WFB}; {SHI}")
beat(3, "name_tag",
     "He takes it to Professor John Macleod in Toronto, an expert on sugar metabolism.",
     name="J. J. R. Macleod", role="Professor of Physiology · University of Toronto", badge="SKEPTICAL",
     image="img/macleod.jpg", at="Macleod", source=f"{SHI}; {FDI}")
beat(3, "viral_podcast",
     "Macleod is unimpressed. Banting has no research experience. But he gives him lab space, some dogs, and a student assistant.",
     photo="img/macleod.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="No *experience*", text_position="upper-side", source=f"{SHI}; {FDI}")
beat(3, "chapter_progress",
     "That assistant is twenty-two. And in May 1921, the two of them start cutting.",
     current=3, title="Next: the dogs", label="ENGLISH CONVEY", image="img/banting-best.jpg",
     retention="open-loop", source=SHI)

# =============================================================== 4 · THE DOGS ===================================
beat(4, "chapter_title",
     "Toronto, the summer of 1921.",
     number=4, total=8, title="The *dogs*", kicker="SUMMER 1921", image="img/banting-best.jpg")
beat(4, "name_tag",
     "The assistant is Charles Best, fresh out of his physiology degree.",
     name="Charles Best", role="Research assistant · age 22", badge="1921",
     image="img/best.jpg", at="Best,", source=f"{SHI}; {UTB}")
beat(4, "viral_podcast",
     "It goes badly. The surgery takes two stages, and in the summer heat many of the dogs die of infection.",
     photo="img/banting-best.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Many dogs *die*", text_position="lower", source=UTB)
beat(4, "viral_podcast",
     "Then, on July 30th, they inject a diabetic dog, number 410, with their extract. Its blood sugar drops dramatically.",
     photo="img/banting-best-full.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Dog 410: *it works*", text_position="upper-side", sfx=[{"type": "vine-boom", "word": "dramatically."}], source=UTB)
beat(4, "kinetic_words",
     "They need far more extract. So Banting goes to a slaughterhouse and tries pancreas from unborn calves. It works just as well.",
     text="Calf pancreas / *from a slaughterhouse*", image="img/best-banting-24.jpg", style="replace", source=WFB)
beat(4, "true_false",
     "True or false: the dog in this famous photo is Marjorie, the star of their experiments. Three, two, one... False.",
     statement="The dog in this famous 1921 photo is *Marjorie*", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="Per the U of T archive caption, it's *Dog 408*.", image="img/banting-best.jpg",
     retention="payoff", source=NOB)
beat(4, "viral_podcast",
     "Marjorie, dog 33, was real, the subject of a longer survival experiment. She's just not the dog in the photo.",
     photo="img/banting-best.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Dog 33 · *Marjorie*", text_position="upper-side", source=f"{UTB}; {NOB}")
beat(4, "viral_podcast",
     "In December, Banting presents the results at a big scientific meeting at Yale. He's nervous, and the audience tears into him.",
     photo="img/banting.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Yale: *a fiasco*", text_position="lower", source=SHI)
beat(4, "kinetic_words",
     "Macleod steps in to defend the work. Banting decides Macleod is stealing the credit. The team starts to crack.",
     text="Stealing / *the credit*?", image="img/macleod.jpg", cine_transition="punch", source=SHI)
beat(4, "but_wait",
     "But dogs are one thing. Nobody knows what this muck will do to a human child.",
     sub="Next: *a human patient*", at="child.", image="img/tgh.jpg", retention="open-loop", source=NOB)

# =============================================================== 5 · THE FIRST NEEDLE ===========================
beat(5, "chapter_title",
     "Toronto General Hospital, January 11th, 1922.",
     number=5, total=8, title="The first *needle*", kicker="JAN 11, 1922", image="img/tgh.jpg", source=WLT)
beat(5, "name_tag",
     "The patient is Leonard Thompson, a working-class boy from Toronto, diagnosed at eleven.",
     name="Leonard Thompson", role="First person given insulin", badge="JAN 11, 1922",
     image="img/thompson.jpg", at="Thompson,", source=f"{NOB}; {WLT}")
beat(5, "viral_podcast",
     "He weighs sixty-five pounds and is drifting in and out of consciousness. His parents agree to let doctors try the extract.",
     photo="img/thompson-full.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="65 *pounds*", text_position="lower", source=f"{NOB}; {UTP}")
beat(5, "kinetic_words",
     "It fails. The extract is impure, and he has an allergic reaction.",
     text="It / *fails*", image="img/tgh.jpg", style="replace", sfx=[{"type": "vinyl-stop", "word": "fails."}], source=f"{WLT}; {SHI}")
beat(5, "name_tag",
     "Enter the fourth man: James Collip, a biochemist on leave from Alberta.",
     name="James Collip", role="Biochemist · University of Alberta", badge="THE PURIFIER",
     image="img/collip.jpg", at="Collip,", source=f"{SHI}; {WJC}")
beat(5, "viral_podcast",
     "Working day and night, Collip finds a way to purify the extract, using alcohol at just over ninety percent.",
     photo="img/collip-lab.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Pure *enough*", text_position="upper-side", source=SHI)
beat(5, "viral_podcast",
     "Then he tells Banting and Best he'll share his method only with Macleod. Banting goes for him, and Best has to hold him back.",
     photo="img/collip.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="cinema-impact",
     text="A *fight* in the lab", text_position="lower", sfx=[{"type": "vine-boom", "word": "back."}], source=f"{SHI}; {WJC}")
beat(5, "kinetic_words",
     "A colleague later drew a cartoon of Banting sitting on Collip, and titled it: The Discovery of Insulin.",
     text="'The Discovery / *of Insulin*'", image="img/collip-lab.jpg", style="replace", sfx=[{"type": "vine-boom", "word": "Insulin."}], source=WJC)
beat(5, "viral_podcast",
     "On January 23rd, Leonard gets Collip's purified extract. His medical records say the boy became brighter, more active, and said he felt stronger.",
     photo="img/thompson.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="'Brighter, *stronger*'", text_position="lower", retention="payoff", source=f"{UTP}; {NOB}")
beat(5, "kinetic_words",
     "He would live another thirteen years. For the first time, diabetes was no longer a death sentence.",
     text="No longer / *a death sentence*", image="img/thompson.jpg", cine_transition="punch", retention="callback",
     source=f"{NOB}; {UTP}")
beat(5, "chapter_progress",
     "The news hits the papers. And suddenly, desperate parents everywhere want one thing.",
     current=5, title="Next: the miracle year", label="ENGLISH CONVEY", image="img/ryder.jpg",
     retention="open-loop", source=f"{UTP}; {NOB}")

# =============================================================== 6 · THE MIRACLE YEAR ===========================
beat(6, "chapter_title",
     "In May 1922, Macleod announces the discovery to American doctors. It has a name now: insulin.",
     number=6, total=8, title="The miracle *year*", kicker="1922–1923", image="img/ryder.jpg", source=SHI)
beat(6, "kinetic_words",
     "But Toronto can barely make enough of it. Only a few critically ill patients can be treated.",
     text="Not / *enough*", image="img/tgh.jpg", style="replace", source=UTP)
beat(6, "viral_podcast",
     "In August, Elizabeth Hughes arrives, forty-five pounds and barely able to walk. Five weeks later she's ten pounds heavier, drinking a pint of cream a day.",
     photo="img/hughes-chart.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="A pint of *cream*", text_position="lower", retention="callback", source=UTP)
beat(6, "viral_podcast",
     "She went on to college, married, and lived to seventy-three, after roughly forty-two thousand injections. Most of her friends never knew.",
     photo="img/hughes.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="cinema-impact",
     text="42,000 *injections*", text_position="upper-side", source=f"{WEH}; {UTP}")
beat(6, "name_tag",
     "Then there's Teddy Ryder. He arrived aged five, weighing twenty-seven pounds.",
     name="Teddy Ryder", role="Patient · first injection July 10, 1922", badge="27 LB",
     image="img/ryder.jpg", at="Ryder.", source=UTP)
beat(6, "annotate_text",
     "A year later he wrote to Banting: I am a fat boy now and I feel fine.",
     eyebrow="TEDDY RYDER TO BANTING · 1923", paper="light",
     text="\"I am a fat boy now and I feel fine.\"",
     marks=[{"phrase": "fat boy now", "kind": "highlight", "at": "now"},
            {"phrase": "I feel fine", "kind": "underline", "at": "fine."}],
     image="img/ryder.jpg", source=UTP)
beat(6, "kinetic_words",
     "Teddy lived for over seventy years on insulin.",
     text="70+ years / *on insulin*", image="img/ryder-full.jpg", style="replace", source=UTP)
beat(6, "stat_counter",
     "By early 1923, more than a thousand diabetics were being treated by over two hundred and fifty doctors across the US and Canada.",
     value="1000", label="diabetics on insulin in the US and Canada by early 1923", eyebrow="ONE YEAR LATER",
     count_at="thousand", color="accent", image="img/lilly-hq.jpg", source=UTP)
beat(6, "viral_podcast",
     "Much of it is made by the American drug company Eli Lilly, in Indianapolis.",
     photo="img/lilly-hq.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Eli *Lilly*", text_position="lower", source=f"{UTP}; {SHI}")
beat(6, "viral_podcast",
     "In October 1923, the Nobel Prize goes to Banting and Macleod. Not Best. Not Collip.",
     photo="img/nobel-testamur.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Nobel: *two names*", text_position="upper-side", source=f"{NOB}; {SHI}")
beat(6, "kinetic_words",
     "Banting is furious. He splits his prize money with Best. Macleod then splits his with Collip.",
     text="Split / *the money*", image="img/best-banting-24.jpg", cine_transition="punch", sfx=[{"type": "vine-boom", "word": "Collip."}], source=SHI)
beat(6, "but_wait",
     "But by then, the four of them had already done something stranger with the rights to their discovery.",
     sub="What they did *with the patent*", at="discovery.", image="img/nobel-testamur.jpg", retention="open-loop", source=FDM)

# =============================================================== 7 · THE ONE-DOLLAR PATENT ======================
beat(7, "chapter_title",
     "Here's the part everybody shares.",
     number=7, total=8, title="The one-dollar *patent*", kicker="1923", image="img/nobel-testamur.jpg")
beat(7, "viral_podcast",
     "Banting, Best and Collip sign their insulin patent over to the University of Toronto. The price: one dollar each.",
     photo="img/best-banting-24.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="*$1* each", text_position="upper-side", sfx=[{"type": "vine-boom", "word": "each."}], source=f"{FDM}; {NOB}; {SNO}")
beat(7, "annotate_text",
     "Why? Their letter to the university explains: anyone would be free to make the extract, but no one could secure a profitable monopoly.",
     eyebrow="LETTER TO U OF T PRESIDENT · APRIL 12, 1922", paper="light",
     text="\"Anyone would be free to prepare the extract, but no one could secure a profitable monopoly.\"",
     marks=[{"phrase": "free to prepare", "kind": "highlight", "at": "extract,"},
            {"phrase": "profitable monopoly", "kind": "underline", "at": "monopoly."}],
     image="img/nobel-testamur.jpg", source=FDM)
beat(7, "viral_podcast",
     "Now, the quote I promised. You've probably seen it: Insulin does not belong to me, it belongs to the world.",
     photo="img/banting.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="'It belongs *to the world*'", text_position="lower", retention="payoff", source=f"{NOB}; {SNO}")
beat(7, "viral_podcast",
     "It's on university websites, the Nobel Prize site, even the World Health Organization's social media.",
     photo="img/time-1923.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Everywhere", text_position="upper-side", source=f"{SNO}; {NOB}; {UTM}")
beat(7, "kinetic_words",
     "But fact-checkers at Snopes found no evidence Banting ever said it.",
     text="No evidence / *he said it*", image="img/banting.jpg", style="replace",
     sfx=[{"type": "vinyl-stop", "word": "it."}], retention="payoff", source=SNO)
beat(7, "viral_podcast",
     "The earliest source they found is a 1959 children's biography, eighteen years after Banting died. It's not in historian Michael Bliss's major biography.",
     photo="img/banting-polya.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="A *1959* children's book", text_position="lower", source=SNO)
beat(7, "viral_podcast",
     "And the dollar wasn't the end of the money. The university licensed drug companies to make insulin, at a five percent royalty.",
     photo="img/lilly-hq.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="5% *royalty*", text_position="upper-side", source=UTM)
beat(7, "stat_counter",
     "According to a 2021 medical journal article, in the first year Eli Lilly could charge for insulin, it brought in over a million dollars.",
     value="1", label="million dollars+: Lilly's first paid year of insulin (JCI 2021)",
     eyebrow="THE OTHER SIDE", count_at="million", color="danger", image="img/lilly-hq.jpg", source=SNO)
beat(7, "kinetic_words",
     "The dollar was real. The quote probably wasn't. And the money didn't stop.",
     text="Real dollar. / *Doubtful quote.*", image="img/nobel-testamur.jpg", size=110, retention="callback", source=SNO)
beat(7, "chapter_progress",
     "Which raises a question for today: what does that one-dollar drug cost now?",
     current=7, title="Next: 105 years later", label="ENGLISH CONVEY", image="img/insulin-vial.jpg",
     retention="open-loop", source=WIM)

# =============================================================== 8 · 105 YEARS LATER ============================
beat(8, "chapter_title",
     "January 2027. One hundred and five years since Leonard's first injection.",
     number=8, total=8, title="105 years *later*", kicker="2027", image="img/insulin-inject.jpg", source=WLT)
beat(8, "viral_podcast",
     "In America, insulin prices climbed for decades. In 2019, a congressional committee put the yearly cost for type one at about $5,700.",
     photo="img/insulin-vial.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="$5,705 *a year*", text_position="upper-side", source=WIM)
beat(8, "stat_counter",
     "A RAND study that year found the average American price per unit was about eight times Canada's.",
     value="8", label="× Canada's average insulin price per unit (RAND, Oct 2019)", eyebrow="RAND · 2019",
     count_at="eight", color="danger", image="img/insulin-pen.jpg", source=SNO)
beat(8, "kinetic_words",
     "Since 2023, caps have limited many Americans' out-of-pocket cost to thirty-five dollars a month.",
     text="$35 / *a month*", image="img/insulin-pen.jpg", style="replace", source=f"{SNO}; {WIM}")
beat(8, "viral_podcast",
     "But in November 2026, the World Health Organization said many people with type one still can't get affordable, quality insulin.",
     photo="img/insulin-inject.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="WHO · *Nov 2026*", text_position="lower", source=WHO)
beat(8, "viral_podcast",
     "And as drug firms race into weight-loss drugs, an access watchdog warns that if any of the three big insulin makers quit, it would be disastrous.",
     photo="img/insulin-vial-full.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Three *makers*", text_position="upper-side", source=GUA)
beat(8, "kinetic_words",
     "A cure sold for a dollar, and a hundred and five years later, the fight is still about access.",
     text="Sold for $1. / *Still a fight.*", image="img/nobel-testamur.jpg", cine_transition="punch", retention="callback",
     source=f"{FDM}; {WHO}; {GUA}")
beat(8, "viral_podcast",
     "In London, Ontario, beside Banting's old house, a Flame of Hope has burned since 1989. It will be put out only when a cure is found.",
     photo="img/banting-young.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="The Flame *of Hope*", text_position="lower", source=WFB)
beat(8, "chapter_overview",
     "So: a death sentence, a two a.m. idea, some dogs, a needle, a miracle year, and a dollar. That's the story.",
     mode="complete", title="The *whole* story", eyebrow="ENGLISH CONVEY · INSULIN",
     reveal_words=["sentence,", "idea,", "dogs,", "needle,", "year,", "dollar."])
beat(8, "question_hook",
     "Tell me in the comments: who deserves the most credit? Banting, Best, Collip, or Macleod?",
     question="Who deserves the credit? *Banting, Best, Collip or Macleod*?", options=["Banting", "Best", "Collip", "Macleod"],
     guess_seconds=0, image="img/best-banting-24.jpg", retention="comment-question")
beat(8, "end_screen",
     "And for another surprising slice of history, watch how coffee got banned, again and again.",
     question="Next: *when coffee was banned*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "Banned & Backfired: Coffee", "image": "img/lilly-hq.jpg"}],
     image="img/insulin-pen.jpg", retention="tease")
