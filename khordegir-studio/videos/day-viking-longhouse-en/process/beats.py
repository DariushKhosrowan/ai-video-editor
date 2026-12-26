# -*- coding: utf-8 -*-
"""What Was Winter Like in a Viking Longhouse? (Mazda Podcast · A Day in the Ancient World, Ep 4) — SOURCE OF THE NARRATION.

Calm format (PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World", hook rules §4b of the
series plan): ~110 wpm, short even sentences, marked pauses, no gore, never mentions sleep.
Owner direction (2026-12-24): story craft of the history videos that broke out (Johnny Harris, Fall of Civilizations,
Kurzgesagt, OverSimplified, top "a day in the life" videos): a vivid true human moment first, a burning question inside 15 s,
a payoff promise, open loops that are PAID OFF later, named people with stakes, escalation, surprising verified numbers,
a gentle question or reveal every 60–90 s, a resonant last line. Told in the calm voice.
Shape (distinct from Eps 1–3, 6): this day STARTS IN THE DARK and barely gets light (the polar night of Hålogaland); one real
Norseman, Ohthere, speaks for himself through King Alfred's scribes; the longhouse day is built from archaeology (Borg,
Stöng, the National Museum of Denmark, the Swedish History Museum) and the Hávamál's guest-verses; Ibn Fadlan is the outsider.
Open loops and where they are paid:  "why would a man from the edge of the world tell a king about his reindeer?" (b1–b2) →
b26–b28 (honestly: we don't know why he came, but we know what he brought) · "six of them were special" (b2) → b5 ·
"what do you owe a stranger at the door?" (b18) → b19–b22 · "how did words like these survive?" (b23) → b24–b25.

Anchor sources: Ohthere's account in the Old English Orosius (c. 890; BL Add MS 47967 and Cotton Tiberius B i; Thorpe 1900 via
Wikipedia) and the Hávamál (Codex Regius, 1270s; tr. Bellows 1936). Every fact is logged in ../FACT-AUDIT.md (F-numbers).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "A MAN FROM THE FAR NORTH", "short": "A man from the far north", "image": "img/vk-orosius-2.jpg"},
    {"title": "THE DAY THAT NEVER DAWNS", "short": "The day that never dawns", "image": "img/vk-tromso-dark.jpg"},
    {"title": "FIRE, FOOD AND THE LOOM", "short": "Fire, food and the loom", "image": "img/vk-hall.jpg"},
    {"title": "THE STRANGER AT THE DOOR", "short": "The stranger at the door", "image": "img/vk-stranger.jpg"},
    {"title": "WORDS THAT NEVER DIE", "short": "Words that never die", "image": "img/vk-codex.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    B.append((act, tpl, say, f))


OH = "Ohthere's account, Old English Orosius (Thorpe 1900, via Wikipedia)"
HAV = "Hávamál, tr. Bellows 1936"

# ======================================================================= I · A MAN FROM THE FAR NORTH
beat(1, "Around the year 890, a Norwegian named Ohthere stood before Alfred, king of the English, and told him where he lived. [pause 1s] "
        "Further north than any other Norseman, he said. [pause 1s] "
        "He owned six hundred tame reindeer, but only twenty cattle, twenty sheep and twenty pigs. "
        "What was a man from the edge of the world doing at an English king's table?",
     "img/vk-orosius-2.jpg", writer_note="Cold open. Quiet, curious; a small smile at 'twenty pigs'.", source="F1, F2 · " + OH)
beat(1, "We know his words because the king's scholars wrote them down, in Old English, and two copies of that book survive. [pause 1s] "
        "By the end of tonight, you'll know how his people lived through a winter with almost no sun, what they ate, "
        "what they owed a stranger at the door, and what Ohthere carried all that way to show the king. "
        "And why six of those reindeer were special.",
     "img/vk-orosius.jpg", writer_note="The payoff promise. Even, unhurried.", source="F1")
beat(1, "Welcome to Mazda Podcast. Pour yourself something warm, and settle in. [pause 1s] "
        "Tonight we spend a winter day in the Viking north, in a longhouse, around the year 900. "
        "And this day begins in the dark.",
     "img/vk-tromso-dark.jpg", source="F3")
beat(1, "Ohthere's home was in Halgoland, Hålogaland today, the long coast of northern Norway. "
        "Historians think it was somewhere near modern Tromsø. [pause 1s] "
        "No one, he said, lived north of him, except the Sami: hunting in winter, and fishing by the sea in summer.",
     "img/vk-polar.jpg", source="F2 (home: 'historians think')")
beat(1, "His wealth came from the north itself. [pause 1s] The six special reindeer were decoys, tame animals used to lure wild herds. "
        "And the Sami paid him in the riches of the Arctic: marten skins, reindeer skins, bearskins, feathers, "
        "and ship's ropes, sixty ells long, cut from whale or seal hide.",
     "img/vk-reindeer.jpg", source="F2 · " + OH)

# ======================================================================= II · THE DAY THAT NEVER DAWNS
beat(2, "Now imagine midwinter, there on that coast. [pause 1s] Near Tromsø today, the sun does not rise above the horizon "
        "from about the first of December to the tenth of January. Around noon, there is only a blue twilight, "
        "and then the dark comes back.",
     "img/vk-tromso-dark.jpg", source="F3")
beat(2, "So the day is lived by firelight, inside one long building. [pause 1s] "
        "Norse families lived in longhouses: a single long hall, often bowed like a ship, its roof carried on two rows of posts.",
     "img/vk-borg-long.jpg", source="F4")
beat(2, "In Lofoten, in the same northern region, archaeologists found the largest Viking Age building known in Norway, at a place called Borg: "
        "a chieftain's hall eighty-three metres long. [pause 1s] "
        "It was rebuilt and enlarged in the seven hundreds, and the seat was abandoned around 950. Today it stands again, rebuilt as a museum.",
     "img/vk-borg-hill.jpg", source="F5")
beat(2, "Step through the low door, and your eyes need a moment. [pause 1s] There are no windows and no chimney. "
        "The only daylight comes through a hole in the roof, where the smoke goes out. "
        "And there is a great deal of smoke.",
     "img/vk-borg-door.jpg", source="F4")
beat(2, "Down the middle of the floor runs the long fire. Along both walls, raised wooden benches, "
        "where people sit, eat, work, and at night lie down between skins. [pause 1s] "
        "Only the master and mistress might have a proper bed, in a closet of their own.",
     "img/vk-hall.jpg", source="F4")
beat(2, "And at one end of the house, if there was no separate stable, the animals. [pause 1s] "
        "Cattle in their stalls, under the same roof, breathing warm air into the hall. "
        "It sounds strange. But in a northern winter, a cow is also a stove.",
     "img/vk-stong.jpg", source="F4 (the 'stove' line is our phrasing of the warmth)")

# ======================================================================= III · FIRE, FOOD AND THE LOOM
beat(3, "The long fire is the kitchen, the lamp and the heater all at once. [pause 1s] "
        "For light away from it, there were small clay lamps burning oil, and tar torches. "
        "Wax candles were a luxury, for the well-to-do.",
     "img/vk-senja-hall.jpg", source="F6")
beat(3, "What do you eat when nothing grows for months? Whatever you saved. [pause 1s] "
        "In Iceland, at a farm called Stöng, the pantry held wooden vats more than a metre across, "
        "for skyr, a thick soured milk, and perhaps for meat kept in sour whey.",
     "img/vk-thjod.jpg", source="F7")
beat(3, "Stöng is one of the best-preserved Norse farms we have, for a simple reason. [pause 1s] "
        "It is believed to have been buried under ash when the volcano Hekla erupted, in 1104. "
        "Its rooms were sealed, and they waited, until archaeologists came.",
     "img/vk-stong.jpg", source="F7 (softened: 'is believed')")
beat(3, "And in the corner of many houses stood the loom. [pause 1s] "
        "It was upright, leaning against the wall, with the threads hanging down, held tight by rows of clay or stone weights. "
        "Through the dark months, it turned wool into the cloth that dressed the whole household.",
     "img/vk-loom.jpg", source="F8")
beat(3, "There were games as well. On a board of squares, two sides played a game the Norse later called hnefatafl, "
        "the king's table: a small king and his guards in the middle, trying to escape a larger army. [pause 1s] "
        "Pieces like these were found at Birka, in Sweden.",
     "img/vk-tafl.jpg", source="F9")
beat(3, "Then, at the darkest point of the year, came the feast. [pause 1s] "
        "One saga, written down centuries later, says the old Yule began on midwinter night and lasted three days: "
        "feasting, drinking together, and the swearing of oaths.",
     "img/vk-drink-stone.jpg", source="F10 (late source, said so)")
beat(3, "So that is the house: the fire, the benches, the cattle breathing at the far end, the loom, the stored milk, the game board. "
        "[pause 1s] Now imagine a knock at the door, in the dark. A traveller, half frozen. "
        "What do you owe him?",
     "img/vk-borg-roof.jpg", writer_note="A soft question; answered at once.", source="F4")

# ======================================================================= IV · THE STRANGER AT THE DOOR
beat(4, "The Norse had an answer, in verse. It is called the Hávamál, the Sayings of the High One, "
        "and much of it is advice on how to be a good guest, and a good host. [pause 1s] "
        "Scholars think it was composed around the Viking Age, perhaps between 900 and 1000.",
     "img/vk-stranger.jpg", source="F11")
beat(4, "And here is its answer. [pause 1s] "
        "Fire he needs, who with frozen knees has come from the cold without. "
        "Food and clothes must the farer have, the man from the mountains come. [pause 1s] "
        "Water and towels, and welcoming speech, should he find who comes to the feast.",
     "img/vk-stranger.jpg", writer_note="The poem's own words: slow, plain, warm.", source="F11 · " + HAV + ", st. 3–4")
beat(4, "But the poem has advice for the guest too. Listen more than you talk. Don't drink too much ale. [pause 1s] "
        "And don't stay too long, because love becomes loathing, if long one sits by the hearth in another's home.",
     "img/vk-hall.jpg", writer_note="A little dry humour in 'don't stay too long'.", source="F11 · " + HAV + ", st. 7, 11–12, 35")
beat(4, "And some of it is simply tender. [pause 1s] "
        "Young was I once, and wandered alone. Rich did I feel when a comrade I found, for man is man's delight. "
        "In a long dark winter, a guest was not a burden. A guest was news, and company, and a story.",
     "img/vk-senja-hall.jpg", source="F11 · " + HAV + ", st. 47")
beat(4, "Outsiders noticed these northerners too. In 922, an envoy from Baghdad, Ahmad ibn Fadlan, met Norse traders on the river Volga. [pause 1s] "
        "I have never seen more perfect physical specimens, he wrote. Tall as date palms, blond and ruddy. "
        "Each man kept an axe, a sword and a knife by him at all times.",
     "img/vk-ibn-ms.jpg", source="F12")
beat(4, "He was a stranger to them, and not always a kind observer. But he wrote down what he saw, and it is one of the few "
        "eyewitness pictures we have of Norse travellers, from the outside. [pause 1s] "
        "From the inside, we have the poems. And we nearly lost them.",
     "img/vk-clothes.jpg", source="F12, F13")

# ======================================================================= V · WORDS THAT NEVER DIE
beat(5, "The Hávamál survives in a single book: the Codex Regius, forty-five leaves of vellum, written in Iceland in the 1270s. [pause 1s] "
        "So how did words like these last so long?",
     "img/vk-codex.jpg", source="F13")
beat(5, "For generations, most likely, they were spoken, not written, around fires like the one in our longhouse. Then an Icelandic scribe copied them down. [pause 1s] "
        "In 1662, a bishop sent the book as a gift to the king of Denmark. And on the twenty-first of April 1971, "
        "it came home to Reykjavík.",
     "img/vk-codex.jpg", source="F13 ('spoken for centuries' = scholarly view of oral transmission, softened)")
beat(5, "Ohthere's words lasted too, by a stranger route: in an English history book. [pause 1s] "
        "And they hold the oldest written use we know of the word Denmark, and perhaps of the word Norway.",
     "img/vk-orosius-2.jpg", source="F1")
beat(5, "So why did he come? [pause 1s] Honestly, nobody knows. There is no record of his journey to England, or of why he came. "
        "Historians have guessed at trade, or at a king curious about the world. [pause 1s] "
        "But we do know what he told the king about his greatest journey.",
     "img/vk-alfred-penny.jpg", source="F1, F14 (said plainly: unknown)")
beat(5, "He wanted to see how far the land went north, and whether anyone lived beyond the empty places. "
        "So he sailed north along the coast for days, then east, then south, around the top of the world as he knew it, "
        "to the White Sea, where he met a people he called the Beormas.",
     "img/vk-polar.jpg", source="F14 · " + OH)
beat(5, "And he went for the walrus. [pause 1s] They have very noble bone in their teeth, he told the king, "
        "and he brought some of those teeth with him, to put in Alfred's hands. "
        "That is the answer to our question: a man from the far north, holding out ivory to a king.",
     "img/vk-walrus-teeth.jpg", source="F14 · " + OH)
beat(5, "Back home, the dark would lift a little more each day after Yule. [pause 1s] "
        "The cattle would go out to grass, the boats out to sea, and the loom would still be clacking in the corner.",
     "img/vk-borg-long.jpg", source="F3, F4, F8")
beat(5, "The fire burns low in the long hall. [pause 2s] "
        "Cattle die, says the Hávamál, and kinsmen die, and so one dies one's self. [pause 1s] "
        "But a noble name will never die, if good renown one gets. "
        "Eleven hundred years later, we still know the name of a man who owned six hundred reindeer, and lived further north than anyone.",
     "img/vk-dahl.jpg", writer_note="The resonant last line: slow, warm, let it land.", source="F11 · " + HAV + ", st. 77; F2")
beat(5, "Thank you for spending the winter with us. [pause 1s] "
        "Next time, we go to Edo, the city that became Tokyo, where bells told the hours, fire watchmen kept the night, "
        "and a German doctor walked to meet the shogun. Until then, goodnight.",
     "img/vk-borg-roof.jpg", source="series plan Ep 5")
