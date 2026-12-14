# -*- coding: utf-8 -*-
"""The Crossword That Almost Gave Away D-Day (English Convey) — SOURCE OF THE NARRATION.

Native English script. Facts: only C1–C30 of ../FACT-AUDIT.md (every one opened and checked on 2026-12-14).
One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · MAY 1944", "short": "Cold open", "image": "img/dd-jaws.jpg"},
    {"title": "A PUZZLE FOR CHRISTMAS", "short": "1913", "image": "img/xw-first.jpg"},
    {"title": "THE CRAZE", "short": "1924", "image": "img/xw-judge-1924.jpg"},
    {"title": "THE CRYPTIC TWIST", "short": "Britain", "image": "img/tel-fleet-1882.jpg"},
    {"title": "TWELVE MINUTES", "short": "Bletchley", "image": "img/bp-mansion.jpg"},
    {"title": "FIVE ANSWERS", "short": "D-Day", "image": "img/dd-mulberry.jpg"},
    {"title": "THE REAL LEAK", "short": "1984", "image": "img/dd-training.jpg"},
    {"title": "THE PUZZLE TODAY", "short": "Today", "image": "img/xw-subway.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


WXW = "Wikipedia: Crossword (history section)"
WYN = "Wikipedia: Arthur Wynne"
SM13 = "Smithsonian (Daugherty, 16 Dec 2013): What's a 9-letter word for a 100-year-old puzzle?"
SM19 = "Smithsonian (14 Nov 2019): How the crossword became an American pastime"
SM22 = "Smithsonian / Zócalo (Mansky, 4 Apr 2022): A century before Wordle, crossword mania swept the country"
FAR = "Wikipedia: Margaret Farrar"
SS = "Wikipedia: Simon & Schuster"
NYT = "Wikipedia: The New York Times crossword"
DAWE = "Wikipedia: Leonard Dawe"
DDW = "Wikipedia: D-Day Daily Telegraph crossword security alarm"
BH = "British Heritage (16 Nov 2026): the D-Day codenames in the Telegraph crossword (Cornelius Ryan papers, Ohio University)"
SMITH = "Michael Smith, 'How the Telegraph put one across Hitler', Finest Hour 101 (International Churchill Society)"
GALE = "The Gale Review (27 Jan 2016): the Daily Telegraph's crossword challenge"
BP = "Wikipedia: Bletchley Park (recruitment)"
SKY = "Sky HISTORY (2026): Were D-Day secrets leaked in a newspaper crossword puzzle?"
DAY = "AnyTopic (13 Dec 2026): the first crossword ran 21 Dec 1913; Crossword Puzzle Day"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "England, May the second, 1944. The Daily Telegraph crossword: seventeen across, One of the U.S. Four letters.",
     photo="img/tel-fleet-1882.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="2 May *1944*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.5}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "England,", "text": "ENGLAND.", "size": 150, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=f"{BH}; {DDW}")
beat(1, "kinetic_words",
     "The answer is Utah. Harmless. Except Utah is also the secret codename for a beach in Normandy.",
     text="UTAH = / a *secret beach*", image="img/dd-utah.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "Normandy."}], source=f"{DDW}; {BH}")
beat(1, "viral_podcast",
     "Within a month, the answers include Omaha, Overlord, Mulberry and Neptune. All D-Day secrets.",
     photo="img/dd-jaws.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Omaha · Overlord · *Mulberry* · Neptune", text_position="lower", retention="hook-evidence",
     source=f"{DDW}; {BH}")
beat(1, "kinetic_words",
     "And the headmaster behind the crossword gets a visit from MI5.",
     text="Then: / *MI5*", image="img/tel-fleet-today.jpg", style="replace",
     sfx=[{"type": "vinyl-stop", "word": "MI5."}], source=f"{BH}; {DAWE}")
beat(1, "viral_podcast",
     "Was he a spy? Stay to the end, because forty years later, someone came forward with the answer. (pause)",
     photo="img/strand-memorial.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="40 years later: *the answer*", text_position="upper-side", retention="payoff-promise",
     cine_tease="came forward", source=f"{DDW}; {SKY}")
beat(1, "question_hook",
     "So how did a crossword nearly give away D-Day?",
     question="How did a crossword nearly *give away D-Day*?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/dd-lci.jpg", retention="question")
beat(1, "chapter_overview",
     "Here's the route: a Christmas puzzle, a craze, a cryptic twist, a secret test, five answers, and the leak.",
     mode="overview", title="The *route*", eyebrow="ENGLISH CONVEY · THE D-DAY CROSSWORD",
     reveal_words=["puzzle,", "craze,", "twist,", "test,", "answers,", "leak."])

# =============================================================== 2 · A PUZZLE FOR CHRISTMAS =====================
beat(2, "chapter_title",
     "To understand how, we need to go back to New York, and a newspaper page called Fun.",
     number=2, total=8, title="A puzzle for *Christmas*", kicker="NEW YORK · 1913", subtitle="The first crossword",
     image="img/xw-first.jpg")
beat(2, "viral_podcast",
     "December the twenty-first, 1913. The New York World is putting together the Christmas edition of its puzzle page.",
     photo="img/nyw-cover.jpg", visual_look="warm-essay", motion="zoom-in", font_style="editorial-essay",
     text="21 December *1913*", text_position="upper-side", source=f"{SM19}; {WYN}; {DAY}")
beat(2, "name_tag",
     "The man in charge is Arthur Wynne, a journalist from Liverpool, England, who once played violin in the Pittsburgh Symphony.",
     name="Arthur Wynne", role="Journalist and puzzle editor · 1871–1945", badge="1913",
     image="img/xw-first.jpg", at="Wynne,", source=WYN)
beat(2, "viral_podcast",
     "He draws a diamond of empty boxes, with numbered clues, and the word FUN already filled in. He calls it a Word-Cross.",
     photo="img/xw-first.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="The *Word-Cross*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 30, "z": 1.4}, "to": {"x": 50, "y": 45, "z": 1.1}}, source=f"{WYN}; {SM19}")
beat(2, "kinetic_words",
     "Within weeks, the name flips to Cross-Word, reportedly because of a typesetting mix-up. And it sticks.",
     text="Word-Cross → / *Cross-Word*", image="img/xw-first.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "sticks."}], source=f"{SM13}; {WXW}")
beat(2, "stat_counter",
     "Readers love it. By 1915, Wynne says they're sending in about twenty-five new puzzles every day.",
     value="25", label="puzzles a day sent in by readers (Wynne, 1915)", eyebrow="THE FIRST FANS",
     count_at="twenty-five", color="accent", image="img/nyw-cover.jpg", source=SM22)
beat(2, "viral_podcast",
     "Some can't even be solved. So a young secretary, Margaret Petherbridge, is told to help, and starts actually testing them.",
     photo="img/p-petherbridge.jpg", visual_look="warm-essay", motion="zoom-in", font_style="editorial-essay",
     text="Margaret *Petherbridge*", text_position="lower", source=FAR)
beat(2, "but_wait",
     "For ten years, the crossword is basically one newspaper's little game. Then, in 1924, it explodes.",
     sub="1924: it *explodes*", at="explodes.", image="img/xw-judge-1924.jpg", retention="open-loop")

# =============================================================== 3 · THE CRAZE ==================================
beat(3, "chapter_title",
     "And it all starts with somebody's aunt.",
     number=3, total=8, title="The *craze*", kicker="AMERICA · 1924", subtitle="A book, a pencil, a panic",
     image="img/xw-judge-1924.jpg")
beat(3, "viral_podcast",
     "Richard Simon's aunt loves the World's crosswords, and asks if there's a book of them. There isn't.",
     photo="img/xw-judge-1924.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="'Is there *a book*?'", text_position="upper-side", source=f"{SS}; {SM19}")
beat(3, "viral_podcast",
     "So Simon and his partner, Max Schuster, make one. It's the very first book their new company publishes.",
     photo="img/xw-mcleran.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Book *number one*", text_position="lower", source=f"{SS}; {FAR}")
beat(3, "stat_counter",
     "They're so nervous, they print just three thousand six hundred copies, leave their name off, and attach a pencil to every one.",
     value="3,600", label="copies of the first crossword book, 1924 (with a free pencil)", eyebrow="A NERVOUS START",
     count_at="hundred", color="accent", image="img/xw-judge-1924.jpg", source=f"{SM13}; {SM19}")
beat(3, "viral_podcast",
     "It's a smash. And the company becomes Simon and Schuster, one of America's biggest publishers.",
     photo="img/xw-mcleran.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="viral-sans",
     text="A *smash hit*", text_position="upper-side", source=SM22)
beat(3, "viral_podcast",
     "Now America goes crossword crazy. Dictionary sales boom, and the Baltimore and Ohio Railroad puts dictionaries on its trains.",
     photo="img/xw-fanatic.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Dictionaries *on trains*", text_position="lower", source=f"{SM13}; {SM22}")
beat(3, "kinetic_words",
     "One library in Los Angeles reportedly limits fans to five minutes each with its dictionaries.",
     text="5 minutes / *per dictionary*", image="img/xw-fanatic.jpg", style="replace", source=SM13)
beat(3, "annotate_text",
     "Not everyone's a fan. A New York Times editorial calls it a sinful waste, and a primitive form of mental exercise.",
     eyebrow="THE NEW YORK TIMES · 1924", paper="light",
     text="…sinful waste in the utterly futile finding of words… a primitive form of mental exercise…",
     marks=[{"phrase": "sinful waste", "kind": "highlight", "at": "sinful"},
            {"phrase": "primitive form of mental exercise", "kind": "underline", "at": "primitive"}],
     image="img/xw-judge-1924.jpg", source=WXW)
beat(3, "kinetic_words",
     "In London, The Times calls the American craze An Enslaved America.",
     text="'An *Enslaved* / America'", image="img/xw-fanatic.jpg", size=140, cine_transition="flash",
     sfx=[{"type": "vine-boom", "word": "Enslaved"}], source=f"{SM13}; {SM19}")
beat(3, "viral_podcast",
     "And in 1925, the New York Times predicts the craze is dying out fast. In a few months, it says, it'll be forgotten.",
     photo="img/xw-mcleran.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="'It will be *forgotten*'", text_position="upper-side", source=WXW)
beat(3, "true_false",
     "So, true or false: the New York Times later started a crossword of its own? Three, two, one... True.",
     statement="The Times later started *its own* crossword", verdict="true", verdict_at="True.",
     guess_seconds=3, explanation="But it took *seventeen more years*, and a war.", image="img/xw-subway.jpg",
     retention="payoff", source=NYT)
beat(3, "viral_podcast",
     "It held out until Pearl Harbor. In December 1941, an editor wrote that readers might need something to do during the blackouts.",
     photo="img/ph-attack.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Something for *the blackouts*", text_position="upper-side", source=NYT)
beat(3, "kinetic_words",
     "The Times crossword began in February 1942. Its first editor? Margaret Petherbridge, now Margaret Farrar.",
     text="Editor: / *Margaret Farrar*", image="img/p-petherbridge.jpg", style="replace", cine_transition="punch",
     retention="callback", source=f"{NYT}; {FAR}")
beat(3, "kinetic_words",
     "But by then, Britain had its own crossword. And it had turned into something much more devious.",
     text="Something more / *devious*", image="img/tel-fleet-1882.jpg", style="replace", cine_transition="punch",
     retention="open-loop")

# =============================================================== 4 · THE CRYPTIC TWIST =========================
beat(4, "chapter_title",
     "The crossword reached British newspapers in 1924. And the British made it sneakier.",
     number=4, total=8, title="The cryptic *twist*", kicker="LONDON · 1925", subtitle="The Daily Telegraph puzzle",
     image="img/tel-fleet-1882.jpg", source=WXW)
beat(4, "define_term",
     "In a cryptic crossword, each clue is a little riddle: part definition, part wordplay.",
     term="cryptic crossword", phonetic="/ˈkrɪptɪk ˈkrɒswɜːd/", pos="noun",
     definition="a crossword where each clue hides *a riddle*: a definition plus wordplay",
     example="the British style, made popular in the 1920s", eyebrow="THE KEY WORD", highlight_at="riddle:",
     image="img/tel-fleet-1882.jpg", source=f"{WXW}; {DAWE}")
beat(4, "viral_podcast",
     "On the thirtieth of July, 1925, the Daily Telegraph prints its very first crossword. It's set by a schoolteacher.",
     photo="img/tel-fleet-1882.jpg", visual_look="warm-essay", motion="zoom-in", font_style="editorial-essay",
     text="30 July *1925*", text_position="upper-side", source=DAWE)
beat(4, "name_tag",
     "His name is Leonard Dawe. He teaches science, and he'll become headmaster of Strand School, in south London.",
     name="Leonard Dawe", role="Headmaster and crossword setter · 1889–1963", badge="1925",
     image="img/strand-memorial.jpg", at="Dawe.", source=f"{DAWE}; {BH}")
beat(4, "viral_podcast",
     "He once played football for England's amateur team, wearing his glasses on the pitch.",
     photo="img/tel-fleet-today.jpg", visual_look="noir-doc", motion="pan-left", font_style="viral-sans",
     text="England, *in glasses*", text_position="lower", source=DAWE)
beat(4, "kinetic_words",
     "At school, they call him Moneybags, because his initials, L S D, were the old shorthand for pounds, shillings and pence.",
     text="L.S.D. = / *Moneybags*", image="img/strand-memorial.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "Moneybags,"}], source=DAWE)
beat(4, "viral_podcast",
     "He shares the job with another teacher, Melville Jones. They take turns, and they usually work weeks ahead. Remember that.",
     photo="img/tel-fleet-1882.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Made *weeks ahead*", text_position="upper-side", retention="open-loop", source=BH)
beat(4, "chapter_progress",
     "Then the war comes. And some very serious people start reading the crossword very closely.",
     current=4, title="Next: the twelve-minute test", label="ENGLISH CONVEY", image="img/bp-mansion.jpg",
     retention="open-loop")

# =============================================================== 5 · TWELVE MINUTES =============================
beat(5, "chapter_title",
     "Twelve minutes. That's the test. And if you're enjoying this story, now's a great moment to subscribe.",
     number=5, total=8, title="Twelve *minutes*", kicker="FLEET STREET · JANUARY 1942", image="img/bp-mansion.jpg",
     cine_subscribe={"word": "subscribe.", "text": "SUBSCRIBE"})
beat(5, "viral_podcast",
     "By late 1941, Britain's codebreakers at Bletchley Park are desperate for more people to help break German codes.",
     photo="img/bp-mansion.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Bletchley Park: *need people*", text_position="upper-side", source=f"{SMITH}; {BP}")
beat(5, "viral_podcast",
     "Meanwhile, a man named Gavin says the Telegraph crossword can't be solved in under twelve minutes. He puts up a hundred pounds.",
     photo="img/enigma.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="£100 says: *not in 12 minutes*", text_position="lower", source=GALE)
beat(5, "stat_counter",
     "So in January 1942, about two dozen people sit down in the paper's Fleet Street newsroom. One unseen puzzle. Twelve minutes.",
     value="12", label="minutes to solve an unseen Telegraph crossword, January 1942", eyebrow="THE CHALLENGE",
     count_at="Twelve", color="accent", image="img/tel-fleet-1882.jpg", source=f"{GALE}; {SMITH}")
beat(5, "viral_podcast",
     "Five finish in time. The very fastest, in just over six minutes, has spelled a word wrong, and is disqualified.",
     photo="img/tel-fleet-today.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="6 minutes… *disqualified*", text_position="upper-side", source=f"{SMITH}; {GALE}")
beat(5, "name_tag",
     "One man, Stanley Sedgewick, misses by a single word.",
     name="Stanley Sedgewick", role="Crossword fan · Bletchley Park recruit", badge="1942",
     image="img/bp-hut6.jpg", at="Sedgewick,", source=SMITH)
beat(5, "viral_podcast",
     "Weeks later, he gets a letter marked Confidential, inviting him to come in, on a matter of national importance.",
     photo="img/bp-hut6.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="'A matter of *national importance*'", text_position="upper-side", cine_tease="Confidential,",
     retention="open-loop", source=f"{SMITH}; {GALE}")
beat(5, "annotate_text",
     "He later remembered being told that chaps with twisted brains like his might suit a particular type of work.",
     eyebrow="STANLEY SEDGEWICK, REMEMBERING 1942", paper="light",
     text="…chaps with twisted brains like mine might be suitable for a particular type of work as a contribution to the war effort.",
     marks=[{"phrase": "twisted brains", "kind": "highlight", "at": "twisted"},
            {"phrase": "particular type of work", "kind": "underline", "at": "particular"}],
     image="img/bp-bombe.jpg", source=SMITH)
beat(5, "viral_podcast",
     "He was sent to Bletchley Park, to work on German weather codes. Those codes helped break into the Enigma of the German navy.",
     photo="img/enigma.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Weather codes → *Enigma*", text_position="lower", source=SMITH)
beat(5, "viral_podcast",
     "But the crossword had already caused a very different kind of alarm. In August 1942, just before the raid on Dieppe, in France, one answer was: Dieppe.",
     photo="img/dieppe.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Answer: *DIEPPE*", text_position="upper-side", source=f"{DAWE}; {DDW}")
beat(5, "kinetic_words",
     "The raid was a disaster. Investigators looked hard at the crossword, and decided it was a remarkable coincidence.",
     text="'A remarkable / *coincidence*'", image="img/dieppe.jpg", style="replace", source=f"{DDW}; {SKY}")
beat(5, "but_wait",
     "A coincidence. Once. But two years later, it happens again. And again. And again.",
     sub="Again. And *again*.", at="again.", image="img/dd-training.jpg", retention="open-loop")

# =============================================================== 6 · FIVE ANSWERS ===============================
beat(6, "chapter_title",
     "Spring 1944. Southern England is packed with soldiers, waiting to invade France.",
     number=6, total=8, title="Five *answers*", kicker="ENGLAND · MAY 1944", image="img/dd-training.jpg")
beat(6, "viral_podcast",
     "The plan is called Operation Overlord. Its codenames are some of the most closely guarded secrets of the war.",
     photo="img/dd-shaef.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Operation *Overlord*", text_position="upper-side", source=f"{SKY}; {DDW}")
beat(6, "viral_podcast",
     "Each landing beach has a codename: Utah, Omaha, Gold, Juno and Sword.",
     photo="img/dd-force.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Utah · Omaha · Gold · Juno · *Sword*", text_position="lower", source=DDW)
beat(6, "viral_podcast",
     "Gold, Juno and Sword had already turned up in the Telegraph crossword. But those are ordinary crossword words.",
     photo="img/dd-force.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Ordinary words… *so far*", text_position="upper-side", source=DDW)
beat(6, "kinetic_words",
     "Then, May the second: One of the U.S. Answer: Utah.",
     text="2 May: / *UTAH*", image="img/dd-utah.jpg", size=150, cine_transition="cut",
     sfx=[{"type": "vine-boom", "word": "Utah."}], retention="callback", source=f"{DDW}; {BH}")
beat(6, "kinetic_words",
     "May the twenty-second: Red Indian on the Missouri. Answer: Omaha.",
     text="22 May: / *OMAHA*", image="img/dd-jaws.jpg", size=150, cine_transition="cut", source=f"{DDW}; {BH}")
beat(6, "viral_podcast",
     "May the twenty-seventh: a clue about a big-wig. The answer is Overlord, the name of the whole operation.",
     photo="img/dd-shaef.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="27 May: *OVERLORD*", text_position="upper-side", source=f"{DDW}; {BH}")
beat(6, "define_term",
     "May the thirtieth: This bush is a centre of nursery revolutions. Answer: Mulberry, the codename for the artificial harbours.",
     term="Mulberry", phonetic="/ˈmʌlbəri/", pos="codename · 30 May 1944",
     definition="the D-Day *artificial harbours*, towed across the Channel", example="the clue: 'This bush is a centre of nursery revolutions'",
     eyebrow="ANSWER, 30 MAY", highlight_at="Mulberry,", image="img/dd-mulberry.jpg", source=f"{DDW}; {BH}")
beat(6, "viral_podcast",
     "And June the first: Britannia and he hold to the same thing. Answer: Neptune, the codename for the naval assault.",
     photo="img/dd-lci.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="1 June: *NEPTUNE*", text_position="lower", source=f"{DDW}; {BH}")
beat(6, "stat_counter",
     "Five secret codenames, in about a month. And the invasion is only days away.",
     value="5", label="D-Day codenames in Telegraph crossword answers, 2 May – 1 June 1944", eyebrow="FIVE ANSWERS",
     count_at="Five", color="danger", image="img/dd-lci.jpg", source=f"{DDW}; {BH}")
beat(6, "question_hook",
     "So what do you think it was? A spy, a fluke, or something else? Take a guess.",
     question="Spy, fluke… or *something else*?", options=["A spy", "A fluke", "Something else"],
     guess_seconds=3, image="img/tel-fleet-today.jpg", retention="question")
beat(6, "viral_podcast",
     "MI5 has to check. By Dawe's own account, he comes home from walking his dog, and two men are waiting for him.",
     photo="img/tel-fleet-today.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Two men *waiting*", text_position="upper-side", source=BH)
beat(6, "annotate_text",
     "One asks: Can you tell us why you used the word Overlord? It is not a common word, is it?",
     eyebrow="MI5 TO LEONARD DAWE, 1944 (AS HE RECALLED IT)", paper="light",
     text="Can you tell us why you used the word 'Overlord', it is not a common word, is it?",
     marks=[{"phrase": "Overlord", "kind": "highlight", "at": "Overlord?"},
            {"phrase": "not a common word", "kind": "underline", "at": "common"}],
     image="img/dd-shaef.jpg", source=BH)
beat(6, "viral_podcast",
     "Dawe says he has no idea what the words mean. Jones is questioned too. Later, Dawe joked: they eventually decided not to shoot us after all.",
     photo="img/strand-memorial.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="'Not to *shoot us*'", text_position="lower", source=BH)
beat(6, "kinetic_words",
     "And remember: the puzzles were made weeks ahead. Nobody knew which day each one would run.",
     text="Made weeks ahead. / *No calendar*", image="img/tel-fleet-1882.jpg", style="replace",
     retention="callback", source=BH)
beat(6, "viral_podcast",
     "On the sixth of June, the landings go ahead. And the Germans are taken by surprise.",
     photo="img/dd-jaws.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="6 June 1944: *D-Day*", text_position="upper-side", source=SKY)
beat(6, "but_wait",
     "Officially, it was all a coincidence. But another explanation stayed hidden for forty years.",
     sub="Hidden for *40 years*", at="years.", image="img/strand-memorial.jpg", retention="open-loop")

# =============================================================== 7 · THE REAL LEAK ==============================
beat(7, "chapter_title",
     "1984. For D-Day's fortieth anniversary, the Telegraph tells the crossword story again.",
     number=7, total=8, title="The real *leak*", kicker="1984", image="img/dd-training.jpg",
     retention="callback", source=f"{DDW}; {SKY}")
beat(7, "name_tag",
     "And a reader comes forward. Ronald French, a property manager in Wolverhampton. In 1944, he was fourteen, and a pupil at Dawe's school.",
     name="Ronald French", role="Former Strand School pupil · aged 14 in 1944", badge="1984",
     image="img/strand-memorial.jpg", at="French,", retention="payoff", source=DDW)
beat(7, "viral_podcast",
     "The school had been moved out of London, to Effingham in Surrey. Right next to it was a camp of American and Canadian troops.",
     photo="img/dd-training.jpg", visual_look="noir-doc", motion="pan-left", font_style="cinema-impact",
     text="A camp *next door*", text_position="upper-side", source=f"{DDW}; {DAWE}")
beat(7, "kinetic_words",
     "French said the soldiers talked freely, and the boys picked up the codewords, without knowing what they meant.",
     text="Soldiers talked. / Boys *listened*", image="img/dd-training.jpg", style="replace", source=f"{DDW}; {SKY}")
beat(7, "viral_podcast",
     "And Dawe had a habit. He'd call boys into his study to fill empty crossword grids with words. Then he'd write the clues.",
     photo="img/xw-first.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Boys filled *the grid*", text_position="upper-side", source=DDW)
beat(7, "kinetic_words",
     "So the leak, French said, was a schoolboy. Him.",
     text="The leak: / *a schoolboy*", image="img/strand-memorial.jpg", size=140, cine_transition="flash",
     sfx=[{"type": "vine-boom", "word": "Him."}], retention="payoff", source=f"{DDW}; {SKY}")
beat(7, "viral_podcast",
     "By his account, Dawe was alarmed when he saw the boy's notebook, had it burnt, and made him swear to keep the secret.",
     photo="img/strand-memorial.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="The notebook, *burnt*", text_position="lower", source=DDW)
beat(7, "true_false",
     "So, case closed? True or false: everyone accepts French's story. Three, two, one... False.",
     statement="Everyone accepts *the schoolboy story*", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="It's *one man's memory*, told 40 years later.", image="img/dd-training.jpg",
     retention="payoff", source=f"{SKY}; {DDW}; {BH}")
beat(7, "viral_podcast",
     "Some writers doubt soldiers would say top-secret codenames so freely. And French spoke up forty years later, after Dawe had died. So which story is true?",
     photo="img/dd-lci.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Doubts *remain*", text_position="upper-side", retention="open-loop", source=f"{DDW}; {DAWE}")

# =============================================================== 8 · THE PUZZLE TODAY ===========================
beat(8, "chapter_title",
     "And the crossword itself? Every December the twenty-first is now Crossword Puzzle Day, its birthday.",
     number=8, total=8, title="The puzzle *today*", kicker="21 DECEMBER", image="img/xw-subway.jpg", source=DAY)
beat(8, "viral_podcast",
     "More than a century after Wynne's diamond, millions of people still solve them, on paper and on their phones.",
     photo="img/xw-bryant.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="viral-sans",
     text="Still *everywhere*", text_position="lower", source=SM22)
beat(8, "chapter_overview",
     "So: a Christmas puzzle, a craze, a cryptic twist, a secret test, five answers, and a schoolboy. That's the story.",
     mode="complete", title="The *whole* story", eyebrow="ENGLISH CONVEY · THE D-DAY CROSSWORD",
     reveal_words=["puzzle,", "craze,", "twist,", "test,", "answers,", "schoolboy."])
beat(8, "question_hook",
     "Now tell me in the comments: spy, coincidence, or schoolboy? Which one do you believe?",
     question="Spy, coincidence, or *schoolboy*?", options=["Spy", "Coincidence", "Schoolboy"], guess_seconds=0,
     image="img/xw-first.jpg", retention="comment-question")
beat(8, "end_screen",
     "And for another holiday history twist, watch how Christmas itself was once banned, and how that backfired.",
     question="Next: *Christmas was banned*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "Christmas Was Banned. Here's Why It Backfired.", "image": "img/xw-judge-1924.jpg"}],
     image="img/xw-bryant.jpg", retention="tease")
