# -*- coding: utf-8 -*-
"""What Was a Normal Day Like in Edo, the City That Became Tokyo? (Mazda Podcast · A Day in the Ancient World, Ep 5) — NARRATION SOURCE.

Calm format (PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World", hook rules §4b of the
series plan): ~110 wpm, short even sentences, marked pauses, no gore, never mentions sleep.
Owner direction (2026-12-24): story craft of the history videos that broke out (Johnny Harris, Fall of Civilizations,
Kurzgesagt, OverSimplified, top "a day in the life" videos): a vivid true human moment first, a burning question inside 15 s,
a payoff promise, open loops PAID OFF, named people with stakes, escalation, surprising verified numbers, a gentle question or
reveal every 60–90 s, a resonant last line. Told in the calm voice.
Shape (distinct from Eps 1–4, 6): opens on the climax (Kaempfer made to dance before the shogun, 1691), rewinds to the road and
the city seen through a foreigner's eyes, and returns to the audience hall for the full scene and its meaning; Hiroshige's views
(1856–58) show the same city a century and a half later.
Open loops and where they are paid:  "why would the ruler of Japan ask a doctor to dance?" (b1–b2) → b27–b30 ·
"what did he see on the way in?" (b5) → b8–b18 · "a city built of wood and paper — what happens when it burns?" (b12) → b13–b16 ·
"how do you tell the time when the hours change length?" (b19) → b19–b21.

Anchor source: Engelbert Kaempfer, The History of Japan (1727; ed. 1906, vol. 3, opened on archive.org): the 1691 audience with
Tokugawa Tsunayoshi, the entry into Edo over Nihonbashi, the firemen, the houses and their water tubs. Every fact: ../FACT-AUDIT.md.

One entry per beat: (act, template, say, fields). Edit here, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "THE DOCTOR WHO DANCED", "short": "The doctor who danced", "image": "img/ed-audience-plate.jpg"},
    {"title": "THE ROAD TO THE BRIDGE OF JAPAN", "short": "The road to the Bridge of Japan", "image": "img/ed-procession.jpg"},
    {"title": "A CITY OF WOOD AND PAPER", "short": "A city of wood and paper", "image": "img/ed-famous-places.jpg"},
    {"title": "HOURS THAT STRETCH AND SHRINK", "short": "Hours that stretch and shrink", "image": "img/ed-wadokei.jpg"},
    {"title": "BEHIND THE LATTICE", "short": "Behind the lattice", "image": "img/ed-audience-book.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    B.append((act, tpl, say, f))


K = "Kaempfer, History of Japan (1727; 1906 ed., vol. 3)"

# ======================================================================= I · THE DOCTOR WHO DANCED
beat(1, "In 1691, in a great hall in Edo, the city we now call Tokyo, a German doctor was asked by the ruler of Japan to dance. [pause 1s] "
        "Then to jump, to pretend to be drunk, to speak broken Japanese, and to sing. [pause 1s] "
        "So he did. He sang a love song, in German. How do we know? Because he wrote it all down.",
     "img/ed-audience-plate.jpg", writer_note="Cold open. Quiet, a little amused; let 'So he did.' land.", source="F1 · " + K)
beat(1, "His name was Engelbert Kaempfer, and his book about Japan was read across Europe for more than a century. [pause 1s] "
        "By the end of tonight, you'll know what he saw on the road into what may have been the largest city in the world, how a city of wood and paper "
        "lived with fire, how its people told the time with hours that changed length, and why the shogun wanted to watch him dance.",
     "img/ed-frontispiece.jpg", writer_note="The payoff promise. Even, unhurried.", source="F2, F8")
beat(1, "Welcome to Mazda Podcast. Pour yourself something warm, and settle in. [pause 1s] "
        "Tonight we spend a day in Edo, around the year 1691, with a curious foreigner as our guide. "
        "We'll walk in with him over the most famous bridge in the country, and end the day in the shogun's own hall.",
     "img/ed-h-kanda-sunrise.jpg", source="F2")
beat(1, "Kaempfer was a physician, born in Lemgo in Germany, who had already travelled through Russia, Persia and India. [pause 1s] "
        "In 1690 he arrived in Nagasaki, as doctor to the Dutch trading post on the little island of Dejima.",
     "img/ed-dejima-bay.jpg", source="F2, F3")
beat(1, "In those years, the Dutch were the only Europeans allowed to trade in Japan, and only from that island. [pause 1s] "
        "But once a year, they were summoned to pay their respects to the shogun in Edo. Kaempfer went twice, in 1691 and 1692. "
        "So, what did he see on the way in?",
     "img/ed-kaempfer-imamura.jpg", source="F3, F4")

# ======================================================================= II · THE ROAD TO THE BRIDGE OF JAPAN
beat(2, "The journey took them overland and by sea, from Nagasaki through Osaka and Kyoto, and up the great road to Edo. "
        "Kaempfer drew the procession: porters, horses, guards, and the Dutch, carried along in the middle of it all.",
     "img/ed-procession.jpg", source="F4 · " + K)
beat(2, "Beside him, most of the way, rode his interpreter, Imamura Genemon, from Nagasaki, who helped him with his questions. "
        "And Kaempfer had a great many questions. [pause 1s] He collected everything: plants, maps, words, roads.",
     "img/ed-kaempfer-road-map.jpg", source="F2 (Imamura; 'not supposed to' = Dutch kept under close watch, softened)")
beat(2, "And then, Edo. [pause 1s] They crossed bridge after bridge over small rivers and muddy ditches, "
        "and came to one bridge, he says, famous all over Japan, because from it the roads and distances to every part of the empire were measured. "
        "It was called Nihonbashi: the Bridge of Japan.",
     "img/ed-h-nihonbashi-snow.jpg", writer_note="'And then, Edo.' with a small pause after it.", source="F5 · " + K)
beat(2, "The main street was about fifty paces broad, and the crowd in it, he wrote, was incredible. [pause 1s] "
        "Princes and great men passed with their trains. Ladies, richly dressed, were carried in chairs and palanquins.",
     "img/ed-h-nihonbashi-street.jpg", source="F5 · " + K)
beat(2, "On both sides were shops: drapers, silk merchants, druggists, booksellers, glass-blowers, apothecaries, "
        "and sellers of images of the gods. [pause 1s] A black cloth hung down over half of each shop front. "
        "Multitudes of shops, he says, and well furnished.",
     "img/ed-h-cotton.jpg", source="F5 · " + K)
beat(2, "How big was all this? Nobody counted exactly. But historians believe that by the early seventeen hundreds, "
        "more than a million people lived in Edo, which may have made it, by many estimates, the largest city in the world.",
     "img/ed-map-1844.jpg", source="F6 (softened: 'believe', 'by many estimates')")

# ======================================================================= III · A CITY OF WOOD AND PAPER
beat(3, "Then Kaempfer looked at the houses. [pause 1s] They were small and low, built of fir wood, with thin clay walls, "
        "divided inside into rooms by paper screens. Fine mats covered the floors. The roofs were made of wood shavings. "
        "A whole city of wood and paper. So what happens when it burns?",
     "img/ed-fukagawa.jpg", source="F7 · " + K)
beat(3, "Kaempfer had an answer to that too. [pause 1s] Almost every house, he wrote, kept a tub full of water on or under the roof, "
        "with a couple of mops, and a ladder to reach it from outside. That could put out a fire in one house.",
     "img/ed-h-silk.jpg", source="F7 · " + K)
beat(3, "But not a fire that had already taken hold. [pause 1s] Against that, they knew only one remedy: "
        "to pull down the neighbouring houses before the flames reached them. "
        "So whole companies of firemen patrolled the streets, day and night.",
     "img/ed-fire-gear.jpg", source="F7 · " + K)
beat(3, "He met them on his way in: about a hundred firemen on foot, marching in order like soldiers in Europe, "
        "in brown leather coats against the heat, some with long pikes, some with fire hooks on their shoulders, and their captain on horseback in the middle.",
     "img/ed-fire-helmet.jpg", source="F7 · " + K)
beat(3, "The city had good reason. Thirty-four years before Kaempfer arrived, in 1657, the Great Fire of Meireki "
        "burned for three days and destroyed most of Edo, perhaps two thirds of it, and the great keep of Edo Castle itself. "
        "[pause 1s] Kaempfer saw a city that had rebuilt.",
     "img/ed-meireki.jpg", writer_note="Even and quiet; no drama.", source="F8 (no death toll on air)")
beat(3, "Later, in 1718, the townspeople's own fire brigades were made official. "
        "There were forty-seven of them, each named after a sound of the Japanese syllable poem, the iroha, and each with its own standard.",
     "img/ed-fire-gear.jpg", source="F9")
beat(3, "And at the end of a smoky, dusty day, there was the bathhouse. In Edo, the public baths had sizeable pools of hot water, "
        "and they were called yuya: hot-water shops. [pause 1s] For a few coins, a whole neighbourhood could soak.",
     "img/ed-sento.jpg", source="F10 ('a few coins' = paid entrance)")

# ======================================================================= IV · HOURS THAT STRETCH AND SHRINK
beat(4, "Now, how did anyone know what time it was? [pause 1s] Japan used temporal hours: daytime and night-time were each divided into six parts, "
        "so in summer a daytime hour was long, and in winter it was short.",
     "img/ed-wadokei.jpg", source="F11")
beat(4, "So clockmakers built special clocks, called wadokei, to follow the changing hours. [pause 1s] "
        "This one, made in the Edo period, has two balance arms instead of one: a clever answer to a day that kept changing its length.",
     "img/ed-wadokei.jpg", source="F11 (two foliots: the museum's description, 'double foliot')")
beat(4, "Kaempfer noticed the night sounds too. In Osaka, on the way, the night watch announced each hour with a different instrument: "
        "a drum for the first hour after sunset, a brass gong for the second, and for midnight, a bell struck with a wooden stick.",
     "img/ed-h-bikuni-snow.jpg", source="F12 · " + K + " (Osaka, said so)")
beat(4, "And who ruled over all these hours? The fifth Tokugawa shogun, Tsunayoshi, who ruled from 1680 to 1709. [pause 1s] "
        "He loved the Noh theatre, and Chinese classics. And he is remembered for something else: his laws of compassion for living things.",
     "img/ed-h-moon.jpg", source="F13")
beat(4, "He was born in the Year of the Dog, and Edo had many stray dogs. So his laws protected them. "
        "Huge kennels were built on the edge of the city, at Nakano and elsewhere. [pause 1s] "
        "People called him, not kindly, the Dog Shogun.",
     "img/ed-dog-shelters.jpg", source="F13")
beat(4, "The kennels are said to have held tens of thousands of dogs, fed every day on rice, bean paste and sardines. [pause 1s] "
        "This was the man waiting behind the lattice, in the great hall, for the Dutch.",
     "img/ed-h-lumber.jpg", source="F13 (softened: 'are said to')")

# ======================================================================= V · BEHIND THE LATTICE
beat(5, "So let's go back into the hall. [pause 1s] Kaempfer was questioned "
        "about medicine. Which was the best? He answered: a spirit he called Sal volatile oleosum Sylvii. "
        "Somewhere behind the lattices, the shogun was listening.",
     "img/ed-audience-book.jpg", source="F1 · " + K)
beat(5, "The name was written down, behind the lattices. They made him repeat it several times. "
        "Could he make it? His own chief whispered to him to say no. He said yes, but not here. "
        "And the shogun asked for some to be sent on the next ships.",
     "img/ed-audience-plate.jpg", writer_note="A small smile at 'He said yes, but not here.'", source="F1 · " + K)
beat(5, "Then the shogun, who had been sitting among the ladies of the court, came closer, and sat behind the lattice, "
        "as near to them as he could. [pause 1s] And the requests began. Take off your cloaks. Stand up. Walk. Compliment each other. Dance.",
     "img/ed-audience-book.jpg", source="F1 · " + K)
beat(5, "So why ask a doctor to dance? [pause 1s] Kaempfer called it the court's diversion, and he did not enjoy it. "
        "But the shogun had almost no other way to see how Europeans moved, spoke and behaved. "
        "Japan's door to the West was one small island, and these few men were the whole view through it.",
     "img/ed-dejima-bay.jpg", writer_note="The answer to the cold open: gentle, thoughtful.", source="F1, F3, F13 ('almost no other way' = interpretation, flagged)")
beat(5, "And it went both ways. The ambassador was spared, because he represented his masters. [pause 1s] "
        "Kaempfer was not. He danced, and he watched them watching him, and he wrote down every detail. "
        "In the end, his notes would travel much further than he ever did.",
     "img/ed-kaempfer-hand.jpg", source="F1 · " + K)
beat(5, "He left Japan in November 1692, and never came back. His History of Japan was published in English in 1727, after his death, "
        "and for over a century it was Europe's main window into Japan. [pause 1s] "
        "Then, in 1801, a Japanese translator, Shizuki Tadao, reading Kaempfer, coined a new word for his own country's policy: sakoku. The closed country.",
     "img/ed-frontispiece.jpg", source="F2, F14")
beat(5, "A century and a half after that audience, the artist Hiroshige made his One Hundred Famous Views of Edo: the bridges, the snow, "
        "the fireworks over the river. [pause 1s] Ten years later, the city's name changed. Edo became Tokyo, in 1868.",
     "img/ed-h-fireworks.jpg", source="F15, F6")
beat(5, "The lanterns come on along Nihonbashi, as they did for him. [pause 2s] "
        "A shogun watched a stranger dance, to learn what the outside world was like. [pause 1s] "
        "And the stranger watched back, and wrote it down, so that more than three hundred years later, we can still stand in that hall, and hear him sing.",
     "img/ed-nihonbashi-dawn.jpg", writer_note="The resonant last line: slow, warm, let it land.", source="F1")
beat(5, "Thank you for spending the day with us. [pause 1s] "
        "Next time, we go to medieval London, where Thomas Becket's clerk described boys skating on bones across a frozen marsh, "
        "and a public cookshop by the river. Until then, goodnight.",
     "img/ed-h-tanabata.jpg", source="series plan Ep 7")
