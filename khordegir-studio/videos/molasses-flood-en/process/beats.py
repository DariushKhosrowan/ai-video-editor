# -*- coding: utf-8 -*-
"""The Great Molasses Flood (English Convey, Boston 1919) — SOURCE OF THE NARRATION.

Native English script. Facts: only M1–M20 of ../FACT-AUDIT.md (every one re-opened and checked on 2026-12-14).
One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · BOSTON 1919", "short": "Cold open", "image": "img/wm-aftermath-bpl.jpg"},
    {"title": "THE TANK THAT LEAKED", "short": "The tank", "image": "img/wm-tank-before.jpg"},
    {"title": "12:40 P.M.", "short": "The wave", "image": "img/wm-bera-051.jpg"},
    {"title": "TRAPPED", "short": "The rescue", "image": "img/wm-redcross-aftermath.jpg"},
    {"title": "THE PHYSICS OF A SLOW KILLER", "short": "The science", "image": "img/wm-blackstrap.jpg"},
    {"title": "THE ANARCHIST ALIBI", "short": "The cover story", "image": "img/wm-globe-frontpage.jpg"},
    {"title": "THE NEXT DAY", "short": "The twist", "image": "img/wm-last-lap-1918.jpg"},
    {"title": "UNDER THE BALL FIELD", "short": "Today", "image": "img/wm-marker.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


SCI = "Scientific American (Jabr, 2013): The Science of the Great Molasses Flood"
MM = "Mass Moments (Mass Humanities): Hugh Ogden issues report, 28 Apr 1925"
SOS = "Secretary of the Commonwealth of Massachusetts: The Boston Molasses Flood"
BOS = "City of Boston Archives: 100 years ago today (2019)"
SMI = "Smithsonian (Daley, 2016): The Sticky Science Behind the Deadly Boston Molasses Disaster"
APS = "APS News (Jan 2017): This Month in Physics History"
GUA = "The Guardian (Betancourt, 2019)"
BBC = "BBC Future (Greenwood, 2016), quoting Edwards Park, Smithsonian (1983)"
NARA = "National Archives: Amendment XVIII; govinfo House Manual (ratification dates)"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "Boston, January 15th, 1919. Just after noon, a police officer picks up a street call box to phone in his report.",
     photo="img/wm-bera-023.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="15 January *1919*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.7}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "Boston,", "text": "BOSTON.", "size": 150, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=SCI)
beat(1, "kinetic_words",
     "Then he hears a sound like machine guns.",
     text="A sound like / *machine guns*", image="img/wm-bera-051.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "machine"}], source=f"{SCI}; {MM}")
beat(1, "quote_cinematic",
     "He shouts into the phone: there's a wave of molasses coming down Commercial Street!",
     quote="There's a wave of *molasses* coming down Commercial Street!", author="Patrolman Frank McManus",
     role="as told in Dark Tide (Puleo)", year="1919", image="img/wm-aftermath-bpl.jpg", retention="hook-evidence",
     source=f"{SCI} (from Puleo, Dark Tide)")
beat(1, "stat_counter",
     "Molasses. Sweet, sticky, famously slow. It will kill twenty-one people.",
     value="21", label="people killed by the Great Molasses Flood", eyebrow="BOSTON · 1919",
     count_at="twenty-one", color="danger", image="img/wm-redcross-aftermath.jpg", source=f"{BOS}; {SCI}")
beat(1, "kinetic_words",
     "And the very next day, America makes a decision that makes this story even stranger. (pause)",
     text="The next day, / *America decides*…", image="img/wm-last-lap-1918.jpg", style="replace",
     retention="payoff-promise", cine_tease="the very next day", sfx=[{"type": "vinyl-stop", "word": "stranger."}])
beat(1, "question_hook",
     "So how does a slow syrup outrun a crowd? And who was really to blame?",
     question="How does a *slow syrup* outrun a crowd?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-blackstrap.jpg", retention="question")
beat(1, "chapter_overview",
     "This is the Great Molasses Flood. The route: the tank, the wave, the rescue, the science, the cover story, and the twist.",
     mode="overview", title="The *route*", eyebrow="ENGLISH CONVEY · BOSTON 1919",
     reveal_words=["tank", "wave", "rescue", "science", "cover", "twist"])

# =============================================================== 2 · THE TANK ==================================
beat(2, "chapter_title",
     "To understand the wave, start with the tank. Back to 1915.",
     number=2, total=8, title="The tank that *leaked*", kicker="BOSTON · 1915", subtitle="529 Commercial Street, North End",
     image="img/wm-tank-before.jpg", source=SOS)
beat(2, "viral_podcast",
     "On the waterfront of Boston's North End, a company builds a giant steel tank. Fifty feet tall. Ninety feet wide.",
     photo="img/wm-tank-before.jpg", visual_look="noir-doc", motion="zoom-in", font_style="documentary-clean",
     text="50 ft tall · *90 ft wide*", text_position="upper-side", source=f"{BOS}; {SCI}")
beat(2, "stat_counter",
     "When it's full, it holds about two point three million gallons of molasses. Around twenty-six million pounds.",
     value="26", label="million pounds of molasses (≈ 2.3 million US gallons)", eyebrow="ONE TANK",
     count_at="twenty-six", color="accent", image="img/wm-tank-scale.jpg", source=f"{MM}; {SMI}")
beat(2, "viral_podcast",
     "Why so much? Molasses can be turned into alcohol. Not mostly for drinking. For industry, and for munitions in the First World War.",
     photo="img/wm-molasses-farm.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Molasses → *industrial alcohol*", text_position="lower", source=f"{SOS}; {BBC}")
beat(2, "name_tag",
     "The man in charge of building it is a company manager named Arthur Jell.",
     name="Arthur P. Jell", role="USIA manager in charge of the tank", badge="1915",
     image="img/wm-tank-before.jpg", at="Jell", source=SOS)
beat(2, "kinetic_words",
     "According to the later investigation, he had no engineering training. He couldn't even read a blueprint.",
     text="No engineer. / Couldn't read *a blueprint*.", image="img/wm-tank-before.jpg", style="replace",
     cine_transition="punch", source=MM)
beat(2, "kinetic_words",
     "The job is rushed. A shipment of molasses is already on its way. So the tank is never properly tested by filling it with water.",
     text="Rushed. / Never tested *with water*.", image="img/wm-tank-before.jpg", style="replace", source=f"{SOS}; {MM}")
beat(2, "viral_podcast",
     "And from the very first day, it leaks.",
     photo="img/wm-pour-molasses.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="From day one…", text_position="lower",
     cine_slam=[{"word": "leaks.", "text": "IT LEAKS.", "size": 160, "color": "danger", "hold": 0.6}], source=f"{SOS}; {MM}")
beat(2, "viral_podcast",
     "Molasses oozes down the sides. Neighborhood kids bring cans and sticks to collect the drips and take them home as a treat.",
     photo="img/wm-northend-1899.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Kids collect *the drips*", text_position="lower", source=f"{SOS}; {BOS}")
beat(2, "question_hook",
     "So what does the company do about the leaks? Take a guess.",
     question="What does the company do *about the leaks*?", options=["Fix them", "Empty the tank", "Paint it"],
     guess_seconds=3, image="img/wm-tank-before.jpg", retention="question")
beat(2, "kinetic_words",
     "They paint the tank brown. The color of molasses. So the leaks are harder to see.",
     text="They paint it / *brown*.", image="img/wm-blackstrap.jpg", cine_transition="flash",
     sfx=[{"type": "vine-boom", "word": "brown."}], retention="payoff", source=f"{MM}; {BOS}; {APS}")
beat(2, "viral_podcast",
     "One worker, Isaac Gonzalez, had kept warning his bosses. In September 1918, he quits. Four months later, a ship from the Caribbean fills the tank almost to the top. What happens next?",
     photo="img/wm-bera-023.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Filled *almost to the top*", text_position="lower", retention="open-loop", source=f"{SOS}; {GUA}; {SMI}")

# =============================================================== 3 · THE WAVE ==================================
beat(3, "chapter_title",
     "January 15th, 1919. And it's strangely warm.",
     number=3, total=8, title="*12:40* p.m.", kicker="BOSTON · 15 JAN 1919", image="img/wm-bera-051.jpg")
beat(3, "viral_podcast",
     "After a stretch of freezing days, the temperature climbs above forty degrees Fahrenheit. People eat lunch outside, and children play in the street.",
     photo="img/wm-northend-1899.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Above *40 °F* in January", text_position="lower", source=f"{MM}; {BOS}")
beat(3, "kinetic_words",
     "Then, at around 12:40, the rivets start to pop.",
     text="*12:40 p.m.*", image="img/wm-bera-051.jpg", size=150, cine_transition="cut",
     source=f"{APS}; {BBC}")
beat(3, "viral_podcast",
     "Witnesses describe a deep rumble, then a rat-a-tat like machine-gun fire, as rivets shoot out of the steel.",
     photo="img/wm-bera-054.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Rivets shoot *like bullets*", text_position="upper-side",
     sfx=[{"type": "vine-boom", "word": "rat-a-tat"}], source=f"{MM}; {SCI}")
beat(3, "viral_podcast",
     "And the tank comes apart.",
     photo="img/wm-el-structure.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="", text_position="lower",
     cine_slam=[{"word": "apart.", "text": "COLLAPSE.", "size": 160, "color": "danger", "hold": 0.6}], source=MM)
beat(3, "stat_counter",
     "A wave of molasses rushes out at an estimated thirty-five miles per hour.",
     value="35", label="mph: estimated speed of the wave (≈ 56 km/h)", eyebrow="THE WAVE",
     count_at="thirty-five", color="danger", image="img/wm-aftermath-bpl.jpg", source=f"{SCI}; {SMI}; {BOS}")
beat(3, "viral_podcast",
     "How tall was it? Reports vary a lot, from fifteen feet to forty. Hold that thought.",
     photo="img/wm-aftermath-bpl.jpg", visual_look="vibrant-hook", motion="zoom-out", font_style="viral-sans",
     text="How tall? *15 to 40 ft* (reports vary)", text_position="lower", retention="open-loop", source=SMI)
beat(3, "viral_podcast",
     "It smashes into the steel supports of the elevated railway and bends them.",
     photo="img/wm-bera-054.jpg", visual_look="noir-doc", motion="pan-left", font_style="documentary-clean",
     text="The elevated railway, *bent*", text_position="upper-side", source=f"{BOS}; {APS}")
beat(3, "kinetic_words",
     "One quick-thinking train operator stops an oncoming train before it reaches the broken track.",
     text="A train, / *stopped in time*.", image="img/wm-bera-051.jpg", style="replace", source=SOS)
beat(3, "viral_podcast",
     "The Engine 31 firehouse is knocked off its foundation, with firemen inside.",
     photo="img/wm-wreckage-el.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Firehouse *off its foundation*", text_position="upper-side",
     cine_slam=[{"word": "knocked", "text": "ENGINE 31.", "size": 130, "hold": 0.5}], source=f"{GUA}; {BOS}")
beat(3, "annotate_text",
     "The Boston Post described it the next day. Molasses, waist deep, covered the street, and swirled and bubbled about the wreckage.",
     eyebrow="THE BOSTON POST · 16 JAN 1919", paper="light",
     text="Molasses, waist deep, covered the street and swirled and bubbled about the wreckage.",
     marks=[{"phrase": "waist deep", "kind": "highlight", "at": "waist"},
            {"phrase": "swirled and bubbled", "kind": "underline", "at": "bubbled"}],
     retention="evidence", source="Boston Post, 16 Jan 1919, as quoted by Mass Moments")
beat(3, "but_wait",
     "But the wave was only the beginning. Because molasses doesn't drain away like water. It stays.",
     sub="Molasses doesn't drain away. *It stays.*", at="stays.", image="img/wm-aftermath-bpl.jpg",
     retention="open-loop")

# =============================================================== 4 · TRAPPED ===================================
beat(4, "chapter_title",
     "In the first minutes, help comes from the harbor.",
     number=4, total=8, title="*Trapped*", kicker="THE RESCUE", image="img/wm-redcross-aftermath.jpg")
beat(4, "stat_counter",
     "A training ship, the USS Nantucket, is docked nearby. One hundred and sixteen cadets run toward the disaster.",
     value="116", label="cadets from the training ship USS Nantucket", eyebrow="FIRST ON THE SCENE",
     count_at="sixteen", color="accent", image="img/wm-redcross-aftermath.jpg", source=SOS)
beat(4, "viral_podcast",
     "They wade into molasses to pull people out. Police, the Red Cross, soldiers and sailors soon follow.",
     photo="img/wm-redcross-aftermath.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Wading in *to pull people out*", text_position="lower", source=f"{SOS}; {APS}")
beat(4, "name_tag",
     "Anthony di Stasio was walking home from school with his sisters when the wave picked him up.",
     name="Anthony di Stasio", role="Walking home from the Michelangelo School", badge="SURVIVOR",
     image="img/wm-aftermath-bpl.jpg", at="Anthony", source=BBC)
beat(4, "viral_podcast",
     "He was carried on the crest, almost like surfing. Then the molasses rolled him over and over, and he passed out.",
     photo="img/wm-aftermath-bpl.jpg", visual_look="noir-doc", motion="drift-up", font_style="editorial-essay",
     text="Carried *on the crest*", text_position="lower", source=BBC)
beat(4, "viral_podcast",
     "When he opened his eyes, he was under a sheet, on the side of the room kept for the dead. His sisters were staring at him.",
     photo="img/wm-redcross-aftermath.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Laid among *the dead*", text_position="upper-side", source=BBC)
beat(4, "kinetic_words",
     "Anthony lived. His sister Maria, ten years old, did not.",
     text="Anthony *lived*. / Maria, 10, *did not*.", image="img/wm-aftermath-bpl.jpg", style="replace",
     cine_freeze={"word": "not.", "text": "MARIA, 10.", "hold": 1.2}, source=f"{BBC}; {BOS}")
beat(4, "viral_podcast",
     "Another ten-year-old, Pasquale Iantosca, died too. So did George Layhe, a firefighter at Engine 31.",
     photo="img/wm-wreckage-el.jpg", visual_look="noir-doc", motion="zoom-out", font_style="documentary-clean",
     text="Pasquale, 10 · *George Layhe*, firefighter", text_position="lower", source=BOS)
beat(4, "stat_counter",
     "In all, twenty-one people died, and about one hundred and fifty were injured. Some died of their injuries in the weeks that followed.",
     value="150", label="people injured (21 killed)", eyebrow="THE TOLL", count_at="fifty",
     color="danger", image="img/wm-redcross-aftermath.jpg", source=f"{SCI}; {BOS}")
beat(4, "viral_podcast",
     "The cleanup takes weeks. Fireboats spray salt water, which breaks the molasses down. Boston Harbor turns brown.",
     photo="img/wm-bera-031.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Salt water *breaks it down*", text_position="lower", source=f"{BOS}; {SOS}")
beat(4, "question_hook",
     "Which raises the question everyone in Boston was asking. How can a liquid that slow be that deadly?",
     question="How can something *that slow* be that deadly?", cta="The science ↓", guess_seconds=0,
     image="img/wm-blackstrap.jpg", retention="question")

# =============================================================== 5 · THE PHYSICS ===============================
beat(5, "chapter_title",
     "There's an old saying in America: slow as molasses in January.",
     number=5, total=8, title="The physics of a *slow killer*", kicker="THE SCIENCE", image="img/wm-blackstrap.jpg",
     source=SMI)
beat(5, "viral_podcast",
     "In 2016, a team at Harvard, led by fluid-dynamics researcher Nicole Sharp, set out to understand that day.",
     photo="img/wm-pour-molasses.jpg", visual_look="warm-essay", motion="zoom-in", font_style="documentary-clean",
     text="Harvard, *2016*", text_position="upper-side", source=f"{SMI}; {APS}")
beat(5, "kinetic_words",
     "First, molasses is heavy. About one and a half times as dense as water.",
     text="Heavy: / *1.5×* water", image="img/wm-blackstrap.jpg", style="replace",
     source="APS Division of Fluid Dynamics 2016 abstract (Sharp, Kennedy, Rubinstein)")
beat(5, "define_term",
     "Second, it's viscous. Viscosity is how much a liquid resists flowing. Molasses is thousands of times more viscous than water.",
     term="viscosity", phonetic="/vɪˈskɒsɪti/", pos="noun",
     definition="how much a liquid *resists flowing*", example="molasses: thousands of times more viscous than water",
     eyebrow="THE KEY WORD", highlight_at="resists", image="img/wm-blackstrap.jpg",
     source=f"APS DFD 2016 abstract; {SCI}")
beat(5, "viral_podcast",
     "So why was it so fast? Fifty feet of heavy liquid, falling all at once. Gravity does the rest.",
     photo="img/wm-tank-scale.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="cinema-impact",
     text="50 ft of liquid, *falling at once*", text_position="lower", source=f"{APS}; Guardian (2017)")
beat(5, "viral_podcast",
     "Here's the catch. The new molasses had arrived warmer than the cold Boston air. And warm molasses flows more easily.",
     photo="img/wm-pour-molasses.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Warm molasses *flows faster*", text_position="lower", retention="twist", source=SMI)
beat(5, "kinetic_words",
     "The team chilled corn syrup in a walk-in refrigerator, and watched how it flowed as it got colder.",
     text="Corn syrup / in a *walk-in fridge*", image="img/wm-pour-molasses.jpg", style="replace", source=SMI)
beat(5, "stat_counter",
     "As the molasses spread out and cooled, it got thicker. Sharp said easily four or more times as viscous.",
     value="4", prefix="×", label="as viscous once it cooled in the January air (Sharp)", eyebrow="THE FINDING",
     count_at="four", color="danger", image="img/wm-blackstrap.jpg", source=SMI)
beat(5, "kinetic_words",
     "That's the deadly part. Fast enough to knock you down. Then thick enough to trap you.",
     text="Fast enough to *knock you down*. / Thick enough to *trap you*.", image="img/wm-aftermath-bpl.jpg",
     cine_transition="flash", retention="payoff", source=f"{SCI}; {SMI}")
beat(5, "viral_podcast",
     "People pinned in the wreckage had to keep molasses away from their mouth and nose just to breathe, while rescuers struggled to reach them.",
     photo="img/wm-wreckage-el.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Fighting *to breathe*", text_position="upper-side", source=SMI)
beat(5, "but_wait",
     "So the science explains the wave. But it doesn't explain the tank. Why did it burst? The company had an answer ready.",
     sub="Why did the tank *burst*?", at="burst?", image="img/wm-globe-frontpage.jpg", retention="open-loop")

# =============================================================== 6 · THE ANARCHIST ALIBI =======================
beat(6, "chapter_title",
     "The tank belonged to a giant company, United States Industrial Alcohol. Its answer: anarchists.",
     number=6, total=8, title="The *anarchist* alibi", kicker="THE COVER STORY", image="img/wm-globe-frontpage.jpg",
     source=MM)
beat(6, "viral_podcast",
     "The company said someone had blown the tank up with a bomb.",
     photo="img/wm-globe-frontpage.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="'Someone *blew it up*'", text_position="upper-side",
     cine_slam=[{"word": "bomb.", "text": "A BOMB?", "size": 150, "hold": 0.5}], source=f"{MM}; {BOS}")
beat(6, "viral_podcast",
     "And in 1919, that didn't sound crazy. Anarchists had bombed some of the company's sites in New York, and there had been dozens of explosions around Boston that year.",
     photo="img/wm-boston-post.jpg", visual_look="noir-doc", motion="pan-left", font_style="documentary-clean",
     text="It *didn't sound crazy*", text_position="lower", retention="honesty", source=MM)
beat(6, "kinetic_words",
     "But the families of the dead and injured, mostly poor Italian and Irish workers, sued.",
     text="The families / *sue*.", image="img/wm-northend-1899.jpg", cine_transition="punch", source=MM)
beat(6, "stat_counter",
     "One hundred and nineteen claims were combined into one of the first big class-action cases in Massachusetts.",
     value="119", label="plaintiffs in one combined case: Dorr v. USIA", eyebrow="THE CASE",
     count_at="nineteen", color="accent", image="img/wm-globe-frontpage.jpg", source=f"{GUA}; {SOS}")
beat(6, "name_tag",
     "The court appointed an auditor, Colonel Hugh Ogden, to hear the evidence. About a thousand witnesses testified.",
     name="Col. Hugh W. Ogden", role="Court-appointed auditor", badge="1919 to 1925",
     image="img/wm-globe-frontpage.jpg", at="Ogden", source=MM)
beat(6, "true_false",
     "So, true or false? The tank was blown up by anarchists. Three, two, one... False.",
     statement="The tank was blown up *by anarchists*", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="No evidence of a bomb. The tank *failed*.", image="img/wm-el-structure.jpg",
     retention="re-hook", source=MM)
beat(6, "kinetic_words",
     "In April 1925, Ogden found no evidence of a bomb. The tank failed because it was badly built and never properly checked.",
     text="No bomb. / *Badly built*.", image="img/wm-el-structure.jpg", style="replace",
     cine_transition="ink", source=f"{MM}; {GUA}")
beat(6, "viral_podcast",
     "Modern engineers agree. In 2014, Ronald Mayville found the steel was about half as thick as it should have been, and brittle.",
     photo="img/wm-el-structure.jpg", visual_look="noir-doc", motion="push-drift", font_style="documentary-clean",
     text="Steel *half as thick* as needed", text_position="upper-side", source=APS)
beat(6, "kinetic_words",
     "The company paid about six hundred and twenty-eight thousand dollars. Roughly seven thousand dollars per family of those killed.",
     text="$628,000 / ≈ *$7,000* per family", image="img/wm-globe-frontpage.jpg", style="replace",
     source=f"{GUA}; {APS}")
beat(6, "viral_podcast",
     "And it changed the rules. According to historian Stephen Puleo, engineers now had to sign off on plans, and inspectors had to check them.",
     photo="img/wm-bera-031.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Engineers *sign off* now", text_position="lower", source=f"{BOS} (citing Puleo); {MM}")
beat(6, "question_hook",
     "But remember that decision America made the very next day? This is where the story gets strange.",
     question="What did America decide *the next day*?", cta="The twist ↓", guess_seconds=0,
     image="img/wm-last-lap-1918.jpg", retention="callback")

# =============================================================== 7 · THE NEXT DAY ==============================
beat(7, "chapter_title",
     "January 16th, 1919. In Nebraska, lawmakers vote yes. And if you're enjoying this story, now's a great moment to subscribe.",
     number=7, total=8, title="The *next day*", kicker="NEBRASKA · 16 JAN 1919", image="img/wm-last-lap-1918.jpg",
     cine_subscribe={"word": "subscribe.", "text": "SUBSCRIBE"}, source=NARA)
beat(7, "viral_podcast",
     "Nebraska becomes the thirty-sixth state to approve the Eighteenth Amendment. That's enough. Prohibition is now in the Constitution.",
     photo="img/wm-last-lap-1918.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="State *#36*: Prohibition", text_position="upper-side",
     cine_slam=[{"word": "Prohibition", "text": "PROHIBITION.", "size": 130, "hold": 0.6}], source=NARA)
beat(7, "annotate_text",
     "Here are the words. The manufacture, sale or transportation of intoxicating liquors, for beverage purposes, is hereby prohibited.",
     eyebrow="AMENDMENT XVIII · RATIFIED 16 JAN 1919", paper="light",
     text="the manufacture, sale, or transportation of intoxicating liquors… for beverage purposes is hereby prohibited",
     marks=[{"phrase": "intoxicating liquors", "kind": "underline", "at": "intoxicating"},
            {"phrase": "for beverage purposes", "kind": "circle", "at": "beverage"}],
     source=NARA)
beat(7, "kinetic_words",
     "So, one day after the flood, the nation locked in a ban on drinking alcohol.",
     text="One day later: / a ban on *drinking alcohol*", image="img/wm-kansas-liquor.jpg", cine_transition="flash",
     retention="payoff", source=NARA)
beat(7, "viral_podcast",
     "Some historians argue the company was racing Prohibition, even pushing to supply liquor distilleries. We can't prove that's why the tank was so full that week. But the timing is hard to forget.",
     photo="img/wm-kansas-liquor.jpg", visual_look="noir-doc", motion="pan-left", font_style="documentary-clean",
     text="Racing *Prohibition*? (some historians)", text_position="lower",
     source=f"{MM}; Wikipedia summary of several authors")
beat(7, "viral_podcast",
     "And notice two words: beverage purposes. Industrial alcohol, the kind this tank mostly fed, was not what the amendment banned. So what's on that spot today?",
     photo="img/wm-last-lap-1918.jpg", visual_look="warm-essay", motion="zoom-out", font_style="editorial-essay",
     text="'*Beverage* purposes'", text_position="upper-side", retention="open-loop", source=f"{NARA}; {SOS}")

# =============================================================== 8 · TODAY =====================================
beat(8, "chapter_title",
     "Back to Commercial Street, more than a hundred years later.",
     number=8, total=8, title="Under the *ball field*", kicker="BOSTON · TODAY", image="img/wm-marker.jpg")
beat(8, "map_pin",
     "Today it's a park. Langone Park, with a baseball field, a playground and bocce courts.",
     place="Langone Park", region="North End, Boston", lat=42.3685, lon=-71.0559, zoom=3.4,
     fact="The tank site is now *Langone Park*", pin_at="Langone", eyebrow="529 COMMERCIAL ST", image="img/wm-marker.jpg",
     source="Wikipedia: Great Molasses Flood (Area today)")
beat(8, "viral_podcast",
     "In 2019, for the hundredth anniversary, archaeologists scanned the field with ground-penetrating radar. One signal, about twenty inches down, might be the tank's base. Or it might just be old landscaping.",
     photo="img/wm-detail-map.jpg", visual_look="warm-essay", motion="zoom-in", font_style="documentary-clean",
     text="A signal *≈ 20 in* down?", text_position="lower",
     source="AP (2019); UMass Boston Fiske Center blog (2019)")
beat(8, "viral_podcast",
     "People stood in a circle on the field, tracing the edge of the tank, and the names of the twenty-one dead were read aloud.",
     photo="img/wm-marker.jpg", visual_look="warm-essay", motion="drift-up", font_style="editorial-essay",
     text="A circle where *the tank stood*", text_position="upper-side", source="Boston Globe (2019); Fiske Center blog")
beat(8, "true_false",
     "Now, that height I promised to come back to. The plaque nearby says the wave was forty feet high. True or false? Three, two, one...",
     statement="The wave was *40 feet* high", verdict="false", verdict_at="one...",
     guess_seconds=3, explanation="Probably not: ≈ 15 ft (witnesses) to ≈ 25 ft (estimates).", image="img/wm-marker.jpg",
     retention="re-hook", source=f"{SMI}; {SOS}; {SCI}")
beat(8, "viral_podcast",
     "Probably false. Witnesses described about fifteen feet, and later estimates go up to about twenty-five. Even fifteen feet is about as tall as a double-decker bus.",
     photo="img/wm-tank-scale.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="viral-sans",
     text="≈ 15 to *≈ 25 ft*", text_position="lower", retention="payoff", source=f"{SOS}; {GUA}; {SCI}")
beat(8, "viral_podcast",
     "For decades afterwards, people said the neighborhood still smelled of molasses on hot summer days. Folklore, maybe. But Boston never forgot.",
     photo="img/wm-bera-023.jpg", visual_look="warm-essay", motion="pan-right", font_style="editorial-essay",
     text="'It still *smelled of molasses*'", text_position="upper-side", retention="honesty",
     source="Edwards Park, Smithsonian (1983), via Wikipedia")
beat(8, "question_hook",
     "Your turn. Had you ever heard of the Molasses Flood before today? Tell me in the comments, and where you're watching from.",
     question="Had you heard of *the Molasses Flood*?", cta="Tell me in the comments", guess_seconds=0,
     image="img/wm-blackstrap.jpg", retention="comment-question")
beat(8, "end_screen",
     "And if that Prohibition twist got you, watch our Banned and Backfired episode on alcohol next. See you there.",
     question="Next: *Alcohol* was banned", eyebrow="BANNED & BACKFIRED", subscribe="SUBSCRIBE",
     videos=[{"title": "Coffee Was Banned. Here's Why It Backfired.", "image": "img/wm-blackstrap.jpg"}],
     image="img/wm-kansas-liquor.jpg", retention="tease")
