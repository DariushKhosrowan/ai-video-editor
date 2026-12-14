# -*- coding: utf-8 -*-
"""Where Is Alexander the Great's Body? (English Convey) — SOURCE OF THE NARRATION.

Native English script. Facts: only the claims logged in ../FACT-AUDIT.md (every one opened and checked on 2026-12-14).
One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · BABYLON, 323 BC", "short": "Cold open", "image": "img/death-piloty.jpg"},
    {"title": "THE HEIST", "short": "321 BC", "image": "img/catafalque.jpg"},
    {"title": "THE GOLDEN COFFIN", "short": "Alexandria", "image": "img/alex-map.jpg"},
    {"title": "THE VISITORS", "short": "Caesar to Caracalla", "image": "img/augustus-tomb.jpg"},
    {"title": "THE VANISHING", "short": "c. AD 400", "image": "img/sisoes.jpg"},
    {"title": "THE SUSPECTS", "short": "Four places", "image": "img/nabi-daniel.jpg"},
    {"title": "THE VENICE THEORY", "short": "AD 828", "image": "img/stmark-mosaic.jpg"},
    {"title": "THE PARK", "short": "2026", "image": "img/shallalat.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


WT = "Wikipedia: Tomb of Alexander the Great"
WA = "Wikipedia: Alexander the Great (death, 10/11 June 323 BC, age 32)"
DIO = "Diodorus Siculus 18.3, 18.26-28 (Loeb, LacusCurtius)"
STR = "Strabo, Geography 17.1.8 (Loeb, LacusCurtius)"
PLU = "Plutarch, Life of Alexander 77 (Loeb, LacusCurtius)"
SUE = "Suetonius, Augustus 18 and Caligula 52 (Loeb, LacusCurtius)"
CDIO = "Cassius Dio 51.16 and 76.13 (Loeb, LacusCurtius)"
HER = "Herodian 4.8.9 (Livius.org)"
CHR = "John Chrysostom, Homily 26 on 2 Corinthians (New Advent)"
LS1 = "Live Science (1 Dec 2026): Alexander the Great's tomb complex has been found, archaeologist claims"
LS2 = "Live Science (31 Jan 2025): the wild theories for what happened to Alexander's body"
GR = "Greek Reporter (3 Dec 2026): Alexander the Great's tomb found, says Greek archaeologist"
NEC = "Wikipedia: Nectanebo II (sarcophagus)"
SMR = "Wikipedia: Saint Mark's relics; Fitzwilliam Museum: The relics of St Mark"
BS = "Baltimore Sun / NYT News Service (6 Feb 1995): No evidence seen of Alexander's tomb"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "Babylon, June 323 BC. Alexander the Great dies at thirty-two, the most famous man on Earth.",
     photo="img/death-piloty.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Babylon · *323 BC*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.45}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "Babylon,", "text": "BABYLON.", "size": 150, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=f"{WA}; {PLU}")
beat(1, "kinetic_words",
     "His generals will fight over his empire. But first, they fight over his body.",
     text="First, / *they fight over his body*", image="img/alex-bust.jpg", cine_transition="punch",
     retention="hook-evidence", source=f"{STR}; {WT}")
beat(1, "viral_podcast",
     "His corpse is hijacked, buried three times, and visited by Caesar. One emperor breaks its nose.",
     photo="img/augustus-tomb.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Hijacked. *Broken nose.*", text_position="lower", retention="hook-evidence",
     sfx=[{"type": "vine-boom", "word": "nose."}], source=f"{STR}; {CDIO}; {WT}")
beat(1, "kinetic_words",
     "Then, around 1,600 years ago, it simply vanishes.",
     text="Then it / *vanishes*", image="img/sisoes.jpg", style="replace",
     sfx=[{"type": "vinyl-stop", "word": "vanishes."}], retention="hook-evidence", source=f"{CHR}; {WT}")
beat(1, "viral_podcast",
     "Now an archaeologist digging under a park in Egypt says she's found his tomb. Stay to the end: one of the four suspects is a church in Venice. (pause)",
     photo="img/shallalat.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="2026: *a new claim*", text_position="upper-side", retention="payoff-promise",
     cine_tease="Venice.", source=f"{LS1}; {GR}")
beat(1, "question_hook",
     "So where is Alexander the Great?",
     question="Where is *Alexander the Great*?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/alex-mosaic.jpg", retention="question")
beat(1, "chapter_overview",
     "Here's the route: a heist, a golden coffin, some famous visitors, a vanishing, four suspects, and a park.",
     mode="overview", title="The *route*", eyebrow="ENGLISH CONVEY · ALEXANDER",
     reveal_words=["heist,", "coffin,", "visitors,", "vanishing,", "suspects,", "park."])

# =============================================================== 2 · THE HEIST ==================================
beat(2, "chapter_title",
     "To understand why nobody can find him, start with the day he died, and the fight that started at his bedside.",
     number=2, total=8, title="The *heist*", kicker="323–321 BC", subtitle="Who gets the body?",
     image="img/death-piloty.jpg")
beat(2, "viral_podcast",
     "Alexander leaves no adult heir. His wife Roxana is pregnant, and his generals can't agree on who's in charge.",
     photo="img/alex-mosaic.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="No heir. *No plan.*", text_position="lower", source=f"{LS2}; {STR}")
beat(2, "viral_podcast",
     "One ancient writer says something odd. For days the body lay in stifling heat, untended, and showed no sign of decay.",
     photo="img/death-piloty.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="No sign *of decay*?", text_position="upper-side", source=PLU)
beat(2, "kinetic_words",
     "That's what Plutarch reports. Treat it as a story, not a lab result.",
     text="A story, / *not a lab result*", image="img/alex-bust.jpg", style="replace", source=PLU)
beat(2, "viral_podcast",
     "The body is embalmed and laid in a coffin of hammered gold, shaped to fit him.",
     photo="img/catafalque.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="cinema-impact",
     text="A coffin of *hammered gold*", text_position="lower", source=f"{DIO}; {WT}")
beat(2, "viral_podcast",
     "Where should it go? Some sources say Alexander wanted to rest at Siwa, a desert oasis in Egypt, at the temple of the god Ammon.",
     photo="img/siwa.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Siwa: *the god Ammon*", text_position="upper-side", source=f"{DIO}; {WT}")
beat(2, "stat_counter",
     "So they build him a funeral carriage. It takes nearly two years, and it's pulled by sixty-four mules, each with a golden crown and golden bells.",
     value="64", label="mules pulling the funeral carriage, each with gold crown and bells", eyebrow="DIODORUS · BOOK 18",
     count_at="sixty-four", color="accent", image="img/catafalque.jpg", source=DIO)
beat(2, "viral_podcast",
     "Crowds pour out of every city to watch it pass. And one man is waiting for it.",
     photo="img/catafalque.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="One man *is waiting*", text_position="lower", retention="open-loop", source=DIO)
beat(2, "name_tag",
     "Ptolemy, Alexander's old general, now ruling Egypt.",
     name="Ptolemy", role="Alexander's general · ruler of Egypt", badge="LATER: KING",
     image="img/ptolemy.jpg", at="Ptolemy,", source=f"{STR}; {WT}")
beat(2, "viral_podcast",
     "He meets the carriage in Syria with an army, and takes the body to Egypt. Strabo says he snatched it from Perdiccas, the rival general bringing it from Babylon.",
     photo="img/ptolemy.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="cinema-impact",
     text="Snatched *in Syria*", text_position="upper-side", source=f"{DIO}; {STR}")
beat(2, "annotate_text",
     "Why risk a war for a corpse? Because in Macedon, burying the old king was the new king's job. Whoever held the body held a claim.",
     eyebrow="WHY THE BODY MATTERED", paper="light",
     text="Burying the old king was the new king's right. Whoever held the body held a claim.",
     marks=[{"phrase": "new king's right", "kind": "highlight", "at": "job."},
            {"phrase": "held a claim", "kind": "underline", "at": "claim."}],
     image="img/ptolemy.jpg", source=f"{WA}; {LS2}")
beat(2, "chapter_progress",
     "Perdiccas marches on Egypt. His own soldiers kill him. Ptolemy has won the body. Now he has to keep it.",
     current=2, title="Next: the golden coffin", label="ENGLISH CONVEY", image="img/alex-map.jpg",
     retention="open-loop", source=STR)

# =============================================================== 3 · THE GOLDEN COFFIN ==========================
beat(3, "chapter_title",
     "Egypt, 321 BC. If you're enjoying this, now's a great moment to subscribe.",
     number=3, total=8, title="The golden *coffin*", kicker="MEMPHIS → ALEXANDRIA", image="img/alex-map.jpg",
     cine_subscribe={"word": "subscribe.", "text": "SUBSCRIBE"}, source=f"{WT}; {STR}")
beat(3, "kinetic_words",
     "Burial number one: Memphis, the old capital of Egypt, according to Pausanias and a Greek marble chronicle.",
     text="Burial 1: / *Memphis*", image="img/ptolemy.jpg", style="replace", source=f"{WT}; {STR}")
beat(3, "viral_podcast",
     "Burial number two: Alexandria, the city Alexander founded himself. Pausanias says the move came under Ptolemy's son.",
     photo="img/pharos.jpg", visual_look="vibrant-hook", motion="pan-left", font_style="cinema-impact",
     text="Burial 2: *Alexandria*", text_position="upper-side", source=f"{WT}; {STR}; {DIO}")
beat(3, "viral_podcast",
     "Burial number three: later, King Ptolemy the Fourth builds a grand mausoleum for his ancestors, and puts Alexander inside.",
     photo="img/alex-map.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Burial 3: *the mausoleum*", text_position="lower", retention="callback", source=f"{STR}; {WT}; {LS1}")
beat(3, "define_term",
     "Its name was the Sema, or the Soma. And soma is the Greek word for body.",
     term="Soma", phonetic="/ˈsoʊmə/", pos="noun, Greek σῶμα",
     definition="'body': the name Strabo gives Alexander's tomb in Alexandria (also called the *Sema*, 'tomb')",
     example="'The Soma is part of the royal palaces.'", eyebrow="THE KEY WORD", highlight_at="body.",
     image="img/alex-map.jpg", source=f"{STR}; {WT}")
beat(3, "but_wait",
     "But that famous gold coffin? It doesn't last.",
     sub="The gold coffin *doesn't last*", at="last.", image="img/catafalque.jpg", retention="open-loop", source=STR)
beat(3, "viral_podcast",
     "A later Ptolemy plunders it. Strabo, who saw Alexandria for himself, says the body now lies in a coffin of glass.",
     photo="img/caesar-tomb.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Gold → *glass*", text_position="lower", source=f"{STR}; {WT}")
beat(3, "kinetic_words",
     "And visitors could get close enough to see him. Even to touch him.",
     text="Close enough / *to touch*", image="img/caesar-tomb.jpg", size=120, retention="open-loop", source=f"{STR}; {CDIO}")

# =============================================================== 4 · THE VISITORS ===============================
beat(4, "chapter_title",
     "And Rome's most powerful men came to look.",
     number=4, total=8, title="The *visitors*", kicker="48 BC – AD 215", image="img/augustus-tomb.jpg")
beat(4, "name_tag",
     "First, Julius Caesar, in 48 BC.",
     name="Julius Caesar", role="Visits the tomb", badge="48 BC",
     image="img/caesar-bust.jpg", at="Caesar,", source=WT)
beat(4, "viral_podcast",
     "Then, after Cleopatra's death in 30 BC, the young Octavian, soon to be Emperor Augustus.",
     photo="img/augustus-cameo.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Octavian · *30 BC*", text_position="upper-side", source=f"{SUE}; {CDIO}")
beat(4, "viral_podcast",
     "He has the coffin brought out, lays a golden crown on it, and scatters flowers.",
     photo="img/augustus-tomb.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="A golden *crown*", text_position="lower", source=SUE)
beat(4, "viral_podcast",
     "Then he touches the body. And, says the historian Cassius Dio, a piece of the nose breaks off.",
     photo="img/augustus-tomb.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="A piece of *the nose*", text_position="upper-side", retention="callback",
     sfx=[{"type": "vine-boom", "word": "off."}], source=CDIO)
beat(4, "annotate_text",
     "Asked if he'd also like to see the Ptolemies, Egypt's dead kings, he replies: I wished to see a king, not corpses.",
     eyebrow="AUGUSTUS AT THE TOMB · 30 BC", paper="light",
     text="\"I wished to see a king, not corpses.\"",
     marks=[{"phrase": "a king", "kind": "highlight", "at": "king,"},
            {"phrase": "not corpses", "kind": "underline", "at": "corpses."}],
     image="img/augustus-tomb.jpg", source=f"{SUE}; {CDIO}")
beat(4, "viral_podcast",
     "Next, Caligula. According to Suetonius, he sometimes wore Alexander's breastplate, which he'd taken from the coffin.",
     photo="img/caligula-coin.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Caligula: *the breastplate*", text_position="lower", source=SUE)
beat(4, "kinetic_words",
     "Around AD 200, Emperor Septimius Severus locks the tomb, so that no one can view the body again.",
     text="Locked · / *c. AD 200*", image="img/severus-family.jpg", style="replace", source=CDIO)
beat(4, "viral_podcast",
     "In 215, his son Caracalla visits anyway. He takes off his purple robe, his jeweled rings and his belt, and leaves them on the tomb.",
     photo="img/caracalla.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Caracalla · *AD 215*", text_position="lower", source=HER)
beat(4, "but_wait",
     "But after Caracalla, the record goes quiet. Descriptions get rare, and vague.",
     sub="The record *goes quiet*", at="vague.", image="img/caracalla.jpg", retention="open-loop", source=f"{WT}; {LS2}")

# =============================================================== 5 · THE VANISHING ==============================
beat(5, "chapter_title",
     "Fast-forward less than two centuries, to around the year 400.",
     number=5, total=8, title="The *vanishing*", kicker="c. AD 400", image="img/sisoes.jpg")
beat(5, "viral_podcast",
     "In a sermon, the preacher John Chrysostom asks his listeners a question.",
     photo="img/sisoes.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="John *Chrysostom*", text_position="upper-side", source=CHR)
beat(5, "annotate_text",
     "Where is the tomb of Alexander? Show it me. His tomb even his own people know not.",
     eyebrow="JOHN CHRYSOSTOM · HOMILY 26", paper="light",
     text="\"Where is the tomb of Alexander? Show it me... his tomb even his own people know not.\"",
     marks=[{"phrase": "Where is the tomb", "kind": "highlight", "at": "Alexander?"},
            {"phrase": "know not", "kind": "underline", "at": "not."}],
     image="img/sisoes.jpg", retention="callback", source=CHR)
beat(5, "viral_podcast",
     "He's making a point: Christian saints are honored, pagan kings forgotten. But it suggests the tomb was no longer a famous landmark.",
     photo="img/sisoes.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="No longer *famous*", text_position="lower", source=f"{CHR}; {LS2}")
beat(5, "viral_podcast",
     "Centuries later, visitors are still shown a small chapel-like building in Alexandria, said to hold Alexander's body. Leo Africanus saw crowds bringing gifts.",
     photo="img/canopic.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="A small *chapel*", text_position="upper-side", source=WT)
beat(5, "stat_counter",
     "Since the 1800s, Egypt has officially recognised more than a hundred and forty searches for the tomb.",
     value="140", label="search attempts officially recognised by Egypt (and counting)", eyebrow="THE HUNT",
     count_at="forty", color="danger", image="img/alex-map.jpg", source=WT)
beat(5, "chapter_progress",
     "They keep coming back to the same few places. Four suspects, and one of them isn't even in Egypt.",
     current=5, title="Next: the suspects", label="ENGLISH CONVEY", image="img/nabi-daniel.jpg",
     retention="open-loop", source=f"{WT}; {LS2}")

# =============================================================== 6 · THE SUSPECTS ===============================
beat(6, "chapter_title",
     "Suspect number one is in the middle of Alexandria.",
     number=6, total=8, title="The *suspects*", kicker="FOUR PLACES", image="img/nabi-daniel.jpg")
beat(6, "viral_podcast",
     "The Nabi Daniel Mosque. In 1850, a man named Ambroise Schilizzi announced he'd discovered Alexander's mummy and tomb inside it.",
     photo="img/nabi-daniel.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="1: *Nabi Daniel*", text_position="upper-side", source=WT)
beat(6, "viral_podcast",
     "In 1879, a stoneworker broke into a vaulted chamber in the basement. The entrance was walled up, and he was told to keep quiet.",
     photo="img/nabi-daniel.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Walled *up*", text_position="lower", sfx=[{"type": "vinyl-stop", "word": "quiet."}], source=WT)
beat(6, "kinetic_words",
     "In 1888, Heinrich Schliemann, the man who dug up Troy, asked to excavate there. He was refused.",
     text="Schliemann, 1888: / *refused*", image="img/nabi-daniel.jpg", style="replace", source=WT)
beat(6, "viral_podcast",
     "Suspect number two: Siwa, the oasis Alexander wanted. In 1995, Greek archaeologist Liana Souvaltzi announced she'd found his tomb there.",
     photo="img/siwa.jpg", visual_look="vibrant-hook", motion="pan-left", font_style="cinema-impact",
     text="2: *Siwa*", text_position="lower", retention="callback", source=f"{BS}; {WT}")
beat(6, "viral_podcast",
     "A team from Greece's culture ministry visited, and said it wasn't even clear the building was a tomb. The tablets looked Roman.",
     photo="img/siwa.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Not even *a tomb*?", text_position="upper-side", source=BS)
beat(6, "true_false",
     "True or false: in 2014, archaeologists in Greece found a giant tomb from Alexander's time, built for Alexander. Three, two, one... False.",
     statement="The giant Amphipolis tomb (2014) was *built for Alexander*", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="Its excavators linked it to his friend *Hephaestion*.", image="img/kasta.jpg",
     retention="payoff", source=WT)
beat(6, "viral_podcast",
     "That's suspect number three, at Amphipolis. Some hoped it was his. The excavation team argued it honored his best friend, Hephaestion.",
     photo="img/kasta.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="3: *Amphipolis*", text_position="lower", source=WT)
beat(6, "annotate_text",
     "Cambridge historian Paul Cartledge thinks the old royal quarter now lies under the sea. Unless a coffin preserved the body, he says, it will never be found. His guess? A shark.",
     eyebrow="PAUL CARTLEDGE · LIVE SCIENCE, 2025", paper="light",
     text="\"My guess is that his body could've been eaten by a shark.\"",
     marks=[{"phrase": "eaten by a shark", "kind": "highlight", "at": "shark."}],
     image="img/corniche.jpg", source=LS2)
beat(6, "but_wait",
     "But suspect number four is the strangest. It's an Italian city, more than a thousand miles away.",
     sub="Suspect 4: *not in Egypt*", at="away.", image="img/stmark-mosaic.jpg", retention="open-loop", source=SMR)

# =============================================================== 7 · VENICE =====================================
beat(7, "chapter_title",
     "Venice. To get there, we need a saint.",
     number=7, total=8, title="The *Venice* theory", kicker="AD 828", image="img/stmark-mosaic.jpg")
beat(7, "viral_podcast",
     "Saint Mark, who wrote one of the Gospels, was buried in Alexandria too. His shrine was a famous church in the city.",
     photo="img/stmark-altar.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Saint Mark · *Alexandria*", text_position="upper-side", source=SMR)
beat(7, "stat_counter",
     "In the year 828, two Venetian merchants took his body from Alexandria and shipped it home.",
     value="828", label="AD: two Venetian merchants take St Mark's body to Venice", eyebrow="THE TRANSLATIO",
     count_at="828,", color="accent", image="img/stmark-mosaic.jpg", source=SMR)
beat(7, "viral_podcast",
     "The Venetian legend says they hid it in a basket under pork, so Muslim customs officers wouldn't look inside. It's on the front of St Mark's Basilica, in mosaic.",
     photo="img/stmark-mosaic.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Hidden *under pork*", text_position="upper-side", sfx=[{"type": "vine-boom", "word": "pork,"}], source=SMR)
beat(7, "viral_podcast",
     "Now the twist. Historian Andrew Chugg argues that the body in that church may not have been Mark's at all.",
     photo="img/stmark-altar.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Not *Mark's*?", text_position="lower", retention="payoff", source=WT)
beat(7, "kinetic_words",
     "His idea: around the time pagan worship was banned, Alexander's remains were quietly rebranded as Saint Mark's, to save them.",
     text="Alexander, / *rebranded as Saint Mark*?", image="img/stmark-altar.jpg", style="replace", source=WT)
beat(7, "viral_podcast",
     "His clue is a stone coffin. When Napoleon's army took Alexandria, they found a huge sarcophagus in a mosque, drilled with holes and used as a bath.",
     photo="img/nectanebo-hole.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="A *bath*", text_position="lower", source=NEC)
beat(7, "viral_podcast",
     "Local people told the British it was Alexander's tomb. It went to the British Museum, where it still is.",
     photo="img/nectanebo.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="cinema-impact",
     text="'Alexander's *tomb*'", text_position="upper-side", source=NEC)
beat(7, "name_tag",
     "Once hieroglyphs could be read, the name on it turned out to be Nectanebo the Second, Egypt's last native pharaoh, who never used it.",
     name="Nectanebo II", role="Egypt's last native pharaoh", badge="NEVER USED",
     image="img/nectanebo.jpg", at="Nectanebo", source=NEC)
beat(7, "viral_podcast",
     "Chugg's argument: a carved block from a Macedonian-style tomb, found in the foundations of St Mark's in 1960, fits that sarcophagus exactly.",
     photo="img/stmark-crypt.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="A block in *Venice*", text_position="upper-side", source=f"{WT}; {NEC}")
beat(7, "kinetic_words",
     "So, could Alexander be in Venice? It's a theory, not a finding. Nothing has proved those bones are his.",
     text="A theory, / *not a finding*", image="img/stmark-altar.jpg", style="replace", source=WT)
beat(7, "chapter_progress",
     "Which brings us back to Egypt, and to that park.",
     current=7, title="Next: the park", label="ENGLISH CONVEY", image="img/shallalat.jpg",
     retention="open-loop", source=LS1)

# =============================================================== 8 · THE PARK ===================================
beat(8, "chapter_title",
     "Shallalat Gardens, Alexandria. A public park, right where the royal quarter once stood.",
     number=8, total=8, title="The *park*", kicker="ALEXANDRIA · 2026", image="img/shallalat.jpg", source=f"{LS1}; {LS2}")
beat(8, "name_tag",
     "Greek archaeologist Calliope Limneos-Papakosta has been digging here for nearly twenty years.",
     name="Calliope Limneos-Papakosta", role="Archaeologist · Hellenic Research Institute", badge="20 YEARS",
     image="img/shallalat2.jpg", at="Limneos-Papakosta", source=f"{LS1}; {GR}")
beat(8, "viral_podcast",
     "In 2009, on the last day of the season, her team found a statue that may show Alexander.",
     photo="img/shallalat2.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="2009: *a statue*", text_position="upper-side", source=f"{LS2}; {LS1}")
beat(8, "viral_podcast",
     "In November 2026, Egypt's antiquities ministry announced what else they'd found: the foundations of a massive stone building.",
     photo="img/shallalat.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Massive *foundations*", text_position="lower", source=f"{GR}; {WT}")
beat(8, "stat_counter",
     "It's forty-one metres by thirty-seven, fastened with iron clamps, with an empty room at its heart she believes was the burial chamber.",
     value="41", label="metres long (× 37 m), walls surviving about 2 m high", eyebrow="SHALLALAT GARDENS",
     count_at="forty-one", color="accent", image="img/shallalat.jpg", source=f"{LS1}; {GR}")
beat(8, "viral_podcast",
     "And coins and pottery under the foundations date it to the reign of Ptolemy the Fourth.",
     photo="img/alex-map.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Ptolemy *IV*", text_position="upper-side", retention="callback", source=LS1)
beat(8, "kinetic_words",
     "Remember him? The king who built the Sema.",
     text="The king who / *built the Sema*", image="img/alex-map.jpg", cine_transition="punch", retention="payoff", source=f"{LS1}; {STR}")
beat(8, "viral_podcast",
     "Her verdict: this is Alexander's mausoleum. One scholar, Robert Bianchi, calls it a very strong case.",
     photo="img/shallalat2.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="'A very *strong case*'", text_position="lower", source=LS1)
beat(8, "kinetic_words",
     "But there's no body, and no inscription with his name. Egypt's officials say the identification still needs investigation.",
     text="No body. / *No name.*", image="img/shallalat.jpg", style="replace", source=f"{GR}; {WT}; {LS1}")
beat(8, "viral_podcast",
     "Andrew Chugg isn't convinced it's a tomb yet, though he calls it a tremendous find from among the palaces.",
     photo="img/canopic.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="'A *tremendous* find'", text_position="lower", source=LS1)
beat(8, "kinetic_words",
     "So, the suspects: a mosque in Alexandria, an oasis in the desert, a hill in Greece, and a church in Venice. And now, a park.",
     text="Mosque · Oasis · Hill · Church / *and now a park*", image="img/alex-mosaic.jpg", size=110, retention="payoff", source=f"{LS2}; {WT}")
beat(8, "kinetic_words",
     "About sixteen hundred years after Chrysostom asked, we still can't show it.",
     text="Where is the tomb? / *Still unknown*", image="img/sisoes.jpg", style="replace", retention="callback", source=f"{CHR}; {WT}")
beat(8, "chapter_overview",
     "So: a heist, a golden coffin, a broken nose, a vanishing, four suspects, and a park. That's the story.",
     mode="complete", title="The *whole* story", eyebrow="ENGLISH CONVEY · ALEXANDER",
     reveal_words=["heist,", "coffin,", "nose,", "vanishing,", "suspects,", "park."])
beat(8, "question_hook",
     "Tell me in the comments: where do you think he is? Alexandria, Siwa, or Venice?",
     question="Where is he? *Alexandria, Siwa, or Venice*?", options=["Alexandria", "Siwa", "Venice"], guess_seconds=0,
     image="img/alex-bust.jpg", retention="comment-question")
beat(8, "end_screen",
     "And for another story of rulers who went too far, watch how coffee got banned, again and again.",
     question="Next: *when coffee was banned*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "Banned & Backfired: Coffee", "image": "img/canopic.jpg"}],
     image="img/pharos.jpg", retention="tease")
