# -*- coding: utf-8 -*-
"""Inside a Medieval Peasant Cottage: Hearth, Home and Animals (Mazda Podcast, calm history) — SOURCE OF THE NARRATION.

Episode 5 of the playlist "Calm Medieval Life | History for Bedtime" (playlists/calm-medieval-life.yaml): the same English
village as episodes 1, 2 and 4, c. 1250–1450, seen through one house, its yard and its animals, as archaeology has found them
(Wharram Percy and the excavated villages surveyed by C. Dyer, AgHR 62, 2014).
Calm format (khordegir-studio/PRINCIPLES.md, "Mazda Podcast channel theme: calm night-time history", 2026-12-21):
~110 wpm, short even sentences, marked pauses, no hype / cliffhangers / re-hooks, never mentions sleep.
Every fact is logged in ../FACT-AUDIT.md (F-numbers below point there).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Pauses: "[pause 1s]" / "[pause 2s]" are read as silence (not words) by the clock in gen_en.py.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "A HOUSE IN ITS YARD", "short": "A house in its yard", "image": "img/wp-village.jpg"},
    {"title": "TIMBER, CLAY AND THATCH", "short": "Timber, clay and thatch", "image": "img/cruck-cottage.jpg"},
    {"title": "THE HALL AND THE CHAMBER", "short": "The hall and the chamber", "image": "img/wm-trh-february.jpg"},
    {"title": "THE ANIMALS", "short": "The animals", "image": "img/sheep-pen.jpg"},
    {"title": "EVENING AT HOME", "short": "Evening at home", "image": "img/wm-bruegel-fire.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, motion="zoom-in", **f):
    # alternate the two full-bleed photo templates (same look and slow motion) so no composition runs 3+ in a row
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    f["motion"] = motion
    B.append((act, tpl, say, f))


DYER = "Dyer, 'The material world of English peasants, 1200–1540', AgHR 62 (2014)"
EH_WP = "English Heritage, History of Wharram Percy Deserted Medieval Village"

# =============================================================== WELCOME + 1 · A HOUSE IN ITS YARD ============
beat(1, "Welcome. Come in, and close the door behind you. [pause 2s] "
        "The latch lifts, the wooden door swings inward, and you step into a long, dim room. "
        "There is a smell of woodsmoke and straw, and from the yard outside, the soft sound of a cow shifting its feet.",
     "img/wm-trh-february.jpg", "zoom-in", writer_note="Welcome. Soft, close, unhurried. You are opening a door.")
beat(1, "From the lane, this house looks small and plain. [pause 1s] "
        "So what was it really like to live here, some six or seven hundred years ago? "
        "How was it built, what stood inside it, and who shared it with the family? "
        "[pause 2s] Tonight, we will look, slowly, room by room.",
     "img/wm-bayleaf.jpg", "pan-left")
beat(1, "Much of what we know comes not from paintings, but from the ground. "
        "Archaeologists have uncovered the floors and foundations of hundreds of village houses, "
        "and studied the small things left behind: a key, a broken pot, a spindle whorl. [pause 1s] "
        "Where the evidence is thin, I will gently say so.",
     "img/wp-village.jpg", "zoom-out", source=f"{DYER} — F1")
beat(1, "One of the best known is Wharram Percy, in the chalk hills of Yorkshire. "
        "It flourished from the eleven hundreds into the early thirteen hundreds, "
        "and slowly emptied, until by the early fifteen hundreds it was almost deserted. [pause 1s] "
        "Today, only the ruined church still stands, among the grassy outlines of about forty peasant houses.",
     "img/wp-church-pond.jpg", "drift-up", source=f"{EH_WP} — F2")
beat(1, "Each house stood in its own plot, called a toft, marked off by ditches and banks, "
        "and hedges, fences or walls. [pause 1s] "
        "Behind it there was often a croft: a small field or garden of the family's own.",
     "img/wp-cattle.jpg", "pan-right", source=f"{DYER} — F3")
beat(1, "Those boundaries mattered. Locks and keys turn up quite often on village sites. "
        "[pause 2s] This was a community, with its green, its church and its shared fields. "
        "But each family also had a strong sense of its own small piece of the world.",
     "img/key.jpg", "zoom-in", source=f"{DYER} — F3")

# =============================================================== 2 · TIMBER, CLAY AND THATCH ============
beat(2, "A typical house of the later Middle Ages was about fifteen metres long and six metres wide: "
        "a long, low building, one room deep. [pause 1s] "
        "Some were smaller, and some, belonging to better-off families, were larger.",
     "img/cruck-cottage.jpg", "pan-left", text="II · Timber, clay and thatch", source=f"{DYER} — F4")
beat(2, "From around the middle of the twelve hundreds, many villages saw a great rebuilding. "
        "Houses were set on proper foundations of local stone, or on pad stones, "
        "with a strong frame of timber above. [pause 1s] They were built to last.",
     "img/wm-bayleaf.jpg", "zoom-in", source=f"{DYER} — F5")
beat(2, "In the west, many houses stood on crucks: pairs of great curved timbers, "
        "leaning together like the two halves of an arch, to carry the roof. "
        "[pause 1s] Elsewhere, carpenters built box frames, with upright posts and beams. "
        "The joints are so skilful that they must have been made by specialist carpenters.",
     "img/cruck-cottage.jpg", "drift-up", source=f"{DYER} — F5")
beat(2, "Timber was the great cost. One ordinary house of three bays, built at Mapledurham in Oxfordshire in thirteen thirty five, "
        "used the wood of a hundred and eleven trees. [pause 2s] "
        "A house like that was not thrown up in a week. It was meant for a lifetime, and longer.",
     "img/wm-bruegel-mill.jpg", "pan-right", source=f"{DYER} — F6")
beat(2, "Between the timbers, the walls were filled with wattle and daub: "
        "a weave of thin rods, pressed over with daub, a sticky mix of clay, often with straw or dung to bind it. "
        "[pause 1s] In places with little timber, the walls were built of cob, a thick earth wall that lasts a long time, as long as it is kept dry.",
     "img/wattle.jpg", "zoom-out", source=f"{DYER}; Wikipedia, Wattle and daub — F7")
beat(2, "Above it all is the thatch, of straw or reed, thick and steep, so the rain runs off. "
        "[pause 1s] Underneath, smoke from the fire has darkened the old thatch over the years. "
        "Some of that smoke-blackened thatch survives today, with seeds and straw from the medieval fields still caught in it.",
     "img/wm-bruegel-hunters.jpg", "drift-up", source=f"{DYER}; Letts, Smoke Blackened Thatch (1991) — F8")

# =============================================================== 3 · THE HALL AND THE CHAMBER ============
beat(3, "Inside, the main room is the hall, open all the way up to the roof. "
        "Here the family eat, and work, and talk, and here the hearth is lit, on the floor in the middle of the room. "
        "[pause 2s] Most houses had a single storey, and a single open hearth.",
     "img/wm-trh-february-full.jpg", "zoom-in", text="III · The hall and the chamber", source=f"{DYER} — F9")
beat(3, "There is no chimney. The smoke rises slowly, and finds its way out through a hole in the roof. "
        "[pause 1s] Around that hole, tiles or slates were set into the thatch, to keep the sparks away.",
     "img/wm-bruegel-fire.jpg", "pan-left", source=f"{DYER} — F9")
beat(3, "At one end of the hall, there is often an inner room, the chamber. "
        "It was a quieter, more private space than the busy hall. "
        "[pause 1s] At the other end, in some houses, a store room, or a place for the animals.",
     "img/ht-platform.jpg", "drift-up", source=f"{DYER}; English Heritage, Hound Tor — F10")
beat(3, "The door may hang on iron hinges, with an iron latch, and a lock. "
        "But in many houses, the door simply turned on a stone with a socket cut into it, "
        "so no iron was needed at all. [pause 2s] Ironwork had to be bought, and every penny counted.",
     "img/key.jpg", "pan-right", source=f"{DYER} — F11")
beat(3, "By the fire stands the most important thing the family owns: a pot of brass, for the pottage. "
        "Almost every household had one. [pause 1s] "
        "If it cracked, it was not thrown away. It went back to be melted and cast again.",
     "img/wm-trh-february.jpg", "zoom-out", source=f"{DYER} — F12")
beat(3, "On the shelf, there are pottery bowls and cooking pots, and perhaps a glazed jug. "
        "At Wharram Percy, most of the pottery came from kilns at Staxton, only fifteen miles away. "
        "[pause 1s] It was plain and useful ware, the kind a family could replace at the next market.",
     "img/jug.jpg", "zoom-in", source=f"{DYER} — F13")
beat(3, "Nothing was wasted. Clay pots with holes were mended with little patches of metal. "
        "[pause 1s] And in the pond at Wharram Percy, archaeologists found a child's shoe of goat skin, "
        "probably bought in the market town, which had been patched, carefully, four separate times.",
     "img/wp-church-pond.jpg", "pan-left", source=f"{DYER} — F14")

# =============================================================== 4 · THE ANIMALS ============
beat(4, "Outside, the yard is busy. A family might keep a cow, a pig, a few sheep, and hens and geese "
        "pecking around the door. [pause 1s] "
        "In some places the animals had byres and sheep houses of their own. "
        "In parts of the Midlands, it seems, the cattle simply stayed out in the yard at night.",
     "img/sheep-pen.jpg", "zoom-in", text="IV · The animals", source=f"{DYER} — F15")
beat(4, "In the hills of the south-west, some families went further, "
        "and kept their cattle at the lower end of the house itself, in a long house shared by people and animals. "
        "[pause 2s] Their warmth, and their quiet breathing, came with them.",
     "img/ht-platform.jpg", "pan-right", source="English Heritage, Hound Tor; Dartmoor NPA — F16")
beat(4, "The animals were small, much smaller than ours. "
        "From their bones, one historian worked out that a Yorkshire sheep's back would have come up to his knees, "
        "and a cow's back to the middle of his chest. [pause 1s] "
        "The hens were no bigger than a bantam.",
     "img/sheep-pen.jpg", "drift-up", source=f"{DYER} (Wharram Percy animal bones) — F17")
beat(4, "Near the house, there is a dung heap, where the straw from the stalls, the animal dung and the kitchen waste "
        "are piled together. [pause 1s] It is not pretty, but it is precious. "
        "Spread on the fields, it would help the next crop to grow.",
     "img/wm-luttrell-threshing.jpg", "pan-left", source=f"{DYER} — F18")
beat(4, "And there is a barn, for the harvest. A barn of two or three bays could hold enough grain in the straw "
        "to keep a family's whole crop safe and dry under one roof. [pause 2s] "
        "In the garden, cabbages, apples, and the flax and hemp that would one day become linen and rope.",
     "img/wm-golfbook-plough.jpg", "zoom-out", source=f"{DYER} — F19")

# =============================================================== 5 · EVENING AT HOME ============
beat(5, "As the light goes, the family comes in, and the door is shut against the cold. "
        "[pause 1s] Someone stirs the fire. The pot is set to simmer. "
        "And the work of the hands goes on a little longer.",
     "img/wm-bruegel-fire.jpg", "zoom-in", text="V · Evening at home")
beat(5, "Spinning goes on everywhere. On village sites, archaeologists keep finding spindle whorls: "
        "the little round weights that kept a spindle turning. "
        "[pause 1s] Many were made at home, from stone, from fired clay, or from a piece of broken pot.",
     "img/whorl.jpg", "pan-right", source=f"{DYER} — F20")
beat(5, "There is time to play, too. In the ground of these villages lie the traces of small pleasures: "
        "nine men's morris boards cut into stones, dice made of bone, "
        "little pipes and whistles carved from bone, and metal jew's harps. [pause 2s]",
     "img/wm-bruegel-games.jpg", "drift-up", source=f"{DYER} — F21")
beat(5, "And there are buzz bones: small bones from a pig's foot, with a string threaded through. "
        "[pause 1s] Twist the string, then pull, and the bone spins, and hums. "
        "You can almost hear a child laughing at it, beside the fire.",
     "img/wm-bruegel-hunters.jpg", "zoom-out", source=f"{DYER} — F21")
beat(5, "Life in a house like this was not easy. The bones of the people of Wharram Percy show years of hard work in the fields. "
        "[pause 1s] But their homes were sturdy, and their own. "
        "And in the countryside, at least, their health was spared the smoky air of the towns.",
     "img/wp-village.jpg", "pan-left", source=f"{DYER} (Wharram bone study) — F22")
beat(5, "So the evening settles over the village. The door is latched. The fire is banked. "
        "The cow shifts in the yard, and the thatch holds the warmth in. [pause 2s] "
        "A small house, built to last, full of the everyday things of a family's life.",
     "img/wm-bayleaf.jpg", "drift-up")
beat(5, "Thank you for stepping inside with me, into a village of long ago. [pause 1s] "
        "If you enjoyed it, you are welcome to subscribe, and join me for another quiet story from the medieval world soon. "
        "[pause 2s] Until then, keep warm, and be well.",
     "img/wm-trh-february.jpg", "zoom-out", writer_note="Close. Slowest of all. Soft and sincere.")
