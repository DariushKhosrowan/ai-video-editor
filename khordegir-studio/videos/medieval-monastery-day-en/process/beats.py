# -*- coding: utf-8 -*-
"""A Quiet Day Inside a Medieval Monastery (Mazda Podcast, calm history) — SOURCE OF THE NARRATION.

Episode 3 of the playlist "Calm Medieval Life | History for Bedtime" (playlists/calm-medieval-life.yaml).
One winter day at Rievaulx Abbey (North Yorkshire) in the 1160s, under Abbot Aelred, following the Rule of St Benedict.
Calm format (khordegir-studio/PRINCIPLES.md, "Mazda Podcast channel theme: calm night-time history", 2026-12-21):
~110 wpm, short even sentences, marked pauses, no hype / cliffhangers / re-hooks, never mentions sleep.
Every fact is logged in ../FACT-AUDIT.md (F-numbers below point there).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Pauses: "[pause 1s]" / "[pause 2s]" are read as silence (not words) by the clock in gen_en.py.
Pictures: img/ files from `python3 -m khordegir generate` (../generate.yaml, real PD/CC, grade: calm), high-resolution
versions in img/hd/ (process/images.py) and the muted PD/CC clips shared with episode 1 (img/clips/); see process/visuals.py.
"""

CHAPTERS = [
    {"title": "THE VALLEY", "short": "The valley", "image": "img/rv-girtin.jpg"},
    {"title": "BEFORE THE DAWN", "short": "Before the dawn", "image": "img/fa-arch-sky.jpg"},
    {"title": "MORNING IN THE CLOISTER", "short": "Morning in the cloister", "image": "img/rv-arches.jpg"},
    {"title": "FIRE AND BREAD", "short": "Fire and bread", "image": "img/se-calefactory.jpg"},
    {"title": "THE QUIET HOURS", "short": "The quiet hours", "image": "img/rv-warren.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, motion="zoom-in", **f):
    # alternate the two full-bleed photo templates (same look and slow motion) so no composition runs 3+ in a row
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    f["motion"] = motion
    B.append((act, tpl, say, f))


RB = "Rule of St Benedict (tr. L. J. Doyle, Project Gutenberg #50040)"
EH = "English Heritage, Rievaulx Abbey Teachers' Kit"
MI = "Monasteriales Indicia (BL Cotton Tiberius A iii), Signa database"

# =============================================================== WELCOME + 1 · THE VALLEY ============
beat(1, "Welcome. Come in from the cold. [pause 2s] "
        "It is a winter night in the north of England, more than eight hundred and fifty years ago. "
        "Long before dawn, in a deep valley, a small bell begins to ring. "
        "And down a stone stair, by the light of a few lamps, a line of men in pale wool walk in silence to the church.",
     "img/rv-girtin.jpg", "zoom-in", writer_note="Welcome. Soft, low, unhurried. Let the bell and the stair land.")
beat(1, "Why would anyone choose to begin every day like this, in the cold and the dark, hours before the sun? "
        "[pause 2s] Tonight, we will spend one whole winter day with them, from the first bell to the last quiet hour, "
        "and perhaps we will understand a little.",
     "img/rv-ruins-sky.jpg", "pan-left")
beat(1, "The abbey is called Rievaulx. It was founded in 1132, the first abbey of the Cistercian monks in the north of England. "
        "[pause 1s] The valley was remote, with a river running down the middle and many natural resources. "
        "That was exactly what the monks wanted.",
     "img/rv-terrace.jpg", "drift-up", source=f"{EH} — F1")
beat(1, "The Cistercians had begun in France, at Cîteaux, in 1098. "
        "They wanted to follow an old book of guidance more closely: the Rule of Saint Benedict, written in the five hundreds. "
        "[pause 2s] Their habits were of plain, undyed wool, and so people called them the white monks.",
     "img/ms-citeaux-r.jpg", "zoom-out", source=f"{EH}; Cistercians in Yorkshire (DHI) — F2")
beat(1, "Our day is set in the time of Rievaulx's most famous abbot, Aelred. "
        "By the early 1160s, about six hundred and forty men lived here: some one hundred and forty monks, "
        "and around five hundred lay brothers and servants. [pause 2s] "
        "Customs changed over the centuries, so where a detail belongs to another abbey, I will say so.",
     "img/rv-turner.jpg", "pan-right", source=f"{EH} — F3")

# =============================================================== 2 · BEFORE THE DAWN ============
beat(2, "The day begins upstairs, in the dormitory, a long room in the east range. "
        "At Rievaulx, it was about seventy three metres long. [pause 1s] "
        "The Rule asks the monks to keep their habits on through the night, belts tied, "
        "so that they are ready the moment they are called. A candle burns in the room until morning.",
     "img/fa-arch-sky.jpg", "zoom-in", text="II · Before the dawn", source=f"{EH}; {RB}, ch. 22 — F4")
beat(2, "In winter, the Rule sets the first rising at the eighth hour of the night. [pause 1s] "
        "The hours of the night were counted from sunset, and they stretched with the seasons. "
        "In December, that meant somewhere in the small hours, perhaps around two in the morning.",
     "img/rv-greater-1908.jpg", "pan-left", source=f"{RB}, ch. 8; Wikipedia, Matins — F5")
beat(2, "A bell sounds. In the dark, the monks rise and walk in silence to a door at the end of the dormitory. "
        "It opens onto the night stair, a stone staircase that leads straight down into the church. "
        "[pause 2s] At Hexham, where Aelred was born, a night stair still stands, its thirty five steps worn smooth.",
     "img/hx-night-stair.jpg", "drift-up", source="Hexham Abbey, The Night Stair; EH (Aelred born at Hexham, 1110) — F6")
beat(2, "The church is cold, and very dark. A few lamps glow near the choir. "
        "The monks take their places in the wooden stalls, facing one another across the choir. "
        "[pause 1s] Then, softly, they begin to sing.",
     "img/hx-quire.jpg", "zoom-in")
beat(2, "This first service is the Night Office, often called Vigils. "
        "Psalms pass back and forth, from one side of the choir to the other, with readings in between. "
        "[pause 2s] Across each week, the monks sing all one hundred and fifty psalms. "
        "The Rule calls that the least they should do, since the monks of old sang them all in a single day.",
     "img/ms-eadwine-psalter.jpg", "drift-up", source=f"{RB}, ch. 18 — F7")
beat(2, "When the Night Office ends, it is still dark. "
        "The time that remains is for study: learning the psalms, and the readings. "
        "[pause 1s] And as the first grey light comes over the valley, they sing the morning office, called Lauds.",
     "img/rv-presbytery.jpg", "zoom-out", source=f"{RB}, ch. 8 and 12 — F8")

# =============================================================== 3 · MORNING IN THE CLOISTER ============
beat(3, "With daylight come the shorter services of the day. "
        "The Rule names seven of them: Lauds, Prime, Terce, Sext, None, Vespers and Compline. "
        "[pause 1s] It takes the number from a psalm. Seven times a day I have praised you. "
        "At Rievaulx, the monks spent about five hours a day in the church.",
     "img/rv-arches.jpg", "pan-right", text="III · Morning in the cloister", source=f"{RB}, ch. 16; {EH} (presbytery) — F9")
beat(3, "Early in the morning, the whole community gathers in the chapter house. "
        "[pause 1s] Each day, a chapter of the Rule is read aloud to them. "
        "That daily reading gave the meeting its name, and the room as well.",
     "img/rv-chapter-1.jpg", "zoom-in", source=f"{EH}; A. Hamilton Thompson, English Monasteries (1913) — F10")
beat(3, "Here the business of the abbey is discussed, and the work of the day is shared out. "
        "Monks also confess their faults, small things like lateness, or a broken dish. "
        "[pause 2s] Then the meeting ends, and they file out into the cloister.",
     "img/fa-chapter-arcade.jpg", "pan-left", source=f"{EH}; {RB}, ch. 43 and 46 — F11")
beat(3, "The chapter house at Rievaulx was unusual. Its east end was rounded, "
        "a shape not repeated anywhere else in the Cistercian world. [pause 1s] "
        "Stone benches rose in tiers around the walls, so the whole community could sit together when the abbot preached.",
     "img/rv-chapter-2.jpg", "zoom-out", source=f"{EH} — F12")
beat(3, "Now comes the time for reading. In winter, the Rule gives the first hours of the morning to it. "
        "[pause 1s] At Rievaulx, the north walk of the cloister was kept for reading and study.",
     "img/gl-cloister.jpg", "drift-up", source=f"{RB}, ch. 48; {EH} — F13")
beat(3, "This is slow reading. The Rule calls it sacred reading. "
        "A line is read, and thought about, and read again. [pause 2s] Nothing is hurried. "
        "And in Lent, each monk receives a book from the library, and reads it straight through, from the beginning to the end.",
     "img/ms-moralia-page.jpg", "zoom-in", source=f"{RB}, ch. 48 — F14")
beat(3, "Then the work begins. Idleness is the enemy of the soul, says the Rule, so every monk has work to do with his hands. "
        "[pause 2s] In winter at Rievaulx, much of it happened in the day room: reading, copying books, sewing, and mending clothes.",
     "img/ms-citeaux-work.jpg", "pan-right", source=f"{RB}, ch. 48; {EH} (day room) — F15")
beat(3, "Copying a book is slow and careful. In a great psalter made at Canterbury in these same years, "
        "a monk called Eadwine is pictured at his desk, a pen in one hand and a knife in the other. [pause 1s] "
        "The words around him call him the prince of scribes.",
     "img/ms-eadwine-scribe.jpg", "zoom-in", source="Trinity College Library, Cambridge (R.17.1); Web Gallery of Art — F16")
beat(3, "Out in the fields, the lay brothers do most of the farming. "
        "[pause 1s] They wear brown habits, and unlike the monks they may grow beards. "
        "They live out on the abbey's farms, called granges, and come back on Sundays and feast days.",
     "img/lt-threshing.jpg", "pan-left", source=f"{EH} — F17")
beat(3, "Rievaulx reared sheep on the hills, and mined lead and iron. [pause 2s] "
        "Its wool was sold to merchants as far away as the Low Countries and Italy.",
     "img/rv-fields.jpg", "drift-up", source=f"{EH} — F18")

# =============================================================== 4 · FIRE AND BREAD ============
beat(4, "By now, hands are cold. But in one room off the cloister, there is a fire. "
        "[pause 1s] The warming house. At Rievaulx, a fire was lit here on All Saints' Day, the first of November, "
        "and it was kept burning until Good Friday, so the monks could warm themselves.",
     "img/se-calefactory.jpg", "zoom-in", text="IV · Fire and bread", source=f"{EH} — F19")
beat(4, "It is one of the few warm places in the whole abbey. "
        "A monk might stand by the hearth for a while, hold his hands out to the flames, and then return to his work. "
        "[pause 2s] Then the cold, and the work, again.",
     "img/fa-ruins.jpg", "pan-left", source=f"{EH} — F19")
beat(4, "In winter, there is only one meal, and it comes late. "
        "From the middle of September until Lent, the Rule sets dinner at the ninth hour, "
        "in the middle of the afternoon. [pause 1s] Every meal is to be finished by daylight.",
     "img/rv-refectory.jpg", "zoom-out", source=f"{RB}, ch. 41 — F20")
beat(4, "Before eating, the monks wash their hands at a long stone trough in the cloister, called the lavatorium. "
        "Then they file into the refectory, the dining hall. [pause 1s] "
        "At Rievaulx, its walls were painted a pale pink, with a fine pattern like stonework.",
     "img/gl-lavatorium.jpg", "drift-up", source=f"{EH}; Westminster Abbey, The Benedictine monastery — F21")
beat(4, "The meal is simple. The Rule allows two cooked dishes, and a third of fruit or fresh vegetables when there are any, "
        "with a good pound of bread for the day. [pause 1s] "
        "The meat of four footed animals is not eaten, except by the sick. "
        "At Rievaulx, bread, beans and ale were the staples.",
     "img/lt-table.jpg", "pan-right", source=f"{RB}, ch. 39; {EH} — F22")
beat(4, "No one speaks at table. From a pulpit set into the wall, one brother reads aloud while the others eat. "
        "[pause 2s] If a monk needs something, he asks with a sign, not with words.",
     "img/ch-pulpit.jpg", "zoom-in", source=f"{RB}, ch. 38; {EH} (refectory) — F23")
beat(4, "Over time, these signs grew into a small language of their own. "
        "An English list from about a century before Rievaulx describes one hundred and twenty seven of them. "
        "[pause 1s] For fish, you move your hand like a fish's tail as it swims. "
        "For honey, you lay a finger on your tongue.",
     "img/ms-tiberius.jpg", "drift-up", source=f"{MI}; Cambridge Old English Reader — F24")

# =============================================================== 5 · THE QUIET HOURS ============
beat(5, "The light fades early in December. Work ends, and the bell calls the monks to Vespers, "
        "the evening office, sung as the sky over the valley darkens. [pause 2s]",
     "img/rv-warren.jpg", "zoom-out", text="V · The quiet hours", source=f"{RB}, ch. 16 — F25")
beat(5, "Afterwards, they gather once more, and one of them reads aloud from an old book, "
        "perhaps the Conferences, or the Lives of the Fathers. [pause 2s] "
        "Then, together, they sing the last office of the day. Compline.",
     "img/sv-room.jpg", "zoom-in", source=f"{RB}, ch. 42 — F26")
beat(5, "When Compline ends, the deepest silence of the day begins. "
        "The Rule asks the monks to keep silence at all times, but above all in the hours of the night. [pause 2s] "
        "The cloister is empty. Up in the dormitory, the candle is burning.",
     "img/pm-rievaulx.jpg", "drift-up", source=f"{RB}, ch. 42 and 22 — F26")
beat(5, "So why choose this life? For the monks, the answer was in the rhythm itself: "
        "prayer, and reading, and work, in the same quiet order, every day. [pause 2s] "
        "Outside, the valley is still. The river runs on in the dark, and frost settles on the stone.",
     "img/rv-winter.jpg", "pan-left", source=f"{RB}, ch. 48 (prayer, reading, work) — F27")
beat(5, "In a few hours, the bell will ring again, and the whole round will begin once more, "
        "as it did, day after day, for four hundred years. "
        "Rievaulx was surrendered to the Crown in December 1538. "
        "[pause 1s] But the ruins still stand in their green valley.",
     "img/rv-south.jpg", "zoom-out", source=f"{EH} (1132–1538) — F28")
beat(5, "Thank you for spending this winter day with me, in a valley of long ago. [pause 1s] "
        "If you enjoyed it, you are welcome to subscribe, and join me for another quiet story from the medieval world soon. "
        "[pause 2s] Until then, keep warm, and be well.",
     "img/rv-girtin.jpg", "pan-right", writer_note="Close. Slowest of all. Soft and sincere.")
