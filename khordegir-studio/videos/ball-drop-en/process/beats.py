# -*- coding: utf-8 -*-
"""Why New York Drops a Ball at Midnight (English Convey) — SOURCE OF THE NARRATION.

Native English script. Facts: only B1–B32 of ../FACT-AUDIT.md (every one opened and checked on 2026-12-14).
One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "COLD OPEN · NEW YORK 1907", "short": "Cold open", "image": "img/wm-ts-square-1908.jpg"},
    {"title": "LOST AT SEA", "short": "The problem", "image": "img/wm-tb-chronometer-1795.jpg"},
    {"title": "THE BALL ON THE HILL", "short": "Greenwich", "image": "img/wm-gr-timeball-colonnade.jpg"},
    {"title": "TIME BY WIRE", "short": "The telegraph", "image": "img/wm-tb-wu-building.jpg"},
    {"title": "A PARTY AT THE TIMES", "short": "The party", "image": "img/wm-ts-times-building-1905.jpg"},
    {"title": "THE FIRST DROP", "short": "1907", "image": "img/wm-ts-square-1908.jpg"},
    {"title": "THE DARK YEARS", "short": "War and change", "image": "img/wm-ts-dimout-1942.jpg"},
    {"title": "DOING IT WRONG", "short": "The twist", "image": "img/wm-ts-constellation-2026.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, template, say, **f):
    B.append((act, template, say, f))


OTSH = "One Times Square: NYE History (from the Times Square Alliance)"
OTSB = "One Times Square: Ball History"
OTSF = "One Times Square: Ball Facts / NYE overview"
RMG = "Royal Museums Greenwich: The Greenwich Time Ball"
RMGO = "Royal Museums Greenwich: Fallen time ball (Hubert Airy watercolour, 1855)"
NYT = "New York Times (Huler, 2004): A Brief History of Time Balls"
BBC = "BBC Travel (Bleiberg, updated 2024): The invention that inspired a New York tradition"
SSS = "South Street Seaport Museum (Caruso, 2024): Time Balls"
USNO = "U.S. Naval Observatory: Command history"
KIN = "Journal of Astronomical History and Heritage (2024): review of Kinns, The World of Visual Time Signals for Mariners"
MCR = "McCrossen (2000): Time Balls, Marking Modern Times in Urban America, 1877-1922"
NAVY = "Naval History and Heritage Command: The First U.S. Naval Observatory"
LYT = "Heritage New Zealand / RNZ (2 Nov 2018): Lyttelton Timeball"
MTO = "Mt. Olive Pickle Company; WITN (2024)"
A250 = "NewsNation / ABC7 New York (3-4 Jul 2026): Times Square ball drops for July 4"

# =============================================================== 1 · COLD OPEN (≤ 40 s) ========================
beat(1, "viral_podcast",
     "New York, New Year's Eve, 1907. Above Times Square hangs a ball of iron and wood, covered in light bulbs.",
     photo="img/wm-ts-square-1908.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="31 December *1907*", text_position="upper-side",
     shot={"from": {"x": 50, "y": 30, "z": 1.6}, "to": {"x": 50, "y": 45, "z": 1.05}},
     cine_slam=[{"word": "York,", "text": "NEW YORK.", "size": 150, "color": "white", "hold": 0.5}],
     retention="hook-consequence", sfx=[{"type": "riser-cinematic", "t": 0}], source=OTSB)
beat(1, "stat_counter",
     "Seven hundred pounds of it. At midnight, it comes down.",
     value="700", label="pounds: the first Times Square ball (iron and wood, 100 bulbs)", eyebrow="TIMES SQUARE · 1907",
     count_at="hundred", color="accent", image="img/wm-ts-times-building-1906.jpg", source=OTSB)
beat(1, "kinetic_words",
     "But the idea came from sailors, on a hill above the River Thames.",
     text="The idea came / from *sailors*", image="img/wm-gr-timeball-up.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "sailors,"}], source=f"{RMG}; {BBC}")
beat(1, "viral_podcast",
     "A red ball, sailors with watches in hand, and a strange rule: it falls at one, not noon.",
     photo="img/wm-gr-one-oclock.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="cinema-impact",
     text="It falls at *1:00*, not noon", text_position="lower", retention="hook-evidence", source=RMG)
beat(1, "kinetic_words",
     "And by the inventors' own rules, New York has been doing it wrong ever since. (pause)",
     text="New York is doing it / *wrong*", image="img/wm-ts-nye-crowd-2025.jpg", style="replace",
     retention="payoff-promise", cine_tease="doing it wrong", sfx=[{"type": "vinyl-stop", "word": "since."}],
     source=f"{NYT}; {BBC}")
beat(1, "question_hook",
     "So what's New York getting wrong?",
     question="What's New York *getting wrong*?", cta="Stay for the answer ↓", guess_seconds=0,
     image="img/wm-ts-constellation-2026.jpg", retention="question")
beat(1, "chapter_overview",
     "Here's the route: the sea, the hill, the telegraph, the party, the dark years, and the mistake.",
     mode="overview", title="The *route*", eyebrow="ENGLISH CONVEY · THE BALL DROP",
     reveal_words=["sea", "hill", "telegraph", "party", "dark", "mistake"])

# =============================================================== 2 · LOST AT SEA ===============================
beat(2, "chapter_title",
     "To understand the ball, start with a problem every captain had.",
     number=2, total=8, title="Lost *at sea*", kicker="THE EARLY 1800s", subtitle="Why sailors needed the exact time",
     image="img/wm-tb-chronometer-1795.jpg")
beat(2, "viral_podcast",
     "At sea, there are no signposts. To find how far east or west you are, you compare the sun with a clock set to home time.",
     photo="img/wm-tb-yokohama-1885.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Position = sun + *a clock from home*", text_position="lower", source=f"{SSS}; {NYT}")
beat(2, "define_term",
     "That clock is called a chronometer. And a small mistake in time becomes a big mistake on the map.",
     term="chronometer", phonetic="/krəˈnɒmɪtə/", pos="noun",
     definition="a very accurate clock that *ships carry* to find their position", example="small error in time = big error on the map",
     eyebrow="THE KEY WORD", highlight_at="chronometer.", image="img/wm-tb-chronometer-1795.jpg", source=f"{SSS}; {NYT}")
beat(2, "viral_podcast",
     "Often that meant going ashore to an observatory, checking your watch, and carrying the time back to the ship.",
     photo="img/wm-gr-timeball-up.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Carry the time *back to the ship*", text_position="lower", source=BBC)
beat(2, "viral_podcast",
     "Some ports fired a gun instead. But sound is slow. Stand far enough away, and you hear the bang seconds late.",
     photo="img/wm-tb-yokohama-1885.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="A gun? Sound arrives *seconds late*", text_position="upper-side",
     sfx=[{"type": "vine-boom", "word": "bang"}], source=f"{BBC}; {SSS}")
beat(2, "question_hook",
     "So how do you show the exact time to a whole harbor at once, with no radio and no phones? Take a guess.",
     question="How do you show the time *to a whole harbor*?", options=["A light", "A flag", "A falling ball"],
     guess_seconds=3, image="img/wm-tb-yokohama-1885.jpg", retention="question")
beat(2, "kinetic_words",
     "You make time visible. And in 1829, a Royal Navy captain had exactly that idea.",
     text="Make time / *visible*", image="img/wm-gr-timeball-colonnade.jpg", cine_transition="flash",
     retention="open-loop", source=f"{SSS}; {BBC}")

# =============================================================== 3 · THE BALL ON THE HILL ======================
beat(3, "chapter_title",
     "Portsmouth, England. 1829.",
     number=3, total=8, title="The ball *on the hill*", kicker="PORTSMOUTH · 1829", subtitle="Then Greenwich, 1833",
     image="img/wm-gr-timeball-colonnade.jpg")
beat(3, "name_tag",
     "Captain Robert Wauchope proposes a ball on a pole by the water. When it drops, sailors check their chronometers.",
     name="Robert Wauchope", role="Royal Navy captain · credited with the time ball", badge="1829",
     image="img/wm-gr-timeball-up.jpg", at="Wauchope", source=f"{SSS}; {BBC}")
beat(3, "define_term",
     "His invention gets a simple name: the time ball.",
     term="time ball", phonetic="/ˈtaɪm bɔːl/", pos="noun",
     definition="a big ball dropped at an exact moment, as *a public time signal*", example="Greenwich, 1833: it drops at 1 p.m.",
     eyebrow="THE INVENTION", highlight_at="ball.", image="img/wm-gr-timeball-colonnade.jpg", source=f"{RMG}; {NYT}")
beat(3, "kinetic_words",
     "It's tried out in Portsmouth in 1829. Then in 1833, the Royal Observatory at Greenwich puts one on its roof.",
     text="Portsmouth 1829 → / Greenwich *1833*", image="img/wm-gr-timeball-up.jpg", style="replace",
     source=f"{KIN}; {RMG}")
beat(3, "viral_podcast",
     "It's a big red ball on a mast above Flamsteed House, where ships on the Thames can see it.",
     photo="img/wm-gr-one-oclock.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="viral-sans",
     text="Visible from *the Thames*", text_position="lower", source=RMG)
beat(3, "viral_podcast",
     "Here's the routine. At five to one, the ball rises halfway. At two minutes to one, it goes all the way to the top.",
     photo="img/wm-gr-timeball-colonnade.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="12:55 halfway · *12:58 top*", text_position="upper-side", source=RMG)
beat(3, "kinetic_words",
     "And at exactly one o'clock, it falls.",
     text="*1:00 p.m.*", image="img/wm-gr-one-oclock.jpg", size=150, cine_transition="cut",
     sfx=[{"type": "vine-boom", "word": "falls."}], source=RMG)
beat(3, "viral_podcast",
     "On the river, officers check their chronometers against it. And if you happen to be looking the wrong way, you wait until tomorrow.",
     photo="img/wm-gr-timeball-up.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Missed it? *Wait until tomorrow*", text_position="lower", source=RMG)
beat(3, "question_hook",
     "But why one o'clock? Why not noon? Take a guess.",
     question="Why *1 p.m.* and not noon?", options=["Lunch break", "Astronomers were busy", "Better light"],
     guess_seconds=3, image="img/wm-gr-timeball-colonnade.jpg", retention="question")
beat(3, "kinetic_words",
     "At noon, the astronomers were busy. They were watching the sun cross the sky, to set their own clocks.",
     text="At noon, astronomers / were *busy*", image="img/wm-gr-one-oclock.jpg", cine_transition="flash",
     retention="payoff", source=f"{BBC}; CSMonitor (1999), quoting the National Maritime Museum")
beat(3, "viral_podcast",
     "It didn't always go smoothly. In December 1855, a winter gale blew the ball right off the roof.",
     photo="img/wm-gr-timeball-up.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="1855: blown *off the roof*", text_position="upper-side", source=RMGO)
beat(3, "stat_counter",
     "They fixed it. And around a hundred and fifty public time balls are believed to have followed, all over the world.",
     value="150", label="public time balls believed built after Greenwich's", eyebrow="THE IDEA SPREADS",
     count_at="fifty", color="accent", image="img/wm-tb-yokohama-1885.jpg", source=OTSB)
beat(3, "viral_podcast",
     "But the next big step would take the ball far from the sea.",
     photo="img/wm-tb-yokohama-1885.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Far *from the sea*…", text_position="lower", retention="open-loop", source=f"{SSS}; {NAVY}")

# =============================================================== 4 · TIME BY WIRE ==============================
beat(4, "chapter_title",
     "Washington, D.C., 1845.",
     number=4, total=8, title="Time *by wire*", kicker="WASHINGTON · 1845", image="img/wm-tb-wu-building.jpg")
beat(4, "viral_podcast",
     "The U.S. Naval Observatory raises America's first time ball. It drops at noon. And at first, someone lets it go by hand.",
     photo="img/wm-tb-west-strand.jpg", visual_look="noir-doc", motion="zoom-in", font_style="documentary-clean",
     text="America's first · *noon*", text_position="upper-side", source=f"{USNO}; {MCR}; {KIN}")
beat(4, "kinetic_words",
     "But Washington isn't much of a port. So this ball is mostly for people in the city, setting their watches.",
     text="Not for ships. / For *the city*.", image="img/wm-tb-broadway-1875.jpg", style="replace", source=f"{KIN}; {MCR}")
beat(4, "viral_podcast",
     "Then comes the telegraph. Now a signal from the observatory can race down a wire and drop a ball in another city.",
     photo="img/wm-tb-west-strand.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="One signal · *many cities*", text_position="lower", source=f"{NAVY}; {SSS}")
beat(4, "viral_podcast",
     "September 1877. On the Western Union Building on Broadway, one of New York's tallest buildings, a time ball starts dropping by signal from Washington.",
     photo="img/wm-tb-wu-building.jpg", visual_look="noir-doc", motion="push-drift", font_style="cinema-impact",
     text="New York · *1877*", text_position="upper-side", source=f"{SSS}; {NYT}")
beat(4, "kinetic_words",
     "There's a catch. New York's noon comes about twelve minutes before Washington's. So the signal goes out twelve minutes early.",
     text="Signal sent / *12 minutes early*", image="img/wm-tb-wu-1878.jpg", style="replace",
     sfx=[{"type": "vine-boom", "word": "early."}], source=NYT)
beat(4, "stat_counter",
     "People took these balls seriously. One Kansas City report proudly counted three hundred and fifty-five days dropped exactly at noon.",
     value="355", label="days dropped exactly at noon (Kansas City, year to Nov 1880)", eyebrow="THE SCORECARD",
     count_at="fifty-five", color="accent", image="img/wm-tb-boston-1881.jpg", source=SSS)
beat(4, "kinetic_words",
     "By 1908, the United States had about twenty time balls. And in 1913, New York got a new one, with a sad purpose.",
     text="≈ 20 US time balls / and one with *a sad purpose*", image="img/wm-tb-boston-1881.jpg", style="replace",
     retention="open-loop", source=f"{KIN}; {SSS}")
beat(4, "viral_podcast",
     "It sat on top of a lighthouse built as a memorial to the Titanic. Every day at noon, its ball dropped over Lower Manhattan.",
     photo="img/wm-tb-titanic-lighthouse.jpg", visual_look="warm-essay", motion="push-drift", font_style="editorial-essay",
     text="The *Titanic* Memorial time ball", text_position="upper-side", source=SSS)
beat(4, "viral_podcast",
     "That lighthouse still stands near the South Street Seaport. But uptown, a newspaper was planning a party that would make one ball world-famous.",
     photo="img/wm-tb-titanic-lighthouse.jpg", visual_look="vibrant-hook", motion="pan-left", font_style="viral-sans",
     text="Uptown, *a party*…", text_position="lower", retention="open-loop", source=SSS)

# =============================================================== 5 · A PARTY AT THE TIMES ======================
beat(5, "chapter_title",
     "New York, 1904.",
     number=5, total=8, title="A party *at the Times*", kicker="LONGACRE SQUARE · 1904", image="img/wm-ts-times-building-1905.jpg")
beat(5, "name_tag",
     "Meet Adolph Ochs, owner of The New York Times. His paper is moving into a brand-new tower at Forty-Second Street.",
     name="Adolph S. Ochs", role="Publisher, The New York Times", badge="1904",
     image="img/wm-ts-ochs-1923.jpg", at="Ochs,", source=OTSH)
beat(5, "kinetic_words",
     "The area around it is called Longacre Square. In 1904, the city renames it after the newspaper: Times Square.",
     text="Longacre Square → / *Times Square*", image="img/wm-ts-longacre-1904.jpg", style="replace", source=OTSH)
beat(5, "viral_podcast",
     "To celebrate, Ochs throws a New Year's Eve party. An all-day street festival, with fireworks from the base of the tower at midnight.",
     photo="img/wm-ts-times-building-1905.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="viral-sans",
     text="Fireworks *at midnight*", text_position="upper-side", source=OTSH)
beat(5, "stat_counter",
     "More than two hundred thousand people come. It was said the noise carried thirty miles up the Hudson.",
     value="200", label="thousand+ people at the first Times Square New Year's Eve", eyebrow="31 DEC 1904",
     count_at="hundred", color="accent", image="img/wm-ts-times-building-1906.jpg", source=OTSH)
beat(5, "viral_podcast",
     "Overnight, Times Square becomes the place to ring in the new year. Before, crowds gathered at Trinity Church downtown.",
     photo="img/wm-ts-astor-1909.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="Trinity Church → *Times Square*", text_position="lower", source=OTSH)
beat(5, "kinetic_words",
     "Then the city bans the fireworks.",
     text="Fireworks: / *BANNED*", image="img/wm-ts-times-building-1905.jpg", cine_transition="punch",
     sfx=[{"type": "vine-boom", "word": "bans"}], source=f"{OTSH}; {NYT}")
beat(5, "but_wait",
     "So Ochs needs a new way to mark midnight. Something big, bright, and impossible to miss. Where do you think he looked?",
     sub="Where did he *look*?", at="looked?", image="img/wm-tb-wu-1878.jpg", retention="open-loop")

# =============================================================== 6 · THE FIRST DROP ============================
beat(6, "chapter_title",
     "The answer had been dropping over Broadway for thirty years: the time ball. December 31st, 1907.",
     number=6, total=8, title="The *first* drop", kicker="TIMES TOWER · 31 DEC 1907", image="img/wm-ts-square-1908.jpg",
     source=BBC)
beat(6, "name_tag",
     "The new ball is built by Jacob Starr, a young immigrant metalworker. His sign company will lower it for most of the century.",
     name="Jacob Starr", role="Metalworker · founder of sign maker Artkraft Strauss", badge="1907",
     image="img/wm-ts-times-building-1906.jpg", at="Starr,", source=OTSB)
beat(6, "viral_podcast",
     "Iron and wood. Five feet across. A hundred light bulbs, twenty-five watts each.",
     photo="img/wm-ts-times-building-1905.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="5 ft · *100 bulbs* · 700 lb", text_position="upper-side", source=OTSB)
beat(6, "viral_podcast",
     "Waiters in the fancy restaurants nearby get battery-powered top hats, with the year 1908 spelled out in tiny bulbs.",
     photo="img/wm-ts-astor-1909.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="Light-up *top hats*", text_position="lower", source=OTSB)
beat(6, "kinetic_words",
     "At midnight, the ball comes down the flagpole. And the hats light up.",
     text="Midnight. / The hats *light up*.", image="img/wm-ts-square-1908.jpg", style="replace", source=OTSB)
beat(6, "annotate_text",
     "The Times reported it the next day. The great shout that went up drowned out the whistles. Hurrah for 1908!",
     eyebrow="THE NEW YORK TIMES · 1 JAN 1908", paper="light",
     text="The great shout that went up drowned out the whistles for a minute… 'Hurrah for 1908.'",
     marks=[{"phrase": "great shout", "kind": "highlight", "at": "shout"},
            {"phrase": "Hurrah for 1908", "kind": "underline", "at": "Hurrah"}],
     retention="evidence", source=f"{BBC} (quoting The New York Times, 1 Jan 1908)")
beat(6, "viral_podcast",
     "A tradition is born. A few years later, the Times moves out of the tower. But the ball stays, and the crowds keep coming.",
     photo="img/wm-ts-times-building-1906.jpg", visual_look="noir-doc", motion="push-drift", font_style="documentary-clean",
     text="The paper leaves. *The ball stays.*", text_position="upper-side", source=OTSH)
beat(6, "but_wait",
     "But in the 1940s, two years in a row, the ball doesn't drop at all.",
     sub="Two years. *No ball.*", at="all.", image="img/wm-ts-dimout-1942.jpg", retention="open-loop")

# =============================================================== 7 · THE DARK YEARS ============================
beat(7, "chapter_title",
     "New Year's Eve, 1942. And if you're enjoying this story, now's a great moment to subscribe.",
     number=7, total=8, title="The *dark* years", kicker="NEW YORK · 1942", image="img/wm-ts-dimout-1942.jpg",
     cine_subscribe={"word": "subscribe.", "text": "SUBSCRIBE"})
beat(7, "viral_podcast",
     "America is at war, and New York has dimmed its lights. So in 1942 and 1943, there's no ball. But the crowds still come.",
     photo="img/wm-ts-dimout-1942.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="1942 · 1943: *no ball*", text_position="upper-side",
     cine_slam=[{"word": "ball.", "text": "NO BALL.", "size": 150, "color": "danger", "hold": 0.6}],
     source=f"{OTSB}; Library of Congress (Marjory Collins, 1942)")
beat(7, "kinetic_words",
     "At midnight, they stand in a minute of silence. Then chimes ring out from sound trucks below the tower.",
     text="A minute / of *silence*", image="img/wm-ts-dimout-1942.jpg", style="replace", source=OTSB)
beat(7, "viral_podcast",
     "After the war, the ball comes back. And it keeps changing. Wrought iron in 1920. Aluminum in 1955, just a hundred and fifty pounds.",
     photo="img/wm-ts-square-1908.jpg", visual_look="warm-essay", motion="pan-right", font_style="viral-sans",
     text="1920 iron · *1955 aluminum*", text_position="upper-side", source=OTSB)
beat(7, "kinetic_words",
     "From 1981 to 1988, it even becomes a big red apple, for the I Love New York campaign.",
     text="1981–88: / a big red *apple*", image="img/wm-ts-nye-crowd-2025.jpg", style="replace",
     sfx=[{"type": "vine-boom", "word": "apple,"}], source=OTSB)
beat(7, "viral_podcast",
     "For the year 2000, it's covered in Waterford crystal. In 2007, LEDs replace the bulbs. Then comes a permanent giant, twelve feet wide and nearly six tons.",
     photo="img/wm-ts-ball-2000-waterford.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="viral-sans",
     text="Crystal · LEDs · *nearly 6 tons*", text_position="upper-side", source=OTSB)
beat(7, "stat_counter",
     "Today's version, the Constellation Ball, weighs twelve thousand three hundred and fifty pounds, with five thousand two hundred and eighty crystals.",
     value="12,350", label="pounds: the Constellation Ball (5,280 Waterford crystals)", eyebrow="SINCE NOV 2025",
     count_at="twelve", color="accent", image="img/wm-ts-constellation-2026.jpg", source=f"{OTSF}; {OTSB}")
beat(7, "viral_podcast",
     "And in July 2026, for America's two hundred and fiftieth birthday, it dropped on the Fourth of July for the first time. Eight times, for midnight across the country's time zones.",
     photo="img/wm-ts-constellation-2026.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="viral-sans",
     text="4 July 2026: *8 drops*", text_position="upper-side", retention="re-hook", source=A250)
beat(7, "question_hook",
     "But remember the mistake I promised you? Here it is.",
     question="What is New York *getting wrong*?", cta="The twist ↓", guess_seconds=0,
     image="img/wm-ts-nye-crowd-2025.jpg", retention="callback")

# =============================================================== 8 · DOING IT WRONG ============================
beat(8, "chapter_title",
     "To see it, go back to the sailors on the Thames.",
     number=8, total=8, title="Doing it *wrong*", kicker="THE TWIST", image="img/wm-gr-timeball-colonnade.jpg")
beat(8, "viral_podcast",
     "On a real time ball, the moment that counts is when the ball starts to fall. Your eye catches that sudden first movement right away.",
     photo="img/wm-gr-one-oclock.jpg", visual_look="noir-doc", motion="zoom-in", font_style="cinema-impact",
     text="The signal = *the first movement*", text_position="upper-side", source=f"{NYT}; {BBC}")
beat(8, "kinetic_words",
     "The bottom is a bad signal. A ball slowing to a stop is hard to time exactly.",
     text="The stop is / *hard to see*", image="img/wm-gr-timeball-colonnade.jpg", style="replace", source=NYT)
beat(8, "viral_podcast",
     "In Times Square, the ball starts down at 11:59 and reaches the bottom at midnight. The moment that counts is the landing.",
     photo="img/wm-ts-constellation-2026.jpg", visual_look="vibrant-hook", motion="push-drift", font_style="viral-sans",
     text="11:59 start · *00:00 landing*", text_position="lower", source=f"{OTSF}; {BBC}")
beat(8, "true_false",
     "So, true or false? By the sailors' rules, New York marks midnight at the wrong end of the drop. Three, two, one... True.",
     statement="New York marks midnight at *the wrong end*", verdict="true", verdict_at="True.",
     guess_seconds=3, explanation="Time balls signal at the *start* of the fall.", image="img/wm-ts-nye-crowd-2025.jpg",
     retention="payoff", source=f"{NYT}; {BBC}")
beat(8, "viral_podcast",
     "A New York Times writer made this point in 2004, then shrugged: who cares that they do it wrong? At least they do it.",
     photo="img/wm-ts-nye-crowd-2025.jpg", visual_look="warm-essay", motion="pan-right", font_style="editorial-essay",
     text="'At least *they do it*'", text_position="upper-side", source=NYT)
beat(8, "viral_podcast",
     "And the copies got stranger. In Mount Olive, North Carolina, a glowing pickle drops into a giant jar. At seven p.m.",
     photo="img/wm-tb-pickle-drop.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="viral-sans",
     text="A *pickle* at 7 p.m.", text_position="lower", source=MTO)
beat(8, "kinetic_words",
     "Why seven? Because seven p.m. in North Carolina is midnight in Greenwich. Right back where the time ball started.",
     text="7 p.m. NC = / *midnight in Greenwich*", image="img/wm-tb-pickle-drop.jpg", cine_transition="flash",
     sfx=[{"type": "vine-boom", "word": "Greenwich."}], retention="re-hook", source=MTO)
beat(8, "viral_podcast",
     "Bermuda drops an onion. Boise drops a potato. But what happened to the real time balls?",
     photo="img/wm-tb-pickle-drop.jpg", visual_look="warm-essay", motion="pan-left", font_style="viral-sans",
     text="An onion · *a potato*", text_position="upper-side", source=BBC)
beat(8, "kinetic_words",
     "Radio made them useless. By the 1920s, most had been taken down or switched off.",
     text="Radio made them / *useless*", image="img/wm-tb-boston-1881.jpg", style="replace", source=f"{BBC}; {SSS}")
beat(8, "map_pin",
     "But a few survive. Lyttelton, New Zealand, has had a time ball since 1876.",
     place="Lyttelton", region="Canterbury, New Zealand", lat=-43.6033, lon=172.7208, zoom=3.4,
     fact="A time ball *since 1876*", pin_at="Lyttelton,", eyebrow="NEW ZEALAND", image="img/wm-tb-lyttelton-damage.jpg",
     source=LYT)
beat(8, "viral_podcast",
     "In 2011, an earthquake brought the tower down. It was rebuilt, and in 2018 the ball dropped again, at one o'clock.",
     photo="img/wm-tb-lyttelton-midflight.jpg", visual_look="warm-essay", motion="push-drift", font_style="viral-sans",
     text="Rebuilt · *dropping again*", text_position="upper-side", source=LYT)
beat(8, "viral_podcast",
     "And Greenwich? In 1958, while its ball was down for repairs, workers kicked it around the courtyard like a football. It still has dents.",
     photo="img/wm-gr-timeball-colonnade.jpg", visual_look="vibrant-hook", motion="zoom-in", font_style="viral-sans",
     text="Kicked like *a football*", text_position="lower", source=BBC)
beat(8, "kinetic_words",
     "Right now, though, the Greenwich ball is resting. It's out of service while the Royal Observatory is restored.",
     text="Greenwich: / *paused for restoration*", image="img/wm-gr-timeball-up.jpg", style="replace", source=RMG)
beat(8, "kinetic_words",
     "So this New Year's Eve, when the ball starts moving at 11:59, remember: that's the moment a sailor would have checked his watch.",
     text="11:59 is the *sailor's moment*", image="img/wm-ts-constellation-2026.jpg", style="replace",
     retention="payoff", source=f"{NYT}; {OTSF}")
beat(8, "question_hook",
     "Your turn. Where are you watching from, and what does your town drop at midnight? Tell me in the comments.",
     question="What does *your town* drop?", cta="Tell me in the comments", guess_seconds=0,
     image="img/wm-ts-nye-crowd-2025.jpg", retention="comment-question")
beat(8, "end_screen",
     "And if you like rules that backfire, watch our Banned and Backfired episode on coffee next. Happy New Year!",
     question="Next: *Coffee* was banned", eyebrow="BANNED & BACKFIRED", subscribe="SUBSCRIBE",
     videos=[{"title": "Coffee Was Banned. Here's Why It Backfired.", "image": "img/wm-tb-broadway-1875.jpg"}],
     image="img/wm-ts-nye-crowd-2025.jpg", retention="tease")
