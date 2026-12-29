# -*- coding: utf-8 -*-
"""What Was a Normal Day Like in Ancient Rome? (Mazda Podcast · A Day in the Ancient World, Ep 1) — SOURCE OF THE NARRATION.

Calm format (PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World"):
~110 wpm, short even sentences, marked pauses, no hype / cliffhangers / re-hooks, never mentions sleep.
Anchor source: Pliny the Younger, Letter 9.36 (his summer day at the Tuscan villa), with Letters 3.1 (Spurinna),
3.5 (Pliny the Elder), 4.19 (Calpurnia), 5.6 (the Tuscan villa), 1.9 (days in Rome) and Martial, Epigrams 4.8.
Every fact is logged in ../FACT-AUDIT.md (F-numbers below point there).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "THE FIRST HOUR", "short": "The first hour", "image": "img/rm-tiber-valley.jpg"},
    {"title": "A ROOM KEPT DARK", "short": "A room kept dark", "image": "img/rm-sappho.jpg"},
    {"title": "THE MIDDLE OF THE DAY", "short": "The middle of the day", "image": "img/rm-godward-terrace.jpg"},
    {"title": "THE BATHS", "short": "The baths", "image": "img/rm-bath-great.jpg"},
    {"title": "DINNER AND DUSK", "short": "Dinner and dusk", "image": "img/rm-banquet.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    B.append((act, tpl, say, f))


P936 = "Pliny, Letters 9.36 (to Fuscus)"

# ======================================================================= I · THE FIRST HOUR
beat(1, "Almost two thousand years ago, a Roman gentleman woke before sunrise and did something strange. "
        "He kept his shutters closed, and lay there in the dark, on purpose. [pause 1s] "
        "Later that day he would dictate to a secretary from a moving carriage, read a speech out loud to help his stomach, "
        "and end the evening listening to a comic actor over dinner. [pause 2s] "
        "We know all of this because he wrote it down, in a letter to a friend. And the letter survived.",
     "img/rm-reading-homer.jpg", writer_note="Cold open. Calm, curious, a small smile on 'on purpose'.", source="F8 · " + P936)
beat(1, "Welcome. Pour yourself something warm, and settle in. [pause 1s] "
        "Tonight we spend one whole Roman day with him, hour by hour, in his own words. "
        "His name was Gaius Plinius Caecilius Secundus. We know him as Pliny the Younger: a lawyer, a senator and a writer, "
        "born around the year sixty-one in Comum, on Lake Como. A statue of him still sits on the front of the cathedral there.",
     "img/rm-pliny-como.jpg", source="F1, F2")
beat(1, "Pliny wrote hundreds of letters, and later gathered them into books. [pause 1s] "
        "In one of them, a friend called Fuscus has asked him a simple question. How do you spend your day? [pause 2s] "
        "It is the question we all ask about the past. And for once, someone answered it.",
     "img/rm-tablet-stylus.jpg", source="F3, " + P936)
beat(1, "He is not in the city. It is summer, and he is at his country house in Tuscany, "
        "in the green valley of the upper Tiber, below the Apennine hills. [pause 1s] "
        "In another letter he describes it with real love: hills covered in woods, vineyards, meadows bright with flowers, "
        "and the river carrying the harvest down to Rome.",
     "img/rm-tiber-valley.jpg", source="F4 · Letters 5.6")
beat(1, "First, a word about time. A Roman did not count the day from midnight. "
        "The daylight was divided into twelve hours, beginning at sunrise. [pause 1s] "
        "So the hours stretched in summer and shrank in winter. "
        "Near Rome, a summer hour was about an hour and a quarter of ours. A winter hour, about three quarters.",
     "img/rm-sundial.jpg", source="F5")
beat(1, "Pliny wakes, he says, whenever he likes. Usually around the first hour. Often earlier, and rarely later. [pause 2s] "
        "The house is still cool and dim. "
        "Around him lives a whole household: his wife, Calpurnia, guests, and the many servants, "
        "enslaved and freed, who were up long before him.",
     "img/rm-terentius-neo.jpg", source="F6 · " + P936)
beat(1, "In many Roman homes there was a small shrine to the household gods, the Lares. [pause 1s] "
        "On feast days, and in some homes every day, they were given a little food, a few drops of wine, or a garland. "
        "A quiet gesture, to keep the family and the house in good hands.",
     "img/rm-lararium.jpg", source="F7")

# ======================================================================= II · A ROOM KEPT DARK
beat(2, "And here is the first surprise. Pliny does not open his shutters. [pause 1s] "
        "He keeps them closed, on purpose. In the darkness and the stillness, he writes, "
        "his eyes do not lead his thoughts. His thoughts lead his eyes.",
     "img/rm-oil-lamp.jpg", source="F8 · " + P936)
beat(2, "So he stays there and works in his head. "
        "He composes whatever he is writing, word by word, weighing each one, as if the pen were already in his hand. [pause 2s] "
        "Some mornings it comes easily. Some mornings, he admits, it does not.",
     "img/rm-sappho.jpg", source=P936)
beat(2, "Then he calls for a secretary who can write in shorthand, and lets in the daylight. [pause 1s] "
        "He dictates what he has shaped in the dark. The secretary goes away. Is called back. And is sent away again.",
     "img/rm-tablet-stylus.jpg", source=P936)
beat(2, "Pliny learned to treasure every hour from his uncle, Pliny the Elder, "
        "who wrote a vast encyclopedia called the Natural History. [pause 1s] "
        "The uncle began work by lamplight, long before dawn. In winter he was often at his desk "
        "by one or two in the morning, by our clocks.",
     "img/rm-oil-lamp.jpg", source="F9 · Letters 3.5")
beat(2, "He kept a secretary beside him even on journeys, with a book and writing tablets. "
        "In winter the man wore mittens, so the cold would not cost them a single line. [pause 1s] "
        "He once scolded young Pliny for walking somewhere, when he could have been carried, and reading. "
        "The elder Pliny died in the year seventy-nine, during the eruption of Vesuvius.",
     "img/rm-vesuvius.jpg", source="F9, F10 · Letters 3.5, 6.16")
beat(2, "Back in the city, mornings looked very different. The poet Martial described them. [pause 1s] "
        "The first two hours, he wrote, wear out the callers at the great men's doors. "
        "The third keeps the lawyers busy until they are hoarse. "
        "And Rome goes on with its many labours until the fifth hour.",
     "img/rm-caracalla.jpg", source="F11 · Martial 4.8")
beat(2, "That morning call was the salutatio. Men of smaller means came in their togas to a patron's door, "
        "hoping for a greeting, a favour, or a small gift of food or coins. [pause 2s] "
        "In another letter, Pliny sighs that days in Rome vanish into small duties, "
        "and that only in the country does his time feel like his own.",
     "img/rm-reading-homer.jpg", source="F12 · Letters 1.9")

# ======================================================================= III · THE MIDDLE OF THE DAY
beat(3, "At the fourth or fifth hour, as the weather invites him, Pliny moves outside, "
        "to his terrace, or a covered walk between columns. [pause 1s] "
        "He has no fixed plan, he tells Fuscus. He simply goes on thinking, and dictating, as he walks.",
     "img/rm-godward-terrace.jpg", source=P936)
beat(3, "Then he takes a ride in his carriage, and keeps working even there. [pause 1s] "
        "The change of scene, he says, does not break his concentration. It refreshes it.",
     "img/rm-carriage.jpg", source=P936)
beat(3, "Around the middle of the day, much of the Roman world rested. "
        "For Martial, the sixth hour was rest for the weary, and the seventh the end of work. [pause 1s] "
        "Pliny, too, takes a short sleep, and then walks again. "
        "Our word siesta comes, through Spanish, from the Latin for that sixth hour.",
     "img/rm-livia-garden.jpg", source="F11, F13")
beat(3, "Meals by day were light. A morning bite might be bread, with a little cheese or fruit. "
        "The midday meal, the prandium, was simple too. [pause 2s] "
        "The real meal of the day was still hours away.",
     "img/rm-livia-garden-2.jpg", source="F14")
beat(3, "Next, Pliny reads aloud a speech, in Greek or in Latin, as clearly as he can. "
        "Not so much for his voice, he says, as for his digestion, though his voice grows stronger too. [pause 2s] "
        "In his world, reading aloud was normal. A book was something you heard.",
     "img/rm-reading-homer.jpg", source=P936)
beat(3, "Pliny admired an older friend called Spurinna, who at seventy-seven still kept a perfect routine. [pause 1s] "
        "At the second hour he walked three miles, talking, or listening to a book. "
        "Then seven miles in his carriage, with his wife or a friend. Then another mile on foot. "
        "Pliny hoped to grow old exactly like him.",
     "img/rm-carriage.jpg", source="F15 · Letters 3.1")

# ======================================================================= IV · THE BATHS
beat(4, "In the afternoon came the part of the day many Romans loved most. The baths. [pause 1s] "
        "For Spurinna, the bathing hour was the ninth hour in winter, and the eighth in summer.",
     "img/rm-caracalla.jpg", source="F15 · Letters 3.1")
beat(4, "Pliny takes another walk. Then he is rubbed with oil, takes some exercise, and bathes. [pause 1s] "
        "Exercise might mean a game of ball. Old Spurinna played for a long time before his bath, "
        "throwing himself into the game, to keep old age at bay.",
     "img/rm-ballgame.jpg", source=P936 + "; Letters 3.1")
beat(4, "There was no soap as we know it. Bathers rubbed oil into the skin, "
        "and then scraped it off again with a curved metal tool called a strigil, "
        "taking the dust and the sweat away with it.",
     "img/rm-strigil.jpg", source="F16")
beat(4, "A large bath led from warm rooms to hot ones, and then to a cold plunge. "
        "The tepidarium, the caldarium, and the frigidarium. [pause 2s] "
        "Great country houses like Pliny's had baths of their own.",
     "img/rm-bath-great.jpg", source="F16, F4 · Letters 5.6")
beat(4, "In the towns, the public baths were for nearly everyone. "
        "For a very small fee, a shopkeeper and a senator could sit in the same warm water. [pause 1s] "
        "They were places to talk, to do a little business, and to hear the news.",
     "img/rm-caracalla.jpg", source="F16")
beat(4, "Even here, Pliny's uncle would not rest. "
        "While he was being scraped and rubbed down, he listened to a reader, or dictated. [pause 1s] "
        "Once, at dinner, a friend made the reader go back over a word he had said wrongly. "
        "Did you understand it, the uncle asked? Yes. Then why make him go back? We have lost more than ten lines.",
     "img/rm-strigil.jpg", source="F9 · Letters 3.5")

# ======================================================================= V · DINNER AND DUSK
beat(5, "And then, at last, dinner. The cena. "
        "Martial's ninth hour was the time to sink into the cushions piled on the dining couches. [pause 1s] "
        "Romans of Pliny's class ate lying down, propped on one elbow, around a low table.",
     "img/rm-banquet.jpg", source="F11, F17")
beat(5, "Pliny dines with his wife, or with a few friends. While they eat, a book is read aloud to them. [pause 2s] "
        "Afterwards, they listen to a comic actor, or to a musician with a lyre.",
     "img/rm-reading-homer.jpg", source=P936)
beat(5, "In another letter, Pliny writes that Calpurnia collects his speeches, reads them, and learns them by heart. "
        "She sets his verses to music, and sings them to the lyre, "
        "taught, he says, by no master but love.",
     "img/rm-terentius-neo.jpg", source="F18 · Letters 4.19")
beat(5, "After dinner he walks with his household, some of them learned men, "
        "and they talk about anything at all. [pause 1s] "
        "And so, he writes, even the longest day is quickly done.",
     "img/rm-livia-garden.jpg", source=P936)
beat(5, "Not every day was the same. Sometimes he rode on horseback instead of in the carriage. "
        "Friends came over from the nearby towns. "
        "Sometimes he went hunting, but always with his writing tablets, "
        "so that even if he caught nothing, he still brought something home. [pause 1s] "
        "And his tenants came with their complaints. He never gave them enough of his time, in their opinion.",
     "img/rm-tiber-valley.jpg", source=P936)
beat(5, "Almost two thousand years later, much of his day still sounds familiar. "
        "A quiet hour to think before the world begins. A walk. A rest after lunch. "
        "A long bath, and dinner with the people you love. [pause 2s] "
        "The light fades over the Tuscan hills. The lamps are lit. "
        "And Pliny's long summer day comes gently to an end.",
     "img/rm-reading-homer.jpg")
beat(5, "Thank you for spending the day with us. [pause 1s] "
        "Next time, we travel to Egypt, to the village of the workers who carved the royal tombs. "
        "Until then, goodnight.",
     "img/rm-oil-lamp.jpg")
