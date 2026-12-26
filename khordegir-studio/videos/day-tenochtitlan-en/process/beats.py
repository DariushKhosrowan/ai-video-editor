# -*- coding: utf-8 -*-
"""What Was a Day Like in Tenochtitlan, the City on a Lake? (Mazda Podcast · A Day in the Ancient World, Ep 6) — SOURCE OF THE NARRATION.

Calm format (PRINCIPLES.md → "Mazda Podcast channel theme" + "Series: A Day in the Ancient World", hook rules §4b of the
series plan): ~110 wpm, short even sentences, marked pauses, no hype / cliffhangers / re-hooks, no gore, never mentions sleep.
Anchor source: Bernal Díaz del Castillo, True History of the Conquest of New Spain, ch. 92 (the market of Tlatelolco,
November 1519), with ch. 87 and 91; and the Codex Mendoza (c. 1541, Bodleian MS. Arch. Selden. A. 1), folios 2r, 47r, 57r–61r.
Shape of this episode (distinct from Ep 1): it OPENS ON THE MARKET and the outsider's eye, then turns to the city's own
painted book for the family day, and keeps asking who is telling the story (Spanish eyewitness bias, noted in beats 3, 15, 17, 23).
Every fact is logged in ../FACT-AUDIT.md (F-numbers below point there).

One entry per beat: (act, template, say, fields). `gen_en.py` turns this into ../video.yaml, ../script.md and ../prompter/.
Edit the narration HERE, then run:  python3 process/gen_en.py   (from the video folder)
"""

CHAPTERS = [
    {"title": "A MARKET HEARD A LEAGUE AWAY", "short": "A market heard a league away", "image": "img/tn-market-model.jpg"},
    {"title": "MORNING ON THE LAKE", "short": "Morning on the lake", "image": "img/tn-xochi-canal.jpg"},
    {"title": "THE GREAT MARKET", "short": "The great market", "image": "img/tn-map-1524.jpg"},
    {"title": "A CHILD OF THE LAKE", "short": "A child of the lake", "image": "img/tn-mendoza-60r.jpg"},
    {"title": "EVENING, AND WHAT REMAINS", "short": "Evening, and what remains", "image": "img/tn-templo-mayor.jpg"},
]

B = []  # (act, template, say, fields)


def beat(act, say, photo, **f):
    tpl = "viral_podcast" if len(B) % 2 == 0 else "photo_beat"
    f.setdefault("photo", photo)
    B.append((act, tpl, say, f))


D92 = "Díaz, True History, ch. 92"
MEND = "Codex Mendoza (Bodleian MS. Arch. Selden. A. 1)"

# ======================================================================= I · A MARKET HEARD A LEAGUE AWAY
beat(1, "On a November morning in 1519, a young Spanish soldier walked into a market so large he could hardly take it in. [pause 1s] "
        "Fisherwomen sold little cakes made from a green ooze skimmed off the lake. They tasted, he thought, a little like cheese. "
        "Gold dust changed hands in clear feather quills. In a hall nearby, three judges sat, settling quarrels. [pause 1s] "
        "And the hum of voices could be heard more than a league away. [pause 2s] "
        "He wrote it all down, as an old man, half a century later. And his book survived.",
     "img/tn-market-model.jpg", writer_note="Cold open. Calm, quietly amazed; a small smile on 'like cheese'.", source="F2 · " + D92)
beat(1, "Welcome. Pour yourself something warm, and settle in. [pause 1s] "
        "Tonight we spend a day in Tenochtitlan, the city of the Mexica, the people we often call the Aztecs. "
        "It stood on an island in a wide, shallow lake, high in the Valley of Mexico, with snowy volcanoes on the horizon. [pause 2s] "
        "Today, Mexico City stands in its place.",
     "img/tn-vista-1755.jpg", source="F6")
beat(1, "Our guide is that soldier, Bernal Díaz del Castillo, who came with Hernán Cortés. "
        "He finished his True History of the Conquest of New Spain in Guatemala, around 1568. [pause 1s] "
        "So we listen with care. He was remembering across fifty years. "
        "He was one of the invaders, and he wanted his own part in the story remembered.",
     "img/tn-diaz-1632.jpg", source="F1")
beat(1, "Our second guide was made by the Mexica themselves: a book of their own paintings, the Codex Mendoza. [pause 1s] "
        "On its first page, an eagle stands on a cactus, and blue lines of water divide the island city into four parts. "
        "So, what did people here actually do all day? Between them, our two guides can tell us.",
     "img/tn-mendoza-2r.jpg", source="F6, F10 · Codex Mendoza f. 2r")

# ======================================================================= II · MORNING ON THE LAKE
beat(2, "Morning comes early on the lake. Mist lies on the water, and the canals between the houses are still dark. [pause 1s] "
        "By later accounts, drums and conch-shell trumpets sounded from the temples at set times of the day and night, "
        "so the whole city could hear the hours pass.",
     "img/tn-xochi-canal.jpg", source="F14")
beat(2, "Then the canoes begin to move. From a temple top, Díaz saw the lake covered with them, coming and going with goods. [pause 1s] "
        "Three causeways joined the island to the shore, with bridges that could be lifted away. "
        "And because the lake was salty, fresh water came in by aqueduct from the springs of Chapultepec.",
     "img/tn-map-1524.jpg", source="F2, F6 · " + D92)
beat(2, "Around the city lay the chinampas. They are often called floating gardens, but they did not float. [pause 1s] "
        "Farmers fenced off long strips of the shallow lake with reeds and stakes, and piled them with mud and plants "
        "until the beds rose above the water. Willows along the edges held them firm.",
     "img/tn-xochi-heron.jpg", source="F7")
beat(2, "Between the beds ran canals just wide enough for a canoe. The roots never went thirsty, "
        "and a farmer could lift rich mud from the canal to feed the soil again. [pause 2s] "
        "Maize, beans, squash and flowers grew there, and the harvest went to market by boat.",
     "img/tn-xochi-canal.jpg", source="F7")
beat(2, "In the houses, the day began with maize, ground on a stone and patted into tortillas. [pause 1s] "
        "In one picture from the time, a woman breathes softly onto the maize before it goes into the pot. "
        "That way, people said, the maize would not be afraid of the fire.",
     "img/tn-blowing-maize.jpg", source="F12, F15 · Florentine Codex")
beat(2, "And out on the lake, people gathered that green ooze from the opening. They called it tecuitlatl. "
        "We know it as spirulina. [pause 1s] "
        "They swept it up with fine nets and dried it into flat cakes. "
        "One Spanish friar wrote that those who came to share the local taste found it very good.",
     "img/tn-spirulina.jpg", source="F8")

# ======================================================================= III · THE GREAT MARKET
beat(3, "Now, the market. It stood in Tlatelolco, the twin city on the north of the same island. [pause 1s] "
        "Díaz says they were astounded at the crowds and the goods, and above all at the good order that was kept. "
        "Each kind of goods had its own place, he writes, just like the fairs in his home town, Medina del Campo.",
     "img/tn-market-model.jpg", source="F1, F2 · " + D92)
beat(3, "Then he walks us through it, row by row. Gold and feathers. Cotton and sandals. "
        "Beans, turkeys and rabbits, honey, and pottery of a thousand shapes. [pause 1s] "
        "There was a hard side too. Enslaved men and women were sold there, as in many markets of that age.",
     "img/tn-tamal-seller.jpg", source="F2 · " + D92)
beat(3, "Some things puzzled him. Paper, called amatl. Reeds filled with tobacco, for smoking. "
        "And, asking his reader's pardon, canoes of human waste, moored nearby, used for making salt and tanning hides. [pause 1s] "
        "I know some gentlemen laugh at this, he writes. But I say that it is so.",
     "img/tn-map-1524.jpg", source="F2 · " + D92)
beat(3, "There were no coins. Small things were often paid for in cacao beans, the seeds that chocolate is made from. [pause 1s] "
        "A price list from nearby Tlaxcala, from 1545, gives an idea. "
        "A good turkey hen, one hundred beans. A turkey egg, three. A large tomato, one. [pause 1s] "
        "Larger sums were reckoned in cotton cloaks, or in quills of gold dust.",
     "img/tn-cacao-beans.jpg", source="F2, F9 · " + D92)
beat(3, "Cortés described it too, in a letter to the emperor. "
        "He counted more than sixty thousand people there each day, and barbers' shops, and houses selling food and drink. [pause 1s] "
        "It was a letter written to impress a king, so his numbers are best taken gently.",
     "img/tn-market-model.jpg", source="F5")
beat(3, "From the top of the great temple nearby, Díaz looked down at it all. "
        "Some of our soldiers, he wrote, had been in Constantinople, all over Italy, and in Rome. [pause 1s] "
        "They said they had never seen a market so large, so full of people, and so well arranged.",
     "img/tn-vista-1755.jpg", source="F2 · " + D92)

# ======================================================================= IV · A CHILD OF THE LAKE
beat(4, "Díaz saw the market as a stranger. For life inside the houses, we turn to the Mexica painters. [pause 1s] "
        "Their book was made in Mexico City around 1541, probably for the Spanish viceroy. "
        "The book never reached Spain. By 1553 it was in France, then England, "
        "where one owner called it the choicest of my jewels. Today it rests in the Bodleian Library, in Oxford.",
     "img/tn-sahagun-codex.jpg", source="F10")
beat(4, "Its last pages follow a life from the beginning. Four days after a birth, "
        "a midwife carried the baby out at daybreak to be bathed. [pause 1s] "
        "Beside the water lay tiny tools: a shield and arrows for a boy, a spindle and a broom for a girl. "
        "And three young boys called out the baby's new name.",
     "img/tn-mendoza-57r.jpg", source="F11 · Codex Mendoza f. 57r")
beat(4, "Then come the years of growing up, and the painters do something lovely. Beside each child, they draw the tortillas. [pause 1s] "
        "At three, half a tortilla at each meal. At four and five, a whole one. At six, one and a half. By thirteen, two. [pause 2s] "
        "Someone, five hundred years ago, counted.",
     "img/tn-mendoza-58r.jpg", source="F12 · Codex Mendoza ff. 58r–60r")
beat(4, "At five, a boy carried small bundles to the market, and a girl learned to hold the spindle. [pause 1s] "
        "At six, boys were sent to pick up grains of maize that traders had dropped. "
        "Spilled maize, people said, lay on the ground and wept. So nothing was wasted.",
     "img/tn-mendoza-58r.jpg", source="F12, F15 · Codex Mendoza f. 58r")
beat(4, "At thirteen, a boy brought reeds home by canoe, and a girl made the family's tortillas. "
        "At fourteen, he fished on the lake, and she wove cloth on a loom tied around her waist. [pause 1s] "
        "The pages are strict, too. Children who would not listen were punished hard, and the painters show it.",
     "img/tn-weaving-60r.jpg", source="F12 · Codex Mendoza f. 60r")
beat(4, "At about fifteen, boys went to school: the calmecac, for future priests and leaders, "
        "or the house of youth, the telpochcalli. [pause 1s] "
        "Below, on the same page, is a wedding. The bride is carried to her new home at night, "
        "and the couple sit together on a mat, with the edges of their cloaks tied in a knot.",
     "img/tn-mendoza-61r.jpg", source="F13 · Codex Mendoza f. 61r")
beat(4, "We should remember who this book was made for. It was painted for the new Spanish rulers, "
        "and it shows an ideal of how a good family ought to live. Real days were surely messier. [pause 1s] "
        "Even so, it is the closest we come to the Mexica describing their own lives, in their own pictures.",
     "img/tn-mendoza-60r.jpg", source="F10")

# ======================================================================= V · EVENING, AND WHAT REMAINS
beat(5, "In the afternoon, the market thins. Canoes push off for home, low in the water. [pause 1s] "
        "Supper is simple: tortillas, beans, a sauce of chillies and tomatoes, perhaps a little fish. "
        "In one picture from the time, a family sits around a single shared bowl.",
     "img/tn-shared-meal.jpg", source="F15; F9")
beat(5, "For lords and rich merchants, the great drink was chocolate: not sweet, but bitter, and whipped into a froth. [pause 1s] "
        "Whole provinces sent cacao as tribute. "
        "Díaz, watching the ruler Moctezuma dine, saw more than fifty great jugs of it brought in, all frothed up.",
     "img/tn-chocolate-tudela.jpg", source="F4, F19 · Díaz ch. 91; Codex Mendoza f. 47r")
beat(5, "This world did not last. Less than two years after that morning in the market, war came to the lake, "
        "and in 1521 the city fell. [pause 2s] "
        "Writing in old age, Díaz remembered the wonders he had first seen, and put it simply. "
        "Today, all is overthrown and lost. Nothing is left standing.",
     "img/tn-vista-1755.jpg", source="F3, F18 · Díaz ch. 87")
beat(5, "But that was not quite true. [pause 1s] "
        "One February night in 1978, electricity workers digging beside the cathedral struck a great carved stone. "
        "It led archaeologists to the Templo Mayor, the city's great temple, which you can walk around today, "
        "in the middle of Mexico City.",
     "img/tn-templo-mayor.jpg", source="F16")
beat(5, "In Xochimilco, farmers still tend chinampas between the canals, and still move their harvest by boat. [pause 1s] "
        "And whenever you say tomato, avocado, chilli or chocolate, "
        "you are speaking a little of the Mexica language, Nahuatl.",
     "img/tn-xochi-corn.jpg", source="F7, F17")
beat(5, "The light fades over the lake. The last canoes slide home. "
        "In a courtyard, a mother counts out the tortillas, and the city on the water grows quiet. [pause 2s] "
        "A soldier's memory of a market, and a painter's pages of children. "
        "Between them, a day in Tenochtitlan is not entirely lost.",
     "img/tn-xochi-canal.jpg")
beat(5, "Thank you for spending the day with us. [pause 1s] "
        "Next time, we go to medieval London, where boys tied bones to their feet to skate on the frozen marsh. "
        "Until then, goodnight.",
     "img/tn-mendoza-60r.jpg")
