# -*- coding: utf-8 -*-
"""Inside the Scroll: One Day in Song Dynasty Kaifeng (Mazda Media, calm history) — SOURCE OF THE NARRATION.

Episode 8 of the playlist "A Day in the Ancient World | Calm History" (playlists/a-day-in-the-ancient-world.yaml).
One day in Dongjing (Kaifeng), capital of the Northern Song, read with three witnesses: a painted scroll
(Zhang Zeduan, Along the River During the Qingming Festival), a refugee's memoir (Meng Yuanlao, Dongjing Meng Hua Lu,
preface 1147) and the archaeologists' spades (8–11 m below today's Kaifeng).
Calm format (PRINCIPLES "Calm cinema"): ~110 wpm, short even sentences, marked pauses, no hype, never mentions sleep.
Authentic host (PRINCIPLES #26–#30): a vivid-moment hook first, the sign-on in beat 2, three short host reflections (beats 9, 12, 26).
Every fact is logged in ../FACT-AUDIT.md (F-numbers there). One entry per beat: (act, template, say, fields); gen_en.py turns
this into ../video.yaml, ../script.md and ../prompter/. "[pause 1s]" is read as silence by the clock in gen_en.py.
"""

CHAPTERS = [
    {"title": "THE SCROLL", "short": "The scroll", "image": "img/hd/qm-mast.jpg"},
    {"title": "BEFORE DAWN", "short": "Before dawn", "image": "img/hd/qm-street.jpg"},
    {"title": "THE RAINBOW BRIDGE", "short": "The Rainbow Bridge", "image": "img/hd/qm-bridge.jpg"},
    {"title": "TEA, SMOKE AND STORIES", "short": "Tea, smoke and stories", "image": "img/hd/qm-inn.jpg"},
    {"title": "THE THIRD WATCH", "short": "The third watch", "image": "img/hd/star-map.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, **f):
    # alternate the two full-bleed photo templates so no composition runs 3+ in a row
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    B.append((act, tpl, say, f))


# =============================================================== I · THE SCROLL ============
beat(1, "A boat is about to hit a bridge. Its mast is still standing, the crew are shouting, and a man high on the bridge "
        "is lowering a rope to them. [pause 1s] It is a spring day in the capital of the Song dynasty, about nine hundred "
        "years ago, and that moment has never ended, because a painter caught it on silk.",
     note="Cold open: vivid moment (Ep 7 opened on a source quote, Ep 8 on a startling fact). No greeting.",
     source="F2 (the bridge scene: awkward angle, mast not lowered, crowd shouting, rope lowered)")
beat(1, "I'm Dariush, and this is Mazda Media. [pause 1s] Welcome. Settle in, and come with me into a city that, if its "
        "memoirs can be trusted, hardly ever shut its doors. Tonight we spend one day in Kaifeng, which the Song court "
        "called the Eastern Capital.",
     note="Sign-on, first name only, calm.", source="F1 (Dongjing = Kaifeng)")
beat(1, "Our first guide is a scroll. It is only twenty-five centimetres high, but more than five metres long, painted in "
        "ink and colour on silk. Scholars have counted eight hundred and fourteen people in it, with boats, donkeys, carts "
        "and a hundred and seventy trees. Only about twenty of the people are women.",
     source="F2 (25.5 cm x 5.25 m; 814 humans, 28 boats, 60 animals, 170 trees; about twenty women)")
beat(1, "It is called Along the River During the Qingming Festival. An inscription added in 1186, long after it was "
        "painted, names the painter as Zhang Zeduan, a man we know almost nothing else about. Historians still argue about "
        "when it was painted, and what it is meant to show. [pause 1s] We will leave those arguments politely at the door.",
     source="F3 (1186 inscription; Zhang Zeduan; dating and meaning debated)")
beat(1, "A scroll shows a place. It cannot tell us what the place sounded like, or when it woke up. For that we need a "
        "second witness. Meng Yuanlao was a minor official who lived in the city from the age of thirteen to twenty-seven, "
        "and fled when it fell. Twenty years later, in exile, he wrote Dreams of Splendor of the Eastern Capital. He says "
        "himself that his language is plain. But he is exact about the things a poet would skip.",
     source="F4 (Meng: lived in Bianjing 13–27; refugee 1126; preface dated 1147; first printed 1187; calls his own language coarse)")

# =============================================================== II · BEFORE DAWN ============
beat(2, "The day begins in the dark, at what the city called the fifth watch, the last stretch of the night. In every "
        "district, Meng says, a monk or a temple servant walks the streets, striking an iron plate or a wooden fish. "
        "The people who work at court, and the people who work in the market, hear it and get up.",
     source="F5 (Meng vol. 3: acolytes strike iron plaques / wooden fish at the fifth watch)")
beat(2, "By then the markets by the gates and bridges are already open. Outside a soup shop, a small boy sits by the door "
        "and calls out the cuts of the day: bones, boiled lung, fried lung. Wine shops light their lamps and candles, and "
        "sell a portion of porridge, rice or a snack for no more than twenty copper coins.",
     source="F5 (gourd-soup shop boy; wine shops light lamps; 20 cash a portion)")
beat(2, "Butchers bring pigs and sheep to market by the hundred, on shoulders and on carts. Bags of wheat flour arrive on "
        "pack animals and big wagons, and the flow does not stop until daylight. By the Vermilion Bird Gate the fruit "
        "sellers set out their baskets, and beside them someone is selling paper pictures.",
     source="F5 (slaughterhouse men with pigs and sheep, in the hundreds; flour; fruit market at Vermilion Bird Gate; paper pictures)")
beat(2, "Along the Imperial Street, vendors sell medicine and hot food to officials hurrying to the morning audience. "
        "Meng also notices that many market families kept no vegetables at home. They bought their meals from the shop on "
        "the corner. [pause 1s] I find that the most modern detail in the book. But he says it only of the market families.",
     note="Host reflection 1 (about 5 min): a judgement, clearly apart from the sourced fact, with its limit stated.",
     source="F5 (Imperial Street sellers 'in a hundred styles'; F6: market families bought food, kept no vegetables)")

# =============================================================== III · THE RAINBOW BRIDGE ============
beat(3, "Daylight finds the river. The Bian was a canal-river that tied the capital to the grain lands of the south, and "
        "in the painting it is crowded. Big boats lie along the bank while cargo is carried across planks on men's "
        "shoulders, and masts and ropes lean over the water like a thin forest.",
     source="F7 (Bian River, canals, grain; four canals meet at Dongjing); F2 (28 boats)")
beat(3, "Follow the scroll, and the river leads you to its heart: a great wooden bridge, arched like a rainbow, with no "
        "piers standing in the water. Shops and stalls crowd its slopes. People lean over the rail. Everyone, it seems, "
        "has stopped to look at the same thing.",
     source="F2 (Rainbow Bridge, shops along it, crowd)")
beat(3, "Here is the moment we began with. A boat has come upstream at an awkward angle, its mast not fully lowered. The "
        "people on the bridge shout and point. A man lets down a rope, and the crew reach up for it. [pause 1s] "
        "The painter does not tell us how it ended. I like that he left it open.",
     note="Host reflection 2 (about 7 min): one short judgement.",
     source="F2 (boat, awkward angle, mast not lowered, shouting, rope)")
beat(3, "Look at who fills the road. A porter with baskets on a pole. A rider pushing through the crowd. Pedlars under "
        "umbrellas, donkeys with sacks, sedan chairs. Monks, fortune tellers, doctors, teachers, beggars, jugglers.",
     source="F2 (people from all walks of life, listed in the article)")

# =============================================================== IV · TEA, SMOKE AND STORIES ============
beat(4, "By midday the city is eating. Meng describes its restaurants like a man who has ordered from them. A waiter "
        "comes with a menu and asks each guest in turn. The men of the capital are particular: this hot, that cold, this "
        "lukewarm, noodles with lean meat or with fat. Everyone at the table orders something different.",
     source="F8 (Meng's restaurant passage, tr. West, as quoted in Wikipedia/Wu Pei-yi; paraphrased)")
beat(4, "The waiter hears it all once, and calls the orders out from memory. Soon he returns with three bowls in his left "
        "hand and some twenty dishes piled along his right arm, each exactly as ordered. Not the slightest mistake is "
        "allowed, Meng says. He sounds almost proud.",
     source="F8 (three bowls left hand, about twenty dishes on the right arm, no error allowed)")
beat(4, "On certain days the whole city goes to a temple. Xiangguo Temple opened its courtyards to trade five times a "
        "month. At the first gate you could buy birds, cats, dogs and rare animals. Further in, mats, saddles, bows and "
        "dried meat. The nuns sold embroidery, and behind the great hall there were books, paintings and fortune tellers.",
     source="F9 (Meng vol. 3: Xiangguo Temple trade five times a month; stalls and goods)")
beat(4, "And then the entertainments. Meng names the performers as if they were friends. One man could eat and drink "
        "while hanging upside down. Another trained birds and animals to do tricks. Storytellers told tales of the Five "
        "Dynasties, and musicians worked the pleasure districts. The city's theatres could hold thousands.",
     source="F10 (performers listed by Meng via Wikipedia/West; Kaifeng entertainment venues holding thousands)")
beat(4, "What of the festival itself? In spring, Meng says, people went out through the gates to sweep their families' "
        "graves, and came home in the evening with small gifts from outside the city: clay toys, flowers, fruit. Whether "
        "the painting shows that day, or only a bright and peaceful spring, scholars still disagree.",
     source="F11 (Meng's Qingming passage, Book 7; debate about the scroll's meaning, F3)")

# =============================================================== V · THE THIRD WATCH ============
beat(5, "As the light goes, the city does not. Near the Prefectural Bridge the night market opens, and Meng says it is a "
        "hundred times busier still, so full of carts and horses that you cannot find a place to stand.",
     source="F12 (Meng vol. 3: night market north of Zhou/Prefectural Bridge a hundred times busier)")
beat(5, "The night market, he writes, runs until the third watch, about midnight, and then the stalls open again at the "
        "fifth. In the busiest places it never stops. Even in winter, in wind, snow or rain, there are clams, crab, "
        "walnuts, pears, pomegranates, rice cakes and hot salted bean soup.",
     source="F12 (night markets until 3rd watch, reopen at 5th; winter list)")
beat(5, "Someone has to watch over all this. Every few hundred paces stands a patrol post with five soldiers. On high "
        "ground, brick watchtowers hold a lookout who scans the roofs for fire, and beneath each one more than a hundred "
        "soldiers wait with buckets, axes and ladders. They put the fire out, Meng says, without troubling the people.",
     source="F13 (Meng vol. 3: patrol post every ~300 paces, 5 soldiers; brick watchtowers; 100+ soldiers; equipment; mounted messengers)")
beat(5, "Last of all, near the third watch, come the tea sellers, carrying their pots. Meng gives the reason in a single "
        "sentence: the people of the capital, on public business or private, often came home very late at night. "
        "[pause 1s] Above their heads, the engineer Su Song's great water-driven clock tower counted the hours.",
     note="No host reflection here (reflections: beats 9, 12, 26).",
     source="F12 (tea sellers with pots only by the third watch, because people came home late); F18 (Su Song's astronomical clock tower, Kaifeng)")
beat(5, "Then the world he describes comes to an end. In the winter of 1126 and 1127 the city falls to the Jin. The Song "
        "court moves south, to Hangzhou, and never returns. Meng leaves with the refugees, and for twenty years he carries "
        "the bridge, the boy at the soup shop and the tea sellers in his head.",
     source="F4, F14 (Jin conquest 1127; court to Lin'an/Hangzhou; Meng refugee)")
beat(5, "The Yellow River does what it has always done. Floods come, and wars, and each time people rebuild on top of "
        "what is left. Today the Song city lies buried eight to eleven metres down, beneath the Jin, Yuan, Ming and Qing "
        "cities that followed it, and the Kaifeng of today above them all.",
     source="F15 (8–11 m; layers Jin, Yuan, Ming, Qing; 'city on city'; 1642 flood)")
beat(5, "In recent years archaeologists have dug down to the old river and found the Zhou Bridge, the bridge of the "
        "night market. Along its embankment lies a stone relief about a hundred metres long: horned horses on waves, "
        "cranes, auspicious clouds, just as Meng described them. [pause 1s] They also found places where he was wrong, "
        "about distances, and about where some of the gates stood.",
     source="F16 (Qin et al. 2023: Zhouqiao excavation since 2018; ~100 m, 400 m2 relief of horned horses on waves, cranes, clouds, matching Meng; Qin Dashu: archaeology corrected distances and gates)")
beat(5, "I find that reassuring, in an odd way. He was a refugee writing about streets he had walked in his youth. But he "
        "remembered the boy at the soup shop and the tea sellers at the third watch, and I think those are not the "
        "details a man invents. They are what someone remembers when he has lost the place.",
     note="Host reflection 3 (about 13 min): clearly labelled as the host's own reading ('I think').",
     source="F16 (Qin Dashu quote on memory vs evidence); reflection is the host's opinion")
beat(5, "One building from that city still stands above ground: the Iron Pagoda, raised in 1049 and named for its dark "
        "glazed bricks, which shine like iron. It is a little over fifty metres tall. It stood through the night "
        "markets, and the flood, and everything since.",
     source="F17 (Iron Pagoda of Youguo Temple, 1049, 54.7 m; glazed brick; surviving landmark)")
beat(5, "That was our day in Kaifeng: a boat at a bridge, a boy at a soup shop, a tea seller at midnight. Thank you for "
        "spending it with me. [pause 1s] If you enjoyed this quiet walk through the past, you are warmly welcome to "
        "subscribe for the next story. Until next time, take care.",
     source="Channel subscribe line (channel.yaml description.subscribe)")
