# -*- coding: utf-8 -*-
"""Agatha Christie Vanished for 11 Days (English channel, history/mystery) — SOURCE OF THE NARRATION.

Native English script, 100th anniversary of the disappearance (3–14 December 1926).
Facts: only C1–C30 of ../FACT-AUDIT.md (every source opened on 2026-12-15).
Legends and contested claims are said as such ("reportedly", "most accounts", "press estimates").

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · SURREY 1926", "short": "Cold open", "image": "img/wm-newlands.jpg"},
    {"title": "THE WORST YEAR", "short": "1926", "image": "img/wm-christies-1922.jpg"},
    {"title": "THE NIGHT SHE VANISHED", "short": "3 December", "image": "img/wm-cowley.jpg"},
    {"title": "THE HUNT", "short": "The hunt", "image": "img/wm-silentpool.jpg"},
    {"title": "MRS TERESA NEELE", "short": "Harrogate", "image": "img/wm-oldswan.jpg"},
    {"title": "FOUND", "short": "Found", "image": "img/wm-hydro-1926.jpg"},
    {"title": "WHAT REALLY HAPPENED?", "short": "The theories", "image": "img/wm-agatha.jpg"},
    {"title": "THE ANSWER SHE GAVE", "short": "The answer", "image": "img/wm-typewriter.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


NA = "The National Archives, HO 45/25904 (Kenward letter, 9 Feb 1927)"
SMI = "Smithsonian (J. Sams, 3 Dec 2026)"
BBC = "BBC News (3 Dec 2026)"
GDN = "The Guardian (M. Denes, 28 Nov 2026)"
SPEC = "The Spectator, 18 Dec 1926, p. 3"
HUK = "Historic UK: The Curious Disappearance of Agatha Christie"
SWAN = "The Old Swan Hotel: The Agatha Christie Connection"
WIKI = "Wikipedia: Disappearance of Agatha Christie / Agatha Christie"
TIMES = "The Times personal column, 11 Dec 1926 (via The Times, 2010)"
GWR = "Guinness World Records: best-selling author for fiction"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "December 4th, 1926, Surrey. A car is found halfway down a slope above a chalk pit, nose in the bushes, headlights still on.",
     photo="img/wm-newlands.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="4 December *1926*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.8}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "headlights", "text": "LIGHTS STILL ON", "size": 120, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=NA)
beat(1, "kinetic_words",
     "Inside: a fur coat, a suitcase, and a driving licence. The driver is gone. Her name is Agatha Christie.",
     text="The driver: *gone* / Agatha Christie", image="img/wm-cowley.jpg", style="replace",
     cine_transition="flash", sfx=[{"type": "vine-boom", "word": "Christie."}], source=NA)
beat(1, "viral_podcast",
     "A mystery writer, vanished into her own mystery. Even the creator of Sherlock Holmes gets involved.",
     photo="img/wm-agatha-young.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="A mystery writer, *vanished*", text_position="lower",
     cine_slam=[{"word": "Holmes", "text": "SHERLOCK?", "size": 140, "hold": 0.5}], source=f"{NA}; {HUK}")
beat(1, "kinetic_words",
     "For eleven days, nobody finds her. (pause)",
     text="*11 days.*", image="img/wm-silentpool.jpg", size=170, retention="silence",
     sfx=[{"type": "vinyl-stop", "word": "her."}], source=NA)
beat(1, "question_hook",
     "Yet while the country searched, a clue appeared in Britain's most famous newspaper. Stay, and I'll show you exactly what it said.",
     question="The clue *in the newspaper*?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-christies-1922.jpg", retention="payoff-promise", cine_tease="exactly what it said")
beat(1, "chapter_overview",
     "A hundred years on, here's what really happened. The worst year, the night she left, the hunt, the hotel, and the theories.",
     mode="overview", title="The *route*", eyebrow="100 YEARS LATER",
     reveal_words=["year", "night", "hunt", "hotel", "theories"])

# =============================================================== 2 · THE WORST YEAR ============================
beat(2, "chapter_title",
     "Rewind to 1926. Agatha Christie is thirty-six, and on paper, life is going brilliantly.",
     number=2, total=8, title="The worst *year*", kicker="ENGLAND · 1926",
     subtitle="Agatha and Archie Christie (left and right), 1922", image="img/wm-christies-1922.jpg", source=WIKI)
beat(2, "viral_podcast",
     "That June, she publishes The Murder of Roger Ackroyd. It's so popular, a second printing is ordered within weeks.",
     photo="img/wm-ackroyd.jpg", visual_look="warm-essay", motion="pan-right", font_style="editorial-essay",
     text="June 1926: *Roger Ackroyd*", text_position="lower",
     cine_slam=[{"word": "second", "text": "2ND PRINTING", "size": 120, "hold": 0.5}], source=SMI)
beat(2, "name_tag",
     "Her husband is Archie Christie. A First World War pilot, now working in the City of London.",
     name="Archie Christie", role="Ex-Royal Flying Corps · works in the City", badge="m. 1914",
     image="img/wm-christies-1922.jpg", at="Archie", source=WIKI)
beat(2, "viral_podcast",
     "But behind closed doors, it's falling apart. In April, her mother had died. They were very close, and Agatha was devastated.",
     photo="img/wm-christies-1922.jpg", visual_look="noir-doc", motion="zoom-in", font_style="documentary-clean",
     text="April 1926: *her mother dies*", text_position="lower", source=f"{BBC}; {WIKI}")
beat(2, "kinetic_words",
     "Then in August, Archie tells her he's in love with a younger woman, Nancy Neele. He wants a divorce.",
     text="August: *'I want a divorce.'*", image="img/wm-christies-1922.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "divorce."}], source=f"{BBC}; {GDN}")
beat(2, "kinetic_words",
     "Remember that name. Neele. It comes back later, in the strangest way.",
     text="Remember: *NEELE*", image="img/wm-christies-1922.jpg", size=150, retention="open-loop",
     cine_tease="the strangest way")
beat(2, "quote_cinematic",
     "Her biographer Laura Thompson has a phrase for it. Her year from hell.",
     quote="Her *year from hell*.", author="Laura Thompson", role="Biographer, Eleven Days (2026)",
     year="on 1926", image="img/wm-agatha.jpg", source=BBC)
beat(2, "true_false",
     "Quick one. True or false? In 1926, Agatha Christie was already a household name. Three, two, one... False. Not yet. What happened next changed that.",
     statement="In 1926 she was already a *household name*", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="Not yet. 1926 made her *headline news*.",
     image="img/wm-agatha.jpg", retention="re-hook", source=SMI)
beat(2, "question_hook",
     "So what happened on the night of Friday, December 3rd?",
     question="What happened on *3 December*?", cta="Next ↓", guess_seconds=0,
     image="img/wm-cowley.jpg", retention="open-loop")

# =============================================================== 3 · THE NIGHT SHE VANISHED ====================
beat(3, "chapter_title",
     "That Friday, Agatha and Archie argue. He leaves to spend the weekend with friends. Nancy Neele, it's said, is one of them.",
     number=3, total=8, title="The night she *vanished*", kicker="SUNNINGDALE · 3 DECEMBER 1926",
     image="img/wm-cowley.jpg", source=f"{NA}; {WIKI}")
beat(3, "viral_podcast",
     "Late that evening, Agatha goes upstairs and kisses her daughter Rosalind goodnight. Rosalind is seven, and fast asleep.",
     photo="img/wm-agatha.jpg", visual_look="noir-doc", motion="drift-up", font_style="documentary-clean",
     text="A goodnight *kiss*", text_position="lower", source=f"{NA}; {GDN}")
beat(3, "kinetic_words",
     "She leaves letters behind. Then she gets into her car, a Morris Cowley, and drives off into the dark.",
     text="Letters left. / *Into the dark.*", image="img/wm-cowley.jpg", style="replace",
     cine_transition="ink", source=f"{BBC}; {SMI}")
beat(3, "map_pin",
     "The next morning, the car turns up at Newlands Corner, near Guildford. About fifteen miles from home.",
     place="Newlands Corner", region="Surrey, England", lat=51.2325, lon=-0.5072, zoom=4,
     fact="4 Dec 1926: her car is found *above a chalk pit*", pin_at="Newlands", eyebrow="4 DECEMBER 1926",
     image="img/wm-newlands.jpg", source=f"{NA}; {SMI}")
beat(3, "annotate_text",
     "We have the police chief's own report. The car was found half-way down a grassy slope, its bonnet buried in some bushes, as if it had got out of control.",
     eyebrow="SURREY CONSTABULARY · HO 45/25904", paper="light",
     text="The Car being found half-way down a grassy slope well off the main road with its bonnet buried in some bushes, as if it had got out of control.",
     marks=[{"phrase": "bonnet buried in some bushes", "kind": "underline", "at": "bonnet"},
            {"phrase": "as if it had got out of control", "kind": "circle", "at": "control."}],
     source=NA)
beat(3, "kinetic_words",
     "In the car, her fur coat. In December. And no sign of her anywhere.",
     text="Her fur coat. / *In December.*", image="img/wm-cowley.jpg", size=140, cine_transition="cut",
     source=NA)
beat(3, "viral_podcast",
     "Then a witness. A man named McAlister says that at twenty past six that morning, he helped a woman who matched her description start that car.",
     photo="img/wm-newlands.jpg", visual_look="noir-doc", motion="pan-right", font_style="cinema-impact",
     text="6:20 a.m.: *a witness*", text_position="upper-side",
     cine_slam=[{"word": "witness.", "text": "A WITNESS", "size": 140, "hold": 0.5}], source=NA)
beat(3, "quote_cinematic",
     "She was, he said, very sparsely dressed for such an inclement morning. And strange in her manner.",
     quote="Very sparsely dressed for such an *inclement morning*.", author="McAlister, as told to police",
     role="Witness, Newlands Corner", year="4 Dec 1926", image="img/wm-newlands.jpg", source=NA)
beat(3, "question_hook",
     "So where did she go? Most people assumed the worst.",
     question="Where did she *go*?", cta="Assume the worst? ↓", guess_seconds=0,
     image="img/wm-silentpool.jpg", retention="open-loop")

# =============================================================== 4 · THE HUNT ==================================
beat(4, "chapter_title",
     "The newspapers go wild. A mystery writer has vanished, like a character in her own book. And if you're enjoying this, now's a great time to subscribe.",
     number=4, total=8, title="The *hunt*", kicker="SURREY · 4 TO 14 DECEMBER 1926", image="img/wm-silentpool.jpg",
     cine_subscribe={"word": "subscribe", "text": "SUBSCRIBE"}, source=f"{NA}; {SMI}")
beat(4, "kinetic_words",
     "Suicide. Murder. A publicity stunt. The papers print every theory, and some suggest her husband killed her.",
     text="Suicide? Murder? / *A stunt?*", image="img/wm-hydro-1926.jpg", style="replace", source=NA)
beat(4, "viral_podcast",
     "Some feared she'd drowned in a nearby lake with the perfect name for it. The Silent Pool.",
     photo="img/wm-silentpool.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="The *Silent Pool*", text_position="lower",
     cine_slam=[{"word": "Silent", "text": "THE SILENT POOL", "size": 120, "hold": 0.6}], source=f"{WIKI}; {HUK}")
beat(4, "stat_counter",
     "A newspaper offers a hundred-pound reward. And the Home Secretary himself leans on the police.",
     value="100", prefix="£", label="reward offered by the Daily News", eyebrow="REWARD",
     count_at="hundred", color="accent", image="img/wm-hydro-1926.jpg", source=f"{SMI}; {HUK}")
beat(4, "name_tag",
     "Then a famous name joins in. Sir Arthur Conan Doyle, the creator of Sherlock Holmes.",
     name="Sir Arthur Conan Doyle", role="Creator of Sherlock Holmes", badge="1926",
     image="img/wm-doyle.jpg", at="Doyle", source=f"{HUK}; {GDN}")
beat(4, "kinetic_words",
     "His method? He gives one of her gloves to a spirit medium. Yes, really.",
     text="One glove. / *A spirit medium.*", image="img/wm-doyle.jpg",
     cine_freeze={"word": "really.", "text": "REALLY.", "hold": 1.0}, source=f"{HUK}; {GDN}; {SWAN}")
beat(4, "viral_podcast",
     "Another crime writer, Dorothy L. Sayers, visits the spot where the car was found.",
     photo="img/wm-sayers.jpg", visual_look="warm-essay", motion="pan-left", font_style="editorial-essay",
     text="Dorothy L. Sayers *visits the scene*", text_position="lower", source=SWAN)
beat(4, "stat_counter",
     "Some press reports said a thousand police and fifteen thousand volunteers were searching, with aeroplanes overhead.",
     value="15000", label="volunteers searching (the press's highest estimate)", eyebrow="THE LEGEND",
     context="plus 'a thousand police' and aeroplanes", count_at="fifteen", color="danger",
     image="img/wm-silentpool.jpg", retention="re-hook", source=WIKI)
beat(4, "but_wait",
     "But wait. The man who actually ran the search wrote down what really happened.",
     sub="What *really* happened?", at="wait", image="img/wm-newlands.jpg", retention="open-loop", source=NA)
beat(4, "kinetic_words",
     "About three dozen regular officers, on two big search days, plus volunteers. The aeroplanes? Nothing to do with the police.",
     text="≈ 3 dozen officers. / Planes: *not police*.", image="img/wm-newlands.jpg", style="replace",
     cine_transition="punch", source=NA)
beat(4, "stat_counter",
     "And the total cost of the police search? About twenty-five pounds.",
     value="25", prefix="£", label="cost of the Surrey police search (Kenward, 1927)", eyebrow="THE BILL",
     count_at="twenty-five", color="accent", image="img/wm-newlands.jpg", retention="twist", source=NA)
beat(4, "quote_cinematic",
     "In his words, a good deal of press matter circulated in connection with the case was without foundation.",
     quote="A good deal of press matter … was *without foundation*.", author="William Kenward",
     role="Deputy Chief Constable, Surrey", year="1927", image="img/wm-hydro-1926.jpg", source=NA)
beat(4, "question_hook",
     "Meanwhile, about two hundred miles north, a woman is enjoying a very comfortable hotel.",
     question="Who is the woman *at the hotel*?", cta="Next ↓", guess_seconds=0,
     image="img/wm-oldswan.jpg", retention="open-loop", cine_tease="a very comfortable hotel", source=SMI)

# =============================================================== 5 · MRS TERESA NEELE ==========================
beat(5, "chapter_title",
     "Harrogate, Yorkshire. A fashionable spa town. A new guest at the Swan Hydropathic Hotel signs the register.",
     number=5, total=8, title="Mrs Teresa *Neele*", kicker="HARROGATE · 4 DECEMBER 1926",
     subtitle="Today: The Old Swan Hotel", image="img/wm-oldswan.jpg", source=f"{SMI}; {BBC}")
beat(5, "kinetic_words",
     "She signs as Mrs Teresa Neele, from Cape Town, South Africa.",
     text="Mrs Teresa *Neele* / Cape Town", image="img/wm-oldswan.jpg", style="replace", source=f"{SMI}; {WIKI}")
beat(5, "kinetic_words",
     "Neele. The surname of her husband's lover.",
     text="NEELE = / *his lover's name*", image="img/wm-christies-1922.jpg", size=140, cine_transition="cut",
     sfx=[{"type": "vine-boom", "word": "lover."}], retention="callback", source=f"{SMI}; {BBC}")
beat(5, "viral_podcast",
     "She arrived on Saturday the 4th, the same day her car was found, with hardly any luggage.",
     photo="img/wm-oldswan.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Arrived: *the same day*", text_position="upper-side",
     source="New York Times, 15 Dec 1926; BBC York (2009)")
beat(5, "viral_podcast",
     "And then, while the whole country hunts for her, she has a rather nice time. Shopping. The library. Billiards. The thermal baths.",
     photo="img/wm-harrogate.jpg", visual_look="vibrant-hook", motion="pan-right", font_style="viral-sans",
     text="Shopping. Library. *Billiards.*", text_position="lower",
     cine_slam=[{"word": "Billiards.", "text": "BILLIARDS.", "size": 140, "hold": 0.5}], source=GDN)
beat(5, "kinetic_words",
     "In the evenings, she dances the Charleston. Not very well, according to people who were there.",
     text="The Charleston. / *Not very well.*", image="img/wm-oldswan.jpg", style="replace", source=GDN)
beat(5, "kinetic_words",
     "At dinner, she reportedly told a guest that her daughter had died. Her daughter was alive, at home.",
     text="'My daughter died.' / *She hadn't.*", image="img/wm-oldswan.jpg", style="replace",
     cine_transition="punch", source=GDN)
beat(5, "but_wait",
     "But wait. Remember those letters she left behind? There was one more.",
     sub="There was *one more letter*", at="wait", image="img/wm-typewriter.jpg", retention="callback")
beat(5, "viral_podcast",
     "She'd written to Archie's brother, Campbell. The letter said she was going to a spa in Yorkshire.",
     photo="img/wm-typewriter.jpg", visual_look="warm-essay", motion="pan-left", font_style="documentary-clean",
     text="'Going to a *Yorkshire spa*'", text_position="lower", source=f"{SPEC}; {WIKI}")
beat(5, "kinetic_words",
     "A Yorkshire spa. Which is exactly where she was.",
     text="Exactly where *she was*.", image="img/wm-harrogate.jpg", size=140, cine_transition="cut",
     retention="twist", source=SPEC)
beat(5, "annotate_text",
     "And here's the clue I promised you. Saturday, December 11th, the personal column of The Times. Friends and relatives of Teresa Neele, late of South Africa, please communicate. Write Box R 702.",
     eyebrow="THE TIMES · PERSONAL COLUMN · 11 DEC 1926", paper="light",
     text="FRIENDS and RELATIVES of TERESA NEELE, late of South Africa, please communicate. Write Box R 702.",
     marks=[{"phrase": "TERESA NEELE", "kind": "circle", "at": "Neele,"},
            {"phrase": "late of South Africa", "kind": "underline", "at": "South"}],
     retention="payoff", source=f"{TIMES}; {SPEC}; {GDN}")
beat(5, "kinetic_words",
     "Most accounts say she placed it herself. Under the fake name. While the whole country searched for the real one.",
     text="Placed by *herself*? / (most accounts say so)", image="img/wm-christies-1922.jpg", style="replace",
     retention="honesty", source=f"{GDN}; NY Review of Books (2022)")
beat(5, "question_hook",
     "So why did nobody spot it? Well, eventually, somebody did.",
     question="Who finally *spotted her*?", cta="Next ↓", guess_seconds=0,
     image="img/wm-oldswan.jpg", retention="open-loop")

# =============================================================== 6 · FOUND =====================================
beat(6, "chapter_title",
     "Sunday, December 12th. Two men, by most accounts musicians from the hotel band, tell police they think Mrs Neele is the missing novelist.",
     number=6, total=8, title="*Found*", kicker="HARROGATE · 12 TO 14 DECEMBER 1926", image="img/wm-oldswan.jpg",
     source=f"{SMI}; {SWAN}; BBC York (2009)")
beat(6, "viral_podcast",
     "Tuesday, December 14th. Archie arrives at the hotel and waits in the lounge, where he can watch without being seen.",
     photo="img/wm-oldswan.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="14 December: *Archie waits*", text_position="upper-side", source=SMI)
beat(6, "quote_cinematic",
     "When they meet, the hotel manager says she seemed to regard him as an acquaintance whose identity she could not quite fix.",
     quote="An acquaintance whose identity she *could not quite fix*.", author="The hotel manager",
     role="as reported, December 1926", year="1926", image="img/wm-oldswan.jpg", source=SMI)
beat(6, "kinetic_words",
     "Archie tells a reporter: she has suffered from the most complete loss of memory, and I do not think she knows who she is.",
     text="'I do not think / she *knows who she is*.'", image="img/wm-hydro-1926.jpg", style="replace", source=SMI)
beat(6, "timeline_track",
     "Vanished on the third. Car found on the fourth, the day she checked in. The advert on the eleventh. Found on the fourteenth.",
     eyebrow="DECEMBER 1926", title="*Eleven* days", current=1,
     events=[{"date": "3rd", "title": "Vanishes", "text": "Sunningdale", "at": "third."},
             {"date": "4th", "title": "Car found", "text": "checks in at Harrogate", "at": "fourth,"},
             {"date": "11th", "title": "The advert", "text": "The Times", "at": "eleventh."},
             {"date": "14th", "title": "Found", "text": "Swan Hydro", "at": "fourteenth."}],
     source=f"{NA}; {SMI}; {SPEC}")
beat(6, "kinetic_words",
     "Then the mood turns. A member of Parliament calls it a cruel hoax and demands to know what the search cost.",
     text="'A *cruel hoax*'", image="img/wm-hydro-1926.jpg", size=150, cine_transition="punch", source=f"{SMI}; {NA}")
beat(6, "kinetic_words",
     "Which is exactly why that police chief wrote his letter. Twenty-five pounds, remember?",
     text="The answer: / *≈ £25*", image="img/wm-newlands.jpg", style="replace", retention="callback", source=NA)
beat(6, "question_hook",
     "So what really happened in those eleven days? Here are the theories, from the most cynical to the most human.",
     question="What *really* happened?", options=["A stunt", "Revenge", "Memory loss"], guess_seconds=3,
     image="img/wm-agatha.jpg", retention="re-hook")

# =============================================================== 7 · WHAT REALLY HAPPENED? =====================
beat(7, "chapter_title",
     "Theory one: a publicity stunt. A lot of people believed it at the time.",
     number=7, total=8, title="What *really* happened?", kicker="FOUR THEORIES", image="img/wm-agatha.jpg",
     source=WIKI)
beat(7, "kinetic_words",
     "The problem? Afterwards, she guarded her privacy for the rest of her life, and rarely gave interviews.",
     text="A stunt? / She guarded her *privacy*.", image="img/wm-agatha.jpg", style="replace", source=SMI)
beat(7, "name_tag",
     "Theory two: revenge. The writer Jared Cade argues she staged it to hurt Archie, and it spun out of control.",
     name="Jared Cade", role="Author, Agatha Christie and the Eleven Missing Days", badge="THEORY 2",
     image="img/wm-christies-1922.jpg", at="Cade", source=SMI)
beat(7, "kinetic_words",
     "And look at it like one of her readers would. His lover's name. A letter pointing to Yorkshire. An advert in The Times.",
     text="Name. Letter. Advert. / *Clues?*", image="img/wm-christies-1922.jpg", style="replace",
     cine_transition="punch", retention="callback")
beat(7, "name_tag",
     "Theory three: real memory loss. Her authorised biographer, Janet Morgan, accepts that possibility.",
     name="Janet Morgan", role="Authorised biographer", badge="THEORY 3",
     image="img/wm-agatha.jpg", at="Morgan", source=SMI)
beat(7, "kinetic_words",
     "After she was found, two doctors diagnosed an unquestionably genuine loss of memory.",
     text="Two doctors: / *genuine memory loss*", image="img/wm-agatha.jpg", style="replace", source=SMI)
beat(7, "quote_cinematic",
     "In 1928, Christie told the Daily Mail: I left home that night in a state of high nervous strain, with the intention of doing something desperate.",
     quote="I left home that night … with the intention of *doing something desperate*.", author="Agatha Christie",
     role="Daily Mail interview", year="1928", image="img/wm-agatha.jpg", source=SMI)
beat(7, "kinetic_words",
     "She said the car struck something, she hit her head on the steering wheel, and lost her memory.",
     text="A crash. A blow. / *Memory gone.*", image="img/wm-cowley.jpg", style="replace", source=SMI)
beat(7, "define_term",
     "Today, doctors recognise something called dissociative amnesia. Losing important memories about your own life, usually around something traumatic or stressful.",
     term="dissociative amnesia", phonetic="/dɪˈsəʊʃiətɪv æmˈniːziə/", pos="noun",
     definition="losing *important personal memories*, usually around trauma or stress",
     example="Recognised by psychiatry today; rare", eyebrow="THE KEY WORD",
     highlight_at="dissociative", image="img/wm-agatha.jpg", source=SMI)
beat(7, "viral_podcast",
     "Cambridge memory researcher Michael Anderson says it's real, but rare. So rare that most of us have never met anyone it's happened to.",
     photo="img/wm-agatha.jpg", visual_look="warm-essay", motion="zoom-out", font_style="editorial-essay",
     text="Real. *But rare.*", text_position="lower", retention="honesty", source=SMI)
beat(7, "name_tag",
     "Theory four sits in between. Biographer Laura Thompson thinks it was a breakdown. Aware of what she was doing, but not in emotional control.",
     name="Laura Thompson", role="Biographer, Eleven Days", badge="THEORY 4",
     image="img/wm-agatha.jpg", at="Thompson", source=WIKI)
beat(7, "bad_vs_good",
     "What the papers saw in 1926: a stunt. What many people see a century later: a woman in crisis, in the worst year of her life.",
     bad="A *publicity stunt*", good="A woman *in crisis*",
     bad_label="1926", good_label="2026", bad_at="stunt.", good_at="crisis,",
     title="Then vs now", retention="re-hook", source=f"{BBC}; {SMI}")
beat(7, "question_hook",
     "So which theory is true? Honestly, nobody knows for sure. And Agatha made sure of that.",
     question="Which theory is *true*?", cta="She made sure we'd never know ↓", guess_seconds=0,
     image="img/wm-typewriter.jpg", retention="open-loop", cine_tease="made sure of that")

# =============================================================== 8 · THE ANSWER SHE GAVE =======================
beat(8, "chapter_title",
     "In her autobiography, she never mentions the disappearance. Not one word.",
     number=8, total=8, title="The answer she *gave*", kicker="1928 TO 1976", image="img/wm-typewriter.jpg",
     source=f"{BBC}; {HUK}")
beat(8, "viral_podcast",
     "She divorced Archie in 1928. In 1930, she married the archaeologist Max Mallowan. That marriage lasted for the rest of her life.",
     photo="img/wm-mallowan.jpg", visual_look="warm-essay", motion="pan-right", font_style="documentary-clean",
     text="1930: *Max Mallowan*", text_position="lower", source=f"{BBC}; {WIKI}")
beat(8, "kinetic_words",
     "But in 1934, under a pen name, Mary Westmacott, she published a novel about a breakdown. A mother's death. A broken marriage. A sudden flight.",
     text="Pen name: *Mary Westmacott* / Unfinished Portrait (1934)", image="img/wm-typewriter.jpg", style="replace",
     source=SMI)
beat(8, "kinetic_words",
     "Maybe that novel is the closest she ever came to an answer.",
     text="The closest thing / *to an answer*", image="img/wm-typewriter.jpg", size=130, cine_transition="cut",
     retention="callback")
beat(8, "stat_counter",
     "As for her career? Guinness World Records lists her as the best-selling fiction writer of all time, with an estimated two billion copies sold.",
     value="2", suffix="B", label="copies sold (Guinness estimate): best-selling fiction writer ever", eyebrow="THE QUEEN OF CRIME",
     count_at="two", color="accent", image="img/wm-agatha.jpg", source=GWR)
beat(8, "chapter_overview",
     "The worst year, the night, the hunt, the hotel, the theories. And the clue: an advert in The Times, looking for anyone who knew Teresa Neele.",
     mode="complete", title="Case *closed*?", eyebrow="100 YEARS LATER",
     reveal_words=["year", "night", "hunt", "hotel", "theories"], retention="callback")
beat(8, "viral_podcast",
     "A hundred years on, Harrogate has an exhibition about those eleven days, and a film about them is on the way.",
     photo="img/wm-harrogate.jpg", visual_look="vibrant-hook", motion="zoom-out", font_style="viral-sans",
     text="2026: *still unsolved*", text_position="lower",
     source="Harrogate Advertiser (30 Oct 2026); The Guardian (28 Nov 2026)")
beat(8, "question_hook",
     "So, your verdict. Memory loss, revenge, or something else? Tell me in the comments.",
     question="Your *verdict*?", options=["Memory loss", "Revenge", "Something else"], cta="Tell me in the comments",
     guess_seconds=0, image="img/wm-oldswan.jpg", retention="comment-question")
beat(8, "end_screen",
     "Next time: another true story that's stranger than fiction. Subscribe so you don't miss it.",
     question="Next: *stranger than fiction*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "Alcohol Was Banned. Here's Why It Backfired.", "image": "img/wm-hydro-1926.jpg"},
             {"title": "The 4,000-Year-Old Promise You'll Break in January", "image": "img/wm-typewriter.jpg"}],
     image="img/wm-newlands.jpg", retention="tease")
