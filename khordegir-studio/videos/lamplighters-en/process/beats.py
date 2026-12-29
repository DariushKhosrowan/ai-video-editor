# -*- coding: utf-8 -*-
"""The Lamplighters (Mazda Podcast, calm history) - SOURCE OF THE NARRATION.

Calm format (khordegir-studio/PRINCIPLES.md, 2026-12-21): ~110 wpm, short even sentences, marked pauses, no hype /
cliffhangers / re-hooks, never mentions sleep. Every fact is logged in ../FACT-AUDIT.md (F-numbers point there).
One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md, ../prompter/.
Pauses: "[pause 1s]" / "[pause 2s]" are silence (not words) on the clock in gen_en.py.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "THE DARK STREETS", "short": "The dark streets", "image": "img/wm-savery-winter.jpg"},
    {"title": "THE LAMPLIGHTER'S ROUND", "short": "The lamplighter's round", "image": "img/wm-lamplighter-bm.jpg"},
    {"title": "A NEW KIND OF FLAME", "short": "A new kind of flame", "image": "img/wm-treatise1.jpg"},
    {"title": "AN EVENING IN PALL MALL", "short": "An evening in Pall Mall", "image": "img/wm-peep-gaslights.jpg"},
    {"title": "THE CITY STAYS LIT", "short": "The city stays lit", "image": "img/wm-pether-parliament.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, motion="zoom-in", **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    f["motion"] = motion
    B.append((act, tpl, say, f))


# ============================================ WELCOME + 1 . THE DARK STREETS ============================
beat(1, "Welcome. Come in, find somewhere warm, and let the evening settle. [pause 2s] "
        "Tonight we walk out into the streets of an old city, at the hour when the daylight fades. "
        "We will follow the people who kept those streets lit, and the quiet story of how cities learned to light the night.",
     "img/wm-grim-reflections.jpg", "zoom-in", writer_note="Welcome. Soft, low, unhurried. Smile on 'somewhere warm'.")
beat(1, "It is the shortest part of the year, and the evenings come early. [pause 1s] "
        "Tonight a street can feel like a friendly place, with its soft glow. "
        "For most of history, it was not like that at all. Imagine the same street, long ago, with no lamps.",
     "img/wm-savery-winter.jpg", "zoom-out", text="I · The dark streets", source="Framing; F1")
beat(1, "In many towns, once the sun went down, the streets simply went dark. [pause 1s] "
        "Shutters were closed, for warmth and for privacy. "
        "Candles and oil lamps were kept indoors, and used with care. [pause 2s] "
        "Outside, the moon and the stars did most of the work.",
     "img/wm-schikaneder.jpg", "zoom-in", source="The History of London - F1")
beat(1, "People did find ways to carry a little light with them. "
        "For a small fee, you could hire a boy called a link boy, who walked ahead of you with a flaming torch. [pause 1s] "
        "In some of the grand squares, there was even a little holder beside the door, where he could put the torch out.",
     "img/wm-linkext.jpg", "pan-left", source="The History of London; Commons description of the engraving - F2")
beat(1, "Slowly, towns began to ask for more. "
        "In 1417, the Lord Mayor of London asked that lanterns be hung out on winter evenings, "
        "from the autumn feast of Hallowtide until the feast of Candlemas, early in February. [pause 1s] "
        "Paris, early in the sixteenth century, asked its people to keep lights burning in their front windows.",
     "img/wm-mouffetard.jpg", "zoom-in", source="Wikipedia, 'Gas lighting' - F3")
beat(1, "By 1716, the rule in London was clear. "
        "Householders whose houses faced the street had to hang out a light on every dark night, "
        "to burn from six o'clock until eleven. [pause 1s] "
        "A household that forgot could be fined a shilling.",
     "img/wm-cries2.jpg", "pan-right", source="Wikipedia, 'Gas lighting' - F4")
beat(1, "Later, towns paid for oil lamps along the streets themselves. "
        "In London, much of the oil came from whales, and ships that hunted them were based on the Thames. [pause 1s] "
        "Keeping them filled and trimmed was costly, so the best lit streets belonged to the wealthier districts.",
     "img/wm-grim-clyde.jpg", "zoom-in", source="The History of London - F5")
beat(1, "So a walk at night, in those days, was a walk from one small pool of light to the next. [pause 2s] "
        "And someone had to light each one, every evening, as the sun went down.",
     "img/wm-pether-parliament.jpg", "zoom-out", source="Framing; F5")

# ============================================ 2 . THE LAMPLIGHTER'S ROUND ==============================
beat(2, "Let us follow one of those people. We will imagine a lamplighter, put together from what we know of the work. [pause 1s] "
        "It is late afternoon. The light is going gold, and then grey. His work is about to begin.",
     "img/wm-lamplighter-bm.jpg", "zoom-in", text="II · The lamplighter's round",
     source="Imagined composite; the work itself - F6", writer_note="Say 'imagine' warmly: he is a composite, not a real person.")
beat(2, "He carries a ladder over his shoulder, and a long pole with a small flame at its tip. [pause 1s] "
        "At each lamp, he rests the ladder on the little crossbar, climbs, opens the glass, and lights the wick. "
        "Then down he comes, and on to the next.",
     "img/wm-lantaarn1.jpg", "pan-right", source="National Gas Museum - F6")
beat(2, "At dawn, he goes round again. This time he carries a small hook on his pole, "
        "and he puts each lamp out, one after the other. [pause 2s] "
        "The street is left to the morning.",
     "img/wm-lamplighter-pd.jpg", "drift-up", source="National Gas Museum - F6")
beat(2, "It was a respected job. Often it passed from father to son, and sometimes the work was done by women. [pause 1s] "
        "On winter nights, the work was cold.",
     "img/wm-farolero.jpg", "zoom-in", source="National Gas Museum - F7")
beat(2, "Picture the street as he leaves it, the last lamp lit. [pause 1s] "
        "A few windows glow. A carriage passes slowly. [pause 2s] "
        "And along the road, one small light after another, like beads on a string.",
     "img/wm-grim-parkrow.jpg", "zoom-in", source="Framing")

# ============================================ 3 . A NEW KIND OF FLAME ===============================
beat(3, "Now the story turns to a different sort of light. One that did not come from oil or wax at all. "
        "It came from coal. [pause 1s] "
        "People had long known that heating coal in a closed vessel gives off a gas, and that this gas will burn.",
     "img/wm-treatise1.jpg", "pan-right", text="III · A new kind of flame", source="Wikipedia, 'Gas lighting' - F9")
beat(3, "In 1733, an English landowner, Sir James Lowther, collected some of this gas from a coal pit, in an animal bladder. [pause 1s] "
        "He found that it would burn at a candle flame, for as long as the bladder was gently pressed. "
        "It was a curiosity.",
     "img/wm-treatise2.jpg", "zoom-in", source="Wikipedia, 'Gas lighting'; The History of London - F9")
beat(3, "Then came a Scottish engineer named William Murdoch, who worked for the famous engine makers, Boulton and Watt. "
        "He was living in Redruth, in Cornwall. [pause 1s] "
        "He heated coal in a closed vessel, collected the gas, cleaned it, and sent it along pipes.",
     "img/wm-daniell.jpg", "zoom-out", source="National Gas Museum; BBC - F10")
beat(3, "In 1792, the date usually given, he lit his own house this way. [pause 1s] "
        "He made small holes in the pipes, and lit the gas where it came out. "
        "The light was brighter and steadier than candles. "
        "Some historians think the true date may have been a little later, but the idea was the same.",
     "img/wm-treatise1.jpg", "zoom-in", source="National Gas Museum; Wikisource DNB - F10")
beat(3, "There is a charming story that he carried gas in a bladder, like a lantern, "
        "to light his way home through the Cornish lanes. [pause 1s] "
        "It is told in several places. It is a lovely picture, "
        "but we should hold it lightly, as a story. [pause 2s]",
     "img/wm-grim-wetmoon.jpg", "drift-up", source="Wikipedia, 'Gas lighting' (legend label) - F11")
beat(3, "Murdoch never patented his idea, and he made little money from it. [pause 1s] "
        "But the work went on. In 1802, at the Soho works near Birmingham, "
        "gas lights outside the factory were shown to the public, and the local people were astonished.",
     "img/wm-treatise2.jpg", "pan-left", source="National Gas Museum; Wikipedia, 'Gas lighting' - F12")
beat(3, "In London, a German-born businessman, Frederick Winsor, had become fascinated. "
        "He gave lectures and demonstrations, and he gathered subscribers who believed in his idea. [pause 1s] "
        "For his big show, he chose one of the best-known streets in the city: Pall Mall.",
     "img/wm-winsor.jpg", "zoom-in", source="The History of London; Survey of London - F14")

# ============================================ 4 . AN EVENING IN PALL MALL ===========================
beat(4, "The date was the fourth of June, 1807. It was the birthday of King George the Third. [pause 1s] "
        "With the permission of the Prince of Wales, Winsor planned a small public display, "
        "on the garden wall between Carlton House and St James's Park.",
     "img/wm-rowlandson-pallmall.jpg", "zoom-in", text="IV · An evening in Pall Mall",
     source="The History of London; Survey of London; Historic England - F15")
beat(4, "In his house on Pall Mall, he had iron furnaces, where coal was heated. "
        "From there, iron pipes carried the gas across to the wall. [pause 1s] "
        "The London Museum says that some of those pipes were made from old musket barrels.",
     "img/wm-daniell.jpg", "pan-right", source="The History of London; London Museum - F15, F16")
beat(4, "As evening fell, the lamps were lit. [pause 2s] "
        "A whole row of small flames glowed along the wall, steady and bright, far from any furnace. "
        "For many in the crowd, it was a new sight.",
     "img/wm-peep-gaslights.jpg", "zoom-in", source="Survey of London; Morning Advertiser via Regency History - F15, F17")
beat(4, "The park filled with people who had come to look. "
        "They stayed, and watched, until midnight. [pause 2s] "
        "It must have been a soft, strange sight on a June night: a long line of flames, all at once.",
     "img/wm-gaslamp-design.jpg", "drift-up", source="The History of London; Historic England - F15, F17")
beat(4, "Not everyone was sure about it. The gas smelled, and Winsor's methods were still rough. [pause 1s] "
        "Some people laughed, and cartoonists, including Thomas Rowlandson, "
        "enjoyed the new craze. One of his prints shows a crowd gathered around the lamps, talking and pointing.",
     "img/wm-peep-gaslights.jpg", "zoom-out", source="Wikipedia, 'Winsor'; National Gas Museum; Commons - F18")
beat(4, "By the end of that year, thirteen lamps stood along the south side of Pall Mall. "
        "Early in 1808, both sides of the street were lit, though the lighting went on and off for some years. [pause 1s] "
        "A street, at last, that glowed in the evening.",
     "img/wm-wellington-pallmall.jpg", "pan-right", source="The History of London; Historic England - F19")
beat(4, "Winsor himself did not grow rich. He had money troubles, and in 1815 he moved to France, "
        "where he spent the rest of his life. [pause 1s] "
        "But a green plaque on Pall Mall now remembers that first June evening, and the man who arranged it.",
     "img/wm-grim-southwark.jpg", "zoom-in", source="The History of London; Wikipedia - F20")

# ============================================ 5 . THE CITY STAYS LIT ==================================
beat(5, "Meanwhile, gas was growing up. A gas company was formed, "
        "and an engineer named Samuel Clegg, who had worked for Boulton and Watt, improved the way the gas was cleaned. [pause 1s] "
        "At the very end of 1813, Westminster Bridge was lit by gas. "
        "Imagine that long line of lamps, reflected in the river.",
     "img/wm-pether-parliament.jpg", "zoom-in", text="V · The city stays lit",
     source="The History of London; Wikipedia, 'Gas lighting' - F21")
beat(5, "The pipes spread. By 1819, almost three hundred miles of gas pipe lay beneath London. [pause 1s] "
        "Baltimore lit its first gas street lamp in 1817, "
        "and Paris began to use gas for its streets in 1820.",
     "img/wm-stephens.jpg", "pan-left", source="The History of London; Wikipedia - F22")
beat(5, "Gas was cheaper than oil or candles, by up to three quarters, by some accounts. "
        "By about 1850, towns and cities across Britain had it. [pause 1s] "
        "People could read for longer, by a brighter light. "
        "It also meant longer shifts in some factories, and not everyone welcomed that.",
     "img/wm-grim-clyde.jpg", "zoom-out", source="Wikipedia, 'Gas lighting'; National Gas Museum - F23")
beat(5, "In the nineteen-thirties, small clockwork controllers were invented, "
        "which switched the lamps on and off by themselves. The lamplighter's round slowly came to an end. [pause 1s] "
        "By the 1950s, most gas street lamps had been replaced by electric ones.",
     "img/wm-lamplighter-boston.jpg", "zoom-in", source="National Gas Museum; Commons - F25")
beat(5, "And yet, the story has not quite ended. [pause 1s] "
        "In London, well over a thousand gas lamps still glow, around the royal parks, and in old corners like the Temple. "
        "A small team of lamp attendants looks after them.",
     "img/wm-grim-parkrow.jpg", "pan-right", source="The History of London; National Gas Museum - F26")
beat(5, "In Prague, during Advent and Christmas, a lamplighter in a historic uniform tends the lanterns on the Charles Bridge by hand. [pause 1s] "
        "In Wrocław, in Poland, and in Zagreb, in Croatia, lamplighters still go out at dusk, "
        "as part of the city's tradition.",
     "img/wm-wroclaw.jpg", "zoom-in", source="Wikipedia, 'Gas lighting'; 'Lamplighter' - F27")
beat(5, "So the next time you pass a street lamp, in the soft blue hour after sunset, "
        "think of the long line of people who made that glow possible. [pause 1s] "
        "The link boys, the lamplighters, the engineers, and the dreamers. [pause 2s] "
        "Each of them left the street with a little more light than they found.",
     "img/wm-pether-greenwich.jpg", "zoom-out", source="Framing")
beat(5, "Thank you for spending this evening with me. "
        "If you enjoyed it, you are welcome to subscribe, and join me for another quiet story soon. [pause 2s] "
        "Until then, keep warm, and be well.",
     "img/wm-grim-reflections.jpg", "zoom-out")
