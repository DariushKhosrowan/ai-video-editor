# -*- coding: utf-8 -*-
"""Banned & Backfired #4: Tobacco (English channel, history/facts) — SOURCE OF THE NARRATION.

Native English script for the run-up to 1 January 2027 (UK birth-date tobacco ban). Facts: only F1–F36 of ../FACT-AUDIT.md (sources opened 2026-12-19).
Legends and contested claims are said as such ("reportedly", "later accounts", "treat it as legend").

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · TWO BIRTHDAYS", "short": "Cold open", "image": "img/wm-westminster.jpg"},
    {"title": "A SACRED HERB BECOMES A VICE", "short": "The herb", "image": "img/wm-leaf.jpg"},
    {"title": "THE KING WHO WROTE A BOOK AGAINST IT", "short": "King James", "image": "img/wm-james.jpg"},
    {"title": "THE SULTAN, THE TSAR AND THE EMPEROR", "short": "Harsher bans", "image": "img/wm-murad.jpg"},
    {"title": "THE BANS THAT BACKFIRED", "short": "Backfire", "image": "img/wm-tavern.jpg"},
    {"title": "FROM VICE TO EMPIRE", "short": "The machine", "image": "img/wm-bonsack.jpg"},
    {"title": "THE EVIDENCE ARRIVES", "short": "Evidence", "image": "img/wm-report.jpg"},
    {"title": "THE BIRTHDAY RULE", "short": "Birthday rule", "image": "img/wm-sign.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


def vp(act, say, photo, text, pos="lower", look="warm-essay", font="documentary-clean", motion="zoom-in", **f):
    beat(act, "viral_podcast", say, photo=photo, visual_look=look, motion=motion, font_style=font,
         text=text, text_position=pos, **f)


def kw(act, say, text, image, **f):
    f.setdefault("style", "replace")
    beat(act, "kinetic_words", say, text=text, image=image, **f)


ACT = "Tobacco and Vapes Act 2026 (legislation.gov.uk, s.1)"
LGA = "Local Government Association, Tobacco and Vapes Act FAQs (29 Nov 2026)"
HCL = "House of Commons Library, Progress towards a smoke-free UK (12 Oct 2026)"
HOT = "Wikipedia: History of tobacco"
SMB = "Wikipedia: Smoking ban"
CBT = "Wikipedia: A Counterblaste to Tobacco"
MUR = "Wikipedia: Murad IV"
LAU = "Laufer, Tobacco and its use in Asia (Field Museum, 1924)"
ENC = "Encyclopedia.com: Prohibitions"
HNN = "Gary Leupp, Tobacco and the State (History News Network)"
NZ = "NZ Legislation: Smokefree Environments and Regulated Products Amendment Act 2024; RNZ (28 Feb 2024)"
MAL = "Maldives Health Ministry / BBC News (3 Nov 2025)"

# ============================================================== 1 · COLD OPEN (≤ 40 s) ==========================
beat(1, "viral_podcast",
     "Two people, born one day apart. One can buy cigarettes for the rest of their life. The other never can.",
     photo="img/wm-westminster.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Born *one day* apart.", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.7}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "never", "text": "NEVER", "size": 120, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=ACT)
kw(1, "From the first of January 2027, that's UK law: a tobacco ban by birth date.",
   "1 January 2027. / *Banned by birthday.*", "img/wm-sign.jpg", cine_transition="flash",
   sfx=[{"type": "vine-boom", "word": "date."}], source=f"{ACT}; {LGA}")
vp(1, "It sounds new. It isn't. For four hundred years, rulers have tried to ban tobacco. Kings. Sultans. Tsars.",
   "img/wm-sultans.jpg", "*400 years* of bans", look="noir-doc", font="cinema-impact", source=f"{HOT}; {SMB}")
kw(1, "And almost every one of those bans ended in the same surprising way. (pause)",
   "The *same* ending.", "img/wm-james.jpg", size=150, retention="silence",
   sfx=[{"type": "vinyl-stop", "word": "way."}], source=HOT)
beat(1, "question_hook",
     "Stay to the end. I'll show you what finally worked, and the country that passed this exact law, then scrapped it.",
     question="What *finally* worked?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-leaf.jpg", retention="payoff-promise", cine_tease="scrapped it")
beat(1, "chapter_overview",
     "Here's the route. A sacred herb, a king with a book, a sultan, the bans that backfired, a machine, and today's birthday rule.",
     mode="overview", title="The *route*", eyebrow="BANNED & BACKFIRED · EP. 4",
     reveal_words=["herb", "king", "sultan", "backfired", "machine", "birthday"])

# ============================================================== 2 · A SACRED HERB BECOMES A VICE ================
beat(2, "chapter_title",
     "Start in the Caribbean. The Spanish arrive, and find people smoking rolled leaves.",
     number=2, total=8, title="A sacred herb *becomes a vice*", kicker="CUBA · 1490s",
     subtitle="Nicotiana tabacum", image="img/wm-leaf.jpg", source=HOT)
vp(2, "The friar Bartolomé de las Casas later wrote that Columbus's scouts in Cuba met men carrying burning herbs, breathing in the smoke.",
   "img/wm-leaf.jpg", "Cuba: *men with burning herbs*", look="warm-essay", source=HOT)
vp(2, "He also knew Spaniards on Hispaniola who had picked up the habit. Told it was a vice, they replied that they couldn't stop.",
   "img/wm-rolfe.jpg", "'*They were unable to cease*'", look="noir-doc", motion="pan-right", source=HOT)
beat(2, "name_tag",
     "In 1559, the French ambassador in Lisbon, Jean Nicot, sends tobacco to the French court. Botanists later name the plant genus after him.",
     name="Jean Nicot", role="French ambassador to Portugal", badge="1559", image="img/wm-nicot.jpg", at="Nicot", source=HOT)
beat(2, "stat_counter",
     "Europe didn't see it as a vice at first. It saw medicine. In 1571, a Spanish doctor claimed tobacco could treat thirty-six ailments.",
     value="36", prefix="", label="ailments tobacco 'cured', claimed Nicolás Monardes in 1571", eyebrow="THE MIRACLE HERB",
     count_at="thirty-six", color="accent", image="img/wm-nicot.jpg", source=HOT)
vp(2, "He added that tobacco first came to Spain for its flowers. Then people started to smoke it, and sell it, everywhere.",
   "img/wm-tavern.jpg", "From *medicine* to habit", look="warm-essay", source=HOT)
kw(2, "But the rulers weren't convinced. One of the earliest bans on record came from the Church.",
   "The first bans / *came from the Church.*", "img/wm-nicot.jpg", size=140, cine_transition="cut", source=SMB)
vp(2, "In 1575, a church regulation reportedly forbade tobacco in any church in Mexico.",
   "img/wm-leaf.jpg", "1575: *no smoking in church*", look="noir-doc", motion="drift-up", source=SMB)
beat(2, "true_false",
     "Quick one. True or false? Those first bans were about lung cancer. Three, two, one... False. Nobody proved that link until 1950. Early bans were about morals, order and money.",
     statement="Early bans were about *lung cancer*", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="The first big studies linking smoking and lung cancer came in *1950*.",
     image="img/wm-report.jpg", retention="re-hook", source=f"{HOT}; {SMB}")
beat(2, "question_hook",
     "So who was the first ruler to go to war with it? A king who wrote an entire book.",
     question="Which *king*?", cta="Next ↓", guess_seconds=0, image="img/wm-james.jpg",
     retention="open-loop", cine_tease="entire book")

# ============================================================== 3 · THE KING WHO WROTE A BOOK ===================
beat(3, "chapter_title",
     "England, 1604. King James the First, who also rules Scotland, publishes a short book against tobacco.",
     number=3, total=8, title="The king who wrote *a book against it*", kicker="ENGLAND · 1604",
     image="img/wm-james.jpg", source=f"{CBT}; {HOT}")
beat(3, "quote_cinematic",
     "It's called A Counterblaste to Tobacco. He calls smoking loathsome to the eye, hateful to the nose, harmful to the brain, dangerous to the lungs.",
     quote="A custome *lothsome to the eye, hatefull to the Nose, harmefull to the braine, dangerous to the Lungs*",
     author="King James I, A Counterblaste to Tobacco", role="Treatise · original spelling", year="1604", image="img/wm-counter.jpg", source=CBT)
vp(3, "Historians note he even complains about other people's smoke, centuries before anyone said secondhand smoke.",
   "img/wm-counter.jpg", "A *secondhand smoke* complaint, 1604", look="noir-doc", motion="pan-right", source=CBT)
beat(3, "stat_counter",
     "And he backs the words with money. That year, the import duty rises from two pence a pound to six shillings and eight pence. About forty times higher.",
     value="40", prefix="×", label="rise in the tobacco import duty, 1604", eyebrow="THE TAX",
     count_at="forty", color="accent", image="img/wm-james.jpg", source=f"{HOT}; {CBT}")
kw(3, "Taxed heavily. Still smoked.", "Taxed. / *Still smoked.*", "img/wm-tavern.jpg", size=150, cine_transition="cut", source=HOT)
beat(3, "but_wait",
     "But wait. Did anyone quit?",
     sub="Did anyone *quit*?", at="wait", image="img/wm-tavern.jpg", retention="open-loop", source=HOT)
vp(3, "No. One writer of the time, Barnabe Rych, claimed there were seven thousand shops in London selling tobacco.",
   "img/wm-tavern.jpg", "London: *7,000 shops*, he claimed", look="warm-essay", source=HOT)
vp(3, "Meanwhile, England's new colonies in Virginia and Bermuda were building their economies on the crop. The high duty was hurting the colonists too.",
   "img/wm-rolfe.jpg", "Virginia: *a crop colony*", look="noir-doc", motion="drift-up", source=HOT)
kw(3, "So in 1624, the king swapped the tax for something else. A royal monopoly.",
   "1624: / *a royal monopoly*", "img/wm-james.jpg", size=150, retention="twist",
   sfx=[{"type": "vine-boom", "word": "monopoly."}], source=f"{HOT}; {CBT}")
beat(3, "bad_vs_good",
     "Only Virginia tobacco could be imported, and sellers needed a royal licence. The king who hated the habit now controlled who profited from it.",
     bad="Plan: *stamp it out*", good="Result: *licence fees*",
     bad_label="Intended", good_label="What happened", bad_at="imported,", good_at="profited",
     title="Backfire number one", retention="re-hook", source=HOT)
vp(3, "The same year, Pope Urban the Eighth threatened excommunication for smoking in church. Banned in the pew, still sold on the street.",
   "img/wm-urban.jpg", "1624: *Pope Urban VIII*", look="warm-essay", motion="pan-right", source=HOT)
beat(3, "question_hook",
     "That was Europe. In the East, the punishments got much harsher.",
     question="How *harsh*?", cta="Next ↓", guess_seconds=0, image="img/wm-murad.jpg", retention="open-loop")

# ============================================================== 4 · THE SULTAN, THE TSAR AND THE EMPEROR ========
beat(4, "chapter_title",
     "Istanbul, around 1633. Sultan Murad the Fourth bans smoking across the Ottoman Empire.",
     number=4, total=8, title="The sultan, the tsar *and the emperor*", kicker="1612 TO 1638",
     image="img/wm-istanbul.jpg", source=f"{MUR}; {HOT}")
beat(4, "name_tag",
     "Murad has ruled alone since the age of nineteen. Known for brutality as much as for winning wars.",
     name="Murad IV", role="Ottoman sultan (r. 1623 to 1640)", badge="1633", image="img/wm-murad.jpg", at="Murad", source=MUR)
vp(4, "Why ban it? Historians point to fear of fire, and of coffeehouses as places of plotting. That September a fire burned about a fifth of Istanbul, though it reportedly began with a shipbuilder's work, not a pipe.",
   "img/wm-istanbul.jpg", "1633: *a fifth of the city* burns", look="noir-doc", motion="zoom-in", source=f"{MUR}; {SMB}")
kw(4, "Later accounts say he had smokers executed. Exactly how many, historians can't confirm.",
   "Executions? / *Later accounts.*", "img/wm-murad.jpg", size=140, cine_transition="cut", source=f"{SMB}; {MUR}")
vp(4, "You'll often hear that he roamed the streets in disguise, hunting smokers. I couldn't find that in a reliable early source, so treat it as legend.",
   "img/wm-sultans.jpg", "Disguise story: *legend*", look="noir-doc", font="editorial-essay", motion="drift-up", source="Not verified; flagged as legend")
vp(4, "Here's the irony. The next year he bans alcohol too. And he dies in 1640, aged twenty-seven, of cirrhosis of the liver, by most accounts.",
   "img/wm-murad.jpg", "Dies at *27*, 1640", look="warm-essay", retention="twist", source=MUR)
beat(4, "name_tag",
     "Moscow, 1634. Tsar Michael bans tobacco after the Church condemns smoking as a deadly sin. Foreign visitors reported slit nostrils and whippings.",
     name="Tsar Michael I", role="First Romanov tsar (r. 1613 to 1645)", badge="1634", image="img/wm-michael.jpg", at="Michael", source=f"{HOT}; {ENC}")
kw(4, "Japan banned both smoking and growing tobacco in 1612, in a decree that survives. Then it banned it again, and again.",
   "Japan, 1612: / *banned again and again*", "img/wm-hokusai.jpg", size=130, cine_transition="cut", source=f"{LAU}; JT timeline")
beat(4, "map_pin",
     "In India, the Mughal emperor Jahangir bans smoking in 1617, saying it causes disturbance in most temperaments.",
     place="Agra", region="Mughal India", lat=27.1767, lon=78.0081, zoom=3,
     fact="1617: Jahangir's ban", pin_at="Jahangir", eyebrow="MUGHAL INDIA", image="img/wm-jahangir.jpg", source=f"{HNN}; {ENC}")
kw(4, "And in China in 1638, the edict was the harshest of all. Beheading for anyone caught trafficking tobacco.",
   "China, 1638: / *beheading.*", "img/wm-leaf.jpg", size=140, retention="re-hook", source=f"{LAU}; {ENC}")
beat(4, "question_hook",
     "So surely, with threats like that, smoking disappeared. Right?",
     question="Did it *work*?", cta="Next ↓", guess_seconds=0, image="img/wm-tavern.jpg", retention="open-loop")

# ============================================================== 5 · THE BANS THAT BACKFIRED ======================
beat(5, "chapter_title",
     "Look at what happened next. In China, a writer of the time says the beheading edict was soon withdrawn.",
     number=5, total=8, title="The bans that *backfired*", kicker="1640s TO 1700s", image="img/wm-tavern.jpg", source=LAU)
vp(5, "His reason? Tobacco was the best remedy for army colds. By the era's end, he claimed, hardly a boy three feet tall didn't smoke.",
   "img/wm-leaf.jpg", "A writer of the time: *'every boy'*", look="noir-doc", motion="zoom-in", source=LAU)
beat(5, "quote_cinematic",
     "In Damascus in 1682, a jurist wrote: I have even seen young children of about five applying themselves to it.",
     quote="I have even seen *young children of about five* applying themselves to it.",
     author="Abd al-Ghani al-Nabulsi, jurist", role="Damascus, on tobacco", year="1682", image="img/wm-istanbul.jpg", source=HOT)
vp(5, "The Ottoman ban? Murad's successor, Ibrahim, lifted it. And then taxed it instead.",
   "img/wm-sultans.jpg", "Lifted, then *taxed*", look="warm-essay", motion="pan-right", source=HOT)
vp(5, "Russia? Peter the Great scrapped the bans. He licensed the Muscovy Company to import 1.5 million pounds a year, with the Crown taking a share.",
   "img/wm-michael.jpg", "Peter the Great: *licensed it*", look="noir-doc", source=HOT)
kw(5, "Banned first. Taxed later. The pattern repeats across continents.",
   "Banned. / *Then taxed.*", "img/wm-tavern.jpg", size=150, cine_transition="punch", source=HOT)
beat(5, "stat_counter",
     "And in Virginia, tobacco grew into the colony's lifeblood. By 1620 it was shipping forty thousand pounds a year to England.",
     value="40", prefix="", label="thousand pounds shipped from Virginia to England, 1620", eyebrow="THE CASH CROP",
     count_at="forty", color="accent", image="img/wm-rolfe.jpg", source=HOT)
vp(5, "Tobacco even worked as money there, used to pay fines, taxes, even marriage licence fees.",
   "img/wm-rolfe.jpg", "Tobacco as *currency*", look="warm-essay", motion="drift-up", source=HOT)
vp(5, "Its profits drove a darker shift. Historians link the boom to slavery's growth in the Chesapeake. The first enslaved Africans reached Virginia in 1619.",
   "img/wm-rolfe.jpg", "The *human cost*", look="noir-doc", font="editorial-essay", retention="twist", source=HOT)
beat(5, "bad_vs_good",
     "Rulers wrote edicts about sin. The treasuries wrote ledgers about income. The ledgers won.",
     bad="Edict: *a crime*", good="Ledger: *revenue*",
     bad_label="The law said", good_label="The state wanted", bad_at="sin.", good_at="income.",
     title="Why bans faded", retention="re-hook", source=HOT)
beat(5, "question_hook",
     "By the 1800s, governments weren't fighting tobacco. They were living off it. And then someone built a machine.",
     question="What *machine*?", cta="Next ↓", guess_seconds=0, image="img/wm-bonsack.jpg", retention="open-loop", cine_tease="machine")

# ============================================================== 6 · FROM VICE TO EMPIRE ==========================
beat(6, "chapter_title",
     "1881. A young inventor, James Bonsack, builds a machine that rolls cigarettes.",
     number=6, total=8, title="From vice *to empire*", kicker="1881 TO 1910", image="img/wm-bonsack.jpg", source=HOT)
beat(6, "stat_counter",
     "It chops the tobacco, feeds it into a paper tube and cuts it into cigarettes. At thirteen times the speed of a human.",
     value="13", prefix="×", label="the speed of hand-rolling: the Bonsack machine", eyebrow="THE MACHINE",
     count_at="thirteen", color="accent", image="img/wm-bonsack.jpg", source=HOT)
vp(6, "Cigarettes become cheap enough for everyone. By about 1910, they're the dominant way to use tobacco.",
   "img/wm-bonsack.jpg", "By 1910: *the cigarette age*", look="warm-essay", motion="pan-right", source=HOT)
kw(6, "And governments loved the money. In the United States, tobacco taxes made up a third of federal internal revenue, until 1883.",
   "A third of / *federal revenue*", "img/wm-bonsack.jpg", size=140, source=HOT)
beat(6, "but_wait",
     "But wait. If the tax money was so good, who would ever dare to cut it?",
     sub="Who would *cut it*?", at="wait", image="img/wm-report.jpg", retention="open-loop", source=HOT)
kw(6, "Cheap. Fast. Everywhere.", "Cheap. Fast. / *Everywhere.*", "img/wm-bonsack.jpg", size=150, cine_transition="punch", source=HOT)
vp(6, "Only one thing could shift the argument. Not a sultan, or a king. Evidence.",
   "img/wm-report.jpg", "The missing *ingredient*", look="noir-doc", motion="drift-up", source=HOT)
beat(6, "question_hook",
     "And it arrived in a very British way: a medical journal, in 1950.",
     question="What did it *find*?", cta="Next ↓", guess_seconds=0, image="img/wm-report.jpg", retention="open-loop")

# ============================================================== 7 · THE EVIDENCE ARRIVES =========================
beat(7, "chapter_title",
     "London, 1950. The British physiologist Richard Doll publishes research in the British Medical Journal linking smoking and lung cancer.",
     number=7, total=8, title="The evidence *arrives*", kicker="1950 TO 2007", image="img/wm-report.jpg", source=HOT)
beat(7, "name_tag",
     "Four years later, Doll's British Doctors Study follows around forty thousand doctors, and confirms the link.",
     name="Richard Doll", role="British physiologist · BMJ, 1950", badge="1950 / 1954", image="img/wm-report.jpg", at="Doctors", source=HOT)
vp(7, "In 1964, the US Surgeon General's report puts the weight of a government behind the warning.",
   "img/wm-terry.jpg", "1964: *Surgeon General's report*", look="noir-doc", motion="zoom-in", source=HOT)
beat(7, "but_wait",
     "But wait. Smoking kept rising in the developed world for roughly three decades after Doll's findings.",
     sub="It *kept rising*", at="wait", image="img/wm-terry.jpg", retention="re-hook", source=HOT)
vp(7, "Why? Governments were reluctant to hit a popular habit and its tax income. And the tobacco industry ran organised disinformation efforts.",
   "img/wm-terry.jpg", "Reluctance, and *disinformation*", look="warm-essay", motion="pan-right", source=HOT)
vp(7, "What worked was different. Not banning the product, but restricting where it's used. In March 2004, Ireland became the first country to make workplaces fully smoke-free.",
   "img/wm-sign.jpg", "Ireland, 2004: *smoke-free workplaces*", look="warm-essay", source=f"{SMB}")
vp(7, "England followed on the first of July 2007. Pubs predicted ruin. A government review found no clear harm to the industry, though some landlords said trade fell.",
   "img/wm-sign.jpg", "England, 1 July 2007", look="noir-doc", motion="drift-up", source=SMB)
kw(7, "Ban the places, not the product.", "Ban the *places*, / not the product.", "img/wm-sign.jpg", size=140, cine_transition="cut", source=SMB)
kw(7, "Public health experts say it takes a mix. Taxes, warnings, smoke-free places, and help to quit. Not one big ban.",
   "A *mix*, / not one ban.", "img/wm-sign.jpg", size=140, retention="payoff-setup", source=HOT)
beat(7, "stat_counter",
     "In 2003, the World Health Organization rallied a hundred and sixty-eight countries behind a tobacco control treaty.",
     value="168", prefix="", label="countries signed the WHO tobacco treaty", eyebrow="GLOBAL TREATY",
     count_at="sixty-eight", color="accent", image="img/wm-sign.jpg", source=HOT)
beat(7, "question_hook",
     "So where does a ban by birthday fit into all of this?",
     question="Does it *fit*?", cta="The answer ↓", guess_seconds=0, image="img/wm-westminster.jpg", retention="payoff-setup")

# ============================================================== 8 · THE BIRTHDAY RULE ============================
beat(8, "chapter_title",
     "December 2022. New Zealand passes a law banning tobacco sales to anyone born on or after the first of January 2009. The same cutoff as the UK's.",
     number=8, total=8, title="The birthday *rule*", kicker="NEW ZEALAND · MALDIVES · UK",
     image="img/wm-sign.jpg", source=f"{NZ}")
beat(8, "stat_counter",
     "Then the government changed. In March 2024, it repealed the generational ban, before it ever took effect.",
     value="24", prefix="20", label="the year New Zealand repealed it, before it began", eyebrow="THE U-TURN",
     count_at="2024,", color="accent", image="img/wm-westminster.jpg", retention="twist", source=NZ)
beat(8, "map_pin",
     "So the first country to enforce one is the Maldives. Since the first of November 2025, nobody born on or after 2007 can legally buy or use tobacco there.",
     place="Malé", region="Maldives", lat=4.1755, lon=73.5093, zoom=3,
     fact="Born 2007 or later: *no tobacco*", pin_at="Maldives.", eyebrow="THE FIRST", image="img/wm-sign.jpg", source=MAL)
vp(8, "The UK's version targets sellers, with a defence if they check ages. Anyone born earlier can still buy.",
   "img/wm-westminster.jpg", "UK: *the seller commits the offence*", look="warm-essay", motion="pan-right", source=f"{ACT}; {LGA}")
beat(8, "true_false",
     "One last quiz. True or false? Under the UK Act, a person born in 2009 commits a crime by smoking. Three, two, one... False. The offence is selling to them. Not smoking.",
     statement="Smoking is *illegal* if you're born in 2009", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="The offence is *selling* to them, or buying on their behalf.",
     image="img/wm-sign.jpg", retention="re-hook", source=f"{ACT}; {LGA}")
beat(8, "bad_vs_good",
     "Supporters call it a smoke-free generation. Critics worry about enforcement, small shops and civil liberties.",
     bad="Critics: *enforcement, liberty*", good="Supporters: *smoke-free generation*",
     bad_label="Worry", good_label="Hope", bad_at="Critics", good_at="Supporters",
     title="The debate", source=HCL)
vp(8, "Will it work? Honestly, nobody knows yet. The government hopes to bring smoking among today's fourteen to thirty-year-olds close to zero by 2050.",
   "img/wm-westminster.jpg", "2050: *a hope, not a result*", look="noir-doc", motion="drift-up", source=HCL)
vp(8, "But here's what four hundred years teaches. The old bans went after people who already smoked. This one is aimed at people who haven't started.",
   "img/wm-tavern.jpg", "What is *different* this time", look="warm-essay", font="editorial-essay", retention="callback", source=f"{HOT}; {ACT}")
beat(8, "timeline_track",
     "A king's book in 1604. A machine in 1881. Evidence in 1950. And a birthday rule in 2027.",
     eyebrow="THE LONG WAY ROUND", title="Tobacco *in four steps*", current=1,
     events=[{"date": "1604", "title": "The book", "text": "King James", "at": "1604."},
             {"date": "1881", "title": "Machine", "text": "Bonsack", "at": "1881."},
             {"date": "1950", "title": "Evidence", "text": "Doll", "at": "1950."},
             {"date": "2027", "title": "Birthday", "text": "UK law", "at": "2027."}],
     source=f"{CBT}; {HOT}; {ACT}")
beat(8, "question_hook",
     "Do you think a birthday ban will work? Tell me in the comments.",
     question="Will it *work*?", options=["Yes", "No", "Too soon to tell"], cta="Tell me in the comments",
     guess_seconds=0, image="img/wm-sign.jpg", retention="comment-question")
beat(8, "end_screen",
     "Next time: another ban with a surprising ending. Subscribe so you don't miss it.",
     question="Next: *another ban*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "Coffee Was Banned. Here's Why It Backfired.", "image": "img/wm-sultans.jpg"},
             {"title": "Prohibition: The Ban That Backfired", "image": "img/wm-tavern.jpg"}],
     image="img/wm-sign.jpg", retention="tease")
