# -*- coding: utf-8 -*-
"""Newgrange and the Winter Sun (Mazda Podcast, calm history) - SOURCE OF THE NARRATION.

Calm format (khordegir-studio/PRINCIPLES.md, 2026-12-21): ~110 wpm, short even sentences, marked pauses, no hype /
cliffhangers / re-hooks, never mentions sleep. Every fact is logged in ../FACT-AUDIT.md (F-numbers point there).
One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md, ../prompter/.
Pauses: "[pause 1s]" / "[pause 2s]" are silence (not words) on the clock in gen_en.py.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "THE SUN STANDS STILL", "short": "The sun stands still", "image": "img/wm-dingle-dawn.jpg"},
    {"title": "THE GREAT MOUND", "short": "The great mound", "image": "img/wm-newgrange-tomb2.jpg"},
    {"title": "THE PASSAGE AND THE LIGHT", "short": "The passage and the light", "image": "img/wm-solstice2013.jpg"},
    {"title": "THE PALACE OF THE BOYNE", "short": "The palace of the Boyne", "image": "img/wm-sidhe.jpg"},
    {"title": "THE LIGHT RETURNS", "short": "The light returns", "image": "img/wm-newgrange-k1.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, motion="zoom-in", **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    f["motion"] = motion
    B.append((act, tpl, say, f))


# ===================================================== WELCOME + 1 . THE SUN STANDS STILL ===================
beat(1, "Welcome. Come in, find a comfortable place, and let the evening slow down. [pause 2s] "
        "Tonight we visit a green hill beside the River Boyne, in the east of Ireland. "
        "There is a very old building on it, and it waits all year for one particular morning.",
     "img/wm-boyne.jpg", "zoom-in", writer_note="Welcome. Soft, low, unhurried. Smile on 'comfortable place'.")
beat(1, "The place is called Newgrange. People built it about five thousand years ago, around 3200 BC, "
        "though some scholars give a slightly later date. [pause 1s] "
        "It is older than Stonehenge, and older than the Great Pyramid of Giza. [pause 2s] "
        "I will tell you what we know, and say gently where we do not.",
     "img/wm-newgrange-tomb2.jpg", "pan-left", source="Newgrange.com; Heritage Ireland; Wikipedia - F1, F2")
beat(1, "Every year, as December comes, the days grow short. In Ireland, the sun rises late and low. "
        "It climbs only a little way, and it sets early. [pause 2s] "
        "Then, around the twenty-first of December, something quiet happens. The sunrise stops moving.",
     "img/wm-dingle-dawn.jpg", "zoom-out", text="I · The sun stands still", source="Heritage Ireland (Prendergast) - F3")
beat(1, "Watch the sunrise from the same spot, morning after morning, and you will see it creep along the horizon. "
        "Each day, it rises a little further south. The creeping slows. And then it pauses. [pause 1s] "
        "That pause is the winter solstice. The word means 'sun standstill'. "
        "The Irish word, grianstad, means just the same.",
     "img/wm-frostgrass.jpg", "drift-up", source="Heritage Ireland (Prendergast); Wikipedia - F3")
beat(1, "People in the Stone Age needed no instruments to notice this. "
        "A distant hilltop, or a tree on the skyline, was enough. [pause 1s] "
        "A marker on the horizon, and a good memory. That is how they likely knew "
        "that the turning of the year was near.",
     "img/wm-dingle-frost.jpg", "pan-right", source="Heritage Ireland (Prendergast) - F3")
beat(1, "And on a ridge above the Boyne, farmers of the Stone Age built a great round mound of earth and stone. [pause 2s] "
        "Not a house for the living. A resting place for the dead, "
        "and, as we will see, a place for the light.",
     "img/wm-bnb07.jpg", "zoom-in", source="Heritage Ireland; Prendergast - F4, F12")

# ===================================================== 2 . THE GREAT MOUND =================================
beat(2, "Close by, two more great mounds rise from the fields. They are called Knowth and Dowth. "
        "Together with Newgrange, they form a place the Irish call Brú na Bóinne. [pause 1s] "
        "It means the palace, or the mansion, of the Boyne. Today it is a UNESCO World Heritage property.",
     "img/wm-knowth.jpg", "pan-left", text="II · The great mound", source="Heritage Ireland; NMI - F4")
beat(2, "Newgrange itself is about eighty-five metres across. Imagine walking all the way around it. [pause 1s] "
        "It is built of layers of earth and stones. One estimate puts the weight of all that material "
        "at around two hundred thousand tonnes.",
     "img/wm-newgrange-mound.jpg", "zoom-in", source="Newgrange.com; Wikipedia - F5")
beat(2, "Its front was once bright with white quartz. The quartz came from the Wicklow Mountains, "
        "about fifty kilometres to the south. Darker, rounded stones came from the Mourne Mountains, to the north. [pause 1s] "
        "Some think boats may have carried them along the coast, and up the Boyne. "
        "It is an idea, and no more than that.",
     "img/wm-newgrange-tomb2.jpg", "zoom-out", source="Wikipedia, 'Newgrange', Construction - F6")
beat(2, "Around the base stand great kerbstones. In all, some five hundred and forty-seven large slabs "
        "make up the passage, the chambers, and the kerb. [pause 1s] "
        "Most are grey stone, gathered from the land around. They were not cut from a quarry. "
        "They were found, and moved, largely uphill, to this ridge.",
     "img/wm-kerbstones.jpg", "zoom-in", source="Wikipedia, 'Newgrange', Construction - F6")
beat(2, "How long did it take to build? Nobody knows. One estimate says five years. "
        "Another says at least thirty. [pause 2s] "
        "Either way, it was the work of many hands, working together, "
        "with only stone, muscle, and patience.",
     "img/wm-bnb08.jpg", "drift-up", source="Wikipedia, 'Newgrange' - F7")
beat(2, "The most famous stone lies across the entrance. It is about three metres long, "
        "and it is carved with spirals and curving lines. [pause 1s] "
        "Most of the carvings inside were made before the stones were set in place.",
     "img/wm-newgrange-k1.jpg", "pan-right", source="Wikipedia, 'Newgrange', Art - F8")
beat(2, "What do the carvings mean? We do not know. Some scholars think they were simply decoration. "
        "Others believe they carried a deeper meaning. [pause 1s] "
        "Some of them were carved in places no one would ever see. [pause 2s] "
        "The stones keep their own counsel.",
     "img/wm-triskele.jpg", "zoom-in", source="Wikipedia, 'Newgrange', Art - F8")

# ===================================================== 3 . THE PASSAGE AND THE LIGHT ======================
beat(3, "Now, come to the entrance. A passage leads nineteen metres into the mound. "
        "It is narrow, and the first stones are low, so most visitors must stoop. [pause 1s] "
        "On either side stand great upright slabs, cool and grey.",
     "img/wm-newgrange-passage.jpg", "zoom-in", text="III · The passage and the light", source="Heritage Ireland (Prendergast) - F9")
beat(3, "At the end, the passage opens into a chamber shaped like a cross. "
        "Above it, the roof is made of stones laid layer upon layer, each leaning a little further inward, until the top is closed. [pause 1s] "
        "It is called a corbelled roof. And after five thousand years, it is still watertight.",
     "img/wm-newgrange-corbel.jpg", "pan-left", source="Newgrange.com (FAQ) - F9")
beat(3, "Now look above the entrance. There is a small, narrow opening, "
        "about ninety centimetres wide, and thirty high. It is called the roof-box. [pause 1s] "
        "Its outer face is carved with patterns. It is easy to miss. "
        "And very few tombs anywhere have anything like it.",
     "img/wm-newgrange-mound.jpg", "zoom-out", source="Heritage Ireland (Prendergast) - F10")
beat(3, "On a clear morning near the solstice, the sun rises in the south-east. "
        "And at a little before nine o'clock, its first light finds the roof-box. [pause 2s] "
        "A thin line of gold slips through the opening.",
     "img/wm-dingle-dawn.jpg", "drift-up", source="Newgrange.com; Heritage Ireland - F11")
beat(3, "The light travels along the floor of the passage, all nineteen metres, and enters the chamber. [pause 2s] "
        "Slowly, the beam widens. The stones glow, soft and warm. "
        "The carvings appear, out of the dark.",
     "img/wm-solstice2013.jpg", "zoom-in", source="Photo: Commons '2013 Solstice Newgrange' - F11")
beat(3, "Then, as the sun climbs higher, the beam begins to narrow. "
        "After about seventeen minutes, it fades back down the passage, "
        "and the chamber returns to its quiet dark. [pause 2s] "
        "This happens on several mornings around the solstice, brightest on the days nearest the twenty-first.",
     "img/wm-newgrange-passage.jpg", "zoom-out", source="Heritage Ireland (Prendergast) - F11")
beat(3, "Clouds are common in an Irish December. On a grey morning, there is no beam at all, "
        "and the chamber keeps its dark. [pause 2s] "
        "The light comes on the days the sky allows.",
     "img/wm-newgrange-mound.jpg", "pan-right", source="Heritage Ireland - F11")
beat(3, "Why was it built this way? Archaeologists are careful here. [pause 1s] "
        "Newgrange was not an observatory. It was built to hold the remains of the dead, "
        "and it was aligned so that, at the turning of the year, the sun's light would reach inside. [pause 2s] "
        "What the builders believed, we can only guess.",
     "img/wm-newgrange-corbel.jpg", "zoom-in", source="Heritage Ireland (Prendergast); NMI - F12")
beat(3, "Inside, people found the bones of the dead, some burnt, some not, "
        "along with small offerings. Stone beads and pendants. Polished stone balls, a little like marbles. [pause 1s] "
        "Only a little survives. Much was lost over the centuries.",
     "img/wm-bnb-detail.jpg", "zoom-in", source="Wikipedia, 'Newgrange', Burials; NMI - F13")

# ===================================================== 4 . THE PALACE OF THE BOYNE ========================
beat(4, "For about a thousand years, this was a place of ceremony. Then, slowly, the old ways changed, "
        "and the mound settled back into the landscape. [pause 1s] "
        "But people never quite forgot the hill.",
     "img/wm-newgrange-air1.jpg", "zoom-in", text="IV · The palace of the Boyne", source="Wikipedia, 'Newgrange' - F14")
beat(4, "In Ireland's old stories, the mound had another name. It was the Brú, the palace, "
        "home of the Tuatha Dé Danann, the people of the otherworld. [pause 1s] "
        "These are legends, written down in the Middle Ages, long after the builders were gone.",
     "img/wm-sidhe.jpg", "zoom-in", source="NMI; Wikipedia, 'Newgrange', Mythology - F16 (legend)")
beat(4, "One tale tells of the Dagda, the great father-god, and Boann, goddess of the River Boyne. "
        "They had a son, named Aengus. [pause 1s] "
        "To keep the secret, the Dagda cast a spell, and made the sun stand still.",
     "img/wm-sidhe.jpg", "pan-right", source="Wikipedia, 'Newgrange', Mythology - F16 (legend)")
beat(4, "When Aengus grew up, he asked his father for the palace, for just a day and a night. "
        "And then he kept it, because all of time is made of days and nights. [pause 2s] "
        "It is a gentle trick, and a clever one.",
     "img/wm-sidhe.jpg", "zoom-out", source="Wikipedia, 'Newgrange', Mythology - F16 (legend)")
beat(4, "Some scholars wonder whether the story is an echo of the solstice: "
        "the sun standing still, the light entering the mound, a new child of light. "
        "It is only a suggestion. [pause 1s] But it is a lovely one.",
     "img/wm-solstice2013.jpg", "zoom-out", source="Wikipedia, 'Newgrange', Mythology - F17")
beat(4, "In 1699, a landowner sent labourers to take stone from the mound. "
        "They uncovered the entrance to a passage. [pause 1s] "
        "A Welsh scholar named Edward Lhwyd, who was staying nearby, came to look, "
        "and wrote an account of what he saw.",
     "img/wm-newgrange-tomb2.jpg", "pan-left", source="Wikipedia, 'Newgrange'; NMI - F19")

# ===================================================== 5 . THE LIGHT RETURNS ==============================
beat(5, "In the twentieth century, the archaeologist Michael O'Kelly led excavations here, from 1962 to 1975. "
        "Local people had long said that the tomb filled with sunlight at midwinter. [pause 1s] "
        "But in modern times, no one had ever seen it.",
     "img/wm-newgrange-k1.jpg", "zoom-in", text="V · The light returns", source="NMI (S. Weadick) - F20")
beat(5, "O'Kelly noticed the roof-box, and the way the tomb faces the south-east. "
        "He wondered whether they were connected to the sun. [pause 1s] "
        "So on the twenty-first of December, 1967, he and his team waited inside, in the dark. [pause 2s] "
        "And the light came.",
     "img/wm-newgrange-passage.jpg", "zoom-in", source="NMI (S. Weadick) - F20")
beat(5, "What visitors see today has been carefully restored. "
        "The white quartz front was rebuilt after the excavations, "
        "and scholars still discuss how closely it matches the original. [pause 1s] "
        "Newgrange has been cared for, and argued over, and loved.",
     "img/wm-newgrange-mound.jpg", "drift-up", source="Wikipedia, 'Newgrange', Conservation - F21")
beat(5, "Each December, many people hope to be inside at sunrise. "
        "More than thirty-four thousand entered the draw for 2026. "
        "Thirty-eight winners were chosen, and each may bring a guest. [pause 1s] "
        "Everyone else is welcome to gather outside in the cold, and many watch a live broadcast.",
     "img/wm-dingle-dawn.jpg", "zoom-in", source="OPW / gov.ie, 15 Oct 2026; 14 Dec 2026 - F22")
beat(5, "There is one more gentle detail. The tilt of the earth changes, very slowly. "
        "So over five thousand years, the place of sunrise has shifted a little. [pause 1s] "
        "Today the beam reaches the middle of the chamber floor. "
        "In the builders' time, it would have reached much further in.",
     "img/wm-newgrange-corbel.jpg", "pan-right", source="Heritage Ireland (Prendergast) - F23")
beat(5, "So the sun and the hill keep their old appointment. [pause 2s] "
        "Each December, the light comes in, stays a little while, and leaves again. "
        "And the days begin, very slowly, to grow longer. [pause 2s]",
     "img/wm-frostgrass.jpg", "zoom-out", source="NMI; Wikipedia - F24")
beat(5, "Thank you for spending this time with me, beside the Boyne. "
        "If you enjoyed it, you are welcome to subscribe, and join me for another quiet story soon. [pause 2s] "
        "Until then, keep warm, and be well.",
     "img/wm-boyne.jpg", "zoom-out")
