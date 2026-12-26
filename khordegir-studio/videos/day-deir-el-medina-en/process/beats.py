# -*- coding: utf-8 -*-
"""What Was Life Like for the Workers Who Built Egypt's Royal Tombs? (Mazda Podcast · A Day in the Ancient World, Ep 2) — SOURCE OF THE NARRATION.

Calm format (PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World", hook rules §4b of the
series plan): ~110 wpm, short even sentences, marked pauses, no gore, never mentions sleep.
Owner direction for this episode (2026-12-24): story craft of the history videos that broke out (Johnny Harris, Fall of
Civilizations, Kurzgesagt, OverSimplified, Vox): a vivid true human moment first, a burning question inside 15 s, a payoff
promise, open loops that are PAID OFF later (never left hanging), named people with stakes, escalation (daily life → the
strain of late rations → the first recorded strike as the climax), surprising numbers, a gentle question or reveal every
60–90 s, and a resonant last line. Told in the calm voice: questions are asked softly, no hype words, no shock.
Open loops and where they are paid:  "why keep a list like this?" (b1) → b13–b15 · "why did they put down their tools?" (b2) →
b24–b29 · "hold on to that name" (b13) → b14–b19 · "what happens when the pay doesn't come?" (b24) → b25–b29.

Anchor sources: the absence register ostracon BM EA 5634 (year 40 of Ramesses II, c. 1250 BC); the scribe Kenherkhepeshef and
his library incl. the dream book (P. Chester Beatty III, BM EA 10683); the Turin Strike Papyrus (Museo Egizio Cat. 1880, year 29
of Ramesses III, Frandsen's translation). Every fact is logged in ../FACT-AUDIT.md (F-numbers below point there).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "THE DAY SEBA STAYED HOME", "short": "The day Seba stayed home", "image": "img/dm-absence-turin.jpg"},
    {"title": "OVER THE HILL TO THE KING'S TOMB", "short": "Over the hill to the king's tomb", "image": "img/dm-qurn.jpg"},
    {"title": "THE SCRIBE AND HIS PAPERS", "short": "The scribe and his papers", "image": "img/dm-papyrus-kiseleff.jpg"},
    {"title": "PAID IN BREAD AND BEER", "short": "Paid in bread and beer", "image": "img/dm-fields-iaru.jpg"},
    {"title": "WE ARE HUNGRY", "short": "We are hungry", "image": "img/dm-granary.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    B.append((act, tpl, say, f))


REG = "BM EA 5634 (absence register)"
STRIKE = "Turin Strike Papyrus (Cat. 1880), tr. Frandsen"
DREAM = "P. Chester Beatty III (BM EA 10683), ed. Gardiner 1935"

# ======================================================================= I · THE DAY SEBA STAYED HOME
beat(1, "More than three thousand two hundred years ago, a man named Seba missed a day of work, and we know exactly why. [pause 1s] "
        "The scorpion stung him. [pause 1s] "
        "How can we possibly know that? Because someone wrote it down, in red ink, on a flake of limestone. And that stone still exists.",
     "img/dm-absence-turin.jpg", writer_note="Cold open. Quiet, a little amused; a small pause before 'The scorpion stung him.'", source="F1 · " + REG)
beat(1, "On the same stone are forty names, and almost a year of excuses. Ill. Bad eyes. Brewing beer. [pause 1s] "
        "These men carved and painted the tombs of the pharaohs. [pause 1s] "
        "By the end of tonight, you'll know how they worked in the dark, what they were paid, what they feared, "
        "and why, a century later, their village did something no workers had done before, as far as we know. They put down their tools.",
     "img/dm-scorpion-report.jpg", writer_note="The payoff promise. Even, unhurried; the last line soft.", source="F1, F10")
beat(1, "Welcome to Mazda Podcast. Pour yourself something warm, and settle in. [pause 1s] "
        "Tonight we spend a day in Deir el-Medina, a village on the west bank of the Nile, across from modern Luxor. [pause 1s] "
        "Its own people called it the Place of Truth.",
     "img/dm-village-aerial.jpg", source="F2")
beat(1, "Why do we know it so well? [pause 1s] Because its people wrote on everything. "
        "Papyrus was costly, but limestone chips were free: letters, receipts, lists, school lessons. [pause 1s] "
        "In one great pit by the village, archaeologists found about five thousand of them.",
     "img/dm-great-pit.jpg", source="F2, F3")
beat(1, "Seba's stone is one of the largest, about the size of a serving tray. It is in the British Museum, number EA 5634. [pause 1s] "
        "At the top, a date: year forty of Ramesses the Second, around 1250 BC. [pause 1s] "
        "So, what was that list really for?",
     "img/dm-ostraca-leiden.jpg", source="F1 · " + REG)

# ======================================================================= II · OVER THE HILL TO THE KING'S TOMB
beat(2, "The village sits in a narrow, sun-baked valley: about seventy houses along one main street. [pause 1s] "
        "Mud brick on stone, whitewashed. A front room with a little shrine, a living room, a cellar, "
        "a kitchen open to the sky, and stairs to the flat roof.",
     "img/dm-village-2016.jpg", source="F2")
beat(2, "Nothing grew here, and there was no well. [pause 1s] "
        "Water, fish, vegetables and firewood came up from the green valley, brought by carriers paid by the state. [pause 1s] "
        "It was a village with one purpose. And that purpose lay over the hill.",
     "img/dm-village-nile.jpg", source="F2, F8")
beat(2, "On a working morning, the men climb a steep path over the cliffs, into the Valley of the Kings. [pause 1s] "
        "Above it rises a peak shaped like a pyramid. A goddess lived there, they believed, a cobra called Meretseger. "
        "Her name means She Who Loves Silence.",
     "img/dm-qurn.jpg", source="F3, F5")
beat(2, "The crew was split like a ship's crew, into a right side and a left side, each with a foreman. [pause 1s] "
        "The Egyptian week had ten days: eight of work, two off. "
        "On working nights, the men often stayed in stone huts up on the pass, close to the tomb.",
     "img/dm-huts-1905.jpg", source="F3")
beat(2, "And the work? [pause 1s] Stonecutters chipped corridors deep into the hill. Plasterers smoothed the walls. "
        "Draughtsmen sketched in red, a master corrected in black, and then came the sculptors and painters. [pause 1s] "
        "Two shifts a day, about four hours each, with a meal between.",
     "img/dm-pashedu.jpg", source="F3, F4")
beat(2, "Deep inside, there was no daylight at all. [pause 1s] "
        "They worked by lamps: twisted linen wicks, greased with fat. Salt, it seems, kept them from smoking. [pause 1s] "
        "Every wick was counted out, morning and afternoon, and written down.",
     "img/dm-inherkhau.jpg", source="F4")
beat(2, "The goddess's mountain had its fears. [pause 1s] "
        "A draughtsman named Neferabu set up a stone to her, after an illness he blamed on his own wrongdoing. "
        "I called to the wind, he wrote, and it came not to me. [pause 1s] "
        "Then she came to him as a sweet breeze. Beware the Peak, he warns. There is a lion within her.",
     "img/dm-stela-amennakht.jpg", writer_note="Neferabu's words: plainly, a touch slower.", source="F5 · stela of Neferabu (Turin)")

# ======================================================================= III · THE SCRIBE AND HIS PAPERS
beat(3, "So, who was keeping the list? [pause 1s] "
        "Every crew had a scribe of the tomb, noting who came and who did not, the tools, the wicks, the grain. [pause 1s] "
        "We don't know who wrote Seba's stone. But in those years, the scribe of the tomb was a man named Kenherkhepeshef. "
        "Hold on to that name.",
     "img/dm-vizier-report.jpg", source="F1, F6")
beat(3, "He held the post for more than forty years. [pause 1s] "
        "Egyptologists know his writing at a glance, because it is famously messy. One great scholar called it execrable. [pause 1s] "
        "A receipt for lamps, found inside a royal tomb, was known as his by the handwriting alone.",
     "img/dm-letter-mose.jpg", writer_note="A faint smile on 'execrable'.", source="F6")
beat(3, "Now look again at the excuses. [pause 1s] "
        "A man named Pennub was off one day carrying stones for the scribe. Others were away with the boss, on private jobs. "
        "That was allowed, in moderation. [pause 1s] "
        "But Kenherkhepeshef himself was accused of using the king's workmen for his own projects.",
     "img/dm-absence-turin.jpg", source="F1, F6 · " + REG)
beat(3, "The other excuses are wonderfully human. [pause 1s] "
        "Ten men stayed home because a wife or daughter was menstruating. "
        "A man called Paherypedjet was away again and again, making remedies: the village healer, it seems. [pause 1s] "
        "And brewing beer comes up mostly before festivals.",
     "img/dm-rations-ostracon.jpg", source="F1, F9 · " + REG)
beat(3, "But the most surprising thing he left was not a list. [pause 1s] "
        "In 1928, French archaeologists found papyri that had belonged to Kenherkhepeshef and his family. "
        "Among them was a book for reading dreams, [pause 1s] "
        "one of the oldest known anywhere, and perhaps already old when he owned it.",
     "img/dm-papyrus-kiseleff.jpg", source="F6, F7 · " + DREAM)
beat(3, "Every line begins the same way. If a man sees himself in a dream... [pause 1s] "
        "a large cat: good, a big harvest. "
        "Being given white bread: good, something will make his face light up. "
        "Looking out of a window: good, his cry will be heard. [pause 1s] "
        "The word bad is always in red.",
     "img/dm-cat-ostracon.jpg", source="F7 · " + DREAM)
beat(3, "On the back, in his untidy hand, he copied a poem about the king's battle at Kadesh, and a letter to the vizier. [pause 1s] "
        "Later, another owner found a blank space on the roll and wrote in his own name. [pause 1s] "
        "People have always liked to sign a good book.",
     "img/dm-cat-geese.jpg", source="F7 · " + DREAM)
beat(3, "Quarrels went to the village's own court: a foreman, a scribe and senior workmen. "
        "One case dragged on for eleven years. [pause 1s] "
        "For harder questions, they asked a god: the statue of a long-dead king, Amenhotep the First, carried by priests. "
        "Is it he who stole my goods? If the statue dipped forward, yes.",
     "img/dm-amenhotep.jpg", source="F11")

# ======================================================================= IV · PAID IN BREAD AND BEER
beat(4, "So what did the work earn? [pause 1s] There were no coins. "
        "Each month, a workman got four sacks of emmer wheat for bread, and a sack and a half of barley for beer. "
        "About four hundred litres of grain. [pause 1s] "
        "Up to three times what a farm worker might earn.",
     "img/dm-rations-ostracon.jpg", source="F8")
beat(4, "Then came fish, vegetables, water, firewood, and at great festivals, extra food and drink. [pause 1s] "
        "At home the women ground the grain and baked, and the brewing was run by the mistress of the house. "
        "So brewing beer, as an excuse, was a family affair.",
     "img/dm-sennedjem-harvest.jpg", source="F8, F9")
beat(4, "On days off, the men worked for themselves: private orders for coffins and furniture, and their own tombs beside the village. [pause 1s] "
        "One of them, Sennedjem, painted himself and his wife Iineferti harvesting in a paradise of endless fields. "
        "A workman's tomb, and one of the loveliest in Egypt.",
     "img/dm-fields-iaru.jpg", source="F12")
beat(4, "For generations, the system held. Paying the workers was part of maat, the right order of the world. [pause 1s] "
        "But under Ramesses the Third, Egypt was under strain, and the grain began to come late. [pause 1s] "
        "So what happens when the pay doesn't come?",
     "img/dm-village-ruins.jpg", source="F10, F14")

# ======================================================================= V · WE ARE HUNGRY
beat(5, "Year twenty-nine of Ramesses the Third, around 1157 BC. The scribe Amennakht writes: [pause 1s] "
        "Today the crew passed the five guard-posts of the tomb, saying: We are hungry. Eighteen days have already passed in this month. "
        "And they sat down at the back of the temple of Thutmose the Third.",
     "img/dm-papyrus-kiseleff.jpg", writer_note="The climax, in the calm voice: read the papyrus plainly; 'We are hungry' quiet, not shouted.", source="F10 · " + STRIKE)
beat(5, "Officials came and called them back inside. The men swore great oaths, and stayed. [pause 1s] "
        "Over the next two days they moved on to the great temple of Ramesses the Second, the Ramesseum, "
        "with its long rows of grain stores. They spent the night at its gate.",
     "img/dm-granary.jpg", source="F10, F15 · " + STRIKE)
beat(5, "Then they said why. [pause 1s] "
        "Hunger and thirst have driven us to this. There is no clothing, no ointment, no fish, no vegetables. [pause 1s] "
        "Send to Pharaoh, our good lord, and to the vizier, our superior, so that we may be supplied.",
     "img/dm-ramesseum.jpg", writer_note="The strikers' own words: even and slow.", source="F10 · " + STRIKE)
beat(5, "And it worked, at first. That same day, the late ration was handed out. [pause 1s] "
        "But over the months that followed, the crew walked out again and again, whenever the grain ran short, "
        "and sat by the temples until someone listened.",
     "img/dm-kv-1870s.jpg", source="F10 · " + STRIKE)
beat(5, "The vizier himself sent word. [pause 1s] "
        "It so happens, he said, that there is nothing in the granaries. But I shall give you what I have found. [pause 1s] "
        "Not quite a victory. But workers had stopped together, and made the most powerful men in Egypt answer. "
        "It is the earliest strike we know of.",
     "img/dm-stela-nakhtimen.jpg", source="F10 · " + STRIKE)
beat(5, "The village lasted about another century. Then, around 1100 BC, its people moved away, and the sand crept over the houses. [pause 1s] "
        "Archaeologists dug it out again in the last century: the street, the tombs, and that great pit of written stones.",
     "img/dm-village-2016.jpg", source="F2, F14")
beat(5, "The light fades on the Peak, as it did for them. In London, a flake of limestone still says that Seba was stung by a scorpion. [pause 2s] "
        "We will never see their faces. But we know their names, their excuses, their wages, and the day they said, we are hungry. [pause 1s] "
        "Kings built these tombs to be remembered forever. It is the workers who are still talking.",
     "img/dm-qurn-cliffs.jpg", writer_note="The resonant last line: slow, warm, let it land.", source="F1, F10")
beat(5, "Thank you for spending the day with us. [pause 1s] "
        "Next time, we go to Persepolis, in ancient Persia, where clay tablets record the pay of the people who built a palace, "
        "and an extra ration for new mothers. Until then, goodnight.",
     "img/dm-neferabu.jpg", source="series plan Ep 3")
