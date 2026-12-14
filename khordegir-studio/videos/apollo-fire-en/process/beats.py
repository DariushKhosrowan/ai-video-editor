# -*- coding: utf-8 -*-
"""Apollo 1: The Fire That Got Us to the Moon (English Convey) — SOURCE OF THE NARRATION.

Native English script. Facts: only A1–A40 of ../FACT-AUDIT.md (every one opened and checked on 2026-12-14).
One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · JANUARY 1967", "short": "Cold open", "image": "img/a1-crew.jpg"},
    {"title": "THE LEMON", "short": "1966", "image": "img/a1-prayer.jpg"},
    {"title": "THE REHEARSAL", "short": "Pad 34", "image": "img/a1-pad.jpg"},
    {"title": "FIFTEEN SECONDS", "short": "6:31 pm", "image": "img/a1-cm.jpg"},
    {"title": "WHY PURE OXYGEN?", "short": "The choice", "image": "img/lb7-recovery.jpg"},
    {"title": "TOUGH AND COMPETENT", "short": "Mission Control", "image": "img/kranz.jpg"},
    {"title": "THE NEW DOOR", "short": "1968", "image": "img/a7-launch.jpg"},
    {"title": "THE MOON", "short": "1969", "image": "img/a11-aldrin.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


WA1 = "Wikipedia: Apollo 1 (good article; Apollo 204 Review Board report)"
NASA1 = "NASA: Apollo 1 mission page"
NSSDC = "NASA NSSDCA: The Apollo 1 tragedy"
NASM = "Smithsonian National Air and Space Museum: Apollo 1"
GRI = "Wikipedia: Gus Grissom (Liberty Bell 7)"
BBC = "BBC Future (2019): Apollo in 50 numbers"
A11 = "Wikipedia: Apollo 11 (lunar ascent; items left behind)"
CAT = "NASA History Office (2012): Catalogue of Manmade Material on the Moon"
SMI = "Smithsonian Magazine (19 Jul 2024): Apollo astronauts left flags, boots... on the Moon"
SPO = "SpacePolicyOnline (Dec 2026): 60th anniversary of the Apollo 1 tragedy, Jan 27, 2027"
ART = "NASA Artemis page / AP News (23 Oct 2026): Artemis II flew in April 2026; Artemis IV landing planned for 2028"
MW = "Merriam-Webster: lemon (sense: something unsatisfactory or defective)"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "Florida, January the twenty-seventh, 1967. Three astronauts are strapped into the ship built to take America to the Moon.",
     photo="img/a1-crew.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="27 January *1967*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 40, "z": 1.5}, "to": {"x": 50, "y": 50, "z": 1.05}},
     cine_slam=[{"word": "Florida,", "text": "FLORIDA.", "size": 150, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=f"{WA1}; {NASA1}")
beat(1, "kinetic_words",
     "The rocket has no fuel. It's a rehearsal. Nothing can go wrong.",
     text="No fuel. / *Just a rehearsal*", image="img/a1-pad.jpg", cine_transition="punch", source=WA1)
beat(1, "viral_podcast",
     "At six thirty-one p.m., a voice on the radio: We've got a fire in the cockpit.",
     photo="img/a1-cm.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="'We've got a *fire in the cockpit*'", text_position="lower", retention="hook-evidence",
     sfx=[{"type": "vine-boom", "word": "cockpit."}], source=f"{WA1}; {NASA1}")
beat(1, "kinetic_words",
     "Seconds later, the door that could save them won't open.",
     text="The door / *won't open*", image="img/a1-hatch.jpg", style="replace",
     sfx=[{"type": "vinyl-stop", "word": "open."}], retention="hook-evidence", source=f"{WA1}; {NSSDC}")
beat(1, "viral_podcast",
     "Yet two and a half years later, a piece of their mission reached the Moon. Stay to the end to see what. (pause)",
     photo="img/a11-boot.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="1969: *on the Moon*", text_position="upper-side", retention="payoff-promise",
     cine_tease="Moon.", source=f"{A11}; {CAT}")
beat(1, "question_hook",
     "So how did this fire get us to the Moon?",
     question="How did this fire *get us to the Moon*?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/a11-aldrin.jpg", retention="question")
beat(1, "chapter_overview",
     "Here's the route: a lemon, a rehearsal, fifteen seconds, pure oxygen, two words, a new door, and the Moon.",
     mode="overview", title="The *route*", eyebrow="ENGLISH CONVEY · APOLLO 1",
     reveal_words=["lemon,", "rehearsal,", "seconds,", "oxygen,", "words,", "door,", "Moon."])

# =============================================================== 2 · THE LEMON ==================================
beat(2, "chapter_title",
     "To understand that night, go back to 1966, and a spacecraft its own crew didn't trust.",
     number=2, total=8, title="The *lemon*", kicker="1966", subtitle="A ship full of problems",
     image="img/a1-prayer.jpg")
beat(2, "name_tag",
     "The commander is Gus Grissom, the second American in space, and a veteran of two flights.",
     name="Virgil 'Gus' Grissom", role="Commander · 2nd American in space", badge="1961",
     image="img/lb7-grissom.jpg", at="Grissom,", source=f"{GRI}; {SPO}")
beat(2, "name_tag",
     "Next to him, Ed White. In 1965, he became the first American to walk in space.",
     name="Ed White", role="Senior pilot · first American spacewalk", badge="1965",
     image="img/white-eva.jpg", at="White.", source=f"{SPO}; {WA1}")
beat(2, "name_tag",
     "And Roger Chaffee, a rookie. This would be his first flight.",
     name="Roger Chaffee", role="Pilot · first flight", badge="ROOKIE",
     image="img/chaffee-console.jpg", at="Chaffee,", continues=True, source=f"{WA1}; {SPO}")
beat(2, "viral_podcast",
     "Their ship is bigger and more complex than anything America has flown. And it's full of problems.",
     photo="img/a1-chamber.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Bigger. *More complex*.", text_position="lower", source=WA1)
beat(2, "stat_counter",
     "When it reaches Florida in August 1966, it still needs a hundred and thirteen changes. Then six hundred and twenty-three more are ordered.",
     value="623", label="extra engineering changes ordered after delivery (plus 113 unfinished)", eyebrow="A SHIP STILL BEING BUILT",
     count_at="twenty-three", color="danger", image="img/a1-arrival.jpg", source=WA1)
beat(2, "viral_podcast",
     "The crew worry about one thing above all: nylon netting and Velcro all over the cabin. Stuff that burns.",
     photo="img/a1-sim.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Nylon. Velcro. *Stuff that burns*", text_position="upper-side", source=WA1)
beat(2, "viral_podcast",
     "So they give their manager, Joe Shea, a joke photo: the three of them, heads bowed, praying over a model of the ship.",
     photo="img/a1-prayer.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="A joke *photo*", text_position="lower", source=WA1)
beat(2, "annotate_text",
     "The note on it says: It isn't that we don't trust you, Joe, but this time we've decided to go over your head.",
     eyebrow="THE CREW TO JOE SHEA · AUGUST 1966", paper="light",
     text="It isn't that we don't trust you, Joe, but this time we've decided to go over your head.",
     marks=[{"phrase": "don't trust you", "kind": "highlight", "at": "trust"},
            {"phrase": "go over your head", "kind": "underline", "at": "over"}],
     image="img/a1-prayer.jpg", source=WA1)
beat(2, "viral_podcast",
     "And Grissom is so fed up with a simulator that never matches the real ship, he picks a lemon from a tree at home and hangs it on the simulator.",
     photo="img/a1-sim.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="A lemon *on the simulator*", text_position="upper-side", source=WA1)
beat(2, "define_term",
     "In American English, a lemon is a machine that just doesn't work properly.",
     term="lemon", phonetic="/ˈlɛmən/", pos="noun, informal",
     definition="a car or machine that is *faulty*: it never works properly",
     example="'My new car turned out to be a lemon.'", eyebrow="THE KEY WORD", highlight_at="machine",
     image="img/a1-sim.jpg", source=MW)
beat(2, "chapter_progress",
     "By January 1967, the ship passes its tests. Launch is set for February the twenty-first. One more rehearsal to go.",
     current=2, title="Next: the rehearsal", label="ENGLISH CONVEY", image="img/a1-pad.jpg",
     retention="open-loop", source=f"{WA1}; {NASA1}")

# =============================================================== 3 · THE REHEARSAL ==============================
beat(3, "chapter_title",
     "Friday, January the twenty-seventh, Launch Complex thirty-four. If this story's worth your time, now's a great moment to subscribe.",
     number=3, total=8, title="The *rehearsal*", kicker="PAD 34 · 27 JANUARY 1967", image="img/a1-pad.jpg",
     cine_subscribe={"word": "subscribe.", "text": "SUBSCRIBE"}, source=WA1)
beat(3, "define_term",
     "It's a plugs-out test: can the spacecraft run on its own power, with every ground cable pulled out?",
     term="plugs-out test", phonetic="/plʌɡz aʊt tɛst/", pos="noun",
     definition="a launch rehearsal where the spacecraft runs on *its own power*, unplugged from the ground",
     example="Passing it was essential for the 21 February launch.", eyebrow="THE KEY WORD", highlight_at="power,",
     image="img/a1-pad.jpg", source=WA1)
beat(3, "viral_podcast",
     "No fuel, and the explosive bolts are switched off. So the test isn't classed as hazardous. No fire crew stands by.",
     photo="img/a1-pad.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="'Not hazardous'", text_position="upper-side", source=WA1)
beat(3, "kinetic_words",
     "At one in the afternoon, the three men climb in, wearing full pressure suits.",
     text="1:00 pm / *strapped in*", image="img/a1-crew.jpg", style="replace", source=WA1)
beat(3, "viral_podcast",
     "Grissom notices a strange smell in his oxygen, like sour buttermilk. The count stops for over an hour. It turns out to be harmless.",
     photo="img/a1-sim.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="'Sour *buttermilk*'", text_position="upper-side", source=WA1)
beat(3, "viral_podcast",
     "The hatch is sealed, and the cabin filled with pure oxygen, slightly above normal air pressure.",
     photo="img/a1-chamber.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Sealed. *Pure oxygen*.", text_position="lower", source=f"{WA1}; {NSSDC}")
beat(3, "stat_counter",
     "One hundred percent oxygen. The air you're breathing right now is about twenty-one percent.",
     value="100", label="% oxygen in the cabin (normal air: about 21%)", eyebrow="THE ATMOSPHERE",
     count_at="hundred", color="danger", image="img/a1-chamber.jpg", source=WA1)
beat(3, "annotate_text",
     "The radio keeps breaking up. Grissom snaps: How are we going to get to the Moon if we can't talk between two or three buildings?",
     eyebrow="GUS GRISSOM · 27 JANUARY 1967", paper="light",
     text="How are we going to get to the Moon if we can't talk between two or three buildings?",
     marks=[{"phrase": "get to the Moon", "kind": "highlight", "at": "Moon"},
            {"phrase": "two or three buildings", "kind": "underline", "at": "two"}],
     image="img/a1-crew.jpg", source=WA1)
beat(3, "but_wait",
     "By six thirty, the count holds at ten minutes to go. The crew run through their checklist. Then something changes.",
     sub="6:30 pm: *T-minus 10*", at="changes.", image="img/a1-cm.jpg", retention="open-loop", source=WA1)

# =============================================================== 4 · FIFTEEN SECONDS ============================
beat(4, "chapter_title",
     "Six thirty-one p.m. A brief jump in voltage on the ship's power.",
     number=4, total=8, title="Fifteen *seconds*", kicker="6:31 PM", image="img/a1-cm.jpg", source=WA1)
beat(4, "kinetic_words",
     "Nine seconds later, a shout. Then a voice, most likely Roger Chaffee's: We've got a fire in the cockpit.",
     text="'Fire!'", image="img/a1-fire.jpg", size=150, cine_transition="flash",
     sfx=[{"type": "vine-boom", "word": "cockpit."}], retention="callback", source=f"{WA1}; {NASA1}")
beat(4, "viral_podcast",
     "In pure oxygen, things that barely burn in normal air catch fire easily. Flames race across the cabin.",
     photo="img/a1-fire.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Fire *spreads*", text_position="upper-side", source=WA1)
beat(4, "kinetic_words",
     "On a TV monitor, Ed White is seen reaching for the hatch. The plan: Grissom vents the pressure, White opens the door.",
     text="Vent. / *Then open*", image="img/a1-hatch-drawing.jpg", style="replace", source=WA1)
beat(4, "viral_podcast",
     "But the vent valve is on the left, behind the flames. And the fire heats the gas so fast that the pressure almost doubles.",
     photo="img/a1-fire.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="Pressure *almost doubles*", text_position="upper-side", source=WA1)
beat(4, "kinetic_words",
     "The inner hatch opens inward. With all that pressure pushing it shut, no one can pull it open.",
     text="Opens inward. / *Pushed shut*", image="img/a1-hatch-drawing.jpg", style="replace", source=f"{WA1}; {NSSDC}")
beat(4, "stat_counter",
     "About fifteen seconds after the first shout, the cabin wall bursts.",
     value="15", label="seconds (about) from the first shout to the cabin bursting", eyebrow="6:31:04 → 6:31:19",
     count_at="fifteen", color="danger", image="img/a1-cm.jpg", source=WA1)
beat(4, "viral_podcast",
     "The last radio call ends with a cry of pain. Then nothing.",
     photo="img/a1-cm.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Then *nothing*", text_position="upper-side", source=f"{WA1}; {NSSDC}")
beat(4, "viral_podcast",
     "Outside, pad workers fight thick smoke with gas masks made for fumes, not smoke.",
     photo="img/a1-pad.jpg", visual_look="noir-doc", motion="pan-left", font_style="cinema-impact",
     text="Smoke. *Wrong masks*.", text_position="lower", source=WA1)
beat(4, "stat_counter",
     "It takes them five minutes to get all three layers of the hatch open.",
     value="5", label="minutes to open the three-layer hatch", eyebrow="THE RESCUE",
     count_at="five", color="danger", image="img/a1-hatch.jpg", source=WA1)
beat(4, "viral_podcast",
     "By then it's too late. Grissom, White and Chaffee are dead, killed by carbon monoxide from the fire.",
     photo="img/lc34-plaque.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Grissom · White · *Chaffee*", text_position="upper-side", source=f"{WA1}; {NASA1}")
beat(4, "kinetic_words",
     "A test that couldn't go wrong. So why was the cabin full of pure oxygen in the first place?",
     text="Why *pure oxygen*?", image="img/a1-fire.jpg", retention="open-loop", source=WA1)

# =============================================================== 5 · WHY PURE OXYGEN? ===========================
beat(5, "chapter_title",
     "It wasn't an accident out of nowhere. It was a choice, and it had worked for years.",
     number=5, total=8, title="Why *pure oxygen*?", kicker="THE CHOICE", image="img/lb7-grissom.jpg", source=WA1)
beat(5, "viral_podcast",
     "In space, Mercury and Gemini capsules ran on pure oxygen at about a third of normal air pressure. Simple, and light.",
     photo="img/white-eva.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Pure oxygen: *simple, light*", text_position="lower", source=WA1)
beat(5, "viral_podcast",
     "A mix with nitrogen was heavier and more complicated, and it risked the bends, the sickness divers get.",
     photo="img/cm-interior.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Nitrogen = *the bends*", text_position="upper-side", source=WA1)
beat(5, "true_false",
     "So, true or false: Apollo's own builder suggested a safer oxygen and nitrogen mix. Three, two, one... True.",
     statement="Apollo's builder suggested *an oxygen-nitrogen mix*", verdict="true", verdict_at="True.",
     guess_seconds=3, explanation="North American suggested it. *NASA said no*.", image="img/a1-arrival.jpg",
     retention="payoff", source=WA1)
beat(5, "viral_podcast",
     "There were warnings, too. In 1962, fires broke out in two different pure-oxygen test chambers in the United States.",
     photo="img/a1-chamber.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="1962: *two warnings*", text_position="upper-side", source=WA1)
beat(5, "viral_podcast",
     "On the pad, the cabin was kept above normal pressure: more than five times the oxygen in ordinary air.",
     photo="img/a1-pad.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="5× *the oxygen*", text_position="lower", source=WA1)
beat(5, "stat_counter",
     "Add thirty-four square feet of Velcro, spread around the cabin almost like carpet.",
     value="34", label="square feet of Velcro in the cabin (about 3.2 m²)", eyebrow="FUEL FOR A FIRE",
     count_at="thirty-four", color="danger", image="img/a1-sim.jpg", source=WA1)
beat(5, "viral_podcast",
     "Now, the door. Mercury's hatch had explosive bolts, to blow it off in an emergency. So why didn't Apollo's?",
     photo="img/lb7-grissom.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Why no *explosive hatch*?", text_position="upper-side", retention="question", source=WA1)
beat(5, "viral_podcast",
     "Partly because of Grissom. In 1961, after his first spaceflight, his capsule's hatch blew open in the ocean. It sank, and he nearly drowned.",
     photo="img/lb7-recovery.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="1961: the hatch *blew*", text_position="lower", retention="callback", source=f"{GRI}; {BBC}; {WA1}")
beat(5, "kinetic_words",
     "So NASA chose a hatch that couldn't open by accident. Which also meant it couldn't open fast.",
     text="Can't open by accident. / *Can't open fast*", image="img/a1-hatch-drawing.jpg", style="replace", source=WA1)
beat(5, "but_wait",
     "A lesson from Grissom's first flight became part of the trap on his last. And Mission Control was about to hear some hard words.",
     sub="Next: *two words*", at="words.", image="img/kranz.jpg", retention="open-loop", source=WA1)

# =============================================================== 6 · TOUGH AND COMPETENT ========================
beat(6, "chapter_title",
     "Monday morning, three days after the fire. Flight director Gene Kranz calls his team together.",
     number=6, total=8, title="Tough and *competent*", kicker="MISSION CONTROL · 30 JANUARY 1967", image="img/kranz.jpg",
     source=WA1)
beat(6, "annotate_text",
     "He tells them: We were too gung-ho about the schedule, and we blocked out all of the problems we saw each day in our work.",
     eyebrow="GENE KRANZ · 1967", paper="light",
     text="We were too 'gung-ho' about the schedule and we blocked out all of the problems we saw each day in our work.",
     marks=[{"phrase": "too 'gung-ho' about the schedule", "kind": "highlight", "at": "gung-ho"},
            {"phrase": "blocked out all of the problems", "kind": "underline", "at": "blocked"}],
     image="img/kranz.jpg", source=WA1)
beat(6, "kinetic_words",
     "From now on, he says, Flight Control will be known by two words. Tough, and Competent.",
     text="TOUGH / *COMPETENT*", image="img/kranz.jpg", size=150, cine_transition="flash",
     sfx=[{"type": "vine-boom", "word": "Competent."}], retention="payoff", source=WA1)
beat(6, "viral_podcast",
     "Tough means forever accountable. Write the words on your blackboards, he says. They'll remind you of the price paid by Grissom, White and Chaffee.",
     photo="img/a1-prime.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="Never *erased*", text_position="lower", source=WA1)
beat(6, "kinetic_words",
     "A review board takes the burnt spacecraft apart, piece by piece. They even find a stray wrench socket inside.",
     text="A wrench socket / *left inside*", image="img/a1-fire.jpg", style="replace", source=WA1)
beat(6, "viral_podcast",
     "Their report: a likely spark from damaged wiring, pure oxygen, things that burn, a slow hatch, and poor emergency planning.",
     photo="img/a1-cm.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Five *causes*", text_position="lower", source=WA1)
beat(6, "chapter_progress",
     "Crewed Apollo flights stop for twenty months, while Kennedy's end-of-the-decade deadline keeps ticking. So what changes?",
     current=6, title="Next: the new door", label="ENGLISH CONVEY", image="img/a7-launch.jpg",
     retention="open-loop", source=f"{WA1}; {NASA1}")

# =============================================================== 7 · THE NEW DOOR ===============================
beat(7, "chapter_title",
     "They rebuild the spacecraft. Starting with the door.",
     number=7, total=8, title="The new *door*", kicker="1967 – 1968", image="img/a7-launch.jpg", source=WA1)
beat(7, "stat_counter",
     "The new hatch opens outward. A cartridge of pressurised gas can pop it open in less than five seconds.",
     value="5", label="seconds or less to open the new hatch (vs. 5 minutes on the pad)", eyebrow="THE NEW HATCH",
     count_at="five", color="accent", image="img/a1-hatch.jpg", source=WA1)
beat(7, "viral_podcast",
     "At launch, the cabin now gets sixty percent oxygen and forty percent nitrogen. Pure oxygen comes only in space.",
     photo="img/a7-launch.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="60% oxygen · *40% nitrogen*", text_position="lower", source=WA1)
beat(7, "kinetic_words",
     "Nylon spacesuits are replaced with Beta cloth, a fabric woven from glass fibre that won't burn.",
     text="Beta cloth: / *won't burn*", image="img/a7-crew.jpg", style="replace", source=WA1)
beat(7, "viral_podcast",
     "The widows ask that the name Apollo 1 be kept for the flight their husbands never made. In April 1967, NASA agrees.",
     photo="img/a1-patch.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Apollo *1*", text_position="lower", source=f"{WA1}; {NASM}")
beat(7, "true_false",
     "True or false: there were missions called Apollo 2 and Apollo 3. Three, two, one... False.",
     statement="There were missions called *Apollo 2 and 3*", verdict="false", verdict_at="False.",
     guess_seconds=3, explanation="Those names were *never used*. Next came Apollo 4.", image="img/a1-patch.jpg",
     retention="payoff", source=f"{NASA1}; {WA1}")
beat(7, "viral_podcast",
     "October 1968. Grissom's backup crew fly the new spacecraft as Apollo 7, from the same pad.",
     photo="img/a7-launch.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="cinema-impact",
     text="Apollo 7: *same pad*", text_position="upper-side", source=WA1)
beat(7, "kinetic_words",
     "It works.",
     text="It *works*", image="img/a7-crew.jpg", cine_transition="punch", source=WA1)
beat(7, "but_wait",
     "Nine months later, Apollo 11 lands on the Moon. And it carries something for the crew who never flew.",
     sub="Apollo 11 *carries something*", at="flew.", image="img/a11-launch.jpg", retention="open-loop", source=f"{A11}; {CAT}")

# =============================================================== 8 · THE MOON ===================================
beat(8, "chapter_title",
     "July the twentieth, 1969. Neil Armstrong and Buzz Aldrin walk on the Moon.",
     number=8, total=8, title="The *Moon*", kicker="20 JULY 1969", image="img/a11-aldrin.jpg", source=A11)
beat(8, "viral_podcast",
     "Before they leave, Armstrong reminds Aldrin of a small bag of memorial items in his sleeve pocket. Aldrin tosses it onto the surface.",
     photo="img/a11-boot.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="A small *bag*", text_position="upper-side", source=A11)
beat(8, "viral_podcast",
     "Inside is an Apollo 1 mission patch. The badge Grissom, White and Chaffee designed for the flight they never made.",
     photo="img/a1-patch.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="The *Apollo 1 patch*", text_position="lower", retention="payoff", cine_tease="patch.",
     source=f"{A11}; {CAT}; {SMI}; {WA1}")
beat(8, "kinetic_words",
     "Their spacecraft never left the ground. But their patch is on the Moon.",
     text="Never left the ground. / *Their patch is on the Moon*", image="img/a11-aldrin.jpg", size=120,
     retention="payoff", source=f"{CAT}; {SMI}")
beat(8, "viral_podcast",
     "There's another tribute, hidden in the sky. Apollo crews navigated by the stars, and three of those stars got new nicknames.",
     photo="img/white-eva.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="Hidden *in the stars*", text_position="upper-side", source=WA1)
beat(8, "annotate_text",
     "Navi is Ivan, Grissom's middle name, backwards. Dnoces is second, for Edward White the Second. And Regor is Roger.",
     eyebrow="THREE STAR NICKNAMES · 1967", paper="light",
     text="NAVI = Ivan (Grissom) · DNOCES = Second (White II) · REGOR = Roger (Chaffee)",
     marks=[{"phrase": "NAVI", "kind": "highlight", "at": "Navi"},
            {"phrase": "DNOCES", "kind": "highlight", "at": "Dnoces"},
            {"phrase": "REGOR", "kind": "highlight", "at": "Regor"}],
     image="img/white-eva.jpg", source=WA1)
beat(8, "viral_podcast",
     "Their backup crew helped pick the names, and later crews used them all the time. There are Moon craters named for all three, too.",
     photo="img/a11-aldrin.jpg", visual_look="warm-essay", motion="zoom-in", font_style="viral-sans",
     text="Stars. *Craters*.", text_position="lower", source=WA1)
beat(8, "kinetic_words",
     "And the hatch that wouldn't open? Since the fiftieth anniversary in 2017, it's been on display at Kennedy Space Center.",
     text="The hatch, / *on display*", image="img/a1-hatch.jpg", style="replace", retention="callback", source=WA1)
beat(8, "viral_podcast",
     "Pad thirty-four is now bare concrete by the sea, with a plaque: Ad astra per aspera. Through hardship, to the stars.",
     photo="img/lc34-today.jpg", visual_look="noir-doc", motion="pan-left", font_style="cinema-impact",
     text="Ad astra *per aspera*", text_position="lower", source=WA1)
beat(8, "stat_counter",
     "This January marks sixty years since the fire. Artemis astronauts have flown around the Moon again, and NASA plans a landing for 2028.",
     value="60", label="years since the Apollo 1 fire (27 Jan 1967 – 27 Jan 2027)", eyebrow="ARTEMIS · 2026–2028", count_at="sixty", color="accent", image="img/art2-launch.jpg", source=f"{SPO}; {ART}")
beat(8, "chapter_overview",
     "So: a lemon, a rehearsal, fifteen seconds, pure oxygen, two words, a new door, and the Moon. That's the story.",
     mode="complete", title="The *whole* story", eyebrow="ENGLISH CONVEY · APOLLO 1",
     reveal_words=["lemon,", "rehearsal,", "seconds,", "oxygen,", "words,", "door,", "Moon."])
beat(8, "question_hook",
     "Tell me in the comments: what surprised you more, the patch on the Moon, or the stars?",
     question="The patch, or *the stars*?", options=["The patch", "The stars"], guess_seconds=0,
     image="img/a1-patch.jpg", retention="comment-question")
beat(8, "end_screen",
     "For another disaster nobody saw coming, watch the day a wave of molasses hit Boston.",
     question="Next: *the molasses flood*", eyebrow="ENGLISH CONVEY", subscribe="SUBSCRIBE",
     videos=[{"title": "The Great Boston Molasses Flood", "image": "img/lc34-today.jpg"}],
     image="img/space-mirror.jpg", retention="tease")
