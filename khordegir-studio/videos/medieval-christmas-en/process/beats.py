# -*- coding: utf-8 -*-
"""What Christmas Was Really Like for Medieval Peasants (Mazda Podcast, calm history) — SOURCE OF THE NARRATION.

Calm format (khordegir-studio/PRINCIPLES.md, "Mazda Podcast channel theme: calm night-time history", 2026-12-21):
~110 wpm, short even sentences, marked pauses, no hype / cliffhangers / re-hooks, never mentions sleep.
Every fact is logged in ../FACT-AUDIT.md (F-numbers below point there).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Pauses: "[pause 1s]" / "[pause 2s]" are read as silence (not words) by the clock in gen_en.py.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "THE LONGEST NIGHT", "short": "The longest night", "image": "img/wm-bruegel-fire.jpg"},
    {"title": "GETTING THE HOUSE READY", "short": "Getting the house ready", "image": "img/wm-holly-snow.jpg"},
    {"title": "CHRISTMAS DAY", "short": "Christmas Day", "image": "img/wm-trh-christmas-mass.jpg"},
    {"title": "TWELVE DAYS OF REST", "short": "Twelve days of rest", "image": "img/wm-bruegel-games.jpg"},
    {"title": "BACK TO THE PLOUGH", "short": "Back to the plough", "image": "img/wm-trh-magi.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, motion="zoom-in", **f):
    # alternate the two full-bleed photo templates (same look and slow motion) so no composition runs 3+ in a row
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    f["motion"] = motion
    B.append((act, tpl, say, f))


ORME = "Nicholas Orme, Going to Church in Medieval England (Yale UP extract, 2025)"
EH_GREEN = "English Heritage: A Short History of Christmas Greenery"
EH_FOOD = "English Heritage: Christmas Food, the Medieval Way"
BIRRELL = "Birrell, 'Peasants eating and drinking', Agricultural History Review 63 (2015)"
ELTON = "Elton (ed.), Rentalia et Custumaria (Somerset Record Society 5, 1891), introduction"

# =============================================================== WELCOME + 1 · THE LONGEST NIGHT ============
beat(1, "Welcome. Come in from the cold, and settle in for a while. [pause 2s] "
        "Tonight we travel back to an English village, some six or seven hundred years ago. "
        "It is deep December. The fields are bare, the lanes are frozen hard, and the evenings come early.",
     "img/wm-bruegel-hunters.jpg", "zoom-in", writer_note="Welcome. Soft, low, unhurried. Smile on 'settle in'.")
beat(1, "We will follow one village through its Christmas. "
        "Not the Christmas of kings, but the one ordinary families knew. [pause 2s] "
        "Customs changed from place to place, and century to century, "
        "so where the old records are thin, I will gently say so.",
     "img/wm-bruegel-town.jpg", "pan-left")
beat(1, "Late December is the darkest time of the year. The sun rises late. "
        "By the middle of the afternoon, it is already sinking again. [pause 2s] "
        "What work remains is done by daylight.",
     "img/wm-bruegel-fire.jpg", "zoom-out", text="I · The longest night", source="Peverley (Liverpool), Medieval Christmas — F1")
beat(1, "A peasant house is a long, low building of timber, with a roof of thatch. "
        "Inside, the main room is open all the way up to the rafters. [pause 1s] "
        "And in the middle of the floor, there is the hearth.",
     "img/wm-bayleaf.jpg", "drift-up", source="Dyer, AgHR 62 (2014); Historic England list entry 1011377 — F2")
beat(1, "There is no chimney. The smoke rises slowly, and finds its way out through a gap in the roof. [pause 1s] "
        "The fire is the heart of the home. It warms the room, it cooks the pottage, and it gives a soft orange light. "
        "The air smells of woodsmoke and straw.",
     "img/wm-trh-february.jpg", "zoom-in", source="Dyer, AgHR 62 (2014) — F2")
beat(1, "Across the lane stands the parish church. In these weeks, its services have a quieter tone. "
        "This is Advent, the season of waiting before Christmas. [pause 2s] "
        "For three or four weeks, two great hymns of praise fall silent, and the readings look ahead to the birth of Christ.",
     "img/wm-wharram-church.jpg", "zoom-in", source=f"{ORME} — F3")
beat(1, "Advent is also a time of fasting. Many people give up meat, and some give up cheese and eggs as well. "
        "Those who can afford it eat fish instead. [pause 1s] "
        "Not everyone kept it strictly. "
        "But Christmas Eve itself was a fast day, the last plain day before the feast.",
     "img/wm-trh-shepherds.jpg", "drift-up", source=f"London Museum; {ORME} — F4")
beat(1, "So the village waits. The cattle are kept close. [pause 2s] "
        "And in the cold blue evenings, families sit near the fire, and talk, and mend, and wait for Christmas.",
     "img/wm-bruegel-mill.jpg", "pan-right")

# =============================================================== 2 · GETTING THE HOUSE READY ==================
beat(2, "In the last days before Christmas, the village begins to prepare. "
        "People go out to the hedges and the woods to gather greenery. [pause 1s] "
        "Holly, with its dark leaves and red berries. Ivy, and bay, and whatever else is still green in the middle of winter.",
     "img/wm-holly-snow.jpg", "zoom-in", text="II · Getting the house ready", source=f"{EH_GREEN} — F5")
beat(2, "A London writer of the 1500s, John Stow, wrote that against the feast of Christmas, "
        "every man's house, and the parish churches too, were decked with holm, ivy, and bays. [pause 2s] "
        "In the towns, church accounts often record money paid for holly and ivy.",
     "img/wm-ivy-frost.jpg", "zoom-out", source=f"{EH_GREEN}; Stow, Survey of London; {ORME} — F5")
beat(2, "The two plants even had their own songs. In carols written down in the 1400s, "
        "holly and ivy argue playfully about which of them is master. [pause 1s] "
        "Holly stands in the hall, fair to behold, one carol says. Ivy stands outside the door, and she is sore a-cold.",
     "img/wm-bodley-dance.jpg", "pan-left", source="Metropolitan Museum: The Holly and the Ivy (15th-c. carol) — F6")
beat(2, "Many of us also picture a Yule log, hauled home and burned through the Christmas nights. "
        "It is a lovely picture. [pause 1s] "
        "But in England, clear records of a special Christmas log only appear in the 1600s, "
        "in the poems of Robert Herrick.",
     "img/wm-bruegel-fire.jpg", "pan-right", source="Herrick, Hesperides (1648); Hutton via Wikipedia 'Yule log' — F7")
beat(2, "There are older hints. On some Glastonbury Abbey manors in the 1200s, "
        "a tenant was given a log from the lord's wood against Christmas. [pause 1s] "
        "The Yule log of luck and saved brands belongs to later folklore. Tonight, we will simply let the fire burn.",
     "img/wm-penshurst-hall.jpg", "zoom-in", source=f"{ELTON}, p. 83 — F7")
beat(2, "The grain from the harvest has been threshed and stored. "
        "Some of the barley becomes malt, and the malt becomes ale. [pause 1s] "
        "Ale was the everyday drink of ordinary people. "
        "Christmas simply called for a little more of it.",
     "img/wm-luttrell-threshing.jpg", "pan-left", source=f"{EH_FOOD} — F8")
beat(2, "Earlier in the winter, families who kept a pig would often kill it, and salt the meat, or hang it in the smoke to keep. "
        "[pause 1s] A side of bacon above the hearth was a kind of quiet promise. "
        "When the fast was over, there would be something good to eat.",
     "img/wm-grimani-february.jpg", "drift-up", source="University of Liverpool (2023); Peverley — F9")

# =============================================================== 3 · CHRISTMAS DAY ===========================
beat(3, "Christmas Eve is quiet, and a little hungry. Then, in the dark, the church is lit with candles. [pause 2s] "
        "On this one day, a priest was allowed to say three Masses: at midnight, at dawn, and later in the morning.",
     "img/wm-trh-christmas-mass.jpg", "zoom-in", text="III · Christmas Day", source=f"{ORME} — F10")
beat(3, "Not every small parish managed all three. But the people come, wrapped in wool, "
        "and stand in the candlelight while the Latin is sung. [pause 2s] "
        "The great hymn of the angels, Glory to God in the highest, silent all through Advent, returns.",
     "img/wm-trh-nativity.jpg", "drift-up", source=f"{ORME} — F10")
beat(3, "Then home, to break the fast. [pause 1s] "
        "Mostly it was the same food as always, only more of it, and better. "
        "Good bread, a thick pottage, perhaps pork or bacon saved from the autumn, and plenty of ale. "
        "For many families, Christmas was one of the rare times of the year to eat meat.",
     "img/wm-trh-february.jpg", "pan-left", source=f"{EH_FOOD}; University of Liverpool (2023) — F11")
beat(3, "On some manors, the season held another meal: a dinner in the lord's hall. [pause 1s] "
        "It was not quite a gift. Tenants often owed the lord something at Christmas, usually hens, "
        "and sometimes bread or a few pence. And the custom of the manor gave them a meal in return.",
     "img/wm-penshurst-hall.jpg", "pan-right", source=f"{BIRRELL}; Cheyney, English Manorial Documents — F12")
beat(3, "The old records can be wonderfully exact. On some Glastonbury Abbey manors in the 1200s, "
        "each tenant brought his own plate and cup, and a cloth, if he wished to eat off a cloth. [pause 1s] "
        "He also brought a bundle of brushwood to cook his food. If he did not, the custom says, his greens would be served raw.",
     "img/wm-luttrell-table.jpg", "zoom-in", source=f"{ELTON}; {BIRRELL} — F13")
beat(3, "At North Curry, in Somerset, a record of 1314 promised some tenants beef and bacon with mustard, "
        "and as much ale as they would drink that day. [pause 1s] "
        "At Bleadon, the better-off tenants could sit and drink after dinner, "
        "but only while it was light enough to need no candles.",
     "img/wm-bodley-feast.jpg", "pan-left", source=f"{BIRRELL} (Homans 1941, p. 358; Smirke 1849) — F14")
beat(3, "Picture the hall: a long table, smoke drifting up into the rafters, the smell of meat and woodsmoke. [pause 2s] "
        "And afterwards, the walk home along a dark lane, to a cottage fire banked low and waiting.",
     "img/wm-bruegel-town.jpg", "zoom-out")

# =============================================================== 4 · TWELVE DAYS OF REST =====================
beat(4, "Christmas did not end on Christmas Day. It was a season of twelve days. [pause 1s] "
        "As early as the late 800s, the laws of King Alfred granted free men twelve days at Christmas, free from work.",
     "img/wm-bruegel-games.jpg", "pan-right", text="IV · Twelve days of rest",
     source="Laws of King Alfred, c. 43 (Fordham Medieval Sourcebook); London Museum — F15")
beat(4, "Centuries later, manor records still set Christmas apart. "
        "The labour tenants owed on the lord's land was often excused in the weeks of Christmas, Easter and Pentecost. "
        "[pause 1s] Hired labourers and servants probably had shorter holidays. But for a while, the lord's fields lay quiet.",
     "img/wm-bruegel-mill.jpg", "zoom-in", source=f"Cheyney, English Manorial Documents; {ELTON}; {ORME} — F16")
beat(4, "What filled the long evenings? Music, and dancing, and games. [pause 1s] "
        "The word carol probably comes from an old French word for a ring dance with singing. "
        "A chorus came round again after every verse, as the circle turned. "
        "Of the five hundred or so medieval English carols that survive, more than half are about Christmas.",
     "img/wm-bodley-dance.jpg", "pan-right", source="English Heritage: The Battle Abbey Carol (M. Carter) — F17")
beat(4, "There were disguises, too. By the 1300s, records describe mumming: "
        "people in masks and strange costumes, going from house to house in the winter dark, often without a word. "
        "[pause 1s] The spoken mummers' plays that many people know today, with Saint George and the Doctor, "
        "came much later, in the 1700s.",
     "img/wm-bodley-mummers.jpg", "zoom-in", source="Traditional Drama Research Group (folkplay.info); Millington, PhD thesis (2002) — F18")
beat(4, "And the Lord of Misrule? He was real, but he belonged mostly to great households and the royal court. "
        "[pause 1s] Henry the Seventh paid one to lead the revels in the 1490s. "
        "He is mostly a late medieval and Tudor figure, not a village one.",
     "img/wm-trh-january.jpg", "pan-left", source="English Heritage: The Lord of Misrule (M. Carter); Chambers via Early Theatre 10.1 (2007) — F19")
beat(4, "In the village, the holiday was simpler. Neighbours visited. "
        "Wassailers went from door to door with good wishes, and a drink to share. [pause 2s] "
        "Twelve days of short light and long evenings. Of fire, and food, and company.",
     "img/wm-bruegel-games.jpg", "zoom-out", source="London Museum — F20")

# =============================================================== 5 · BACK TO THE PLOUGH ======================
beat(5, "On the sixth of January came the Epiphany, the feast of the three kings, and the twelve days were done. "
        "[pause 1s] In England, it was called Twelfth Day, and the evening before it was Twelfth Night.",
     "img/wm-trh-magi.jpg", "drift-up", text="V · Back to the plough", source="Reading Museum (A. Lawrence-Mathers); London Museum — F21")
beat(5, "Then the work began again. In time, the first Monday after Twelfth Day came to be called Plough Monday, "
        "when the ploughing season began. [pause 1s] "
        "One of the earliest records comes from Durham, in 1413. "
        "Men dragging a plough on the day after Epiphany were given four pence.",
     "img/wm-trh-march.jpg", "pan-right", source="REED North-East (Durham Priory almoner, 1413); Museum of English Rural Life — F22")
beat(5, "In some parishes, especially in the east of England, a candle burned in the church for the ploughmen, "
        "a plough light, asking a blessing on the year's work. [pause 1s] "
        "In some places, a plough was drawn around the village, to gather a little money for the church.",
     "img/wm-golfbook-plough.jpg", "zoom-in", source="Museum of English Rural Life; Wikipedia 'Plough Monday' — F23")
beat(5, "Slowly, the village returns to its rhythm. The oxen are yoked. The first furrows open in the cold ground. "
        "[pause 2s] And each evening, the light lingers a little longer than the evening before.",
     "img/wm-frost-sunrise.jpg", "zoom-out")
beat(5, "At the start of February comes Candlemas, when candles are carried to church to be blessed, "
        "and the Christmas season quietly ends. [pause 2s] "
        "Thank you for spending this time with me, in a village of long ago. "
        "If you enjoyed it, you are welcome to subscribe, and join me for another quiet story soon. [pause 2s] "
        "Until then, keep warm, and be well.",
     "img/wm-bruegel-hunters.jpg", "zoom-out", source=f"London Museum; {ORME} — F24")
