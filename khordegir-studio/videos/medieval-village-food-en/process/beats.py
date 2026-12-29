# -*- coding: utf-8 -*-
"""What Medieval Villagers Ate Through the Year (Mazda Podcast, calm history) — SOURCE OF THE NARRATION.

Episode 4 of the playlist "Calm Medieval Life | History for Bedtime" (playlists/calm-medieval-life.yaml): the same English
village as episodes 1–2, c. 1250–1450, followed through one year of food: bread, pottage, ale, fish days, harvest and
Martinmas. Calm format (khordegir-studio/PRINCIPLES.md, "Mazda Podcast channel theme: calm night-time history", 2026-12-21):
~110 wpm, short even sentences, marked pauses, no hype / cliffhangers / re-hooks, never mentions sleep.
Every fact is logged in ../FACT-AUDIT.md (F-numbers below point there).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Pauses: "[pause 1s]" / "[pause 2s]" are read as silence (not words) by the clock in gen_en.py.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "DAILY BREAD", "short": "Daily bread", "image": "img/lut-mill.jpg"},
    {"title": "THE POTTAGE POT", "short": "The pottage pot", "image": "img/tac-leeks.jpg"},
    {"title": "A CUP OF ALE", "short": "A cup of ale", "image": "img/wm-bodley-feast.jpg"},
    {"title": "FISH DAYS AND HARVEST", "short": "Fish days and harvest", "image": "img/bruegel-harvesters.jpg"},
    {"title": "MARTINMAS", "short": "Martinmas", "image": "img/trh-november.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, motion="zoom-in", **f):
    # alternate the two full-bleed photo templates (same look and slow motion) so no composition runs 3+ in a row
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    f["motion"] = motion
    B.append((act, tpl, say, f))


DYER88 = "Dyer, 'Changes in diet in the late Middle Ages', AgHR 36 (1988)"
DYER23 = "Dyer, 'A simple food with many meanings: bread', JMH 49 (2023)"
LAPOUTRE = "La Poutré, 'The contribution of legumes', AgHR 63 (2015)"
SMITH = "R. Smith, Ale-brewing, ale-houses and ale-selling in medieval Suffolk"

# =============================================================== WELCOME + 1 · DAILY BREAD ============
beat(1, "Welcome. Come in, and sit down by the fire for a while. [pause 2s] "
        "In a small house in an English village, some six or seven hundred years ago, a pot is simmering at the edge of the hearth. "
        "There is a smell of woodsmoke, and leeks, and warm bread. A jug of ale stands on the table.",
     "img/wm-trh-february.jpg", "zoom-in", writer_note="Welcome. Soft and warm. Let the smells land.")
beat(1, "What was in that pot? [pause 1s] And how did it change, as the year turned, from the dark of winter "
        "to the long days of harvest, and back again? [pause 2s] "
        "Tonight, we will follow one village through a year of meals.",
     "img/wm-bayleaf.jpg", "pan-left")
beat(1, "Food changed from place to place, from rich to poor, and from one century to the next. "
        "So where the old records are thin, I will gently say so. [pause 1s] "
        "But one thing is clear. For most people, most of what they ate came from grain.",
     "img/wm-luttrell-threshing.jpg", "zoom-out")
beat(1, "Around the year thirteen hundred, grain may have given an ordinary family about four fifths of all it ate. "
        "[pause 1s] It came to the table in three ways: as bread, as ale, and as pottage, a thick, slow-cooked soup.",
     "img/lut-mill.jpg", "drift-up", source=f"JMH 49 (2023), Peasants and food security; Oxford Academic (Woolgar) — F1")
beat(1, "The grain is threshed in the barn, then taken to the mill. "
        "In the Luttrell Psalter, made in Lincolnshire around thirteen thirty, a little watermill sits at the foot of a page, "
        "its wheel turning in a blue stream. [pause 2s] The flour comes home in a sack.",
     "img/lut-mill.jpg", "zoom-in", source="British Library, Luttrell Psalter f. 181 (Commons) — F2")
beat(1, "Bread is not always white. Wheat is the finest grain, but many loaves are made of barley, or rye, "
        "or maslin, a mixture of wheat and rye. [pause 1s] "
        "In parts of the north and the south-west, people also ate bread made from oats.",
     "img/wm-bruegel-mill.jpg", "pan-right", source=f"{DYER23} — F3")
beat(1, "Some families bake their own loaves, and a flat loaf of barley or rye can be cooked on a hot stone by the fire. "
        "[pause 1s] Others buy their bread from a baker. "
        "Either way, the smell of fresh bread is one of the good smells of home.",
     "img/wm-trh-february-full.jpg", "zoom-in", source=f"{DYER23}; Davis, Economic History Review 57 (2004) — F3")

# =============================================================== 2 · THE POTTAGE POT ============
beat(2, "At the heart of the kitchen is the pot. Nearly every household, even a modest one, "
        "had a metal pot or pan, usually of brass, hung over the fire or set among the embers. [pause 1s] "
        "And in it, most days, there is pottage.",
     "img/wm-bruegel-fire.jpg", "zoom-in", text="II · The pottage pot", source=f"{DYER23}; Dyer, AgHR 62 (2014) — F4")
beat(2, "Pottage was the cheapest way to turn grain into a meal. "
        "It was usually made mainly of oats, and of peas and beans, with nothing wasted. [pause 2s] "
        "It simmers slowly, and thickens, and fills the house with its smell.",
     "img/tac-leeks.jpg", "pan-left", source=f"{LAPOUTRE} — F5")
beat(2, "Peas and beans were quietly important. Dried, they kept all winter. "
        "And as a source of food and strength, peas were about eight times cheaper than milk or meat. [pause 1s] "
        "No wonder they went into the pot so often.",
     "img/wm-luttrell-table.jpg", "zoom-out", source=f"{LAPOUTRE} — F6")
beat(2, "From the garden behind the house come leeks, onions and garlic, and cabbages, "
        "and whatever green herbs are growing by the door. [pause 1s] "
        "They go into the pottage too, and give it its colour and its taste.",
     "img/tac-cabbage.jpg", "drift-up", source="TU Dublin, Craving Difference (pottage with pulses, onions, leeks, garlic, cabbage, potherbs) — F7")
beat(2, "Leeks mattered so much that one old English word for a kitchen garden was leek-tun: a leek enclosure. "
        "[pause 1s] It still lives on in village names, like Leighton and Laughton. "
        "[pause 2s] Not a flower bed, but a little plot of good things for the pot.",
     "img/tac-onions.jpg", "zoom-in", source="Bosworth-Toller, leác-tún; Middle English Dictionary, leigh-toun; SNSBI, Tūn — F8")
beat(2, "On ordinary days, meat is a small thing: a piece of bacon from the side hanging in the smoke, "
        "cut thin, and stirred into the pot. [pause 1s] "
        "For many families, the real strength came from milk, cheese and eggs.",
     "img/tac-garlic.jpg", "pan-right", source="Müldner & Richards, J. Archaeol. Sci. 32 (2005); Dyer 1988 — F9")
beat(2, "Behind some houses grows an apple tree, or a pear. In autumn the fruit is eaten fresh, or kept in a cool corner. "
        "[pause 1s] In the south and west, apples were pressed for cider. "
        "On some southern manors, before the great plague, the harvest workers were given more cider than ale.",
     "img/tac-cabbage.jpg", "zoom-out", source=f"{DYER88} (cider on southern manors before 1349) — F9")

# =============================================================== 3 · A CUP OF ALE ============
beat(3, "And to drink, there is ale. Ale is part of every meal, for young and old. "
        "It is made from malted grain, usually barley, and water, and yeast. [pause 1s] "
        "It is weaker than most beer today, a little sweet, and thick.",
     "img/wm-bodley-feast.jpg", "zoom-out", text="III · A cup of ale", source=f"{SMITH}; Oxford Companion to Beer — F10")
beat(3, "Ale was not the only drink. People drank milk, and whey, and plain water too, when it was clean and close at hand. "
        "[pause 1s] At Sedgeford, in Norfolk, the harvest workers of the twelve hundreds had ale, milk and water to drink.",
     "img/wm-bruegel-mill.jpg", "pan-left", source=f"{DYER88} — F10")
beat(3, "English ale of this time has no hops, so it does not keep. Within a week it turns sour. "
        "[pause 1s] So brewing is done often, every few days, and it is mostly done by women, "
        "with a big pot, a vat, a ladle and a straining cloth.",
     "img/wm-trh-february-full.jpg", "drift-up", source=f"{SMITH}; JSTOR Daily (Bennett) — F11")
beat(3, "A woman who brews a little more than her family needs can sell the rest to her neighbours. "
        "[pause 2s] In many villages, a pole or a bush hung outside a door meant that fresh ale was ready.",
     "img/wm-bruegel-town.jpg", "zoom-in", source="Endeavors (UNC), When Brewing Was Women's Work; Forgotten Feasts — F12")
beat(3, "Ale mattered so much that, in the twelve hundreds, a royal law, the Assize of Bread and Ale, "
        "tied the price of ale to the price of grain. [pause 1s] "
        "In the villages, officers called ale tasters checked that it was good, and sold at the right measure.",
     "img/wm-luttrell-table.jpg", "pan-left", source="Fordham Medieval Sourcebook, Assize of Bread and Beer; Bennett (1996) — F13")
beat(3, "Hops came later. Beer brewed with hops arrived in England from the Low Countries in the fourteen hundreds, "
        "and only slowly took ale's place. [pause 2s] For now, the ale is fresh, and plain, and close to home.",
     "img/wm-bodley-feast.jpg", "drift-up", source="Herefordshire Through Time (Hammond); Tudor Times — F14")

# =============================================================== 4 · FISH DAYS AND HARVEST ============
beat(4, "The Church gave the year its own rhythm of food. "
        "On fast days, no meat was eaten: on Fridays, often on Wednesdays and Saturdays too, "
        "on the eves of great feasts, and all through Lent. [pause 1s] "
        "By thirteen hundred, on paper, that came to about half the days of the year.",
     "img/tac-fish.jpg", "zoom-in", text="IV · Fish days and harvest", source="Kowaleski, Fishing in medieval England; History Today, Fast or Feasten? — F15")
beat(4, "The very poor, the old, the young and the sick were excused, and not everyone kept every day. "
        "[pause 1s] But on the fish days, those who could buy it ate fish. "
        "Far from the sea, that meant salted herring, or dried cod, called stockfish.",
     "img/tac-fish.jpg", "pan-right", source="Henisch, Fast and Feast; Kowaleski; Dyer 1988 — F16")
beat(4, "In Lent, eggs and butter and cheese were set aside as well. "
        "[pause 2s] So when Easter came, after forty days, the first eggs and the first cheese tasted very good indeed.",
     "img/wm-trh-march.jpg", "zoom-out", source="Woolgar, The Culture of Food in England 1200–1500 — F17")
beat(4, "Then come the long days of summer, and the harvest. "
        "On many manors, the tenants owed days of work in the lord's fields, and on those days the lord fed them. "
        "[pause 1s] The old records list these meals with care.",
     "img/bruegel-harvesters.jpg", "traverse-right", source="Birrell, AgHR 63 (2015) — F18")
beat(4, "On one manor in Essex, a note explains exactly what the workers would get. "
        "At midday, a wheaten loaf, milk and cheese. [pause 1s] "
        "In the evening, a wheaten loaf, ale, pottage, a platter of meat, and a dish of bread and milk with cheese.",
     "img/bruegel-harvesters.jpg", "push-in", source="Birrell, AgHR 63 (2015), Lawling custumal — F18")
beat(4, "Herring, a cheap food, was often counted out by the fish. [pause 1s] "
        "So many herrings for each worker, a loaf of a set size, a piece of cheese, a measure of ale. "
        "[pause 2s] The careful lines of the manor clerk still read almost like a menu.",
     "img/tac-fish.jpg", "drift-up", source="Birrell, AgHR 63 (2015) (Hadleigh: herrings counted) — F18")
beat(4, "At Sedgeford, in Norfolk, the lord's accounts record the food for the harvest workers year after year, "
        "for nearly two centuries. [pause 1s] "
        "In the twelve hundreds, it was mostly bread, some of it barley, with cheese, a little bacon or herring, and some ale.",
     "img/trh-july.jpg", "pan-left", source=f"{DYER88} — F19")
beat(4, "By the fourteen hundreds, the picture had changed. Wheat bread, nearly a gallon of ale a day, "
        "and large portions of fresh meat. [pause 2s] "
        "After the great plague of the thirteen forties, there were fewer people and more land, "
        "and those who worked the land, on the whole, ate better.",
     "img/bruegel-harvesters.jpg", "drift-up", source=f"{DYER88}; Sapoznik, AgHR 61 (2013) — F20")

# =============================================================== 5 · MARTINMAS ============
beat(5, "As autumn comes, the pigs are turned out into the woods, to fatten on fallen acorns. "
        "[pause 1s] In the painted calendars, November shows a swineherd beating the branches of an oak, "
        "and his pigs feeding underneath.",
     "img/trh-november.jpg", "zoom-in", text="V · Martinmas", source="Très Riches Heures, November (Musée Condé); V&A, Labours of the Months — F21")
beat(5, "Around Martinmas, the eleventh of November, and on into December, "
        "many animals were killed, because there would not be enough fodder to feed them all winter. [pause 1s] "
        "Nothing was wasted.",
     "img/grimani-december.jpg", "pan-right", source="V&A, Labours of the Months; Nidderdale farming calendar — F22")
beat(5, "The meat was salted, or hung in the smoke above the hearth, to keep through the cold months. "
        "[pause 2s] A side of bacon in the rafters was a quiet comfort: "
        "there would be something good to stir into the pot, long after the autumn had gone.",
     "img/wm-grimani-february.jpg", "zoom-out", source=f"{DYER88} (bacon); episode 1 F9 — F22")
beat(5, "As the year ends, the stores are full again: sacks of grain, dried peas and beans, "
        "a little salt, a crock of butter, a cheese or two. [pause 2s] "
        "And soon it will be Christmas, with its feast, and its twelve quiet days.",
     "img/wm-bayleaf.jpg", "drift-up")
beat(5, "And so the year comes round again. Bread from the mill. Pottage at the edge of the fire. "
        "Ale fresh from the jug. Fish on Fridays, a feast at harvest, and bacon in the winter. [pause 2s] "
        "Simple food, eaten together, in its season.",
     "img/wm-bruegel-hunters.jpg", "pan-left")
beat(5, "Thank you for sharing this year of meals with me, in a village of long ago. [pause 1s] "
        "If you enjoyed it, you are welcome to subscribe, and join me for another quiet story from the medieval world soon. "
        "[pause 2s] Until then, keep warm, and be well.",
     "img/wm-trh-february.jpg", "drift-up", writer_note="Close. Slowest of all. Soft and sincere.")
