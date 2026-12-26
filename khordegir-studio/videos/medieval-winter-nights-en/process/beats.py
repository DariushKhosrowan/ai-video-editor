# -*- coding: utf-8 -*-
"""How Medieval Peasants Got Through the Long Winter Nights (Mazda Podcast, calm history) — SOURCE OF THE NARRATION.

Episode 2 of the playlist "Calm Medieval Life | History for Bedtime" (playlists/calm-medieval-life.yaml): the same English
village as episode 1 (medieval-christmas-en), now in January, c. 1300–1400, after the twelve days of Christmas.
Calm format (khordegir-studio/PRINCIPLES.md, "Mazda Podcast channel theme: calm night-time history", 2026-12-21):
~110 wpm, short even sentences, marked pauses, no hype / cliffhangers / re-hooks, never mentions sleep.
Every fact is logged in ../FACT-AUDIT.md (F-numbers below point there).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Pauses: "[pause 1s]" / "[pause 2s]" are read as silence (not words) by the clock in gen_en.py.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "THE EARLY DARK", "short": "The early dark", "image": "img/ht-snow.jpg"},
    {"title": "FIRE AND LIGHT", "short": "Fire and light", "image": "img/wm-bruegel-fire.jpg"},
    {"title": "WORK BY THE HEARTH", "short": "Work by the hearth", "image": "img/tac-wool.jpg"},
    {"title": "STORIES AND GAMES", "short": "Stories and games", "image": "img/morris.jpg"},
    {"title": "TOWARD THE LIGHT", "short": "Toward the light", "image": "img/wm-frost-sunrise.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, motion="zoom-in", **f):
    # alternate the two full-bleed photo templates (same look and slow motion) so no composition runs 3+ in a row
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    f["motion"] = motion
    B.append((act, tpl, say, f))


DYER = "Dyer, 'The material world of English peasants', AgHR 62 (2014)"
EH_LIGHT = "English Heritage, The illuminating history of lighting"
EH_HT = "English Heritage, History of Hound Tor Deserted Medieval Village"
EH_GAMES = "English Heritage, 2,000 Years of Board Games"

# =============================================================== WELCOME + 1 · THE EARLY DARK ============
beat(1, "Welcome. Come in, and find a place near the fire. [pause 2s] "
        "It is a January evening in an English village, some six or seven hundred years ago. "
        "Snow lies on the thatch. Inside one small house, a fire glows in the middle of the floor, "
        "and its smoke drifts slowly up into the dark of the roof.",
     "img/wm-bruegel-hunters.jpg", "zoom-in", writer_note="Welcome. Soft, low, unhurried. Let the picture of the house land.")
beat(1, "Outside, it is not yet four o'clock, and the light is already going. [pause 1s] "
        "At this time of year, the night here lasts for about sixteen hours. "
        "No lamps in the lane. No glow on the horizon. Only the stars, the snow, and a few small fires. [pause 2s] "
        "So how did people fill all those long, dark hours, night after night, until the spring?",
     "img/ht-snow.jpg", "pan-left", source="timeanddate.com, London, December 2026 — F1")
beat(1, "Tonight, we will spend one of those evenings with them. "
        "The Christmas feast is over, the twelve days are done, and the deep of winter has settled on the village. [pause 1s] "
        "Customs differed from place to place, so where the old records are thin, I will gently say so.",
     "img/wm-bruegel-town.jpg", "zoom-out")
beat(1, "In the middle of a winter's day, the sun barely clears the trees. "
        "It rises after eight, by our clocks, and by four it has gone again. [pause 1s] "
        "Every hour of daylight is precious, and the work of the day is fitted carefully inside it.",
     "img/wm-frost-sunrise.jpg", "drift-up", source="timeanddate.com, London, December 2026 — F1")
beat(1, "The house is long and low, built of timber and clay, with a roof of thatch. "
        "The small windows are shuttered against the wind. [pause 1s] "
        "Inside, the main room is open all the way up to the rafters, and the fire burns on a hearth in the middle of the floor.",
     "img/wm-bayleaf.jpg", "zoom-in", source=f"{DYER} — F2")
beat(1, "In some villages, especially in the hills of the south-west, the family's cattle spend the winter under the same roof. "
        "[pause 1s] They stand at the lower end of the house, beyond a passage that runs across it. "
        "In the quiet, you can hear them shift, and breathe, and their warmth drifts through the house.",
     "img/ht-platform.jpg", "pan-right", source=f"{EH_HT}; Dartmoor National Park, Medieval longhouses — F3")
beat(1, "At Hound Tor, on Dartmoor, you can still walk among the low stone walls of houses like these, "
        "lived in some seven hundred years ago. [pause 1s] "
        "The family lived at the upper end, around the hearth. "
        "The animals lived at the lower end, where a stone drain still runs down the middle of the floor.",
     "img/ht-drain.jpg", "zoom-out", source=f"{EH_HT}; Historic England HER MDV70771 — F3")

# =============================================================== 2 · FIRE AND LIGHT ============
beat(2, "The fire is the centre of everything. It gives heat, and light, and it cooks the food. [pause 1s] "
        "Keeping it fed is a daily task, and in winter, wood is precious.",
     "img/wm-bruegel-fire.jpg", "zoom-in", text="II · Fire and light")
beat(2, "On many manors, tenants had an old right to gather fuel from the lord's woods, sometimes called firebote. "
        "[pause 1s] Usually it meant dead wood: fallen branches, and the thin growth beneath the great trees. "
        "Cutting down a living tree was another matter, and the manor court could fine you for it.",
     "img/wm-bruegel-mill.jpg", "pan-left", source="History Today, Custom, Crime and Conflict in the English Woodland — F4")
beat(2, "There is an old saying, by hook or by crook. "
        "One explanation, and it is only one, is that it comes from rights like these: "
        "pulling down dead branches with a hook, or a shepherd's crook. [pause 2s] "
        "Whatever its origin, the woodpile by the door grows a little smaller, week by week.",
     "img/wm-ivy-frost.jpg", "drift-up", source="Wordorigins.org, by hook or by crook — F5")
beat(2, "When the fire is not enough, there are other small lights. [pause 1s] "
        "Churches and rich households burn candles of beeswax, which burn clean and smell sweet. "
        "But beeswax is costly. In ordinary homes, the light comes from tallow, or from rushes.",
     "img/wm-trh-january.jpg", "zoom-in", source=f"{EH_LIGHT}; Ebrary (Caspall, wax and tallow prices) — F6")
beat(2, "A rushlight is a simple thing. The rush is peeled to its soft white pith, "
        "and the pith is drawn through melted fat. [pause 1s] "
        "Held in a little stand, it burns with a small, steady flame. "
        "One about as long as your arm might last for half an hour.",
     "img/rush-holder.jpg", "zoom-out", source=f"{EH_LIGHT} — F6")
beat(2, "Tallow candles are made from animal fat, saved from the cooking pot and the autumn butchering. [pause 1s] "
        "They burn a little longer than rushes, but they are brownish, and smoky, and they smell of the kitchen. "
        "Still, on a long night, a small flame is a welcome thing.",
     "img/wm-trh-february.jpg", "pan-right", source=f"{EH_LIGHT} — F6")
beat(2, "In the towns, when evening came, fires had to be put out or covered, against the danger of fire spreading. "
        "This was the curfew, from the old French couvre-feu: cover the fire. [pause 1s] "
        "A pottery cover could be set over the embers, keeping them alive until morning, "
        "when a breath from the bellows woke them again.",
     "img/wm-bruegel-fire.jpg", "drift-up", source=f"{EH_LIGHT} — F7")

# =============================================================== 3 · WORK BY THE HEARTH ============
beat(3, "Winter evenings are not idle. There are many small tasks that can be done by firelight, "
        "with the hands, while the talk goes on. [pause 2s] "
        "And there is one task that is almost never finished.",
     "img/tac-wool.jpg", "zoom-in", text="III · Work by the hearth")
beat(3, "Spinning. Every piece of cloth begins as thread, and every thread has to be spun. [pause 1s] "
        "For most of the Middle Ages, women spun with a distaff and a spindle: "
        "the wool held loosely on a stick, the spindle turning and dropping, slowly twisting the fibres into yarn.",
     "img/wm-trh-february.jpg", "pan-left", source="Britannica, Spinning wheel; PLY Magazine, spinning in medieval art — F8")
beat(3, "A distaff could be tucked under the arm, so spinning went everywhere: by the fire, at the door, "
        "even along the path to the fields. [pause 2s] "
        "And in the early thirteen hundreds, a newer tool appears in English pictures: the great spinning wheel, turned by hand.",
     "img/wm-bayleaf.jpg", "zoom-out", source="PLY Magazine; Baines, Spinning Wheels (Smithfield Decretals, Luttrell Psalter) — F8")
beat(3, "In the Luttrell Psalter, made in Lincolnshire around thirteen thirty, "
        "a woman turns one of these wheels, while beside her another woman cards the wool with a pair of fine-toothed hand cards. "
        "[pause 1s] It is a quiet scene at the foot of a page, a small window onto everyday work.",
     "img/tac-wool.jpg", "drift-up", source="British Library, Women at work (Add MS 42130 f. 193r) — F9")
beat(3, "The men's hands are busy too. Perhaps a harness is mended, or a tool handle shaped, "
        "or a basket woven from willow. [pause 1s] "
        "There is always something to sharpen, or patch, or make again.",
     "img/wm-luttrell-table.jpg", "zoom-in")
beat(3, "By day, the sound of threshing goes on in the barns all winter. "
        "Two men face each other and swing their flails in turn, beating the grain from the straw. [pause 2s] "
        "Thump, and thump. A slow and steady rhythm, from the morning into the short afternoon.",
     "img/wm-luttrell-threshing.jpg", "pan-right", source="Hinton, Journal of Medieval History 49 (2023); Avoncroft Museum — F10")
beat(3, "Supper is simple. A pottage of peas or beans, thickened with oats or barley, "
        "perhaps with a little bacon from the side that hangs in the smoke. [pause 1s] "
        "Coarse bread, and ale. The pot sits at the edge of the fire, and its smell fills the house.",
     "img/wm-grimani-february.jpg", "zoom-out", source="Birrell, AgHR 63 (2015); English Heritage, Christmas Food the Medieval Way — F11")

# =============================================================== 4 · STORIES AND GAMES ============
beat(4, "And when the work is put away, there is talk. [pause 1s] "
        "News of the village, a neighbour's new calf, the price of grain at market. "
        "Old stories, told once more, as the fire settles.",
     "img/wm-bruegel-games.jpg", "zoom-in", text="IV · Stories and games")
beat(4, "Some stories had heroes. In a long English poem written around thirteen seventy seven, called Piers Plowman, "
        "a lazy priest admits that he cannot say his prayers properly. [pause 1s] "
        "But, he says, I know rhymes of Robin Hood. "
        "It is the earliest certain mention of Robin Hood that survives.",
     "img/piers.jpg", "pan-left", source="International Robin Hood Bibliography, 1377 Langland; Harvard Chaucer site, Passus V — F12")
beat(4, "So by then, it seems, tales of the outlaw in the greenwood were already well known, passed from one teller to the next. "
        "[pause 2s] We cannot know exactly where they were told. "
        "But it is easy to picture one on a winter evening, close to the fire.",
     "img/wm-bruegel-hunters.jpg", "zoom-out", source="Clawson, The Gest of Robin Hood (1909), on Skeat's dating — F12")
beat(4, "There were riddles, too, and some were very old. "
        "About a thousand years ago, someone copied nearly a hundred of them into a book that is still kept at Exeter Cathedral. "
        "[pause 1s] One of them is a single line. A wonder happened on the way. Water became bone. "
        "[pause 2s] Most readers think the answer is ice.",
     "img/exeter.jpg", "drift-up", source="Cambridge Old English Reader; Riddle Ages (Univ. of Birmingham), Riddles 68–69 — F13")
beat(4, "And there were games. One of the most popular in medieval Europe was merrills, "
        "which we now call nine men's morris. [pause 1s] "
        "Its board is just three squares, one inside another, joined by lines. "
        "It could be scratched into stone, cut into wood, or drawn in the earth, and played with pebbles.",
     "img/morris.jpg", "zoom-in", source=f"{EH_GAMES} — F14")
beat(4, "Boards like these are still found scratched into old stone: on castle window seats, "
        "and on the benches of abbey cloisters. [pause 1s] "
        "Two players, a line of three, the quiet click of a counter, and the fire crackling beside them.",
     "img/morris.jpg", "pan-right", source="Ryedale Folk Museum, Merrills; Archaeological Journal (1892) — F14")
beat(4, "An old English rhyme about the months gives January a single line: by this fire I warm my hands. [pause 2s] "
        "And in the calendars painted in prayer books, the winter pictures are nearly always the same: "
        "people sitting close to the fire, warming their hands and feet.",
     "img/wm-trh-february.jpg", "zoom-out", source="Digital Medievalist, Labors of January; British Library, Surviving the Winter; Met Museum, Getting Warm — F15")

# =============================================================== 5 · TOWARD THE LIGHT ============
beat(5, "Night after night, the winter goes on. Frost on the shutters. "
        "Icicles along the edge of the thatch. [pause 1s] "
        "And yet, so slowly at first that hardly anyone notices, the evenings begin to stretch.",
     "img/icicles-thatch.jpg", "zoom-in", text="V · Toward the light")
beat(5, "By the start of February, the day is already well over an hour longer than it was at midwinter. [pause 1s] "
        "There is a little more light for the threshing, and a little more light for the walk home.",
     "img/wm-frost-sunrise.jpg", "pan-left", source="timeanddate.com, London, December 2026 and February 2027 — F16")
beat(5, "On the second of February comes Candlemas, when candles are carried to church to be blessed. [pause 1s] "
        "And in the old calendars, the other pictures for February show work beginning again: "
        "digging, and pruning, and the first turning of the soil.",
     "img/wm-trh-march.jpg", "zoom-out", source="Digital Medievalist, Labors of February; English Heritage (Candlemas) — F17")
beat(5, "So the village comes through the winter, the way it always has: "
        "with a fire kept alive, a little light, busy hands, and good company. [pause 2s] "
        "Thank you for spending this winter evening with me, in a village of long ago. "
        "If you enjoyed it, you are welcome to subscribe, and join me for another quiet story from the medieval world soon. "
        "[pause 2s] Until then, keep warm, and be well.",
     "img/wm-bruegel-town.jpg", "drift-up", writer_note="Close. Slowest of all. Soft and sincere.")
