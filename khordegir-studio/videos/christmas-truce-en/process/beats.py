# -*- coding: utf-8 -*-
"""The Christmas Truce of 1914: what really happened (English channel, history/facts) — SOURCE OF THE NARRATION.

Facts: only those in ../FACT-AUDIT.md. Contested claims and legends are said as such.
One entry per beat: (act, template, say, fields). `gen_en.py` builds ../video.yaml, ../script.md and ../prompter/.
"""

CHAPTERS = [
    {"title": "COLD OPEN · THE TRUCE", "short": "Cold open", "image": "img/wm-truce.jpg"},
    {"title": "NOT OVER BY CHRISTMAS", "short": "The war", "image": "img/wm-ypres.jpg"},
    {"title": "CHRISTMAS EVE", "short": "The carols", "image": "img/wm-tree.jpg"},
    {"title": "CHRISTMAS DAY", "short": "No man's land", "image": "img/wm-bairns.jpg"},
    {"title": "WHERE PEACE NEVER CAME", "short": "The bullets", "image": "img/wm-cem.jpg"},
    {"title": "THE FOOTBALL QUESTION", "short": "The football", "image": "img/wm-fb.jpg"},
    {"title": "THE AFTERMATH", "short": "Aftermath", "image": "img/wm-smith.jpg"},
    {"title": "WHY WE STILL TELL IT", "short": "Why it matters", "image": "img/wm-mem.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


def vp(act, say, photo, text, look="warm-essay", motion="zoom-in", font="documentary-clean", pos="lower", **f):
    beat(act, "viral_podcast", say, photo=photo, visual_look=look, motion=motion, font_style=font,
         text=text, text_position=pos, **f)

IWM = "IWM: The Real Story Of The Christmas Truce Of 1914"
CWG = "CWGC: Peace in No Man's Land? The truth behind the Christmas Truce"
WCT = "Wikipedia: Christmas truce"
NAM = "National Army Museum: The Christmas Truce"
HEX = "HistoryExtra: Did the Christmas Truce football match happen?"
SJH = "Simon Jones: Understanding the 1914 Christmas Truce"
HWL = "henrywilliamson.co.uk: Henry Williamson and the Christmas Truce"


# ============================================================ 1 · COLD OPEN (hook <= 40 s) =============
vp(1, "Christmas Eve, 1914. Five months into a brand-new world war, enemy soldiers, in places, stopped shooting. You've heard they played football. That's where the story gets complicated.",
   "img/wm-truce.jpg", "They *stopped* shooting", look="vibrant-hook", motion="zoom-in", font="cinema-impact", pos="upper-side",
   cine_slam=[{"word": "complicated.", "text": "COMPLICATED", "size": 120, "color": "white", "hold": 0.5}],
   retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=f"{IWM}; {WCT}")
beat(1, "kinetic_words", "Some of it is documented. Some is legend. (pause)",
     text="Documented. / *Or legend?*", image="img/wm-ill.jpg", size=150, retention="silence",
     sfx=[{"type": "vinyl-stop", "word": "legend."}], source=f"{IWM}; {HEX}")
vp(1, "I'll show you what's true, where the peace never came, and what happened to the men who tried it.",
   "img/wm-trench.jpg", "What's *true*. What's *not.*", look="noir-doc", motion="push-drift", font="cinema-impact", source=f"{CWG}; {IWM}")
beat(1, "question_hook", "Stay, and you'll find out whether that football match really happened.",
     question="Did the match *happen?*", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-fb.jpg", retention="payoff-promise", cine_tease="football match")
beat(1, "chapter_overview", "The route: the war, the carols, the handshakes, the bullets, the football, and the aftermath.",
     mode="overview", title="The *route*", eyebrow="THE REAL STORY",
     reveal_words=["war", "carols", "handshakes", "bullets", "football", "aftermath"])

# ============================================================ 2 · THE WAR THAT WASN'T OVER ============
beat(2, "chapter_title", "First, the war itself. Because everyone had promised it would be over by Christmas.",
     number=2, total=8, title="Not over *by Christmas*", kicker="AUTUMN 1914",
     subtitle="Five months in", image="img/wm-ypres.jpg", source=f"{CWG}; {IWM}")
vp(2, "It was already five months old. The British alone took close to sixty thousand casualties at the First Battle of Ypres in October.",
   "img/wm-ypres.jpg", "*60,000* casualties, one battle", look="noir-doc", motion="pan-right", source=CWG)
beat(2, "stat_counter", "By the end of the year, British and Commonwealth forces had lost over forty-two thousand dead.",
     value="42", suffix="K+", label="British and Commonwealth dead by the end of 1914 (CWGC)", eyebrow="FIVE MONTHS OF WAR",
     count_at="forty-two", color="accent", image="img/wm-ypres.jpg", source=CWG)
vp(2, "Armies had dug in. Trench lines now ran from the North Sea to the Swiss border. And in places, the two sides were only a few dozen yards apart.",
   "img/wm-map.jpg", "North Sea *to Switzerland*", look="warm-essay", motion="zoom-out", source=f"{WCT}; {IWM}")
vp(2, "That meant they could shout across. Soldiers swapped insults, jokes, and news. Many Germans had lived in England and spoke English.",
   "img/wm-trench.jpg", "Close enough *to shout*", look="noir-doc", motion="pan-left", source=f"{WCT}; {IWM}")
beat(2, "quote_cinematic",
     "On the seventh of December, Pope Benedict the Fifteenth begged for a truce. He asked that the guns fall silent at least upon the night the angels sang.",
     quote="That the guns may fall silent *at least upon the night the angels sang.*", author="Pope Benedict XV",
     role="Appeal for a Christmas truce, 7 December 1914", year="1914", image="img/wm-pope.jpg", source=WCT)
beat(2, "true_false", "True or false? Both governments agreed. Three, two, one... False. Both sides refused.",
     statement="The governments *accepted* the Pope's plea", verdict="false", verdict_at="False.", guess_seconds=3,
     explanation="*Both sides refused.*", image="img/wm-pope.jpg", retention="re-hook", source=WCT)
vp(2, "Two days before the Pope's plea, General Smith-Dorrien's memo had banned friendly contact with the enemy. It called it absolutely prohibited.",
   "img/wm-smith.jpg", "Contact *'absolutely prohibited'*", look="noir-doc", motion="zoom-in", font="cinema-impact", source=f"{SJH}; {WCT}")
beat(2, "kinetic_words", "So the truce was not an order. It started from below.",
     text="Not an order. / *From below.*", image="img/wm-trench.jpg", size=140, style="replace", cine_transition="cut", retention="twist", source=f"{WCT}; {IWM}")
beat(2, "question_hook", "And it began with a sound drifting across the frost on Christmas Eve.",
     question="What was *the sound?*", cta="Next ↓", guess_seconds=0, image="img/wm-tree.jpg", retention="open-loop")

# ============================================================ 3 · CHRISTMAS EVE =======================
beat(3, "chapter_title", "Late on Christmas Eve, some British soldiers noticed lights along the German trenches.",
     number=3, total=8, title="Christmas *Eve*", kicker="24 DECEMBER 1914",
     image="img/wm-tree.jpg", source=f"{IWM}; {WCT}")
vp(3, "Lanterns. Small fir trees. The Germans were singing carols. The British, in places, sang back.",
   "img/wm-tree.jpg", "Lanterns. Trees. *Carols.*", look="warm-essay", motion="drift-up", source=f"{IWM}; {WCT}")
beat(3, "quote_cinematic",
     "Private Albert Moren of the Second Queen's remembered a moonlit night, frost on the ground. Then they sang Silent Night. I shall never forget it.",
     quote="And then they sang 'Stille Nacht'. *I shall never forget it.*", author="Pvt Albert Moren",
     role="2nd Queen's Regiment (quoted by CWGC)", year="1914", image="img/wm-silent.jpg", source=CWG)
beat(3, "kinetic_words", "Along parts of the line, voices called across. Merry Christmas, Englishmen.",
     text="'Merry Christmas, *Englishmen.*'", image="img/wm-trench.jpg", size=130, style="replace", source=f"{WCT}")
beat(3, "quote_cinematic",
     "Marmaduke Walkinton, of the London Regiment, remembered a German shouting: tomorrow you no shoot, we no shoot.",
     quote="'Tomorrow you no shoot, *we no shoot.*'", author="Marmaduke Walkinton",
     role="London Regiment, IWM oral history", year="1914", image="img/wm-truce.jpg", source=f"{IWM}; {CWG}")
vp(3, "In places, the morning came, and nobody fired. Soldiers cautiously popped up their heads, then jumped down again. Nothing happened.",
   "img/wm-trench.jpg", "Heads *up.* Nothing.", look="noir-doc", motion="zoom-in", source=f"{CWG}; {IWM}")
beat(3, "kinetic_words", "Then a German stood up, and waved. And nobody shot.",
     text="He stood up. / *Nobody shot.*", image="img/wm-truce.jpg", size=140, style="replace", cine_transition="punch", retention="surprise", source=CWG)
beat(3, "question_hook", "Within hours, thousands of men would be standing in no man's land.",
     question="What did they *do there?*", cta="Next ↓", guess_seconds=0, image="img/wm-truce.jpg", retention="open-loop")

# ============================================================ 4 · CHRISTMAS DAY =======================
beat(4, "chapter_title", "On Christmas morning, in some sectors, the men walked out and met in the middle.",
     number=4, total=8, title="Christmas *Day*", kicker="25 DECEMBER 1914",
     image="img/wm-truce.jpg", source=f"{IWM}; {NAM}")
beat(4, "stat_counter", "Estimates suggest around a hundred thousand British and German troops took part in some way.",
     value="100", suffix="K", label="rough estimate of troops involved (Wikipedia; CWGC says 'said to')", eyebrow="HOW MANY?",
     count_at="hundred", color="accent", image="img/wm-truce.jpg", source=f"{WCT}; {CWG}")
vp(4, "They shook hands. They swapped cigarettes, chocolate, schnapps, and buttons. One officer, Bruce Bairnsfather, clipped two buttons off a German tunic, and gave two of his own.",
   "img/wm-bairns.jpg", "Buttons *swapped*", look="warm-essay", motion="pan-right", source=f"{WCT}")
beat(4, "name_tag", "Bairnsfather later became famous for his cartoon soldier, Old Bill.",
     name="Bruce Bairnsfather", role="Officer and cartoonist", badge="1914", image="img/wm-bairns.jpg", at="Bairnsfather", source=WCT)
vp(4, "One of his machine gunners, an amateur hairdresser, gave a German a haircut. The man knelt, patiently, while the clippers went up his neck.",
   "img/wm-truce.jpg", "A *haircut* in no man's land", look="vibrant-hook", motion="zoom-out", retention="surprise", cine_slam=[{"word": "haircut.", "text": "HAIRCUT", "size": 120, "hold": 0.5}], source=WCT)
vp(4, "But the first job was grim. Both sides used the quiet to recover and bury their dead, sometimes together. In some places, there were joint services.",
   "img/wm-cem.jpg", "First, *the dead*", look="noir-doc", motion="pan-left", source=f"{IWM}; {WCT}")
beat(4, "quote_cinematic",
     "Henry Williamson, nineteen, wrote to his mother. In my pipe is German tobacco, from a live German soldier. Marvellous, isn't it?",
     quote="In the pipe is German tobacco... from *a live German soldier.* Marvellous, isn't it?", author="Henry Williamson",
     role="London Rifle Brigade, letter of 26 Dec 1914", year="1914", image="img/wm-will.jpg", source=WCT)
vp(4, "Cameras were discouraged in the trenches, but some soldiers had them anyway. The photographs that reached home are why we know it wasn't a myth.",
   "img/wm-ill.jpg", "The *photographs*", look="warm-essay", motion="push-drift", cine_slam=[{"word": "photographs", "text": "PHOTOS", "size": 120, "hold": 0.5}], source=f"{IWM}; {WCT}")
beat(4, "kinetic_words", "Captain Edward Hulse said it ended with Auld Lang Syne, sung by Scots, English, Irish and Germans together.",
     text="'Auld Lang Syne', *together.*", image="img/wm-truce.jpg", size=120, style="replace", source=WCT)
beat(4, "but_wait", "But wait. Here's the part the Christmas cards leave out.",
     sub="What *the cards* leave out", at="wait", image="img/wm-cem.jpg", retention="open-loop", source=CWG)
beat(4, "question_hook", "Because for many men that morning, there was no truce at all.",
     question="Was it *everywhere?*", cta="Next ↓", guess_seconds=0, image="img/wm-cem.jpg", retention="open-loop")

# ============================================================ 5 · WHERE PEACE NEVER CAME ==============
beat(5, "chapter_title", "The truce was never one event. It was a patchwork, along a front that ran for hundreds of miles.",
     number=5, total=8, title="Where peace *never came*", kicker="CWGC · IWM",
     image="img/wm-cem.jpg", source=f"{CWG}; {IWM}; {NAM}")
beat(5, "stat_counter", "The Commonwealth War Graves Commission commemorates about seventy-nine men who died in France and Belgium on Christmas Day, 1914.",
     value="79", label="men CWGC commemorates who died in France and Belgium on 25 Dec 1914", eyebrow="NOT EVERYWHERE",
     count_at="seventy-nine", color="accent", image="img/wm-cem.jpg", source=CWG)
vp(5, "Near Festubert, the Grenadier Guards met gunfire on Christmas Eve. One wrote home that the truce stories were all lies. The sniping went on just the same.",
   "img/wm-cem.jpg", "'It is *all lies.*'", look="noir-doc", motion="pan-right", font="cinema-impact", source=CWG)
vp(5, "The Hertfordshires heard Germans calling across and were ordered to open rapid fire. The Germans did not shoot back, and carried on celebrating.",
   "img/wm-trench.jpg", "Ordered to *fire*", look="noir-doc", motion="zoom-in", source=f"{CWG}; {IWM}")
beat(5, "quote_cinematic",
     "Clifford Lane, who was there, said the Germans thought the British were idiots. Not us, he added, but the command.",
     quote="They thought we were idiots... *Not us, but the command.*", author="Pte Clifford Lane",
     role="1st Hertfordshire Regiment (IWM interview)", year="1914", image="img/wm-trench.jpg", source=f"{IWM}; {CWG}")
vp(5, "And some truces went wrong. Sergeant Frank Collins of the Monmouthshires walked out with cigarettes for the Germans. He was shot, and died.",
   "img/wm-cem.jpg", "A gift. *A gunshot.*", look="noir-doc", motion="pan-left", retention="surprise", source=CWG)
beat(5, "kinetic_words", "Peace in one trench. A sniper in the next.",
     text="Peace here. / *Bullets there.*", image="img/wm-trench.jpg", size=140, style="replace", retention="honesty", source=f"{CWG}; {IWM}")
beat(5, "kinetic_words", "So the honest version isn't a ceasefire. It's a lot of small ones.",
     text="Not one truce. / *Many small ones.*", image="img/wm-map.jpg", size=130, style="replace", source=f"{NAM}; {CWG}")
beat(5, "question_hook", "Which brings us to the question you came for. The football.",
     question="The *football* match?", cta="Next ↓", guess_seconds=0, image="img/wm-fb.jpg", retention="open-loop")

# ============================================================ 6 · THE FOOTBALL QUESTION ===============
beat(6, "chapter_title", "The famous version has a score. Germany three, England two.",
     number=6, total=8, title="The football *question*", kicker="A LEGEND?", subtitle="Photo: football, Feb 1915 (not the truce)",
     image="img/wm-fb.jpg", source=f"{WCT}; {CWG}")
vp(6, "A German lieutenant, Johannes Niemann, is quoted as writing that a Tommy came with a ball, and the Fritzes beat the Tommies three-two.",
   "img/wm-fb.jpg", "'Beat the Tommies *3-2*'", look="warm-essay", motion="pan-right", source=CWG)
vp(6, "The same score appears in a 1962 story by the poet Robert Graves, which Wikipedia says mixes in elements of fiction.",
   "img/wm-fb.jpg", "The *3-2* story", look="noir-doc", motion="zoom-in", source=WCT)
beat(6, "true_false", "True or false? Historians have found solid proof of an organised match. Three, two, one... False. Not yet.",
     statement="Proof of an *organised match*", verdict="false", verdict_at="False.", guess_seconds=3,
     explanation="*No conclusive evidence* so far.", image="img/wm-fb.jpg", retention="re-hook", source=f"{HEX}; {WCT}")
vp(6, "In 1984, historians Malcolm Brown and Shirley Seaton concluded that matches were probably attempted, but that the reports were hearsay, or kickabouts with a makeshift ball. A bully-beef tin.",
   "img/wm-fb.jpg", "A *bully-beef* tin?", look="warm-essay", motion="pan-left", source=WCT)
beat(6, "kinetic_words", "But 'no match' doesn't mean 'no football'.",
     text="No match. / *Not no football.*", image="img/wm-fb.jpg", size=140, style="replace", cine_transition="cut", retention="twist", source=f"{WCT}; {HEX}")
vp(6, "Historian Mike Dash found plenty of evidence that football was played that Christmas. Mostly by soldiers from the same side, but in perhaps three or four places, between enemies.",
   "img/wm-fb.jpg", "Kickabouts, *yes*", look="vibrant-hook", motion="push-drift", source=WCT)
beat(6, "quote_cinematic",
     "One veteran, Ernie Williams, told the IWM: it wasn't a team game. It was a kickabout. Everybody was having a go.",
     quote="It wasn't a team game in any sense of the word. *It was a kickabout.*", author="Ernie Williams",
     role="Veteran, IWM oral history", year="1914", image="img/wm-truce.jpg", source=IWM)
vp(6, "Lieutenant Charles Brockbank wrote about an impromptu kickabout, with a small rubber ball, not a traditional football.",
   "img/wm-fb.jpg", "A *rubber* ball", look="warm-essay", motion="zoom-out", source=f"{HEX}; National Football Museum")
beat(6, "bad_vs_good",
     "So here's the careful verdict. Not a proper match between two teams. But some soldiers almost certainly kicked a ball, and a few may have done it together.",
     bad="A *formal match*", good="Informal *kickabouts*", bad_label="Unproven", good_label="Likely",
     bad_at="proper", good_at="kicked", title="Football, fairly", retention="payoff", source=f"{HEX}; {WCT}; {IWM}")
beat(6, "question_hook", "So how did the war go back to normal? That part is the real surprise.",
     question="How did it *end?*", cta="Next ↓", guess_seconds=0, image="img/wm-smith.jpg", retention="open-loop")

# ============================================================ 7 · THE AFTERMATH =======================
beat(7, "chapter_title", "In most places the peace lasted a day, or two. After Boxing Day, the meetings dwindled out.",
     number=7, total=8, title="The *aftermath*", kicker="26 DEC 1914 · 1915",
     image="img/wm-smith.jpg", source=f"{IWM}; {CWG}")
vp(7, "Henry Williamson wrote that on the third afternoon, the Germans sent a message. Staff officers would visit at midnight, so they'd have to fire, but they'd fire high.",
   "img/wm-will.jpg", "'We will fire *high*'", look="noir-doc", motion="pan-right", source=HWL)
beat(7, "kinetic_words", "At eleven, Berlin midnight, he saw the flashes go up into the air.",
     text="Flashes *into the sky.*", image="img/wm-will.jpg", size=140, style="replace", retention="surprise", source=HWL)
vp(7, "Williamson recalled an army order warning that fraternising would mean a court martial, and even death. But CWGC says there were no punishments for the truce.",
   "img/wm-smith.jpg", "Threats. *No punishments.*", look="noir-doc", motion="zoom-in", source=f"{HWL}; {CWG}")
vp(7, "A German order on the twenty-ninth of December forbade fraternising, as treason. The next Christmas, Allied commanders ordered raids and bombardments to prevent a repeat.",
   "img/wm-smith.jpg", "Orders *against it*", look="warm-essay", motion="pan-left", source=WCT)
beat(7, "timeline_track",
     "The news came out slowly. The New York Times reported it on the thirty-first of December. British papers followed, and by the eighth of January, front-page photographs.",
     eyebrow="THE NEWS", title="*Slow* news", current=0,
     events=[{"date": "31st", "title": "NY Times", "text": "Dec 1914", "at": "thirty-first"},
             {"date": "1st", "title": "The Times", "text": "Jan 1915", "at": "British"},
             {"date": "8th", "title": "Photos", "text": "Mirror, Sketch", "at": "eighth"}],
     source=f"{WCT}; {IWM}")
vp(7, "In December 1915, a Scots Guards officer, Sir Iain Colquhoun, was court-martialled after a truce to bury the dead. He was reprimanded, but Haig annulled the punishment.",
   "img/wm-cem.jpg", "Court-martial. *Annulled.*", look="noir-doc", motion="zoom-in", retention="surprise", cine_slam=[{"word": "annulled", "text": "ANNULLED", "size": 120, "hold": 0.5}], source=WCT)
beat(7, "kinetic_words", "It was never repeated at that scale.",
     text="Never again, *at that scale.*", image="img/wm-ill.jpg", size=140, style="replace", cine_transition="cut", retention="twist", source=f"{IWM}; {WCT}")
beat(7, "name_tag", "The last known living participant, Alfred Anderson of the Black Watch, died in 2005, aged one hundred and nine.",
     name="Alfred Anderson", role="Black Watch, last known truce veteran", badge="d. 2005", image="img/wm-cem.jpg", at="Anderson", source=WCT)
beat(7, "question_hook", "And one German soldier, after a truce of his own, started something you may have used.",
     question="Something *you've used?*", cta="Next ↓", guess_seconds=0, image="img/wm-mem.jpg", retention="open-loop")

# ============================================================ 8 · WHY IT STILL MATTERS ================
beat(8, "chapter_title", "His name was Richard Schirrmann. In December 1915, in the Vosges Mountains, his unit made a spontaneous peace with French troops.",
     number=8, total=8, title="Why we *still* tell it", kicker="1915 · TODAY",
     image="img/wm-mem.jpg", source=WCT)
vp(8, "Schirrmann wondered whether young people of all countries could be given places to meet and know one another. In 1919, he founded the German Youth Hostel Association.",
   "img/wm-trench.jpg", "A truce, *then hostels*", look="warm-essay", motion="pan-right", retention="surprise", source=WCT)
beat(8, "kinetic_words", "That's a documented link, though in his own words. The cause and effect is his.",
     text="His link. / *In his words.*", image="img/wm-mem.jpg", size=130, style="replace", retention="honesty", source=WCT)
vp(8, "Historians also place it within the live-and-let-live system, a quiet pattern of unofficial deals through the war. Christmas was just the most dramatic example.",
   "img/wm-trench.jpg", "Live *and let live*", look="noir-doc", motion="zoom-in", source=f"{WCT}; {IWM}")
vp(8, "Today there are memorials. At Frelinghien, France, a British and a German battalion played a friendly match in 2008. The Germans won, two-one.",
   "img/wm-mem.jpg", "Memorials, *worldwide*", look="warm-essay", motion="pan-left", source=WCT)
beat(8, "kinetic_words", "A real truce. A debated match. And a lesson in how legends grow.",
     text="Real truce. / *Debated match.*", image="img/wm-truce.jpg", size=140, style="replace", cine_transition="punch", source=f"{IWM}; {HEX}")
beat(8, "bad_vs_good",
     "So here's the honest answer. Not a single ceasefire, and probably not a formal football match. But real, documented moments of humanity.",
     bad="The *movie* version", good="The *documented* version", bad_label="Myth", good_label="History",
     bad_at="single", good_at="real,", title="Myth vs history", retention="payoff", source=f"{IWM}; {CWG}; {HEX}")
beat(8, "chapter_overview", "The war, the carols, the handshakes, the bullets, the football, and the aftermath. One truce, many stories.",
     mode="complete", title="Truce *explained*", eyebrow="THE REAL STORY",
     reveal_words=["war", "carols", "handshakes", "bullets", "football", "aftermath"], retention="callback")
beat(8, "question_hook", "Your turn. Did you believe the football match story? Tell me in the comments.",
     question="Did you *believe the match?*", options=["Yes", "Partly", "No"],
     cta="Tell me in the comments", guess_seconds=0, image="img/wm-fb.jpg", retention="comment-question")
beat(8, "end_screen", "Next time: another story we were told that's not quite true. Subscribe so you don't miss it.",
     question="Next: *not quite true*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "The 12 Days of Christmas 'Secret Code' Is a Myth", "image": "img/wm-truce.jpg"},
             {"title": "Christmas Was Banned. Here's Why It Backfired.", "image": "img/wm-ill.jpg"}],
     image="img/wm-truce.jpg", retention="tease")
