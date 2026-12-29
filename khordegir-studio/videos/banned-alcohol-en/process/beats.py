# -*- coding: utf-8 -*-
"""Alcohol Was Banned (English channel, Banned & Backfired ep. 3) — SOURCE OF THE NARRATION.

Native English script. Facts: only A1–A15 of ../gemini/verified-facts.md (see ../FACT-AUDIT.md).
Narration: Gemini call 01 (beat draft + hooks) → fact-checked v1 by hand → Gemini call 02 (critique) → fixes
(see ../gemini/applied.md).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · THE POISON", "short": "Cold open", "image": "img/wm-sewer-pour.jpg"},
    {"title": "THE DAY AMERICA WENT DRY", "short": "17 Jan 1920", "image": "img/wm-nyt-1919.jpg"},
    {"title": "THE LOOPHOLES", "short": "Loopholes", "image": "img/wm-sunday-dry-1918.jpg"},
    {"title": "THE DOCTOR WILL SEE YOU NOW", "short": "The doctors", "image": "img/wm-prescription-1924.jpg"},
    {"title": "THE POISON", "short": "The poison", "image": "img/wm-norris.jpg"},
    {"title": "THE SPEAKEASY CITY", "short": "Speakeasies", "image": "img/wm-speakeasy-dubois.jpg"},
    {"title": "THE PART NOBODY TELLS YOU", "short": "The honest part", "image": "img/wm-drunkards-progress.jpg"},
    {"title": "REPEAL", "short": "Repeal 1933", "image": "img/wm-nyt-1933.jpg"},
    {"title": "WHY BANS GO UNDERGROUND", "short": "Your brain", "image": "img/wm-vinyl-records.jpg"},
    {"title": "BANNED & BACKFIRED", "short": "The pattern", "image": "img/wm-21st-amendment.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


WP = "Wikipedia, 'Prohibition in the United States' (opened 2026-12-14) and its cited sources"
NORRIS = "Charles Norris, NYC chief medical examiner, quoted in Wikipedia 'Prohibition in the United States' (ref. 105)"
BREHM = "Brehm, Stires, Sensenig & Shaban (1966); APA Dictionary: reactance theory"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "America, the nineteen twenties. The federal government wants people to stop drinking. So it makes the alcohol more poisonous.",
     photo="img/wm-sewer-pour.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="The government's plan: *more poison*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.8}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "poisonous", "text": "POISON.", "size": 160, "color": "danger", "hold": 0.6}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}, {"type": "vine-boom", "word": "poisonous"}],
     source=WP)
beat(1, "stat_counter",
     "By one estimate, at least ten thousand people died from drinking poisoned industrial alcohol before the ban ended.",
     value="10,000", prefix="≥", label="estimated deaths from denatured (poisoned) alcohol, 1920–1933", eyebrow="AN ESTIMATE",
     count_at="thousand", color="danger", image="img/wm-moonshine-wreck.jpg", retention="hook-evidence", source=WP)
beat(1, "annotate_text",
     "New York's medical examiner said the government must be charged with the moral responsibility for those deaths.",
     eyebrow="DR CHARLES NORRIS · NEW YORK CITY", paper="light",
     text="the United States government must be charged with the moral responsibility for the deaths that poisoned liquor causes",
     marks=[{"phrase": "moral responsibility", "kind": "highlight", "at": "moral"},
            {"phrase": "poisoned liquor", "kind": "underline", "at": "deaths"}],
     source=NORRIS)
beat(1, "kinetic_words",
     "And here's the strangest part. Drinking alcohol was never a federal crime. (pause)",
     text="Drinking alcohol: / *never a federal crime*", image="img/wm-sewer-pour.jpg", style="replace",
     cine_transition="flash", retention="silence", sfx=[{"type": "vinyl-stop", "word": "crime"}], source=WP)
beat(1, "question_hook",
     "So who actually won? One profession made a fortune out of this ban, completely legally. Stay for that one.",
     question="Which profession made *a fortune*, legally?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-prescription-1924.jpg", retention="payoff-promise", cine_tease="a fortune")
beat(1, "chapter_overview",
     "This is Banned and Backfired, episode three. The route: the dry day, the loopholes, the doctors, the poison, the speakeasies, and your own brain.",
     mode="overview", title="The *route*", eyebrow="BANNED & BACKFIRED · EP. 3",
     reveal_words=["dry", "loopholes", "doctors", "poison", "speakeasies", "brain"])

# =============================================================== 2 · THE DRY DAY ===============================
beat(2, "chapter_title",
     "Let's start with the day the taps were supposed to run dry. January 17th, 1920.",
     number=2, total=10, title="The day America *went dry*", kicker="USA · 17 JANUARY 1920",
     subtitle="New York Times front page, 17 Jan 1919", image="img/wm-nyt-1919.jpg", source=WP)
beat(2, "timeline_track",
     "A year earlier, on January 16th, 1919, a thirty-sixth state approved the Eighteenth Amendment. By its own terms, the ban began one year later.",
     eyebrow="THE COUNTDOWN", title="Amendment to *ban*", current=2,
     events=[{"date": "18 Dec 1917", "title": "Proposed", "text": "by the Senate", "at": "earlier"},
             {"date": "16 Jan 1919", "title": "Ratified", "text": "36th state approves", "at": "thirty-sixth"},
             {"date": "17 Jan 1920", "title": "Dry", "text": "the ban begins", "at": "later"}],
     source=WP)
beat(2, "stat_counter",
     "In the end, forty-six of the forty-eight states ratified it. This wasn't a fringe idea. It was a landslide.",
     value="46", label="of 48 states ratified the Eighteenth Amendment", eyebrow="A LANDSLIDE",
     count_at="forty-six", color="accent", image="img/wm-asl-whitehouse-1924.jpg", source=WP)
beat(2, "viral_podcast",
     "Campaigners had fought for this for decades. To them, alcohol meant drunkenness, violence at home, and corrupt saloon politics.",
     photo="img/wm-drunkards-progress.jpg", visual_look="warm-essay", motion="pan-right", font_style="editorial-essay",
     text="The cause: *heal a sick society*", text_position="lower", source=WP)
beat(2, "name_tag",
     "The rules came in the Volstead Act. President Woodrow Wilson vetoed it. Congress passed it anyway, on October 28th, 1919.",
     name="The Volstead Act", role="National Prohibition Act · passed over Wilson's veto", badge="28 Oct 1919",
     image="img/wm-nyt-1919.jpg", at="Volstead", source=WP)
beat(2, "kinetic_words",
     "One problem, though. The federal government lacked the resources to enforce it.",
     text="The law: *huge* / The enforcement: *tiny*", image="img/wm-liquor-raid-1922.jpg", style="replace",
     cine_transition="punch", retention="open-loop", source=WP)
beat(2, "but_wait",
     "And the law itself had holes. Big ones. Some of them were written in on purpose.",
     sub="The law had *holes*", at="holes", image="img/wm-sunday-dry-1918.jpg", retention="open-loop")

# =============================================================== 3 · THE LOOPHOLES ==============================
beat(3, "chapter_title",
     "Hole number one is the one almost nobody remembers.",
     number=3, total=10, title="The *loopholes*", kicker="1920 TO 1933", image="img/wm-sunday-dry-1918.jpg")
beat(3, "annotate_text",
     "The amendment banned making, selling and transporting alcohol. Look at what's missing from that list.",
     eyebrow="WHAT WAS BANNED", paper="light",
     text="the manufacture, sale, or transportation of intoxicating liquors… is hereby prohibited",
     marks=[{"phrase": "manufacture, sale, or transportation", "kind": "underline", "at": "making"},
            {"phrase": "intoxicating liquors", "kind": "circle", "at": "missing"}],
     source="18th Amendment text, via " + WP)
beat(3, "kinetic_words",
     "Drinking. Owning. Under federal law, neither was a crime. Some states were stricter, but nationally, your private bottle was fine.",
     text="~Drinking~ ~Owning~ / *not federal crimes*", image="img/wm-sunday-dry-1918.jpg", style="replace", source=WP)
beat(3, "viral_podcast",
     "So in late 1919, before the deadline, a lot of people did the obvious thing. They stockpiled.",
     photo="img/wm-rumrunner-cargo.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="viral-sans",
     text="Late 1919: *stock up*", text_position="lower",
     cine_slam=[{"word": "stockpiled", "text": "STOCKPILED.", "size": 130, "hold": 0.5}], source=WP)
beat(3, "kinetic_words",
     "Hole number two: religion. Wine for religious use was still allowed.",
     text="Religious wine: / *allowed*", image="img/wm-womans-holy-war.jpg", style="replace", source=WP)
beat(3, "stat_counter",
     "Hole number three was at home. Section twenty-nine of the Volstead Act let a household make up to two hundred gallons of wine and cider a year.",
     value="200", label="gallons of home-made wine and cider a year (Volstead Act, Section 29)", eyebrow="HOLE #3",
     count_at="hundred", color="accent", image="img/wm-detroit-brewery.jpg", source=WP)
beat(3, "kinetic_words",
     "Wine and cider, from fruit. Not beer. Beer was still out.",
     text="Wine ✓ Cider ✓ / Beer *✗*", image="img/wm-detroit-brewery.jpg", style="replace", source=WP)
beat(3, "true_false",
     "Quick one. True or false? During Prohibition, grape juice was banned too, because it could turn into wine. Three, two, one...",
     statement="Grape juice was *banned* too", verdict="false", verdict_at="one",
     guess_seconds=3, explanation="Not restricted. Output *quadrupled*.", image="img/wm-sunday-dry-1918.jpg",
     retention="re-hook", source=WP)
beat(3, "viral_podcast",
     "False. Grape juice wasn't restricted. Leave it for sixty days and it could ferment into wine, around twelve percent alcohol.",
     photo="img/wm-detroit-brewery.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="60 days → *≈12% wine*", text_position="lower", source=WP)
beat(3, "stat_counter",
     "And during Prohibition, America's grape juice output quadrupled. Funny, that.",
     value="4", suffix="×", label="grape juice output during Prohibition", eyebrow="FUNNY, THAT",
     count_at="quadrupled", color="accent", image="img/wm-sunday-dry-1918.jpg", source=WP)
beat(3, "question_hook",
     "But the biggest loophole of all came with a signature and a stamp. Remember that profession I promised you?",
     question="Who signed the *biggest loophole*?", cta="Next chapter ↓", guess_seconds=0,
     image="img/wm-prescription-1924.jpg", retention="callback")

# =============================================================== 4 · THE DOCTORS ================================
beat(4, "chapter_title",
     "Doctors. Because alcohol was still allowed as medicine.",
     number=4, total=10, title="The doctor will *see you now*", kicker="1921 TO 1930",
     subtitle="A whiskey prescription, 1924", image="img/wm-prescription-1924.jpg", source=WP)
beat(4, "viral_podcast",
     "Back then, physicians widely prescribed alcohol as a treatment. So the ban split the medical world down the middle.",
     photo="img/wm-prescriptions-1922.jpg", visual_look="warm-essay", motion="zoom-in", font_style="documentary-clean",
     text="Alcohol as *medicine*", text_position="lower", source=WP)
beat(4, "kinetic_words",
     "In 1921, Congress actually held hearings on the medicinal value of beer.",
     text="1921: hearings on / *medicinal beer*", image="img/wm-asl-whitehouse-1924.jpg", style="replace",
     cine_transition="punch", source=WP)
beat(4, "viral_podcast",
     "And doctors across the country lobbied to repeal the ban as it applied to medicinal liquor.",
     photo="img/wm-prescription-1924.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Doctors *lobby back*", text_position="upper-side", source=WP)
beat(4, "stat_counter",
     "Here's the payoff. From 1921 to 1930, doctors earned about forty million dollars from whiskey prescriptions.",
     value="40", prefix="$", suffix="M", label="doctors' earnings from whiskey prescriptions, 1921–1930", eyebrow="THE FORTUNE",
     count_at="forty", color="accent", image="img/wm-prescription-1924.jpg", retention="payoff",
     sfx=[{"type": "sparkle-magic", "word": "million"}], source=WP)
beat(4, "kinetic_words",
     "Forty million dollars. Not forty million prescriptions. Forty million dollars, in fees.",
     text="*$40 million* in fees / ~prescriptions~", image="img/wm-prescriptions-1922.jpg", style="replace",
     retention="honesty", source="Trend report §5 (Gemini's '40 million prescriptions' rejected)")
beat(4, "kinetic_words",
     "The drinker got a bottle. The doctor got a fee. And the law said: this is fine.",
     text="Bottle → drinker / *Fee → doctor*", image="img/wm-prescription-1924.jpg", style="replace",
     cine_transition="ink")
beat(4, "viral_podcast",
     "If you're enjoying Banned and Backfired, this is a great moment to subscribe. Because the next chapter is the dark one.",
     photo="img/wm-norris.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Next: *the dark chapter*", text_position="lower", retention="open-loop",
     cine_subscribe={"word": "subscribe", "text": "SUBSCRIBE"})

# =============================================================== 5 · THE POISON ================================
beat(5, "chapter_title",
     "If you couldn't get a prescription, there was another source. Industrial alcohol.",
     number=5, total=10, title="The *poison*", kicker="THE TREASURY VS THE BOOTLEGGERS", image="img/wm-norris.jpg")
beat(5, "define_term",
     "Industrial alcohol, the kind used in factories, had to be denatured. That means adding chemicals to make it unpleasant, or poisonous, to drink.",
     term="denatured alcohol", phonetic="/diːˈneɪtʃəd/", pos="noun",
     definition="alcohol with additives that make it *unpalatable or poisonous*", example="required for industrial alcohol",
     eyebrow="THE KEY WORD", highlight_at="denatured", image="img/wm-detroit-brewery.jpg", source=WP)
beat(5, "viral_podcast",
     "Bootleggers had an answer. They hired chemists to take the additives back out.",
     photo="img/wm-detroit-brewery.jpg", visual_look="noir-doc", motion="pan-right", font_style="documentary-clean",
     text="Bootleggers hire *chemists*", text_position="upper-side", source=WP)
beat(5, "kinetic_words",
     "And the government's answer to that? Make it deadlier.",
     text="The answer: / *make it deadlier*", image="img/wm-sewer-pour.jpg", style="replace", size=130,
     cine_transition="cut", retention="re-hook", source=WP)
beat(5, "annotate_text",
     "The Treasury Department required manufacturers to add more deadly poisons, including a mix of methanol, pyridine and benzene.",
     eyebrow="THE TREASURY'S RULE", paper="light",
     text="the Treasury Department required manufacturers to add more deadly poisons… methanol, pyridine base, and benzene",
     marks=[{"phrase": "more deadly poisons", "kind": "highlight", "at": "deadly"},
            {"phrase": "methanol", "kind": "circle", "at": "methanol"}],
     source=WP)
beat(5, "viral_podcast",
     "Think about who drank that. Not the rich man with a doctor. The people who couldn't afford anything better.",
     photo="img/wm-moonshine-wreck.jpg", visual_look="noir-doc", motion="zoom-out", font_style="editorial-essay",
     text="Who drank it?", text_position="lower", retention="you-moment")
beat(5, "kinetic_words",
     "And remember, drinking it wasn't a federal crime. The bottle didn't care.",
     text="Not a crime to drink. / *Poisoned anyway.*", image="img/wm-moonshine-wreck.jpg", style="replace",
     retention="callback", source=WP)
beat(5, "name_tag",
     "Dr Charles Norris, New York City's first chief medical examiner, saw the bodies. And he said it out loud.",
     name="Dr Charles Norris", role="New York City's first chief medical examiner", badge="1920",
     image="img/wm-norris.jpg", at="Norris", source="Library of Congress photo caption; " + NORRIS)
beat(5, "quote_cinematic",
     "The government knows it is not stopping drinking by putting poison in alcohol. Yet it continues its poisoning processes.",
     quote="The government knows it is *not stopping drinking* by putting poison in alcohol… yet it continues its poisoning processes.",
     author="Dr Charles Norris", role="NYC chief medical examiner", year="1920s", image="img/wm-norris.jpg", source=NORRIS)
beat(5, "kinetic_words",
     "Morally responsible, he said, though it cannot be held legally responsible.",
     text="*Morally* responsible. / Not *legally*.", image="img/wm-norris.jpg", style="replace", source=NORRIS)
beat(5, "stat_counter",
     "And remember that number. An estimated ten thousand dead, at least. A law meant to protect people, quietly adding to the death toll.",
     value="10,000", prefix="≥", label="estimated deaths from denatured alcohol before repeal", eyebrow="THE COST",
     count_at="thousand", color="danger", image="img/wm-sewer-pour.jpg", retention="callback", source=WP)

beat(5, "question_hook",
     "And the poison didn't stop the demand. So where did all those drinkers go? Indoors, behind locked doors, in a city within a city.",
     question="Where did *the drinkers* go?", cta="Next ↓", guess_seconds=0,
     image="img/wm-speakeasy-dubois.jpg", retention="open-loop", source=NORRIS)
# =============================================================== 6 · THE SPEAKEASY CITY ========================
beat(6, "chapter_title",
     "Meanwhile, in the biggest city in America, the drinking hadn't stopped. It had just moved indoors.",
     number=6, total=10, title="The *speakeasy* city", kicker="NEW YORK · 1925",
     subtitle="'Speakeasy', Guy Pène du Bois, 1925", image="img/wm-speakeasy-dubois.jpg")
beat(6, "question_hook",
     "Guess. How many illegal bars, speakeasies, did New York City have by 1925?",
     question="Speakeasies in NYC by 1925?", options=["About 500", "About 5,000", "30,000+"], guess_seconds=3,
     image="img/wm-speakeasy-dubois.jpg", retention="you-moment")
beat(6, "stat_counter",
     "Anywhere from thirty thousand to a hundred thousand. Nobody knows the exact number. That range is the point.",
     value="30", suffix="K–100K", label="speakeasies in New York City alone by 1925 (estimates vary)", eyebrow="NEW YORK",
     count_at="thirty", color="accent", image="img/wm-speakeasy-dubois.jpg", retention="payoff", source=WP)
beat(6, "kinetic_words",
     "When a city can't even count its illegal bars, the ban isn't really running the city.",
     text="Can't count the bars? / *The ban isn't in charge*", image="img/wm-speakeasy-dubois.jpg", style="replace")
beat(6, "viral_podcast",
     "Supplying all those bars was big business. A black market grew up, with crime syndicates built to move the alcohol.",
     photo="img/wm-liquor-raid-1922.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="A *black market* is born", text_position="upper-side", source=WP)
beat(6, "map_pin",
     "In Cicero, Illinois, just outside Chicago, Al Capone could operate despite the police.",
     place="Cicero, Illinois", region="Chicago suburbs", lat=41.8456, lon=-87.7539, zoom=3.2,
     fact="Al Capone's base: *Cicero*", pin_at="Cicero", eyebrow="ILLINOIS", image="img/wm-moonshine-wreck.jpg",
     source=WP)
beat(6, "true_false",
     "True or false? Prohibition caused the highest murder rate in American history. Three, two, one...",
     statement="Prohibition *caused* a record murder rate", verdict="false", verdict_at="one",
     guess_seconds=3, explanation="The peak is real. The cause is *disputed*.", image="img/wm-liquor-raid-1922.jpg",
     retention="re-hook", source=WP)
beat(6, "viral_podcast",
     "Careful. The highest US homicide rate of the early twentieth century did come during Prohibition, and it fell right after. But that's a timing, not a proof.",
     photo="img/wm-liquor-raid-1922.jpg", visual_look="noir-doc", motion="zoom-in", font_style="documentary-clean",
     text="Timing ≠ *proof*", text_position="lower", retention="honesty", source=WP)
beat(6, "kinetic_words",
     "National crime statistics before 1930 are poor, and historians still argue about it.",
     text="Crime data before 1930: / *poor*", image="img/wm-liquor-raid-1922.jpg", style="replace", source=WP)
beat(6, "annotate_text",
     "What's not in dispute is the government's own verdict. In January 1931, the Wickersham Commission's report documented widespread evasion of the law.",
     eyebrow="THE WICKERSHAM REPORT · 7 JAN 1931", paper="light",
     text="Its final report… documented the widespread evasion of Prohibition.",
     marks=[{"phrase": "widespread evasion", "kind": "highlight", "at": "widespread"}],
     source=WP)

beat(6, "question_hook",
     "The law leaked everywhere, and the government's own commission said so. But if Prohibition was such a mess, why do the health records tell a different story?",
     question="Why do the *health records* disagree?", cta="The honest part ↓", guess_seconds=0,
     image="img/wm-drunkards-progress.jpg", retention="open-loop", source=WP)
# =============================================================== 7 · THE HONEST PART ===========================
beat(7, "chapter_title",
     "So Prohibition was a total failure, right? Not so fast. This is the part most videos skip.",
     number=7, total=10, title="The part *nobody tells you*", kicker="THE HONEST PART", image="img/wm-drunkards-progress.jpg",
     retention="re-hook")
beat(7, "bad_vs_good",
     "During Prohibition, rates of liver cirrhosis, alcoholic psychosis and infant mortality declined. Arrests for public drunkenness fell too.",
     bad="Cirrhosis · psychosis · infant deaths", good="All *declined*",
     bad_label="WHAT WENT DOWN", good_label="DURING PROHIBITION", bad_at="cirrhosis", good_at="declined",
     title="Some numbers *improved*", source=WP)
beat(7, "stat_counter",
     "One study found that alcohol consumption first fell to about thirty percent of its old level.",
     value="30", suffix="%", label="consumption at first, vs pre-Prohibition (one study)", eyebrow="AT FIRST",
     count_at="thirty", color="accent", image="img/wm-drunkards-progress.jpg", source=WP)
beat(7, "stat_counter",
     "But over the next several years, it climbed back to about sixty or seventy percent.",
     value="60", suffix="–70%", label="consumption a few years later (same study)", eyebrow="THEN",
     count_at="sixty", color="danger", image="img/wm-speakeasy-dubois.jpg", source=WP)
beat(7, "kinetic_words",
     "So it worked, at first. Then people found the holes.",
     text="It worked… / *then people found the holes*", image="img/wm-speakeasy-dubois.jpg", style="replace",
     retention="callback")
beat(7, "viral_podcast",
     "Whether it cut drinking in the long run is still disputed. Both things are true. It helped some people's health, and it fed a black market.",
     photo="img/wm-drunkards-progress.jpg", visual_look="warm-essay", motion="drift-up", font_style="editorial-essay",
     text="Both things are *true*", text_position="lower", retention="honesty", source=WP)

beat(7, "but_wait",
     "Better health numbers on one side. A booming black market on the other. It took an economic collapse to break the deadlock.",
     sub="It took *a collapse*", at="collapse", image="img/wm-nyt-1933.jpg", retention="open-loop", source=WP)
# =============================================================== 8 · REPEAL ====================================
beat(8, "chapter_title",
     "And then the money ran out. The Great Depression hit, and governments badly needed the taxes alcohol used to bring in.",
     number=8, total=10, title="*Repeal*", kicker="1929 TO 1933", image="img/wm-nyt-1933.jpg", source=WP)
beat(8, "kinetic_words",
     "Support for Prohibition had been falling for years, even among people who'd once backed it.",
     text="Support: / *falling for years*", image="img/wm-asl-whitehouse-1924.jpg", style="replace", source=WP)
beat(8, "timeline_track",
     "March 22nd, 1933: President Franklin Roosevelt signs the Cullen–Harrison Act, and beer at three point two percent is legal again. Then December 5th.",
     eyebrow="1933", title="The *way out*", current=2,
     events=[{"date": "7 Jan 1931", "title": "Wickersham", "text": "evasion documented", "at": "March"},
             {"date": "22 Mar 1933", "title": "Beer", "text": "3.2% legal again", "at": "beer"},
             {"date": "5 Dec 1933", "title": "Repeal", "text": "21st Amendment", "at": "December"}],
     source=WP)
beat(8, "annotate_text",
     "The Twenty-first Amendment is ratified. Its first line simply cancels the Eighteenth.",
     eyebrow="THE 21ST AMENDMENT · 5 DEC 1933", paper="light", image="img/wm-21st-amendment.jpg",
     text="The eighteenth article of amendment to the Constitution of the United States is hereby repealed.",
     marks=[{"phrase": "hereby repealed", "kind": "highlight", "at": "cancels"}],
     source="21st Amendment text (Wikimedia Commons scan); " + WP)
beat(8, "stat_counter",
     "It's still the only time in American history that an amendment was passed to repeal another one.",
     value="1", label="amendment ever passed to repeal another", eyebrow="ONLY ONCE",
     count_at="only", color="accent", image="img/wm-21st-amendment.jpg", retention="payoff",
     sfx=[{"type": "sparkle-magic", "word": "repeal"}], source=WP)
beat(8, "kinetic_words",
     "Thirteen years, and the country wrote the ban out of the Constitution. Some states, though, stayed dry for longer.",
     text="13 years. / *Written out*.", image="img/wm-nyt-1933.jpg", style="replace", source=WP)

beat(8, "question_hook",
     "So why did a ban that won a landslide in 1919 collapse within fourteen years? Part of the answer is inside your head.",
     question="Why did a *landslide* collapse?", cta="The psychology ↓", guess_seconds=0,
     image="img/wm-vinyl-records.jpg", retention="open-loop")
# =============================================================== 9 · PSYCHOLOGY ================================
beat(9, "chapter_title",
     "So why does banning a drink people love tend to send it underground, instead of making it disappear? Two reasons.",
     number=9, total=10, title="Why bans *go underground*", kicker="THE PSYCHOLOGY", image="img/wm-vinyl-records.jpg")
beat(9, "name_tag",
     "Reason one, you know from this series. Jack Brehm, 1966. Students rated music records.",
     name="Jack W. Brehm", role="Social psychologist · Duke University", badge="1966",
     image="img/wm-vinyl-records.jpg", at="Brehm", retention="callback", source=BREHM)
beat(9, "kinetic_words",
     "When the record they'd ranked third was suddenly unavailable, it got more attractive, not less.",
     text="Unavailable = / *more attractive*", image="img/wm-vinyl-records.jpg",
     cine_freeze={"word": "more", "text": "MORE.", "hold": 1.2}, source=BREHM)
beat(9, "define_term",
     "Brehm called it reactance. When a freedom is threatened, you feel a push to win it back.",
     term="reactance", phonetic="/riˈæktəns/", pos="psychology",
     definition="the urge to *win back a threatened freedom*", example="Brehm, A Theory of Psychological Reactance (1966)",
     eyebrow="THE KEY WORD", highlight_at="freedom", image="img/wm-keep-out.jpg", source=BREHM)
beat(9, "viral_podcast",
     "Now scale that up. Not one record. A drink millions of people already enjoyed, taken away by law.",
     photo="img/wm-speakeasy-dubois.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Not one record. *Millions of drinkers.*", text_position="lower")
beat(9, "kinetic_words",
     "Reason two is simpler. Demand doesn't vanish because a law says so. It looks for a supplier.",
     text="Demand doesn't vanish. / It finds *a supplier*.", image="img/wm-rumrunner-cargo.jpg", style="replace",
     cine_transition="punch", retention="payoff")
beat(9, "bad_vs_good",
     "What the law wanted: no drinking. What it often got: drinking in hidden rooms, from unregulated, sometimes poisoned, supplies.",
     bad="No drinking", good="Hidden rooms, *unregulated supply*",
     bad_label="WHAT THE LAW WANTED", good_label="WHAT IT OFTEN GOT", bad_at="wanted", good_at="got",
     title="The *underground* effect", source=WP)
beat(9, "question_hook",
     "Now, the you part. It's January. Maybe you're doing Dry January right now. So here's a question.",
     question="Doing *Dry January*?", options=["Yes", "Thinking about it", "No way"], guess_seconds=3,
     image="img/wm-keep-out.jpg", retention="you-moment")
beat(9, "versus_split",
     "Choosing to stop for a month, and being told you're not allowed. Same drink. Completely different feeling.",
     a_title="YOUR CHOICE", a_sub="a goal you set", b_title="A BAN", b_sub="a freedom taken",
     a_image="img/wm-keep-out.jpg", b_image="img/wm-sewer-pour.jpg", winner="a", winner_at="feeling",
     winner_label="LESS PUSHBACK", source=BREHM)
beat(9, "kinetic_words",
     "One feels like your own goal. The other feels like a freedom under attack. And reactance only fires for the second one.",
     text="Your goal / vs *a freedom under attack*", image="img/wm-keep-out.jpg", style="replace", source=BREHM)
beat(9, "question_hook",
     "So next time a rule bans something people love, ask: where will it go instead?",
     question="Where will it *go instead*?", cta="Ask it every time", guess_seconds=0,
     image="img/wm-liquor-raid-1922.jpg", retention="question")

# =============================================================== 10 · ENDING ===================================
beat(10, "chapter_overview",
     "The dry day, the loopholes, the doctors, the poison, the speakeasies, the repeal. Thirteen years, start to finish.",
     mode="complete", title="Journey *complete*", eyebrow="BANNED & BACKFIRED · EP. 3",
     reveal_words=["dry", "loopholes", "doctors", "poison", "speakeasies", "repeal"])
beat(10, "versus_split",
     "Christmas was banned, and it came back with a football. Coffee was banned, and it came back with Lloyd's of London. Alcohol was banned, and it came back with a new amendment.",
     a_title="EP. 2: COFFEE", a_sub="came back with Lloyd's", b_title="EP. 3: ALCOHOL", b_sub="came back with an amendment",
     a_image="img/wm-london-coffeehouse.jpg", b_image="img/wm-21st-amendment.jpg", winner="b", winner_at="amendment",
     winner_label="BACKFIRED", retention="callback")
beat(10, "question_hook",
     "Your turn. What's something people would never give up, even if it were banned tomorrow? Tell me in the comments.",
     question="What would people *never give up*?", cta="Tell me in the comments", guess_seconds=0,
     image="img/wm-speakeasy-dubois.jpg", retention="comment-question")
beat(10, "end_screen",
     "And next time, nothing gets banned. Someone invents the saddest day of the year, and it turns out to be a marketing stunt. Banned and Backfired, episode four.",
     question="Next: the *saddest day* was a marketing stunt", eyebrow="BANNED & BACKFIRED · EP. 4", subscribe="SUBSCRIBE",
     videos=[{"title": "Coffee Was Banned. Here's Why It Backfired", "image": "img/wm-london-coffeehouse.jpg"}],
     image="img/wm-nyt-1933.jpg", retention="tease")
