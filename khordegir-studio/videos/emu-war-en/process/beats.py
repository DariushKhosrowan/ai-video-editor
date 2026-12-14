# -*- coding: utf-8 -*-
"""The Emu War: How Australia's Army Lost to 20,000 Birds (English Convey) — SOURCE OF THE NARRATION.

Native English script. Facts: only the claims logged in ../FACT-AUDIT.md (every one opened and checked on 2026-12-14).
One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · CAMPION, 1932", "short": "Cold open", "image": "img/lewis-gun.jpg"},
    {"title": "THE SOLDIER SETTLERS", "short": "Why", "image": "img/fallow.jpg"},
    {"title": "THE ENEMY", "short": "20,000 emus", "image": "img/emu-run.jpg"},
    {"title": "THE FIRST BATTLE", "short": "Nov 2-8", "image": "img/gunners.jpg"},
    {"title": "PARLIAMENT LAUGHS", "short": "Medals", "image": "img/lyons.jpg"},
    {"title": "ROUND TWO", "short": "Nov 13 - Dec 10", "image": "img/soldiers.jpg"},
    {"title": "WHO REALLY WON?", "short": "The verdict", "image": "img/emus-drink.jpg"},
    {"title": "THE LEGEND", "short": "Today", "image": "img/emu-run2.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


WEW = "Wikipedia: Emu War (citing Johnson 2006, Journal of Australian Studies; Robin et al. 2009; Trove newspapers)"
ABC = "ABC Midwest & Wheatbelt (10 Dec 2022): Australia's Emu War spawns feature film, jokes and memes 90 years on"
AG = "Australian Geographic (18 Oct 2016): Looking back: Australia's Emu Wars"
DN = "Daily News, Perth (12 Oct 1932): War on Emus (Trove)"
CM = "Coolgardie Miner (23 Aug 1935): Another 'Emu War'? (Trove)"
RTR = "Reuters (17 Jul 2026): Trump could get a lesson on Iran from an unlikely source — emus"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "Western Australia, November 2nd, 1932. Three soldiers step off a train at a tiny wheat town called Campion.",
     photo="img/soldiers.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Campion · *Nov 2, 1932*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.45}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "1932.", "text": "1932.", "size": 150, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=f"{AG}; {ABC}")
beat(1, "kinetic_words",
     "They carry two machine guns and ten thousand rounds of ammunition.",
     text="2 guns · / *10,000 rounds*", image="img/lewis-gun.jpg", cine_transition="punch",
     retention="hook-evidence", source=f"{AG}; {WEW}")
beat(1, "viral_podcast",
     "Their enemy can't fly, doesn't know it's at war, and outnumbers them by about twenty thousand to three.",
     photo="img/emu-run.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="The enemy: *emus*", text_position="lower", retention="hook-evidence",
     sfx=[{"type": "vine-boom", "word": "three."}], source=f"{WEW}; {ABC}")
beat(1, "viral_podcast",
     "The newspapers call it the Emu War. And stay to the end, because the army's final numbers are a little too perfect. (pause)",
     photo="img/dead-emu.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Numbers *too perfect*", text_position="upper-side", retention="payoff-promise",
     cine_tease="too perfect", source=WEW)
beat(1, "question_hook",
     "So how does a modern army end up fighting birds, and did the birds really win?",
     question="Did the *emus* really win?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/emu-commander.jpg", retention="question")
beat(1, "chapter_overview",
     "Here's the route: the farmers, the enemy, two battles, a laughing parliament, and the verdict.",
     mode="overview", title="The *route*", eyebrow="ENGLISH CONVEY · HISTORY",
     reveal_words=["farmers,", "enemy,", "battles,", "parliament,", "verdict."])

# =============================================================== 2 · THE SOLDIER SETTLERS ======================
beat(2, "chapter_title",
     "To understand this war, start with the people who asked for it.",
     number=2, total=8, title="The soldier *settlers*", kicker="WHY IT STARTED", image="img/fallow.jpg",
     cine_subscribe={"word": "it.", "text": "SUBSCRIBE"})
beat(2, "viral_podcast",
     "After the First World War, Australia gave land to thousands of returning soldiers, so they could start new lives as farmers.",
     photo="img/fallow.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Land for *veterans*", text_position="upper-side", source=f"{WEW}; {ABC}")
beat(2, "viral_podcast",
     "Many ended up in Western Australia's Wheatbelt, often on dry, marginal land.",
     photo="img/fallow.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="The *Wheatbelt*", text_position="lower", source=WEW)
beat(2, "viral_podcast",
     "Then came the Great Depression. Wheat prices collapsed, so farmers were told to grow even more.",
     photo="img/fallow.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Prices *collapse*", text_position="upper-side", source=f"{WEW}; {ABC}")
beat(2, "kinetic_words",
     "The government promised subsidies to help. They never arrived.",
     text="Promised. / *Never paid.*", image="img/fallow.jpg", style="replace",
     sfx=[{"type": "vinyl-stop", "word": "arrived."}], source=WEW)
beat(2, "viral_podcast",
     "By October 1932, some farmers were threatening to refuse to deliver their wheat at all.",
     photo="img/fallow.jpg", visual_look="noir-doc", motion="pan-left", font_style="viral-sans",
     text="A *wheat strike*?", text_position="lower", source=WEW)
beat(2, "viral_podcast",
     "And Western Australia was angry with the rest of the country. A movement to leave the federation was growing.",
     photo="img/pearce.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Talk of *secession*", text_position="upper-side", source=f"{WEW}; {ABC}")
beat(2, "but_wait",
     "But the farmers' biggest problem wasn't money or politics. It was walking out of the desert, on two legs.",
     sub="Next: *the enemy*", at="legs.", image="img/emu-run2.jpg", retention="open-loop", source=WEW)

# =============================================================== 3 · THE ENEMY ===============================
beat(3, "chapter_title",
     "Meet the enemy.",
     number=3, total=8, title="The *enemy*", kicker="20,000 EMUS", image="img/emu-run.jpg")
beat(3, "viral_podcast",
     "After breeding, emus migrate from inland Australia towards the coast, looking for food and water.",
     photo="img/emu-run.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="The *migration*", text_position="upper-side", source=WEW)
beat(3, "viral_podcast",
     "In 1932, around twenty thousand of them found something new: cleared fields, fresh water for livestock, and wheat.",
     photo="img/emus-drink.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="*20,000* emus", text_position="lower", source=f"{WEW}; {ABC}")
beat(3, "annotate_text",
     "One local farmer's son later put it perfectly: when the emus found the wheat, they thought they were in heaven.",
     eyebrow="RALPH ENGLISH · FORMER CAMPION FARMER · ABC, 2022", paper="light",
     text="\"As soon as they came across some crop or some wheat, or something, they thought they were in heaven.\"",
     marks=[{"phrase": "they thought they were in heaven", "kind": "highlight", "at": "heaven."}],
     image="img/emus-drink.jpg", source=ABC)
beat(3, "viral_podcast",
     "And it wasn't only eating. The birds trampled and flattened crops, and smashed holes in fences.",
     photo="img/fallow.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Trampled *flat*", text_position="upper-side", source=f"{ABC}; {WEW}")
beat(3, "kinetic_words",
     "Those holes let in another pest that Australia already hated: rabbits.",
     text="Then came / *the rabbits*", image="img/fallow.jpg", style="replace",
     sfx=[{"type": "vine-boom", "word": "rabbits."}], source=WEW)
beat(3, "viral_podcast",
     "So the farmers sent a group of ex-soldiers to the Minister of Defence, Sir George Pearce.",
     photo="img/pearce.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="A request to *Defence*", text_position="lower", source=WEW)
beat(3, "name_tag",
     "Pearce ran Australia's armed forces. And these men knew exactly what they wanted from him.",
     name="Sir George Pearce", role="Minister for Defence · 1932", badge="THE MINISTER",
     image="img/pearce.jpg", at="Pearce", source=WEW)
beat(3, "kinetic_words",
     "They had seen what machine guns could do on the Western Front. They asked for machine guns.",
     text="They asked for / *machine guns*", image="img/lewis-gun.jpg", cine_transition="punch", source=WEW)
beat(3, "annotate_text",
     "On October 12th, a Perth newspaper reported the request, and used a word that would stick: war.",
     eyebrow="DAILY NEWS · PERTH · OCT 12, 1932", paper="light",
     text="\"The farmers of South Campion want Sir George Pearce to lend them a few of his Defence Department machine guns with which to make war on emus.\"",
     marks=[{"phrase": "machine guns", "kind": "underline", "at": "request,"},
            {"phrase": "make war on emus", "kind": "highlight", "at": "war."}],
     image="img/pearce.jpg", source=f"{DN}; {WEW}")
beat(3, "viral_podcast",
     "Pearce agreed, with conditions. Soldiers would fire the guns. The state would pay for transport.",
     photo="img/pearce.jpg", visual_look="noir-doc", motion="push-drift", font_style="viral-sans",
     text="Yes, *with conditions*", text_position="upper-side", source=WEW)
beat(3, "kinetic_words",
     "And the farmers would provide food, lodging, and pay for the bullets.",
     text="You pay for / *the bullets*", image="img/lewis-gun.jpg", style="replace", source=WEW)
beat(3, "true_false",
     "True or false: a film cameraman was sent along to record the campaign. Three, two, one... True.",
     statement="A *newsreel cameraman* joined the campaign", verdict="true", verdict_at="True.",
     guess_seconds=3, explanation="A *Fox Movietone* cinematographer was enlisted.", image="img/gunners.jpg",
     retention="payoff", source=WEW)
beat(3, "but_wait",
     "Some historians think the government wanted to be seen helping. So what did the cameras actually capture?",
     sub="Next: *the first battle*", at="capture?", image="img/gunners.jpg", retention="open-loop", source=WEW)

# =============================================================== 4 · THE FIRST BATTLE ========================
beat(4, "chapter_title",
     "November 2nd, 1932. The rain has stopped. The war begins.",
     number=4, total=8, title="The first *battle*", kicker="NOV 2-8, 1932", image="img/gunners.jpg", source=WEW)
beat(4, "name_tag",
     "In command: Major Meredith of the Royal Australian Artillery, with Sergeant McMurray and Gunner O'Halloran.",
     name="Maj. G. P. W. Meredith", role="Royal Australian Artillery", badge="THE COMMANDER",
     image="img/gunners.jpg", at="Meredith", source=WEW)
beat(4, "viral_podcast",
     "One newspaper even said they'd been told to bring back a hundred emu skins, to make feathers for soldiers' hats.",
     photo="img/soldiers.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="*100* emu skins", text_position="upper-side", source=WEW)
beat(4, "viral_podcast",
     "On day one, about fifty emus appear. But they're out of range.",
     photo="img/emus-drink.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Out of *range*", text_position="lower", source=f"{WEW}; {AG}")
beat(4, "viral_podcast",
     "The farmers try to herd them into an ambush. The birds split into small groups and run in different directions.",
     photo="img/emu-run2.jpg", visual_look="vibrant-hook", motion="pan-left", font_style="cinema-impact",
     text="They *split up*", text_position="upper-side", source=WEW)
beat(4, "annotate_text",
     "The next morning, a Perth paper summed up the opening day in one line.",
     eyebrow="DAILY NEWS · PERTH · NOV 3, 1932", paper="light",
     text="\"The emus are more than holding their own.\"",
     marks=[{"phrase": "more than holding their own", "kind": "highlight", "at": "line."}],
     image="img/soldiers.jpg", source=ABC)
beat(4, "viral_podcast",
     "November 4th. Meredith sets a trap near a dam. More than a thousand emus walk straight towards the guns.",
     photo="img/emus-drink.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="*1,000+* emus", text_position="upper-side", source=f"{WEW}; {ABC}")
beat(4, "viral_podcast",
     "This time the gunners wait until the birds are close. Then they open fire.",
     photo="img/lewis-gun.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="*Wait*... fire.", text_position="lower", source=WEW)
beat(4, "kinetic_words",
     "Twelve emus fall. And the gun jams.",
     text="12 emus. / *Gun jams.*", image="img/lewis-gun.jpg", cine_transition="punch",
     sfx=[{"type": "vinyl-stop", "word": "jams."}], source=f"{WEW}; {ABC}")
beat(4, "viral_podcast",
     "The rest of the flock scatters. No more birds are seen that day.",
     photo="img/emu-run.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Gone.", text_position="upper-side", source=WEW)
beat(4, "viral_podcast",
     "So Meredith tries mobile warfare. He mounts a gun on a truck and chases them.",
     photo="img/soldiers.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="cinema-impact",
     text="Gun on *a truck*", text_position="lower", source=f"{WEW}; {AG}")
beat(4, "kinetic_words",
     "The truck can't catch the birds, and the ride is so rough the gunner can't fire a single shot.",
     text="Not / *one shot*", image="img/emu-run2.jpg", style="replace",
     sfx=[{"type": "vine-boom", "word": "shot."}], source=WEW)
beat(4, "annotate_text",
     "Army observers noticed something unsettling: each group seemed to have a leader.",
     eyebrow="ARMY OBSERVERS · QUOTED IN THE SUNDAY HERALD, 1953", paper="light",
     text="\"Each pack seems to have its own leader now—a big black-plumed bird which stands fully six feet high and keeps watch.\"",
     marks=[{"phrase": "its own leader", "kind": "highlight", "at": "leader."},
            {"phrase": "keeps watch", "kind": "underline", "at": "leader."}],
     image="img/emu-commander.jpg", source=WEW)
beat(4, "stat_counter",
     "By November 8th, six days in, they had fired two thousand five hundred rounds.",
     value="2,500", label="rounds fired in the first six days", eyebrow="NOV 8, 1932",
     count_at="hundred", color="danger", image="img/lewis-gun.jpg", source=f"{WEW}; {ABC}; {AG}")
beat(4, "viral_podcast",
     "How many emus died? Nobody agrees. Estimates run from about fifty to five hundred.",
     photo="img/dead-emu.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="50? *500?*", text_position="upper-side", source=f"{WEW}; {AG}; {ABC}")
beat(4, "chapter_progress",
     "Meredith reported no casualties among his men. But that same day, the war reached parliament.",
     current=4, title="Next: Parliament", label="ENGLISH CONVEY", image="img/lyons.jpg",
     retention="open-loop", source=WEW)

# =============================================================== 5 · PARLIAMENT LAUGHS =======================
beat(5, "chapter_title",
     "Canberra. And the jokes have started.",
     number=5, total=8, title="Parliament *laughs*", kicker="NOV 1932", image="img/lyons.jpg")
beat(5, "viral_podcast",
     "On November 8th, the House of Representatives discussed the operation, after newspapers reported that only a few emus had died.",
     photo="img/lyons.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="In *the House*", text_position="upper-side", source=WEW)
beat(5, "name_tag",
     "During question time, Labor MP Rowley James mockingly asked Prime Minister Joseph Lyons whether a medal would be struck.",
     name="Joseph Lyons", role="Prime Minister of Australia", badge="QUESTION TIME",
     image="img/lyons.jpg", at="Lyons", source=WEW)
beat(5, "kinetic_words",
     "As Australian Geographic tells it, another MP had an answer: give the medals to the emus. They'd won every round.",
     text="Medals for / *the emus*", image="img/emu-commander.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "round."}], source=AG)
beat(5, "viral_podcast",
     "Senator James Dunn gave Pearce a new nickname: the Minister of the Emu War.",
     photo="img/pearce.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="cinema-impact",
     text="Minister of the *Emu War*", text_position="lower", source=f"{WEW}; {AG}")
beat(5, "viral_podcast",
     "The same day, Pearce pulled the soldiers and their guns out.",
     photo="img/soldiers.jpg", visual_look="noir-doc", motion="pan-left", font_style="viral-sans",
     text="*Withdrawn*", text_position="upper-side", source=WEW)
beat(5, "annotate_text",
     "Meredith, meanwhile, was oddly impressed by his enemy.",
     eyebrow="MAJOR MEREDITH · AFTER THE WITHDRAWAL", paper="light",
     text="\"If we had a military division with the bullet-carrying capacity of these birds it would face any army in the world.\"",
     marks=[{"phrase": "bullet-carrying capacity", "kind": "highlight", "at": "enemy."}],
     image="img/emu-commander.jpg", source=f"{WEW}; {AG}")
beat(5, "kinetic_words",
     "He said they could face machine guns with the invulnerability of tanks.",
     text="Like / *tanks*", image="img/emu-run.jpg", style="replace", source=f"{WEW}; {ABC}")
beat(5, "true_false",
     "True or false: two local farmers tried to pay their taxes with dead emus. Three, two, one... True.",
     statement="Two farmers tried to pay their *taxes* with emus", verdict="true", verdict_at="True.",
     guess_seconds=3, explanation="Found in local archives. *It didn't work.*", image="img/dead-emu.jpg",
     retention="payoff", source=ABC)
beat(5, "viral_podcast",
     "A Merredin librarian found that report in old newspapers. The tax office was not impressed.",
     photo="img/fallow.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Tax paid *in emus*?", text_position="lower", source=ABC)
beat(5, "but_wait",
     "But the emus kept coming, the weather got hotter, and the farmers wanted the army back.",
     sub="Next: *round two*", at="back.", image="img/soldiers.jpg", retention="open-loop", source=WEW)

# =============================================================== 6 · ROUND TWO ===============================
beat(6, "chapter_title",
     "Round two.",
     number=6, total=8, title="Round *two*", kicker="NOV 13 - DEC 10", image="img/soldiers.jpg")
beat(6, "viral_podcast",
     "Western Australia's premier, James Mitchell, backed the farmers. And a new army report said three hundred emus had died in round one.",
     photo="img/pearce.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="A new *report*", text_position="upper-side", source=WEW)
beat(6, "viral_podcast",
     "By November 12th, Pearce approved a second attempt, and defended it in the Senate as a serious threat to agriculture.",
     photo="img/pearce.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="*Approved* again", text_position="lower", source=WEW)
beat(6, "viral_podcast",
     "And who went back into the field? Major Meredith, because the state had no experienced machine gunners of its own.",
     photo="img/gunners.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Meredith, *again*", text_position="upper-side", source=WEW)
beat(6, "viral_podcast",
     "November 13th. The first two days go better: about forty emus.",
     photo="img/emus-drink.jpg", visual_look="noir-doc", motion="push-drift", font_style="viral-sans",
     text="*~40* emus", text_position="lower", source=WEW)
beat(6, "viral_podcast",
     "By early December, the soldiers are killing roughly a hundred birds a week.",
     photo="img/dead-emu.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="*~100* a week", text_position="upper-side", source=WEW)
beat(6, "viral_podcast",
     "On December 10th, 1932, Meredith is recalled for good. Now, the promise from the start: his final report.",
     photo="img/gunners.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="The *final report*", text_position="lower", retention="payoff", source=WEW)
beat(6, "stat_counter",
     "Confirmed kills: nine hundred and eighty-six.",
     value="986", label="confirmed emu kills (Meredith's report)", eyebrow="DEC 10, 1932",
     count_at="eighty-six.", color="danger", image="img/dead-emu.jpg", source=WEW)
beat(6, "stat_counter",
     "Rounds fired: nine thousand eight hundred and sixty.",
     value="9,860", label="rounds fired", eyebrow="THE SAME REPORT",
     count_at="sixty.", color="danger", image="img/lewis-gun.jpg", source=WEW)
beat(6, "kinetic_words",
     "That's exactly ten bullets per emu. Not roughly ten. Exactly.",
     text="Exactly / *10 per bird*", image="img/lewis-gun.jpg", cine_transition="punch",
     sfx=[{"type": "vinyl-stop", "word": "Exactly."}], source=WEW)
beat(6, "viral_podcast",
     "He also claimed exactly two thousand five hundred more had died later from their wounds.",
     photo="img/emu-commander.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Exactly *2,500* more", text_position="upper-side", source=WEW)
beat(6, "kinetic_words",
     "Historian Greg Beyer calls that figure highly disputed and likely very inflated.",
     text="Likely / *very inflated*", image="img/dead-emu.jpg", style="replace", retention="callback", source=WEW)
beat(6, "but_wait",
     "So the army went home with a suspiciously tidy number. But that still doesn't tell us who won.",
     sub="Next: *the verdict*", at="won.", image="img/emus-drink.jpg", retention="open-loop", source=WEW)

# =============================================================== 7 · WHO REALLY WON? =========================
beat(7, "chapter_title",
     "So, who really won the Emu War?",
     number=7, total=8, title="Who really *won*?", kicker="THE VERDICT", image="img/emus-drink.jpg")
beat(7, "viral_podcast",
     "The internet's answer is simple: the emus. And on the army's own goals, that's mostly fair.",
     photo="img/emu-run.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="The *emus*?", text_position="upper-side", source=WEW)
beat(7, "annotate_text",
     "Ornithologist Dominic Serventy wrote that the emu command had evidently ordered guerrilla tactics.",
     eyebrow="DOMINIC SERVENTY · ORNITHOLOGIST", paper="light",
     text="\"The Emu command had evidently ordered guerrilla tactics, and its unwieldy army soon split up into innumerable small units.\"",
     marks=[{"phrase": "guerrilla tactics", "kind": "highlight", "at": "tactics."}],
     image="img/emu-run2.jpg", source=WEW)
beat(7, "viral_podcast",
     "Small, alert groups made machine guns uneconomic. The overall emu population barely noticed.",
     photo="img/emus-drink.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="*Minimal* impact", text_position="lower", source=WEW)
beat(7, "viral_podcast",
     "But here's the twist. In 1935, a local paper, the Coolgardie Miner, saw it differently.",
     photo="img/fallow.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="*The twist*", text_position="upper-side", source=CM)
beat(7, "annotate_text",
     "It admitted the machine guns were criticised in many quarters, but said the method saved what remained of the wheat.",
     eyebrow="COOLGARDIE MINER · AUG 23, 1935", paper="light",
     text="\"Criticised in many quarters, the method proved effective and saved what remained of the wheat.\"",
     marks=[{"phrase": "saved what remained of the wheat", "kind": "highlight", "at": "wheat."}],
     image="img/fallow.jpg", source=f"{CM}; {WEW}")
beat(7, "kinetic_words",
     "So for some farmers, it wasn't a defeat at all. It was a partial rescue.",
     text="A partial / *rescue*", image="img/fallow.jpg", style="replace", source=CM)
beat(7, "viral_podcast",
     "Farmers asked for the army again in 1934, 1943 and 1948. Every time, the answer was no.",
     photo="img/soldiers.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Asked again. *No.*", text_position="lower", source=WEW)
beat(7, "viral_podcast",
     "In 1943, one request even asked to use bombs.",
     photo="img/emu-commander.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="cinema-impact",
     text="*Bombs*?!", text_position="upper-side", sfx=[{"type": "vine-boom", "word": "bombs."}], source=WEW)
beat(7, "viral_podcast",
     "What worked better was boring: bounties. In six months of 1934, farmers claimed fifty-seven thousand of them.",
     photo="img/dead-emu.jpg", visual_look="noir-doc", motion="pan-left", font_style="viral-sans",
     text="*57,034* bounties", text_position="lower", source=WEW)
beat(7, "viral_podcast",
     "Long barrier fences helped too, keeping emus, dingoes and rabbits away from the fields.",
     photo="img/fallow.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="*Fences*", text_position="upper-side", source=f"{WEW}; {ABC}")
beat(7, "stat_counter",
     "And in 1950, the army released half a million rounds of ammunition for farmers to shoot emus themselves.",
     value="500,000", label="rounds released to farmers, 1950", eyebrow="ROUND THREE?",
     count_at="million", color="danger", image="img/lewis-gun.jpg", source=WEW)
beat(7, "chapter_progress",
     "The soldiers went home in 1932. So how did this small, sad, funny story become a global legend?",
     current=7, title="Next: The legend", label="ENGLISH CONVEY", image="img/emu-run2.jpg",
     retention="open-loop", source=WEW)

# =============================================================== 8 · THE LEGEND ==============================
beat(8, "chapter_title",
     "For decades, the Emu War was a footnote. Then the internet found it.",
     number=8, total=8, title="The *legend*", kicker="2010s - TODAY", image="img/emu-run2.jpg", source=WEW)
beat(8, "viral_podcast",
     "In the 2010s it became a meme: the war that a modern army lost to birds.",
     photo="img/emu-commander.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="A global *meme*", text_position="upper-side", source=f"{WEW}; {ABC}")
beat(8, "viral_podcast",
     "Australian comedians made a film called The Emu War, with emu puppets. It premiered in 2023.",
     photo="img/emu-run.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Emu *puppets*", text_position="lower", source=WEW)
beat(8, "viral_podcast",
     "Another film, co-written with John Cleese, has been in the works since 2021. It still hasn't started filming.",
     photo="img/emu-run2.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Still *waiting*", text_position="upper-side", source=f"{WEW}; {ABC}")
beat(8, "kinetic_words",
     "In July 2026, a Reuters columnist even used the Emu War as a lesson for modern warfare.",
     text="A lesson / *in 2026*", image="img/soldiers.jpg", cine_transition="punch", source=f"{RTR}; {WEW}")
beat(8, "viral_podcast",
     "His point: a powerful force can still struggle against an enemy that is spread out, fast and determined.",
     photo="img/emu-run.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Spread out. *Fast.*", text_position="lower", retention="callback", source=f"{RTR}; {WEW}")
beat(8, "viral_podcast",
     "But behind the joke are real people: veterans on hard land, abandoned by promises, asking for help.",
     photo="img/fallow.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Real *people*", text_position="upper-side", source=f"{WEW}; {ABC}")
beat(8, "viral_podcast",
     "And real birds. Conservationists in Australia and Britain protested the killing even in 1932.",
     photo="img/emus-drink.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Real *birds*", text_position="lower", source=f"{WEW}; {ABC}")
beat(8, "kinetic_words",
     "Today, Australia's emu population is stable. The emus are still standing.",
     text="Still / *standing*", image="img/emu-run2.jpg", style="replace", source=AG)
beat(8, "chapter_overview",
     "So: the farmers, the enemy, two battles, a laughing parliament, and the verdict. That's the Emu War.",
     mode="complete", title="The *whole* story", eyebrow="ENGLISH CONVEY · HISTORY",
     reveal_words=["farmers,", "enemy,", "battles,", "parliament,", "verdict."])
beat(8, "question_hook",
     "Tell me in the comments: who really won the Emu War? The emus, the farmers, or nobody?",
     question="Who *really* won?", options=["The emus", "The farmers", "Nobody"],
     guess_seconds=0, image="img/emu-commander.jpg", retention="comment-question")
beat(8, "end_screen",
     "And for another moment when people fought something they couldn't control, watch the story of when coffee was banned.",
     question="Next: *when coffee was banned*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "Banned & Backfired: Coffee", "image": "img/emus-drink.jpg"}],
     image="img/emu-run.jpg", retention="tease")
